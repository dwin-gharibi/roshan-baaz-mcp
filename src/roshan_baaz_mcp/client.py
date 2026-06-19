from __future__ import annotations

import asyncio
from types import TracebackType
from typing import Any
from urllib.parse import quote

import httpx

from .config import InstanceConfig
from .guardrails import redact_token

_NO_JSON = object()
_LOGIN_PATH = "/auth/glogin"
_LOGOUT_PATH = "/auth/glogout"
_REFRESH_PATH = "/api/auth/refresh"


class RoshanError(Exception):
    """Raised when a Baaz API request fails.

    Carries the HTTP status code and the parsed/raw error payload (with any
    token/password values redacted) so tools can surface actionable messages
    without leaking secrets.
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        payload: Any = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class RoshanAuthError(RoshanError):
    """Raised when authentication (login/refresh) cannot be completed."""


class RoshanClient:
    """Thin async wrapper over :class:`httpx.AsyncClient` for one Baaz instance.

    The client manages Keycloak Bearer auth (login + refresh + retry on 401),
    raises :class:`RoshanError` on any non-2xx response, and never logs or echoes
    tokens/passwords. Use it as an async context manager or call :meth:`aclose`
    explicitly.
    """

    def __init__(self, config: InstanceConfig) -> None:
        self._config = config
        self._access_token: str | None = config.token
        self._refresh_token: str | None = None
        self._auth_lock = asyncio.Lock()
        self._client = httpx.AsyncClient(
            base_url=config.base_url.rstrip("/"),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=config.timeout,
            verify=config.verify_ssl,
        )

    async def __aenter__(self) -> RoshanClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the underlying HTTP connection pool."""
        await self._client.aclose()

    @staticmethod
    def encode_index(index: str) -> str:
        """URL-encode an index name for safe use as a path segment."""
        return quote(index, safe="")

    @staticmethod
    def encode_segment(value: str) -> str:
        """URL-encode an arbitrary path segment (index, types, field, ...)."""
        return quote(value, safe="")

    @property
    def _can_login(self) -> bool:
        """Whether username/password credentials are available for login."""
        return bool(self._config.username and self._config.password)

    async def login(self) -> dict[str, Any]:
        """Log in via ``POST /auth/glogin`` and cache the returned tokens.

        Returns the (redaction-safe) login response without the token values.
        Raises :class:`RoshanAuthError` when no credentials are configured.
        """
        if not self._can_login:
            raise RoshanAuthError(
                "No credentials configured for this Baaz instance: set a static "
                "token, or a username and password for /auth/glogin."
            )
        body: dict[str, Any] = {
            "username": self._config.username,
            "password": self._config.password,
        }
        if self._config.otp_code:
            body["otp_code"] = self._config.otp_code

        data = await self._request_json(
            "POST", _LOGIN_PATH, json=body, authed=False
        )
        self._store_tokens(data)
        return {k: v for k, v in (data or {}).items() if k not in _TOKEN_KEYS}

    async def _refresh(self) -> bool:
        """Refresh the access token via ``POST /api/auth/refresh``.

        Returns ``True`` on success, ``False`` if no refresh token is cached so
        the caller can fall back to a full login.
        """
        if not self._refresh_token:
            return False
        try:
            data = await self._request_json(
                "POST",
                _REFRESH_PATH,
                json={"refresh_token": self._refresh_token},
                authed=False,
            )
        except RoshanError:
            return False
        self._store_tokens(data)
        return True

    async def _ensure_token(self) -> None:
        """Make sure an access token is cached, logging in if necessary."""
        if self._access_token:
            return
        async with self._auth_lock:
            if self._access_token:
                return
            await self.login()

    async def _reauthenticate(self) -> bool:
        """Try to obtain a fresh access token after a 401.

        Prefers a refresh; falls back to a full login when possible. Returns
        ``True`` if a usable token is now cached.
        """
        if not self._can_login and not self._refresh_token:
            return False
        async with self._auth_lock:
            if await self._refresh():
                return True
            if self._can_login:
                await self.login()
                return True
            return False

    def _store_tokens(self, data: Any) -> None:
        """Record access/refresh tokens from a login/refresh response."""
        if not isinstance(data, dict):
            raise RoshanAuthError("Auth response was not a JSON object.")
        access = data.get("access_token")
        if not access:
            raise RoshanAuthError("Auth response did not include an access_token.")
        self._access_token = access
        if data.get("refresh_token"):
            self._refresh_token = data["refresh_token"]

    async def logout(self) -> dict[str, Any]:
        """Log out via ``POST /auth/glogout`` and clear cached tokens.

        Returns the server's ``{status, message}`` response (or an empty dict).
        """
        refresh = self._refresh_token
        result: Any = {}
        try:
            if refresh:
                result = await self._request_json(
                    "POST",
                    _LOGOUT_PATH,
                    json={"refresh_token": refresh},
                    authed=False,
                )
        finally:
            self._access_token = None if self._config.token is None else self._config.token
            self._refresh_token = None
        return result if isinstance(result, dict) else {"result": result}

    async def refresh_token(self) -> dict[str, Any]:
        """Explicitly refresh the access token (``POST /api/auth/refresh``).

        Returns a redaction-safe view of the response. Raises
        :class:`RoshanAuthError` when there is no refresh token to use.
        """
        async with self._auth_lock:
            if not self._refresh_token:
                raise RoshanAuthError(
                    "No refresh token is cached; call a tool that logs in first "
                    "or configure username/password."
                )
            data = await self._request_json(
                "POST",
                _REFRESH_PATH,
                json={"refresh_token": self._refresh_token},
                authed=False,
            )
        self._store_tokens(data)
        return {k: v for k, v in (data or {}).items() if k not in _TOKEN_KEYS}

    async def _request_json(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
        authed: bool,
    ) -> Any:
        """Send one request (no retry) and return parsed JSON / raise on error.

        ``authed`` controls whether the cached Bearer token is attached; auth
        endpoints set it to ``False``.
        """
        headers: dict[str, str] = {}
        if authed and self._access_token:
            headers["Authorization"] = f"Bearer {self._access_token}"
        try:
            response = await self._client.request(
                method, path, json=json, params=params, headers=headers
            )
        except httpx.HTTPError as exc:
            raise RoshanError(
                f"HTTP request to Baaz failed: {redact_token(str(exc))}"
            ) from exc
        return self._handle_response(response, method, path)

    def _handle_response(
        self, response: httpx.Response, method: str, path: str
    ) -> Any:
        """Return parsed JSON for a success, or raise a redacted RoshanError."""
        if response.is_success:
            if not response.content:
                return None
            try:
                return response.json()
            except ValueError:
                return {"raw": response.text}

        payload: Any = _NO_JSON
        try:
            payload = response.json()
        except ValueError:
            payload = response.text or None

        detail = ""
        if payload is not _NO_JSON and payload is not None:
            detail = f": {redact_token(str(payload))}"
        raise RoshanError(
            f"Baaz API returned HTTP {response.status_code} "
            f"for {method} {path}{detail}",
            status_code=response.status_code,
            payload=None if payload is _NO_JSON else payload,
        )

    async def request(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        """Perform an authenticated request, refreshing tokens on a 401.

        Ensures a token exists (logging in if credentials are configured),
        attaches the Bearer header, and on a single ``401`` re-authenticates
        (refresh, else re-login) and retries once. Raises :class:`RoshanError`
        for non-2xx responses or transport errors. Empty bodies return ``None``.
        """
        if not self._access_token and self._can_login:
            await self._ensure_token()

        try:
            return await self._request_json(
                method, path, json=json, params=params, authed=True
            )
        except RoshanError as exc:
            if exc.status_code != 401:
                raise
            if not await self._reauthenticate():
                raise
            return await self._request_json(
                method, path, json=json, params=params, authed=True
            )

    async def get(
        self, path: str, *, params: dict[str, Any] | None = None
    ) -> Any:
        """Shorthand for a GET request."""
        return await self.request("GET", path, params=params)

    async def post(
        self, path: str, *, json: Any = None, params: dict[str, Any] | None = None
    ) -> Any:
        """Shorthand for a POST request."""
        return await self.request("POST", path, json=json, params=params)

    async def put(
        self, path: str, *, json: Any = None, params: dict[str, Any] | None = None
    ) -> Any:
        """Shorthand for a PUT request."""
        return await self.request("PUT", path, json=json, params=params)

    async def delete(
        self, path: str, *, json: Any = None, params: dict[str, Any] | None = None
    ) -> Any:
        """Shorthand for a DELETE request."""
        return await self.request("DELETE", path, json=json, params=params)


_TOKEN_KEYS = frozenset({"access_token", "refresh_token"})

from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from ..client import RoshanClient
from ..config import get_settings
from ._base import run_with_client
from ._exec import as_dict


def register(mcp: FastMCP) -> None:
    """Register the common tools on ``mcp``."""

    @mcp.tool()
    async def healthcheck(instance: str | None = None) -> dict[str, Any]:
        """Check that a Baaz instance is up and ready.

        Persian purpose: بررسی سلامت سرویس باز. Calls ``GET /api/healthcheck`` on
        the selected instance and returns ``{status, message, service, version}``.

        Args:
            instance: Name of the configured Baaz instance. Defaults to the
                configured default instance when omitted.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            return as_dict(await client.get("/api/healthcheck"))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_root(instance: str | None = None) -> dict[str, Any]:
        """Hit the Baaz root endpoint (``GET /``) — a lightweight liveness ping.

        Persian purpose: بررسی در دسترس بودن ریشهٔ سرویس. The root returns a small
        ``text/html`` body (``Baaz API!``); this tool wraps it as
        ``{"result": "..."}`` so it is callable without auth setup.

        Args:
            instance: Configured Baaz instance to use (default when omitted).
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            return as_dict(await client.get("/"))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_refresh_token(instance: str | None = None) -> dict[str, Any]:
        """Refresh the cached Keycloak access token for an instance.

        Persian purpose: تازه‌سازی توکن دسترسی. Calls ``POST /api/auth/refresh``
        with the cached refresh token. The client also refreshes automatically
        on a 401, so this is mainly useful for diagnostics. Token values are
        never returned.

        Args:
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            A redaction-safe view of the refresh response (without token values).
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            await client.get("/api/healthcheck")
            return as_dict(await client.refresh_token())

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_logout(instance: str | None = None) -> dict[str, Any]:
        """Log out of a Baaz instance via ``POST /auth/glogout``.

        Persian purpose: خروج از حساب کاربری. Sends the cached refresh token to
        invalidate the session and clears the in-memory token cache. No-op (and
        safe) when no session has been established.

        Args:
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            The server's ``{status, message}`` response (or an empty object).
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            await client.get("/api/healthcheck")
            return as_dict(await client.logout())

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def list_instances() -> dict[str, Any]:
        """List the configured Baaz instances (names and base URLs only).

        Persian purpose: فهرست نمونه‌های پیکربندی‌شده. Useful for discovering
        which ``instance`` values the other tools accept. Tokens, passwords, and
        credentials are NEVER returned.

        Returns:
            ``{default_instance, instances: [{name, base_url, verify_ssl,
            auth}]}`` where ``auth`` is ``"token"`` or ``"login"`` (no secrets).
        """
        settings = get_settings()
        instances = [
            {
                "name": name,
                "base_url": cfg.base_url,
                "verify_ssl": cfg.verify_ssl,
                "auth": "token" if cfg.token else ("login" if cfg.username else "none"),
            }
            for name, cfg in sorted(settings.instances.items())
        ]
        return {
            "default_instance": settings.default_instance,
            "instances": instances,
        }

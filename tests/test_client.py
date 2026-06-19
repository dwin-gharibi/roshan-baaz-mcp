"""Tests for the async RoshanClient HTTP wrapper and Keycloak Bearer auth."""

from __future__ import annotations

import httpx
import pytest
import respx

from roshan_baaz_mcp.client import RoshanAuthError, RoshanClient, RoshanError
from roshan_baaz_mcp.config import InstanceConfig

BASE = "https://baaz.test"


def _token_config(token: str | None = "static-access-token") -> InstanceConfig:
    return InstanceConfig(base_url=BASE, token=token)


def _login_config() -> InstanceConfig:
    return InstanceConfig(base_url=BASE, username="svc", password="pw")


@respx.mock
async def test_get_returns_json() -> None:
    respx.get(f"{BASE}/api/healthcheck").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    async with RoshanClient(_token_config()) as client:
        result = await client.get("/api/healthcheck")
    assert result == {"status": "ok"}


@respx.mock
async def test_static_token_sends_bearer_header() -> None:
    route = respx.get(f"{BASE}/api/healthcheck").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RoshanClient(_token_config("my-token")) as client:
        await client.get("/api/healthcheck")
    assert (
        route.calls.last.request.headers["Authorization"] == "Bearer my-token"
    )


@respx.mock
async def test_no_credentials_means_no_auth_header() -> None:
    route = respx.get(f"{BASE}/api/healthcheck").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RoshanClient(_token_config(None)) as client:
        await client.get("/api/healthcheck")
    assert "Authorization" not in route.calls.last.request.headers


@respx.mock
async def test_login_obtains_and_uses_bearer_token() -> None:
    login = respx.post(f"{BASE}/auth/glogin").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "ok",
                "access_token": "acc-1",
                "refresh_token": "ref-1",
                "token_type": "Bearer",
                "expires_in": 3600,
            },
        )
    )
    hc = respx.get(f"{BASE}/api/healthcheck").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    async with RoshanClient(_login_config()) as client:
        await client.get("/api/healthcheck")

    assert login.called
    import json as _json

    body = _json.loads(login.calls[0].request.content.decode())
    assert body == {"username": "svc", "password": "pw"}
    assert "Authorization" not in login.calls[0].request.headers
    assert hc.calls[0].request.headers["Authorization"] == "Bearer acc-1"


@respx.mock
async def test_login_includes_otp_when_configured() -> None:
    cfg = InstanceConfig(base_url=BASE, username="u", password="p", otp_code="123456")
    login = respx.post(f"{BASE}/auth/glogin").mock(
        return_value=httpx.Response(200, json={"access_token": "a"})
    )
    async with RoshanClient(cfg) as client:
        await client.login()
    import json as _json

    body = _json.loads(login.calls[0].request.content.decode())
    assert body["otp_code"] == "123456"


async def test_login_without_credentials_raises_auth_error() -> None:
    async with RoshanClient(_token_config(None)) as client:
        with pytest.raises(RoshanAuthError):
            await client.login()


@respx.mock
async def test_401_triggers_refresh_then_retry() -> None:
    """A 401 makes the client refresh the token and retry the request once."""
    respx.post(f"{BASE}/auth/glogin").mock(
        return_value=httpx.Response(
            200, json={"access_token": "old", "refresh_token": "ref-1"}
        )
    )
    refresh = respx.post(f"{BASE}/api/auth/refresh").mock(
        return_value=httpx.Response(
            200, json={"access_token": "new", "refresh_token": "ref-2"}
        )
    )

    calls = {"n": 0}

    def _stats_responder(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(401, json={"detail": "expired"})
        return httpx.Response(200, json={"document": 5})

    stats = respx.get(f"{BASE}/api/idx/stats").mock(side_effect=_stats_responder)

    async with RoshanClient(_login_config()) as client:
        result = await client.get("/api/idx/stats")

    assert result == {"document": 5}
    assert refresh.called
    assert len(stats.calls) == 2
    assert stats.calls[0].request.headers["Authorization"] == "Bearer old"
    assert stats.calls[1].request.headers["Authorization"] == "Bearer new"


@respx.mock
async def test_401_falls_back_to_relogin_when_refresh_fails() -> None:
    """If refresh fails, the client logs in again and retries."""
    login_tokens = iter(
        [
            {"access_token": "first", "refresh_token": "ref-1"},
            {"access_token": "second", "refresh_token": "ref-2"},
        ]
    )
    respx.post(f"{BASE}/auth/glogin").mock(
        side_effect=lambda request: httpx.Response(200, json=next(login_tokens))
    )
    respx.post(f"{BASE}/api/auth/refresh").mock(
        return_value=httpx.Response(401, json={"detail": "refresh expired"})
    )

    calls = {"n": 0}

    def _responder(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(401, json={"detail": "expired"})
        return httpx.Response(200, json={"ok": True})

    route = respx.get(f"{BASE}/api/idx/stats").mock(side_effect=_responder)

    async with RoshanClient(_login_config()) as client:
        result = await client.get("/api/idx/stats")

    assert result == {"ok": True}
    assert route.calls[1].request.headers["Authorization"] == "Bearer second"


@respx.mock
async def test_static_token_401_is_not_retried() -> None:
    """A static-token-only instance cannot recover from a 401; it just raises."""
    route = respx.get(f"{BASE}/api/idx/stats").mock(
        return_value=httpx.Response(401, json={"detail": "nope"})
    )
    async with RoshanClient(_token_config("static")) as client:
        with pytest.raises(RoshanError) as excinfo:
            await client.get("/api/idx/stats")
    assert excinfo.value.status_code == 401
    assert len(route.calls) == 1


@respx.mock
async def test_explicit_refresh_token() -> None:
    respx.post(f"{BASE}/auth/glogin").mock(
        return_value=httpx.Response(
            200, json={"access_token": "a", "refresh_token": "r1"}
        )
    )
    respx.get(f"{BASE}/api/healthcheck").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    refresh = respx.post(f"{BASE}/api/auth/refresh").mock(
        return_value=httpx.Response(
            200, json={"access_token": "a2", "refresh_token": "r2", "expires_in": 60}
        )
    )
    async with RoshanClient(_login_config()) as client:
        await client.get("/api/healthcheck")
        out = await client.refresh_token()
    assert refresh.called
    assert "access_token" not in out
    assert "refresh_token" not in out
    assert out.get("expires_in") == 60


async def test_refresh_without_session_raises() -> None:
    async with RoshanClient(_login_config()) as client:
        with pytest.raises(RoshanAuthError):
            await client.refresh_token()


@respx.mock
async def test_logout_sends_refresh_token_and_clears_cache() -> None:
    respx.post(f"{BASE}/auth/glogin").mock(
        return_value=httpx.Response(
            200, json={"access_token": "a", "refresh_token": "r1"}
        )
    )
    respx.get(f"{BASE}/api/healthcheck").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    logout = respx.post(f"{BASE}/auth/glogout").mock(
        return_value=httpx.Response(200, json={"status": "ok", "message": "bye"})
    )
    async with RoshanClient(_login_config()) as client:
        await client.get("/api/healthcheck")
        result = await client.logout()
    assert result["message"] == "bye"
    import json as _json

    body = _json.loads(logout.calls[0].request.content.decode())
    assert body == {"refresh_token": "r1"}


@respx.mock
async def test_non_2xx_raises_roshan_error() -> None:
    respx.post(f"{BASE}/api/idx/index").mock(
        return_value=httpx.Response(400, json={"detail": "bad request"})
    )
    async with RoshanClient(_token_config()) as client:
        with pytest.raises(RoshanError) as excinfo:
            await client.post("/api/idx/index", json={"items": []})
    assert excinfo.value.status_code == 400
    assert excinfo.value.payload == {"detail": "bad request"}


@respx.mock
async def test_error_message_redacts_bearer_token() -> None:
    respx.get(f"{BASE}/x").mock(
        return_value=httpx.Response(
            401, json={"detail": "Bearer abc123secret invalid"}
        )
    )
    async with RoshanClient(_token_config()) as client:
        with pytest.raises(RoshanError) as excinfo:
            await client.get("/x")
    assert "abc123secret" not in str(excinfo.value)
    assert "REDACTED" in str(excinfo.value)


@respx.mock
async def test_transport_error_wrapped() -> None:
    respx.get(f"{BASE}/x").mock(side_effect=httpx.ConnectError("boom"))
    async with RoshanClient(_token_config()) as client:
        with pytest.raises(RoshanError):
            await client.get("/x")


@respx.mock
async def test_empty_body_returns_none() -> None:
    respx.delete(f"{BASE}/api/idx/delete_document").mock(
        return_value=httpx.Response(204)
    )
    async with RoshanClient(_token_config()) as client:
        result = await client.delete("/api/idx/delete_document")
    assert result is None


def test_encode_index_escapes_segment() -> None:
    assert RoshanClient.encode_index("a b/c") == "a%20b%2Fc"


@respx.mock
async def test_base_url_trailing_slash_stripped() -> None:
    cfg = InstanceConfig(base_url=f"{BASE}/", token="t")
    route = respx.get(f"{BASE}/api/healthcheck").mock(
        return_value=httpx.Response(200, json={})
    )
    async with RoshanClient(cfg) as client:
        await client.get("/api/healthcheck")
    assert route.called

"""Tests for guardrails, exec helpers, and the common tools."""

from __future__ import annotations

import httpx
import pytest
import respx

from roshan_baaz_mcp import guardrails
from roshan_baaz_mcp.guardrails import (
    GuardrailError,
    check_body_size,
    clamp_int,
    ensure_list,
    redact_payload,
    redact_token,
    validate_index,
    validate_url,
)
from roshan_baaz_mcp.tools._exec import as_dict, build_body

from .conftest import structured as _structured


def test_redact_token_header_form() -> None:
    assert "abc" not in redact_token("Authorization: Token abc123")


def test_redact_token_json_form() -> None:
    out = redact_token('{"token": "supersecret"}')
    assert "supersecret" not in out
    assert "REDACTED" in out


def test_redact_token_leaves_plain_text() -> None:
    assert redact_token("hello world") == "hello world"


def test_redact_payload_walks_nested_structures() -> None:
    payload = {
        "detail": "Token abc123secret invalid",
        "nested": [{"token": "deepsecret"}],
        "ok": 200,
    }
    out = redact_payload(payload)
    flat = str(out)
    assert "abc123secret" not in flat
    assert "deepsecret" not in flat
    assert out["ok"] == 200


def test_validate_url_accepts_https() -> None:
    assert validate_url("https://example.com/a") == "https://example.com/a"


@pytest.mark.parametrize("bad", ["", "   ", "ftp://x", "not-a-url", "/rel"])
def test_validate_url_rejects_bad(bad: str) -> None:
    with pytest.raises(GuardrailError):
        validate_url(bad)


def test_validate_index_ok() -> None:
    assert validate_index("  my-index ") == "my-index"


@pytest.mark.parametrize("bad", ["", "  ", "a/b", "a\\b"])
def test_validate_index_rejects_bad(bad: str) -> None:
    with pytest.raises(GuardrailError):
        validate_index(bad)


def test_clamp_int_uses_default_when_none() -> None:
    assert clamp_int(None, default=10, maximum=100) == 10


def test_clamp_int_bounds() -> None:
    assert clamp_int(0, default=10, minimum=1, maximum=100) == 1
    assert clamp_int(999, default=10, minimum=1, maximum=100) == 100
    assert clamp_int(50, default=10, minimum=1, maximum=100) == 50


def test_clamp_int_rejects_non_int() -> None:
    with pytest.raises(GuardrailError):
        clamp_int("abc", default=10, maximum=100)


def test_ensure_list_ok() -> None:
    assert ensure_list([1, 2], field="x") == [1, 2]


@pytest.mark.parametrize("bad", [[], "x", None, {}])
def test_ensure_list_rejects(bad: object) -> None:
    with pytest.raises(GuardrailError):
        ensure_list(bad, field="x")


def test_ensure_list_rejects_too_long() -> None:
    with pytest.raises(GuardrailError):
        ensure_list(list(range(guardrails.MAX_LIST_SIZE + 1)), field="x")


def test_check_body_size_ok() -> None:
    check_body_size({"a": "b"})


def test_check_body_size_too_big() -> None:
    big = {"content": "x" * (guardrails.MAX_BODY_BYTES + 10)}
    with pytest.raises(GuardrailError):
        check_body_size(big)


def test_build_body_drops_none() -> None:
    body = build_body(a=1, b=None, c="x")
    assert body == {"a": 1, "c": "x"}


def test_build_body_keeps_false_and_empty() -> None:
    body = build_body(smart_search=False, labels=[])
    assert body == {"smart_search": False, "labels": []}


def test_as_dict_variants() -> None:
    assert as_dict({"a": 1}) == {"a": 1}
    assert as_dict(None) == {}
    assert as_dict([1, 2]) == {"result": [1, 2]}


@respx.mock
async def test_healthcheck_tool(set_instance) -> None:
    set_instance("default", "https://baaz.test", "tok", default=True)
    respx.get("https://baaz.test/api/healthcheck").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "ok",
                "message": "Server is up and ready",
                "service": "baaz",
                "version": "1.0",
            },
        )
    )
    from roshan_baaz_mcp.server import build_server

    mcp = build_server()
    result = await mcp.call_tool("healthcheck", {})
    payload = _structured(result)
    assert payload["status"] == "ok"


@respx.mock
async def test_root_tool(set_instance) -> None:
    set_instance("default", "https://baaz.test", "tok", default=True)
    respx.get("https://baaz.test/").mock(
        return_value=httpx.Response(200, text="Baaz API!")
    )
    from roshan_baaz_mcp.server import build_server

    result = await build_server().call_tool("baaz_root", {})
    payload = _structured(result)
    assert "Baaz API" in str(payload)


@respx.mock
async def test_refresh_token_tool(set_instance) -> None:
    set_instance(
        "default", "https://baaz.test", username="u", password="p", default=True
    )
    respx.post("https://baaz.test/auth/glogin").mock(
        return_value=httpx.Response(
            200, json={"access_token": "a", "refresh_token": "r1"}
        )
    )
    respx.get("https://baaz.test/api/healthcheck").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    refresh = respx.post("https://baaz.test/api/auth/refresh").mock(
        return_value=httpx.Response(
            200, json={"access_token": "a2", "refresh_token": "r2", "expires_in": 99}
        )
    )
    from roshan_baaz_mcp.server import build_server

    result = await build_server().call_tool("baaz_refresh_token", {})
    payload = _structured(result)
    assert refresh.called
    assert payload.get("expires_in") == 99
    assert "a2" not in str(payload)
    assert "r2" not in str(payload)


@respx.mock
async def test_logout_tool(set_instance) -> None:
    set_instance(
        "default", "https://baaz.test", username="u", password="p", default=True
    )
    respx.post("https://baaz.test/auth/glogin").mock(
        return_value=httpx.Response(
            200, json={"access_token": "a", "refresh_token": "r1"}
        )
    )
    respx.get("https://baaz.test/api/healthcheck").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    respx.post("https://baaz.test/auth/glogout").mock(
        return_value=httpx.Response(200, json={"status": "ok", "message": "bye"})
    )
    from roshan_baaz_mcp.server import build_server

    result = await build_server().call_tool("baaz_logout", {})
    payload = _structured(result)
    assert payload["message"] == "bye"


async def test_list_instances_hides_secrets(set_instance) -> None:
    set_instance("primary", "https://primary.ir", "secret-token", default=True)
    set_instance(
        "secondary", "https://secondary.ir", username="svc", password="pw2"
    )
    from roshan_baaz_mcp.server import build_server

    mcp = build_server()
    result = await mcp.call_tool("list_instances", {})
    payload = _structured(result)

    assert payload["default_instance"] == "primary"
    names = {i["name"] for i in payload["instances"]}
    assert names == {"primary", "secondary"}
    assert "secret-token" not in str(payload)
    assert "pw2" not in str(payload)
    for inst in payload["instances"]:
        assert "token" not in inst
        assert "password" not in inst
        assert "username" not in inst
        assert inst["auth"] in ("token", "login", "none")


async def test_healthcheck_unknown_instance_errors(set_instance) -> None:
    set_instance("primary", "https://primary.ir", "tok", default=True)
    from roshan_baaz_mcp.server import build_server

    mcp = build_server()
    result = await mcp.call_tool("healthcheck", {"instance": "ghost"})
    payload = _structured(result)
    assert payload["error_type"] == "configuration_error"
    assert "ghost" in payload["error"]

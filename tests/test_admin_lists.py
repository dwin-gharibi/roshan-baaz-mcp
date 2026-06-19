"""Tests for the analytics/admin and whitelist/blacklist tools."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from roshan_baaz_mcp.server import build_server

from .conftest import structured

BASE = "https://baaz.test"


@pytest.fixture
def server(set_instance):
    set_instance("default", BASE, "tok", default=True)
    return build_server()


async def _call(server, name: str, args: dict) -> dict:
    return structured(await server.call_tool(name, args))


def _sent_body(route) -> dict:
    return json.loads(route.calls[0].request.content.decode())


@respx.mock
async def test_stats(server) -> None:
    respx.get(f"{BASE}/api/mydocs/stats").mock(
        return_value=httpx.Response(200, json={"document": 1254, "article": 30})
    )
    result = await _call(server, "baaz_stats", {"index": "mydocs"})
    assert result["document"] == 1254


@respx.mock
async def test_retrieve_sources(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/document/sources").mock(
        return_value=httpx.Response(200, json={"sources": [{"id": "s1"}]})
    )
    result = await _call(
        server,
        "baaz_retrieve_sources",
        {"index": "mydocs", "types": "document", "doc": {"content": "x"}},
    )
    assert result["sources"][0]["id"] == "s1"
    assert _sent_body(route)["doc"] == {"content": "x"}


@respx.mock
async def test_retrieve_sources_disabled_surfaces_api_error(server) -> None:
    respx.post(f"{BASE}/api/mydocs/document/sources").mock(
        return_value=httpx.Response(404, json={"detail": "feature disabled"})
    )
    result = await _call(
        server,
        "baaz_retrieve_sources",
        {"index": "mydocs", "types": "document", "doc": {"content": "x"}},
    )
    assert result["error_type"] == "api_error"
    assert result["status_code"] == 404


async def test_retrieve_sources_empty_doc_is_validation_error(server) -> None:
    result = await _call(
        server,
        "baaz_retrieve_sources",
        {"index": "mydocs", "types": "document", "doc": {}},
    )
    assert result["error_type"] == "validation_error"


@respx.mock
async def test_extract_keyterms(server) -> None:
    route = respx.get(f"{BASE}/api/mydocs/document/content/keyterms").mock(
        return_value=httpx.Response(200, json={"keyterms": ["نام"]})
    )
    result = await _call(
        server,
        "baaz_extract_keyterms",
        {
            "index": "mydocs",
            "types": "document",
            "field": "content",
            "text": "متن نمونه",
        },
    )
    assert result["keyterms"] == ["نام"]
    assert route.calls[0].request.url.params["text"] == "متن نمونه"


@respx.mock
async def test_extract_keyterms_disabled_surfaces_api_error(server) -> None:
    respx.get(f"{BASE}/api/mydocs/document/content/keyterms").mock(
        return_value=httpx.Response(405, json={"detail": "disabled"})
    )
    result = await _call(
        server,
        "baaz_extract_keyterms",
        {"index": "mydocs", "types": "document", "field": "content", "text": "x"},
    )
    assert result["error_type"] == "api_error"
    assert result["status_code"] == 405


@respx.mock
async def test_add_whitelists(server) -> None:
    route = respx.post(f"{BASE}/api/add_whitelists").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    await _call(server, "baaz_add_whitelists", {"whitelists": ["alpha", "beta"]})
    assert _sent_body(route) == {"whitelists": ["alpha", "beta"]}


@respx.mock
async def test_get_whitelists(server) -> None:
    respx.get(f"{BASE}/api/whitelists").mock(
        return_value=httpx.Response(200, json={"whitelists": ["alpha"]})
    )
    result = await _call(server, "baaz_get_whitelists", {})
    assert result["whitelists"] == ["alpha"]


@respx.mock
async def test_remove_whitelists(server) -> None:
    route = respx.post(f"{BASE}/api/remove_whitelists").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    await _call(server, "baaz_remove_whitelists", {"whitelists": ["alpha"]})
    assert _sent_body(route) == {"whitelists": ["alpha"]}


async def test_add_whitelists_empty_is_validation_error(server) -> None:
    result = await _call(server, "baaz_add_whitelists", {"whitelists": []})
    assert result["error_type"] == "validation_error"


@respx.mock
async def test_add_blacklists(server) -> None:
    route = respx.post(f"{BASE}/api/add_blacklists").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    await _call(server, "baaz_add_blacklists", {"blacklists": ["و", "از"]})
    assert _sent_body(route) == {"blacklists": ["و", "از"]}


@respx.mock
async def test_get_blacklists(server) -> None:
    respx.get(f"{BASE}/api/blacklists").mock(
        return_value=httpx.Response(200, json={"blacklists": ["و"]})
    )
    result = await _call(server, "baaz_get_blacklists", {})
    assert result["blacklists"] == ["و"]


@respx.mock
async def test_remove_blacklists(server) -> None:
    route = respx.post(f"{BASE}/api/remove_blacklists").mock(
        return_value=httpx.Response(200, json={"status": "ok"})
    )
    await _call(server, "baaz_remove_blacklists", {"blacklists": ["و"]})
    assert _sent_body(route) == {"blacklists": ["و"]}

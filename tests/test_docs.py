"""Tests for the catalog and the ``roshan_baaz_docs`` meta tool."""

from __future__ import annotations

from roshan_baaz_mcp import catalog
from roshan_baaz_mcp.server import build_server

from .conftest import structured

CATALOG_NAMES = {t["name"] for t in catalog.TOOLS}


def test_catalog_service_metadata() -> None:
    assert catalog.SERVICE["name"] == "Baaz"
    assert catalog.SERVICE["persian_name"] == "باز"
    assert catalog.SERVICE["default_base_url"] == "https://baaz.roshan-ai.ir"
    assert "Bearer" in catalog.SERVICE["auth"]


async def test_catalog_matches_registered_tools() -> None:
    tools = await build_server().list_tools()
    registered = {t.name for t in tools}
    assert registered == CATALOG_NAMES


def test_catalog_covers_full_surface() -> None:
    assert len(CATALOG_NAMES) >= 30
    for required in (
        "baaz_keyword_search",
        "baaz_semantic_search",
        "baaz_content_search",
        "baaz_more_like_this",
        "baaz_add_whitelists",
        "baaz_get_blacklists",
        "baaz_logout",
        "baaz_refresh_token",
        "baaz_delete_index",
    ):
        assert required in CATALOG_NAMES


def test_catalog_tool_by_name() -> None:
    tool = catalog.tool_by_name("baaz_semantic_search")
    assert tool is not None
    assert tool["endpoint"] == "/api/{index}/{types}/semantic_query"
    assert catalog.tool_by_name("nope") is None


async def test_docs_tool_overview() -> None:
    result = structured(await build_server().call_tool("roshan_baaz_docs", {}))
    assert result["service"]["name"] == "Baaz"
    assert "docs.roshan-ai.ir" in result["docs_url"]
    names = {t["name"] for t in result["tools"]}
    assert names == CATALOG_NAMES


async def test_docs_tool_single_topic() -> None:
    result = structured(
        await build_server().call_tool(
            "roshan_baaz_docs", {"topic": "baaz_index"}
        )
    )
    assert result["tool"]["name"] == "baaz_index"
    assert "docs.roshan-ai.ir" in result["docs_url"]


async def test_docs_tool_unknown_topic() -> None:
    result = structured(
        await build_server().call_tool(
            "roshan_baaz_docs", {"topic": "zzz-nope"}
        )
    )
    assert result["error_type"] == "validation_error"
    assert "zzz-nope" in result["error"]

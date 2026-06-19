"""Tests for server assembly and tool registration."""

from __future__ import annotations

from roshan_baaz_mcp import __version__, build_server
from roshan_baaz_mcp import catalog

NO_INSTANCE = {"roshan_baaz_docs", "list_instances"}
CATALOG_NAMES = {t["name"] for t in catalog.TOOLS}


def test_version() -> None:
    assert __version__ == "0.2.0"


def test_server_name() -> None:
    assert build_server().name == "roshan-baaz-mcp"


async def test_all_catalog_tools_registered() -> None:
    tools = await build_server().list_tools()
    names = {t.name for t in tools}
    assert names == CATALOG_NAMES
    assert len(tools) == len(CATALOG_NAMES)
    assert len(tools) >= 30


async def test_every_tool_has_description_and_instance() -> None:
    tools = await build_server().list_tools()
    for tool in tools:
        assert tool.description and tool.description.strip(), (
            f"{tool.name} missing description"
        )
        props = (tool.inputSchema or {}).get("properties", {})
        if tool.name in NO_INSTANCE:
            assert "instance" not in props, (
                f"{tool.name} should not take instance"
            )
        else:
            assert "instance" in props, f"{tool.name} missing instance param"

from __future__ import annotations

import asyncio

from roshan_baaz_mcp import catalog
from roshan_baaz_mcp.server import build_server

NO_INSTANCE = {"list_instances", "roshan_baaz_docs"}


async def _run() -> None:
    server = build_server()
    tools = await server.list_tools()
    names = {t.name for t in tools}

    catalog_names = {t["name"] for t in catalog.TOOLS}
    assert names == catalog_names, (
        f"tool set vs catalog mismatch: "
        f"missing_from_server={catalog_names - names}, "
        f"missing_from_catalog={names - catalog_names}"
    )

    for tool in tools:
        assert tool.description and tool.description.strip(), (
            f"tool {tool.name!r} has an empty description"
        )
        props = (tool.inputSchema or {}).get("properties", {})
        if tool.name in NO_INSTANCE:
            assert "instance" not in props, (
                f"local tool {tool.name!r} should not take an 'instance' arg"
            )
        else:
            assert "instance" in props, (
                f"tool {tool.name!r} is missing the 'instance' parameter"
            )

    print(
        f"OK: {len(tools)} tools registered, all described, "
        f"instance args present, catalog in sync."
    )


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()

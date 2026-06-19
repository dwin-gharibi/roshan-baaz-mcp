from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from .. import catalog


def register(mcp: FastMCP) -> None:
    """Register the docs tool on ``mcp``."""

    @mcp.tool()
    async def roshan_baaz_docs(topic: str | None = None) -> dict[str, Any]:
        """Return offline documentation about Baaz and this server's tools.

        Persian purpose: راهنمای سرویس باز و ابزارها. Use this to learn what
        Baaz does and how each tool maps to the underlying API, without making
        any network call. Links point to https://docs.roshan-ai.ir.

        Args:
            topic: Optional tool name (e.g. ``baaz_semantic_search``) to fetch
                docs for a single tool. When omitted, returns the service
                overview plus the full tool list.

        Returns:
            A dict with service metadata and matching tool documentation.
        """
        docs_url = catalog.DOCS_BASE_URL

        if topic:
            tool = catalog.tool_by_name(topic)
            if tool is None:
                known = ", ".join(t["name"] for t in catalog.TOOLS)
                return {
                    "error": f"Unknown topic '{topic}'. Known tools: {known}.",
                    "error_type": "validation_error",
                }
            return {
                "service": catalog.SERVICE["name"],
                "docs_url": docs_url,
                "tool": tool,
            }

        return {
            "service": catalog.SERVICE,
            "docs_url": docs_url,
            "tools": catalog.TOOLS,
        }

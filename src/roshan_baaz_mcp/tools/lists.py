from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from ..client import RoshanClient
from ..guardrails import ensure_list
from ._base import run_with_client
from ._exec import as_dict, build_body, require_text


def _string_list(value: Any, *, field: str) -> list[str]:
    """Validate ``value`` is a non-empty list of non-empty strings."""
    items = ensure_list(value, field=field)
    return [require_text(item, field=f"{field}[]") for item in items]


def register(mcp: FastMCP) -> None:
    """Register the whitelist/blacklist tools on ``mcp``."""

    @mcp.tool()
    async def baaz_add_whitelists(
        whitelists: list[str],
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Add terms to the global whitelist.

        Persian purpose: افزودن واژه‌ها به فهرست سفید. Maps to
        ``POST /api/add_whitelists`` with ``{whitelists: [...]}``.

        Args:
            whitelists: Terms to whitelist (non-empty list of strings).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            The server's confirmation payload.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            terms = _string_list(whitelists, field="whitelists")
            body = build_body(whitelists=terms)
            return as_dict(await client.post("/api/add_whitelists", json=body))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_get_whitelists(instance: str | None = None) -> dict[str, Any]:
        """Return the current global whitelist.

        Persian purpose: دریافت فهرست سفید. Maps to ``GET /api/whitelists``.

        Args:
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{whitelists: [...]}``.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            return as_dict(await client.get("/api/whitelists"))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_remove_whitelists(
        whitelists: list[str],
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Remove terms from the global whitelist.

        Persian purpose: حذف واژه‌ها از فهرست سفید. Maps to
        ``POST /api/remove_whitelists`` with ``{whitelists: [...]}``.

        Args:
            whitelists: Terms to remove (non-empty list of strings).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            The server's confirmation payload.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            terms = _string_list(whitelists, field="whitelists")
            body = build_body(whitelists=terms)
            return as_dict(await client.post("/api/remove_whitelists", json=body))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_add_blacklists(
        blacklists: list[str],
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Add stop words to the global blacklist.

        Persian purpose: افزودن واژه‌های توقف به فهرست سیاه. Maps to
        ``POST /api/add_blacklists`` with ``{blacklists: [...]}``.

        Args:
            blacklists: Stop words to blacklist (non-empty list of strings).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            The server's confirmation payload.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            terms = _string_list(blacklists, field="blacklists")
            body = build_body(blacklists=terms)
            return as_dict(await client.post("/api/add_blacklists", json=body))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_get_blacklists(instance: str | None = None) -> dict[str, Any]:
        """Return the current global blacklist (stop words).

        Persian purpose: دریافت فهرست سیاه. Maps to ``GET /api/blacklists``.

        Args:
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{blacklists: [...]}``.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            return as_dict(await client.get("/api/blacklists"))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_remove_blacklists(
        blacklists: list[str],
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Remove stop words from the global blacklist.

        Persian purpose: حذف واژه‌ها از فهرست سیاه. Maps to
        ``POST /api/remove_blacklists`` with ``{blacklists: [...]}``.

        Args:
            blacklists: Stop words to remove (non-empty list of strings).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            The server's confirmation payload.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            terms = _string_list(blacklists, field="blacklists")
            body = build_body(blacklists=terms)
            return as_dict(await client.post("/api/remove_blacklists", json=body))

        return await run_with_client(instance, _call)

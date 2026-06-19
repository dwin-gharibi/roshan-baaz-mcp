from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from ..client import RoshanClient
from ..guardrails import GuardrailError, validate_index
from ._base import run_with_client
from ._exec import as_dict, build_body, index_types_path, require_text


def register(mcp: FastMCP) -> None:
    """Register the analytics/admin tools on ``mcp``."""

    @mcp.tool()
    async def baaz_stats(
        index: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Return document counts (by type) for a Baaz index.

        Persian purpose: دریافت آمار نمایه. Maps to ``GET /api/{index}/stats``.

        Args:
            index: Name of the index to inspect.
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{type: count, ...}`` document counts keyed by document type.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            idx = validate_index(index)
            path = f"/api/{client.encode_index(idx)}/stats"
            return as_dict(await client.get(path))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_retrieve_sources(
        index: str,
        types: str,
        doc: dict[str, Any],
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Retrieve likely sources for a document (plagiarism / provenance).

        Persian purpose: یافتن منابع احتمالی یک سند. CONDITIONAL: only available
        when the deployment sets ``ENABLE_SOURCE_RETRIEVAL=true``; otherwise the
        server returns an error which is surfaced as ``api_error``. Maps to
        ``POST /api/{index}/{types}/sources``.

        Args:
            index: Name of the index to search.
            types: Document type path segment (join multiple with ``|``).
            doc: The document object to find sources for (required).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{sources: [...]}`` (or an ``api_error`` if the feature is disabled).
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            if not isinstance(doc, dict) or not doc:
                raise GuardrailError("doc must be a non-empty object.")
            body = build_body(doc=doc)
            path = index_types_path(index, types, "sources")
            return as_dict(await client.post(path, json=body))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_extract_keyterms(
        index: str,
        types: str,
        field: str,
        text: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Extract key terms from text using a Baaz index's model.

        Persian purpose: استخراج عبارت‌های کلیدی از متن. CONDITIONAL: only
        available when the deployment sets ``ENABLE_KEYTERMS_EXTRACTION=true``;
        otherwise the server returns an error surfaced as ``api_error``. Maps to
        ``GET /api/{index}/{types}/{field}/keyterms?text=...``.

        Args:
            index: Name of the index whose model to use.
            types: Document type path segment (join multiple with ``|``).
            field: The field whose analyzer/model extracts the key terms.
            text: The text to extract key terms from (required).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{keyterms: [...]}`` (or an ``api_error`` if the feature is
            disabled).
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            fld = require_text(field, field="field")
            value = require_text(text, field="text")
            path = index_types_path(index, types, fld, "keyterms")
            return as_dict(await client.get(path, params={"text": value}))

        return await run_with_client(instance, _call)

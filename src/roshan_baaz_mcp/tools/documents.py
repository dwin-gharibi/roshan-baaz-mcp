from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from ..client import RoshanClient
from ..guardrails import (
    GuardrailError,
    MAX_PAGE_SIZE,
    clamp_int,
    ensure_list,
    validate_index,
    validate_url,
)
from ._base import run_with_client
from ._exec import (
    as_dict,
    build_body,
    index_types_path,
    require_text,
)


def register(mcp: FastMCP) -> None:
    """Register the document-management tools on ``mcp``."""

    @mcp.tool()
    async def baaz_index(
        index: str,
        items: list[dict[str, Any]],
        update: bool = False,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Index (or update) one or more documents into a Baaz index.

        Persian purpose: افزودن و نمایه‌سازی اسناد فارسی. Each document is split
        into chunks and embedded. Maps to ``POST /api/{index}/index`` (create) or
        ``PUT /api/{index}/index`` when ``update=True``.

        Args:
            index: Name of the target index (URL path segment).
            items: Documents to index. Each item needs ``id`` and ``content``
                (``content`` is required for create/POST) and may include
                ``type`` (default ``document``), ``url``, ``title``,
                ``labels`` (array or string), and ``importance`` (default 1).
                The first item may also carry index-level settings:
                ``chunk_size``, ``chunk_overlap``, ``embedding_api_url``,
                ``embedding_api_key``, ``embedding_model``,
                ``embedding_priority`` (default 5), and ``permissions``.
            update: When True, send ``PUT`` to update existing documents instead
                of creating them.
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{ids, indexing_results: {successful, failed, errors}}``.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            idx = validate_index(index)
            docs = ensure_list(items, field="items")
            for i, item in enumerate(docs):
                if not isinstance(item, dict):
                    raise GuardrailError(f"items[{i}] must be an object.")
            body = build_body(items=docs)
            path = f"/api/{client.encode_index(idx)}/index"
            method = client.put if update else client.post
            return as_dict(await method(path, json=body))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_document_status(
        index: str,
        document_urls: list[str] | None = None,
        document_ids: list[str] | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Check whether documents already exist in a Baaz index.

        Persian purpose: بررسی وضعیت نمایه‌سازی اسناد. Provide ``document_urls``
        and/or ``document_ids`` (at least one is required). Maps to
        ``POST /api/{index}/document_status``.

        Args:
            index: Name of the index to query.
            document_urls: Document URLs to check for existence.
            document_ids: Document ids to check for existence.
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{total_documents, documents: {id_or_url: bool}}``.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            idx = validate_index(index)
            if not document_urls and not document_ids:
                raise GuardrailError(
                    "Provide at least one of document_urls or document_ids."
                )
            urls: list[str] | None = None
            if document_urls:
                urls = ensure_list(document_urls, field="document_urls")
                urls = [validate_url(u, field="document_urls[]") for u in urls]
            ids: list[str] | None = None
            if document_ids:
                ids = ensure_list(document_ids, field="document_ids")
                ids = [require_text(d, field="document_ids[]") for d in ids]
            body = build_body(document_urls=urls, document_ids=ids)
            path = f"/api/{client.encode_index(idx)}/document_status"
            return as_dict(await client.post(path, json=body))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_document_details(
        index: str,
        document_id: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Fetch deep chunk/processing details for one document.

        Persian purpose: جزئیات پردازش و قطعه‌بندی یک سند. Maps to
        ``GET /api/{index}/document_details?document_id=...``.

        Args:
            index: Name of the index containing the document.
            document_id: The document id to inspect (required).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            A dict with the document's chunks and processing metadata.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            idx = validate_index(index)
            doc_id = require_text(document_id, field="document_id")
            path = f"/api/{client.encode_index(idx)}/document_details"
            return as_dict(
                await client.get(path, params={"document_id": doc_id})
            )

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_list_documents(
        index: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """List all documents stored in a Baaz index.

        Persian purpose: فهرست همهٔ اسناد یک نمایه. Maps to
        ``GET /api/documents/{index}``.

        Args:
            index: Name of the index whose documents should be listed.
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            A dict (or wrapped list) of the documents in the index.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            idx = validate_index(index)
            path = f"/api/documents/{client.encode_index(idx)}"
            return as_dict(await client.get(path))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_view_document(
        index: str,
        types: str,
        id: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Retrieve a full document (text + first-level metadata) by id.

        Persian purpose: مشاهده کامل یک سند بر اساس شناسه. Maps to
        ``GET /api/{index}/{types}/view?id=...``.

        Args:
            index: Name of the index containing the document.
            types: Document type path segment (join multiple with ``|``).
            id: The document id to retrieve (required).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{id, body, time, type, title, url, description, labels}``.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            doc_id = require_text(id, field="id")
            path = index_types_path(index, types, "view")
            return as_dict(await client.get(path, params={"id": doc_id}))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_delete_document(
        index: str,
        doc_id: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Delete a single document (and its chunks) from all backends.

        Persian purpose: حذف یک سند و قطعه‌های آن از همهٔ پایگاه‌ها. Maps to
        ``DELETE /api/{index}/delete_document`` with ``{doc_id}``.

        Args:
            index: Name of the index to modify.
            doc_id: Id of the document to remove (required).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{index, doc_id, elasticsearch, weaviate, status}``.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            idx = validate_index(index)
            did = require_text(doc_id, field="doc_id")
            body = build_body(doc_id=did)
            path = f"/api/{client.encode_index(idx)}/delete_document"
            return as_dict(await client.delete(path, json=body))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_delete_index(
        index: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Whole-index deletion — DISABLED by the server for safety.

        Persian purpose: حذف کامل نمایه (غیرفعال). The Baaz server intentionally
        disables ``DELETE /api/{index}/delete_index``, so this tool does NOT call
        the API. To remove data, delete documents individually with
        ``baaz_delete_document``.

        Args:
            index: Name of the index (used only in the returned message).
            instance: Accepted for interface symmetry; unused.

        Returns:
            ``{error, error_type, hint}`` explaining the operation is disabled.
        """
        idx = index.strip() if isinstance(index, str) else index
        return {
            "error": (
                f"Whole-index deletion is disabled by the Baaz server for "
                f"index '{idx}'. This tool does not call the destructive "
                f"DELETE /api/{{index}}/delete_index endpoint."
            ),
            "error_type": "disabled",
            "hint": "Use baaz_delete_document to remove documents one at a time.",
        }

    @mcp.tool()
    async def baaz_similar_documents(
        index: str,
        document_id: str,
        page: int = 1,
        page_size: int = 10,
        filter: dict[str, Any] | None = None,
        type: str | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Find documents similar to a given document (TF-IDF).

        Persian purpose: یافتن اسناد مشابه با یک سند مرجع. Maps to
        ``POST /api/{index}/similar/documents``.

        Args:
            index: Name of the index to search.
            document_id: The reference document id (required).
            page: Page number, 1-based (default 1).
            page_size: Results per page (1-100, default 10).
            filter: Optional filter object (keys such as ``type``,
                ``from_date``, ``to_date``, ``labels``).
            type: Optional document type to restrict the search to.
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{document_id, similar_documents: [...], total_results, page,
            page_size}``.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            idx = validate_index(index)
            doc_id = require_text(document_id, field="document_id")
            body = build_body(
                document_id=doc_id,
                page=clamp_int(page, default=1, maximum=1_000_000),
                page_size=clamp_int(
                    page_size, default=10, maximum=MAX_PAGE_SIZE
                ),
                filter=filter,
                type=type,
            )
            path = f"/api/{client.encode_index(idx)}/similar/documents"
            return as_dict(await client.post(path, json=body))

        return await run_with_client(instance, _call)

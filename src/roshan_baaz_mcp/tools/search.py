from __future__ import annotations
from typing import Any
from mcp.server.fastmcp import FastMCP

from ..client import RoshanClient
from ..guardrails import (
    GuardrailError,
    MAX_CHUNKS_PER_DOC,
    MAX_LIST_SIZE,
    MAX_PAGE_SIZE,
    clamp_int,
    validate_index,
)
from ._base import run_with_client
from ._exec import as_dict, build_body, index_types_path, require_text

_SEARCH_METHODS = ("bm25", "vector", "hybrid")


def register(mcp: FastMCP) -> None:
    """Register all Baaz search tools on ``mcp``."""

    @mcp.tool()
    async def baaz_keyword_search(
        index: str,
        types: str,
        text: str,
        labels: list[str] | None = None,
        fields: str = "title",
        include_fields: list[str] | None = None,
        from_: int = 0,
        size: int = 10,
        from_date: str | None = None,
        to_date: str | None = None,
        ids: list[str] | None = None,
        fragment_size: int = 150,
        number_of_fragments: int = 5,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Run a keyword (Elasticsearch) search over a Baaz index.

        Persian purpose: جستجوی کلیدواژه‌ای در اسناد. Maps to
        ``POST /api/{index}/{types}/query``.

        Args:
            index: Name of the index to search.
            types: Document type path segment (join multiple with ``|``).
            text: The query text (required).
            labels: Restrict to documents carrying these labels.
            fields: Field(s) to match against (default ``title``).
            include_fields: Fields to include in each returned hit.
            from_: Offset of the first result (default 0).
            size: Max number of results to return (1-100, default 10).
            from_date: ISO date lower bound for document time.
            to_date: ISO date upper bound for document time.
            ids: Restrict the search to these document ids.
            fragment_size: Highlight fragment length in characters (default 150).
            number_of_fragments: Max highlight fragments per hit (default 5).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{results: [...], total, ...}`` with highlighted fragments.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            query = require_text(text, field="text")
            body = build_body(
                text=query,
                labels=labels,
                fields=fields,
                include_fields=include_fields,
                **{"from": clamp_int(from_, default=0, minimum=0, maximum=1_000_000)},
                size=clamp_int(size, default=10, maximum=MAX_LIST_SIZE),
                from_date=from_date,
                to_date=to_date,
                ids=ids,
                fragment_size=clamp_int(
                    fragment_size, default=150, minimum=1, maximum=10_000
                ),
                number_of_fragments=clamp_int(
                    number_of_fragments, default=5, minimum=0, maximum=100
                ),
            )
            path = index_types_path(index, types, "query")
            return as_dict(await client.post(path, json=body))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_semantic_search(
        index: str,
        types: str,
        text: str,
        size: int = 10,
        chunks_per_doc: int = 5,
        search_fields: list[str] | None = None,
        search_method: str = "hybrid",
        similarity_threshold: float = 0.6,
        smart_search: bool = False,
        count_the_documents: bool = False,
        doc_count_growth_factor: int = 10,
        mode: str = "default",
        graphql: str | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Run a semantic / hybrid search (Weaviate) over a Baaz index.

        Persian purpose: جستجوی معنایی و ترکیبی در اسناد فارسی. Returns matching
        documents with their most relevant chunks ranked by score. Maps to
        ``POST /api/{index}/{types}/semantic_query``.

        Args:
            index: Name of the index to search.
            types: Document type path segment (join multiple with ``|``).
            text: The natural-language query text (required).
            size: Max number of documents to return (1-100, default 10).
            chunks_per_doc: Max chunks returned per document (1-50, default 5).
            search_fields: Fields to search within (default ``["content"]``).
            search_method: Ranking method: ``bm25``, ``vector``, or ``hybrid``
                (default ``hybrid``).
            similarity_threshold: Minimum similarity score 0..1 (default 0.6).
            smart_search: Enable smart query expansion (default False).
            count_the_documents: Also return a total document count
                (default False).
            doc_count_growth_factor: Over-fetch multiplier used when counting
                documents (default 10).
            mode: Response mode; ``default`` or ``graphql_raw`` (default
                ``default``).
            graphql: Raw GraphQL query string (used when ``mode='graphql_raw'``).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{results: [...], total, query_time_ms}`` (or a raw GraphQL result).
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            query = require_text(text, field="text")
            method = search_method.lower().strip() if search_method else "hybrid"
            if method not in _SEARCH_METHODS:
                raise GuardrailError(
                    f"search_method must be one of {_SEARCH_METHODS}, "
                    f"got {search_method!r}."
                )
            try:
                threshold = float(similarity_threshold)
            except (TypeError, ValueError) as exc:
                raise GuardrailError(
                    "similarity_threshold must be a number between 0 and 1."
                ) from exc
            threshold = max(0.0, min(1.0, threshold))
            body = build_body(
                text=query,
                mode=mode,
                graphql=graphql,
                size=clamp_int(size, default=10, maximum=MAX_LIST_SIZE),
                chunks_per_doc=clamp_int(
                    chunks_per_doc, default=5, maximum=MAX_CHUNKS_PER_DOC
                ),
                search_fields=search_fields,
                search_method=method,
                similarity_threshold=threshold,
                smart_search=smart_search,
                count_the_documents=count_the_documents,
                doc_count_growth_factor=clamp_int(
                    doc_count_growth_factor, default=10, minimum=1, maximum=1000
                ),
            )
            path = index_types_path(index, types, "semantic_query")
            return as_dict(await client.post(path, json=body))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_search_documents(
        index: str,
        query: str,
        page: int = 0,
        page_size: int = 10,
        limit: int = 10,
        alpha: float = 0.5,
        from_date: str | None = None,
        to_date: str | None = None,
        ids: list[str] | None = None,
        labels: list[str] | None = None,
        types: list[str] | None = None,
        search_fields: list[str] | None = None,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Search parent documents with a hybrid (alpha-weighted) query.

        Persian purpose: جستجوی اسناد والد به‌صورت ترکیبی. Maps to
        ``POST /api/{index}/search``.

        Args:
            index: Name of the index to search.
            query: The query text (required).
            page: Page number, 0-based (default 0).
            page_size: Results per page (1-100, default 10).
            limit: Overall result limit (default 10).
            alpha: Hybrid weighting between keyword (0) and vector (1); default
                0.5.
            from_date: ISO date lower bound for document time.
            to_date: ISO date upper bound for document time.
            ids: Restrict to these document ids.
            labels: Restrict to documents carrying these labels.
            types: Restrict to these document types.
            search_fields: Fields to search within.
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{results: [...], total, page, page_size}``.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            idx = validate_index(index)
            q = require_text(query, field="query")
            try:
                a = max(0.0, min(1.0, float(alpha)))
            except (TypeError, ValueError) as exc:
                raise GuardrailError("alpha must be a number between 0 and 1.") from exc
            body = build_body(
                query=q,
                page=clamp_int(page, default=0, minimum=0, maximum=1_000_000),
                page_size=clamp_int(page_size, default=10, maximum=MAX_PAGE_SIZE),
                limit=clamp_int(limit, default=10, maximum=MAX_LIST_SIZE),
                alpha=a,
                from_date=from_date,
                to_date=to_date,
                ids=ids,
                labels=labels,
                types=types,
                search_fields=search_fields,
            )
            path = f"/api/{client.encode_index(idx)}/search"
            return as_dict(await client.post(path, json=body))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_content_search(
        index: str,
        query: str,
        include_document_data: bool = False,
        page: int = 0,
        page_size: int = 10,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Search at the chunk (content) level within a Baaz index.

        Persian purpose: جستجو در سطح قطعه‌های محتوا. Maps to
        ``POST /api/{index}/content-search``.

        Args:
            index: Name of the index to search.
            query: The query text (required).
            include_document_data: Include parent-document fields with each
                chunk hit (default False).
            page: Page number, 0-based (default 0).
            page_size: Results per page (1-100, default 10).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{results: [...], total, page, page_size}`` of chunk matches.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            idx = validate_index(index)
            q = require_text(query, field="query")
            body = build_body(
                query=q,
                include_document_data=include_document_data,
                page=clamp_int(page, default=0, minimum=0, maximum=1_000_000),
                page_size=clamp_int(page_size, default=10, maximum=MAX_PAGE_SIZE),
            )
            path = f"/api/{client.encode_index(idx)}/content-search"
            return as_dict(await client.post(path, json=body))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_more_like_this(
        index: str,
        types: str,
        field_name: str,
        sample_text: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Find documents similar to a sample of text (More-Like-This).

        Persian purpose: یافتن اسناد مشابه با یک نمونه متن. The request body uses
        the field name as the key: ``{<field_name>: <sample_text>}``. Maps to
        ``POST /api/{index}/{types}/similars``.

        Args:
            index: Name of the index to search.
            types: Document type path segment (join multiple with ``|``).
            field_name: Document field to compare against (becomes the body key).
            sample_text: The sample text to find similar documents for.
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{results: [...], total}`` of similar documents.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            field = require_text(field_name, field="field_name")
            sample = require_text(sample_text, field="sample_text")
            body = build_body(**{field: sample})
            path = index_types_path(index, types, "similars")
            return as_dict(await client.post(path, json=body))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_complete(
        index: str,
        types: str,
        text: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Autocomplete a partial query against a Baaz index.

        Persian purpose: تکمیل خودکار عبارت جستجو. Maps to
        ``GET /api/{index}/{types}/complete?text=...``.

        Args:
            index: Name of the index to query.
            types: Document type path segment (join multiple with ``|``).
            text: The partial text to complete (required).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{completions: [...]}`` (shape depends on the deployment).
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            value = require_text(text, field="text")
            path = index_types_path(index, types, "complete")
            return as_dict(await client.get(path, params={"text": value}))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_suggest(
        index: str,
        types: str,
        text: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Get search-term suggestions for a query.

        Persian purpose: پیشنهاد عبارت‌های جستجو. Maps to
        ``GET /api/{index}/{types}/suggest?text=...``.

        Args:
            index: Name of the index to query.
            types: Document type path segment (join multiple with ``|``).
            text: The text to get suggestions for (required).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{suggestions: [...]}`` (shape depends on the deployment).
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            value = require_text(text, field="text")
            path = index_types_path(index, types, "suggest")
            return as_dict(await client.get(path, params={"text": value}))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_analyze(
        index: str,
        types: str,
        text: str,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Tokenize / analyze text using the index's analyzer.

        Persian purpose: تحلیل و توکن‌سازی متن. Maps to
        ``GET /api/{index}/{types}/analyze?text=...``.

        Args:
            index: Name of the index whose analyzer to use.
            types: Document type path segment (join multiple with ``|``).
            text: The text to analyze (required).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            ``{tokens: [...]}`` produced by the analyzer.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            value = require_text(text, field="text")
            path = index_types_path(index, types, "analyze")
            return as_dict(await client.get(path, params={"text": value}))

        return await run_with_client(instance, _call)

    @mcp.tool()
    async def baaz_search(
        index: str,
        text: str,
        method: str = "semantic",
        types: str = "document",
        size: int = 10,
        instance: str | None = None,
    ) -> dict[str, Any]:
        """Convenience wrapper that picks a Baaz search endpoint by ``method``.

        Persian purpose: جستجوی ساده با انتخاب روش. A thin shortcut over the
        specialized search tools for the common case:

        * ``semantic`` / ``hybrid`` / ``vector`` / ``bm25`` →
          ``baaz_semantic_search`` (``search_method`` set accordingly);
        * ``keyword`` → ``baaz_keyword_search``;
        * ``parent`` / ``documents`` → ``baaz_search_documents``;
        * ``content`` / ``chunks`` → ``baaz_content_search``.

        Args:
            index: Name of the index to search.
            text: The query text (required).
            method: One of semantic/hybrid/vector/bm25/keyword/parent/content.
            types: Document type path segment for the methods that need it.
            size: Max results to return (1-100, default 10).
            instance: Configured Baaz instance to use (default when omitted).

        Returns:
            The parsed response of whichever search endpoint was chosen.
        """

        async def _call(client: RoshanClient) -> dict[str, Any]:
            query = require_text(text, field="text")
            chosen = (method or "semantic").lower().strip()
            capped = clamp_int(size, default=10, maximum=MAX_LIST_SIZE)
            if chosen in ("semantic", "hybrid", "vector", "bm25"):
                search_method = "hybrid" if chosen == "semantic" else chosen
                body = build_body(
                    text=query,
                    mode="default",
                    size=capped,
                    search_method=search_method,
                )
                path = index_types_path(index, types, "semantic_query")
                return as_dict(await client.post(path, json=body))
            if chosen == "keyword":
                body = build_body(text=query, size=capped)
                path = index_types_path(index, types, "query")
                return as_dict(await client.post(path, json=body))
            if chosen in ("parent", "documents"):
                idx = validate_index(index)
                body = build_body(query=query, limit=capped, page_size=capped)
                return as_dict(
                    await client.post(f"/api/{client.encode_index(idx)}/search", json=body)
                )
            if chosen in ("content", "chunks"):
                idx = validate_index(index)
                body = build_body(query=query, page_size=capped)
                return as_dict(
                    await client.post(
                        f"/api/{client.encode_index(idx)}/content-search", json=body
                    )
                )
            raise GuardrailError(
                "method must be one of: semantic, hybrid, vector, bm25, "
                f"keyword, parent, content; got {method!r}."
            )

        return await run_with_client(instance, _call)

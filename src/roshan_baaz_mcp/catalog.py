from __future__ import annotations

from typing import TypedDict

DOCS_BASE_URL = "https://docs.roshan-ai.ir"
DEFAULT_BASE_URL = "https://baaz.roshan-ai.ir"


class ToolDoc(TypedDict):
    """Documentation metadata for a single tool."""

    name: str
    method: str
    endpoint: str
    summary: str
    persian: str


SERVICE: dict[str, str] = {
    "name": "Baaz",
    "persian_name": "باز",
    "meaning": "falcon / hawk",
    "provider": "Roshan AI",
    "description": (
        "Baaz is Roshan AI's Persian-native semantic search and retrieval "
        "service: a Falcon API over Elasticsearch (keyword) and Weaviate "
        "(vector), behind Keycloak SSO. It indexes documents, chunks and embeds "
        "them, and answers keyword/semantic/hybrid queries, similar-document "
        "lookups, content (chunk) search, autocomplete/suggest/analyze, plus "
        "document and term-list management."
    ),
    "default_base_url": DEFAULT_BASE_URL,
    "docs_url": DOCS_BASE_URL,
    "auth": "Keycloak SSO — Authorization: Bearer <access_token> (POST /auth/glogin)",
}


TOOLS: list[ToolDoc] = [
    {
        "name": "healthcheck",
        "method": "GET",
        "endpoint": "/api/healthcheck",
        "summary": "Check that a Baaz instance is up and ready.",
        "persian": "بررسی سلامت سرویس",
    },
    {
        "name": "baaz_root",
        "method": "GET",
        "endpoint": "/",
        "summary": "Lightweight root liveness ping (text/html 'Baaz API!').",
        "persian": "بررسی ریشهٔ سرویس",
    },
    {
        "name": "baaz_refresh_token",
        "method": "POST",
        "endpoint": "/api/auth/refresh",
        "summary": "Refresh the cached Keycloak access token (no secrets returned).",
        "persian": "تازه‌سازی توکن دسترسی",
    },
    {
        "name": "baaz_logout",
        "method": "POST",
        "endpoint": "/auth/glogout",
        "summary": "Log out (invalidate the refresh token) and clear the cache.",
        "persian": "خروج از حساب",
    },
    {
        "name": "baaz_index",
        "method": "POST/PUT",
        "endpoint": "/api/{index}/index",
        "summary": "Index (POST) or update (PUT) a batch of documents.",
        "persian": "افزودن و نمایه‌سازی اسناد",
    },
    {
        "name": "baaz_document_status",
        "method": "POST",
        "endpoint": "/api/{index}/document_status",
        "summary": "Check whether documents exist by URL and/or id.",
        "persian": "بررسی وضعیت سند",
    },
    {
        "name": "baaz_document_details",
        "method": "GET",
        "endpoint": "/api/{index}/document_details",
        "summary": "Deep chunk/processing detail for one document.",
        "persian": "جزئیات سند",
    },
    {
        "name": "baaz_list_documents",
        "method": "GET",
        "endpoint": "/api/documents/{index}",
        "summary": "List all documents in an index.",
        "persian": "فهرست اسناد",
    },
    {
        "name": "baaz_view_document",
        "method": "GET",
        "endpoint": "/api/{index}/{types}/view?id=",
        "summary": "Fetch a full document (text + metadata) by id.",
        "persian": "مشاهده سند",
    },
    {
        "name": "baaz_delete_document",
        "method": "DELETE",
        "endpoint": "/api/{index}/delete_document",
        "summary": "Delete a document + its chunks from all backends.",
        "persian": "حذف سند",
    },
    {
        "name": "baaz_delete_index",
        "method": "-",
        "endpoint": "/api/{index}/delete_index (disabled)",
        "summary": "Whole-index deletion is disabled by the server; use baaz_delete_document.",
        "persian": "حذف نمایه (غیرفعال)",
    },
    {
        "name": "baaz_similar_documents",
        "method": "POST",
        "endpoint": "/api/{index}/similar/documents",
        "summary": "Find documents similar to a given document id (TF-IDF).",
        "persian": "اسناد مشابه",
    },
    {
        "name": "baaz_keyword_search",
        "method": "POST",
        "endpoint": "/api/{index}/{types}/query",
        "summary": "Keyword (Elasticsearch) search with highlights.",
        "persian": "جستجوی کلیدواژه‌ای",
    },
    {
        "name": "baaz_semantic_search",
        "method": "POST",
        "endpoint": "/api/{index}/{types}/semantic_query",
        "summary": "Semantic/hybrid (Weaviate) search; bm25|vector|hybrid.",
        "persian": "جستجوی معنایی",
    },
    {
        "name": "baaz_search_documents",
        "method": "POST",
        "endpoint": "/api/{index}/search",
        "summary": "Parent-document hybrid search (alpha-weighted).",
        "persian": "جستجوی اسناد والد",
    },
    {
        "name": "baaz_content_search",
        "method": "POST",
        "endpoint": "/api/{index}/content-search",
        "summary": "Chunk-level (content) search.",
        "persian": "جستجوی محتوا",
    },
    {
        "name": "baaz_more_like_this",
        "method": "POST",
        "endpoint": "/api/{index}/{types}/similars",
        "summary": "More-Like-This from a sample of text ({field: text}).",
        "persian": "موارد مشابه",
    },
    {
        "name": "baaz_complete",
        "method": "GET",
        "endpoint": "/api/{index}/{types}/complete",
        "summary": "Autocomplete a partial query.",
        "persian": "تکمیل خودکار",
    },
    {
        "name": "baaz_suggest",
        "method": "GET",
        "endpoint": "/api/{index}/{types}/suggest",
        "summary": "Search-term suggestions.",
        "persian": "پیشنهاد عبارت",
    },
    {
        "name": "baaz_analyze",
        "method": "GET",
        "endpoint": "/api/{index}/{types}/analyze",
        "summary": "Tokenize/analyze text with the index analyzer.",
        "persian": "تحلیل متن",
    },
    {
        "name": "baaz_search",
        "method": "(wrapper)",
        "endpoint": "(varies by method)",
        "summary": "Convenience wrapper choosing a search endpoint by method.",
        "persian": "جستجوی ساده",
    },
    {
        "name": "baaz_stats",
        "method": "GET",
        "endpoint": "/api/{index}/stats",
        "summary": "Document counts by type for an index.",
        "persian": "آمار نمایه",
    },
    {
        "name": "baaz_retrieve_sources",
        "method": "POST",
        "endpoint": "/api/{index}/{types}/sources",
        "summary": "Source/provenance retrieval (needs ENABLE_SOURCE_RETRIEVAL).",
        "persian": "یافتن منابع",
    },
    {
        "name": "baaz_extract_keyterms",
        "method": "GET",
        "endpoint": "/api/{index}/{types}/{field}/keyterms",
        "summary": "Key-term extraction (needs ENABLE_KEYTERMS_EXTRACTION).",
        "persian": "استخراج عبارت کلیدی",
    },
    {
        "name": "baaz_add_whitelists",
        "method": "POST",
        "endpoint": "/api/add_whitelists",
        "summary": "Add terms to the global whitelist.",
        "persian": "افزودن به فهرست سفید",
    },
    {
        "name": "baaz_get_whitelists",
        "method": "GET",
        "endpoint": "/api/whitelists",
        "summary": "Return the global whitelist.",
        "persian": "دریافت فهرست سفید",
    },
    {
        "name": "baaz_remove_whitelists",
        "method": "POST",
        "endpoint": "/api/remove_whitelists",
        "summary": "Remove terms from the global whitelist.",
        "persian": "حذف از فهرست سفید",
    },
    {
        "name": "baaz_add_blacklists",
        "method": "POST",
        "endpoint": "/api/add_blacklists",
        "summary": "Add stop words to the global blacklist.",
        "persian": "افزودن به فهرست سیاه",
    },
    {
        "name": "baaz_get_blacklists",
        "method": "GET",
        "endpoint": "/api/blacklists",
        "summary": "Return the global blacklist (stop words).",
        "persian": "دریافت فهرست سیاه",
    },
    {
        "name": "baaz_remove_blacklists",
        "method": "POST",
        "endpoint": "/api/remove_blacklists",
        "summary": "Remove stop words from the global blacklist.",
        "persian": "حذف از فهرست سیاه",
    },
    {
        "name": "list_instances",
        "method": "-",
        "endpoint": "(local)",
        "summary": "List configured Baaz instances (names + base URLs only).",
        "persian": "فهرست نمونه‌های پیکربندی‌شده",
    },
    {
        "name": "roshan_baaz_docs",
        "method": "-",
        "endpoint": "(local)",
        "summary": "Return offline docs about Baaz and these tools.",
        "persian": "راهنمای ابزارها",
    },
]


def tool_by_name(name: str) -> ToolDoc | None:
    """Return the :class:`ToolDoc` for ``name`` or ``None`` if unknown."""
    for tool in TOOLS:
        if tool["name"] == name:
            return tool
    return None

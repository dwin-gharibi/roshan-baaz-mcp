"""Tests for the Baaz search-family tools.

All Baaz HTTP traffic is mocked with ``respx``; tools are invoked through the
FastMCP server via ``call_tool`` (mirroring how a real MCP client calls them).
The default test instance uses a static Bearer token so no login round-trip is
needed.
"""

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
    """A server with a single ``default`` instance at ``BASE`` (static token)."""
    set_instance("default", BASE, "tok", default=True)
    return build_server()


async def _call(server, name: str, args: dict) -> dict:
    return structured(await server.call_tool(name, args))


def _sent_body(route) -> dict:
    """Decode the JSON body of the first request captured by ``route``."""
    return json.loads(route.calls[0].request.content.decode())


@respx.mock
async def test_keyword_search(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/document/query").mock(
        return_value=httpx.Response(
            200, json={"results": [{"id": "d1"}], "total": 1}
        )
    )
    result = await _call(
        server,
        "baaz_keyword_search",
        {
            "index": "mydocs",
            "types": "document",
            "text": "نامه اداری",
            "labels": ["news"],
            "size": 5,
            "from_": 2,
        },
    )
    assert result["total"] == 1
    body = _sent_body(route)
    assert body["text"] == "نامه اداری"
    assert body["size"] == 5
    assert body["from"] == 2
    assert body["labels"] == ["news"]
    assert route.calls[0].request.headers["authorization"] == "Bearer tok"


async def test_keyword_search_empty_text_is_validation_error(server) -> None:
    result = await _call(
        server,
        "baaz_keyword_search",
        {"index": "mydocs", "types": "document", "text": "  "},
    )
    assert result["error_type"] == "validation_error"


@respx.mock
async def test_semantic_search_returns_results(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/document/semantic_query").mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [
                    {
                        "document_id": "f2646930",
                        "document_title": "عنوان نامه",
                        "chunks": [{"text": "...", "score": 0.92}],
                    }
                ],
                "total": 1,
                "query_time_ms": 120,
            },
        )
    )
    result = await _call(
        server,
        "baaz_semantic_search",
        {
            "index": "mydocs",
            "types": "document",
            "text": "۴ فیلتر گردش نام ببر",
            "size": 5,
            "chunks_per_doc": 3,
            "search_method": "hybrid",
            "similarity_threshold": 0.7,
            "smart_search": True,
            "count_the_documents": True,
            "search_fields": ["content", "title"],
        },
    )
    assert result["total"] == 1
    assert result["results"][0]["chunks"][0]["score"] == 0.92
    body = _sent_body(route)
    assert body["size"] == 5
    assert body["chunks_per_doc"] == 3
    assert body["search_method"] == "hybrid"
    assert body["similarity_threshold"] == 0.7
    assert body["smart_search"] is True
    assert body["count_the_documents"] is True
    assert body["mode"] == "default"


@respx.mock
async def test_semantic_search_clamps_size(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/document/semantic_query").mock(
        return_value=httpx.Response(200, json={"results": [], "total": 0})
    )
    await _call(
        server,
        "baaz_semantic_search",
        {"index": "mydocs", "types": "document", "text": "q", "size": 99999},
    )
    assert _sent_body(route)["size"] == 100


@respx.mock
async def test_semantic_search_clamps_similarity_threshold(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/document/semantic_query").mock(
        return_value=httpx.Response(200, json={"results": []})
    )
    await _call(
        server,
        "baaz_semantic_search",
        {
            "index": "mydocs",
            "types": "document",
            "text": "q",
            "similarity_threshold": 5.0,
        },
    )
    assert _sent_body(route)["similarity_threshold"] == 1.0


async def test_semantic_search_bad_method_is_validation_error(server) -> None:
    result = await _call(
        server,
        "baaz_semantic_search",
        {"index": "mydocs", "types": "document", "text": "q", "search_method": "nope"},
    )
    assert result["error_type"] == "validation_error"


async def test_semantic_search_empty_text_is_validation_error(server) -> None:
    result = await _call(
        server,
        "baaz_semantic_search",
        {"index": "mydocs", "types": "document", "text": "   "},
    )
    assert result["error_type"] == "validation_error"


@respx.mock
async def test_semantic_search_multiple_types_joined(server) -> None:
    route = respx.post(url__regex=rf"{BASE}/api/mydocs/a.b/semantic_query").mock(
        return_value=httpx.Response(200, json={"results": []})
    )
    await _call(
        server,
        "baaz_semantic_search",
        {"index": "mydocs", "types": "a|b", "text": "q"},
    )
    assert route.called


@respx.mock
async def test_search_documents(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/search").mock(
        return_value=httpx.Response(200, json={"results": [], "total": 0})
    )
    await _call(
        server,
        "baaz_search_documents",
        {"index": "mydocs", "query": "q", "alpha": 0.3, "page_size": 5},
    )
    body = _sent_body(route)
    assert body["query"] == "q"
    assert body["alpha"] == 0.3
    assert body["page_size"] == 5


@respx.mock
async def test_content_search(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/content-search").mock(
        return_value=httpx.Response(200, json={"results": []})
    )
    await _call(
        server,
        "baaz_content_search",
        {"index": "mydocs", "query": "q", "include_document_data": True},
    )
    body = _sent_body(route)
    assert body["include_document_data"] is True


@respx.mock
async def test_more_like_this_uses_field_as_key(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/document/similars").mock(
        return_value=httpx.Response(200, json={"results": []})
    )
    await _call(
        server,
        "baaz_more_like_this",
        {
            "index": "mydocs",
            "types": "document",
            "field_name": "content",
            "sample_text": "متن نمونه",
        },
    )
    assert _sent_body(route) == {"content": "متن نمونه"}


@respx.mock
async def test_complete(server) -> None:
    route = respx.get(f"{BASE}/api/mydocs/document/complete").mock(
        return_value=httpx.Response(200, json={"completions": ["نامه"]})
    )
    result = await _call(
        server,
        "baaz_complete",
        {"index": "mydocs", "types": "document", "text": "نام"},
    )
    assert result["completions"] == ["نامه"]
    assert route.calls[0].request.url.params["text"] == "نام"


@respx.mock
async def test_suggest(server) -> None:
    respx.get(f"{BASE}/api/mydocs/document/suggest").mock(
        return_value=httpx.Response(200, json={"suggestions": []})
    )
    result = await _call(
        server,
        "baaz_suggest",
        {"index": "mydocs", "types": "document", "text": "نام"},
    )
    assert "suggestions" in result


@respx.mock
async def test_analyze(server) -> None:
    respx.get(f"{BASE}/api/mydocs/document/analyze").mock(
        return_value=httpx.Response(200, json={"tokens": [{"token": "نام"}]})
    )
    result = await _call(
        server,
        "baaz_analyze",
        {"index": "mydocs", "types": "document", "text": "نامه"},
    )
    assert result["tokens"][0]["token"] == "نام"


@respx.mock
async def test_baaz_search_wrapper_semantic(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/document/semantic_query").mock(
        return_value=httpx.Response(200, json={"results": []})
    )
    await _call(
        server,
        "baaz_search",
        {"index": "mydocs", "text": "q", "method": "vector"},
    )
    assert _sent_body(route)["search_method"] == "vector"


@respx.mock
async def test_baaz_search_wrapper_keyword(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/document/query").mock(
        return_value=httpx.Response(200, json={"results": []})
    )
    await _call(
        server,
        "baaz_search",
        {"index": "mydocs", "text": "q", "method": "keyword"},
    )
    assert route.called


@respx.mock
async def test_baaz_search_wrapper_content(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/content-search").mock(
        return_value=httpx.Response(200, json={"results": []})
    )
    await _call(
        server,
        "baaz_search",
        {"index": "mydocs", "text": "q", "method": "content"},
    )
    assert route.called


async def test_baaz_search_bad_method_is_validation_error(server) -> None:
    result = await _call(
        server,
        "baaz_search",
        {"index": "mydocs", "text": "q", "method": "telepathy"},
    )
    assert result["error_type"] == "validation_error"


@respx.mock
async def test_api_error_surfaces_status_and_details(server) -> None:
    respx.get(f"{BASE}/api/mydocs/stats").mock(
        return_value=httpx.Response(404, json={"detail": "index not found"})
    )
    result = await _call(server, "baaz_stats", {"index": "mydocs"})
    assert result["error_type"] == "api_error"
    assert result["status_code"] == 404
    assert result["details"] == {"detail": "index not found"}


@respx.mock
async def test_api_error_redacts_token_in_message(server) -> None:
    respx.get(f"{BASE}/api/mydocs/stats").mock(
        return_value=httpx.Response(
            403, json={"detail": "Bearer abc123secret is invalid"}
        )
    )
    result = await _call(server, "baaz_stats", {"index": "mydocs"})
    assert "abc123secret" not in str(result)


@respx.mock
async def test_routes_to_named_instance(set_instance) -> None:
    set_instance("primary", BASE, "tok", default=True)
    set_instance("tenantb", "https://b.baaz.test", "tok-b")
    server = build_server()

    route = respx.get("https://b.baaz.test/api/mydocs/stats").mock(
        return_value=httpx.Response(200, json={"document": 5})
    )
    result = await _call(
        server, "baaz_stats", {"index": "mydocs", "instance": "tenantb"}
    )
    assert result["document"] == 5
    assert route.calls[0].request.headers["authorization"] == "Bearer tok-b"


async def test_unknown_instance_is_configuration_error(server) -> None:
    result = await _call(
        server, "baaz_stats", {"index": "mydocs", "instance": "ghost"}
    )
    assert result["error_type"] == "configuration_error"
    assert "ghost" in result["error"]

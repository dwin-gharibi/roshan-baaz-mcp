"""Tests for the Baaz document-lifecycle tools."""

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
    set_instance("default", BASE, "tok", default=True)
    return build_server()


async def _call(server, name: str, args: dict) -> dict:
    return structured(await server.call_tool(name, args))


def _sent_body(route) -> dict:
    return json.loads(route.calls[0].request.content.decode())


@respx.mock
async def test_index_documents_post(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/index").mock(
        return_value=httpx.Response(
            200,
            json={
                "ids": ["doc-1"],
                "indexing_results": {"successful": 1, "failed": 0, "errors": []},
            },
        )
    )
    result = await _call(
        server,
        "baaz_index",
        {
            "index": "mydocs",
            "items": [{"id": "doc-1", "content": "متن سند", "title": "عنوان"}],
        },
    )
    assert result["ids"] == ["doc-1"]
    assert route.calls[0].request.method == "POST"
    assert route.calls[0].request.headers["authorization"] == "Bearer tok"
    assert _sent_body(route)["items"][0]["id"] == "doc-1"


@respx.mock
async def test_index_documents_update_uses_put(server) -> None:
    route = respx.put(f"{BASE}/api/mydocs/index").mock(
        return_value=httpx.Response(200, json={"ids": ["d1"]})
    )
    await _call(
        server,
        "baaz_index",
        {
            "index": "mydocs",
            "items": [{"id": "d1", "content": "c"}],
            "update": True,
        },
    )
    assert route.calls[0].request.method == "PUT"


@respx.mock
async def test_index_first_item_settings_passed_through(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/index").mock(
        return_value=httpx.Response(200, json={"ids": ["d1"]})
    )
    await _call(
        server,
        "baaz_index",
        {
            "index": "mydocs",
            "items": [
                {
                    "id": "d1",
                    "content": "c",
                    "chunk_size": 512,
                    "embedding_model": "m",
                    "importance": 3,
                }
            ],
        },
    )
    item = _sent_body(route)["items"][0]
    assert item["chunk_size"] == 512
    assert item["importance"] == 3


async def test_index_empty_items_is_validation_error(server) -> None:
    result = await _call(server, "baaz_index", {"index": "mydocs", "items": []})
    assert result["error_type"] == "validation_error"


async def test_index_bad_index_name_is_validation_error(server) -> None:
    result = await _call(
        server,
        "baaz_index",
        {"index": "a/b", "items": [{"id": "1", "content": "c"}]},
    )
    assert result["error_type"] == "validation_error"


@respx.mock
async def test_document_status_by_url(server) -> None:
    respx.post(f"{BASE}/api/mydocs/document_status").mock(
        return_value=httpx.Response(
            200,
            json={"total_documents": 1, "documents": {"https://x/v?id=c1": True}},
        )
    )
    result = await _call(
        server,
        "baaz_document_status",
        {"index": "mydocs", "document_urls": ["https://x/v?id=c1"]},
    )
    assert result["total_documents"] == 1


@respx.mock
async def test_document_status_by_ids(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/document_status").mock(
        return_value=httpx.Response(
            200, json={"total_documents": 2, "documents": {"a": True, "b": False}}
        )
    )
    await _call(
        server,
        "baaz_document_status",
        {"index": "mydocs", "document_ids": ["a", "b"]},
    )
    assert _sent_body(route)["document_ids"] == ["a", "b"]


async def test_document_status_requires_urls_or_ids(server) -> None:
    result = await _call(server, "baaz_document_status", {"index": "mydocs"})
    assert result["error_type"] == "validation_error"


async def test_document_status_rejects_non_http_url(server) -> None:
    result = await _call(
        server,
        "baaz_document_status",
        {"index": "mydocs", "document_urls": ["not-a-url"]},
    )
    assert result["error_type"] == "validation_error"


@respx.mock
async def test_document_details(server) -> None:
    route = respx.get(f"{BASE}/api/mydocs/document_details").mock(
        return_value=httpx.Response(200, json={"id": "d1", "chunks": []})
    )
    result = await _call(
        server, "baaz_document_details", {"index": "mydocs", "document_id": "d1"}
    )
    assert result["id"] == "d1"
    assert route.calls[0].request.url.params["document_id"] == "d1"


@respx.mock
async def test_list_documents(server) -> None:
    respx.get(f"{BASE}/api/documents/mydocs").mock(
        return_value=httpx.Response(200, json={"documents": [{"id": "d1"}]})
    )
    result = await _call(server, "baaz_list_documents", {"index": "mydocs"})
    assert result["documents"][0]["id"] == "d1"


@respx.mock
async def test_view_document(server) -> None:
    route = respx.get(f"{BASE}/api/mydocs/document/view").mock(
        return_value=httpx.Response(
            200, json={"id": "d1", "title": "عنوان", "body": "متن"}
        )
    )
    result = await _call(
        server,
        "baaz_view_document",
        {"index": "mydocs", "types": "document", "id": "d1"},
    )
    assert result["id"] == "d1"
    assert route.calls[0].request.url.params["id"] == "d1"


async def test_view_document_empty_id_is_validation_error(server) -> None:
    result = await _call(
        server,
        "baaz_view_document",
        {"index": "mydocs", "types": "document", "id": ""},
    )
    assert result["error_type"] == "validation_error"


@respx.mock
async def test_delete_document(server) -> None:
    route = respx.delete(f"{BASE}/api/mydocs/delete_document").mock(
        return_value=httpx.Response(
            200, json={"index": "mydocs", "doc_id": "d1", "status": "success"}
        )
    )
    result = await _call(
        server, "baaz_delete_document", {"index": "mydocs", "doc_id": "d1"}
    )
    assert result["status"] == "success"
    assert route.calls[0].request.method == "DELETE"
    assert _sent_body(route) == {"doc_id": "d1"}


async def test_delete_document_empty_id_is_validation_error(server) -> None:
    result = await _call(
        server, "baaz_delete_document", {"index": "mydocs", "doc_id": ""}
    )
    assert result["error_type"] == "validation_error"


@respx.mock
async def test_delete_index_is_disabled_and_makes_no_call(server) -> None:
    route = respx.route(method="DELETE", host="baaz.test").mock(
        return_value=httpx.Response(200, json={})
    )
    result = await _call(server, "baaz_delete_index", {"index": "mydocs"})
    assert result["error_type"] == "disabled"
    assert "baaz_delete_document" in result["hint"]
    assert not route.called


@respx.mock
async def test_similar_documents(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/similar/documents").mock(
        return_value=httpx.Response(
            200,
            json={
                "document_id": "doc-1",
                "similar_documents": [{"id": "another", "similarity_score": 0.85}],
                "total_results": 5,
            },
        )
    )
    result = await _call(
        server,
        "baaz_similar_documents",
        {
            "index": "mydocs",
            "document_id": "doc-1",
            "page": 1,
            "page_size": 10,
            "filter": {"type": "a"},
        },
    )
    assert result["similar_documents"][0]["id"] == "another"
    body = _sent_body(route)
    assert body["filter"] == {"type": "a"}


@respx.mock
async def test_similar_documents_clamps_page_size(server) -> None:
    route = respx.post(f"{BASE}/api/mydocs/similar/documents").mock(
        return_value=httpx.Response(200, json={"similar_documents": []})
    )
    await _call(
        server,
        "baaz_similar_documents",
        {"index": "mydocs", "document_id": "doc-1", "page_size": 9999},
    )
    assert _sent_body(route)["page_size"] == 100


async def test_similar_documents_empty_id_is_validation_error(server) -> None:
    result = await _call(
        server, "baaz_similar_documents", {"index": "mydocs", "document_id": ""}
    )
    assert result["error_type"] == "validation_error"

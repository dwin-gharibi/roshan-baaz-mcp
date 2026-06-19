from __future__ import annotations

import logging

from mcp.server.fastmcp import FastMCP

from .config import get_settings
from .tools import admin, common, docs, documents, lists, search

SERVER_NAME = "roshan-baaz-mcp"

SERVER_INSTRUCTIONS = (
    "MCP server wrapping Roshan AI's Baaz (باز) Persian semantic-search "
    "service (Elasticsearch + Weaviate behind Keycloak SSO). Tools cover "
    "document indexing/update, keyword/semantic/hybrid/content search, "
    "similar-document and more-like-this lookups, autocomplete/suggest/analyze, "
    "status/details/listing, stats, whitelist/blacklist management, and "
    "auth (logout/refresh). Baaz is self-hosted, so every API tool accepts an "
    "optional 'instance' selecting which configured deployment to use; call "
    "'list_instances' to see available instances and 'roshan_baaz_docs' for an "
    "overview. Authentication uses Keycloak Bearer tokens obtained from "
    "username/password (or a pre-issued token); tokens are never logged."
)


def build_server() -> FastMCP:
    """Build and return a configured :class:`FastMCP` server.

    Registers every tool module and applies the configured log level. This is
    the single entry point used by the CLI, tests, and the smoke test.
    """
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO)
    )

    mcp = FastMCP(name=SERVER_NAME, instructions=SERVER_INSTRUCTIONS)

    common.register(mcp)
    documents.register(mcp)
    search.register(mcp)
    admin.register(mcp)
    lists.register(mcp)
    docs.register(mcp)

    return mcp

mcp = build_server()

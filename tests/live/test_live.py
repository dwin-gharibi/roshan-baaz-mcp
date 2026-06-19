"""Optional live integration tests against a real Baaz deployment.

These are skipped by default and only run when real credentials are provided.
They make real network calls and may incur usage / rate limits.

To run::

    export ROSHAN_BAAZ_LIVE=1
    export ROSHAN_BAAZ_BASE_URL=https://baaz.roshan-ai.ir
    export ROSHAN_BAAZ_TOKEN=your-secret-token
    pytest tests/live -q
"""

from __future__ import annotations

import os

import pytest

LIVE = os.environ.get("ROSHAN_BAAZ_LIVE") == "1"
HAS_CREDS = bool(os.environ.get("ROSHAN_BAAZ_TOKEN")) or bool(
    os.environ.get("ROSHAN_BAAZ_BASE_URL")
)

pytestmark = pytest.mark.skipif(
    not (LIVE and HAS_CREDS),
    reason="set ROSHAN_BAAZ_LIVE=1 plus ROSHAN_BAAZ_BASE_URL/TOKEN to run",
)


async def test_live_healthcheck() -> None:
    from roshan_baaz_mcp.config import get_settings
    from roshan_baaz_mcp.server import build_server

    get_settings.cache_clear()
    server = build_server()
    result = await server.call_tool("healthcheck", {})
    structured = result[1] if isinstance(result, tuple) else result
    assert "status" in structured or "error" in structured


async def test_live_stats_or_error() -> None:
    index = os.environ.get("ROSHAN_BAAZ_LIVE_INDEX")
    if not index:
        pytest.skip("set ROSHAN_BAAZ_LIVE_INDEX to exercise stats")
    from roshan_baaz_mcp.config import get_settings
    from roshan_baaz_mcp.server import build_server

    get_settings.cache_clear()
    server = build_server()
    result = await server.call_tool("baaz_stats", {"index": index})
    structured = result[1] if isinstance(result, tuple) else result
    assert isinstance(structured, dict)

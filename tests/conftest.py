"""Shared pytest fixtures for roshan-baaz-mcp tests.

Tests run fully offline: all HTTP traffic to Baaz is mocked with ``respx`` and no
real credentials are required.

Tests must never depend on ambient ``ROSHAN_BAAZ*`` environment variables, so the
``clean_env`` fixture (autouse) strips them and clears the cached settings before
and after every test. Helpers let individual tests configure exactly the
instances they need.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
import respx

from roshan_baaz_mcp import config

_ROSHAN_PREFIXES = ("ROSHAN_BAAZ__", "ROSHAN_BAAZ_")
TEST_BASE_URL = "http://test.local"
TEST_TOKEN = "TESTTOKEN"


def _strip_roshan_env() -> None:
    for key in list(os.environ):
        if key.startswith(_ROSHAN_PREFIXES):
            del os.environ[key]


@pytest.fixture(autouse=True)
def clean_env(request: pytest.FixtureRequest) -> Iterator[None]:
    """Remove ROSHAN_BAAZ* env vars and reset cached settings around each test.

    Live tests (under ``tests/live/``) need the real credentials supplied in the
    environment, so they are exempt from the env-stripping — only the settings
    cache is reset for them.
    """
    is_live = "live" in request.path.parts
    if not is_live:
        _strip_roshan_env()
    config.get_settings.cache_clear()
    yield
    config.get_settings.cache_clear()


@pytest.fixture
def set_instance(monkeypatch: pytest.MonkeyPatch):
    """Return a helper to configure a named instance via nested env vars.

    A ``token`` is treated as a pre-issued Bearer token (no login round-trip),
    which keeps most tool tests simple; pass ``username``/``password`` to
    exercise the login path instead.
    """

    def _set(
        name: str,
        base_url: str,
        token: str | None = None,
        *,
        username: str | None = None,
        password: str | None = None,
        default: bool = False,
    ) -> None:
        upper = name.upper()
        monkeypatch.setenv(
            f"ROSHAN_BAAZ__INSTANCES__{upper}__BASE_URL", base_url
        )
        if token is not None:
            monkeypatch.setenv(
                f"ROSHAN_BAAZ__INSTANCES__{upper}__TOKEN", token
            )
        if username is not None:
            monkeypatch.setenv(
                f"ROSHAN_BAAZ__INSTANCES__{upper}__USERNAME", username
            )
        if password is not None:
            monkeypatch.setenv(
                f"ROSHAN_BAAZ__INSTANCES__{upper}__PASSWORD", password
            )
        if default:
            monkeypatch.setenv("ROSHAN_BAAZ__DEFAULT_INSTANCE", name)
        config.get_settings.cache_clear()

    return _set


@pytest.fixture
def default_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Configure a single ``default`` instance at ``http://test.local``.

    Uses the shorthand env vars so tests exercise the synthesized-default path.
    """
    monkeypatch.setenv("ROSHAN_BAAZ_BASE_URL", TEST_BASE_URL)
    monkeypatch.setenv("ROSHAN_BAAZ_TOKEN", TEST_TOKEN)
    config.get_settings.cache_clear()


@pytest.fixture
def respx_mock() -> Iterator[respx.MockRouter]:
    """Provide a ``respx`` router so tests can mock Baaz HTTP responses."""
    with respx.mock(assert_all_called=False) as router:
        yield router


@pytest.fixture
def server(default_env: None):
    """Build a FastMCP server bound to the default test instance."""
    from roshan_baaz_mcp.server import build_server

    return build_server()


def structured(result) -> dict:
    """Extract the structured dict from a FastMCP ``call_tool`` result.

    FastMCP returns a ``(content, structured)`` tuple from ``call_tool`` (newer
    versions) or the structured content directly (older versions).
    """
    if isinstance(result, tuple):
        return result[1]
    return result

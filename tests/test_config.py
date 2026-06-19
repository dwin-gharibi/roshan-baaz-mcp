"""Tests for configuration loading and multi-instance resolution."""

from __future__ import annotations

import pytest

from roshan_baaz_mcp import config
from roshan_baaz_mcp.config import (
    DEFAULT_BASE_URL,
    DEFAULT_INSTANCE_NAME,
    get_settings,
)


def test_no_config_has_no_instances() -> None:
    settings = get_settings()
    assert settings.instances == {}
    assert settings.default_instance == DEFAULT_INSTANCE_NAME


def test_shorthand_synthesizes_default_instance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ROSHAN_BAAZ_TOKEN", "secret-token")
    config.get_settings.cache_clear()

    settings = get_settings()
    assert DEFAULT_INSTANCE_NAME in settings.instances
    inst = settings.instances[DEFAULT_INSTANCE_NAME]
    assert inst.base_url == DEFAULT_BASE_URL
    assert inst.token == "secret-token"


def test_shorthand_base_url_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROSHAN_BAAZ_BASE_URL", "https://baaz.example.ir")
    monkeypatch.setenv("ROSHAN_BAAZ_TOKEN", "tok")
    config.get_settings.cache_clear()

    inst = get_settings().resolve()
    assert inst.base_url == "https://baaz.example.ir"
    assert inst.token == "tok"


def test_shorthand_username_password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ROSHAN_BAAZ_USERNAME", "svc")
    monkeypatch.setenv("ROSHAN_BAAZ_PASSWORD", "pw")
    monkeypatch.setenv("ROSHAN_BAAZ_OTP_CODE", "999")
    config.get_settings.cache_clear()

    inst = get_settings().resolve()
    assert inst.username == "svc"
    assert inst.password == "pw"
    assert inst.otp_code == "999"
    assert inst.token is None


def test_nested_login_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "ROSHAN_BAAZ__INSTANCES__PRIMARY__BASE_URL", "https://primary.ir"
    )
    monkeypatch.setenv("ROSHAN_BAAZ__INSTANCES__PRIMARY__USERNAME", "u")
    monkeypatch.setenv("ROSHAN_BAAZ__INSTANCES__PRIMARY__PASSWORD", "p")
    config.get_settings.cache_clear()

    inst = get_settings().resolve("primary")
    assert inst.username == "u"
    assert inst.password == "p"


def test_nested_instances(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "ROSHAN_BAAZ__INSTANCES__PRIMARY__BASE_URL", "https://primary.ir"
    )
    monkeypatch.setenv("ROSHAN_BAAZ__INSTANCES__PRIMARY__TOKEN", "ptok")
    monkeypatch.setenv(
        "ROSHAN_BAAZ__INSTANCES__SECONDARY__BASE_URL", "https://secondary.ir"
    )
    monkeypatch.setenv("ROSHAN_BAAZ__DEFAULT_INSTANCE", "primary")
    config.get_settings.cache_clear()

    settings = get_settings()
    assert set(settings.instances) == {"primary", "secondary"}
    assert settings.default_instance == "primary"
    assert settings.resolve().base_url == "https://primary.ir"
    assert settings.resolve("secondary").base_url == "https://secondary.ir"


def test_nested_wins_over_shorthand(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "ROSHAN_BAAZ__INSTANCES__DEFAULT__BASE_URL", "https://nested.ir"
    )
    monkeypatch.setenv("ROSHAN_BAAZ_BASE_URL", "https://shorthand.ir")
    config.get_settings.cache_clear()

    inst = get_settings().resolve()
    assert inst.base_url == "https://nested.ir"


def test_resolve_unknown_instance_lists_known(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "ROSHAN_BAAZ__INSTANCES__PRIMARY__BASE_URL", "https://primary.ir"
    )
    config.get_settings.cache_clear()

    with pytest.raises(ValueError) as excinfo:
        get_settings().resolve("nope")
    message = str(excinfo.value)
    assert "nope" in message
    assert "primary" in message


def test_defaults_for_verify_and_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ROSHAN_BAAZ_TOKEN", "tok")
    config.get_settings.cache_clear()

    inst = get_settings().resolve()
    assert inst.verify_ssl is True
    assert inst.timeout == 60.0


def test_get_settings_is_cached() -> None:
    assert get_settings() is get_settings()

from __future__ import annotations

import os
from functools import lru_cache

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_BASE_URL = "https://baaz.roshan-ai.ir"
DEFAULT_INSTANCE_NAME = "default"


class InstanceConfig(BaseModel):
    """Connection settings for a single Baaz deployment.

    Either set ``token`` (a pre-issued Keycloak access token, sent as
    ``Authorization: Bearer <token>``) or ``username`` + ``password`` so the
    client can obtain and refresh tokens itself via ``/auth/glogin``.
    """

    base_url: str = Field(
        default=DEFAULT_BASE_URL,
        description="Base URL of the Baaz deployment, e.g. https://baaz.roshan-ai.ir",
    )
    token: str | None = Field(
        default=None,
        description=(
            "Pre-issued access token sent as 'Authorization: Bearer <token>'. "
            "If omitted, username/password are used to log in."
        ),
    )
    username: str | None = Field(
        default=None,
        description="Keycloak SSO username used with POST /auth/glogin.",
    )
    password: str | None = Field(
        default=None,
        description="Keycloak SSO password used with POST /auth/glogin.",
    )
    otp_code: str | None = Field(
        default=None,
        description="Optional one-time password (2FA) supplied to /auth/glogin.",
    )
    verify_ssl: bool = Field(
        default=True,
        description="Whether to verify the TLS certificate of the deployment.",
    )
    timeout: float = Field(
        default=60.0,
        description="Per-request timeout in seconds.",
    )


class Settings(BaseSettings):
    """Top-level settings, including the map of named Baaz instances."""

    model_config = SettingsConfigDict(
        env_prefix="ROSHAN_BAAZ__",
        env_nested_delimiter="__",
        extra="ignore",
    )

    instances: dict[str, InstanceConfig] = Field(default_factory=dict)
    default_instance: str = Field(default=DEFAULT_INSTANCE_NAME)
    log_level: str = Field(default="INFO")

    def _ensure_shorthand_instance(self) -> None:
        """Synthesize a ``default`` instance from shorthand env vars if needed.

        ``ROSHAN_BAAZ_BASE_URL`` / ``ROSHAN_BAAZ_TOKEN`` /
        ``ROSHAN_BAAZ_USERNAME`` / ``ROSHAN_BAAZ_PASSWORD`` /
        ``ROSHAN_BAAZ_OTP_CODE`` (single underscore) provide a convenient
        single-instance setup. They only take effect when no instance of that
        name was configured via the nested form.
        """
        base_url = os.environ.get("ROSHAN_BAAZ_BASE_URL")
        token = os.environ.get("ROSHAN_BAAZ_TOKEN")
        username = os.environ.get("ROSHAN_BAAZ_USERNAME")
        password = os.environ.get("ROSHAN_BAAZ_PASSWORD")
        otp_code = os.environ.get("ROSHAN_BAAZ_OTP_CODE")

        if not any((base_url, token, username, password, otp_code)):
            return

        name = self.default_instance or DEFAULT_INSTANCE_NAME
        if name in self.instances:
            return

        self.instances[name] = InstanceConfig(
            base_url=base_url or DEFAULT_BASE_URL,
            token=token,
            username=username,
            password=password,
            otp_code=otp_code,
        )

    def resolve(self, instance: str | None = None) -> InstanceConfig:
        """Return the :class:`InstanceConfig` for ``instance``.

        When ``instance`` is ``None`` the configured ``default_instance`` is
        used. Raises :class:`ValueError` with the list of known instances when
        the requested instance is unknown.
        """
        name = instance or self.default_instance
        if name in self.instances:
            return self.instances[name]

        known = ", ".join(sorted(self.instances)) or "(none configured)"
        raise ValueError(
            f"Unknown Baaz instance '{name}'. "
            f"Known instances: {known}. "
            "Configure instances via ROSHAN_BAAZ__INSTANCES__<NAME>__BASE_URL "
            "or the shorthand ROSHAN_BAAZ_BASE_URL / ROSHAN_BAAZ_TOKEN / "
            "ROSHAN_BAAZ_USERNAME / ROSHAN_BAAZ_PASSWORD."
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached :class:`Settings` loaded from the environment."""
    settings = Settings()
    settings._ensure_shorthand_instance()
    return settings

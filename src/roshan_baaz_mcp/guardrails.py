from __future__ import annotations

import json
import re
from typing import Any
from urllib.parse import urlparse

MAX_BODY_BYTES = 10 * 1024 * 1024
MAX_LIST_SIZE = 100
MAX_PAGE_SIZE = 100
MAX_CHUNKS_PER_DOC = 50

_TOKEN_PATTERNS = (
    re.compile(r"(Bearer\s+)\S+", re.IGNORECASE),
    re.compile(r"(Token\s+)\S+", re.IGNORECASE),
    re.compile(
        r'("?(?:access_token|refresh_token|token|password|otp_code)"?\s*[:=]\s*"?)'
        r'([^",}\s]+)',
        re.IGNORECASE,
    ),
)

_SENSITIVE_KEYS = frozenset(
    {
        "token",
        "access_token",
        "refresh_token",
        "authorization",
        "api_key",
        "apikey",
        "embedding_api_key",
        "password",
        "otp_code",
    }
)

_REDACTED = "***REDACTED***"


class GuardrailError(ValueError):
    """Raised when an input fails validation before reaching the API."""


def redact_token(text: str) -> str:
    """Redact anything that looks like an auth token from ``text``."""
    redacted = text
    for pattern in _TOKEN_PATTERNS:
        redacted = pattern.sub(lambda m: m.group(1) + _REDACTED, redacted)
    return redacted


def redact_payload(value: Any) -> Any:
    """Recursively redact secrets from a JSON-like ``value``.

    Two rules are applied while walking dicts and lists:

    * any string value is passed through :func:`redact_token` so an inline
      ``Token <x>`` / ``token: <x>`` is scrubbed; and
    * the value under a sensitive key (``token``, ``authorization``,
      ``api_key``, ...) is replaced wholesale, since a bare token value carries
      no recognizable pattern of its own.
    """
    if isinstance(value, str):
        return redact_token(value)
    if isinstance(value, dict):
        return {
            key: (
                _REDACTED
                if isinstance(key, str) and key.lower() in _SENSITIVE_KEYS
                else redact_payload(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact_payload(item) for item in value]
    return value


def validate_url(url: str, *, field: str = "url") -> str:
    """Validate that ``url`` is a non-empty http(s) URL and return it."""
    if not isinstance(url, str) or not url.strip():
        raise GuardrailError(f"{field} must be a non-empty string.")
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise GuardrailError(
            f"{field} must be an absolute http(s) URL, got: {url!r}"
        )
    return url.strip()


def validate_index(index: str) -> str:
    """Validate that ``index`` is a usable, non-empty index name."""
    if not isinstance(index, str) or not index.strip():
        raise GuardrailError("index must be a non-empty string.")
    if "/" in index or "\\" in index:
        raise GuardrailError("index must not contain '/' or '\\'.")
    return index.strip()


def check_body_size(payload: Any) -> None:
    """Raise :class:`GuardrailError` if the JSON-encoded ``payload`` is too big."""
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_BODY_BYTES:
        raise GuardrailError(
            f"Request body is {len(encoded)} bytes, which exceeds the "
            f"{MAX_BODY_BYTES} byte (~10MB) limit."
        )


def clamp_int(
    value: int | None,
    *,
    default: int,
    minimum: int = 1,
    maximum: int,
) -> int:
    """Clamp ``value`` into ``[minimum, maximum]``, using ``default`` if None."""
    if value is None:
        value = default
    try:
        value = int(value)
    except (TypeError, ValueError) as exc:
        raise GuardrailError(f"Expected an integer, got {value!r}.") from exc
    return max(minimum, min(maximum, value))


def ensure_list(value: Any, *, field: str) -> list[Any]:
    """Validate ``value`` is a non-empty list and return it."""
    if not isinstance(value, list) or not value:
        raise GuardrailError(f"{field} must be a non-empty list.")
    if len(value) > MAX_LIST_SIZE:
        raise GuardrailError(
            f"{field} has {len(value)} items, which exceeds the "
            f"limit of {MAX_LIST_SIZE}."
        )
    return value

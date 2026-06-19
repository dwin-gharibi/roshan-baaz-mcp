from __future__ import annotations

from typing import Any
from urllib.parse import quote

from ..guardrails import GuardrailError, check_body_size, validate_index


def build_body(**fields: Any) -> dict[str, Any]:
    """Return a request body with ``None`` values removed and size-checked."""
    body = {key: value for key, value in fields.items() if value is not None}
    check_body_size(body)
    return body


def as_dict(value: Any) -> dict[str, Any]:
    """Coerce a parsed JSON response into a dict.

    Most Baaz endpoints return JSON objects; if a backend ever returns something
    else (a list, a scalar, or an empty body), wrap it so callers always get a
    dict.
    """
    if isinstance(value, dict):
        return value
    if value is None:
        return {}
    return {"result": value}


def require_text(value: Any, *, field: str) -> str:
    """Validate ``value`` is a non-empty string and return it (trimmed)."""
    if not isinstance(value, str) or not value.strip():
        raise GuardrailError(f"{field} must be a non-empty string.")
    return value.strip()


def encode_types(types: str) -> str:
    """Validate and URL-encode the ``{types}`` path segment.

    Multiple document types are joined with ``|``; each part is encoded but the
    ``|`` separators are preserved so Baaz can split them.
    """
    text = require_text(types, field="types")
    parts = [p for p in text.split("|") if p.strip()]
    if not parts:
        raise GuardrailError("types must contain at least one type.")
    return "|".join(quote(p.strip(), safe="") for p in parts)


def index_types_path(index: str, types: str, *suffix: str) -> str:
    """Build ``/api/{index}/{types}/<suffix...>`` with each segment validated."""
    idx = quote(validate_index(index), safe="")
    enc_types = encode_types(types)
    tail = "/".join(s.strip("/") for s in suffix if s)
    base = f"/api/{idx}/{enc_types}"
    return f"{base}/{tail}" if tail else base

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from ..client import RoshanAuthError, RoshanClient, RoshanError
from ..config import get_settings
from ..guardrails import GuardrailError, redact_payload, redact_token


async def run_with_client(
    instance: str | None,
    func: Callable[[RoshanClient], Awaitable[Any]],
) -> Any:
    """Resolve ``instance``, run ``func`` with a client, and shape errors.

    Returns either the value produced by ``func`` or an
    ``{"error": ..., "error_type": ...}`` dict. The instance is resolved from
    configuration; configuration/validation problems are reported without ever
    contacting the network.
    """
    try:
        config = get_settings().resolve(instance)
    except ValueError as exc:
        return _error(exc, error_type="configuration_error")

    client = RoshanClient(config)
    try:
        return await func(client)
    except GuardrailError as exc:
        return _error(exc, error_type="validation_error")
    except RoshanAuthError as exc:
        return _error(exc, error_type="auth_error")
    except RoshanError as exc:
        payload = _error(exc, error_type="api_error")
        if exc.status_code is not None:
            payload["status_code"] = exc.status_code
        if exc.payload is not None:
            payload["details"] = redact_payload(exc.payload)
        return payload
    except Exception as exc:
        return _error(exc, error_type="unexpected_error")
    finally:
        await client.aclose()


def _error(exc: Exception, *, error_type: str) -> dict[str, Any]:
    """Build a redacted error dict from ``exc``."""
    return {"error": redact_token(str(exc)), "error_type": error_type}

"""Short-lived, run-scoped credentials for automatic AI autocheck containers."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass

TOKEN_PREFIX = "hive-ai-autocheck-run-v1"
TOKEN_PURPOSE = b"hive-ai:autocheck-run:v1:"


class AutocheckRunTokenError(ValueError):
    """Raised when a run token is malformed, expired, or has an invalid signature."""


@dataclass(frozen=True, slots=True)
class AutocheckRunClaims:
    """The exact Hive run a short-lived credential authorizes."""

    assignment_id: int
    response_id: int
    run_id: int
    expires_at: int


def _encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _decode(value: str) -> bytes:
    try:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except ValueError as error:
        raise AutocheckRunTokenError("Invalid Base64 in autocheck run token") from error


def _signature(secret_key: str, payload: str) -> str:
    if not secret_key:
        raise AutocheckRunTokenError("HIVE_SECRET_KEY is required for autocheck run tokens")
    digest = hmac.new(secret_key.encode(), TOKEN_PURPOSE + payload.encode(), hashlib.sha256).digest()
    return _encode(digest)


def mint_autocheck_run_token(
    secret_key: str,
    *,
    assignment_id: int,
    response_id: int,
    run_id: int,
    expires_at: int,
) -> str:
    """Create a token for tests and non-Django callers using the shared wire format."""
    claims = {
        "assignment_id": assignment_id,
        "expires_at": expires_at,
        "response_id": response_id,
        "run_id": run_id,
    }
    payload = _encode(json.dumps(claims, sort_keys=True, separators=(",", ":")).encode())
    return f"{TOKEN_PREFIX}.{payload}.{_signature(secret_key, payload)}"


def verify_autocheck_run_token(
    token: str,
    secret_key: str,
    *,
    now: int | None = None,
) -> AutocheckRunClaims:
    """Verify a token minted by Hive core and return its bound run identities."""
    try:
        prefix, payload, presented_signature = token.split(".", maxsplit=2)
    except ValueError as error:
        raise AutocheckRunTokenError("Malformed autocheck run token") from error
    if prefix != TOKEN_PREFIX:
        raise AutocheckRunTokenError("Unknown autocheck run token version")
    if not secrets_compare(presented_signature, _signature(secret_key, payload)):
        raise AutocheckRunTokenError("Invalid autocheck run token signature")
    try:
        decoded = json.loads(_decode(payload))
        claims = AutocheckRunClaims(
            assignment_id=int(decoded["assignment_id"]),
            response_id=int(decoded["response_id"]),
            run_id=int(decoded["run_id"]),
            expires_at=int(decoded["expires_at"]),
        )
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        raise AutocheckRunTokenError("Invalid autocheck run token claims") from error
    if claims.expires_at < (int(time.time()) if now is None else now):
        raise AutocheckRunTokenError("Expired autocheck run token")
    return claims


def secrets_compare(left: str, right: str) -> bool:
    """Keep signature comparison constant-time and easy to pin in tests."""
    return hmac.compare_digest(left, right)

"""Mint short-lived credentials bound to one persisted autocheck run."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

TOKEN_PREFIX = "hive-ai-autocheck-run-v1"  # noqa: S105 - a wire prefix, not a credential
TOKEN_PURPOSE = b"hive-ai:autocheck-run:v1:"


def _encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def mint_autocheck_run_token(  # noqa: PLR0913 - every bound claim is deliberately explicit
    secret_key: str,
    *,
    assignment_id: int,
    response_id: int,
    run_id: int,
    lifetime_seconds: int,
    now: int | None = None,
) -> str:
    """Return a signed token that can authorize only the named run until expiry."""
    if not secret_key:
        raise ValueError("HIVE_SECRET_KEY is required for AI autocheck run tokens")
    issued_at = int(time.time()) if now is None else now
    claims = {
        "assignment_id": assignment_id,
        "expires_at": issued_at + lifetime_seconds,
        "response_id": response_id,
        "run_id": run_id,
    }
    payload = _encode(json.dumps(claims, sort_keys=True, separators=(",", ":")).encode())
    signature = hmac.new(secret_key.encode(), TOKEN_PURPOSE + payload.encode(), hashlib.sha256).digest()
    return f"{TOKEN_PREFIX}.{payload}.{_encode(signature)}"

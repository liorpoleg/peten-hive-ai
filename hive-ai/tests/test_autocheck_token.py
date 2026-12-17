from __future__ import annotations

import pytest

from hive_ai.autocheck_token import (
    AutocheckRunTokenError,
    mint_autocheck_run_token,
    verify_autocheck_run_token,
)


def test_run_token_wire_format_matches_hive_core() -> None:
    token = mint_autocheck_run_token(
        "secret",
        assignment_id=1,
        response_id=2,
        run_id=3,
        expires_at=1060,
    )
    assert token == (
        "hive-ai-autocheck-run-v1."
        "eyJhc3NpZ25tZW50X2lkIjoxLCJleHBpcmVzX2F0IjoxMDYwLCJyZXNwb25zZV9pZCI6MiwicnVuX2lkIjozfQ."
        "lzJOFkg5FQxXqplHFY_YSZMrA7N6Vflw2ia6yFaK8JI"
    )
    assert verify_autocheck_run_token(token, "secret", now=1000).run_id == 3


def test_run_token_rejects_tampering_and_expiry() -> None:
    token = mint_autocheck_run_token(
        "secret",
        assignment_id=1,
        response_id=2,
        run_id=3,
        expires_at=1060,
    )
    with pytest.raises(AutocheckRunTokenError):
        verify_autocheck_run_token(token + "x", "secret", now=1000)
    with pytest.raises(AutocheckRunTokenError):
        verify_autocheck_run_token(token, "secret", now=1061)

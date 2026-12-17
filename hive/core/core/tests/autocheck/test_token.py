# ruff: noqa: S105

from core.autocheck.token import mint_autocheck_run_token


def test_run_token_wire_format_is_stable() -> None:
    token = mint_autocheck_run_token(
        "secret",
        assignment_id=1,
        response_id=2,
        run_id=3,
        lifetime_seconds=60,
        now=1000,
    )
    assert token == (
        "hive-ai-autocheck-run-v1."
        "eyJhc3NpZ25tZW50X2lkIjoxLCJleHBpcmVzX2F0IjoxMDYwLCJyZXNwb25zZV9pZCI6MiwicnVuX2lkIjozfQ."
        "lzJOFkg5FQxXqplHFY_YSZMrA7N6Vflw2ia6yFaK8JI"
    )

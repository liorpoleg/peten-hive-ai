"""One student resubmission must be distinguishable from another."""

from __future__ import annotations

from autocheck.input import AutocheckInput

from hive_ai_autocheck.fixtures import attempt_key_for


def _input(*, content: str = "answer", file: str | None = None) -> AutocheckInput:
    return AutocheckInput(
        file=file,
        file_name="submission.txt" if file else "",
        contents=[{"field": 1, "content": content}],
        form_fields=[{"id": 1, "name": "answer"}],
        assignment_id=42,
        description=None,
        user_gender="NonBinary",
    )


def test_an_exact_replay_has_the_same_key() -> None:
    assert attempt_key_for(_input()) == attempt_key_for(_input())


def test_a_persisted_run_is_the_attempt_identity() -> None:
    assert attempt_key_for(_input(content="first"), autocheck_run_id=17) == "autocheck-run:17"
    assert attempt_key_for(_input(content="second"), autocheck_run_id=17) == "autocheck-run:17"


def test_an_explicit_rerun_has_a_new_attempt_identity() -> None:
    assert attempt_key_for(_input(), autocheck_run_id=17) != attempt_key_for(_input(), autocheck_run_id=18)


def test_changed_form_content_has_a_different_key() -> None:
    assert attempt_key_for(_input(content="first")) != attempt_key_for(_input(content="second"))


def test_changed_file_content_has_a_different_key() -> None:
    assert attempt_key_for(_input(file="Zmlyc3Q=")) != attempt_key_for(_input(file="c2Vjb25k"))

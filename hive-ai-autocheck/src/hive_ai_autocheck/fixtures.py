"""The fixtures an AI check requests, and the one place a hanich's budget is spent.

These are contributed by a pytest entry point rather than by the framework's ``fixtures.py``, so
the framework itself has no idea they exist. They may still request the framework's own fixtures
by name -- pytest resolves fixtures across plugins -- which is how ``ai_submission`` reads the
submitted work without the framework being aware of us.
"""

from __future__ import annotations

import hashlib
import json
import mimetypes
from pathlib import PurePath
from typing import TYPE_CHECKING

import pytest

from hive_ai_autocheck.client import (
    AICheckClient,
    AICheckFile,
    AICheckRefused,
    AICheckResult,
    AICheckRubricField,
    AICheckUnavailableError,
    TraditionalAutocheck,
)
from hive_ai_autocheck.registry import deterministic_verdict
from hive_ai_autocheck.settings import settings

if TYPE_CHECKING:
    from collections.abc import Generator

    from autocheck.input import AutocheckInput

#: Requesting this fixture is what makes a test an AI check: it is the only route to a model, so
#: the plugin uses it to order AI checks last rather than relying on a marker anyone can forget.
AI_REVIEW_FIXTURE = "ai_review"


def attempt_key_for(autocheck_input: AutocheckInput, *, autocheck_run_id: int | None = None) -> str:
    """Return a stable identity for the submitted work in one autocheck request.

    New Hive versions persist every scheduled run and provide its id. That durable identity makes
    an explicit re-run different from a duplicate delivery of the same task. The content hash is
    retained as a compatibility fallback for older Hive versions.
    """
    if autocheck_run_id is not None:
        return f"autocheck-run:{autocheck_run_id}"
    payload = {
        "contents": autocheck_input.contents,
        "file": autocheck_input.file,
        "file_name": autocheck_input.file_name,
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


@pytest.fixture(scope="session")
def ai_autocheck_run() -> tuple[int | None, int | None]:
    """Read Hive's trusted response and run identities from the mounted request."""
    from autocheck.settings import settings as autocheck_settings  # noqa: PLC0415

    with autocheck_settings.hive_input_json_path.open(encoding="utf-8") as input_file:
        payload = json.load(input_file)
    response_id = payload.get("response_id")
    run_id = payload.get("autocheck_run_id")
    return (
        int(response_id) if response_id is not None else None,
        int(run_id) if run_id is not None else None,
    )


def traditional_autocheck_state() -> TraditionalAutocheck:
    """Report what the deterministic tests concluded, for the sidecar's quota gate.

    Only meaningful because AI checks are ordered after every other test in the session. A `Redo`
    from any deterministic test is a failure; anything else that ran is a pass; nothing at all
    means this exercise has no deterministic tests, which is a different thing from failing them
    and earns the larger budget.
    """
    from autocheck.output import ResponseType  # noqa: PLC0415 - keeps import order stable at load

    verdict = deterministic_verdict()
    if verdict is None:
        return TraditionalAutocheck.ABSENT
    if verdict == ResponseType.Redo:
        return TraditionalAutocheck.FAILED
    return TraditionalAutocheck.PASSED


@pytest.fixture(scope="session")
def ai_check_client() -> Generator[AICheckClient, None, None]:
    """The one route to a model, or a skip when this image was not built for AI checks.

    Session-scoped so one container opens one connection. Requesting it in an image the course
    never configured skips the test rather than failing it: an image without a sidecar URL is a
    perfectly valid image, it simply does no AI checking.
    """
    if not settings.configured:
        pytest.skip("This image has no Hive AI sidecar configured")
    client = AICheckClient(
        settings.url,
        settings.token,
        timeout_seconds=settings.timeout_seconds,
        verify=settings.verify,
    )
    try:
        yield client
    finally:
        client.close()


def _generic_filename(original: str) -> str:
    """Preserve useful suffixes without sending a student-chosen filename to the model."""
    basename = original.replace("\\", "/").rsplit("/", maxsplit=1)[-1]
    suffixes = "".join(PurePath(basename).suffixes)
    return f"submission{suffixes}" if suffixes else "submission"


@pytest.fixture(scope="session")
def ai_submission(autocheck_input: AutocheckInput) -> str:
    """The hanich's form-field work as text; uploaded files travel separately and losslessly."""
    parts = [str(entry.get("content", "")) for entry in autocheck_input.contents if entry.get("content")]
    return "\n\n".join(part for part in parts if part.strip())


@pytest.fixture(scope="session")
def ai_submission_files(autocheck_input: AutocheckInput) -> tuple[AICheckFile, ...]:
    """Expose submission files as a pytest fixture for AI checks."""
    return submission_files_for(autocheck_input)


def submission_files_for(autocheck_input: AutocheckInput) -> tuple[AICheckFile, ...]:
    """Return every raw upload Hive exposed, ready for the sidecar's provider adapter.

    Hive currently exposes one response attachment. The tuple keeps the AI wire contract ready
    for framework versions that expose more than one without another breaking change.
    """
    if not autocheck_input.file:
        return ()
    media_type = mimetypes.guess_type(autocheck_input.file_name)[0] or "application/octet-stream"
    return (
        AICheckFile(
            filename=_generic_filename(autocheck_input.file_name),
            media_type=media_type,
            data_base64=autocheck_input.file,
        ),
    )


def rubric_fields_for(autocheck_input: AutocheckInput) -> tuple[AICheckRubricField, ...]:
    """Return every staff-only response field that contributes to the evaluation."""
    rubrics: list[AICheckRubricField] = []
    for field in autocheck_input.form_fields:
        if not (field.get("segel_only") and field.get("staff_responses") and field.get("has_value")):
            continue
        rubrics.append(
            AICheckRubricField(
                field_id=int(field["id"]),
                name=str(field["name"]),
                description=str(field.get("description") or ""),
                field_type=str(field["type"]),
                lower_limit=int(field["lower_limit"]) if field.get("lower_limit") is not None else None,
                upper_limit=int(field["upper_limit"]) if field.get("upper_limit") is not None else None,
                choices=tuple(str(choice) for choice in (field.get("choices") or ())),
            ),
        )
    return tuple(rubrics)


@pytest.fixture(scope="session")
def ai_review(
    ai_check_client: AICheckClient,
    autocheck_input: AutocheckInput,
    ai_submission: str,
    ai_submission_files: tuple[AICheckFile, ...],
    ai_autocheck_run: tuple[int | None, int | None],
) -> AICheckResult:
    """One metered AI review of this submission, or a skip if the sidecar refused to run it.

    This is where the money is spent, and it is spent on the sidecar's side of the wire before any
    model is called. A refusal here is the system working: the budget is gone, the deterministic
    tests failed, or the course has AI checks switched off. In every such case the test is
    skipped, so the assignment is decided by whatever else ran. A course whose hanichim start
    *failing* because an AI budget ran out has the failure mode this whole design prevents.

    Hive's persisted run id is the attempt key, so an explicit rerun buys one review while a
    duplicate container delivery does not buy or generate a second one. Older Hive versions fall
    back to a content hash for replay protection.
    """
    response_id, run_id = ai_autocheck_run
    try:
        outcome = ai_check_client.check(
            autocheck_input.assignment_id,
            attempt_key=attempt_key_for(autocheck_input, autocheck_run_id=run_id),
            submission=ai_submission,
            response_id=response_id,
            autocheck_run_id=run_id,
            traditional_autocheck=traditional_autocheck_state(),
            files=ai_submission_files,
            rubric_fields=rubric_fields_for(autocheck_input),
        )
    except AICheckUnavailableError as error:
        pytest.skip(str(error))
    if isinstance(outcome, AICheckRefused):
        pytest.skip(f"The Hive AI sidecar refused this check: {outcome.reason}")
    return outcome

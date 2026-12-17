"""The metered AI check: what it refuses, what it spends, and what it can never emit."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from dataclasses import replace

import pytest

from hive_ai.checks import review
from hive_ai.egress import EgressClass, RedactionPolicy
from hive_ai.providers.base import (
    GenerationFile,
    GenerationRequest,
    GenerationResult,
    ModelCatalog,
    ProviderConfig,
    ProviderRejectedInputError,
)
from hive_ai.store import db
from hive_ai.store.ledger import Ledger, Quota

ASSIGNMENT = 4242
HANICH = 7

IN_CLUSTER_PROVIDER = ProviderConfig(
    kind="openai_compatible",
    endpoint="http://vllm:8000/v1",
    model="a-model",
    egress_class=EgressClass.IN_CLUSTER,
)


class RecordingProvider:
    """A provider that records what it was asked and answers with a canned completion."""

    def __init__(self, text: str) -> None:
        self._text = text
        self.calls: list[GenerationRequest] = []

    @property
    def config(self) -> ProviderConfig:
        return IN_CLUSTER_PROVIDER

    def generate(self, request: GenerationRequest) -> GenerationResult:
        self.calls.append(request)
        return GenerationResult(
            text=self._text,
            provider_kind=IN_CLUSTER_PROVIDER.kind,
            model=IN_CLUSTER_PROVIDER.model,
            egress_class=EgressClass.IN_CLUSTER,
        )

    def discover(self) -> ModelCatalog:
        msg = "a check never asks an endpoint what it serves"
        raise NotImplementedError(msg)


class ExplodingProvider(RecordingProvider):
    """A provider that fails the test if it is ever constructed."""

    def __init__(self) -> None:
        super().__init__("")
        pytest.fail("a provider was built on a path that must refuse before generating")


class RejectingProvider(RecordingProvider):
    """Act like a provider that cannot ingest the submitted file format."""

    def generate(self, request: GenerationRequest) -> GenerationResult:
        raise ProviderRejectedInputError("unsupported file type")


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    conn = db.connect(":memory:")
    yield conn
    conn.close()


@pytest.fixture
def ledger(connection: sqlite3.Connection) -> Ledger:
    return Ledger(connection)


def _request(  # noqa: PLR0913 - test requests mirror the production dataclass
    *,
    submission: str = "int main(void) { return 0; }",
    attempt_key: str = "attempt-1",
    traditional_autocheck: str = review.TRADITIONAL_ABSENT,
    checker_notes: str = "",
    files: tuple[GenerationFile, ...] = (),
    rubric_fields: tuple[review.RubricField, ...] = (),
) -> review.CheckRequest:
    return review.CheckRequest(
        assignment_id=ASSIGNMENT,
        hanich_id=HANICH,
        attempt_key=attempt_key,
        submission=submission,
        traditional_autocheck=traditional_autocheck,
        checker_notes=checker_notes,
        files=files,
        rubric_fields=rubric_fields,
    )


def _configuration(
    *,
    quota: Quota | None = None,
    provider_config: ProviderConfig | None = IN_CLUSTER_PROVIDER,
    feature_enabled: bool = True,
    pass_signal: str = "comment_only",
    egress: EgressClass = EgressClass.IN_CLUSTER,
) -> review.CourseConfiguration:
    """Build a course configuration, deriving the redaction policy from the egress class.

    The two travel together in production -- the policy is a function of the class -- so a
    test that could set one without the other would be able to describe a course that cannot
    exist.
    """
    return review.CourseConfiguration(
        quota=quota if quota is not None else Quota(),
        provider_config=provider_config,
        ceiling=egress,
        redaction=RedactionPolicy.for_egress(egress),
        base_prompt="Review the submission.",
        persona="Be terse.",
        feature_enabled=feature_enabled,
        pass_signal=pass_signal,
    )


def _run(
    ledger: Ledger,
    provider: RecordingProvider | None = None,
    *,
    request: review.CheckRequest | None = None,
    configuration: review.CourseConfiguration | None = None,
) -> review.CheckOutcome:
    built = provider if provider is not None else RecordingProvider("VERDICT: CONCERNS")
    return review.run_check(
        request if request is not None else _request(),
        configuration if configuration is not None else _configuration(),
        ledger=ledger,
        build=lambda _config, _ceiling: built,
    )


def test_a_disabled_feature_refuses_before_spending_anything(ledger: Ledger) -> None:
    outcome = _run(ledger, configuration=_configuration(feature_enabled=False))
    assert outcome.allowed is False
    assert outcome.reason == review.REASON_FEATURE_OFF
    assert ledger.spent(ASSIGNMENT) == 0


def test_no_provider_refuses_before_spending_anything(ledger: Ledger) -> None:
    outcome = _run(ledger, configuration=_configuration(provider_config=None))
    assert outcome.allowed is False
    assert outcome.reason == review.REASON_NO_PROVIDER
    assert ledger.spent(ASSIGNMENT) == 0


def test_a_failed_deterministic_autocheck_refuses_without_spending(ledger: Ledger) -> None:
    """The gating rule: do not spend a model explaining a failure the tests already named."""
    outcome = _run(
        ledger,
        request=_request(traditional_autocheck=review.TRADITIONAL_FAILED),
    )
    assert outcome.allowed is False
    assert outcome.reason == review.REASON_TRADITIONAL_NOT_PASSED
    assert ledger.spent(ASSIGNMENT) == 0


def test_staff_can_turn_the_gate_off_and_the_check_then_runs(ledger: Ledger) -> None:
    outcome = _run(
        ledger,
        request=_request(traditional_autocheck=review.TRADITIONAL_FAILED),
        configuration=_configuration(quota=Quota(require_traditional_autocheck_pass=False)),
    )
    assert outcome.allowed is True


def test_generation_spends_exactly_one_unit(ledger: Ledger) -> None:
    outcome = _run(ledger, request=_request(traditional_autocheck=review.TRADITIONAL_PASSED))
    assert outcome.allowed is True
    assert ledger.spent(ASSIGNMENT) == 1
    assert outcome.remaining == 0


def test_an_exhausted_budget_refuses_and_never_reaches_a_provider(ledger: Ledger) -> None:
    first = _run(ledger, request=_request(traditional_autocheck=review.TRADITIONAL_PASSED))
    assert first.allowed is True

    second = review.run_check(
        _request(attempt_key="attempt-2", traditional_autocheck=review.TRADITIONAL_PASSED),
        _configuration(),
        ledger=ledger,
        build=lambda _config, _ceiling: ExplodingProvider(),
    )
    assert second.allowed is False
    assert second.reason == review.REASON_EXHAUSTED


def test_the_same_attempt_key_stops_before_a_second_model_call(ledger: Ledger) -> None:
    """A replay neither pays twice nor turns idempotency into an unmetered model call."""
    _run(ledger)
    again = review.run_check(
        _request(),
        _configuration(),
        ledger=ledger,
        build=lambda _config, _ceiling: ExplodingProvider(),
    )
    assert again.allowed is False
    assert again.reason == review.REASON_ALREADY_SPENT
    assert ledger.spent(ASSIGNMENT) == 1


@pytest.mark.parametrize(
    "text",
    [
        "",
        "The code looks fine to me.",
        "VERDICT: MAYBE\n\nUnsure.",
        "Here are my findings.\nVERDICT: SATISFIED",
    ],
)
def test_an_unparseable_verdict_is_read_as_concerns(ledger: Ledger, text: str) -> None:
    """Fail towards a human. A model that ignored the format cannot advance anyone."""
    assert review.parse_verdict(text) == review.OUTCOME_CONCERNS


def test_a_satisfied_verdict_is_recognised_through_common_model_formatting() -> None:
    for text in ("VERDICT: SATISFIED", "  verdict: satisfied  ", "**VERDICT: SATISFIED**", "`VERDICT: SATISFIED`"):
        assert review.parse_verdict(text) == review.OUTCOME_SATISFIED


def test_the_verdict_line_is_stripped_from_what_a_checker_reads() -> None:
    assert review.strip_verdict_line("VERDICT: CONCERNS\n\nThe loop never terminates.") == (
        "The loop never terminates."
    )


def test_every_staff_rubric_is_prompted_and_returned_as_a_validated_raw_value(ledger: Ledger) -> None:
    rubrics = (
        review.RubricField(41, "תיעוד", "1 is weak; 6 is excellent", "number", 1, 6),
        review.RubricField(42, "תיעוד - פירוט", "Explain the score", "text"),
    )
    provider = RecordingProvider(
        'VERDICT: CONCERNS\nThe documentation needs examples.\nRUBRIC_VALUES:\n'
        '{"41":"4","42":"Clear overall, but the public API needs examples."}',
    )

    outcome = _run(ledger, provider, request=_request(rubric_fields=rubrics))

    assert outcome.allowed is True
    assert outcome.content == "The documentation needs examples."
    assert outcome.rubric_values == (
        review.RubricValue(41, "4"),
        review.RubricValue(42, "Clear overall, but the public API needs examples."),
    )
    prompt = provider.calls[0].user_prompt
    assert "תיעוד" in prompt
    assert "1 is weak; 6 is excellent" in prompt
    assert "minimum=1" in prompt
    assert "maximum=6" in prompt


@pytest.mark.parametrize(
    "rubric_json",
    [
        '{"41":"4"}',
        '{"41":"7","42":"Explanation"}',
        '{"41":"four","42":"Explanation"}',
        '{"41":"4","42":""}',
        '{"41":"4","42":"Explanation","43":"unexpected"}',
    ],
)
def test_incomplete_or_invalid_rubrics_fail_closed(ledger: Ledger, rubric_json: str) -> None:
    rubrics = (
        review.RubricField(41, "Score", "", "number", 1, 6),
        review.RubricField(42, "Details", "", "text"),
    )
    provider = RecordingProvider(f"VERDICT: SATISFIED\nLooks good.\nRUBRIC_VALUES:\n{rubric_json}")

    outcome = _run(ledger, provider, request=_request(rubric_fields=rubrics))

    assert outcome.allowed is False
    assert outcome.reason == review.REASON_INVALID_RUBRICS
    assert outcome.response_type == review.RESPONSE_TYPE_COMMENT


def test_no_rubrics_preserves_the_existing_plain_prose_contract(ledger: Ledger) -> None:
    outcome = _run(ledger, RecordingProvider("VERDICT: CONCERNS\nThe loop never terminates."))
    assert outcome.allowed is True
    assert outcome.content == "The loop never terminates."
    assert outcome.rubric_values == ()


@pytest.mark.parametrize("pass_signal", ["comment_only", "autocheck_when_satisfied"])
@pytest.mark.parametrize("outcome", [review.OUTCOME_SATISFIED, review.OUTCOME_CONCERNS])
def test_no_pass_signal_can_produce_done_or_redo(pass_signal: str, outcome: str) -> None:
    """The AI ceiling, as a property of the code rather than of a review or a prompt."""
    assert review.response_type_for(outcome, pass_signal) in {
        review.RESPONSE_TYPE_COMMENT,
        review.RESPONSE_TYPE_AUTOCHECK,
    }


def test_concerns_stay_status_neutral_even_when_staff_allow_advancing() -> None:
    assert review.response_type_for(review.OUTCOME_CONCERNS, "autocheck_when_satisfied") == (
        review.RESPONSE_TYPE_COMMENT
    )


def test_the_default_pass_signal_never_touches_the_status(ledger: Ledger) -> None:
    outcome = _run(ledger, RecordingProvider("VERDICT: SATISFIED\n\nNothing to add."))
    assert outcome.outcome == review.OUTCOME_SATISFIED
    assert outcome.response_type == review.RESPONSE_TYPE_COMMENT


def test_staff_can_opt_into_advancing_work_the_ai_is_happy_with(ledger: Ledger) -> None:
    outcome = _run(
        ledger,
        RecordingProvider("VERDICT: SATISFIED\n\nNothing to add."),
        configuration=_configuration(pass_signal="autocheck_when_satisfied"),
    )
    assert outcome.response_type == review.RESPONSE_TYPE_AUTOCHECK


def test_a_staff_name_does_not_reach_the_model(ledger: Ledger) -> None:
    """The scrubber is on the outbound path, not an instruction in the prompt.

    It only removes names it can know about -- the staff lexicon -- so a staff member's name
    typed into checker notes must not reach the model. A hanich's own free-text name is not this
    module's job; see `scrub.py` and `test_a_hanich_name_is_not_this_modules_job` below.
    """
    provider = RecordingProvider("VERDICT: CONCERNS\n\nfine")
    outcome = review.run_check(
        _request(checker_notes="Discussed with Tamar Katzenelson."),
        _configuration(),
        ledger=ledger,
        build=lambda _config, _ceiling: provider,
        staff_names={"Tamar Katzenelson": "Tamar (staff 2)"},
    )
    assert outcome.allowed
    sent = provider.calls[0].user_prompt
    assert "Katzenelson" not in sent
    assert "Tamar (staff 2)" in sent


def test_a_hanich_name_is_not_this_modules_job(ledger: Ledger) -> None:
    """A hanich's own free-text name is not scrubbed generically; see the module docstring.

    Segel and students are trusted not to write a hanich's name into their own submitted work.
    """
    provider = RecordingProvider("VERDICT: CONCERNS\n\nfine")
    _run(
        ledger,
        provider,
        request=_request(submission="# by Dani\nprint('hi')"),
    )
    sent = provider.calls[0].user_prompt
    assert "Dani" in sent


def test_the_hanich_is_identified_by_number(ledger: Ledger) -> None:
    provider = RecordingProvider("VERDICT: CONCERNS\n\nfine")
    _run(ledger, provider)
    assert f"Hanich: {HANICH}" in provider.calls[0].user_prompt


def test_checker_notes_are_dropped_for_a_public_internet_provider_without_opt_in(ledger: Ledger) -> None:
    provider = RecordingProvider("VERDICT: CONCERNS\n\nfine")
    review.run_check(
        _request(checker_notes="Struggles with pointers."),
        _configuration(egress=EgressClass.PUBLIC_INTERNET),
        ledger=ledger,
        build=lambda _config, _ceiling: provider,
    )
    assert "pointers" not in provider.calls[0].user_prompt


def test_checker_notes_reach_an_opted_in_public_internet_provider(ledger: Ledger) -> None:
    provider = RecordingProvider("VERDICT: CONCERNS\n\nfine")
    configuration = replace(
        _configuration(egress=EgressClass.PUBLIC_INTERNET),
        redaction=RedactionPolicy.for_egress(
            EgressClass.PUBLIC_INTERNET,
            allow_checkers_brief_off_cluster=True,
        ),
    )
    review.run_check(
        _request(checker_notes="Struggles with pointers."),
        configuration,
        ledger=ledger,
        build=lambda _config, _ceiling: provider,
    )
    assert "Struggles with pointers." in provider.calls[0].user_prompt


def test_a_long_submission_is_truncated_rather_than_sent_whole(ledger: Ledger) -> None:
    provider = RecordingProvider("VERDICT: CONCERNS\n\nfine")
    _run(ledger, provider, request=_request(submission="x" * (review.SUBMISSION_CHARACTER_LIMIT + 5000)))
    assert "truncated at" in provider.calls[0].user_prompt


def test_submission_files_reach_the_provider_without_text_conversion(ledger: Ledger) -> None:
    provider = RecordingProvider("VERDICT: CONCERNS\n\nfine")
    submitted_file = GenerationFile("submission.pdf", "application/pdf", "JVBERi0=")

    _run(ledger, provider, request=_request(files=(submitted_file,)))

    assert provider.calls[0].files == (submitted_file,)
    assert "Submitted files: submission.pdf" in provider.calls[0].user_prompt


def test_policy_can_remove_files_together_with_student_writing(ledger: Ledger) -> None:
    provider = RecordingProvider("VERDICT: CONCERNS\n\nfine")
    configuration = replace(
        _configuration(),
        redaction=RedactionPolicy(
            include_identities=False,
            include_checkers_brief=False,
            include_student_writing=False,
        ),
    )

    _run(
        ledger,
        provider,
        request=_request(files=(GenerationFile("submission.pdf", "application/pdf", "JVBERi0="),)),
        configuration=configuration,
    )

    assert provider.calls[0].files == ()
    assert "Submitted files" not in provider.calls[0].user_prompt


def test_a_provider_rejecting_a_file_skips_without_changing_status(ledger: Ledger) -> None:
    outcome = _run(
        ledger,
        RejectingProvider(""),
        request=_request(files=(GenerationFile("submission.bin", "application/octet-stream", "AAEC"),)),
    )

    assert outcome.allowed is False
    assert outcome.reason == review.REASON_PROVIDER_REJECTED
    assert ledger.spent(ASSIGNMENT) == 1


def test_an_unknown_autocheck_state_is_an_error_not_a_silent_default(ledger: Ledger) -> None:
    with pytest.raises(review.CheckError):
        _run(ledger, request=_request(traditional_autocheck="probably-fine"))


def test_an_exercise_without_a_deterministic_autocheck_gets_the_larger_budget(ledger: Ledger) -> None:
    _run(ledger, request=_request(traditional_autocheck=review.TRADITIONAL_ABSENT))
    assert ledger.granted(ASSIGNMENT) == Quota().without_traditional_autocheck

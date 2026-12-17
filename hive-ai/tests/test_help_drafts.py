"""Prompt and durable-cache behaviour for human-reviewed help-reply drafts."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator

import pytest

from hive_ai.egress import EgressClass, RedactionPolicy
from hive_ai.help import draft
from hive_ai.hive.help_client import HelpContext, HelpMessage
from hive_ai.providers.base import GenerationRequest, GenerationResult, ModelCatalog, ProviderConfig
from hive_ai.store import db
from hive_ai.store.help_drafts import STATUS_FAILED, STATUS_PENDING, STATUS_READY, HelpReplyDraftStore

ASSIGNMENT = 42
HANICH = 7
PROVIDER = ProviderConfig(
    kind="openai_compatible",
    endpoint="http://model:8000/v1",
    model="test-model",
    egress_class=EgressClass.IN_CLUSTER,
)


class RecordingProvider:
    """A provider fake that exposes the exact request it was sent."""

    def __init__(self) -> None:
        self.requests: list[GenerationRequest] = []

    @property
    def config(self) -> ProviderConfig:
        return PROVIDER

    def generate(self, request: GenerationRequest) -> GenerationResult:
        self.requests.append(request)
        return GenerationResult(
            text="Try tracing the loop once, then compare the expected value.",
            provider_kind=PROVIDER.kind,
            model=PROVIDER.model,
            egress_class=EgressClass.IN_CLUSTER,
        )

    def discover(self) -> ModelCatalog:
        raise NotImplementedError


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    conn = db.connect(":memory:")
    yield conn
    conn.close()


def _context(*, checkers_brief: str = "Needs short, concrete hints.") -> HelpContext:
    return HelpContext(
        help_id=12,
        assignment_id=ASSIGNMENT,
        hanich_id=HANICH,
        program_id=3,
        program_name="Program",
        subject_name="Subject",
        module_name="Module",
        exercise_name="Exercise",
        title="Why does this fail?",
        checkers_brief=checkers_brief,
        messages=(
            HelpMessage(role="Hanich", contents="I do not understand this error.", file_name="", id=1),
            HelpMessage(role="Staff", contents="What did you expect to happen?", file_name="", id=2),
        ),
        instruction="Write a function that returns its input.",
        files=(),
        warnings=(),
    )


def _configuration(*, redaction: RedactionPolicy | None = None) -> draft.HelpDraftConfiguration:
    return draft.HelpDraftConfiguration(
        provider_config=PROVIDER,
        ceiling=EgressClass.IN_CLUSTER,
        redaction=redaction or RedactionPolicy.for_egress(EgressClass.IN_CLUSTER),
        base_prompt="Be kind and specific.",
        persona="Use Hebrew when appropriate.",
    )


def test_checker_brief_is_included_only_when_the_current_policy_allows_it() -> None:
    context = _context()
    included = draft.prepare(context, _configuration())
    excluded = draft.prepare(
        context,
        _configuration(
            redaction=RedactionPolicy.for_egress(
                EgressClass.NETWORK_ATTACHED,
                allow_checkers_brief_off_cluster=False,
            )
        ),
    )

    assert "Needs short, concrete hints." in included.user_prompt
    assert "Needs short, concrete hints." not in excluded.user_prompt
    assert included.context_hash != excluded.context_hash


def test_generated_draft_is_only_a_markdown_reply_and_not_a_hive_write() -> None:
    provider = RecordingProvider()
    context = _context()
    configuration = _configuration()
    prepared = draft.prepare(context, configuration)

    outcome = draft.generate(context, configuration, prepared, build=lambda _config, _ceiling: provider)

    assert outcome.content.startswith("Try tracing")
    assert provider.requests[0].max_output_tokens == 1200
    assert provider.requests[0].temperature == 0.2
    assert "Visible help thread:" in provider.requests[0].user_prompt


def test_same_context_is_cached_without_charging_the_student_budget(connection: sqlite3.Connection) -> None:
    store = HelpReplyDraftStore(connection)

    first = store.reserve(
        help_id=12,
        assignment_id=ASSIGNMENT,
        context_hash="same-context",
        output_ref="help-reply:12:same-context",
        actor="checker",
    )
    assert first.should_generate is True
    store.complete(
        first.draft.output_ref,
        content="A draft",
        model="test-model",
        egress_class="in_cluster",
    )

    again = store.reserve(
        help_id=12,
        assignment_id=ASSIGNMENT,
        context_hash="same-context",
        output_ref="help-reply:12:same-context",
        actor="checker",
    )
    assert again.should_generate is False
    assert again.draft.status == STATUS_READY
    assert again.draft.content == "A draft"
    assert connection.execute("SELECT COUNT(*) AS count FROM budget_spends").fetchone()["count"] == 0


def test_failed_context_can_be_retried_by_an_explicit_staff_request(connection: sqlite3.Connection) -> None:
    store = HelpReplyDraftStore(connection)
    first = store.reserve(
        help_id=12,
        assignment_id=ASSIGNMENT,
        context_hash="failed-context",
        output_ref="help-reply:12:failed-context",
        actor="checker",
    )
    failed = store.fail(first.draft.output_ref, "provider_rejected_input")
    assert failed.status == STATUS_FAILED

    retried = store.reserve(
        help_id=12,
        assignment_id=ASSIGNMENT,
        context_hash="failed-context",
        output_ref="help-reply:12:failed-context",
        actor="checker-two",
    )

    assert retried.should_generate is True
    assert retried.reason == "retried"
    assert retried.draft.status == STATUS_PENDING
    assert retried.draft.failure_reason == ""
    assert retried.draft.requested_by == "checker-two"

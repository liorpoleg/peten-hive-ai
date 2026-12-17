"""Assemble, meter and run one AI check over a submission.

Everything safety-bearing about an AI check is in this module and in the ledger it calls, never
in the prompt text staff edit:

- The ledger is consulted, and budget is *spent*, before a provider is constructed. A refusal
  returns before any student writing is assembled, let alone sent.
- The provider is built through the registry, so the course egress ceiling is enforced on this
  path exactly as on every other.
- Free text is scrubbed of names on the way out, because the model must never receive one.
- The verdict is decided from a parsed token, and anything unparseable is read as *concerns*.
  Failing towards "a human should look at this" is the only safe direction, and it is a property
  of this code rather than of the model's willingness to follow a format instruction.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from hive_ai import scrub
from hive_ai.egress import EgressClass, RedactionPolicy
from hive_ai.providers.base import (
    GenerationFile,
    GenerationRequest,
    ModelProvider,
    ProviderConfig,
    ProviderGenerationError,
    ProviderRejectedInputError,
)
from hive_ai.providers.registry import build_provider
from hive_ai.store.ledger import Ledger, Quota
from hive_ai.store.settings_store import DEFAULT_PASS_SIGNAL

#: How a provider gets built. Injected so tests can run the whole path without a network.
type ProviderFactory = Callable[[ProviderConfig, EgressClass], ModelProvider]

#: What the framework should post. The AI ceiling, expressed as the only two values that can ever
#: leave this module: Comment changes no status, AutoCheck is the ceiling itself.
RESPONSE_TYPE_COMMENT = "Comment"
RESPONSE_TYPE_AUTOCHECK = "AutoCheck"

#: The verdicts a check can reach. "concerns" is also the fallback for anything unrecognised.
OUTCOME_SATISFIED = "satisfied"
OUTCOME_CONCERNS = "concerns"

#: The traditional autocheck's state, as the framework reports it.
TRADITIONAL_ABSENT = "absent"
TRADITIONAL_PASSED = "passed"
TRADITIONAL_FAILED = "failed"
TRADITIONAL_STATES = frozenset({TRADITIONAL_ABSENT, TRADITIONAL_PASSED, TRADITIONAL_FAILED})

#: Refusal reasons. These are wire values the framework matches on, so they are stable strings.
REASON_FEATURE_OFF = "feature_disabled"
REASON_NO_PROVIDER = "no_provider"
REASON_EXHAUSTED = "budget_exhausted"
REASON_TRADITIONAL_NOT_PASSED = "traditional_autocheck_not_passed"
REASON_GENERATED = "generated"
REASON_ALREADY_SPENT = "already_spent"
REASON_PROVIDER_REJECTED = "provider_rejected_input"
REASON_PROVIDER_FAILED = "provider_generation_failed"
REASON_INVALID_RUBRICS = "invalid_rubric_output"

#: The feature name the ledger records this spend under. Budget is cross-feature, so this is a
#: label for the audit trail rather than a separate allowance.
FEATURE = "ai_autocheck"

#: A submission is bounded before it is sent. A runaway file should cost a truncated prompt, not
#: an unbounded bill or a provider-side rejection that reads like an outage.
SUBMISSION_CHARACTER_LIMIT = 24000

#: A review spec is staff guidance, not a document; bound it so a mistaken path cannot bloat
#: every prompt.
REVIEW_SPEC_CHARACTER_LIMIT = 8000

#: The line the model is asked to open with, and the token this module parses back out of it.
VERDICT_PREFIX = "VERDICT:"
RUBRIC_VALUES_MARKER = "RUBRIC_VALUES:"

_FORMAT_INSTRUCTION = (
    "Begin your reply with a single line of exactly "
    "'" + VERDICT_PREFIX + " SATISFIED' or '" + VERDICT_PREFIX + " CONCERNS', then write your "
    "findings for a human checker to read. SATISFIED means you found nothing a checker needs to "
    "act on. Anything else is CONCERNS."
)

_STANDING_INSTRUCTION = (
    "You are reviewing one submission in a course. You are not the checker and you cannot pass "
    "or fail anyone; address your findings directly to the student in language suitable to show "
    "them, while a human checker makes the final decision. People are identified by number only, "
    "and you will not be told anyone's name."
)

logger = logging.getLogger(__name__)


class CheckError(RuntimeError):
    """Raised when a check was asked for in terms this module cannot interpret."""


@dataclass(frozen=True, slots=True)
class CheckRequest:
    """One request for an AI check, as the autocheck framework sends it.

    ``attempt_key`` is the framework's idempotency handle. The same key spends once, so a
    container retried after a network failure does not pay twice for one review.
    """

    assignment_id: int
    hanich_id: int
    attempt_key: str
    submission: str
    exercise_name: str = ""
    subject_name: str = ""
    module_name: str = ""
    traditional_autocheck: str = TRADITIONAL_ABSENT
    checker_notes: str = ""
    extra_context: Mapping[str, str] = field(default_factory=dict)
    files: tuple[GenerationFile, ...] = ()
    rubric_fields: tuple[RubricField, ...] = ()
    #: Staff-authored, per-exercise instructions on what to look for (``ai-review.md``).
    review_spec: str = ""

    @property
    def has_traditional_autocheck(self) -> bool:
        """Report whether the exercise also runs a deterministic autocheck."""
        return self.traditional_autocheck != TRADITIONAL_ABSENT


@dataclass(frozen=True, slots=True)
class CheckOutcome:
    """What the framework is told, and nothing more.

    ``response_type`` is computed here rather than by the caller, so the ceiling is applied on the
    server side too. The framework clamps again on receipt; neither clamp trusts the other.
    """

    allowed: bool
    reason: str
    outcome: str = OUTCOME_CONCERNS
    content: str = ""
    response_type: str = RESPONSE_TYPE_COMMENT
    remaining: int = 0
    model: str = ""
    egress_class: str = ""
    rubric_values: tuple[RubricValue, ...] = ()


@dataclass(frozen=True, slots=True)
class RubricField:
    """One staff-only exercise field the model must evaluate."""

    field_id: int
    name: str
    description: str
    field_type: str
    lower_limit: int | None = None
    upper_limit: int | None = None
    choices: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class RubricValue:
    """A validated raw Hive value for one staff-only rubric field."""

    field_id: int
    content: str


@dataclass(frozen=True, slots=True)
class CourseConfiguration:
    """Everything staff have chosen, as it stands at the moment of one check.

    Read once by the caller and passed as a unit, so a check cannot see the quota from before a
    staff edit and the ceiling from after it. It also keeps the one genuinely dangerous argument
    -- the egress ceiling -- next to the provider it governs rather than several parameters away.
    """

    quota: Quota
    provider_config: ProviderConfig | None
    ceiling: EgressClass
    redaction: RedactionPolicy
    base_prompt: str
    persona: str
    feature_enabled: bool
    pass_signal: str = DEFAULT_PASS_SIGNAL


def parse_verdict(text: str) -> str:
    """Read the model's verdict token, treating anything unrecognised as concerns.

    The direction of the fallback is the point. A model that ignored the format instruction, an
    empty completion, and a truncated response all resolve to "concerns", which is the outcome
    that changes no status and puts the work in front of a human.
    """
    for line in text.splitlines():
        stripped = line.strip().lstrip("#*` ").strip()
        if not stripped:
            continue
        upper = stripped.upper()
        if upper.startswith(VERDICT_PREFIX) and "SATISFIED" in upper[len(VERDICT_PREFIX) :]:
            return OUTCOME_SATISFIED
        break
    return OUTCOME_CONCERNS


def strip_verdict_line(text: str) -> str:
    """Remove the machine-readable first line, leaving the prose a checker reads."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        stripped = line.strip().lstrip("#*` ").strip()
        if not stripped:
            continue
        if stripped.upper().startswith(VERDICT_PREFIX):
            return "\n".join(lines[index + 1 :]).strip()
        break
    return text.strip()


def _rubric_instruction(fields: tuple[RubricField, ...]) -> str:
    """Describe staff-only evaluation fields and their exact machine-readable contract."""
    if not fields:
        return ""
    definitions: list[str] = []
    for rubric in fields:
        constraints = [f"type={rubric.field_type}"]
        if rubric.lower_limit is not None:
            constraints.append(f"minimum={rubric.lower_limit}")
        if rubric.upper_limit is not None:
            constraints.append(f"maximum={rubric.upper_limit}")
        if rubric.choices:
            constraints.append("choices=" + json.dumps(rubric.choices, ensure_ascii=False))
        definitions.append(
            f"- id={rubric.field_id}; name={rubric.name!r}; {'; '.join(constraints)}"
            + (f"\n  Guidance: {rubric.description}" if rubric.description.strip() else "")
        )
    ids = ", ".join(str(field.field_id) for field in fields)
    return (
        "Evaluate every staff-only rubric below as well as writing the student-facing findings.\n"
        + "\n".join(definitions)
        + "\n\nAfter the findings, write the line '"
        + RUBRIC_VALUES_MARKER
        + "' followed by exactly one JSON object. Its keys must be the field ids "
        + f"({ids}) and it must contain every id exactly once. Values must be strings in Hive's raw format: "
        + "text for text fields, one integer for number or multiple-choice fields, and comma-separated integers "
        + "for multi-response fields. Do not put Markdown or commentary in numeric values. These values are "
        + "staff-only, so do not repeat them in the student-facing findings."
    )


def _normalise_rubric_value(  # noqa: PLR0911, PLR0912 - each Hive field type has distinct validation
    field: RubricField,
    value: object,
) -> str | None:
    """Return one Hive-valid raw value, or none when the provider broke the contract."""
    if not isinstance(value, str):
        return None
    content = value.strip()
    if not content:
        return None
    if field.field_type == "text":
        return content
    if field.field_type in {"number", "multiple"}:
        try:
            number = int(content)
        except ValueError:
            return None
        if str(number) != content:
            return None
        if field.lower_limit is not None and number < field.lower_limit:
            return None
        if field.upper_limit is not None and number > field.upper_limit:
            return None
        return content
    if field.field_type == "multiResponse":
        try:
            numbers = [int(part) for part in content.split(",")]
        except ValueError:
            return None
        if not numbers or ",".join(str(number) for number in numbers) != content:
            return None
        if field.lower_limit is not None and min(numbers) < field.lower_limit:
            return None
        if field.upper_limit is not None and max(numbers) > field.upper_limit:
            return None
        return content
    return None


def parse_rubric_values(  # noqa: PLR0911 - malformed output fails at its exact boundary
    text: str,
    fields: tuple[RubricField, ...],
) -> tuple[str, tuple[RubricValue, ...]] | None:
    """Separate prose from a complete, valid staff-only rubric JSON object."""
    if not fields:
        return strip_verdict_line(text), ()
    prose, marker, raw_values = text.rpartition(RUBRIC_VALUES_MARKER)
    if not marker:
        return None
    candidate = raw_values.strip()
    if candidate.startswith("```json") and candidate.endswith("```"):
        candidate = candidate[len("```json") : -len("```")].strip()
    elif candidate.startswith("```") and candidate.endswith("```"):
        candidate = candidate[len("```") : -len("```")].strip()
    try:
        decoded = json.loads(candidate)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(decoded, dict):
        return None
    expected_ids = {str(field.field_id) for field in fields}
    if set(decoded) != expected_ids:
        return None
    values: list[RubricValue] = []
    for rubric in fields:
        content = _normalise_rubric_value(rubric, decoded[str(rubric.field_id)])
        if content is None:
            return None
        values.append(RubricValue(field_id=rubric.field_id, content=content))
    return strip_verdict_line(prose), tuple(values)


def response_type_for(outcome: str, pass_signal: str) -> str:
    """Return the Hive response type a verdict maps to under the course's pass signal.

    Two values are reachable and no third one is. "Done" and "Redo" are not expressible here,
    which is what keeps the AI ceiling a property of the code rather than of a review.
    """
    if outcome == OUTCOME_SATISFIED and pass_signal == "autocheck_when_satisfied":
        return RESPONSE_TYPE_AUTOCHECK
    return RESPONSE_TYPE_COMMENT


def load_review_spec(curriculum_root: str, on_creation_data: Mapping[str, object]) -> str:
    """Read an exercise's review spec from the read-only curriculum mirror, or return "".

    The path comes from ``on_creation_data.hive_ai.review_spec`` and is relative to the
    curriculum root. Staff author it, but it is still resolved and confined: anything that is not
    a Markdown file inside the root is ignored rather than read.
    """
    section = on_creation_data.get("hive_ai") if isinstance(on_creation_data, Mapping) else None
    relative = section.get("review_spec") if isinstance(section, Mapping) else None
    if not isinstance(relative, str) or not relative.strip():
        return ""
    root = Path(curriculum_root).resolve()
    candidate = (root / relative.strip().lstrip("/\\")).resolve()
    if not candidate.is_relative_to(root) or candidate.suffix.lower() != ".md":
        logger.warning("Ignoring review spec outside the curriculum or not Markdown: %s", relative)
        return ""
    try:
        text = candidate.read_text(encoding="utf-8")
    except OSError:
        logger.warning("Review spec %s could not be read", relative)
        return ""
    return _truncate(text, REVIEW_SPEC_CHARACTER_LIMIT)


def _truncate(text: str, limit: int = SUBMISSION_CHARACTER_LIMIT) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n\n[... truncated at {limit} characters ...]"


def build_prompts(
    request: CheckRequest,
    *,
    base_prompt: str,
    persona: str,
    policy: RedactionPolicy,
    staff_names: Mapping[str, str] | None = None,
) -> tuple[str, str]:
    """Assemble the system and user prompts, scrubbed, in the documented layer order.

    Base prompt, then the program persona, then the exercise's place in the curriculum, then the
    student's writing. Staff own every layer's text. None of them can reach past the standing and
    format instructions -- not because those are appended last, but because no safety property in
    this module reads the model's cooperation: the verdict parse fails closed and the ceiling is
    applied to the parsed value.
    """
    system = "\n\n".join(
        part
        for part in (
            _STANDING_INSTRUCTION,
            base_prompt.strip(),
            persona.strip(),
            _FORMAT_INSTRUCTION,
        )
        if part
    )

    location = " / ".join(part for part in (request.subject_name, request.module_name, request.exercise_name) if part)
    sections = [f"Exercise: {location}" if location else "", f"Hanich: {request.hanich_id}"]
    if request.has_traditional_autocheck:
        sections.append(f"Deterministic autocheck: {request.traditional_autocheck}")
    sections.extend(f"{name}: {value}" for name, value in request.extra_context.items() if value)
    if request.rubric_fields:
        sections.append(_rubric_instruction(request.rubric_fields))
    if request.review_spec.strip():
        # Course content written by staff, like the base prompt and persona, so it is not student
        # data and is not gated by the redaction policy.
        sections.append("Exercise review specification (staff-authored):\n" + request.review_spec.strip())
    if request.checker_notes and policy.include_checkers_brief:
        sections.append("Checker notes (staff-only):\n" + request.checker_notes)
    if policy.include_student_writing and request.submission:
        sections.append("Submitted work:\n" + _truncate(request.submission))
    if policy.include_student_writing and request.files:
        sections.append("Submitted files: " + ", ".join(file.filename for file in request.files))

    user = "\n\n".join(section for section in sections if section)
    return scrub.scrub(system, staff_names), scrub.scrub(user, staff_names)


def run_check(  # noqa: PLR0911 - each early return is a distinct fail-closed refusal
    request: CheckRequest,
    configuration: CourseConfiguration,
    *,
    ledger: Ledger,
    build: ProviderFactory | None = None,
    staff_names: Mapping[str, str] | None = None,
) -> CheckOutcome:
    """Run one metered AI check, or refuse and say why.

    The order of the guards is deliberate and is the whole design. Cheap policy refusals come
    first, then budget is spent, and only then is a provider constructed and student writing
    assembled. Nothing before the spend can reach a model, and nothing after it can skip one.

    ``build`` is the provider factory, injected so tests can supply a stub without a network. It
    defaults to the real registry, which is the only thing that can construct a provider that
    actually calls out.
    """
    factory = build if build is not None else build_provider

    if not configuration.feature_enabled:
        return CheckOutcome(allowed=False, reason=REASON_FEATURE_OFF)
    if configuration.provider_config is None:
        return CheckOutcome(allowed=False, reason=REASON_NO_PROVIDER)
    if request.traditional_autocheck not in TRADITIONAL_STATES:
        msg = f"Unknown traditional autocheck state {request.traditional_autocheck!r}"
        raise CheckError(msg)
    if configuration.quota.require_traditional_autocheck_pass and request.traditional_autocheck == TRADITIONAL_FAILED:
        # Spending a model on work that already failed a deterministic test buys nothing: the
        # concrete failure is a better message than anything a review could add on top of it.
        return CheckOutcome(allowed=False, reason=REASON_TRADITIONAL_NOT_PASSED)

    ledger.ensure_initial_grant(
        request.assignment_id,
        configuration.quota,
        has_traditional_autocheck=request.has_traditional_autocheck,
    )
    spend = ledger.try_spend(
        request.assignment_id,
        feature=FEATURE,
        spend_key=f"assignment:{request.assignment_id}:{FEATURE}:{request.attempt_key}",
        hanich_id=request.hanich_id,
    )
    if spend.reason == "already_spent":
        # Idempotency must stop before generation. Re-running a provider for an identical request
        # would turn a replay into an unmetered model call even though the ledger charged only the
        # first one. The framework treats this refusal as a skipped AI test, so deterministic
        # checks still decide the assignment.
        return CheckOutcome(
            allowed=False,
            reason=REASON_ALREADY_SPENT,
            remaining=spend.remaining,
        )
    if spend.denied:
        return CheckOutcome(allowed=False, reason=REASON_EXHAUSTED, remaining=0)

    system_prompt, user_prompt = build_prompts(
        request,
        base_prompt=configuration.base_prompt,
        persona=configuration.persona,
        policy=configuration.redaction,
        staff_names=staff_names,
    )
    provider = factory(configuration.provider_config, configuration.ceiling)
    files = request.files if configuration.redaction.include_student_writing else ()
    try:
        max_output_tokens = min(16384, 2048 + len(request.rubric_fields) * 192)
        result = provider.generate(
            GenerationRequest(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                files=files,
                max_output_tokens=max_output_tokens,
            )
        )
    except ProviderRejectedInputError as error:
        logger.warning("AI check provider rejected request content: %s", error)
        return CheckOutcome(
            allowed=False,
            reason=REASON_PROVIDER_REJECTED,
            remaining=spend.remaining,
            egress_class=configuration.provider_config.egress_class.wire_name,
        )
    except ProviderGenerationError as error:
        logger.warning("AI check provider generation failed: %s", error)
        return CheckOutcome(
            allowed=False,
            reason=REASON_PROVIDER_FAILED,
            remaining=spend.remaining,
            egress_class=configuration.provider_config.egress_class.wire_name,
        )

    outcome = parse_verdict(result.text)
    parsed = parse_rubric_values(result.text, request.rubric_fields)
    if parsed is None:
        logger.warning("AI check provider returned incomplete or invalid rubric values")
        return CheckOutcome(
            allowed=False,
            reason=REASON_INVALID_RUBRICS,
            remaining=spend.remaining,
            model=result.model,
            egress_class=result.egress_class.wire_name,
        )
    content, rubric_values = parsed
    return CheckOutcome(
        allowed=True,
        reason=REASON_GENERATED,
        outcome=outcome,
        content=content,
        response_type=response_type_for(outcome, configuration.pass_signal),
        remaining=spend.remaining,
        model=result.model,
        egress_class=result.egress_class.wire_name,
        rubric_values=rubric_values,
    )

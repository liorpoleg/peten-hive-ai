"""Generate and safely apply staff-reviewed rubric proposals for a whole cohort."""

from __future__ import annotations

import base64
import copy
import hashlib
import json
import math
import mimetypes
import secrets
from dataclasses import asdict, dataclass
from typing import Any, cast

import httpx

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

MAX_ASSIGNMENTS = 100
MIN_SUBMISSIONS = 2
PERCENT_MAX = 100
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_TOTAL_FILE_BYTES = 50 * 1024 * 1024
MAX_SUBMISSION_CHARACTERS = 24_000
SUPPORTED_RUBRIC_TYPES = frozenset({"number", "multiple"})


class CollectiveReviewError(RuntimeError):
    """A stable, non-sensitive failure that may be shown to staff."""

    def __init__(self, code: str, message: str) -> None:
        """Keep a machine-readable code beside the safe staff-facing message."""
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True, slots=True)
class CollectiveRubric:
    """One numeric staff-only form field used as a grading rubric."""

    field_id: int
    name: str
    description: str
    field_type: str
    lower_limit: int | None
    upper_limit: int | None
    choices: tuple[str, ...] = ()

    def public_dict(self) -> dict[str, object]:
        """Return the subset consumed by the Hive frontend."""
        return {
            "field_id": self.field_id,
            "name": self.name,
            "type": self.field_type,
            "lower_limit": self.lower_limit,
            "upper_limit": self.upper_limit,
        }


@dataclass(frozen=True, slots=True)
class CollectiveSubmission:
    """The latest submitted response for one assignment, identified without a name."""

    assignment_id: int
    hanich_id: int
    response_id: int
    key: str
    text: str
    files: tuple[GenerationFile, ...] = ()


@dataclass(frozen=True, slots=True)
class CollectiveContext:
    """Trusted Hive context for one cohort-wide provider call."""

    exercise_id: int
    program_id: int
    program_name: str
    subject_name: str
    module_name: str
    exercise_name: str
    rubrics: tuple[CollectiveRubric, ...]
    submissions: tuple[CollectiveSubmission, ...]
    warnings: tuple[str, ...] = ()

    @property
    def source_hash(self) -> str:
        """Fingerprint inputs so retries and weight-only changes do not call the model again."""
        payload = {
            "exercise_id": self.exercise_id,
            "rubrics": [asdict(rubric) for rubric in self.rubrics],
            "submissions": [
                {
                    "assignment_id": item.assignment_id,
                    "hanich_id": item.hanich_id,
                    "response_id": item.response_id,
                    "key": item.key,
                    "text": item.text,
                    "files": [
                        {
                            "filename": file.filename,
                            "media_type": file.media_type,
                            "sha256": hashlib.sha256(file.data_base64.encode()).hexdigest(),
                        }
                        for file in item.files
                    ],
                }
                for item in self.submissions
            ],
        }
        encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class GeneratedCollectiveReview:
    """Validated provider output plus accounting metadata."""

    generation: list[dict[str, object]]
    model: str
    egress_class: str
    input_tokens: int | None
    output_tokens: int | None


def _object(value: object, code: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise CollectiveReviewError(code, "Hive returned an unexpected response.")
    return value


def _collection(value: object, code: str) -> list[dict[str, Any]]:
    values = value.get("results") if isinstance(value, dict) and "results" in value else value
    if not isinstance(values, list):
        raise CollectiveReviewError(code, "Hive returned an unexpected response.")
    return [_object(item, code) for item in values]


def _integer(value: object, code: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise CollectiveReviewError(code, "Hive returned an unexpected response.")
    try:
        return int(value)
    except (TypeError, ValueError) as error:
        raise CollectiveReviewError(code, "Hive returned an unexpected response.") from error


def _optional_integer(value: object) -> int | None:
    if value is None or isinstance(value, bool) or not isinstance(value, (int, str)):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""


class HiveCollectiveClient:
    """Read and write collective review data through the acting staff member's Hive API."""

    def __init__(
        self,
        core_base_url: str,
        token: str,
        *,
        file_base_url: str | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        """Open a short-lived API client authenticated as the acting staff member."""
        self._file_base_url = (file_base_url or core_base_url).rstrip("/")
        self._client = httpx.Client(
            base_url=core_base_url.rstrip("/"),
            timeout=30.0,
            transport=transport,
            headers={"Authorization": f"Bearer {token}"},
        )

    def close(self) -> None:
        """Close the underlying connection pool."""
        self._client.close()

    def _get(self, path: str, *, params: dict[str, str] | None = None, code: str) -> object:
        try:
            response = self._client.get(path, params=params)
        except httpx.HTTPError as error:
            raise CollectiveReviewError("core_unavailable", "Hive is unavailable.") from error
        if response.status_code == httpx.codes.NOT_FOUND:
            raise CollectiveReviewError(code, "The requested Hive object is unavailable.")
        if response.status_code != httpx.codes.OK:
            raise CollectiveReviewError("core_unavailable", "Hive is unavailable.")
        try:
            return response.json()
        except ValueError as error:
            raise CollectiveReviewError("core_unavailable", "Hive returned an unexpected response.") from error

    def _download(self, assignment_id: int, response_id: int, filename: str) -> GenerationFile | None:
        path = f"/assignments/{assignment_id}/responses/{response_id}/student_files/"
        try:
            with self._client.stream("GET", f"{self._file_base_url}{path}") as response:
                if response.status_code != httpx.codes.OK:
                    return None
                data = bytearray()
                for part in response.iter_bytes():
                    data.extend(part)
                    if len(data) > MAX_FILE_BYTES:
                        return None
        except httpx.HTTPError:
            return None
        if not data:
            return None
        media_type = response.headers.get("content-type", "").split(";", maxsplit=1)[0].strip().lower()
        if not media_type:
            media_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        suffix = filename.replace("\\", "/").rsplit("/", maxsplit=1)[-1]
        return GenerationFile(
            filename=f"assignment-{assignment_id}-{suffix}",
            media_type=media_type,
            data_base64=base64.b64encode(data).decode("ascii"),
        )

    def load(self, exercise_id: int) -> CollectiveContext:
        """Load rubrics and each student's latest submission through Hive's API."""
        exercise = _object(
            self._get(f"/course/exercises/{exercise_id}/", code="exercise_not_found"),
            "exercise_not_found",
        )
        module_id = _integer(exercise.get("parent_module"), "exercise_not_found")
        module = _object(self._get(f"/course/modules/{module_id}/", code="exercise_not_found"), "exercise_not_found")
        subject_id = _integer(module.get("parent_subject"), "exercise_not_found")
        subject = _object(
            self._get(f"/course/subjects/{subject_id}/", code="exercise_not_found"),
            "exercise_not_found",
        )
        program_id = _integer(subject.get("parent_program"), "exercise_not_found")
        program = _object(
            self._get(f"/course/programs/{program_id}/", code="exercise_not_found"),
            "exercise_not_found",
        )

        fields = _collection(
            self._get(f"/course/exercises/{exercise_id}/fields/", code="rubrics_unavailable"),
            "rubrics_unavailable",
        )
        rubrics = tuple(
            CollectiveRubric(
                field_id=_integer(field.get("id"), "rubrics_unavailable"),
                name=_text(field.get("name")),
                description=_text(field.get("description")),
                field_type=_text(field.get("type")),
                lower_limit=_optional_integer(field.get("lower_limit")),
                upper_limit=_optional_integer(field.get("upper_limit")),
                choices=tuple(str(choice) for choice in (field.get("choices") or [])),
            )
            for field in fields
            if field.get("staff_responses") is True
            and field.get("has_value") is True
            and field.get("type") in SUPPORTED_RUBRIC_TYPES
        )
        if not rubrics:
            raise CollectiveReviewError(
                "no_numeric_rubrics",
                "This exercise has no numeric staff rubric fields to review.",
            )

        assignments = _collection(
            self._get(
                "/assignments/",
                params={"exercise__id": str(exercise_id)},
                code="assignments_unavailable",
            ),
            "assignments_unavailable",
        )
        if len(assignments) >= MAX_ASSIGNMENTS:
            raise CollectiveReviewError(
                "cohort_too_large",
                f"Collective review currently supports fewer than {MAX_ASSIGNMENTS} assignments at once.",
            )

        warnings: list[str] = []
        submissions: list[CollectiveSubmission] = []
        total_file_bytes = 0
        for assignment in assignments:
            assignment_id = _integer(assignment.get("id"), "assignments_unavailable")
            hanich_id = _integer(assignment.get("user"), "assignments_unavailable")
            responses = _collection(
                self._get(
                    f"/assignments/{assignment_id}/responses/",
                    code="submissions_unavailable",
                ),
                "submissions_unavailable",
            )
            submitted = [response for response in responses if response.get("response_type") == "Submission"]
            if not submitted:
                warnings.append(f"Student #{hanich_id} has no submitted response and was skipped.")
                continue
            latest = max(submitted, key=lambda response: (_text(response.get("date")), int(response.get("id", 0))))
            response_id = _integer(latest.get("id"), "submissions_unavailable")
            parts = []
            for content in latest.get("contents") or []:
                item = _object(content, "submissions_unavailable")
                parts.append(f"Field {item.get('field')}: {_text(item.get('content'))}")
            submission_text = "\n".join(parts)[:MAX_SUBMISSION_CHARACTERS]
            files: tuple[GenerationFile, ...] = ()
            filename = _text(latest.get("file_name"))
            if filename:
                file = self._download(assignment_id, response_id, filename)
                if file is None:
                    warnings.append(f"Student #{hanich_id}'s submitted file could not be included.")
                else:
                    file_size = len(file.data_base64) * 3 // 4
                    if total_file_bytes + file_size <= MAX_TOTAL_FILE_BYTES:
                        files = (file,)
                        total_file_bytes += file_size
                    else:
                        warnings.append("Some submitted files were omitted because the cohort exceeded 50 MB.")
            if not submission_text and not files:
                warnings.append(f"Student #{hanich_id}'s latest submission had no readable content and was skipped.")
                continue
            submissions.append(
                CollectiveSubmission(
                    assignment_id=assignment_id,
                    hanich_id=hanich_id,
                    response_id=response_id,
                    key=f"assignment:{assignment_id}:response:{response_id}",
                    text=submission_text,
                    files=files,
                )
            )
        if len(submissions) < MIN_SUBMISSIONS:
            raise CollectiveReviewError(
                "not_enough_submissions",
                "At least two students need a submitted response for collective review.",
            )
        return CollectiveContext(
            exercise_id=exercise_id,
            program_id=program_id,
            program_name=_text(program.get("name")),
            subject_name=_text(subject.get("name")),
            module_name=_text(module.get("name")),
            exercise_name=_text(exercise.get("name")),
            rubrics=rubrics,
            submissions=tuple(submissions),
            warnings=tuple(dict.fromkeys(warnings)),
        )

    def post(self, assignment_id: int, rubrics: list[dict[str, object]]) -> int:
        """Post one staff-only Comment containing the accepted rubric values."""
        payload = {
            "contents": [
                {
                    "field": _integer(rubric["field_id"], "invalid_preview"),
                    "content": str(rubric["content"]),
                }
                for rubric in rubrics
            ],
            "dear_student": False,
            "hide_checker_name": False,
            "segel_only": True,
            "response_type": "Comment",
        }
        try:
            response = self._client.post(f"/assignments/{assignment_id}/responses/", json=payload)
        except httpx.HTTPError as error:
            raise CollectiveReviewError("post_failed", "Hive could not post all rubric reviews.") from error
        if response.status_code != httpx.codes.CREATED:
            raise CollectiveReviewError("post_failed", "Hive could not post all rubric reviews.")
        try:
            body = _object(response.json(), "post_failed")
        except ValueError as error:
            raise CollectiveReviewError("post_failed", "Hive returned an unexpected response after posting.") from error
        return _integer(body.get("id"), "post_failed")


def _rubric_prompt(rubric: CollectiveRubric) -> str:
    limits = f"range={rubric.lower_limit}..{rubric.upper_limit}"
    choices = f"; choices={json.dumps(rubric.choices, ensure_ascii=False)}" if rubric.choices else ""
    return (
        f"id={rubric.field_id}; name={rubric.name!r}; {limits}{choices}"
        + (f"; guidance={rubric.description!r}" if rubric.description else "")
    )


def build_prompts(context: CollectiveContext, persona: str, policy: RedactionPolicy) -> tuple[str, str]:
    """Build one anonymised cohort request with an exact machine-readable output contract."""
    system = (
        "You assist staff by comparing a cohort against the same numeric rubrics. You do not pass, fail, "
        "rank, or identify students. Ties are allowed; do not force a curve. Judge each submission both "
        "against the rubric itself (absolute_score) and in the context of this cohort (cohort_score). "
        "Return JSON only, with this shape: {\"results\":[{\"assignment_id\":1,\"rubrics\":[{"
        "\"field_id\":2,\"absolute_score\":3,\"cohort_score\":3,\"explanation\":\"evidence\"}]}]}. "
        "Include every assignment and every rubric exactly once. Scores must be integers inside each rubric's range."
    )
    if persona.strip():
        system += "\n\nCourse persona:\n" + persona.strip()
    sections = [
        f"Exercise: {context.subject_name} / {context.module_name} / {context.exercise_name}",
        "Rubrics:\n" + "\n".join(_rubric_prompt(rubric) for rubric in context.rubrics),
    ]
    for submission in context.submissions:
        content = submission.text if policy.include_student_writing else "[student writing withheld by egress policy]"
        sections.append(
            f"Assignment {submission.assignment_id}; student #{submission.hanich_id}; "
            f"response {submission.response_id}:\n"
            + content
        )
    return scrub.scrub(system), scrub.scrub("\n\n".join(sections))


def _json_object(text: str) -> dict[str, Any]:
    candidate = text.strip()
    if candidate.startswith("```json") and candidate.endswith("```"):
        candidate = candidate[7:-3].strip()
    elif candidate.startswith("```") and candidate.endswith("```"):
        candidate = candidate[3:-3].strip()
    else:
        start, end = candidate.find("{"), candidate.rfind("}")
        if start >= 0 and end > start:
            candidate = candidate[start : end + 1]
    try:
        value = json.loads(candidate)
    except (json.JSONDecodeError, TypeError) as error:
        raise CollectiveReviewError("invalid_provider_output", "The AI returned malformed rubric results.") from error
    if not isinstance(value, dict):
        raise CollectiveReviewError("invalid_provider_output", "The AI returned malformed rubric results.")
    return value


def parse_generation(text: str, context: CollectiveContext) -> list[dict[str, object]]:
    """Validate the complete provider response before any result can be previewed or posted."""
    body = _json_object(text)
    raw_results = body.get("results")
    if not isinstance(raw_results, list):
        raise CollectiveReviewError("invalid_provider_output", "The AI returned malformed rubric results.")
    expected_assignments = {item.assignment_id for item in context.submissions}
    expected_rubrics = {item.field_id: item for item in context.rubrics}
    results: list[dict[str, object]] = []
    seen_assignments: set[int] = set()
    for raw_result in raw_results:
        result = _object(raw_result, "invalid_provider_output")
        assignment_id = _integer(result.get("assignment_id"), "invalid_provider_output")
        if assignment_id not in expected_assignments or assignment_id in seen_assignments:
            raise CollectiveReviewError("invalid_provider_output", "The AI returned incomplete rubric results.")
        raw_rubrics = result.get("rubrics")
        if not isinstance(raw_rubrics, list):
            raise CollectiveReviewError("invalid_provider_output", "The AI returned malformed rubric results.")
        grades: list[dict[str, object]] = []
        seen_rubrics: set[int] = set()
        for raw_grade in raw_rubrics:
            grade = _object(raw_grade, "invalid_provider_output")
            field_id = _integer(grade.get("field_id"), "invalid_provider_output")
            rubric = expected_rubrics.get(field_id)
            if rubric is None or field_id in seen_rubrics:
                raise CollectiveReviewError("invalid_provider_output", "The AI returned incomplete rubric results.")
            absolute = _integer(grade.get("absolute_score"), "invalid_provider_output")
            cohort = _integer(grade.get("cohort_score"), "invalid_provider_output")
            lower = rubric.lower_limit if rubric.lower_limit is not None else 0
            upper = rubric.upper_limit if rubric.upper_limit is not None else 100
            if not lower <= absolute <= upper or not lower <= cohort <= upper:
                raise CollectiveReviewError(
                    "invalid_provider_output",
                    "The AI returned a score outside its rubric range.",
                )
            explanation = _text(grade.get("explanation")).strip()
            if not explanation:
                raise CollectiveReviewError("invalid_provider_output", "The AI omitted rubric evidence.")
            grades.append(
                {
                    "field_id": field_id,
                    "absolute_score": absolute,
                    "cohort_score": cohort,
                    "explanation": explanation[:4000],
                }
            )
            seen_rubrics.add(field_id)
        if seen_rubrics != set(expected_rubrics):
            raise CollectiveReviewError("invalid_provider_output", "The AI returned incomplete rubric results.")
        submission = next(item for item in context.submissions if item.assignment_id == assignment_id)
        results.append(
            {
                "assignment_id": assignment_id,
                "hanich_id": submission.hanich_id,
                "response_id": submission.response_id,
                "key": submission.key,
                "rubrics": grades,
            }
        )
        seen_assignments.add(assignment_id)
    if seen_assignments != expected_assignments:
        raise CollectiveReviewError("invalid_provider_output", "The AI returned incomplete rubric results.")
    return sorted(results, key=lambda result: _integer(result["assignment_id"], "invalid_provider_output"))


def blend_generation(generation: list[dict[str, object]], relative_weight: int) -> list[dict[str, object]]:
    """Blend absolute and cohort scores deterministically; the model never controls the weight."""
    if not 0 <= relative_weight <= PERCENT_MAX:
        raise CollectiveReviewError("invalid_weight", "Cohort influence must be between 0 and 100 percent.")
    results = copy.deepcopy(generation)
    for result in results:
        grades = cast(list[dict[str, object]], result["rubrics"])
        for grade in grades:
            absolute = _integer(grade["absolute_score"], "invalid_provider_output")
            cohort = _integer(grade["cohort_score"], "invalid_provider_output")
            blended = (absolute * (PERCENT_MAX - relative_weight) + cohort * relative_weight) / PERCENT_MAX
            grade["content"] = str(math.floor(blended + 0.5))
    return results


def generate(  # noqa: PLR0913 - the policy inputs stay explicit at the provider boundary
    context: CollectiveContext,
    *,
    provider_config: ProviderConfig,
    ceiling: EgressClass,
    redaction: RedactionPolicy,
    persona: str,
    provider: ModelProvider | None = None,
) -> GeneratedCollectiveReview:
    """Call the configured provider once and validate its full cohort result."""
    active_provider = provider or build_provider(provider_config, ceiling)
    system, user = build_prompts(context, persona, redaction)
    files = tuple(file for submission in context.submissions for file in submission.files)
    if not redaction.include_student_writing:
        files = ()
    try:
        result = active_provider.generate(
            GenerationRequest(
                system_prompt=system,
                user_prompt=user,
                files=files,
                max_output_tokens=16384,
                temperature=0.1,
            )
        )
    except ProviderRejectedInputError as error:
        raise CollectiveReviewError("provider_rejected_input", "The AI provider rejected the cohort input.") from error
    except ProviderGenerationError as error:
        raise CollectiveReviewError(
            "provider_generation_failed",
            "The AI provider could not grade the cohort.",
        ) from error
    return GeneratedCollectiveReview(
        generation=parse_generation(result.text, context),
        model=result.model,
        egress_class=result.egress_class.wire_name,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
    )


def new_preview_id() -> str:
    """Return an unguessable handle for a stored preview."""
    return "collective:" + secrets.token_urlsafe(24)

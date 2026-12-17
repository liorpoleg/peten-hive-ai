"""Full feedback reports: what a hanich submitted, what checkers said, and how well they did.

The progress service in `service.py` counts workflow states and is careful to say that counts are
not an evaluation. This module goes further, because Hive turns out to hold an actual evaluation
already: checkers fill in numeric rubric fields while marking. `rubric.py` normalises those, and
everything here is either that human judgement or the raw record it came from. Nothing is inferred.

Granularity is the organising idea. A caller can take one line per subject, or a table of
submissions, or one submission rendered field by field with the checker's replies and the source
the hanich actually wrote. The tools are meant to be walked down in that order.
"""

from __future__ import annotations

import io
import zipfile
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import Any, Protocol, TypeVar

from hive_mcp.client import FetchedFile, JsonObject, JsonPayload, QueryValue
from hive_mcp.identity import Identity
from hive_mcp.rubric import (
    MIN_SCORES_FOR_CONFIDENCE,
    CompetencyEstimate,
    Placement,
    RubricField,
    RubricScore,
    group_scores,
    rubric_fields,
    scores_from_responses,
)
from hive_mcp.service import HiveProgressService, help_exercise
from hive_mcp.staff import build_roster, format_checkers, summarize_actual_checkers

MAX_SUBMISSION_LIST = 100
MAX_REVIEWED_SUBMISSIONS = 10

_GROUP_HEADING = {"subject": "Subject", "module": "Subject / module", "dimension": "What checkers rated"}

#: Thin rows are individually meaningless and collectively long; enough are shown to spot a theme.
THIN_ROWS_SHOWN = 12

#: Enough of a source file to see how it was written without burying the report in it.
FILE_PREVIEW_CHARS = 4000

#: Archive members worth showing inline. Everything else is named and its size given.
TEXT_SUFFIXES = frozenset({".c", ".h", ".py", ".txt", ".md", ".json", ".sh", ".asm", ".s", ".cpp", ".hpp", ".java"})

UNKNOWN_SUBJECT = "Unknown subject"
UNKNOWN_MODULE = "Unknown module"

STAFF_RESPONSE_TYPES = frozenset({"Comment", "AutoCheck", "Redo", "Done"})

T = TypeVar("T")
R = TypeVar("R")


class HiveFeedbackClient(Protocol):
    """The reads a feedback report needs, including one binary route."""

    def get_json(
        self,
        operation_id: str,
        *,
        path_parameters: Mapping[str, object] | None = None,
        query: Mapping[str, QueryValue] | None = None,
    ) -> JsonPayload:
        """Return JSON from one generated GET operation."""
        ...

    def get_collection(
        self,
        operation_id: str,
        *,
        query: Mapping[str, QueryValue] | None = None,
        page_size: int = 200,
    ) -> list[JsonObject]:
        """Return one normalized collection from a generated GET operation."""
        ...

    def get_file(
        self,
        operation_id: str,
        *,
        path_parameters: Mapping[str, object] | None = None,
    ) -> FetchedFile | None:
        """Return one stored file, or None when Hive no longer holds it."""
        ...

    def fetch_many(
        self,
        items: Sequence[T],
        fetch: Callable[[T], R],
        *,
        workers: int = 8,
    ) -> list[R]:
        """Apply one read to many items concurrently, preserving order."""
        ...


@dataclass(frozen=True, slots=True)
class Submission:
    """One assignment together with its full response thread."""

    assignment: JsonObject
    exercise: JsonObject
    responses: tuple[JsonObject, ...]

    @property
    def id(self) -> int:
        """The assignment id, which is what a caller passes back in to review it."""
        return int(self.assignment.get("id", 0))

    @property
    def status(self) -> str:
        """The workflow status Hive currently holds."""
        return str(self.assignment.get("assignment_status", "Unknown"))

    @property
    def subject(self) -> str:
        """The subject this assignment sits under."""
        return str(self.exercise.get("parent_subject_name") or UNKNOWN_SUBJECT)

    @property
    def module(self) -> str:
        """The module this assignment sits under."""
        return str(self.exercise.get("parent_module_name") or UNKNOWN_MODULE)

    @property
    def exercise_name(self) -> str:
        """The exercise title."""
        return str(self.exercise.get("name") or f"exercise {self.assignment.get('exercise')}")

    @property
    def placement(self) -> Placement:
        """Where in the curriculum this submission sits."""
        return Placement(
            subject=self.subject, module=self.module, exercise_name=self.exercise_name, assignment_id=self.id
        )


@dataclass(slots=True)
class Dossier:
    """Everything gathered for one hanich in a single pass."""

    user: JsonObject
    submissions: tuple[Submission, ...]
    scores: tuple[RubricScore, ...]
    fields_by_exercise: dict[int, tuple[RubricField, ...]]
    out_of_range: int = 0
    notes: list[str] = dataclass_field(default_factory=list)

    @property
    def user_id(self) -> int:
        """The hanich's Hive user id."""
        return int(self.user.get("id", 0))

    @property
    def hanich_number(self) -> int:
        """The public Hanich number used to identify this dossier."""
        return int(self.user.get("number", 0))

    @property
    def label(self) -> str:
        """Return a Hanich-number label for the dossier's hanich."""
        return Identity(id=self.user_id, clearance=1, number=self.hanich_number).label


def _escape(text: object) -> str:
    """Make a value safe to place inside a Markdown table cell."""
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def _table(heading: str, estimates: Sequence[CompetencyEstimate]) -> list[str]:
    """Render one competency table, weakest row first."""
    rows = [
        f"| {_escape(estimate.area)} | {estimate.count} | {estimate.percent}% | {estimate.band} |"
        for estimate in estimates
    ]
    return [f"| {heading} | Scores | Rubric position | Reading |", "|---|---:|---:|---|", *rows]


def _text_of(entry: Mapping[str, Any]) -> str:
    return str(entry.get("content", "")).strip()


class HiveFeedbackService:
    """Compose staff-facing feedback reports from Hive's read-only API."""

    def __init__(self, client: HiveFeedbackClient) -> None:
        """Create a feedback service over a read-only Hive client."""
        self._client = client
        self._progress = HiveProgressService(client)
        self._users: dict[int, JsonObject] | None = None

    # -- gathering ---------------------------------------------------------------------------

    def _user_index(self) -> dict[int, JsonObject]:
        if self._users is None:
            self._users = {
                int(user["id"]): user
                for user in self._client.get_collection("management_users_list")
                if isinstance(user.get("id"), int)
            }
        return self._users

    def _responses_for(self, assignment_id: int) -> tuple[JsonObject, ...]:
        payload = self._client.get_json("assignments_responses_list", path_parameters={"parentId": assignment_id})
        return tuple(item for item in payload if isinstance(item, dict)) if isinstance(payload, list) else ()

    def _fields_for(self, exercise_id: int) -> tuple[RubricField, ...]:
        payload = self._client.get_json("course_exercises_fields_list", path_parameters={"parentId": exercise_id})
        return rubric_fields(payload, exercise_id) if isinstance(payload, list) else ()

    def _all_fields_for(self, exercise_id: int) -> list[JsonObject]:
        payload = self._client.get_json("course_exercises_fields_list", path_parameters={"parentId": exercise_id})
        return [item for item in payload if isinstance(item, dict)] if isinstance(payload, list) else []

    def gather(self, hanich_number: int, *, subject: str | None = None) -> Dossier:
        """Collect one hanich's submissions and rubric scores in a single fan-out."""
        user = self._progress.find_hanich(hanich_number)
        exercises = self._progress.exercise_index()
        assignments = self._client.get_collection("assignments_list", query={"user__id__in": str(user.get("id"))})

        paired = [(item, exercises.get(int(item.get("exercise") or -1), {})) for item in assignments]
        if subject:
            wanted = subject.casefold()
            paired = [
                (item, exercise)
                for item, exercise in paired
                if wanted in str(exercise.get("parent_subject_name", "")).casefold()
            ]

        threads = self._client.fetch_many(
            [int(item.get("id", 0)) for item, _ in paired],
            self._responses_for,
        )
        submissions = tuple(
            Submission(assignment=item, exercise=exercise, responses=responses)
            for (item, exercise), responses in zip(paired, threads, strict=True)
        )

        # Only exercises whose thread actually carries field answers can hold a rubric score, so the
        # field lookups are pruned to those rather than issued for every assignment.
        candidates = sorted(
            {
                exercise_id
                for submission in submissions
                if isinstance(exercise_id := submission.assignment.get("exercise"), int)
                and any(response.get("contents") for response in submission.responses)
            }
        )
        fetched = self._client.fetch_many(candidates, self._fields_for)
        fields_by_exercise = {
            exercise_id: fields for exercise_id, fields in zip(candidates, fetched, strict=True) if fields
        }

        scores: list[RubricScore] = []
        out_of_range = 0
        for submission in submissions:
            fields = fields_by_exercise.get(int(submission.assignment.get("exercise") or -1), ())
            if not fields:
                continue
            found, skipped = scores_from_responses(
                submission.responses, {item.id: item for item in fields}, submission.placement
            )
            scores.extend(found)
            out_of_range += skipped

        return Dossier(
            user=user,
            submissions=submissions,
            scores=tuple(scores),
            fields_by_exercise=fields_by_exercise,
            out_of_range=out_of_range,
        )

    # -- competency --------------------------------------------------------------------------

    def assess_competency(self, hanich_number: int, *, grouping: str = "subject", subject: str | None = None) -> str:
        """Estimate competency from the rubric scores checkers already recorded."""
        dossier = self.gather(hanich_number, subject=subject)
        estimates = group_scores(dossier.scores, grouping)
        lines = [
            f"# Competency estimate: {dossier.label}",
            "",
            "Source: numeric rubric fields filled in by checkers while marking. These are human",
            "judgements already recorded in Hive, not model inferences. Each field declares its own",
            "scale, so scores are normalised onto 0-100% of the way up their own scale before being",
            "averaged; a percentage here is a position on a rubric, not a grade.",
            "",
        ]
        if not estimates:
            lines.append(
                "No rubric scores were found. Either these exercises carry no numeric staff field, or "
                "checkers left them blank."
            )
            return "\n".join(lines)

        backed = [estimate for estimate in estimates if estimate.confident]
        thin = [estimate for estimate in estimates if not estimate.confident]
        heading = _GROUP_HEADING[grouping]

        if backed:
            lines += [f"## Backed by {MIN_SCORES_FOR_CONFIDENCE} or more scores", "", *_table(heading, backed), ""]
        if thin:
            lines += [
                "## Seen too rarely to conclude from",
                "",
                f"{len(thin)} further {'entries' if len(thin) > 1 else 'entry'} rest on fewer than "
                f"{MIN_SCORES_FOR_CONFIDENCE} scores. Read these as individual observations, not as a pattern; "
                "many are one-off questions attached to a single exercise rather than a recurring skill.",
                "",
                *_table(heading, thin[:THIN_ROWS_SHOWN]),
                "",
            ]
            if len(thin) > THIN_ROWS_SHOWN:
                lines += [f"({len(thin) - THIN_ROWS_SHOWN} more omitted.)", ""]
        lines.append("Weakest first in each table.\n")
        lines.extend(self._scale_notes(dossier))
        if dossier.out_of_range:
            lines.append(
                f"\n{dossier.out_of_range} recorded value(s) fell outside their field's declared scale and were "
                "excluded; those are data-entry errors in Hive, not low scores."
            )
        return "\n".join(lines)

    def _scale_notes(self, dossier: Dossier) -> list[str]:
        """Quote the rubric definitions behind the numbers, so a reader can check the reading."""
        seen: dict[str, RubricField] = {}
        for score in dossier.scores:
            if score.field.description and score.field.name not in seen:
                seen[score.field.name] = score.field
        if not seen:
            return []
        lines = ["## Scales in use", ""]
        for name, item in list(seen.items())[:4]:
            lines.append(f"- **{name}** ({item.scale}): {item.description.strip()}")
        return lines

    # -- submissions -------------------------------------------------------------------------

    def list_submissions(
        self,
        hanich_number: int,
        *,
        subject: str | None = None,
        status: str | None = None,
        limit: int = 20,
    ) -> str:
        """List submissions with their rubric scores, so a caller can choose what to review."""
        if not 1 <= limit <= MAX_SUBMISSION_LIST:
            msg = f"limit must be between 1 and {MAX_SUBMISSION_LIST}"
            raise ValueError(msg)
        dossier = self.gather(hanich_number, subject=subject)
        by_assignment: dict[int, list[RubricScore]] = {}
        for score in dossier.scores:
            by_assignment.setdefault(score.placement.assignment_id, []).append(score)

        chosen = [item for item in dossier.submissions if status is None or item.status == status]
        chosen.sort(key=lambda item: (_mean_or_none(by_assignment.get(item.id)), -item.id))

        lines = [
            f"# Submissions: {dossier.label}",
            "",
            f"{len(chosen)} matching, lowest-scored first. Pass an assignment id to review one in full.",
            "",
            "| Assignment | Status | Subject / module | Exercise | Rubric | Replies |",
            "|---:|---|---|---|---:|---:|",
        ]
        for item in chosen[:limit]:
            scores = by_assignment.get(item.id)
            rubric = f"{round(sum(s.normalised for s in scores) / len(scores) * 100)}%" if scores else "—"
            lines.append(
                f"| {item.id} | {item.status} | {_escape(item.subject)} / {_escape(item.module)} "
                f"| {_escape(item.exercise_name)} | {rubric} | {len(item.responses)} |"
            )
        if not chosen:
            lines.append("| — | — | — | No matching submissions | — | — |")
        return "\n".join(lines)

    def review_submission(
        self,
        hanich_number: int,
        assignment_id: int,
        *,
        include_files: bool = True,
    ) -> str:
        """Render one submission in full: the hanich's answers, the checker's replies, and the code."""
        dossier = self.gather(hanich_number)
        match = next((item for item in dossier.submissions if item.id == assignment_id), None)
        if match is None:
            msg = f"Assignment {assignment_id} does not belong to hanich #{hanich_number}"
            raise LookupError(msg)

        exercise_id = int(match.assignment.get("exercise") or -1)
        field_names = {
            int(item["id"]): item for item in self._all_fields_for(exercise_id) if isinstance(item.get("id"), int)
        }
        lines = [
            f"# Submission {match.id}: {_escape(match.exercise_name)}",
            "",
            f"- Hanich: {dossier.label}",
            f"- Subject / module: {match.subject} / {match.module}",
            f"- Status: {match.status}",
            f"- Submission count: {match.assignment.get('submission_count')}, "
            f"checks: {match.assignment.get('total_check_count')}",
            "",
        ]
        lines += ["## Thread", ""]
        for response in sorted(match.responses, key=lambda item: str(item.get("date", ""))):
            lines.extend(self._render_response(response, dossier, field_names, include_files, match.id))
        return "\n".join(lines)

    def _render_response(
        self,
        response: JsonObject,
        dossier: Dossier,
        field_names: Mapping[int, JsonObject],
        include_files: bool,
        assignment_id: int,
    ) -> list[str]:
        """Render one entry of a submission thread."""
        author_id = response.get("user")
        author = self._user_index().get(author_id, {}) if isinstance(author_id, int) else {}
        role = "hanich" if author_id == dossier.user_id else "staff"
        given = author.get("given_name") if role == "staff" else None
        name = (
            Identity(
                id=author_id,
                clearance=1 if role == "hanich" else 2,
                given_name=given if isinstance(given, str) else None,
                number=dossier.hanich_number if role == "hanich" else None,
            ).label
            if isinstance(author_id, int)
            else "staff"
        )
        marks = []
        if response.get("segel_only"):
            marks.append("**staff-only**")
        if response.get("hide_checker_name"):
            marks.append("checker name hidden from the hanich")
            if role == "staff":
                name = "staff (name hidden)"
        suffix = f" — {', '.join(marks)}" if marks else ""
        lines = [
            f"### {response.get('date', '')[:16]} · {response.get('response_type')} · {name} ({role}){suffix}",
            "",
        ]
        for entry in response.get("contents") or []:
            if not isinstance(entry, dict):
                continue
            field_id = entry.get("field")
            meta = field_names.get(field_id, {}) if isinstance(field_id, int) else {}
            label = str(meta.get("name") or f"field {field_id}")
            private = " *(staff-only field)*" if meta.get("segel_only") else ""
            body = _text_of(entry) or "*(blank)*"
            lines.append(f"- **{label}**{private}: {body}")
        autochecks = response.get("autocheck_statuses") or []
        if autochecks:
            actions = ", ".join(str(item.get("action")) for item in autochecks if isinstance(item, dict))
            lines.append(f"- *autocheck:* {actions}")
        file_name = str(response.get("file_name") or "")
        if file_name and include_files:
            lines.extend(self._render_file(assignment_id, int(response.get("id", 0)), file_name))
        elif file_name:
            lines.append(f"- *attached file:* `{file_name}` (not fetched)")
        lines.append("")
        return lines

    def _render_file(self, assignment_id: int, response_id: int, file_name: str) -> list[str]:
        """Fetch and render a submitted file, tolerating the ones Hive no longer holds."""
        fetched = self._client.get_file(
            "assignments_responses_student_files_retrieve",
            path_parameters={"parentId": assignment_id, "id": response_id},
        )
        if fetched is None:
            return [f"- *attached file:* `{file_name}` — no longer stored by Hive (404)"]
        if fetched.content[:2] == b"PK":
            return self._render_archive(file_name, fetched)
        body = fetched.content.decode("utf-8", errors="replace")
        return _code_block(file_name, body, truncated=fetched.truncated)

    @staticmethod
    def _render_archive(file_name: str, fetched: FetchedFile) -> list[str]:
        """List an archive's members and inline the ones that are source text."""
        try:
            archive = zipfile.ZipFile(io.BytesIO(fetched.content))
        except zipfile.BadZipFile:
            return [f"- *attached file:* `{file_name}` — unreadable archive"]
        lines = [f"- *attached archive:* `{file_name}`"]
        for info in archive.infolist()[:20]:
            suffix = "." + info.filename.rsplit(".", 1)[-1].lower() if "." in info.filename else ""
            if info.is_dir():
                continue
            if suffix in TEXT_SUFFIXES and info.file_size <= FILE_PREVIEW_CHARS * 2:
                text = archive.read(info).decode("utf-8", errors="replace")
                lines.extend(_code_block(info.filename, text, truncated=False))
            else:
                lines.append(f"  - `{info.filename}` ({info.file_size} bytes, not shown)")
        return lines

    # -- composed report ---------------------------------------------------------------------

    def build_report(
        self,
        hanich_number: int,
        *,
        subject: str | None = None,
        max_submissions: int = 3,
    ) -> str:
        """Compose the full feedback report: identity, competency, weak spots, and worked examples."""
        capped = max(0, min(max_submissions, MAX_REVIEWED_SUBMISSIONS))
        dossier = self.gather(hanich_number, subject=subject)
        estimates = group_scores(dossier.scores)
        helps = self._client.get_collection("help_list", query={"user__id__in": str(dossier.user_id)})

        lines = [
            f"# Feedback report: {dossier.label}",
            "",
            "Staff-facing. It contains staff-only rubric fields and checker commentary, so it is not",
            "suitable for sending to the hanich unedited.",
            "",
        ]
        lines.extend(self._identity_section(dossier, len(helps)))
        lines.extend(self._competency_section(estimates, dossier))
        lines.extend(self._help_section(helps))
        lines.extend(self._worked_examples(dossier, capped))
        return "\n".join(lines)

    def _staff_lines(self, dossier: Dossier) -> list[str]:
        """State who owns this hanich on paper and who has actually been marking their work.

        These disagree often enough on real data that reporting only one of them would mislead: a
        hanich's assigned mentor may have never responded to a single submission.
        """
        roster = build_roster(self._user_index().values())
        mentor_id = dossier.user.get("mentor")
        mentor = roster.by_id.get(mentor_id) if isinstance(mentor_id, int) else None
        every_response = [response for item in dossier.submissions for response in item.responses]
        ranked = summarize_actual_checkers(every_response, roster)
        return [
            f"- Assigned mentor: {mentor.label if mentor else '**none assigned**'}",
            f"- Actually marked their work: {format_checkers(ranked)}",
        ]

    def _identity_section(self, dossier: Dossier, help_count: int) -> list[str]:
        statuses: dict[str, int] = {}
        for item in dossier.submissions:
            statuses[item.status] = statuses.get(item.status, 0) + 1
        lines = [
            "## Standing",
            "",
            f"- Assignments: {len(dossier.submissions)} "
            f"({', '.join(f'{name}: {count}' for name, count in sorted(statuses.items())) or 'none'})",
            f"- Help threads opened: {help_count}",
            f"- Rubric scores recorded by checkers: {len(dossier.scores)}",
            *self._staff_lines(dossier),
        ]
        brief = str(dossier.user.get("checkers_brief") or "").strip()
        if brief:
            lines += ["", "### Checkers' brief (staff commentary about this hanich)", "", brief]
        lines.append("")
        return lines

    @staticmethod
    def _competency_section(estimates: Sequence[CompetencyEstimate], dossier: Dossier) -> list[str]:
        lines = ["## Competency by subject", ""]
        if not estimates:
            lines += ["No checker rubric scores were recorded for this hanich.", ""]
            return lines
        lines += ["| Subject | Scores | Rubric position | Reading |", "|---|---:|---:|---|"]
        for estimate in estimates:
            caveat = "" if estimate.confident else " *(too few to rely on)*"
            lines.append(
                f"| {_escape(estimate.area)} | {estimate.count} | {estimate.percent}% | {estimate.band}{caveat} |"
            )
        weakest = estimates[0]
        strongest = estimates[-1]
        lines += [
            "",
            f"Weakest recorded area is **{weakest.area}** ({weakest.percent}%, {weakest.count} scores); "
            f"strongest is **{strongest.area}** ({strongest.percent}%, {strongest.count} scores).",
            "",
            "These come from checkers' own rubric entries, normalised per field scale. "
            f"{dossier.out_of_range} value(s) were excluded as outside their declared range.",
            "",
        ]
        return lines

    @staticmethod
    def _help_section(helps: Sequence[JsonObject]) -> list[str]:
        if not helps:
            return ["## Questions asked", "", "No help threads.", ""]
        open_threads = [item for item in helps if item.get("help_status") == "Open"]
        lines = [
            "## Questions asked",
            "",
            f"{len(helps)} thread(s), {len(open_threads)} still open. Most recent:",
            "",
        ]
        for item in sorted(helps, key=lambda entry: -int(entry.get("id", 0)))[:5]:
            exercise = item.get("for_exercise")
            where = str(exercise.get("name")) if isinstance(exercise, dict) else str(item.get("help_type", ""))
            title = str(item.get("title") or "").strip() or "(no title)"
            lines.append(f"- **{_escape(title)}** — {_escape(where)} · {item.get('help_status')}")
        lines.append("")
        return lines

    def _worked_examples(self, dossier: Dossier, count: int) -> list[str]:
        """Review the lowest-scored submissions in full, as evidence for the numbers above."""
        if count <= 0:
            return []
        by_assignment: dict[int, list[RubricScore]] = {}
        for score in dossier.scores:
            by_assignment.setdefault(score.placement.assignment_id, []).append(score)
        ranked = sorted(
            (item for item in dossier.submissions if item.id in by_assignment),
            key=lambda item: _mean_or_none(by_assignment.get(item.id)),
        )
        if not ranked:
            return ["## Worked examples", "", "No scored submission was available to review.", ""]
        lines = ["## Worked examples (lowest-scored first)", ""]
        for item in ranked[:count]:
            lines.append(self.review_submission(dossier.hanich_number, item.id))
            lines.append("")
        return lines


def _mean_or_none(scores: Sequence[RubricScore] | None) -> float:
    """Sort key placing scored submissions before unscored ones, weakest first."""
    if not scores:
        return 2.0  # Unscored submissions sort last; every real mean is within 0-1.
    return sum(score.normalised for score in scores) / len(scores)


def _code_block(name: str, body: str, *, truncated: bool) -> list[str]:
    """Render a source file as a fenced block, trimmed to a readable length."""
    clipped = body[:FILE_PREVIEW_CHARS]
    note = ""
    if truncated or len(body) > FILE_PREVIEW_CHARS:
        note = f" (showing first {FILE_PREVIEW_CHARS} characters)"
    suffix = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    return [f"- *file:* `{name}`{note}", "", f"```{suffix}", clipped, "```", ""]


def summarize_help_areas(helps: Iterable[JsonObject], exercises: Mapping[int, JsonObject]) -> dict[str, int]:
    """Count help threads per subject, resolving the exercise Hive embeds in each thread."""
    counts: dict[str, int] = {}
    for thread in helps:
        exercise = help_exercise(thread, exercises)
        subject = str(exercise.get("parent_subject_name") or UNKNOWN_SUBJECT)
        counts[subject] = counts.get(subject, 0) + 1
    return counts

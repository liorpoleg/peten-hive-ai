"""Purpose-shaped, id-only staff summaries built from Hive's read-only API."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

from hive_mcp.client import JsonObject, JsonPayload, QueryValue
from hive_mcp.identity import HANICH_CLEARANCE

STATUS_PRIORITY = {
    "Redo": 0,
    "Submitted": 1,
    "AutoChecked": 2,
    "Work In Progress": 3,
    "New": 4,
    "Done": 5,
}
MAX_ASSIGNMENT_LIST_SIZE = 100
UNRANKED_STATUS = 99
AREAS_SHOWN = 8


class HiveReadClient(Protocol):
    """Minimum client behavior needed by the progress service."""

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


class HanichNotFoundError(LookupError):
    """Raised when a requested numeric Hive id is not a hanich."""


@dataclass(frozen=True, slots=True)
class AreaSignal:
    """Mechanical progress signals for a curriculum area."""

    subject: str
    module: str
    statuses: Counter[str]
    help_threads: int

    @property
    def attention_score(self) -> int:
        """Sort Redo first, then helps and unfinished assignments; this is not a quality score."""
        unfinished = sum(count for status, count in self.statuses.items() if status != "Done")
        return self.statuses["Redo"] * 100 + self.help_threads * 10 + unfinished


@dataclass(frozen=True, slots=True)
class ProgressReport:
    """Structured hanich progress report, carrying an id rather than any name."""

    hanich_number: int
    program_name: str
    current_assignment: int | None
    status_counts: Counter[str]
    areas: tuple[AreaSignal, ...]
    help_thread_count: int


def _integer(value: object) -> int | None:
    return value if type(value) is int else None


def _area_of(exercise: Mapping[str, object]) -> tuple[str, str]:
    """Place an exercise in the curriculum, tolerating the fields Hive may omit."""
    return (
        str(exercise.get("parent_subject_name", "Unknown subject")),
        str(exercise.get("parent_module_name", "Unknown module")),
    )


def help_exercise(help_thread: Mapping[str, object], exercises: Mapping[int, JsonObject]) -> JsonObject:
    """Resolve the exercise a help thread is about.

    Assignments reference their exercise by id, but a help thread carries the whole serialized
    exercise inline. Reading it as an id silently placed every help in an "Unknown" area, so both
    shapes are accepted here and the embedded object is preferred when present.
    """
    embedded = help_thread.get("for_exercise")
    if isinstance(embedded, dict):
        exercise_id = _integer(embedded.get("id"))
        return exercises.get(exercise_id, embedded) if exercise_id is not None else embedded
    return exercises.get(_integer(embedded) or -1, {})


class HiveProgressService:
    """Build summaries that address students exclusively by immutable Hive ids."""

    def __init__(self, client: HiveReadClient) -> None:
        """Create a progress service over a read-only Hive client."""
        self._client = client

    def find_hanich(self, hanich_number: int) -> JsonObject:
        """Resolve one public Hanich number to a hanich record."""
        users = self._client.get_collection("management_users_list")
        matches = [
            item
            for item in users
            if item.get("number") == hanich_number and item.get("clearance") == HANICH_CLEARANCE
        ]
        if len(matches) != 1:
            msg = f"No unique hanich with number {hanich_number}"
            raise HanichNotFoundError(msg)
        return matches[0]

    def exercise_index(self) -> dict[int, JsonObject]:
        """Index every exercise by id, for placing assignments and helps in the curriculum."""
        return {
            exercise_id: exercise
            for exercise in self._client.get_collection("course_exercises_list")
            if (exercise_id := _integer(exercise.get("id"))) is not None
        }

    def _program_name(self, program_id: int | None) -> str:
        if program_id is None:
            return "unassigned"
        programs = self._client.get_collection("course_programs_list")
        return next(
            (str(program.get("name", program_id)) for program in programs if program.get("id") == program_id),
            str(program_id),
        )

    def build_progress_report(self, hanich_number: int) -> ProgressReport:
        """Build a mechanical progress report for one public Hanich number."""
        user = self.find_hanich(hanich_number)
        user_id = _integer(user.get("id"))
        if user_id is None:
            raise ValueError("Hive returned a hanich without an integer user id")
        scope: Mapping[str, QueryValue] = {"user__id__in": str(user_id)}
        assignments = self._client.get_collection("assignments_list", query=scope)
        helps = self._client.get_collection("help_list", query=scope)
        exercises = self.exercise_index()

        status_counts: Counter[str] = Counter(str(item.get("assignment_status", "Unknown")) for item in assignments)
        area_statuses: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
        area_helps: Counter[tuple[str, str]] = Counter()

        for assignment in assignments:
            exercise = exercises.get(_integer(assignment.get("exercise")) or -1, {})
            area_statuses[_area_of(exercise)][str(assignment.get("assignment_status", "Unknown"))] += 1

        for help_thread in helps:
            area_helps[_area_of(help_exercise(help_thread, exercises))] += 1

        areas = tuple(
            sorted(
                (
                    AreaSignal(
                        subject=subject,
                        module=module,
                        statuses=statuses,
                        help_threads=area_helps[(subject, module)],
                    )
                    for (subject, module), statuses in area_statuses.items()
                ),
                key=lambda signal: (-signal.attention_score, signal.subject, signal.module),
            )
        )
        return ProgressReport(
            hanich_number=hanich_number,
            program_name=self._program_name(_integer(user.get("program"))),
            current_assignment=_integer(user.get("current_assignment")),
            status_counts=status_counts,
            areas=areas,
            help_thread_count=len(helps),
        )

    def summarize_hanich_progress(self, hanich_number: int) -> str:
        """Render a concise report with explicitly mechanical weak-spot signals."""
        report = self.build_progress_report(hanich_number)
        status_text = ", ".join(
            f"{status}: {count}"
            for status, count in sorted(
                report.status_counts.items(),
                key=lambda pair: STATUS_PRIORITY.get(pair[0], UNRANKED_STATUS),
            )
        )
        current = report.current_assignment if report.current_assignment is not None else "none"
        lines = [
            f"# Progress summary: hanich #{report.hanich_number}",
            "",
            f"- Hanich number: {report.hanich_number}",
            f"- Program: {report.program_name}",
            f"- Assignment statuses: {status_text or 'none'}",
            f"- Help threads: {report.help_thread_count}",
            f"- Current assignment id: {current}",
            "",
            "## Areas needing attention (mechanical signals only)",
            "",
        ]
        if not report.areas:
            lines.append("No assignments were found.")
        for area in report.areas[:AREAS_SHOWN]:
            statuses = ", ".join(f"{name}: {count}" for name, count in area.statuses.items())
            lines.append(f"- {area.subject} → {area.module}: {statuses}; help threads: {area.help_threads}")
        lines.extend(["", "These are workflow counts, not an evaluation of understanding or output quality."])
        return "\n".join(lines)

    def list_assignments_needing_attention(self, hanich_number: int, *, limit: int = 20) -> str:
        """List a bounded set of unfinished assignments in workflow-priority order."""
        if not 1 <= limit <= MAX_ASSIGNMENT_LIST_SIZE:
            msg = f"limit must be between 1 and {MAX_ASSIGNMENT_LIST_SIZE}"
            raise ValueError(msg)
        user = self.find_hanich(hanich_number)
        user_id = _integer(user.get("id"))
        if user_id is None:
            raise ValueError("Hive returned a hanich without an integer user id")
        scope: Mapping[str, QueryValue] = {"user__id__in": str(user_id)}
        assignments = self._client.get_collection("assignments_list", query=scope)
        exercises = self.exercise_index()
        unfinished = sorted(
            (item for item in assignments if item.get("assignment_status") != "Done"),
            key=lambda item: (
                STATUS_PRIORITY.get(str(item.get("assignment_status")), UNRANKED_STATUS),
                int(item.get("id", 0)),
            ),
        )
        lines = [
            f"# Assignments needing attention: hanich #{hanich_number}",
            "",
            "| Assignment | Status | Subject / module / exercise |",
            "|---:|---|---|",
        ]
        for assignment in unfinished[:limit]:
            exercise = exercises.get(_integer(assignment.get("exercise")) or -1, {})
            location = " / ".join(
                str(exercise.get(field, "Unknown"))
                for field in ("parent_subject_name", "parent_module_name", "name")
            )
            lines.append(f"| {assignment.get('id')} | {assignment.get('assignment_status')} | {location} |")
        if not unfinished:
            lines.append("| — | — | No unfinished assignments |")
        return "\n".join(lines)

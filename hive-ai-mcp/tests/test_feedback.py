"""Feedback reports retain useful content while addressing people by id."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import TypeVar

from hive_mcp.client import FetchedFile, JsonObject, JsonPayload
from hive_mcp.feedback import HiveFeedbackService
from hive_mcp.scrub import scrub

T = TypeVar("T")
R = TypeVar("R")


class FakeClient:
    """A Hive holding one Redo submission with a staff response and a staff-only rubric field."""

    def get_collection(
        self,
        operation_id: str,
        *,
        query: Mapping[str, object] | None = None,
        page_size: int = 200,
    ) -> list[JsonObject]:
        """Return the canned collection for one operation."""
        del query, page_size
        collections: dict[str, list[JsonObject]] = {
            "management_users_list": [
                {"id": 7, "number": 6, "clearance": 1, "program": 3, "checkers_brief": "Dani is improving"},
                {"id": 2, "clearance": 2},
            ],
            "assignments_list": [
                {
                    "id": 11,
                    "user": 7,
                    "exercise": 101,
                    "assignment_status": "Redo",
                    "submission_count": 2,
                    "total_check_count": 3,
                },
            ],
            "course_exercises_list": [
                {"id": 101, "name": "Rainfall", "parent_subject_name": "C", "parent_module_name": "Pointers"},
            ],
            "course_programs_list": [{"id": 3, "name": "Systems"}],
            "help_list": [
                {
                    "id": 50,
                    "user": 7,
                    "title": "Dani needs help",
                    "help_status": "Open",
                    "for_exercise": {"id": 101, "name": "Rainfall"},
                },
            ],
        }
        return collections[operation_id]

    def get_json(
        self,
        operation_id: str,
        *,
        path_parameters: Mapping[str, object] | None = None,
        query: Mapping[str, object] | None = None,
    ) -> JsonPayload:
        """Return the response thread and rubric fields for the single canned assignment."""
        del query, path_parameters
        if operation_id == "assignments_responses_list":
            return [
                {
                    "id": 503,
                    "user": 2,
                    "date": "2026-03-04T10:00:00Z",
                    "response_type": "Redo",
                    "contents": [{"field": 900, "content": "Dani: retry the loop"}],
                    "file_name": "",
                },
            ]
        if operation_id == "course_exercises_fields_list":
            return [
                {
                    "id": 900,
                    "name": "Rubric",
                    "description": "Dani reviewed this",
                    "type": "number",
                    "segel_only": True,
                    "lower_limit": 1,
                    "upper_limit": 4,
                },
            ]
        return {}

    def get_file(self, operation_id: str, *, path_parameters: Mapping[str, object] | None = None) -> FetchedFile | None:
        """Report every submitted file as no longer stored."""
        del operation_id, path_parameters
        return None

    def fetch_many(self, items: Sequence[T], fetch: Callable[[T], R], *, workers: int = 8) -> list[R]:
        """Fetch serially; concurrency is irrelevant to what these tests assert."""
        del workers
        return [fetch(item) for item in items]


def test_reports_use_number_labels_before_the_final_scrub() -> None:
    """People are rendered as Hanich-number labels, not names, before egress scrubbing."""
    output = HiveFeedbackService(FakeClient()).review_submission(6, 11)
    assert "hanich #6" in output
    assert "staff 2" in output


def test_checkers_brief_is_carried_to_the_report_and_the_scrub_only_touches_staff_names() -> None:
    """The brief is staff commentary worth keeping, so it survives the service layer intact...

    ...and the egress choke point still runs over it. "Dani" here is a hanich's own free-text
    name, which the scrubber does not catch generically (see `scrub.py`), so it is expected to
    survive; a *staff* name in the same text is what the choke point must still remove.
    """
    output = HiveFeedbackService(FakeClient()).build_report(6, max_submissions=0)
    assert "is improving" in output, "the brief itself must still reach the report"

    scrubbed = scrub(output, {"Tamar Katzenelson": "Tamar (staff 2)"})
    assert "Dani is improving" in scrubbed, "a hanich's own free-text name is not this module's job"
    assert scrub("Dani: retry the loop, ask Tamar Katzenelson", {"Tamar Katzenelson": "Tamar (staff 2)"}) == (
        "Dani: retry the loop, ask Tamar (staff 2)"
    )

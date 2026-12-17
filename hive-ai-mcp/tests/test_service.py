"""Id-only progress summaries."""

from __future__ import annotations

from collections.abc import Mapping
from typing import ClassVar

from hive_mcp.client import JsonObject, JsonPayload
from hive_mcp.service import HiveProgressService


class FakeClient:
    """A Hive whose payloads already have the clearance-2 shape: ids, no names."""

    collections: ClassVar[dict[str, list[JsonObject]]] = {
        "management_users_list": [
            {"id": 7, "number": 6, "clearance": 1, "program": 3, "current_assignment": 11, "checkers_brief": "Dani"},
        ],
        "assignments_list": [
            {"id": 10, "user": 7, "exercise": 100, "assignment_status": "Done"},
            {"id": 11, "user": 7, "exercise": 101, "assignment_status": "Redo"},
        ],
        "course_exercises_list": [
            {"id": 100, "name": "Signals", "parent_subject_name": "Linux", "parent_module_name": "Processes"},
            {"id": 101, "name": "Pipes", "parent_subject_name": "Linux", "parent_module_name": "Processes"},
        ],
        "course_programs_list": [{"id": 3, "name": "Systems"}],
        "help_list": [{"id": 50, "user": 7, "for_exercise": 101}],
    }

    def get_collection(
        self,
        operation_id: str,
        *,
        query: Mapping[str, object] | None = None,
        page_size: int = 200,
    ) -> list[JsonObject]:
        """Return the canned collection for one operation."""
        del query, page_size
        return list(self.collections[operation_id])

    def get_json(
        self,
        operation_id: str,
        *,
        path_parameters: Mapping[str, object] | None = None,
        query: Mapping[str, object] | None = None,
    ) -> JsonPayload:
        """Return nothing; the progress service reads only collections."""
        del operation_id, path_parameters, query
        return {}


def test_progress_summary_resolves_a_hanich_number_to_the_hive_id() -> None:
    """The summary uses the Hanich number while queries stay keyed by the Hive user id."""
    output = HiveProgressService(FakeClient()).summarize_hanich_progress(6)
    assert "hanich #6" in output
    assert "Redo: 1" in output
    assert "Dani" not in output


def test_attention_is_scoped_to_the_requested_number() -> None:
    """Only unfinished assignments are listed, in workflow-priority order."""
    output = HiveProgressService(FakeClient()).list_assignments_needing_attention(6)
    assert "| 11 | Redo | Linux / Processes / Pipes |" in output
    assert "| 10 | Done |" not in output

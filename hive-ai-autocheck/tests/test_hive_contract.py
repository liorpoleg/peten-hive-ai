"""Contract with Hive's own checker: the shapes it writes and the shapes it reads back.

Pinned against `core/core/autocheck/checker.py`, which uploads input.json and parses output.json.
These are the two places where this fork and an unmodified Hive have to agree exactly, and both
would fail silently rather than loudly if they drifted: a rejected output.json is logged as an
error on the assignment and the run simply produces nothing.
"""

from __future__ import annotations

import json
from pathlib import Path

from autocheck.input import AutocheckInput
from autocheck.output import AutocheckOutput, ResponseType

#: Hive's AssignmentResponseType. `Work In Progress` and `Submission` are hanich-side and are not
#: things a check can emit, so the framework's enum covers the four a checker can produce.
HIVE_RESPONSE_TYPES = frozenset({"Comment", "Work In Progress", "Submission", "AutoCheck", "Redo", "Done"})


def test_every_shipped_input_example_still_parses(framework_examples: Path) -> None:
    examples = sorted(framework_examples.glob("*.input.json"))
    assert examples, "the framework ships input examples; finding none means the path moved"
    for example in examples:
        AutocheckInput.model_validate(json.loads(example.read_text(encoding="utf-8")))


def test_simplified_hive_input_carries_the_exercise_and_ai_opt_in() -> None:
    payload = {
        "file": None,
        "file_name": "",
        "contents": [],
        "form_fields": [],
        "assignment_id": 11,
        "description": None,
        "user_gender": "NonBinary",
        "exercise": {
            "id": 2,
            "name": "Idea",
            "parent_module_name": "idea",
            "parent_subject_symbol": "$",
            "parent_subject_name": "Projects",
            "fields": [],
            "on_creation_data": {},
        },
        "autocheck_tests": [],
        "additional_autocheck_tests": ["test_hive_ai_autocheck.py::test_ai_review"],
        "ai_autocheck": {"enabled": True, "student_visible": True},
    }
    parsed = AutocheckInput.model_validate(payload)
    assert parsed.exercise is not None
    assert parsed.exercise.name == "Idea"
    assert parsed.ai_autocheck.student_visible is True


def test_every_response_type_this_fork_can_emit_is_one_hive_accepts() -> None:
    """The fork adds Comment to the enum; Hive has to already know that word."""
    assert {member.value for member in ResponseType} <= HIVE_RESPONSE_TYPES


def test_comment_is_the_status_neutral_type() -> None:
    """Assignment.recalculate_status filters on exactly this string.

    `models.py`: `self.responses.filter(~Q(response_type=AssignmentResponseType.Comment.value))`.
    If upstream renamed it, every AI check would start moving assignment statuses.
    """
    assert ResponseType.Comment.value == "Comment"


def test_comment_loses_to_every_real_verdict() -> None:
    assert max(ResponseType.Comment, ResponseType.AutoCheck) == ResponseType.AutoCheck
    assert max(ResponseType.Comment, ResponseType.Done) == ResponseType.Done
    assert max(ResponseType.Comment, ResponseType.Redo) == ResponseType.Redo


def test_output_serialises_the_keys_hive_reads() -> None:
    """`__save_response` reads `type`, `segel_only`, `hide_checker_name` and `contents`."""
    dumped = AutocheckOutput(type=ResponseType.Comment, contents=[{"field": 1, "content": "text"}]).model_dump()
    assert set(dumped) == {"type", "segel_only", "hide_checker_name", "contents"}
    assert dumped["type"] == "Comment"


def test_output_defaults_to_staff_only() -> None:
    """Nothing student-visible ships without a deliberate decision, including by omission.

    Hive's own default is the opposite -- `resp.get("segel_only", False)` -- so the framework
    having the safer default is what stands between a forgotten keyword and a hanich reading raw
    model output.
    """
    assert AutocheckOutput(type=ResponseType.Comment).segel_only is True

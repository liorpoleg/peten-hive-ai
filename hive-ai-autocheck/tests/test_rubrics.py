"""Staff-only evaluation fields travel from Hive input to exact output fields."""

from __future__ import annotations

from autocheck.input import AutocheckInput
from autocheck.output import ResponseType

from hive_ai_autocheck.client import AICheckResult, AICheckRubricValue
from hive_ai_autocheck.default_test import build_ai_response
from hive_ai_autocheck.fixtures import rubric_fields_for


def _input() -> AutocheckInput:
    return AutocheckInput(
        file=None,
        file_name="",
        contents=[],
        form_fields=[
            {
                "id": 1,
                "name": "Comment",
                "description": "",
                "type": "text",
                "staff_responses": True,
                "segel_only": False,
                "has_value": True,
            },
            {
                "id": 41,
                "name": "תיעוד",
                "description": "1 is weak; 6 is excellent",
                "type": "number",
                "staff_responses": True,
                "segel_only": True,
                "has_value": True,
                "lower_limit": 1,
                "upper_limit": 6,
            },
            {
                "id": 42,
                "name": "תיעוד - פירוט",
                "description": "Explain the score",
                "type": "text",
                "staff_responses": True,
                "segel_only": True,
                "has_value": True,
            },
            {
                "id": 99,
                "name": "Internal heading",
                "type": "text",
                "staff_responses": True,
                "segel_only": True,
                "has_value": False,
            },
        ],
        assignment_id=42,
        description=None,
        user_gender="NonBinary",
        ai_autocheck={"enabled": True, "student_visible": True},
    )


def test_only_staff_only_value_fields_are_sent_as_rubrics() -> None:
    rubrics = rubric_fields_for(_input())

    assert [rubric.field_id for rubric in rubrics] == [41, 42]
    assert rubrics[0].name == "תיעוד"
    assert rubrics[0].lower_limit == 1
    assert rubrics[0].upper_limit == 6
    assert rubrics[1].description == "Explain the score"


def test_response_targets_feedback_and_each_rubric_without_cross_contamination() -> None:
    response = build_ai_response(
        AICheckResult(
            outcome="concerns",
            content="Please add examples.",
            response_type=ResponseType.Comment,
            remaining=0,
            model="model",
            rubric_values=(
                AICheckRubricValue(41, "4"),
                AICheckRubricValue(42, "Good structure; examples are missing."),
            ),
        ),
        _input(),
    )

    assert response.segel_only is False
    assert [(item.field_id, item.content, item.raw) for item in response.content_descriptors] == [
        (1, "Please add examples.", False),
        (41, "4", True),
        (42, "Good structure; examples are missing.", True),
    ]

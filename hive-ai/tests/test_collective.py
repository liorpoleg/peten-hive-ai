from __future__ import annotations

import json

import httpx
import pytest

from hive_ai.collective import (
    CollectiveContext,
    CollectiveReviewError,
    CollectiveRubric,
    CollectiveSubmission,
    HiveCollectiveClient,
    blend_generation,
    parse_generation,
)


def _context() -> CollectiveContext:
    return CollectiveContext(
        exercise_id=9,
        program_id=1,
        program_name="Cyber",
        subject_name="Python",
        module_name="Functions",
        exercise_name="Calculator",
        rubrics=(CollectiveRubric(41, "Correctness", "1 is low; 4 is high", "number", 1, 4),),
        submissions=(
            CollectiveSubmission(10, 7, 101, "assignment:10:response:101", "answer one"),
            CollectiveSubmission(11, 8, 102, "assignment:11:response:102", "answer two"),
        ),
    )


def test_provider_output_is_complete_then_blended_in_code() -> None:
    output = json.dumps(
        {
            "results": [
                {
                    "assignment_id": 10,
                    "rubrics": [
                        {"field_id": 41, "absolute_score": 2, "cohort_score": 4, "explanation": "Evidence A"}
                    ],
                },
                {
                    "assignment_id": 11,
                    "rubrics": [
                        {"field_id": 41, "absolute_score": 4, "cohort_score": 2, "explanation": "Evidence B"}
                    ],
                },
            ]
        }
    )

    generation = parse_generation(output, _context())
    blended = blend_generation(generation, 35)

    assert [result["rubrics"][0]["content"] for result in blended] == ["3", "3"]  # type: ignore[index]


def test_incomplete_provider_output_is_rejected() -> None:
    output = '{"results":[{"assignment_id":10,"rubrics":[]}]}'

    with pytest.raises(CollectiveReviewError, match="incomplete"):
        parse_generation(output, _context())


def test_source_hash_changes_when_a_submission_changes() -> None:
    original = _context()
    changed = CollectiveContext(
        exercise_id=original.exercise_id,
        program_id=original.program_id,
        program_name=original.program_name,
        subject_name=original.subject_name,
        module_name=original.module_name,
        exercise_name=original.exercise_name,
        rubrics=original.rubrics,
        submissions=(
            CollectiveSubmission(10, 7, 103, "assignment:10:response:103", "changed"),
            original.submissions[1],
        ),
    )

    assert changed.source_hash != original.source_hash


def test_hive_client_loads_latest_submissions_and_posts_staff_only_values() -> None:
    posted: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:  # noqa: PLR0911 - endpoint fixture table
        if request.url.path == "/course/exercises/9/":
            return httpx.Response(200, json={"id": 9, "name": "Calculator", "parent_module": 3})
        if request.url.path == "/course/modules/3/":
            return httpx.Response(200, json={"id": 3, "name": "Functions", "parent_subject": 2})
        if request.url.path == "/course/subjects/2/":
            return httpx.Response(200, json={"id": 2, "name": "Python", "parent_program": 1})
        if request.url.path == "/course/programs/1/":
            return httpx.Response(200, json={"id": 1, "name": "Cyber"})
        if request.url.path == "/course/exercises/9/fields/":
            return httpx.Response(
                200,
                json=[
                    {
                        "id": 41,
                        "name": "Correctness",
                        "description": "1 to 4",
                        "type": "number",
                        "staff_responses": True,
                        "has_value": True,
                        "lower_limit": 1,
                        "upper_limit": 4,
                    }
                ],
            )
        if request.url.path == "/assignments/":
            return httpx.Response(200, json=[{"id": 10, "user": 7}, {"id": 11, "user": 8}])
        if request.url.path == "/assignments/10/responses/" and request.method == "GET":
            return httpx.Response(
                200,
                json=[
                    {"id": 100, "date": "2026-01-01", "response_type": "Submission", "contents": []},
                    {
                        "id": 101,
                        "date": "2026-01-02",
                        "response_type": "Submission",
                        "contents": [{"field": 1, "content": "answer one"}],
                    },
                ],
            )
        if request.url.path == "/assignments/11/responses/" and request.method == "GET":
            return httpx.Response(
                200,
                json=[
                    {
                        "id": 102,
                        "date": "2026-01-02",
                        "response_type": "Submission",
                        "contents": [{"field": 1, "content": "answer two"}],
                    }
                ],
            )
        if request.url.path == "/assignments/10/responses/" and request.method == "POST":
            posted.append(json.loads(request.content))
            return httpx.Response(201, json={"id": 900})
        return httpx.Response(404)

    client = HiveCollectiveClient("http://core", "token", transport=httpx.MockTransport(handler))
    context = client.load(9)
    response_id = client.post(10, [{"field_id": 41, "content": "3"}])
    client.close()

    assert [submission.response_id for submission in context.submissions] == [101, 102]
    assert response_id == 900
    assert posted == [
        {
            "contents": [{"field": 41, "content": "3"}],
            "dear_student": False,
            "hide_checker_name": False,
            "segel_only": True,
            "response_type": "Comment",
        }
    ]

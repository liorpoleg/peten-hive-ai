import pytest
from rest_framework.test import APIClient

from core.assignments.models import Assignment, AssignmentResponseType, AssignmentStatus
from core.fields.models import FormField
from core.management.models import CourseUser


@pytest.mark.django_db
def test_segel_responses(drf: APIClient, segel: CourseUser, assignment: Assignment) -> None:
    """
    Update an assignment response
    """
    drf.force_authenticate(user=segel)
    field = assignment.exercise.form_fields.all()[0].id

    # Create
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [{"content": "hi", "field": field}],
            "response_type": AssignmentResponseType.Comment,
        },
        format="json",
    )
    assert response.status_code == 201

    # See that it's right
    response = drf.get(
        f"/assignments/{assignment.id}/responses/",
    )
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["contents"][0]["content"] == "hi"

    # Update
    response = drf.put(
        f"/assignments/{assignment.id}/responses/{response.data[0]['id']}/",
        {
            "contents": [{"content": "Hello!", "field": field}],
            "response_type": AssignmentResponseType.Comment,
        },
        format="json",
    )
    assert response.status_code == 200

    # See that it's right
    response = drf.get(
        f"/assignments/{assignment.id}/responses/",
    )
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["contents"][0]["content"] == "Hello!"


@pytest.mark.django_db
def test_responses_status(drf: APIClient, segel: CourseUser, assignment: Assignment) -> None:
    """
    Update an assignment response
    """
    drf.force_authenticate(user=segel)
    field = assignment.exercise.form_fields.all()[0].id

    # Create a done response
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [{"content": "hi", "field": field}],
            "response_type": AssignmentResponseType.Done,
        },
        format="json",
    )
    assert response.status_code == 201
    response_id = response.data["id"]

    # See that status is done
    response = drf.get(
        f"/assignments/{assignment.id}/",
    )
    assert response.status_code == 200
    assert response.data["assignment_status"] == AssignmentStatus.Done.label

    # Update done response to a redo one
    response = drf.put(
        f"/assignments/{assignment.id}/responses/{response_id}/",
        {
            "contents": [{"content": "Hello!", "field": field}],
            "response_type": AssignmentResponseType.Redo,
        },
        format="json",
    )
    assert response.status_code == 200

    # See that it's still done
    response = drf.get(
        f"/assignments/{assignment.id}/",
    )
    assert response.status_code == 200
    assert response.data["assignment_status"] == AssignmentStatus.Redo.label

    # Add a comment
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [{"content": "hi", "field": field}],
            "response_type": AssignmentResponseType.Comment,
        },
        format="json",
    )
    assert response.status_code == 201

    # See that status it's still redo
    response = drf.get(
        f"/assignments/{assignment.id}/",
    )
    assert response.status_code == 200
    assert response.data["assignment_status"] == AssignmentStatus.Redo.label

    # Update redo response to a done one
    response = drf.put(
        f"/assignments/{assignment.id}/responses/{response_id}/",
        {
            "contents": [{"content": "Hello!", "field": field}],
            "response_type": AssignmentResponseType.Done,
        },
        format="json",
    )
    assert response.status_code == 200

    # See that status it's now done
    response = drf.get(
        f"/assignments/{assignment.id}/",
    )
    assert response.status_code == 200
    assert response.data["assignment_status"] == AssignmentStatus.Done.label

    # Add a segel-only
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [{"content": "hi", "field": field}],
            "response_type": AssignmentResponseType.AutoCheck,
            "segel_only": True,
        },
        format="json",
    )
    assert response.status_code == 201

    # See that student status is still done, but new status is autocheck
    response = drf.get(
        f"/assignments/{assignment.id}/",
    )
    assert response.status_code == 200
    assert response.data["student_assignment_status"] == AssignmentStatus.Done.label
    assert response.data["assignment_status"] == AssignmentStatus.AutoChecked.label

    # Update done response to a redo one
    response = drf.put(
        f"/assignments/{assignment.id}/responses/{response_id}/",
        {
            "contents": [{"content": "Hello!", "field": field}],
            "response_type": AssignmentResponseType.Redo,
        },
        format="json",
    )
    assert response.status_code == 200

    # See that status it's now done
    response = drf.get(
        f"/assignments/{assignment.id}/",
    )
    assert response.status_code == 200
    assert response.data["student_assignment_status"] == AssignmentStatus.Redo.label
    assert response.data["assignment_status"] == AssignmentStatus.AutoChecked.label

    # Add a done
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [{"content": "hi", "field": field}],
            "response_type": AssignmentResponseType.Done,
        },
        format="json",
    )
    assert response.status_code == 201

    # See that status it's now done
    response = drf.get(
        f"/assignments/{assignment.id}/",
    )
    assert response.status_code == 200
    assert response.data["student_assignment_status"] == AssignmentStatus.Done.label
    assert response.data["assignment_status"] == AssignmentStatus.Done.label

    # Update the first response
    response = drf.put(
        f"/assignments/{assignment.id}/responses/{response_id}/",
        {
            "contents": [{"content": "Hello!", "field": field}],
            "response_type": AssignmentResponseType.Redo,
        },
        format="json",
    )
    assert response.status_code == 200

    # See that status it now does nothing
    response = drf.get(
        f"/assignments/{assignment.id}/",
    )
    assert response.status_code == 200
    assert response.data["student_assignment_status"] == AssignmentStatus.Done.label
    assert response.data["assignment_status"] == AssignmentStatus.Done.label


@pytest.mark.django_db
def test_fields(
    drf: APIClient,
    hanich: CourseUser,
    segel: CourseUser,
    assignment: Assignment,
    required_field: FormField,
    segel_field: FormField,
    basic_classroom_field: FormField,
    medium_classroom_field: FormField,
) -> None:
    """
    Field required and segel only
    """
    drf.force_authenticate(user=hanich)

    # Dont' allow not content
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [],
            "response_type": AssignmentResponseType.Comment,
        },
        format="json",
    )
    assert response.status_code == 400

    # Create response
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [{"content": "hi", "field": required_field.pk}],
            "response_type": AssignmentResponseType.Comment,
        },
        format="json",
    )
    assert response.status_code == 201

    # Make sure we get the content we sent
    response_id = response.data["id"]
    response = drf.get(
        f"/assignments/{assignment.id}/responses/{response_id}/",
    )
    assert response.status_code == 200
    assert len(response.data["contents"]) == 1
    assert segel_field not in [field["field"] for field in response.data["contents"]]

    # Don't allow hanich post to segel field
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [{"content": "hi", "field": required_field.pk}, {"content": "hi", "field": segel_field.pk}],
            "response_type": AssignmentResponseType.Comment,
        },
        format="json",
    )
    assert response.status_code == 400

    # Allow hanich post to group field he is a part of
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [
                {"content": "hi", "field": required_field.pk},
                {"content": "hi", "field": basic_classroom_field.pk},
            ],
            "response_type": AssignmentResponseType.Comment,
        },
        format="json",
    )
    assert response.status_code == 201

    # Allow segel to post and view every field regarding groups
    drf.force_authenticate(user=segel)
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [
                {"content": "hi", "field": required_field.pk},
                {"content": "hi", "field": basic_classroom_field.pk},
                {"content": "hi", "field": medium_classroom_field.pk},
            ],
            "response_type": AssignmentResponseType.Comment,
        },
        format="json",
    )
    assert response.status_code == 201

    # Allow hanich to only view group fields he is a part of
    drf.force_authenticate(user=hanich)
    response_id = response.data["id"]
    response = drf.get(
        f"/assignments/{assignment.id}/responses/{response_id}/",
    )
    assert response.status_code == 200
    assert len(response.data["contents"]) == 2
    assert basic_classroom_field.id in [field["field"] for field in response.data["contents"]]
    assert medium_classroom_field.id not in [field["field"] for field in response.data["contents"]]

    # Don't allow hanich post to group field he is not a part of
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [
                {"content": "hi", "field": required_field.pk},
                {"content": "hi", "field": medium_classroom_field.pk},
            ],
            "response_type": AssignmentResponseType.Comment,
        },
        format="json",
    )
    assert response.status_code == 400

    # Allow segel post to segel field
    drf.force_authenticate(user=segel)
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [{"content": "hi", "field": required_field.pk}, {"content": "hi", "field": segel_field.pk}],
            "response_type": AssignmentResponseType.Comment,
        },
        format="json",
    )
    assert response.status_code == 201

    # Allow segel to view Segel
    response_id = response.data["id"]
    response = drf.get(
        f"/assignments/{assignment.id}/responses/{response_id}/",
    )
    assert response.status_code == 200
    assert len(response.data["contents"]) == 2
    assert segel_field.id in [field["field"] for field in response.data["contents"]]

    # Don't allow hanich to view Segel
    drf.force_authenticate(user=hanich)
    response = drf.get(
        f"/assignments/{assignment.id}/responses/{response_id}/",
    )
    assert response.status_code == 200
    assert len(response.data["contents"]) == 1
    assert segel_field.id not in [field["field"] for field in response.data["contents"]]

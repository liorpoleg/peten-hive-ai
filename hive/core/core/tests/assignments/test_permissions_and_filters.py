import pytest
from rest_framework.test import APIClient

from core.assignments.models import Assignment, AssignmentResponseType
from core.management.models import CourseUser


@pytest.mark.django_db
def test_hanich_assignment_permitted(
    drf: APIClient, hanich: CourseUser, assignment: Assignment, other_assignment: Assignment
) -> None:
    """
    Hanichim should only be permitted to access their own assignment
    """
    drf.force_authenticate(user=hanich)
    response = drf.get("/assignments/")
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["id"] == assignment.id
    response = drf.get(f"/assignments/{other_assignment.id}/")
    assert response.status_code == 404
    response = drf.get(f"/assignments/{assignment.id}/")
    assert response.status_code == 200


@pytest.mark.django_db
def test_hanich_cant_assign(drf: APIClient, hanich: CourseUser, assignment: Assignment) -> None:
    """
    Hanichim should not be allowed to create assignments
    """
    drf.force_authenticate(user=hanich)
    response = drf.post("/assignments/")
    assert response.status_code == 403
    response = drf.post(f"/assignments/{assignment.id}/")
    assert response.status_code == 403


@pytest.mark.django_db
def test_hanich_responses_permitted(
    drf: APIClient, hanich: CourseUser, assignment: Assignment, other_assignment: Assignment
) -> None:
    """
    Hanichim should only be permitted to respond to their own assignment
    """
    drf.force_authenticate(user=hanich)
    assignment_content = ({"field": assignment.exercise.form_fields.all()[0].id, "content": "hiii"},)
    other_assignment_content = ({"field": other_assignment.exercise.form_fields.all()[0].id, "content": "hiii"},)
    response = drf.post(
        f"/assignments/{other_assignment.id}/responses/",
        {
            "contents": other_assignment_content,
            "response_type": AssignmentResponseType.Comment,
        },
        format="json",
    )
    assert response.status_code == 400
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {"contents": assignment_content, "response_type": AssignmentResponseType.Comment},
        format="json",
    )
    assert response.status_code == 201
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {"contents": assignment_content, "response_type": AssignmentResponseType.Submission},
        format="json",
    )
    assert response.status_code == 201
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {"contents": assignment_content, "response_type": AssignmentResponseType.WorkInProgress},
        format="json",
    )
    assert response.status_code == 201
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {"contents": assignment_content, "response_type": AssignmentResponseType.AutoCheck},
        format="json",
    )
    assert response.status_code == 400
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {"contents": assignment_content, "response_type": AssignmentResponseType.Redo},
        format="json",
    )
    assert response.status_code == 400
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {"contents": assignment_content, "response_type": AssignmentResponseType.Done},
        format="json",
    )
    assert response.status_code == 400

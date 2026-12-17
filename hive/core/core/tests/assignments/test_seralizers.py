import pytest
from rest_framework.test import APIClient

from core.assignments.models import Assignment
from core.management.models import CourseUser


@pytest.mark.django_db
@pytest.mark.usefixtures("review")
def test_hanich_assignment_checker(
    drf: APIClient, hanich: CourseUser, assignment: Assignment, animal: CourseUser
) -> None:
    """
    Hanichim should see course animal as checker
    """
    drf.force_authenticate(user=hanich)
    response = drf.get(f"/assignments/{assignment.id}/responses/")
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["user"] == animal.id


@pytest.mark.django_db
@pytest.mark.usefixtures("review")
@pytest.mark.parametrize("user", ["segel", "checker"], indirect=True)
def test_segel_assignment_checker(
    drf: APIClient, user: CourseUser, assignment: Assignment, checker: CourseUser
) -> None:
    """
    Segel or checker should see real user
    """
    drf.force_authenticate(user=user)
    response = drf.get(f"/assignments/{assignment.id}/responses/")
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["user"] == checker.id

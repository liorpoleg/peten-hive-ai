import pytest
from rest_framework.test import APIClient

from core.assignments.models import Assignment
from core.management.models import Clearance, CourseUser
from core.management.tasks import internal_update_current_assignment_task
from core.queues.models import Queue


@pytest.mark.django_db
def test_user_edit_permitted(
    drf: APIClient, hanich: CourseUser, animal: CourseUser, segel: CourseUser, admin: CourseUser
) -> None:
    """
    Staff can only edit hanichim
    """

    drf.force_authenticate(user=hanich)

    response = drf.get(f"/management/users/{segel.id}/")
    assert response.status_code == 404

    response = drf.get(f"/management/users/{animal.id}/")
    assert response.status_code == 200
    assert response.data["clearance"] == Clearance.Segel

    response = drf.post("/management/users/", {"first_name": "Blah"}, format="json")
    assert response.status_code == 403

    response = drf.patch(f"/management/users/{hanich.id}/", {"first_name": "Blah"}, format="json")
    assert response.status_code == 403

    drf.force_authenticate(user=animal)
    response = drf.patch(f"/management/users/{hanich.id}/", {"first_name": "Blah"}, format="json")
    assert response.status_code == 403

    response = drf.post("/management/users/", {"first_name": "Blah"}, format="json")
    assert response.status_code == 403

    drf.force_authenticate(user=segel)
    response = drf.patch(f"/management/users/{segel.id}/", {"first_name": "Blah"}, format="json")
    assert response.status_code == 403

    response = drf.post("/management/users/", {"first_name": "Blah"}, format="json")
    assert response.status_code == 403

    drf.force_authenticate(user=segel)
    response = drf.patch(f"/management/users/{hanich.id}/", {"first_name": "Blah"}, format="json")
    assert response.status_code == 200

    drf.force_authenticate(user=admin)
    response = drf.patch(f"/management/users/{segel.id}/", {"first_name": "Blah"}, format="json")
    assert response.status_code == 200

    # This user is invalid - we just want to check we get invalid error, instead of not permitted
    response = drf.post("/management/users/", {"first_name": "Blah"}, format="json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_choose_assignment_permitted(
    drf: APIClient, hanich: CourseUser, choice_queue: Queue, subject_queue: Queue, assignment: Assignment
) -> None:
    """
    Staff can only edit hanichim
    """

    drf.force_authenticate(user=hanich)

    response = drf.patch("/management/users/me/", {"current_assignment": assignment.id}, format="json")
    assert response.status_code == 403

    hanich.queue = subject_queue
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment is not None

    hanich.queue = choice_queue
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert not hanich.current_assignment

    response = drf.patch("/management/users/me/", {"current_assignment": assignment.id}, format="json")
    assert response.status_code == 400

    assignments = hanich.current_assignment_options.all()
    response = drf.patch("/management/users/me/", {"current_assignment": assignments[0].id}, format="json")
    assert response.status_code == 200
    hanich.refresh_from_db()
    assert hanich.current_assignment == assignments[0]


@pytest.mark.django_db
def test_is_checker_allows_checker_and_higher_clearance(
    drf: APIClient,
    hanich: CourseUser,
    checker: CourseUser,
    segel: CourseUser,
    admin: CourseUser,
) -> None:
    """The nginx AI API gate must be available exactly to Checker and above."""
    for user, expected_status in (
        (hanich, 403),
        (checker, 200),
        (segel, 200),
        (admin, 200),
    ):
        drf.force_authenticate(user=user)
        assert drf.get("/management/users/is_checker/").status_code == expected_status

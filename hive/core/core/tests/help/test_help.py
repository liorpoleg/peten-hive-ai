import pytest
from rest_framework.test import APIClient

from core.help.models import Help
from core.management.models import CourseUser


# A002: the fixture's name is `help`
@pytest.mark.django_db
def test_hanich_responses(drf: APIClient, hanich: CourseUser, help: Help) -> None:  # noqa: A002
    """
    Respond to help
    """
    drf.force_authenticate(user=hanich)
    response = drf.post(
        f"/help/{help.id}/responses/",
        {"contents": "hi", "response_type": "Open"},
        format="json",
    )
    assert response.status_code == 201
    response = drf.get(
        f"/help/{help.id}/responses/",
    )
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["contents"] == "hi"


# A002: the fixture's name is `help`
@pytest.mark.django_db
def test_segel_responses(drf: APIClient, segel: CourseUser, help: Help) -> None:  # noqa: A002
    """
    Update a help
    """
    drf.force_authenticate(user=segel)
    response = drf.post(
        f"/help/{help.id}/responses/",
        {"contents": "hi", "response_type": "Open"},
        format="json",
    )
    assert response.status_code == 201
    response = drf.get(
        f"/help/{help.id}/responses/",
    )
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["contents"] == "hi"
    response = drf.put(
        f"/help/{help.id}/responses/{response.data[0]['id']}/",
        {"contents": "Hello!", "response_type": "Open"},
        format="json",
    )
    assert response.status_code == 200
    assert response.data["contents"] == "Hello!"


# A002: the fixture's name is `help`
@pytest.mark.django_db
def test_help_status(drf: APIClient, segel: CourseUser, help: Help) -> None:  # noqa: A002
    """
    Update a help
    """

    # Open help
    drf.force_authenticate(user=segel)
    response = drf.post(
        f"/help/{help.id}/responses/",
        {"contents": "hi", "response_type": "Open"},
        format="json",
    )
    assert response.status_code == 201
    response_id = response.data["id"]
    response = drf.get(
        f"/help/{help.id}/",
    )
    assert response.status_code == 200
    assert response.data["help_status"] == "Open"

    # Resolve
    response = drf.put(
        f"/help/{help.id}/responses/{response_id}/",
        {"contents": "Hello!", "response_type": "Resolve"},
        format="json",
    )
    assert response.status_code == 200
    response = drf.get(
        f"/help/{help.id}/",
    )
    assert response.status_code == 200
    assert response.data["help_status"] == "Resolved"

    # Add segel only, make sure does nothing
    response = drf.post(
        f"/help/{help.id}/responses/",
        {"contents": "hi", "response_type": "Open", "segel_only": True},
        format="json",
    )
    assert response.status_code == 201
    response = drf.get(
        f"/help/{help.id}/",
    )
    assert response.status_code == 200
    assert response.data["help_status"] == "Resolved"

    # Edit, make sure changes
    response = drf.put(
        f"/help/{help.id}/responses/{response_id}/",
        {"contents": "Hello!", "response_type": "Open"},
        format="json",
    )
    assert response.status_code == 200
    response = drf.get(
        f"/help/{help.id}/",
    )
    assert response.status_code == 200
    assert response.data["help_status"] == "Open"

    # Add real response
    response = drf.post(
        f"/help/{help.id}/responses/",
        {"contents": "hi", "response_type": "Resolve"},
        format="json",
    )
    assert response.status_code == 201
    response = drf.get(
        f"/help/{help.id}/",
    )
    assert response.status_code == 200
    assert response.data["help_status"] == "Resolved"

    # Edit, make sure doesn't change
    response = drf.put(
        f"/help/{help.id}/responses/{response_id}/",
        {"contents": "Hello!", "response_type": "Open"},
        format="json",
    )
    assert response.status_code == 200
    response = drf.get(
        f"/help/{help.id}/",
    )
    assert response.status_code == 200
    assert response.data["help_status"] == "Resolved"

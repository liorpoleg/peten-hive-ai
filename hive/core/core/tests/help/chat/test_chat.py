import pytest
from rest_framework.test import APIClient

from core.help.models import Help, HelpVisibility
from core.management.models import CourseUser
from core.tests.help.chat.factories import ChatFactory
from core.tests.management.factories import SegelFactory


def respond_and_validate_success(drf: APIClient, chat: Help, count: int) -> None:
    response = drf.post(
        f"/help/{chat.id}/responses/",
        {"contents": "hi", "response_type": "Comment"},
        format="json",
    )
    assert response.status_code == 201
    response = drf.get(
        f"/help/{chat.id}/responses/",
    )
    assert response.status_code == 200
    assert len(response.data) == count
    assert response.data[count - 1]["contents"] == "hi"


def respond_and_validate_permission_denied(drf: APIClient, chat: Help) -> None:
    response = drf.post(
        f"/help/{chat.id}/responses/",
        {"contents": "hi", "response_type": "Comment"},
        format="json",
    )
    assert response.status_code == 403

    # Should get 0 responses back.
    response = drf.get(
        f"/help/{chat.id}/responses/",
    )
    assert response.status_code == 200
    assert len(response.data) == 0


def change_visibility(drf: APIClient, chat: Help, segel: CourseUser, visibility: HelpVisibility) -> None:
    drf.force_authenticate(user=segel)
    response = drf.patch(
        f"/help/{chat.id}/",
        {"visibility": visibility},
        format="json",
    )
    assert response.status_code == 200


@pytest.mark.django_db
def test_visibility(
    drf: APIClient, hanich: CourseUser, segel: CourseUser, checker: CourseUser, admin: CourseUser
) -> None:
    """
    Test visibility
    """

    # Create AuthorOnly chat, hanich and segel should respond, other segel and checker can't.
    message_count = 0
    chat = ChatFactory.create(user=hanich, author=segel, visibility=HelpVisibility.AuthorOnly)

    for user in [hanich, segel]:
        drf.force_authenticate(user=user)
        message_count += 1
        respond_and_validate_success(drf, chat, message_count)

    other_segel = SegelFactory.create()
    for user in [other_segel, checker, admin]:
        drf.force_authenticate(user=user)
        respond_and_validate_permission_denied(drf, chat)

    # Change to AllStaff, hanich, segel and other segel can respond, checker can't
    change_visibility(drf, chat, segel, HelpVisibility.AllStaff)
    for user in [hanich, segel, other_segel]:
        drf.force_authenticate(user=user)
        message_count += 1
        respond_and_validate_success(drf, chat, message_count)

    drf.force_authenticate(user=checker)
    respond_and_validate_permission_denied(drf, chat)

    # Change to AllStaffAndCheckers, everyone can respond
    change_visibility(drf, chat, segel, HelpVisibility.AllStaffAndCheckers)
    for user in [hanich, segel, other_segel, checker]:
        drf.force_authenticate(user=user)
        message_count += 1
        respond_and_validate_success(drf, chat, message_count)

import pytest
from rest_framework.test import APIClient

from core.management.models import CourseUser
from core.notifications.models import Notification


@pytest.mark.django_db
def test_notification_permitted(
    drf: APIClient,
    hanich_notification: Notification,
    admin_notification: Notification,
    hanich: CourseUser,
    hanich2: CourseUser,
    admin: CourseUser,
) -> None:
    """
    People should only be permitted to access their own notifications
    """
    drf.force_authenticate(user=hanich)

    # List length own
    response = drf.get("/notification/")
    assert response.status_code == 200
    assert len(response.data) == 1

    # Read own
    response = drf.get(f"/notification/{hanich_notification.id}/")
    assert response.status_code == 200

    # Read other's
    drf.force_authenticate(user=hanich2)
    response = drf.get(f"/notification/{hanich_notification.id}/")
    assert response.status_code == 404

    # Read segel's
    response = drf.get(f"/notification/{admin_notification.id}/")
    assert response.status_code == 404

    # Mark own as read
    drf.force_authenticate(user=hanich)
    response = drf.patch(f"/notification/{hanich_notification.id}/", {"was_read": True}, format="json")
    assert response.status_code == 200
    assert response.data["was_read"] is False  # hanich can't mark as read (only delete)

    drf.force_authenticate(user=hanich2)
    # Mark other's as read
    response = drf.patch(f"/notification/{hanich_notification.id}/", {"was_read": True}, format="json")
    assert response.status_code == 404

    # Mark segel's as read
    response = drf.patch(f"/notification/{admin_notification.id}/", {"was_read": True}, format="json")
    assert response.status_code == 404

    # Delete other's
    response = drf.delete(f"/notification/{hanich_notification.id}/")
    assert response.status_code == 404

    # Delete segel's
    response = drf.patch(f"/notification/{admin_notification.id}/")
    assert response.status_code == 404

    drf.force_authenticate(user=admin)

    # List length own
    response = drf.get("/notification/")
    assert response.status_code == 200
    assert len(response.data) == 1

    # Read own
    response = drf.get(f"/notification/{admin_notification.id}/")
    assert response.status_code == 200

    # Read other's
    response = drf.get(f"/notification/{hanich_notification.id}/")
    assert response.status_code == 404

    # Mark own as read
    response = drf.patch(f"/notification/{admin_notification.id}/", {"was_read": True}, format="json")
    assert response.status_code == 200

    # Mark segel's as read
    response = drf.patch(f"/notification/{hanich_notification.id}/", {"was_read": True}, format="json")
    assert response.status_code == 404

    # Delete other's
    response = drf.delete(f"/notification/{hanich_notification.id}/")
    assert response.status_code == 404

    # Delete own
    response = drf.delete(f"/notification/{admin_notification.id}/")
    assert response.status_code == 204

    # Delete own
    drf.force_authenticate(user=hanich)
    response = drf.delete(f"/notification/{hanich_notification.id}/")
    assert response.status_code == 204

import pytest

from core.management.models import CourseUser


@pytest.mark.django_db
def test_loading_user_with_deferred_fields_does_not_recurse(hanich: CourseUser) -> None:
    user = CourseUser.objects.only("pk").get(pk=hanich.pk)

    assert "status" in user.get_deferred_fields()
    assert user.pk == hanich.pk

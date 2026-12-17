import pytest
from rest_framework.test import APIClient

from core.course.models import Program
from core.management.models import CourseUser, UserHistory
from core.management.tasks import internal_update_current_assignment_task
from core.queues.models import Queue
from core.tests.management.factories import ClassFactory


@pytest.mark.django_db
def test_unassign_override_queues(
    drf: APIClient, segel: CourseUser, hanich: CourseUser, module_queue: Queue, program: Program
) -> None:
    """
    Test unassigning override queue from class view button
    """
    hanich.override_queue = module_queue
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment is not None
    assert hanich.valid is True

    classroom = ClassFactory.create(program=program)
    classroom.users.add(hanich)
    assert classroom.users.get(override_queue__isnull=False) == hanich

    drf.force_authenticate(user=segel)
    response = drf.patch(f"/management/classes/{classroom.id}/unassign_override_queues/")
    assert response.status_code == 200
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert not classroom.users.filter(
        override_queue__isnull=False,
    ).exists()
    hanich = CourseUser.objects.get(pk=hanich.pk)
    assert hanich.current_assignment is None
    user_history_actions = len(UserHistory.objects.filter(user=hanich))
    response = drf.patch(f"/management/classes/{classroom.id}/unassign_override_queues/")
    assert len(UserHistory.objects.filter(user=hanich)) == user_history_actions

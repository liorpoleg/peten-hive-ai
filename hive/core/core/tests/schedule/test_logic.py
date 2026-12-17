import pytest
from rest_framework.test import APIClient

from core.course.models import Exercise
from core.management.models import Class, CourseUser
from core.management.tasks import internal_update_current_assignment_task
from core.schedule.models import Lesson


@pytest.mark.django_db
def test_class_lesson(
    drf: APIClient,
    admin: CourseUser,
    exercises: list[Exercise],
    classroom: Class,
    lesson: Lesson,
    hanich: CourseUser,
    hanich1: CourseUser,
    hanich2: CourseUser,
    hanich3: CourseUser,
    hanich4: CourseUser,
) -> None:
    """
    Make sure lessons can be assigned to classes
    """
    drf.force_authenticate(user=admin)
    drf.post(
        f"/management/classes/{classroom.id}/lesson/",
        {
            "lesson": lesson.id,
        },
        format="json",
    )
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    hanich1.refresh_from_db()
    hanich2.refresh_from_db()
    hanich3.refresh_from_db()
    hanich4.refresh_from_db()

    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == exercises[0]
    assert hanich3.current_assignment is not None
    assert hanich3.current_assignment.exercise == exercises[0]
    assert hanich1.current_assignment is not None
    assert hanich1.current_assignment.exercise == exercises[1]
    assert hanich2.current_assignment is None
    assert hanich4.current_assignment is not None
    assert hanich4.current_assignment.exercise == exercises[2]

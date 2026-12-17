import logging
from typing import Any

from django.db.models.signals import m2m_changed, post_delete, post_save
from django.dispatch import receiver
from django.utils import timezone

from core.course.models import CourseSyncStatus
from core.management.fs import save_student_groups
from core.management.models import (
    Class,
    ClassType,
    CourseUser,
    Seating,
    Status,
    UserHistory,
)

logger = logging.getLogger(__name__)


@receiver(post_save, sender=CourseUser)
def auto_toilet(*, instance: CourseUser, **_: Any) -> None:
    if not (instance.program and instance.program.auto_toilet):
        return
    students_in_bathroom = CourseUser.objects.filter(program=instance.program, status=Status.Toilet)
    amount_to_release = max(instance.program.auto_toilet_count - students_in_bathroom.count(), 0)
    # Get the students to release as a list of ids (and not queryset) so that they don't vanish after we change their status
    student_ids_to_release = list(
        CourseUser.objects.filter(program=instance.program, status=Status.ToiletRequest)
        .order_by("status_date")
        .values_list("pk", flat=True)[:amount_to_release],
    )
    # Update the students' status and create histories
    students_to_release = CourseUser.objects.filter(pk__in=student_ids_to_release)
    students_to_release.update(status=Status.Toilet, status_date=timezone.now())
    histories = [UserHistory.create_history(student) for student in students_to_release]
    UserHistory.objects.bulk_create(histories)


@receiver(m2m_changed, sender=Seating)
def seat_student(
    *,
    instance: Class | CourseUser | Seating,
    action: str,
    pk_set: list[int],
    **_: Any,
) -> None:
    # This should never happen, but as django docs specify it is possible,
    # we need to handle it gracefully.
    if type(instance) is Seating:
        logger.warning(
            "Seating signal called with Seating instance. "
            "This should never happen, please report this to Hive's developers.",
        )
        return

    # When modifying classes by editing a user or a class, post_save is not called on Seating.
    # Instead, we ge this signal.

    # Prevent seats with hostname being deleted by removing a user from a class
    if action == "pre_remove":
        if type(instance) is Class:
            seats = Seating.objects.filter(
                classroom=instance,
                hanich__in=pk_set,
                classroom__type=ClassType.Room,
                hostname__isnull=False,
            )
        elif type(instance) is CourseUser:
            seats = Seating.objects.filter(
                classroom__in=pk_set,
                hanich=instance,
                classroom__type=ClassType.Room,
                hostname__isnull=False,
            )
        new_seats = [
            Seating(hanich=None, classroom=seat.classroom, hostname=seat.hostname, x=seat.x, y=seat.y) for seat in seats
        ]
        seats.update(hostname=None)
        Seating.objects.bulk_create(new_seats)

    # Update lesson on student change
    elif action == "post_add":
        if type(instance) is Class and instance.last_lesson:
            instance.last_lesson = None
            instance.save()
        elif type(instance) is CourseUser:
            Class.objects.filter(pk__in=pk_set).update(last_lesson=None)


@receiver(post_save, sender=Seating)
def move_student(*, instance: Seating, **_: Any) -> None:
    if instance.classroom.last_lesson:
        instance.classroom.last_lesson = None
        instance.classroom.save()


@receiver(post_delete, sender=Class)
@receiver(post_save, sender=Class)
def room_or_student_group_created_or_updated_or_deleted(*, instance: Class, **_: Any) -> None:
    if instance.type == ClassType.StudentGroup and instance.program.sync_status == CourseSyncStatus.Normal:
        save_student_groups(instance.program.id)

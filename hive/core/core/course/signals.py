import logging
from typing import Any

from django.db import transaction
from django.db.models.signals import (
    m2m_changed,
    post_delete,
    post_save,
    pre_delete,
    pre_save,
)
from django.dispatch import receiver

from core.course.models import (
    CourseObject,
    CourseSyncStatus,
    Exercise,
    Module,
    Program,
    Subject,
)
from core.course.tasks import course_object_tasks, delete_task, update_exercise_task

logger = logging.getLogger(__name__)


@receiver(pre_save, sender=Program)
@receiver(pre_save, sender=Subject)
@receiver(pre_save, sender=Module)
@receiver(pre_save, sender=Exercise)
def courseobject_pre_save_signal(
    *,
    instance: Program | Subject | Module | Exercise,
    **_: Any,
) -> None:
    """
    Save current path, so we can move this later
    """
    instance.save_current_local_path()


@receiver(post_save, sender=Program)
@receiver(post_save, sender=Subject)
@receiver(post_save, sender=Module)
@receiver(post_save, sender=Exercise)
def courseobject_post_save_signal(
    *,
    sender: type[CourseObject],
    instance: Program | Subject | Module | Exercise,
    created: bool,
    now: bool = False,
    **_: Any,
) -> None:
    """
    Update course object on disk
    """
    # If created, load from disk.
    if created:
        # If this was triggered directly, create a task
        if not instance.parent or instance.parent.sync_status == CourseSyncStatus.Normal:
            logger.info(f"Loading from disk {sender.__name__} {instance.local_path}")
            # Allow for immediate execution
            if now:
                # FBT003: the task is defined with only two int posonly arguments
                course_object_tasks[sender].create(instance.pk, False)  # noqa: FBT003
            else:
                # FBT003: the task is defined with only two int posonly arguments
                transaction.on_commit(lambda: course_object_tasks[sender].create.delay(instance.pk, False))  # noqa: FBT003
        # Otherwise, if this signal was triggered by parent creation, we are already in a task - call directly
        elif instance.parent.sync_status == CourseSyncStatus.Creating:
            logger.info(f"Nested loading from disk {sender.__name__} {instance.local_path}")
            # FBT003: the task is defined with only two int posonly arguments
            transaction.on_commit(lambda: course_object_tasks[sender].create(instance.pk, True))  # noqa: FBT003

    # If we are updating, trigger an update task.
    elif instance.sync_status == CourseSyncStatus.Normal:
        logger.info(f"Saving to disk {sender.__name__} {instance.local_path}")
        transaction.on_commit(
            lambda: course_object_tasks[sender].update(instance.id, instance.current_local_path, instance.current_name),
        )


@receiver(m2m_changed, sender=Exercise.tags.through)
def exercise_tags_changed_signal(
    *,
    instance: Exercise,
    action: str,
    **_: Any,
) -> None:
    """
    Update exercise after tags have changed (were added/removed).
    """
    # This should never happen, but as django docs specify it is possible,
    # we need to handle it gracefully.
    if type(instance) is not Exercise:
        logger.warning(
            "Exercise.tags.through signal called with Exercise.tags.through instance. "
            "This should never happen, please report this to Hive's developers.",
        )
        return

    if action in {"post_add", "post_remove"}:
        transaction.on_commit(
            lambda: update_exercise_task.delay(instance.id, instance.current_local_path, instance.current_name),
        )


@receiver(pre_delete, sender=Program)
@receiver(pre_delete, sender=Subject)
@receiver(pre_delete, sender=Module)
@receiver(pre_delete, sender=Exercise)
def courseobject_pre_delete_signal(
    *,
    sender: type[CourseObject],
    instance: Program | Subject | Module | Exercise,
    **_: Any,
) -> None:
    """
    When a CourseObject is deleted, mark it so that only it will interact with the FS
    """
    logger.info(f"Setting delete on {sender.__name__} {instance.local_path}")
    instance.__class__.objects.filter(id=instance.id).update(sync_status=CourseSyncStatus.Deleting)


@receiver(post_delete, sender=Subject)
@receiver(post_delete, sender=Module)
@receiver(post_delete, sender=Exercise)
def courseobject_post_delete_signal(
    *,
    sender: type[CourseObject],
    instance: Subject | Module | Exercise,
    **_: Any,
) -> None:
    """
    When a CourseObject (except for a program) is deleted, also delete it from FS - unless its parent is being deleted
    """
    instance.parent.refresh_from_db()
    if instance.parent.sync_status == CourseSyncStatus.Deleting:
        return
    logger.info(f"Deleting {sender.__name__} {instance.local_path}")
    transaction.on_commit(lambda: delete_task.delay(instance.local_path, instance.logical_name))

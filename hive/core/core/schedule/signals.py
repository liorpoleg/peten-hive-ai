import logging
from typing import Any

from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_delete, pre_save
from django.dispatch import receiver

from core.course.models import CourseSyncStatus, Module
from core.schedule.fs import save_event_categories, save_event_tags, save_lessons_task
from core.schedule.models import Event, EventCategory, EventTag, Lesson, LessonRule

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lesson / LessonRule signals (filesystem sync)
# ---------------------------------------------------------------------------


@receiver(post_save, sender=LessonRule)
@receiver(post_delete, sender=LessonRule)
def rule_updated_signal(*, instance: LessonRule, **_: Any) -> None:
    if not instance.lesson.is_deleting:
        lesson_updated_signal(instance=instance.lesson)


@receiver(pre_delete, sender=Lesson)
def lesson_deleting_signal(*, instance: Lesson, **_: Any) -> None:
    Lesson.objects.filter(id=instance.id).update(is_deleting=True)


@receiver(post_delete, sender=Lesson)
@receiver(post_save, sender=Lesson)
def lesson_updated_signal(*, instance: Lesson, **_: Any) -> None:
    if instance.module.sync_status != CourseSyncStatus.Normal:
        return

    logger.info(f"Lesson {instance} modified, saving to disk")
    transaction.on_commit(lambda: save_lessons_task.delay([instance.module.id]))


# ---------------------------------------------------------------------------
# EventCategory filesystem sync
# ---------------------------------------------------------------------------


@receiver(post_save, sender=EventCategory)
@receiver(post_delete, sender=EventCategory)
def event_category_edited_or_created_or_deleted(**kwargs: dict[str, Any]) -> None:
    save_event_categories()


# ---------------------------------------------------------------------------
# EventTag filesystem sync
# ---------------------------------------------------------------------------


@receiver(post_save, sender=EventTag)
@receiver(post_delete, sender=EventTag)
def event_tag_edited_or_created_or_deleted(**kwargs: dict[str, Any]) -> None:
    save_event_tags()


# ---------------------------------------------------------------------------
# Event.subject denormalization
# ---------------------------------------------------------------------------


@receiver(pre_save, sender=Event)
def event_sync_subject(*, instance: Event, **_: Any) -> None:
    """Keep event.subject in sync with event.lesson.subject."""
    lesson = instance.lesson
    instance.subject = lesson.subject if lesson else None


# ---------------------------------------------------------------------------
# Cascade: category visibility → hidden_from_students (one-way)
# ---------------------------------------------------------------------------


@receiver(post_save, sender=EventCategory)
def category_visibility_changed(*, instance: EventCategory, **_: Any) -> None:
    """When category becomes invisible, mark all its events as hidden."""
    if not instance.visible_to_students:
        Event.objects.filter(category=instance, hidden_from_students=False).update(
            hidden_from_students=True,
        )


# ---------------------------------------------------------------------------
# Cascade: subject changes → events (bulk subject_id update)
# ---------------------------------------------------------------------------


@receiver(pre_save, sender=Lesson)
def lesson_sync_subject_from_module(*, instance: Lesson, **_: Any) -> None:
    """Keep lesson.subject in sync with lesson.module.parent_subject."""
    instance.subject = instance.module.parent_subject


@receiver(post_save, sender=Lesson)
def lesson_subject_changed(*, instance: Lesson, **_: Any) -> None:
    """When a lesson's subject changes, update all events with this lesson."""
    Event.objects.filter(lesson=instance).exclude(subject=instance.subject).update(
        subject=instance.subject,
    )


@receiver(post_save, sender=Module)
def module_subject_changed(*, instance: Module, **_: Any) -> None:
    """When a module moves to a different subject, update all its lessons' denormalized subject."""
    Lesson.objects.filter(module=instance).exclude(subject=instance.parent_subject).update(
        subject=instance.parent_subject,
    )
    Event.objects.filter(lesson__module=instance).exclude(subject=instance.parent_subject).update(
        subject=instance.parent_subject,
    )

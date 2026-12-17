import os

from celery import shared_task
from django.conf import settings
from django.db.models import QuerySet
from rest_framework.exceptions import ValidationError

from core.api.fs import read_json, write_json
from core.course.fs import DiskLoadingError, create_folders
from core.course.models import Module
from core.queues.fs import save_queues
from core.queues.models import Queue
from core.schedule.models import EventCategory, EventTag, Lesson, LessonRule
from core.schedule.serializers import (
    EventCategoryDiskSerializer,
    EventTagDiskSerializer,
    LessonDiskDeserializer,
    LessonDiskSerializer,
)


@shared_task
def save_lessons_task(ids: list[int]) -> None:
    save_lessons(Module.objects.filter(id__in=ids))


def save_lessons(modules: QuerySet[Module]) -> None:
    modules = modules.prefetch_related(
        "lessons",
        "lessons__rules",
        "lessons__rules__queue",
        "lessons__rules__student_groups",
    )

    for module in modules:
        serialized = LessonDiskSerializer(module.lessons.all(), many=True).data
        create_folders(module)
        write_json(serialized, os.path.join(module.local_metadata_path, "lessons.json"))


def load_lessons(module: Module) -> None:
    lessons_file = os.path.join(module.local_metadata_path, "lessons.json")
    if os.path.isfile(lessons_file):
        lessons = read_json(lessons_file)
        lessons_with_object = [{"module": module.pk, **lesson} for lesson in lessons]
        try:
            deserialized = LessonDiskDeserializer(data=lessons_with_object, many=True)
            deserialized.is_valid(raise_exception=True)
            deserialized.save()
        except ValidationError as e:
            raise DiskLoadingError(f"Invalid file {module}/lessons.json: {e.detail}") from None

    # Make sure default lesson exists
    try:
        Lesson.objects.get(module=module, name=module.name, subject=module.parent_subject)
    except Lesson.DoesNotExist:
        queue_created = False
        lesson = Lesson.objects.create(module=module, name=module.name, subject=module.parent_subject)
        queue = Queue.objects.filter(module=module).first()
        if not queue:
            queue = Queue.objects.create(module=module, name="Queue")
            queue_created = True
        LessonRule.objects.create(lesson=lesson, queue=queue)

        module_queryset = Module.objects.filter(id=module.id)
        # Save the queue if it was created
        if queue_created:
            save_queues(module_queryset)
        # Save the lesson
        save_lessons(module_queryset)


@shared_task
def save_event_categories() -> None:
    """Saves all event categories to disk"""
    event_categories = EventCategory.objects.all()
    serialized = EventCategoryDiskSerializer(event_categories, many=True).data
    write_json(serialized, os.path.join(settings.GLOBAL_FS_LOCATION, "event_categories.json"))


def load_event_categories() -> None:
    """Loads event categories from disk. Categories in the file are created or updated."""
    event_categories_file = os.path.join(settings.GLOBAL_FS_LOCATION, "event_categories.json")

    if not os.path.isfile(event_categories_file):
        return

    event_categories = read_json(event_categories_file)

    for event_category in event_categories:
        try:
            event_category_object = EventCategory.objects.get(name=event_category["name"])
        except EventCategory.DoesNotExist:
            event_category_object = None
        deserialized = EventCategoryDiskSerializer(instance=event_category_object, data=event_category)
        deserialized.is_valid(raise_exception=True)
        deserialized.save()


@shared_task
def save_event_tags() -> None:
    """Saves all event tags to disk"""
    event_tags = EventTag.objects.all()
    serialized = EventTagDiskSerializer(event_tags, many=True).data
    write_json(serialized, os.path.join(settings.GLOBAL_FS_LOCATION, "event_tags.json"))


def load_event_tags() -> None:
    """Loads event tags from disk. Tags in the file are created or updated."""
    event_tags_file = os.path.join(settings.GLOBAL_FS_LOCATION, "event_tags.json")

    if not os.path.isfile(event_tags_file):
        return

    event_tags = read_json(event_tags_file)

    for event_tag in event_tags:
        try:
            event_tag_object = EventTag.objects.get(name=event_tag["name"])
        except EventTag.DoesNotExist:
            event_tag_object = None
        deserialized = EventTagDiskSerializer(instance=event_tag_object, data=event_tag)
        deserialized.is_valid(raise_exception=True)
        deserialized.save()

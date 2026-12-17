from __future__ import annotations

import datetime
import logging
import os
import shutil
from contextlib import contextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from collections.abc import Generator

from celery import Task, shared_task
from django.conf import settings
from django.db.models import Q

from core.course.fs import DiskLoadingError, create_folders, load_metadata, save_metadata
from core.course.models import (
    CourseObject,
    CourseSyncStatus,
    Exercise,
    ExercisePatbasRule,
    ExercisePreviewTypes,
    Module,
    Program,
    Subject,
)
from core.course.serializers import ExerciseDiskSerializer, ModuleDiskSerializer, SubjectDiskSerializer
from core.course.utils import list_children, list_subdirectories
from core.fields.fs import load_fields
from core.management.fs import load_student_groups
from core.management.models import Clearance, CourseUser, Gender, Status
from core.queues.fs import load_queues, save_queues
from core.schedule.fs import load_lessons, save_lessons
from core.schedule.models import Lesson

logger = logging.getLogger(__name__)

_CourseObjectT = TypeVar("_CourseObjectT", bound=CourseObject)


@contextmanager
def course_sync_context(
    instance: _CourseObjectT,
    *,
    nested: bool,
) -> Generator[_CourseObjectT]:
    # If we are nested, we don't set sync status to normal.
    # We want our parent to do it, while handling any exceptions.
    if nested:
        yield instance

    # We only want to control our status if we are not nested - otherwise we will be rolled back and handled by parent
    else:
        # Updating query for setting status without triggering signals
        query = instance.__class__.objects.filter(id=instance.id)  # type: ignore[attr-defined]
        try:
            yield instance
        except DiskLoadingError as e:
            query.update(sync_status=CourseSyncStatus.Error, sync_message=f"{e}")
            logger.exception(f"Failed to load {instance}:")
        else:
            query.update(sync_status=CourseSyncStatus.Normal)


def load_programs() -> None:
    """
    Loads all programs from disk
    These must be initially loaded at once to allow queues in one program to reference queues in another
    """
    names = list_subdirectories(settings.CORE_FS_LOCATION)
    checkers = [
        checker
        for checker, _ in [
            CourseUser.objects.get_or_create(
                username=name,
                first_name=name,
                last_name="Checker",
                clearance=Clearance.Checker,
                gender=Gender.Female,
                status=Status.Present,
            )
            for name in names
        ]
    ]

    programs = Program.objects.bulk_create(
        [Program(name=name, checker=checker) for name, checker in zip(names, checkers, strict=True)],
    )

    # Load all student groups in advance - these might be needed for fields associated with specific student groups
    for program in programs:
        load_student_groups(program)

    for program in programs:
        # FBT003: the task is defined with only two int posonly arguments
        create_program_task(program.pk, True)  # noqa: FBT003

    Program.objects.all().update(sync_status=CourseSyncStatus.Normal)
    Subject.objects.all().update(sync_status=CourseSyncStatus.Normal)
    modules = Module.objects.all()
    load_queues(modules)
    for module in modules:
        load_lessons(module)
    modules.update(sync_status=CourseSyncStatus.Normal)
    Exercise.objects.all().update(sync_status=CourseSyncStatus.Normal)


# FBT001: we don't know how to type `celery.Task` with kwargs :(
@shared_task
def create_program_task(program_id: int, nested: bool) -> None:  # noqa: FBT001
    with course_sync_context(Program.objects.get(id=program_id), nested=nested) as program:
        load_student_groups(program)
        create_folders(program)

        for folder_name, _ in list_children(program.local_children_paths):
            symbol, name = Subject.parse_name(folder_name)
            Subject.objects.create(parent_program=program, symbol=symbol, name=name, color="")

        if not nested:
            Subject.objects.filter(parent_program=program).update(sync_status=CourseSyncStatus.Normal)
            modules = Module.objects.filter(parent_subject__parent_program=program)
            load_queues(modules)
            for module in modules:
                load_lessons(module)
            modules.update(sync_status=CourseSyncStatus.Normal)
            Exercise.objects.filter(parent_module__parent_subject__parent_program=program).update(
                sync_status=CourseSyncStatus.Normal,
            )


# FBT001: we don't know how to type `celery.Task` with kwargs :(
@shared_task
def create_subject_task(subject_id: int, nested: bool) -> None:  # noqa: FBT001
    with course_sync_context(Subject.objects.get(id=subject_id), nested=nested) as subject:
        create_folders(subject)
        load_metadata(subject, SubjectDiskSerializer)

        for folder_name, _ in list_children(subject.local_children_paths):
            order, name = Module.parse_name(folder_name)
            Module.objects.create(parent_subject=subject, order=order, name=name)

        if not nested:
            modules = Module.objects.filter(parent_subject=subject)
            load_queues(modules)
            for module in modules:
                load_lessons(module)
            modules.update(sync_status=CourseSyncStatus.Normal)
            Exercise.objects.filter(parent_module__parent_subject=subject).update(sync_status=CourseSyncStatus.Normal)


# FBT001: we don't know how to type `celery.Task` with kwargs :(
@shared_task
def create_module_task(module_id: int, nested: bool) -> None:  # noqa: FBT001
    with course_sync_context(Module.objects.get(id=module_id), nested=nested) as module:
        create_folders(module)
        load_metadata(module, ModuleDiskSerializer)

        for folder_name, type_name in list_children(module.local_children_paths):
            order, name = Exercise.parse_name(folder_name)
            Exercise.objects.create(
                autodone=False,
                parent_module=module,
                order=order,
                name=name,
                patbas=ExercisePatbasRule.Never,
                preview=ExercisePreviewTypes.Markdown,
                download=True,
                is_lecture=type_name == "lectures",
            )

        if not nested:
            load_queues(Module.objects.filter(pk=module.pk))
            load_lessons(module)
            Exercise.objects.filter(parent_module=module).update(sync_status=CourseSyncStatus.Normal)


# FBT001: we don't know how to type `celery.Task` with kwargs :(
@shared_task
def create_exercise_task(exercise_id: int, nested: bool) -> None:  # noqa: FBT001
    with course_sync_context(Exercise.objects.get(id=exercise_id), nested=nested) as exercise:
        create_folders(exercise)
        load_fields(exercise)
        load_metadata(exercise, ExerciseDiskSerializer)


@shared_task
def update_program_task(program_id: int, current_local_path: str, current_name: str) -> None:
    pass


# ARG001: all tasks have `current_name` so we keep to the structure, even though we don't need it here
@shared_task
def update_subject_task(subject_id: int, current_local_path: str, current_name: str) -> None:  # noqa: ARG001
    try:
        subject = Subject.objects.get(id=subject_id)
    except Subject.DoesNotExist:
        return
    save_metadata(subject, SubjectDiskSerializer, current_local_path)

    # If renamed, save all queues that reference this object.
    if current_local_path and current_local_path != subject.local_path:
        save_queues(
            Module.objects.filter(
                Q(queues__queue_items__exercise__parent_module__parent_subject=subject)
                | Q(queues__queue_items__nested_queue__module__parent_subject=subject),
            ),
        )


@shared_task
def update_module_task(module_id: int, current_local_path: str, current_name: str) -> None:
    try:
        module = Module.objects.get(id=module_id)
    except Module.DoesNotExist:
        return
    save_metadata(module, ModuleDiskSerializer, current_local_path)

    # If renamed or reordered, save all queues that reference this module.
    if current_local_path and current_local_path != module.local_path:
        # Specifically if renamed, update default lesson name
        if current_name and current_name != module.name:
            Lesson.objects.filter(module=module, name=current_name).update(name=module.name)

        # Update all queue files that reference a queue in this modules
        save_queues(
            Module.objects.filter(
                Q(queues__queue_items__exercise__parent_module=module)
                | Q(queues__queue_items__nested_queue__module=module),
            ),
        )

        # Update all lesson files that reference a queue in this module
        save_lessons(Module.objects.filter(lessons__rules__queue__module=module))


@shared_task
def update_exercises_by_ids_task(ids: list[int]) -> None:
    exercises = Exercise.objects.filter(id__in=ids)
    for exercise in exercises:
        update_exercise_task(exercise.id, exercise.current_local_path, exercise.current_name)


# ARG001: all tasks have `current_name` so we keep to the structure, even though we don't need it here
@shared_task
def update_exercise_task(exercise_id: int, current_local_path: str, current_name: str) -> None:  # noqa: ARG001
    try:
        exercise = Exercise.objects.get(id=exercise_id)
    except Exercise.DoesNotExist:
        return
    save_metadata(exercise, ExerciseDiskSerializer, current_local_path)

    # If renamed, save all queues that reference this exercise.
    if current_local_path and current_local_path != exercise.local_path:
        save_queues(Module.objects.filter(queues__queue_items__exercise=exercise))


@shared_task
def delete_task(local_path: str, logical_name: str) -> None:
    # TODO: figure out what the timezone here should be  # noqa: FIX002, TD002, TD003
    current_time = datetime.datetime.now().strftime("%Y%m%d%H%M%S%f")  # noqa: DTZ005

    destination = os.path.join(settings.TRASH_PATH, f"{current_time}_{logical_name}")

    logger.info(f"Moving {logical_name} to trash at {destination}")
    shutil.move(local_path, destination)


@dataclass
class CourseObjectTask:
    create: Task[[int, bool], None]
    update: Task[[int, str, str], None]


course_object_tasks = {
    Subject: CourseObjectTask(create_subject_task, update_subject_task),
    Module: CourseObjectTask(create_module_task, update_module_task),
    Exercise: CourseObjectTask(create_exercise_task, update_exercise_task),
    Program: CourseObjectTask(create_program_task, update_program_task),
}

from __future__ import annotations

import logging
import os
import shutil
from typing import TYPE_CHECKING, TypeVar

from rest_framework.exceptions import ValidationError

from core.api.fs import read_json, write_json
from core.course.models import CourseObject, Exercise, Module, Subject

if TYPE_CHECKING:
    from rest_framework.serializers import ModelSerializer

_CourseObjectT = TypeVar("_CourseObjectT", bound=CourseObject)


class DiskLoadingError(RuntimeError):
    pass


logger = logging.getLogger(__name__)


def save_metadata(
    instance: _CourseObjectT,
    serializer: type[ModelSerializer[_CourseObjectT]] | None,
    current_local_path: str,
) -> None:
    """Save course instance metadata, and move folder if name changed

    Args:
        instance (CourseObject): The course object to save
        serializer (type[ModelSerializer]): The disk serializer for the object
        current_local_path (str): the previous location of the object, to check if it moved on disk
    """

    if (
        current_local_path
        and current_local_path != instance.local_path
        and os.path.isdir(current_local_path)
        and not os.path.isdir(instance.local_path)
    ):
        logger.info(f"Moving {current_local_path} to {instance.local_path}")
        shutil.move(current_local_path, instance.local_path)

    create_folders(instance)

    if serializer:
        serialized = serializer(instance).data
        write_json(serialized, os.path.join(instance.local_metadata_path, "metadata.json"))


def load_metadata(
    instance: _CourseObjectT,
    serializer: type[ModelSerializer[_CourseObjectT]],
) -> None:
    """Loads metadata from disk

    Args:
        instance (CourseObject): The course object to load
        serializer (type[ModelSerializer]): The disk serializer for the course object
    """
    metadata_file = os.path.join(instance.local_metadata_path, "metadata.json")
    if os.path.isfile(metadata_file):
        metadata = read_json(metadata_file)
        try:
            deserialized = serializer(instance=instance, data=metadata)
            deserialized.is_valid(raise_exception=True)
            deserialized.save()
        except ValidationError as e:
            raise DiskLoadingError(f"Invalid file {metadata_file}: {e.detail}") from None
    else:
        save_metadata(instance, serializer, instance.current_local_path)


def create_folders(instance: CourseObject) -> None:
    for path in instance.local_folder_paths:
        os.makedirs(path, exist_ok=True)


def exercise_from_path(path: str) -> Exercise:
    """Finds an Exercise based on its relative path

    Args:
        path (str): The relative path

    Raises:
        DiskLoadingException: If the path is invalid or nonexistent

    Returns:
        Exercise: The matching exercise
    """
    items = path[1:].split("/")
    # PLR2004: the amount of items is immediately explained after this line, no need to extract to const
    if len(items) != 3:  # noqa: PLR2004
        raise DiskLoadingError(f"Invalid Exercise path {path}")
    subject_symbol, subject_name = Subject.parse_name(items[0])
    module_order, module_name = Module.parse_name(items[1])
    exercise_order, exercise_name = Exercise.parse_name(items[2])

    exercises = Exercise.objects.filter(
        name=exercise_name,
        order=exercise_order,
        parent_module__name=module_name,
        parent_module__order=module_order,
        parent_module__parent_subject__name=subject_name,
        parent_module__parent_subject__symbol=subject_symbol,
    )

    if not exercises:
        raise DiskLoadingError(f"Exercise not found {path}")

    return exercises[0]


def module_from_path(path: str) -> Module:
    """Finds a module based on its relative path

    Args:
        path (str): The relative path

    Raises:
        DiskLoadingException: If the path is invalid or nonexistent

    Returns:
        Module: The matching module
    """
    items = path[1:].split("/")
    # PLR2004: the amount of items is immediately explained after this line, no need to extract to const
    if len(items) != 2:  # noqa: PLR2004
        raise DiskLoadingError(f"Invalid Module path {path}")
    subject_symbol, subject_name = Subject.parse_name(items[0])
    module_order, module_name = Module.parse_name(items[1])

    modules = Module.objects.filter(
        name=module_name,
        order=module_order,
        parent_subject__name=subject_name,
        parent_subject__symbol=subject_symbol,
    )

    if not modules:
        raise DiskLoadingError(f"Module not found {path}")

    return modules[0]

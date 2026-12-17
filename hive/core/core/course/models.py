from __future__ import annotations

import ntpath
import os
import re
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower
from django_prometheus.models import ExportModelOperationsMixin

from core.api.fields import ColorField, PathField
from core.course.utils import combine, split
from core.tags.models import Tag


class CourseSyncStatus(models.TextChoices):
    Creating = "Creating"
    Deleting = "Deleting"
    Normal = "Normal"
    Error = "Error"


class ExercisePreviewTypes(models.TextChoices):
    Disabled = "Disabled"
    Markdown = "Markdown"
    PDF = "PDF"


class ExercisePatbasRule(models.TextChoices):
    Never = "Never"
    OnDone = "On Done"
    Always = "Always"
    StaffOnly = "Staff Only"


class CourseObject(models.Model):
    """
    Parent type of: Program, Subject, Module, Exercise.
    Enforces required properties, and calculates paths of disk items.
    """

    # Disk sync status & error messages
    sync_status = models.CharField(max_length=20, choices=CourseSyncStatus.choices, default=CourseSyncStatus.Creating)
    sync_message = models.TextField(default="", blank=True)

    # Initial local location - to allow moving on disk when renaming
    current_local_path = ""
    current_name = ""

    # Metadata path
    _metadata_subdirectory = ""

    # Location(s) of children
    _child_paths: list[tuple[str, str]] = []

    # Object separator (. or -)
    separator = ""
    # Object name
    name = PathField(max_length=100)

    class Meta:
        abstract = True

    def __str__(self) -> str:
        if self.parent:
            return f"{self.parent}/{self._folder_name}"
        return self._folder_name

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

    def save_current_local_path(self) -> None:
        try:
            self.current_local_path = self.__class__.objects.get(id=self.id).local_path  # type: ignore[attr-defined]
            self.current_name = self.__class__.objects.get(id=self.id).name  # type: ignore[attr-defined]
        except self.__class__.DoesNotExist:
            pass

    @classmethod
    def parse_name(cls, folder_name: str) -> tuple[str, str]:
        """Parses a folder name, to return the CourseObject symbol/order and name."""
        return split(folder_name, cls.separator) if cls.separator else ("", folder_name)

    @property
    def _folder_structure(self) -> list[str]:
        """Supported nested folders"""
        return []

    @property
    def _path_subdirectory(self) -> str:
        """Path relative to parent"""
        return ""

    @property
    def _prefix(self) -> str:
        """Object prefix"""
        return ""

    @property
    def _folder_name(self) -> str:
        """Combines the prefix (symbol/order) and separator (. or -) to create the folder name"""
        return combine(self._prefix, self.separator, self.name)

    @property
    def relative_path(self) -> str:
        """Real FS location - this is the actual (relative) path on disk."""
        if self.parent:
            return os.path.join(self.parent.relative_path, self._path_subdirectory, self._folder_name)
        return self._folder_name

    @property
    def segel_path(self) -> str:
        """The path that is accessible to staff from their computers"""
        return ntpath.join(settings.HIVE_STAFF_FS, *self.relative_path.split("/"))

    @property
    def local_path(self) -> str:
        """Adds the prefix for where course data is mounted to this server."""
        return os.path.join(settings.CORE_FS_LOCATION, self.relative_path)

    @property
    def remote_path(self) -> str:
        """Adds the prefix for where course data is mounted to NGINX."""
        return os.path.join(settings.CORE_URL_LOCATION, self.relative_path)

    @property
    def local_metadata_path(self) -> str:
        """Local absolute path to the metadata folder for this object"""
        if self._metadata_subdirectory:
            return os.path.join(self.local_path, self._metadata_subdirectory)
        return self.local_path

    @property
    def remote_metadata_path(self) -> str:
        """NGINX absolute path to the metadata folder for this object"""
        if self._metadata_subdirectory:
            return os.path.join(self.remote_path, self._metadata_subdirectory)
        return self.remote_path

    @property
    def logical_path(self) -> str:
        """Full names of parents, as a path, without Hive configurations, used for finding queue items."""
        if self.parent:
            return os.path.join(self.parent.logical_path, self._folder_name)
        return "/"

    @property
    def logical_name(self) -> str:
        """Full names of parents and the object, normalized as a valid file name."""
        return str(self).replace("/", "_")

    @property
    def local_folder_paths(self) -> list[str]:
        """List of absolute paths for supported sub-folders for this object, needed to create them on object creation"""
        return [os.path.join(self.local_path, folder) for folder in self._folder_structure]

    @property
    def local_children_paths(self) -> list[tuple[str, str]]:
        """List of absolute paths for child folders for this object, needed to list them on object creation"""
        return [(os.path.join(self.local_path, folder), name) for folder, name in self._child_paths]

    @property
    def program(self) -> Program:
        """Gets the relevant program for this object"""
        if not self.parent:
            raise NotImplementedError
        return self.parent.program

    @property
    def parent(self) -> CourseObject | None:
        """Get the direct parent of this object, must be set by children"""
        raise NotImplementedError


class Program(ExportModelOperationsMixin("program"), CourseObject):  # type: ignore[misc]
    """
    This model is set above Subject, and allows for several programs on a single system.
    This is used for Megamot, or multiple courses on the same server.
    """

    # This user will be the one showed to Hanichim as the checker of their exercises.
    checker = models.ForeignKey("management.CourseUser", on_delete=models.RESTRICT, related_name="program_checker")

    # Default class to see in the management view
    default_class = models.ForeignKey(
        "management.Class",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="program_default_class",
    )

    # Let students out automatically?
    auto_toilet = models.BooleanField(default=False)

    # Students in toilet limit
    auto_toilet_count = models.PositiveIntegerField(default=10)

    # Move students to rooms based on hostname automatically?
    auto_room = models.BooleanField(default=False)

    # Start modules automatically?
    auto_schedule = models.BooleanField(default=False)

    # Allow students to view the schedule
    hanich_schedule = models.BooleanField(default=True)

    # Allow students to view entire week?
    hanich_day_only = models.BooleanField(default=True)

    # Allow students to view all classes' events?
    hanich_classes_only = models.BooleanField(default=False)

    # Allow students to raise their hand
    hanich_raise_hand = models.BooleanField(default=False)

    # Location Configuration
    _metadata_subdirectory = settings.HIVE_PROGRAM_METADATA_SUBDIRECTORY
    _folder_structure = [settings.HIVE_PROGRAM_METADATA_SUBDIRECTORY, settings.HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY]
    _child_paths = [(settings.HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY, "subjects")]

    class Meta(CourseObject.Meta):
        constraints = [
            models.UniqueConstraint(Lower("name"), name="program_unique"),
        ]
        ordering = ["name"]

    @property
    def parent(self) -> None:
        return None

    @property
    def program(self) -> Program:
        return self


class Subject(ExportModelOperationsMixin("subject"), CourseObject):  # type: ignore[misc]
    """
    A subject is a list of modules, and the highest organizational level within a program.
    """

    name = PathField(max_length=100, unique=True)

    symbol = PathField(max_length=100)

    parent_program = models.ForeignKey(
        Program,
        blank=False,
        null=False,
        on_delete=models.CASCADE,
        related_name="child_subjects",
    )

    color = ColorField()

    segel_brief = models.TextField(default="", blank=True)

    separator = ". "

    _path_subdirectory = settings.HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY
    _metadata_subdirectory = settings.HIVE_SUBJECT_METADATA_SUBDIRECTORY
    _folder_structure = [settings.HIVE_SUBJECT_METADATA_SUBDIRECTORY, settings.HIVE_SUBJECT_MODULES_SUBDIRECTORY]
    _child_paths = [(settings.HIVE_SUBJECT_MODULES_SUBDIRECTORY, "modules")]

    class Meta(CourseObject.Meta):
        ordering = ["parent_program__name", "symbol", "name"]

    @property
    def _prefix(self) -> str:
        return self.symbol

    @property
    def parent(self) -> Program:
        return self.parent_program


class Module(ExportModelOperationsMixin("module"), CourseObject):  # type: ignore[misc]
    """
    Modules are groups of exercises, usually mapping to a specific Ain Ain.
    """

    order = PathField(max_length=100)

    parent_subject = models.ForeignKey(
        Subject,
        blank=False,
        null=False,
        on_delete=models.CASCADE,
        related_name="child_modules",
    )

    segel_brief = models.TextField(default="", blank=True)

    separator = " - "

    _path_subdirectory = settings.HIVE_SUBJECT_MODULES_SUBDIRECTORY
    _metadata_subdirectory = settings.HIVE_MODULE_METADATA_SUBDIRECTORY
    _folder_structure = [
        settings.HIVE_MODULE_METADATA_SUBDIRECTORY,
        settings.HIVE_MODULE_EXERCISES_SUBDIRECTORY,
        settings.HIVE_MODULE_LECTURES_SUBDIRECTORY,
    ]
    _child_paths = [
        (settings.HIVE_MODULE_EXERCISES_SUBDIRECTORY, "exercises"),
        (settings.HIVE_MODULE_LECTURES_SUBDIRECTORY, "lectures"),
    ]

    class Meta(CourseObject.Meta):
        constraints = [
            models.UniqueConstraint(Lower("name"), "parent_subject", name="module_unique"),
        ]
        ordering = [
            "parent_subject__parent_program__name",
            "parent_subject__symbol",
            "parent_subject__name",
            "order",
            "name",
        ]

    @property
    def _prefix(self) -> str:
        return self.order

    @property
    def parent(self) -> Subject:
        return self.parent_subject


class Exercise(ExportModelOperationsMixin("exercise"), CourseObject):  # type: ignore[misc]
    """
    Single exercise item, assignable to students
    """

    order = PathField(max_length=100)

    patbas = models.CharField(max_length=20, choices=ExercisePatbasRule.choices)

    preview = models.CharField(max_length=20, choices=ExercisePreviewTypes.choices)

    patbas_preview = models.CharField(
        max_length=20,
        choices=ExercisePreviewTypes.choices,
        default=ExercisePreviewTypes.Disabled,
    )

    patbas_download = models.BooleanField(default=True)

    style = models.CharField(max_length=100, default="", blank=True)

    download = models.BooleanField()

    autodone = models.BooleanField(default=False)

    parent_module = models.ForeignKey(
        Module,
        blank=False,
        null=False,
        on_delete=models.CASCADE,
        related_name="child_exercises",
    )

    is_lecture = models.BooleanField(default=False)

    tags = models.ManyToManyField(Tag)

    on_creation_data = models.JSONField(default=dict)

    expected_duration = models.DurationField(null=True)

    segel_brief = models.TextField(default="", blank=True)

    autocheck_tag = models.CharField(
        max_length=20,
        default="",
        blank=True,
        validators=[
            RegexValidator(
                regex=r"((^_)|(_$)|([^a-z_]|(.*__.*)+))",
                message="Docker tag may only contain lowercase letters and single underscores between them",
                inverse_match=True,
            ),
        ],
    )

    ai_autocheck = models.JSONField(default=dict, blank=True)

    separator = " - "

    _metadata_subdirectory = settings.HIVE_EXERCISE_FILES_SUBDIRECTORY

    class Meta(CourseObject.Meta):
        constraints = [
            models.UniqueConstraint(Lower("name"), Lower("order"), "parent_module", name="exercise_unique"),
        ]
        ordering = [
            "parent_module__parent_subject__parent_program__name",
            "parent_module__parent_subject__symbol",
            "parent_module__parent_subject__name",
            "parent_module__order",
            "parent_module__name",
            "order",
            "-is_lecture",
            "name",
        ]

    @property
    def _folder_structure(self) -> list[str]:
        folder_structure = [
            settings.HIVE_EXERCISE_FILES_SUBDIRECTORY,
        ]
        if self.preview == ExercisePreviewTypes.Markdown:
            folder_structure += [
                settings.HIVE_EXERCISE_MD_FOLDER_PATH,
                os.path.join(settings.HIVE_EXERCISE_MD_FOLDER_PATH, settings.HIVE_EXERCISE_MD_MEDIA_PATH),
            ]
        if self.download:
            folder_structure += [
                settings.HIVE_EXERCISE_HANICH_PATH,
            ]
        if not self.is_lecture:
            if self.patbas_preview == ExercisePreviewTypes.Markdown:
                folder_structure += [
                    settings.HIVE_EXERCISE_PATBAS_MD_FOLDER_PATH,
                    os.path.join(settings.HIVE_EXERCISE_PATBAS_MD_FOLDER_PATH, settings.HIVE_EXERCISE_MD_MEDIA_PATH),
                ]
            if self.patbas_download:
                folder_structure += [
                    settings.HIVE_EXERCISE_PATBAS_PATH,
                ]
        return folder_structure

    @property
    def _path_subdirectory(self) -> str:
        return (
            settings.HIVE_MODULE_LECTURES_SUBDIRECTORY
            if self.is_lecture
            else settings.HIVE_MODULE_EXERCISES_SUBDIRECTORY
        )

    @property
    def _prefix(self) -> str:
        return self.order

    @property
    def parent(self) -> Module:
        return self.parent_module

    def get_sanitized_preview(self) -> str:
        """When students want the preview of a lecture, we don't want them to see presenter notes

        Returns:
            str: Content of a lecture preview
        """
        with open(
            os.path.join(
                self.local_metadata_path,
                settings.HIVE_EXERCISE_MD_FOLDER_PATH,
                settings.HIVE_EXERCISE_MD_FILE_PATH,
            ),
        ) as f:
            content = f.read()
        pattern = re.compile(r"Note:\n.*?(?=\n---|$)", re.DOTALL)
        return re.sub(pattern, "", content)

    def cached_sanitized_preview(self) -> str:
        """Cache lecture preview content, to minimize disk reads and regex-ing

        Returns:
            str:  Content of a lecture preview
        """
        return str(cache.get_or_set(f"preview_{self.id}", self.get_sanitized_preview, 60))

import os
import re
from typing import Any

from django.conf import settings
from django.core.validators import RegexValidator
from django.db.models import Q
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.serializers import CharField, ModelSerializer

from core.api.fields import COLOR_REGEX
from core.api.serializers import ClearanceSerializer, create_get_attr
from core.course.models import Exercise, Module, Program, Subject
from core.schedule.models import Lesson
from core.tags.models import Tag
from core.utils.creatable_slug_related_field import CreatableSlugRelatedField


def validate_ai_autocheck_config(value: object) -> dict[str, bool]:
    """Validate the small, intentionally closed exercise-level AI contract."""
    if not isinstance(value, dict):
        raise ValidationError("ai_autocheck must be an object")
    unknown = set(value) - {"default_review", "enabled", "student_visible"}
    if unknown:
        raise ValidationError(f"Unknown ai_autocheck option(s): {', '.join(sorted(unknown))}")
    for name, option in value.items():
        if not isinstance(option, bool):
            raise ValidationError(f"ai_autocheck.{name} must be a boolean")
    return value


class ProgramHanich(ModelSerializer[Program]):
    class Meta:
        model = Program
        fields = ["id", "name"]


class ProgramChecker(ProgramHanich):
    class Meta(ProgramHanich.Meta):
        fields = [*ProgramHanich.Meta.fields, "checker"]


class ProgramSegel(ProgramChecker):
    class Meta(ProgramChecker.Meta):
        fields = [
            *ProgramChecker.Meta.fields,
            "default_class",
            "auto_toilet",
            "hanich_raise_hand",
            "auto_schedule",
            "auto_room",
        ]
        read_only_fields = [
            *ProgramChecker.Meta.fields,
            "hanich_day_only",
            "auto_toilet_count",
            "hanich_classes_only",
            "name",
        ]


class ProgramAdmin(ProgramSegel):
    class Meta(ProgramSegel.Meta):
        fields = [
            *ProgramSegel.Meta.fields,
            "hanich_day_only",
            "auto_toilet_count",
            "hanich_classes_only",
            "hanich_schedule",
            "sync_status",
            "sync_message",
        ]
        read_only_fields = ["sync_status", "sync_message"]

    def validate_name(self, value: str) -> str:
        if value[0] == "/":
            raise ValidationError(
                "Name should be relative to the configuration variable HIVE_COURSE_DIRS_PATH, and not start with a /",
            )
        if self.instance is not None:
            path = os.path.join(settings.CORE_FS_LOCATION, value)
            if not os.path.isdir(path):
                raise ValidationError(f"No such directory {value}")
        return value


ProgramSerializer = ClearanceSerializer(
    "ProgramSerializer",
    hanich=ProgramHanich,
    checker=ProgramChecker,
    segel=ProgramSegel,
    admin=ProgramAdmin,
)


class SubjectHanich(ModelSerializer[Subject]):
    class Meta:
        model = Subject
        fields = ["id", "symbol", "parent_program", "color"]


class SubjectChecker(SubjectHanich):
    parent_program_name = serializers.SlugRelatedField(slug_field="name", read_only=True, source="parent_program")  # type: ignore[var-annotated]

    class Meta(SubjectHanich.Meta):
        fields = [*SubjectHanich.Meta.fields, "name", "parent_program_name"]


class SubjectSegel(SubjectChecker):
    class Meta(SubjectChecker.Meta):
        fields = [*SubjectChecker.Meta.fields, "sync_status", "sync_message", "segel_path", "segel_brief"]
        read_only_fields = ["sync_status", "sync_message", "segel_path"]


class SubjectAmin(SubjectSegel):
    # Admin is allowed to do anything
    def validate_parent_program(self, value: Program) -> Program:
        return value


SubjectSerializer = ClearanceSerializer(
    "SubjectSerializer",
    hanich=SubjectHanich,
    checker=SubjectChecker,
    segel=SubjectSegel,
    admin=SubjectAmin,
)


class ModuleHanich(ModelSerializer[Module]):
    class Meta:
        model = Module
        fields = ["id", "name", "parent_subject"]


class ModuleChecker(ModuleHanich):
    class Meta(ModuleHanich.Meta):
        fields = [*ModuleHanich.Meta.fields, "order"]


class ModuleSegel(ModuleChecker):
    parent_program_name = serializers.SlugRelatedField(
        read_only=True, source="parent_subject.parent_program", slug_field="name"
    )  # type: ignore[var-annotated]
    parent_subject_name = serializers.SlugRelatedField(read_only=True, source="parent_subject", slug_field="name")  # type: ignore[var-annotated]
    parent_subject_symbol = serializers.SlugRelatedField(read_only=True, source="parent_subject", slug_field="symbol")  # type: ignore[var-annotated]

    class Meta(ModuleChecker.Meta):
        fields = [
            *ModuleChecker.Meta.fields,
            "sync_status",
            "sync_message",
            "parent_program_name",
            "parent_subject_name",
            "parent_subject_symbol",
            "segel_path",
            "segel_brief",
        ]
        read_only_fields = [
            "sync_status",
            "sync_message",
            "parent_program_name",
            "parent_subject_name",
            "parent_subject_symbol",
            "segel_path",
        ]

    # Name and order must be unique
    def validate(self, attrs: Any) -> Any:
        get_attr = create_get_attr(self.instance, attrs)

        if Lesson.objects.filter(
            Q(subject=get_attr("parent_subject")) & ~Q(module=get_attr("id")) & Q(name__iexact=get_attr("name")),
        ).exists():
            raise ValidationError("A lesson with the same name as this module already exists")

        if (
            Module.objects.filter(
                parent_subject=get_attr("parent_subject"),
                name__iexact=get_attr("name"),
            )
            .exclude(id=get_attr("id"))
            .exists()
        ):
            raise ValidationError("Name must be unique")

        return attrs


ModuleSerializer = ClearanceSerializer(
    "ModuleSerializer",
    hanich=ModuleHanich,
    checker=ModuleChecker,
    segel=ModuleSegel,
)


class ExerciseHanich(ModelSerializer[Exercise]):
    parent_subject = serializers.PrimaryKeyRelatedField(read_only=True, source="parent_module.parent_subject")  # type: ignore[var-annotated]
    parent_module_name = serializers.SlugRelatedField(read_only=True, source="parent_module", slug_field="name")  # type: ignore[var-annotated]
    parent_subject_symbol = serializers.SlugRelatedField(
        read_only=True, source="parent_module.parent_subject", slug_field="symbol"
    )  # type: ignore[var-annotated]
    parent_subject_color = serializers.SlugRelatedField(
        read_only=True, source="parent_module.parent_subject", slug_field="color"
    )  # type: ignore[var-annotated]

    class Meta:
        model = Exercise
        fields = [
            "id",
            "name",
            "parent_module",
            "parent_subject",
            "parent_module_name",
            "parent_subject_symbol",
            "parent_subject_color",
            "download",
            "preview",
            "patbas_preview",
            "patbas_download",
            "is_lecture",
            "style",
        ]


class ExerciseChecker(ExerciseHanich):
    parent_subject_name = serializers.SlugRelatedField(
        read_only=True, source="parent_module.parent_subject", slug_field="name"
    )  # type: ignore[var-annotated]
    parent_module_order = serializers.SlugRelatedField(read_only=True, source="parent_module", slug_field="order")  # type: ignore[var-annotated]
    tags = serializers.SlugRelatedField(many=True, slug_field="name", queryset=Tag.objects.all())

    class Meta(ExerciseHanich.Meta):
        fields = [*ExerciseHanich.Meta.fields, "parent_subject_name", "parent_module_order", "order", "tags", "patbas"]


class ExerciseSegel(ExerciseChecker):
    class Meta(ExerciseChecker.Meta):
        fields = [
            *ExerciseChecker.Meta.fields,
            "on_creation_data",
            "autocheck_tag",
            "ai_autocheck",
            "autodone",
            "expected_duration",
            "sync_status",
            "sync_message",
            "segel_path",
            "segel_brief",
        ]
        read_only_fields = ["sync_status", "sync_message", "segel_path"]

    def validate_ai_autocheck(self, value: object) -> dict[str, bool]:
        return validate_ai_autocheck_config(value)

    # Name and order must be unique
    def validate(self, attrs: Any) -> Any:
        get_attr = create_get_attr(self.instance, attrs)
        if self.instance and (
            "is_lecture" in attrs
            and hasattr(self.instance, "is_lecture")
            and attrs["is_lecture"] != self.instance.is_lecture
        ):
            raise ValidationError("Lectures cannot be changed into exercises, and vice versa.")

        if (
            Exercise.objects.filter(
                parent_module=get_attr("parent_module"),
                name__iexact=get_attr("name"),
                order__iexact=get_attr("order"),
            )
            .exclude(id=get_attr("id"))
            .exists()
        ):
            raise ValidationError("Name and order must be path unique")
        return attrs


ExerciseSerializer = ClearanceSerializer(
    "ExerciseSerializer",
    hanich=ExerciseHanich,
    checker=ExerciseChecker,
    segel=ExerciseSegel,
)


class SubjectDiskSerializer(ModelSerializer[Subject]):
    color = CharField(max_length=15, default="#b0b0b0")

    class Meta:
        model = Subject
        fields = ["color", "segel_brief"]

    def validate_color(self, value: str) -> str:
        if not re.compile(COLOR_REGEX).match(value):
            return "#b0b0b0"
        return value


class ModuleDiskSerializer(ModelSerializer[Module]):
    class Meta:
        model = Module
        fields = ["segel_brief"]


class ExerciseDiskSerializer(ModelSerializer[Exercise]):
    tags = CreatableSlugRelatedField(many=True, slug_field="name", queryset=Tag.objects.all())
    autocheck_tag = CharField(
        max_length=20,
        default="",
        allow_null=True,
        allow_blank=True,
        validators=[
            RegexValidator(
                regex=r"((^_)|(_$)|([^a-z_]|(.*__.*)+))",
                message="Docker tag may only contain lowercase letters and single underscores between them",
                inverse_match=True,
            ),
        ],
    )

    class Meta:
        model = Exercise
        fields = [
            "patbas",
            "preview",
            "download",
            "autodone",
            "tags",
            "on_creation_data",
            "expected_duration",
            "autocheck_tag",
            "ai_autocheck",
            "patbas_preview",
            "segel_brief",
        ]

    def validate_autocheck_tag(self, value: str | None) -> str:
        return value or ""

    def validate_ai_autocheck(self, value: object) -> dict[str, bool]:
        return validate_ai_autocheck_config(value)

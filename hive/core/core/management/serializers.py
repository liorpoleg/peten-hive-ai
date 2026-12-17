from typing import Any

from django.conf import settings
from django.forms import ChoiceField
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.fields import SerializerMethodField
from rest_framework.serializers import (
    CharField,
    ModelSerializer,
    PrimaryKeyRelatedField,
    Serializer,
    SlugRelatedField,
)

from core.api.fields import Base64FileField
from core.api.serializers import ClearanceSerializer, create_get_attr
from core.assignments.models import Assignment
from core.assignments.serializers import AssignmentOptionHanich
from core.management.models import (
    Class,
    ClassType,
    Clearance,
    CourseUser,
    Gender,
    Seating,
    Status,
)
from core.queues.models import Queue
from core.schedule.models import Lesson


class SetQueueSerializer(Serializer[Queue]):
    queue = PrimaryKeyRelatedField(queryset=Queue.objects.all(), allow_null=True)


class SetLessonSerializer(Serializer[Lesson]):
    lesson = PrimaryKeyRelatedField(queryset=Lesson.objects.all(), allow_null=True)


class SeatingHanich(ModelSerializer[Seating]):
    class Meta:
        model = Seating
        fields: list[str] = []


class SeatingSegel(SeatingHanich):
    class Meta(SeatingHanich.Meta):
        fields = ["id", "hostname", "hanich", "classroom", "x", "y"]
        read_only_fields = ["id"]
        extra_kwargs = {"x": {"required": True}, "y": {"required": True}}

    def validate(self, attrs: Any) -> Any:
        get_attr = create_get_attr(self.instance, attrs)
        hostname = get_attr("hostname")
        classroom = get_attr("classroom")
        if classroom.type == ClassType.StudentGroup and hostname:
            raise ValidationError("Student Group seat must not have hostname")

        return attrs


SeatingSerializer = ClearanceSerializer("SeatingSerializer", hanich=SeatingHanich, segel=SeatingSegel)


class ClassHanich(ModelSerializer[Class]):
    class Meta:
        model = Class
        fields = ["id", "name"]


class ClassSegel(ClassHanich):
    users = PrimaryKeyRelatedField(many=True, queryset=CourseUser.objects.filter(clearance=Clearance.Hanich))
    program__name = SlugRelatedField(slug_field="name", source="program", read_only=True)  # type: ignore[var-annotated]
    display_name = SerializerMethodField(read_only=True)
    classes = PrimaryKeyRelatedField(many=True, queryset=Class.objects.all(), write_only=True, required=False)

    class Meta(ClassHanich.Meta):
        fields = [
            *ClassHanich.Meta.fields,
            "display_name",
            "program",
            "users",
            "email",
            "type",
            "program__name",
            "classes",
            "description",
        ]

    def get_display_name(self, obj: Class) -> str:
        return f"{obj.program.name} / {obj.type} / {obj.name}{f' - {obj.description}' if obj.description else ''}"

    def validate(self, attrs: Any) -> Any:
        if self.instance and "type" in attrs and hasattr(self.instance, "type") and attrs["type"] != self.instance.type:
            raise ValidationError("Class Type may not be changed")

        return attrs

    def update(self, instance: Class, validated_data: Any) -> Class:
        classes = validated_data.pop("classes", [])
        users = validated_data["users"] if "users" in validated_data else list(instance.users.all())
        validated_data["users"] = list(set(users + list(CourseUser.objects.filter(classes__in=classes))))
        return super().update(instance, validated_data)

    def create(self, validated_data: Any) -> Class:
        classes = validated_data.pop("classes", [])
        validated_data["users"] = list(
            set(validated_data["users"] + list(CourseUser.objects.filter(classes__in=classes))),
        )
        return super().create(validated_data)


class ClassDiskSerializer(ClassHanich):
    class Meta(ClassHanich.Meta):
        fields = ["name", "program", "type", "description"]
        extra_kwargs = {
            "program": {"write_only": True},
            "type": {"write_only": True},
            "description": {"required": False, "default": ""},
        }


ClassSerializer = ClearanceSerializer("ClassSerializer", hanich=ClassHanich, segel=ClassSegel)


class RegisterCourseUserSerializer(ModelSerializer[CourseUser]):
    secret = CharField(max_length=256, write_only=True)
    first_name = CharField(max_length=150, required=True)
    last_name = CharField(max_length=150, required=True)

    class Meta:
        model = CourseUser
        fields = ["first_name", "last_name", "username", "gender", "password", "secret"]

    def to_internal_value(self, data: Any) -> Any:
        if (
            settings.HIVE_REGISTRATION_SECRET
            and settings.HIVE_ENABLE_REGISTRATION
            and "secret" in data
            and data["secret"] != settings.HIVE_REGISTRATION_SECRET
        ):
            raise ValidationError({"secret": "Incorrect secret specified"})
        return super().to_internal_value(data)

    def create(self, validated_data: Any) -> CourseUser:
        if not settings.HIVE_REGISTRATION_SECRET or not settings.HIVE_ENABLE_REGISTRATION:
            raise ValidationError("Registration of new users is disabled")
        validated_data.pop("secret")
        validated_data["clearance"] = Clearance.Checker
        validated_data["status"] = Status.Present
        return CourseUser.objects.create_user(**validated_data)


class CourseUserHanich(ModelSerializer[CourseUser]):
    avatar = Base64FileField(write_only=True, required=False, allow_null=True, allow_empty_file=True)
    display_name = SerializerMethodField(read_only=True)
    clearance = SerializerMethodField(read_only=True)
    avatar_filename = SerializerMethodField(read_only=True)
    gender = SerializerMethodField(read_only=True)

    class Meta:
        model = CourseUser
        fields = ["id", "display_name", "clearance", "avatar", "avatar_filename", "gender"]

    def get_display_name(self, obj: CourseUser) -> str:
        return obj.display_name(self.context["request"].user)

    def get_clearance(self, obj: CourseUser) -> Clearance:
        return Clearance.Hanich if obj.clearance == Clearance.Hanich else Clearance.Segel

    def get_avatar_filename(self, obj: CourseUser) -> str:
        if obj.clearance == Clearance.Hanich:
            return ""
        return obj.avatar_filename

    def get_gender(self, obj: CourseUser) -> str:
        if self.context and self.context["request"].user.pk == obj.pk:
            return obj.gender
        return ""


class MeSerializer(CourseUserHanich):
    display_name = SerializerMethodField(read_only=True)
    current_assignment__exercise_name = SlugRelatedField(
        slug_field="name", source="current_assignment.exercise", read_only=True
    )  # type: ignore[var-annotated]
    current_assignment__exercise_id = SlugRelatedField(
        slug_field="id", source="current_assignment.exercise", read_only=True
    )  # type: ignore[var-annotated]
    current_assignment__module_id = SlugRelatedField(
        slug_field="id", source="current_assignment.exercise.parent_module", read_only=True
    )  # type: ignore[var-annotated]
    current_assignment__subject_id = SlugRelatedField(
        slug_field="parent_subject_id", source="current_assignment.exercise.parent_module", read_only=True
    )  # type: ignore[var-annotated]
    current_password = CharField(write_only=True, max_length=128, min_length=1)
    program__name = SlugRelatedField(slug_field="name", source="program", read_only=True)  # type: ignore[var-annotated]
    only_today = SerializerMethodField(read_only=True)
    hanich_raise_hand = SlugRelatedField(slug_field="hanich_raise_hand", source="program", read_only=True)  # type: ignore[var-annotated]
    schedule_enabled = SlugRelatedField(slug_field="hanich_schedule", source="program", read_only=True)  # type: ignore[var-annotated]
    current_assignment_options = AssignmentOptionHanich(many=True, read_only=True)

    class Meta(CourseUserHanich.Meta):
        fields = [
            "id",
            "only_today",
            "display_name",
            "number",
            "program",
            "clearance",
            "status",
            "current_assignment",
            "current_assignment_options",
            "confirmed",
            "current_assignment__exercise_name",
            "current_assignment__exercise_id",
            "current_assignment__module_id",
            "current_assignment__subject_id",
            "password",
            "current_password",
            "username",
            "program__name",
            "schedule_enabled",
            "hanich_raise_hand",
            "teacher",
            "hostname",
        ]
        read_only_fields = [
            "id",
            "display_name",
            "only_today",
            "number",
            "program",
            "clearance",
            "username",
            "teacher",
            "current_assignment_options",
        ]
        extra_kwargs = {
            "password": {"write_only": True, "required": False},
            "current_password": {"write_only": True, "required": False},
            "hostname": {"write_only": True, "required": False},
        }

    def validate_current_assignment(self, value: Assignment) -> Assignment:
        user = self.context["request"].user
        options = user.current_assignment_options.all()
        # PLR2004: this doesn't need a const, it's simple
        if len(options) < 2:  # noqa: PLR2004
            raise PermissionDenied("You cannot choose your assignment")
        if value not in options:
            raise ValidationError("This is not one of your current assignment choices")
        return value

    def validate_status(self, value: Status) -> Status:
        user = self.context["request"].user
        if value not in [
            Status.RaisedHand,
            Status.ToiletRequest,
            Status.Present,
        ] or (value == Status.RaisedHand and not user.program.hanich_raise_hand):
            raise ValidationError(
                "Hanichim are only allowed to set their status to present, raised hand or toilet request.",
            )
        return value

    def get_display_name(self, obj: CourseUser) -> str:
        return f"{obj.first_name} {obj.last_name}"

    def get_clearance(self, obj: CourseUser) -> Clearance:
        return obj.clearance

    def validate_password(self, value: str) -> str:
        if not settings.HIVE_ENABLE_PW_CHANGE:
            raise ValidationError("You may not change your password")
        return value

    def validate_current_password(self, value: str) -> str:
        if not settings.HIVE_ENABLE_PW_CHANGE:
            raise ValidationError("You may not change your password")
        if not self.context["request"].user.check_password(value):
            raise ValidationError("Incorrect current password")
        return value

    def validate(self, attrs: Any) -> Any:
        if "password" in attrs and "current_password" not in attrs:
            raise ValidationError("Current password must be specified to change password")
        return super().validate(attrs)

    def update(self, instance: CourseUser, validated_data: Any) -> CourseUser:
        validated_data.pop("current_password", None)
        password = validated_data.pop("password", None)
        if password:
            instance.set_password(password)

        return super().update(instance, validated_data)

    def get_only_today(self, obj: CourseUser) -> bool:
        return obj.program is not None and obj.program.hanich_day_only


class CourseUserChecker(CourseUserHanich):
    classes = PrimaryKeyRelatedField(many=True, queryset=Class.objects.all(), required=False)
    gender = ChoiceField(choices=Gender.choices)  # type: ignore[assignment]

    class Meta(CourseUserHanich.Meta):
        fields = [
            *CourseUserHanich.Meta.fields,
            "number",
            "program",
            "checkers_brief",
            "current_assignment",
            "current_assignment_options",
            "mentor",
            "classes",
            "mentees",
        ]

    def get_clearance(self, obj: CourseUser) -> Clearance:
        return obj.clearance


class CourseUserSegel(CourseUserChecker):
    # ignoring type here because this is what allows us to make avatar_filename writable only to Segel
    avatar_filename = CharField(required=False, allow_blank=True)  # type: ignore[assignment]

    class Meta(CourseUserChecker.Meta):
        fields = [
            *CourseUserChecker.Meta.fields,
            "username",
            "first_name",
            "last_name",
            "status",
            "status_date",
            "queue",
            "disable_queue",
            "user_queue",
            "disable_user_queue",
            "override_queue",
            "confirmed",
            "teacher",
            "hostname",
        ]
        read_only_fields = ["status_date", "clearance", "current_assignment", "current_assignment_options"]

    def validate(self, attrs: Any) -> Any:
        get_attr = create_get_attr(self.instance, attrs)
        if get_attr("clearance") != Clearance.Hanich:
            raise PermissionDenied("You are not allowed to edit non-hanich users")
        return attrs


class CourseUserAdmin(CourseUserSegel):
    clearance = ChoiceField(choices=Clearance)  # type: ignore[assignment]

    class Meta(CourseUserSegel.Meta):
        fields = [*CourseUserSegel.Meta.fields, "password"]
        read_only_fields = ["status_date", "current_assignment", "current_assignment_options"]
        extra_kwargs = {"password": {"write_only": True, "required": False}}

    def create(self, validated_data: Any) -> CourseUser:
        classes = validated_data.pop("classes", [])
        mentees = validated_data.pop("mentees", [])
        mentees = validated_data.pop("mentees", [])

        if "password" not in validated_data:
            raise ValidationError("Password is required for creation")
        user = CourseUser.objects.create_user(**validated_data)
        user.mentees.set(mentees)
        user.classes.set(classes)
        return user

    def update(self, instance: CourseUser, validated_data: Any) -> CourseUser:
        password = validated_data.pop("password", None)
        if password:
            instance.set_password(password)

        return super().update(instance, validated_data)

    def validate(self, attrs: Any) -> Any:
        return attrs


CourseUserSerializer = ClearanceSerializer(
    "CourseUserSerializer",
    hanich=CourseUserHanich,
    checker=CourseUserChecker,
    segel=CourseUserSegel,
    admin=CourseUserAdmin,
)

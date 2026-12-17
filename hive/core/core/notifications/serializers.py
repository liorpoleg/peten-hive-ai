from typing import Any

from rest_framework.serializers import (
    ModelSerializer,
    SerializerMethodField,
    ValidationError,
)

from core.api.serializers import ClearanceSerializer, create_get_attr
from core.help.models import HelpType
from core.notifications.models import Notification


class NotificationNested(ModelSerializer[Notification]):
    class Meta:
        model = Notification
        fields = [
            "id",
            "from_user",
            "comment",
        ]


class NotificationHanich(ModelSerializer[Notification]):
    exercise_name = SerializerMethodField()
    exercise = SerializerMethodField()
    module = SerializerMethodField()
    subject = SerializerMethodField()
    program = SerializerMethodField()
    help_type = SerializerMethodField()
    help_title = SerializerMethodField()
    from_user_name = SerializerMethodField()

    class Meta:
        model = Notification
        fields = [
            "id",
            "help",
            "assignment",
            "response_type",
            "exercise",
            "exercise_name",
            "module",
            "subject",
            "program",
            "help_type",
            "help_title",
            "comment",
            "from_user",
            "from_user_name",
            "was_read",
        ]
        read_only_fields = fields

    def get_help_type(self, obj: Notification) -> HelpType | None:
        return None if not obj.help else obj.help.help_type  # type: ignore[return-value]

    def get_help_title(self, obj: Notification) -> str | None:
        return None if not obj.help else obj.help.title

    def get_exercise_name(self, obj: Notification) -> str | None:
        if obj.assignment:
            return obj.assignment.exercise.name
        if obj.help and obj.help.for_exercise:
            return obj.help.for_exercise.name
        return None

    def get_exercise(self, obj: Notification) -> int | None:
        return None if not obj.assignment else obj.assignment.exercise.id

    def get_module(self, obj: Notification) -> int | None:
        return None if not obj.assignment else obj.assignment.exercise.parent_module.id

    def get_subject(self, obj: Notification) -> int | None:
        return None if not obj.assignment else obj.assignment.exercise.parent_module.parent_subject.id

    def get_program(self, obj: Notification) -> int | None:
        return None if not obj.assignment else obj.assignment.exercise.parent_module.parent_subject.parent_program.id

    def get_from_user_name(self, obj: Notification) -> str:
        if not obj.from_user:
            return ""
        return obj.from_user.display_name(self.context["request"].user)


class NotificationChecker(NotificationHanich):
    for_user = SerializerMethodField()
    for_user_name = SerializerMethodField()

    class Meta(NotificationHanich.Meta):
        fields = [*NotificationHanich.Meta.fields, "time", "user", "for_user", "for_user_name"]
        read_only_fields = [
            field for field in fields if field not in ["help", "assignment", "comment", "user", "was_read"]
        ]
        extra_kwargs = {
            "user": {"write_only": True, "required": True},
        }

    def get_for_user(self, obj: Notification) -> int:
        return obj.help.user.id if obj.help else obj.assignment.user.id  # type: ignore[union-attr]

    def get_for_user_name(self, obj: Notification) -> str:
        user = obj.help.user if obj.help else obj.assignment.user  # type: ignore[union-attr]
        return user.display_name(self.context["request"].user)

    def validate(self, attrs: dict[str, Any]) -> Any:
        get_attr = create_get_attr(self.instance, attrs)

        notification_help = get_attr("help")
        notification_assignment = get_attr("assignment")

        if not notification_help and not notification_assignment:
            raise ValidationError("Help or assignment must be specified")

        if notification_help and notification_assignment:
            raise ValidationError("Either help or assignment must be specified, not both")

        return super().validate(attrs)

    def update(self, instance: Notification, validated_data: Any) -> Notification:
        validated_data.pop("assignment", None)
        validated_data.pop("help", None)
        validated_data.pop("user", None)
        validated_data.pop("comment", None)

        return super().update(instance, validated_data)


NotificationSerializer = ClearanceSerializer(
    "NotificationSerializer",
    hanich=NotificationHanich,
    checker=NotificationChecker,
)

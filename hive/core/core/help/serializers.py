from typing import Any

from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.serializers import ModelSerializer

from core.api.serializers import ClearanceSerializer, create_get_attr
from core.assignments.models import Assignment
from core.course.models import Exercise
from core.course.serializers import ExerciseSerializer
from core.help.models import (
    Help,
    HelpResponse,
    HelpResponseType,
    HelpType,
    HelpVisibility,
)
from core.management.models import Clearance
from core.messages.serializers import (
    ResponseChecker,
    ResponseHanich,
    ThreadChecker,
    ThreadHanich,
)
from core.notifications.serializers import NotificationNested


class HelpResponseHanich(ResponseHanich[HelpResponse, Help]):
    class Meta(ResponseHanich.Meta):
        model = HelpResponse
        fields = [*ResponseHanich.Meta.fields, "response_type"]

    def validate(self, attrs: dict[str, Any]) -> Any:
        get_attr = create_get_attr(self.instance, attrs)
        request = self.context["request"]

        thread: Help = get_attr("thread")
        response_type: HelpResponseType = get_attr("response_type")

        if thread.user != request.user:
            raise PermissionDenied("You may only reply to your own help")

        if thread and thread.help_type == HelpType.Chat and response_type != HelpResponseType.Comment:
            raise serializers.ValidationError("You may only comment on staff chats")
        return attrs


class HelpResponseChecker(ResponseChecker[HelpResponse, Help]):
    class Meta(ResponseChecker.Meta):
        model = HelpResponse
        fields = [*ResponseChecker.Meta.fields, "response_type"]

    def validate_thread(self, value: Help) -> Help:
        if value.help_type != HelpType.Exercise and not (
            value.help_type == HelpType.Chat and value.visibility == HelpVisibility.AllStaffAndCheckers
        ):
            raise PermissionDenied("You are not allowed to respond to non-assignment threads")

        return value


class HelpResponseSegel(HelpResponseChecker):
    # Segel allowed to access non-exercise helps
    def validate_thread(self, value: Help) -> Help:
        request = self.context["request"]
        if (
            value.help_type == HelpType.Chat
            and value.visibility == HelpVisibility.AuthorOnly
            and value.author != request.user
        ):
            raise PermissionDenied("You are not allowed to respond to this author-only chat")

        return value


class TopHelpResponseChecker(ModelSerializer[HelpResponse]):
    class Meta:
        model = HelpResponse
        fields = ["contents"]


class HelpResponseBulk(HelpResponseSegel):
    class Meta(HelpResponseSegel.Meta):
        fields = [field for field in HelpResponseSegel.Meta.fields if field != "thread"]


HelpResponseSerializer = ClearanceSerializer(
    "HelpResponseSerializer",
    hanich=HelpResponseHanich,
    checker=HelpResponseChecker,
    segel=HelpResponseSegel,
)


class HelpResponseHanichNested(HelpResponseHanich):
    class Meta(HelpResponseHanich.Meta):
        fields = [field for field in HelpResponseHanich.Meta.fields if field != "thread"]


class HelpResponseCheckerNested(HelpResponseChecker):
    class Meta(HelpResponseChecker.Meta):
        fields = [field for field in HelpResponseChecker.Meta.fields if field != "thread"]


class HelpResponseSegelNested(HelpResponseSegel):
    class Meta(HelpResponseSegel.Meta):
        fields = [field for field in HelpResponseSegel.Meta.fields if field != "thread"]


class HelpHanich(ThreadHanich[Help]):
    for_exercise = ExerciseSerializer.Hanich(read_only=True, allow_null=True)
    exercise_id = serializers.PrimaryKeyRelatedField(
        write_only=True,
        source="for_exercise",
        queryset=Exercise.objects.all(),
        allow_null=True,
    )
    responses = HelpResponseHanichNested(many=True, read_only=True)

    class Meta(ThreadHanich.Meta):
        model = Help
        fields = [
            *ThreadHanich.Meta.fields,
            "title",
            "help_type",
            "help_status",
            "exercise_id",
            "for_exercise",
            "responses",
        ]
        read_only_fields = [*ThreadHanich.Meta.read_only_fields, "help_status"]

    # Everyone is only allowed to create helps for assignments they have they have permission for.
    def validate_exercise_id(self, value: Exercise | None) -> Exercise | None:
        if not value:
            return value
        request = self.context["request"]
        if not Assignment.objects.filter(user=request.user, exercise=value).exists():
            raise serializers.ValidationError("You are not allowed to add helps to exercises not assigned to you")
        return value

    def validate_help_type(self, value: HelpType) -> HelpType:
        if value == HelpType.Chat:
            raise serializers.ValidationError("You are not allowed to create staff chats")
        return value


class HelpChecker(ThreadChecker[Help]):
    for_exercise = ExerciseSerializer.Checker(read_only=True, required=False)
    exercise_id = serializers.PrimaryKeyRelatedField(
        write_only=True,
        source="for_exercise",
        queryset=Exercise.objects.all(),
        allow_null=True,
    )
    responses = HelpResponseCheckerNested(many=True, read_only=True)
    notifications = NotificationNested(many=True, read_only=True)

    class Meta(ThreadChecker.Meta):
        model = Help
        fields = [
            *ThreadChecker.Meta.fields,
            "title",
            "help_type",
            "help_status",
            "for_exercise",
            "exercise_id",
            "responses",
            "notifications",
        ]
        read_only_fields = [
            *ThreadChecker.Meta.read_only_fields,
            "help_status",
            "help_type",
            "for_exercise",
            "exercise_id",
        ]

    def create(self, validated_data: Any) -> Help:
        # Note - this has to be here because Segel must call super
        user = self.context["request"].user
        if user.clearance < Clearance.Segel:
            raise PermissionDenied("Checkers are not allowed to create threads")
        return super().create(validated_data)


class HelpSegel(HelpChecker):
    for_exercise = ExerciseSerializer.Segel(read_only=True, allow_null=True)
    responses = HelpResponseSegelNested(many=True, read_only=True)  # type: ignore[assignment]

    class Meta(HelpChecker.Meta):
        fields = [*HelpChecker.Meta.fields, "visibility"]
        read_only_fields = [field for field in HelpChecker.Meta.read_only_fields if field not in ["user", "help_type"]]

    def create(self, validated_data: Any) -> Help:
        help_type = validated_data["help_type"]
        if help_type != HelpType.Chat:
            raise serializers.ValidationError("Staff may only create staff chats")

        help_object = super().create(validated_data)
        user = self.context["request"].user
        help_object.subscribed.add(user)
        return help_object


HelpSerializer = ClearanceSerializer("HelpSerializer", hanich=HelpHanich, checker=HelpChecker, segel=HelpSegel)


class HelpNotificationHanich(HelpHanich):
    class Meta(HelpHanich.Meta):
        fields = []


class HelpNotificationSegel(HelpSegel):
    user_name = serializers.SerializerMethodField(read_only=True)

    class Meta(HelpSegel.Meta):
        fields = ["id", "user_name", "last_staff_updated"]

    def get_user_name(self, obj: Assignment) -> str:
        return obj.user.display_name(self.context["request"].user)


HelpNotificationSerializer = ClearanceSerializer(
    "HelpNotificationSerializer",
    hanich=HelpNotificationHanich,
    segel=HelpNotificationSegel,
)

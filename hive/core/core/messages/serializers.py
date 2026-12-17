from __future__ import annotations

from typing import TYPE_CHECKING, Any, Generic

from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.serializers import ModelSerializer

from core.api.fields import Base64FileField
from core.management.models import Clearance
from core.messages.models import ResponseType, ThreadType

if TYPE_CHECKING:
    from core.course.models import Program
    from core.management.models import CourseUser


class ThreadHanich(ModelSerializer[ThreadType], Generic[ThreadType]):
    class Meta:
        fields = ["id", "user"]
        read_only_fields = ["id", "user"]

    def validate_user(self, obj: CourseUser) -> Any:
        if obj != self.context["request"].user:
            raise ValidationError("You may not create threads for other users")


class ThreadChecker(ThreadHanich[ThreadType], Generic[ThreadType]):
    checker_first_name = serializers.SlugRelatedField(read_only=True, source="checker", slug_field="first_name")  # type: ignore[var-annotated]
    checker_last_name = serializers.SlugRelatedField(read_only=True, source="checker", slug_field="last_name")  # type: ignore[var-annotated]
    is_subscribed = serializers.SerializerMethodField()

    class Meta(ThreadHanich.Meta):
        fields = [*ThreadHanich.Meta.fields, "checker", "checker_first_name", "checker_last_name", "is_subscribed"]
        read_only_fields = [*ThreadHanich.Meta.read_only_fields, "checker"]

    def validate_user(self, value: CourseUser) -> CourseUser:
        if value.clearance != Clearance.Hanich:
            raise ValidationError("Threads can only be created for Hanichim")
        return value

    def get_is_subscribed(self, obj: ThreadType) -> bool:
        user = self.context["request"].user
        return user in obj.subscribed.all()


class ResponseHanich(ModelSerializer[ResponseType], Generic[ResponseType, ThreadType]):
    user = serializers.SerializerMethodField(read_only=True)
    file = Base64FileField(write_only=True, required=False, allow_null=True, allow_empty_file=True)
    dear_student = serializers.BooleanField(default=False, read_only=True)

    class Meta:
        fields = ["thread", "id", "user", "contents", "file_name", "file", "dear_student"]

    # This function hides the username for hanich and show the program's checker user info instead.
    # Useful for making checkers anonymous.
    def get_user(self, obj: ResponseType) -> int:
        if obj.hide_checker_name:
            program: Program = self.context["request"].user.program
            if not program:
                raise RuntimeError("Accessing with no user program")
            if not program.checker_id:
                raise RuntimeError("Accessing with no program checker defined")
            return program.checker_id

        return obj.user_id  # type: ignore[no-any-return]

    # Prevent students from responding to other's threads
    def validate_thread(self, value: ThreadType) -> ThreadType:
        if self.context["request"].user != value.user:
            raise serializers.ValidationError(
                "You are not authorized to respond to threads of which you are not a participant",
            )
        return value


class ResponseChecker(ResponseHanich[ResponseType, ThreadType], Generic[ResponseType, ThreadType]):
    dear_student = serializers.BooleanField(default=True)

    class Meta(ResponseHanich.Meta):
        fields = [*ResponseHanich.Meta.fields, "date", "hide_checker_name", "segel_only"]

    def validate_thread(self, value: ThreadType) -> ThreadType:
        return value

    def get_user(self, obj: ResponseType) -> int:
        return obj.user_id  # type: ignore[no-any-return]

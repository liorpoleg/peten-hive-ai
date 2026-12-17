from typing import Any

from django.db.models import Q, QuerySet
from rest_framework.serializers import (
    BooleanField,
    ModelSerializer,
    PrimaryKeyRelatedField,
    SerializerMethodField,
    SlugRelatedField,
    ValidationError,
)

from core.api.fields import Base64FileField, IntegerChoiceField
from core.api.serializers import ClearanceSerializer, create_get_attr
from core.assignments.models import (
    Assignment,
    AssignmentResponse,
    AssignmentResponseContent,
    AssignmentResponseType,
    AssignmentStatus,
)
from core.assignments.signals import response_created
from core.autocheck.serializers import StatusSerializer
from core.fields.models import FormField, FormFieldType
from core.management.models import Class, Clearance, CourseUser
from core.messages.serializers import (
    ResponseChecker,
    ResponseHanich,
    ThreadChecker,
    ThreadHanich,
)
from core.notifications.serializers import NotificationNested


class AssignmentHanich(ThreadHanich[Assignment]):
    notifications = NotificationNested(many=True, read_only=True)
    assignment_status = SerializerMethodField(read_only=True)

    class Meta(ThreadHanich.Meta):
        model = Assignment
        fields = [*ThreadHanich.Meta.fields, "exercise", "notifications", "assignment_status", "patbas", "description"]

    def get_assignment_status(self, obj: Assignment) -> str:
        choice = obj.student_assignment_status if obj.student_assignment_status is not None else obj.assignment_status
        return IntegerChoiceField(choices=AssignmentStatus).to_representation(choice)


class AssignmentOptionHanich(ModelSerializer[Assignment]):
    assignment_status = IntegerChoiceField(choices=AssignmentStatus)
    exercise_name = SlugRelatedField(read_only=True, source="exercise", slug_field="name")  # type: ignore[var-annotated]
    parent_module = PrimaryKeyRelatedField(read_only=True, source="exercise.parent_module")  # type: ignore[var-annotated]
    parent_subject = PrimaryKeyRelatedField(read_only=True, source="exercise.parent_module.parent_subject")  # type: ignore[var-annotated]
    parent_module_name = SlugRelatedField(read_only=True, source="exercise.parent_module", slug_field="name")  # type: ignore[var-annotated]
    parent_subject_symbol = SlugRelatedField(
        read_only=True, source="exercise.parent_module.parent_subject", slug_field="symbol"
    )  # type: ignore[var-annotated]
    parent_subject_color = SlugRelatedField(
        read_only=True, source="exercise.parent_module.parent_subject", slug_field="color"
    )  # type: ignore[var-annotated]

    class Meta:
        model = Assignment
        fields = [
            "id",
            "exercise",
            "exercise_name",
            "parent_module",
            "parent_subject",
            "parent_module_name",
            "parent_subject_symbol",
            "parent_subject_color",
            "assignment_status",
        ]


class AssignmentChecker(ThreadChecker[Assignment]):
    notifications = NotificationNested(many=True, read_only=True)
    assignment_status = IntegerChoiceField(choices=AssignmentStatus)
    student_assignment_status = IntegerChoiceField(choices=AssignmentStatus, required=False)

    class Meta(ThreadChecker.Meta):
        model = Assignment
        fields = [
            *ThreadChecker.Meta.fields,
            "exercise",
            "assignment_status",
            "student_assignment_status",
            "patbas",
            "description",
            "submission_count",
            "total_check_count",
            "manual_check_count",
            "notifications",
            "last_staff_updated",
            "flagged",
        ]
        read_only_fields = [
            *ThreadChecker.Meta.read_only_fields,
            "assignment_status",
            "student_assignment_status",
            "exercise",
            "last_staff_updated",
        ]


class AssignmentSegel(AssignmentChecker):
    class Meta(AssignmentChecker.Meta):
        fields = [*AssignmentChecker.Meta.fields, "work_time", "timer"]
        read_only_fields = [*AssignmentChecker.Meta.read_only_fields, "work_time"]


AssignmentSerializer = ClearanceSerializer(
    "AssignmentSerializer",
    hanich=AssignmentHanich,
    checker=AssignmentChecker,
    segel=AssignmentSegel,
)


class AssignmentNotificationHanich(AssignmentHanich):
    class Meta(AssignmentHanich.Meta):
        fields = []


class AssignmentNotificationSegel(AssignmentSegel):
    user_name = SerializerMethodField(read_only=True)
    module: int = SlugRelatedField(slug_field="id", source="exercise.parent_module", read_only=True)  # type: ignore[assignment]
    subject: int = SlugRelatedField(slug_field="parent_subject_id", source="exercise.parent_module", read_only=True)  # type: ignore[assignment]

    class Meta(AssignmentSegel.Meta):
        fields = ["id", "user", "user_name", "exercise", "module", "subject", "last_staff_updated"]

    def get_user_name(self, obj: Assignment) -> str:
        return obj.user.display_name(self.context["request"].user)


AssignmentNotificationSerializer = ClearanceSerializer(
    "AssignmentNotificationSerializer",
    hanich=AssignmentNotificationHanich,
    segel=AssignmentNotificationSegel,
)


class AssignmentResponseContentSerializer(ModelSerializer[AssignmentResponseContent]):
    class Meta:
        model = AssignmentResponseContent
        fields = ["content", "field"]


class AssignmentResponseBaseSerializer(ModelSerializer[AssignmentResponse]):
    file = Base64FileField(write_only=True, required=False, allow_null=True, allow_empty_file=True)
    contents = AssignmentResponseContentSerializer(many=True)

    def create(self, validated_data: Any) -> AssignmentResponse:
        contents = validated_data.pop("contents")
        validated_data["work_time"] = validated_data["thread"].work_time
        response = super().create(validated_data)
        AssignmentResponseContent.objects.bulk_create(
            [AssignmentResponseContent(**content, response=response) for content in contents],
        )
        if response.response_type == AssignmentResponseType.Submission:
            response_created.send(sender=AssignmentResponse, instance=response)
        return response

    def update(self, instance: AssignmentResponse, validated_data: Any) -> AssignmentResponse:
        new_contents = validated_data.pop("contents", [])
        current_contents = AssignmentResponseContent.objects.filter(response=instance)

        new_fields = [content["field"] for content in new_contents]
        current_fields = [content.field for content in current_contents]

        for content in current_contents:
            if content.field not in new_fields:
                content.delete()
        for content in new_contents:
            if content["field"] in current_fields:
                AssignmentResponseContent.objects.filter(field=content["field"], response=instance).update(**content)
            else:
                AssignmentResponseContent.objects.create(**content, response=instance)
        return super().update(instance, validated_data)

    def _get_supported_fields(self, thread: Assignment, user: CourseUser) -> QuerySet[FormField]:
        return FormField.objects.filter(
            Q(exercise=thread.exercise, hanich_responses=True, has_value=True, segel_only=False)
            & Q(Q(groups__isnull=True) | Q(groups__users__in=[user])),
        )

    @staticmethod
    def _validate_valid_number(field: Any, value: Any) -> None:
        try:
            number = int(value)
        except ValueError:
            raise ValidationError(f"Field {field.name} is not a valid number") from None

        if field.upper_limit and number > field.upper_limit:
            raise ValidationError(
                f"Field {field.name} cannot be larger than {field.upper_limit}"
                if field.type == FormFieldType.number
                else f"Field {field.name} must be a valid choice",
            )

        if field.lower_limit and number < field.lower_limit:
            raise ValidationError(
                f"Field {field.name} cannot be smaller than {field.lower_limit}"
                if field.type == FormFieldType.number
                else f"Field {field.name} must be a valid choice",
            )

    @staticmethod
    def _validate_multiple_field(field: Any, value: Any) -> None:
        try:
            responses = [int(v) for v in value.split(",")]
        except ValueError:
            raise ValidationError(f"Field {field.name} is not a valid set of responses") from None

        if field.upper_limit and max(responses) > field.upper_limit:
            raise ValidationError(f"Field {field.name} must be a valid set of responses")

        if field.lower_limit and min(responses) < field.lower_limit:
            raise ValidationError(f"Field {field.name} must be a valid set of responses")

    def validate(self, attrs: Any) -> Any:
        get_attr = create_get_attr(self.instance, attrs)

        fields = [content["field"] for content in get_attr("contents")]
        contents = get_attr("contents")
        thread = get_attr("thread")

        user = get_attr("user")
        if not user and "request" in self.context:
            user = self.context["request"].user
        supported_fields = self._get_supported_fields(thread, user)

        for content in contents:
            field = content["field"]
            value = content["content"]
            if field not in supported_fields:
                raise ValidationError(f"Invalid field {field.name}")
            if field.type in [FormFieldType.number, FormFieldType.multiple]:
                self._validate_valid_number(field, value)
            if field.type == FormFieldType.multiResponse:
                self._validate_multiple_field(field, value)

        for field in supported_fields:
            if field.required and field not in fields:
                raise ValidationError(f"Field {field.name} is required")
        return super().validate(attrs)


class AssignmentResponseHanich(ResponseHanich[AssignmentResponse, Assignment], AssignmentResponseBaseSerializer):
    class Meta(ResponseHanich.Meta):
        model = AssignmentResponse
        fields = [*ResponseHanich.Meta.fields, "response_type"]

    # Don't allow students to review their assignments
    def validate_response_type(self, value: AssignmentResponseType) -> AssignmentResponseType:
        if value in [AssignmentResponseType.Done, AssignmentResponseType.Redo, AssignmentResponseType.AutoCheck]:
            raise ValidationError("You are not authorized to review assignments")
        return value

    def validate_contents(self, value: list[dict[str, Any]]) -> list[dict[str, Any]]:
        for content in value:
            if content["field"].segel_only:
                raise ValidationError("You are not allowed to write to this field")
        return value

    def validate_thread(self, value: Assignment) -> Assignment:
        if value.exercise.is_lecture:
            raise ValidationError("You cannot respond to lectures")
        return super().validate_thread(value)


class AssignmentResponseChecker(ResponseChecker[AssignmentResponse, Assignment], AssignmentResponseBaseSerializer):
    autocheck_statuses = StatusSerializer(many=True, read_only=True, allow_null=True)

    class Meta(ResponseChecker.Meta):
        model = AssignmentResponse
        fields = [*ResponseChecker.Meta.fields, "response_type", "autocheck_statuses"]

    def _get_supported_fields(self, thread: Assignment, user: CourseUser | None) -> QuerySet[FormField]:
        if user and user.clearance == Clearance.Hanich:
            return super()._get_supported_fields(thread, user)

        return FormField.objects.filter(exercise=thread.exercise, staff_responses=True, has_value=True)

    def validate_response_type(self, value: AssignmentResponseType) -> AssignmentResponseType:
        return value

    def validate_contents(self, value: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return value

    def validate_thread(self, value: Assignment) -> Assignment:
        if value.exercise.is_lecture:
            raise ValidationError("You cannot respond to lectures")
        return super().validate_thread(value)


AssignmentResponseSerializer = ClearanceSerializer(
    "AssignmentResponseSerializer",
    hanich=AssignmentResponseHanich,
    checker=AssignmentResponseChecker,
)


class NotifyStudentsRequestSerializer(AssignmentResponseChecker):
    currently_assigned = BooleanField()
    classes = PrimaryKeyRelatedField(many=True, queryset=Class.objects.all())

    class Meta(AssignmentResponseChecker.Meta):
        fields = [field for field in AssignmentResponseChecker.Meta.fields if field != "thread"] + [
            "currently_assigned",
            "classes",
        ]

    def validate(self, attrs: Any) -> Any:
        # bypass AssignmentResponseBaseSerializer.validate as we don't have a thread here
        return ModelSerializer.validate(self, attrs)  # type: ignore[arg-type]

from rest_framework.exceptions import ValidationError
from rest_framework.relations import SlugRelatedField
from rest_framework.serializers import CharField, ListSerializer, ModelSerializer

from core.api.serializers import ClearanceSerializer
from core.course.models import Exercise
from core.fields.models import FormField
from core.management.models import Class


class DuplicateFormFieldSerializer(ModelSerializer[FormField]):
    class Meta:
        model = FormField
        fields = [
            "name",
        ]


class FormFieldDiskSerializer(ModelSerializer[FormField]):
    groups = SlugRelatedField(queryset=Class.objects.all(), slug_field="name", many=True, required=False)

    class Meta:
        model = FormField
        fields = [
            "name",
            "description",
            "metadata",
            "type",
            "order",
            "required",
            "staff_responses",
            "hanich_responses",
            "segel_only",
            "exercise",
            "has_value",
            "lower_limit",
            "upper_limit",
            "choices",
            "groups",
        ]
        extra_kwargs = {"exercise": {"write_only": True}}


class FormFieldHanich(ModelSerializer[FormField]):
    class Meta:
        model = FormField
        fields = [
            "id",
            "exercise",
            "name",
            "description",
            "type",
            "order",
            "required",
            "staff_responses",
            "hanich_responses",
            "has_value",
            "lower_limit",
            "upper_limit",
            "choices",
        ]


class FormFieldChecker(FormFieldHanich):
    class Meta(FormFieldHanich.Meta):
        fields = [*FormFieldHanich.Meta.fields, "segel_only", "metadata", "groups"]

    def validate_exercise(self, value: Exercise) -> Exercise:
        if value.is_lecture:
            raise ValidationError("Fields cannot be set on lectures")
        return value


FormFieldSerializer = ClearanceSerializer("FormFieldSerializer", hanich=FormFieldHanich, checker=FormFieldChecker)


class FormFieldTopResponse(FormFieldChecker):
    top_responses = ListSerializer(child=CharField(), read_only=True)  # type: ignore[var-annotated]

    class Meta(FormFieldHanich.Meta):
        fields = [*FormFieldChecker.Meta.fields, "top_responses"]

import pytest

from core.course.models import Exercise
from core.fields.models import FormField
from core.fields.serializers import FormFieldDiskSerializer


@pytest.mark.django_db
def test_field_serialization_deserialization(segel_field: FormField, exercise: Exercise) -> None:
    serialized_item = FormFieldDiskSerializer(segel_field).data
    assert serialized_item["segel_only"] == segel_field.segel_only
    assert serialized_item["required"] == segel_field.required
    assert serialized_item["hanich_responses"] == segel_field.hanich_responses
    assert serialized_item["staff_responses"] == segel_field.staff_responses
    assert serialized_item["name"] == segel_field.name

    segel_field.delete()
    assert serialized_item["name"] not in [field.name for field in exercise.form_fields.all()]
    serialized_item["exercise"] = exercise.pk
    serializer = FormFieldDiskSerializer(data=serialized_item)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    assert serialized_item["name"] in [field.name for field in exercise.form_fields.all()]

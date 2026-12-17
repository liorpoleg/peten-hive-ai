import os

from celery import shared_task
from rest_framework.exceptions import ValidationError

from core.api.fs import read_json, write_json
from core.course.fs import DiskLoadingError, create_folders
from core.course.models import Exercise
from core.fields.models import FormField
from core.fields.serializers import FormFieldDiskSerializer


@shared_task
def save_fields(exercise_id: int) -> None:
    try:
        exercise = Exercise.objects.get(id=exercise_id)
    except Exercise.DoesNotExist:
        return

    serialized = FormFieldDiskSerializer(exercise.form_fields.all(), many=True).data
    create_folders(exercise)
    write_json(serialized, os.path.join(exercise.local_metadata_path, "fields.json"))


def load_fields(exercise: Exercise) -> None:
    if exercise.is_lecture:
        return
    fields_file = os.path.join(exercise.local_metadata_path, "fields.json")
    if os.path.isfile(fields_file):
        fields = read_json(fields_file)
        fields_with_object = [{"exercise": exercise.pk, **field} for field in fields]
        try:
            deserialized = FormFieldDiskSerializer(data=fields_with_object, many=True)
            deserialized.is_valid(raise_exception=True)
            deserialized.save()
        except ValidationError as e:
            raise DiskLoadingError(f"Invalid file {exercise}/fields.json: {e.detail}") from None
    elif not exercise.form_fields.exists():
        create_fields(exercise)


def create_fields(exercise: Exercise) -> None:
    if exercise.is_lecture:
        return
    FormField.objects.create(
        name="Comment",
        type="text",
        order=1,
        required=False,
        segel_only=False,
        has_value=True,
        exercise=exercise,
        staff_responses=True,
        hanich_responses=True,
    )
    save_fields(exercise.id)

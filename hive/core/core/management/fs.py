import os

from celery import shared_task
from django.db.models import Q
from rest_framework.exceptions import ValidationError

from core.api.fs import read_json, write_json
from core.course.fs import DiskLoadingError, create_folders
from core.course.models import Program
from core.management.models import Class, ClassType
from core.management.serializers import ClassDiskSerializer


@shared_task
def save_student_groups(program_id: int) -> None:
    """Saves program student_groups to disk"""
    try:
        program = Program.objects.get(id=program_id)
    except Program.DoesNotExist:
        return
    serialized = ClassDiskSerializer(
        Class.objects.filter(Q(program=program) & Q(type=ClassType.StudentGroup)),
        many=True,
    ).data
    create_folders(program)
    write_json(serialized, os.path.join(program.local_metadata_path, "student_groups.json"))


def load_student_groups(program: Program) -> None:
    """Loads program student_groups from disk"""
    student_groups_file = os.path.join(program.local_metadata_path, "student_groups.json")
    if os.path.isfile(student_groups_file):
        student_groups = read_json(student_groups_file)
        for student_group in student_groups:
            student_group["program"] = program.id
            student_group["type"] = ClassType.StudentGroup
            try:
                student_group_object = Class.objects.get(name=student_group["name"])
            except Class.DoesNotExist:
                student_group_object = None
            try:
                deserialized = ClassDiskSerializer(instance=student_group_object, data=student_group)
                deserialized.is_valid(raise_exception=True)
                deserialized.save()
            except ValidationError as e:
                raise DiskLoadingError(f"Invalid file {student_groups_file}: {e.detail}") from None

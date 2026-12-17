from typing import Any

from django.core.management.base import BaseCommand

from core.course.fs import save_metadata
from core.course.models import CourseSyncStatus, Exercise, Module, Program, Subject
from core.course.serializers import ExerciseDiskSerializer, ModuleDiskSerializer, SubjectDiskSerializer
from core.fields.fs import save_fields
from core.management.fs import save_student_groups
from core.queues.fs import save_queues
from core.schedule.fs import save_event_categories, save_event_tags, save_lessons
from core.tags.fs import save_tags


class Command(BaseCommand):
    help = "Syncs Hive data to disk, making sure models are valid"

    def handle(self, *_: Any, **__: Any) -> None:
        print("Resetting object sync status")
        Program.objects.all().update(sync_status=CourseSyncStatus.Normal)
        Subject.objects.all().update(sync_status=CourseSyncStatus.Normal)
        Module.objects.all().update(sync_status=CourseSyncStatus.Normal)
        Exercise.objects.all().update(sync_status=CourseSyncStatus.Normal)

        print("Saving to disk")
        programs = Program.objects.all()
        for program in programs:
            save_student_groups(program.id)
        modules = Module.objects.all()
        save_queues(modules)
        save_lessons(modules)
        for exercise in Exercise.objects.filter(is_lecture=False):
            save_fields(exercise.id)
        for exercise in Exercise.objects.all().prefetch_related("tags"):
            save_metadata(exercise, ExerciseDiskSerializer, exercise.current_local_path)
        for module in modules:
            save_metadata(module, ModuleDiskSerializer, module.current_local_path)
        for subject in Subject.objects.all():
            save_metadata(subject, SubjectDiskSerializer, subject.current_local_path)
        save_tags()
        save_event_categories()
        save_event_tags()

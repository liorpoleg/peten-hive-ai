# ruff: noqa: PLR2004
# PLR2004: we don't really care the numbers here are "magic", it's just a script

import random
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from core.assignments.models import Assignment
from core.course.models import Exercise, Program
from core.help.models import HelpType
from core.management.models import CourseUser
from core.tests.assignments.factories import (
    AssignmentFactory,
    ResponseContentFactory,
    ReviewFactory,
    SubmitFactory,
)
from core.tests.help.factories import HelpFactory, HelpResponseFactory
from core.tests.management.factories import (
    AdminFactory,
    CheckerFactory,
    ClassFactory,
    HanichFactory,
    SegelFactory,
)


def _create_general_helps(hanich: CourseUser, factor: int, segelim: list[CourseUser]) -> None:
    for help_object in HelpFactory.create_batch(10 * factor, user=hanich):
        HelpResponseFactory(thread=help_object, user=hanich)
        HelpResponseFactory(thread=help_object, user=segelim[random.randint(0, len(segelim) - 1)])


def _randomly_create_helps_for_exercise(hanich: CourseUser, exercise: Exercise, segelim: list[CourseUser]) -> None:
    if random.randrange(100) < 30:
        help_object = HelpFactory(user=hanich, help_type=HelpType.Exercise, for_exercise=exercise)
        HelpResponseFactory(thread=help_object, user=hanich)
        HelpResponseFactory(thread=help_object, user=segelim[random.randint(0, len(segelim) - 1)])
        HelpResponseFactory(thread=help_object, user=hanich)
        HelpResponseFactory(thread=help_object, user=segelim[random.randint(0, len(segelim) - 1)])


def _randomly_create_submissions(assignment: Assignment, hanich: CourseUser, exercise: Exercise) -> None:
    if random.randrange(100) < 50:
        submission = SubmitFactory(
            thread=assignment,
            user=hanich,
        )
        for field in exercise.form_fields.filter(hanich_responses=True):
            ResponseContentFactory(response=submission, field=field)
    if random.randrange(100) < 10:
        submission = SubmitFactory(
            thread=assignment,
            user=hanich,
        )
        for field in exercise.form_fields.filter(hanich_responses=True):
            ResponseContentFactory(response=submission, field=field)


def create_program(name: str, email: str = "", factor: int = 1) -> None:
    """
    Creates a dummy program

    Args:
        name (string): The name of the dummy program
        factor (int, optional): Multiplies the number of creates objects by this. Defaults to 1.
    """

    program = Program.objects.get(name=name)
    # Create segel and students
    segelim: list[CourseUser] = SegelFactory.create_batch(3 * factor)
    CheckerFactory.create_batch(3 * factor)
    hanichim: list[CourseUser] = HanichFactory.create_batch(10 * factor, program=program)
    classroom = ClassFactory.create(program=program, name=f"כל חניכי {name}", email=email)
    classroom.users.add(*hanichim)
    exercises = Exercise.objects.filter(parent_module__parent_subject__parent_program=program, is_lecture=False)
    # Create exercises
    for hanich in hanichim:
        _create_general_helps(hanich, factor, segelim)
        for exercise in exercises[: random.randint(0, len(exercises) - 1)]:
            assignment = AssignmentFactory.create(exercise=exercise, user=hanich)
            submission = SubmitFactory(
                thread=assignment,
                user=hanich,
            )
            for field in exercise.form_fields.filter(hanich_responses=True):
                ResponseContentFactory(response=submission, field=field)
            review = ReviewFactory(
                thread=assignment,
                user=segelim[random.randint(0, len(segelim) - 1)],
            )
            for field in exercise.form_fields.filter(staff_responses=True):
                ResponseContentFactory(response=review, field=field)
            _randomly_create_helps_for_exercise(hanich, exercise, segelim)
            _randomly_create_submissions(assignment, hanich, exercise)


class Command(BaseCommand):
    help = "Creates dummy data, for debug mode only"

    @transaction.atomic
    def handle(self, *_: Any, **__: Any) -> None:
        random.seed(0)

        if not settings.DEBUG:
            raise RuntimeError(
                """
                Failing to create dummy data as not in DEBUG mode.
                This indicates a production environment, and good reason to protect the DB.
                Set DEBUG to true to use this command
                """,
            )

        if not hasattr(settings, "CELERY_TASK_ALWAYS_EAGER") or not settings.CELERY_TASK_ALWAYS_EAGER:
            raise RuntimeError(
                """
                settings.CELERY_TASK_ALWAYS_EAGER is not True.
                Maybe you ran this script without the env? Try:
                docker compose exec --env EAGER_TASKS_FOR_DUMMY=True core python manage.py dummy_db
                """,
            )

        print("Creating dummy data. Sit back and relax - this can take a few minutes")
        # Create admin
        AdminFactory.create(username="admin1")
        create_program("דוגמה", email="aram@dev.local")
        create_program("קטן")
        create_program("גדול", factor=10)

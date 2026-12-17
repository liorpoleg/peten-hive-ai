import logging
import os
import shutil
from collections.abc import Generator
from pathlib import Path
from typing import cast
from unittest.mock import patch

import pytest
from django.conf import settings
from django.core.cache import cache
from pytest_django.fixtures import SettingsWrapper
from rest_framework.test import APIClient

from core.assignments.models import Assignment, AssignmentResponse, AssignmentResponseType
from core.course.models import Exercise, Module, Program, Subject
from core.fields.models import FormField
from core.help.models import Help
from core.management.models import Class, CourseUser
from core.notifications.models import Notification
from core.queues.models import Queue, QueueItem, QueueRule
from core.schedule.models import Lesson
from core.tests.assignments.factories import (
    AssignmentFactory,
    ResponseContentFactory,
    ResponseFactory,
)
from core.tests.course.factories import (
    ExerciseFactory,
    ModuleFactory,
    ProgramFactory,
    SubjectFactory,
)
from core.tests.fields.factories import FormFieldFactory
from core.tests.help.factories import HelpFactory
from core.tests.management.factories import (
    AdminFactory,
    CheckerFactory,
    ClassFactory,
    HanichFactory,
    SegelFactory,
)
from core.tests.notifications.factories import NotificationFactory
from core.tests.queues.factories import QueueFactory, QueueItemFactory
from core.tests.schedule.factories import LessonFactory, LessonRuleFactory

# Fix an issue causing faker to spit out its debug logs
logger = logging.getLogger("faker")
logger.setLevel(logging.INFO)


@pytest.fixture(autouse=True)
def clear_cache() -> Generator[None]:
    yield
    cache.clear()


@pytest.fixture
def set_global_fs_location(tmp_path: Path, settings: SettingsWrapper) -> None:
    hive_path = tmp_path / "Hive"
    hive_path.mkdir(parents=True)
    settings.GLOBAL_FS_LOCATION = str(hive_path)


@pytest.fixture(autouse=True)
def celery_eager(settings: SettingsWrapper) -> None:
    settings.CELERY_TASK_ALWAYS_EAGER = True


@pytest.fixture(autouse=True)
def patch_on_commit() -> Generator[None]:
    with patch("django.db.transaction.on_commit") as mock_on_commit:
        mock_on_commit.side_effect = lambda func: func()
        yield


# =============================================================================
# =============================================================================
# ================================== API ===================================
# =============================================================================
# =============================================================================
@pytest.fixture
def drf() -> APIClient:
    return APIClient()


# =============================================================================
# =============================================================================
# ================================== Course ===================================
# =============================================================================
# =============================================================================


@pytest.fixture
def program(animal: CourseUser, tmp_path: Path) -> Generator[Program]:
    path = os.path.join(tmp_path, "aram")
    os.mkdir(path)
    if settings.HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY:
        os.mkdir(os.path.join(path, settings.HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY))
    p = ProgramFactory.create(name=str(path), checker=animal)
    p.refresh_from_db()
    yield p
    shutil.rmtree(path)


@pytest.fixture
def subject(program: Program) -> Subject:
    s = SubjectFactory.create(parent_program=program, name="Subject")
    s.refresh_from_db()
    return s


@pytest.fixture
def module(subject: Subject) -> Module:
    m = ModuleFactory.create(parent_subject=subject, name="Module")
    m.refresh_from_db()
    return m


@pytest.fixture
def lecture(module: Module) -> Exercise:
    ex = ExerciseFactory.create(parent_module=module, name="Lecture", is_lecture=True)
    with open(os.path.join(ex.local_metadata_path, "hanich.zip"), "w") as f:
        f.write("hi")
    with open(os.path.join(ex.local_metadata_path, "patbas.zip"), "w") as f:
        f.write("hi")
    ex.refresh_from_db()
    return ex


@pytest.fixture
def exercise(module: Module) -> Exercise:
    ex = ExerciseFactory.create(parent_module=module, name="Exercise")
    with open(os.path.join(ex.local_metadata_path, "hanich.zip"), "w") as f:
        f.write("hi")
    with open(os.path.join(ex.local_metadata_path, "patbas.zip"), "w") as f:
        f.write("hi")
    ex.refresh_from_db()
    return ex


@pytest.fixture
def exercises(module: Module) -> list[Exercise]:
    return ExerciseFactory.create_batch(3, parent_module=module)


@pytest.fixture
def many_exercises(module: Module) -> list[Exercise]:
    return ExerciseFactory.create_batch(7, parent_module=module)


@pytest.fixture
def very_many_exercises(module: Module) -> list[Exercise]:
    return ExerciseFactory.create_batch(8, parent_module=module)


@pytest.fixture
def many_more_exercises(module: Module) -> list[Exercise]:
    return ExerciseFactory.create_batch(12, parent_module=module)


@pytest.fixture
def other_program(animal: CourseUser, tmp_path: Path) -> Generator[Program]:
    path = os.path.join(tmp_path, "mehina")
    os.mkdir(path)
    if settings.HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY:
        os.mkdir(os.path.join(path, settings.HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY))
    p = ProgramFactory.create(name=str(path), checker=animal)
    p.refresh_from_db()
    yield p
    shutil.rmtree(path)


@pytest.fixture
def other_subject(other_program: Program) -> Subject:
    o = SubjectFactory.create(parent_program=other_program, name="OtherSubject")
    o.refresh_from_db()
    return o


@pytest.fixture
def other_module(other_subject: Subject) -> Module:
    o = ModuleFactory.create(parent_subject=other_subject, name="OtherModule")
    o.refresh_from_db()
    return o


@pytest.fixture
def other_exercise(other_module: Module) -> Exercise:
    o = ExerciseFactory.create(parent_module=other_module, name="OtherExercise")
    o.refresh_from_db()
    return o


# =============================================================================
# =============================================================================
# ================================ Management =================================
# =============================================================================
# =============================================================================


@pytest.fixture
def user(request: pytest.FixtureRequest) -> CourseUser:
    """
    Util to get user by type.
    Usage: @pytest.mark.parametrize("user", [...str name of user types...], indirect=True)
    """
    # this fixture is only used with names of CourseUser fixtures
    return cast("CourseUser", request.getfixturevalue(request.param))


@pytest.fixture
def admin() -> CourseUser:
    return AdminFactory.create()


@pytest.fixture
def animal() -> CourseUser:
    """
    User shown to Hanichim as the writer of responses
    """
    return CheckerFactory.create()


@pytest.fixture
def segel() -> CourseUser:
    return SegelFactory.create()


@pytest.fixture
def checker() -> CourseUser:
    return CheckerFactory.create()


@pytest.fixture
def hanich(program: Program) -> CourseUser:
    return HanichFactory.create(program=program)


@pytest.fixture
def hanich1(program: Program) -> CourseUser:
    return HanichFactory.create(program=program)


@pytest.fixture
def hanich2(program: Program) -> CourseUser:
    return HanichFactory.create(program=program)


@pytest.fixture
def hanich3(program: Program) -> CourseUser:
    return HanichFactory.create(program=program)


@pytest.fixture
def hanich4(program: Program) -> CourseUser:
    return HanichFactory.create(program=program)


@pytest.fixture
def hanich5(program: Program) -> CourseUser:
    return HanichFactory.create(program=program)


@pytest.fixture
def classroom(
    program: Program,
    hanich: CourseUser,
    hanich1: CourseUser,
    hanich2: CourseUser,
    hanich3: CourseUser,
    hanich4: CourseUser,
) -> Class:
    room = ClassFactory.create(program=program, name="name")
    room.users.add(hanich)
    room.users.add(hanich1)
    room.users.add(hanich2)
    room.users.add(hanich3)
    room.users.add(hanich4)

    room.save()
    return room


@pytest.fixture
def basic_classroom(program: Program, hanich: CourseUser, hanich1: CourseUser) -> Class:
    room = ClassFactory.create(program=program, name="basic")
    room.users.add(hanich)
    room.users.add(hanich1)
    room.save()
    return room


@pytest.fixture
def medium_classroom(program: Program, hanich2: CourseUser) -> Class:
    room = ClassFactory.create(program=program, name="medium")
    room.users.add(hanich2)
    room.save()
    return room


@pytest.fixture
def advanced_classroom(program: Program, hanich3: CourseUser, hanich5: CourseUser) -> Class:
    room = ClassFactory.create(program=program, name="advanced")
    room.users.add(hanich3)
    room.users.add(hanich5)
    room.save()
    return room


@pytest.fixture
def mixed_classroom(program: Program, hanich1: CourseUser, hanich2: CourseUser) -> Class:
    room = ClassFactory.create(program=program, name="mixed")
    room.users.add(hanich1)
    room.users.add(hanich2)
    room.save()
    return room


@pytest.fixture
def other_hanich(other_program: Program) -> CourseUser:
    return HanichFactory.create(program=other_program)


# =============================================================================
# =============================================================================
# ================================= Schedule ==================================
# =============================================================================
# =============================================================================


@pytest.fixture
def lesson(
    module: Module,
    ex1_queue: Queue,
    ex2_queue: Queue,
    ex3_queue: Queue,
    advanced_classroom: Class,
    basic_classroom: Class,
    medium_classroom: Class,
    mixed_classroom: Class,
) -> Lesson:
    lesson = LessonFactory.create(module=module, name="test lesson", subject=module.parent_subject)

    LessonRuleFactory.create(lesson=lesson, queue=ex3_queue)

    rule1 = LessonRuleFactory.create(lesson=lesson, queue=ex1_queue)
    rule1.student_groups.set([basic_classroom, advanced_classroom])

    rule2 = LessonRuleFactory.create(lesson=lesson, queue=ex2_queue)
    rule2.student_groups.set([mixed_classroom])

    rule3 = LessonRuleFactory.create(lesson=lesson, queue=None, parent_rule=rule2)
    rule3.student_groups.set([medium_classroom])
    return lesson


# =============================================================================
# =============================================================================
# ============================= Notifications =================================
# =============================================================================
# =============================================================================


# A002: the fixture is called `help`
@pytest.fixture
def admin_notification(help: Help, admin: CourseUser) -> Notification:  # noqa: A002
    return NotificationFactory.create(help=help, user=admin)


# A002: the fixture is called `help`
@pytest.fixture
def hanich_notification(help: Help, hanich: CourseUser) -> Notification:  # noqa: A002
    return NotificationFactory.create(help=help, user=hanich)


# =============================================================================
# =============================================================================
# =================================== Help ====================================
# =============================================================================
# =============================================================================


# A001: the class is called `Help`, instances will be called `help`
@pytest.fixture
def help(hanich: CourseUser) -> Help:  # noqa: A001
    return HelpFactory.create(user=hanich)


# =============================================================================
# =============================================================================
# ================================ Fields =====================================
# =============================================================================
# =============================================================================
@pytest.fixture
def segel_field(exercise: Exercise) -> FormField:
    return FormFieldFactory.create(name="segel", segel_only=True, exercise=exercise)


@pytest.fixture
def required_field(exercise: Exercise) -> FormField:
    return FormFieldFactory.create(name="optional", required=True, exercise=exercise)


@pytest.fixture
def basic_classroom_field(exercise: Exercise, basic_classroom: Class) -> FormField:
    field = FormFieldFactory.create(name="basic classroom", exercise=exercise)
    field.groups.set([basic_classroom])

    return field


@pytest.fixture
def medium_classroom_field(exercise: Exercise, medium_classroom: Class) -> FormField:
    field = FormFieldFactory.create(name="medium classroom", exercise=exercise)
    field.groups.set([medium_classroom])
    return field


# =============================================================================
# =============================================================================
# =============================== Assignments =================================
# =============================================================================
# =============================================================================


@pytest.fixture
def assignment(hanich: CourseUser, exercise: Exercise) -> Assignment:
    return AssignmentFactory.create(user=hanich, exercise=exercise)


@pytest.fixture
def other_assignment(other_hanich: CourseUser, other_exercise: Exercise) -> Assignment:
    return AssignmentFactory.create(user=other_hanich, exercise=other_exercise)


@pytest.fixture
def submission(assignment: Assignment, hanich: CourseUser) -> AssignmentResponse:
    response = ResponseFactory.create(thread=assignment, user=hanich, response_type=AssignmentResponseType.Submission)
    ResponseContentFactory.create(field=assignment.exercise.form_fields.all()[0], response=response)
    return response


@pytest.fixture
def review(assignment: Assignment, checker: CourseUser) -> AssignmentResponse:
    response = ResponseFactory.create(
        thread=assignment,
        user=checker,
        response_type=AssignmentResponseType.Redo,
        hide_checker_name=True,
    )
    ResponseContentFactory.create(field=assignment.exercise.form_fields.all()[0], response=response)
    return response


@pytest.fixture
def staff_comment(assignment: Assignment, segel: CourseUser) -> AssignmentResponse:
    response = ResponseFactory.create(
        thread=assignment,
        user=segel,
        segel_only=True,
        response_type=AssignmentResponseType.Comment,
        hide_checker_name=True,
    )
    ResponseContentFactory.create(field=assignment.exercise.form_fields.all()[0], response=response)
    return response


# =============================================================================
# =============================================================================
# ================================== Queues ===================================
# =============================================================================
# =============================================================================
@pytest.fixture
def choose_only_queue(module: Module, lecture: Exercise, exercise: Exercise) -> Queue:
    queue = QueueFactory.create(
        module=module,
    )
    QueueItemFactory.create(queue=queue, queue_rule=QueueRule.WaitForDone, exercise=lecture, order=1)
    QueueItemFactory.create(queue=queue, queue_rule=QueueRule.Choose, exercise=exercise, order=2)

    return queue


@pytest.fixture
def choice_queue(module: Module, many_exercises: list[Exercise]) -> Queue:
    queue = QueueFactory.create(
        module=module,
    )
    QueueItemFactory.create(queue=queue, queue_rule=QueueRule.Choose, exercise=many_exercises[0], order=1)
    QueueItemFactory.create(queue=queue, queue_rule=QueueRule.Choose, exercise=many_exercises[1], order=2)
    QueueItemFactory.create(queue=queue, queue_rule=QueueRule.WaitForSubmitted, exercise=many_exercises[2], order=3)
    QueueItemFactory.create(queue=queue, queue_rule=QueueRule.WaitForDone, exercise=many_exercises[3], order=4)
    return queue


@pytest.fixture
def ex1_queue(module: Module, exercises: list[Exercise]) -> Queue:
    queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=queue, exercise=exercises[0], order=1, queue_rule=QueueRule.WaitForAutoChecks)
    return queue


@pytest.fixture
def ex2_queue(module: Module, exercises: list[Exercise]) -> Queue:
    queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=queue, exercise=exercises[1], order=1, queue_rule=QueueRule.WaitForAutoChecks)
    return queue


@pytest.fixture
def ex3_queue(module: Module, exercises: list[Exercise]) -> Queue:
    queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=queue, exercise=exercises[2], order=1, queue_rule=QueueRule.WaitForAutoChecks)
    return queue


@pytest.fixture
def module_queue(module: Module, many_exercises: list[Exercise]) -> Queue:
    queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=queue, exercise=many_exercises[1], order=1, queue_rule=QueueRule.WaitForAutoChecks)
    QueueItemFactory.create(queue=queue, exercise=many_exercises[2], order=2, queue_rule=QueueRule.WaitForSubmitted)
    QueueItemFactory.create(queue=queue, exercise=many_exercises[3], order=3, queue_rule=QueueRule.WaitForSubmitted)

    for index, exercise in enumerate(many_exercises[4:]):
        QueueItemFactory.create(queue=queue, exercise=exercise, order=index + 4)

    return queue


@pytest.fixture
def other_module_queue(other_module: Module, many_exercises: list[Exercise]) -> Queue:
    queue = QueueFactory.create(module=other_module)
    QueueItemFactory.create(queue=queue, exercise=many_exercises[1], order=1, queue_rule=QueueRule.WaitForAutoChecks)
    QueueItemFactory.create(queue=queue, exercise=many_exercises[2], order=2, queue_rule=QueueRule.WaitForSubmitted)
    QueueItemFactory.create(queue=queue, exercise=many_exercises[3], order=3, queue_rule=QueueRule.WaitForSubmitted)

    for index, exercise in enumerate(many_exercises[4:]):
        QueueItemFactory.create(queue=queue, exercise=exercise, order=index + 4)

    return queue


@pytest.fixture
def subject_queue(module: Module, many_exercises: list[Exercise], module_queue: Queue) -> Queue:
    queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=queue, exercise=many_exercises[0], order=1, queue_rule=QueueRule.WaitForDone)
    QueueItemFactory.create(queue=queue, nested_queue=module_queue, order=2)
    return queue


@pytest.fixture
def other_subject_queue(module: Module, many_exercises: list[Exercise], other_module_queue: Queue) -> Queue:
    queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=queue, exercise=many_exercises[0], order=1, queue_rule=QueueRule.WaitForDone)
    QueueItemFactory.create(queue=queue, nested_queue=other_module_queue, order=2)
    return queue


@pytest.fixture
def disabled_queue(module: Module, many_exercises: list[Exercise]) -> Queue:
    queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=queue, exercise=many_exercises[0], order=2, queue_rule=QueueRule.WaitForDone)
    return queue


@pytest.fixture
def disabled_queueitem(disabled_queue: Queue, module_queue: Queue) -> QueueItem:
    return QueueItemFactory.create(queue=disabled_queue, nested_queue=module_queue, order=1, enabled=False)


@pytest.fixture
def disabled_queueitem_exercise(disabled_queue: Queue, many_exercises: list[Exercise]) -> QueueItem:
    return QueueItemFactory.create(queue=disabled_queue, exercise=many_exercises[1], order=1, enabled=False)


@pytest.fixture
def nested_module_queue(module: Module, many_exercises: list[Exercise]) -> Queue:
    """Queue in module that will be nested in another queue."""
    queue = QueueFactory.create(module=module, name="Nested Module Queue")
    QueueItemFactory.create(queue=queue, exercise=many_exercises[0], order=1, queue_rule=QueueRule.WaitForDone)
    QueueItemFactory.create(queue=queue, exercise=many_exercises[1], order=2, queue_rule=QueueRule.WaitForSubmitted)
    return queue


@pytest.fixture
def other_module_nested_queue(
    other_module: Module, nested_module_queue: Queue, many_exercises: list[Exercise]
) -> Queue:
    """Queue in other_module that nests the queue from module."""
    queue = QueueFactory.create(module=other_module, name="Other Module with Nested Queue")
    QueueItemFactory.create(queue=queue, nested_queue=nested_module_queue, order=1)
    QueueItemFactory.create(queue=queue, exercise=many_exercises[2], order=2, queue_rule=QueueRule.WaitForDone)
    return queue


@pytest.fixture
def other_module_lesson(
    other_module: Module, nested_module_queue: Queue, basic_classroom: Class, medium_classroom: Class
) -> Lesson:
    """Lesson in other_module with a rule pointing to the queue from the first module."""
    lesson = LessonFactory.create(module=other_module, name="other module lesson", subject=other_module.parent_subject)

    # Rule pointing to the queue from the first module
    rule = LessonRuleFactory.create(lesson=lesson, queue=nested_module_queue)
    rule.student_groups.set([basic_classroom, medium_classroom])

    return lesson

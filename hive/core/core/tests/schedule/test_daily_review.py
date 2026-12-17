import datetime
from typing import TYPE_CHECKING

import pytest
from pytest_django.fixtures import SettingsWrapper
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from core.course.models import Exercise, ExercisePatbasRule, ExercisePreviewTypes, Module, Program, Subject
from core.fields.models import FormField
from core.management.models import CourseUser
from core.queues.models import Queue, QueueItem, QueueRule
from core.schedule.daily_review import DailyReviewCreator
from core.schedule.models import Event, EventCategory, Lesson, LessonRule
from core.settings import ScheduleMode
from core.tests.course.factories import ExerciseFactory, ModuleFactory, SubjectFactory
from core.tests.fields.factories import FormFieldFactory
from core.tests.schedule.factories import EventFactory, LessonFactory

if TYPE_CHECKING:
    from django.db.models import QuerySet


@pytest.fixture
def epoch() -> datetime.datetime:
    return datetime.datetime(1970, 1, 1, tzinfo=datetime.UTC)


@pytest.fixture
def daily_review_subject(program: Program, settings: SettingsWrapper) -> Subject:
    subject = SubjectFactory.create(name="Daily Review", parent_program=program)
    settings.HIVE_DAILY_REVIEW_SUBJECT_NAME = subject.name

    return subject


@pytest.fixture
def daily_review_module(daily_review_subject: Subject, settings: SettingsWrapper) -> Module:
    module = ModuleFactory.create(parent_subject=daily_review_subject, name="format", order="00")
    settings.HIVE_DAILY_REVIEW_MODULE_ORDER = module.order
    settings.HIVE_DAILY_REVIEW_MODULE_NAME = module.name

    return module


@pytest.fixture
def daily_review_template_exercise(daily_review_module: Module, settings: SettingsWrapper) -> Exercise:
    template_exercise = ExerciseFactory.create(parent_module=daily_review_module, name="template", order="00")
    settings.HIVE_DAILY_REVIEW_TEMPLATE_EXERCISE_ORDER = template_exercise.order
    settings.HIVE_DAILY_REVIEW_TEMPLATE_EXERCISE_NAME = template_exercise.name
    FormFieldFactory.create(name="עע", description="Did you succeed?", exercise=template_exercise)
    FormFieldFactory.create(name="הרצאה", description="How was the lecture?", exercise=template_exercise)

    return template_exercise


@pytest.fixture
def daily_review_base_exercise(daily_review_module: Module, settings: SettingsWrapper) -> Exercise:
    base_exercise = ExerciseFactory.create(parent_module=daily_review_module, name="base", order="00")
    settings.HIVE_DAILY_REVIEW_BASE_EXERCISE_ORDER = base_exercise.order
    settings.HIVE_DAILY_REVIEW_BASE_EXERCISE_NAME = base_exercise.name

    FormFieldFactory.create(name="What is your favorite animal?", exercise=base_exercise)

    return base_exercise


@pytest.fixture
def python_subject(program: Program) -> Subject:
    return SubjectFactory.create(name="Python", symbol="Python", parent_program=program)


@pytest.fixture
def python_module(python_subject: Subject) -> Module:
    return ModuleFactory.create(name="Exceptions", parent_subject=python_subject)


@pytest.fixture
def python_lesson(python_module: Module) -> Lesson:
    return LessonFactory.create(name="Exceptions", subject=python_module.parent_subject, module=python_module)


@pytest.fixture
def work_category() -> EventCategory:
    category, _ = EventCategory.objects.update_or_create(
        name="עע",
        defaults={
            "color": "#000000",
            "students_see_subject": False,
            "has_lesson": True,
            "hide_details_in_review": True,
        },
    )
    return category


@pytest.fixture
def lecture_category() -> EventCategory:
    category, _ = EventCategory.objects.update_or_create(
        name="הרצאה",
        defaults={
            "color": "#000000",
            "students_see_subject": True,
            "has_lesson": True,
            "hide_details_in_review": False,
        },
    )
    return category


@pytest.fixture
def work_event_for_daily_review(
    python_subject: Subject,
    python_lesson: Lesson,
    work_category: EventCategory,
    epoch: datetime.datetime,
) -> Event:
    return EventFactory.create(
        subject=python_subject,
        lesson=python_lesson,
        category=work_category,
        start=epoch,
        end=epoch + datetime.timedelta(hours=1),
    )


@pytest.fixture
def lecture_event_for_daily_review(
    python_subject: Subject,
    python_lesson: Lesson,
    lecture_category: EventCategory,
    epoch: datetime.datetime,
) -> Event:
    return EventFactory.create(
        subject=python_subject,
        lesson=python_lesson,
        category=lecture_category,
        start=epoch + datetime.timedelta(hours=1),
        end=epoch + datetime.timedelta(hours=2),
    )


@pytest.mark.django_db
def test_daily_review_requires_subject(settings: SettingsWrapper) -> None:
    settings.HIVE_DAILY_REVIEW_SUBJECT_NAME = "Does not exist"
    with pytest.raises(ValidationError, match="Daily Review Subject not found, please create it"):
        DailyReviewCreator(datetime.datetime.now(tz=datetime.UTC), show_lesson_names=False)


@pytest.mark.django_db
@pytest.mark.usefixtures("daily_review_module")
def test_daily_review_requires_template_exercise() -> None:
    with pytest.raises(ValidationError, match="Daily Review Template Exercise not found, please create it"):
        DailyReviewCreator(datetime.datetime.now(tz=datetime.UTC), show_lesson_names=False)


@pytest.mark.django_db
@pytest.mark.usefixtures("daily_review_template_exercise")
def test_daily_review_requires_base_exercise() -> None:
    with pytest.raises(ValidationError, match="Daily Review Base Exercise not found, please create it"):
        DailyReviewCreator(datetime.datetime.now(tz=datetime.UTC), show_lesson_names=False)


@pytest.mark.django_db
@pytest.mark.usefixtures("daily_review_module", "daily_review_template_exercise", "daily_review_base_exercise")
def test_daily_review__create_daily_review_models(epoch: datetime.datetime, daily_review_subject: Subject) -> None:
    creator = DailyReviewCreator(epoch, show_lesson_names=False)
    creator.create_daily_review_models()

    created_module = Module.objects.get(parent_subject=daily_review_subject, name="Daily Review", order="01")
    created_queue = Queue.objects.get(module=created_module)
    assert created_queue.name == "Queue"

    created_lesson = Lesson.objects.get(module=created_module)
    assert created_lesson.name == "Daily Review"

    created_rule = LessonRule.objects.get(lesson=created_lesson)
    assert created_rule.queue == created_queue

    created_exercise = Exercise.objects.get(parent_module=created_module)
    assert created_exercise.order == "1970.01.01"
    assert created_exercise.name == "Daily Review 1970.01.01"
    assert created_exercise.download is False
    assert created_exercise.patbas == ExercisePatbasRule.Never
    assert created_exercise.preview == ExercisePreviewTypes.Disabled

    assert FormField.objects.filter(exercise=created_exercise).count() == 0
    assert created_queue.queue_items.count() == 1
    # type ignore okay because we made sure there is exactly one item ^
    created_queue_item: QueueItem = created_queue.queue_items.first()  # type: ignore[assignment]

    assert created_queue_item.exercise == created_exercise
    assert created_queue_item.order == 0
    assert created_queue_item.queue_rule == QueueRule.WaitForSubmitted
    assert created_queue_item.enabled is True


@pytest.mark.django_db
@pytest.mark.usefixtures("daily_review_module", "daily_review_template_exercise", "daily_review_base_exercise")
def test_daily_review_create_daily_review_models_exercise_already_exists(
    epoch: datetime.datetime, daily_review_subject: Subject
) -> None:
    module = ModuleFactory.create(parent_subject=daily_review_subject, name="Daily Review", order="01")
    ExerciseFactory.create(
        name="Daily Review 1970.01.01",
        order="1970.01.01",
        parent_module=module,
        download=False,
        patbas=ExercisePatbasRule.Never,
        preview=ExercisePreviewTypes.Disabled,
    )

    creator = DailyReviewCreator(epoch, show_lesson_names=False)
    with pytest.raises(ValidationError, match="Daily Review for 1970.01.01 already exists"):
        creator.create_daily_review_models()


@pytest.mark.django_db
@pytest.mark.usefixtures(
    "daily_review_module",
    "daily_review_template_exercise",
    "daily_review_base_exercise",
    "work_event_for_daily_review",
    "lecture_event_for_daily_review",
)
@pytest.mark.parametrize(
    ("show_lesson_names", "expected_work_name", "expected_lecture_name"),
    [
        (False, "עע", "הרצאה - Python - Exceptions"),
        (True, "עע", "הרצאה - Python - Exceptions"),
    ],
)
def test_daily_review_create_reviews(
    show_lesson_names: bool,  # noqa: FBT001
    expected_work_name: str,
    expected_lecture_name: str,
    epoch: datetime.datetime,
) -> None:
    creator = DailyReviewCreator(epoch, show_lesson_names=show_lesson_names)
    review_module = creator.create()

    assert review_module.child_exercises.count() == 1
    # type ignore okay because we made sure there is exactly one item ^
    created_exercise: Exercise = review_module.child_exercises.first()  # type: ignore[assignment]
    created_fields: QuerySet[FormField] = created_exercise.form_fields.all()
    assert created_fields.count() == 4

    work, lecture, from_base = list(created_fields.exclude(name="Comment"))
    assert from_base.name == "What is your favorite animal?"
    assert work.name == expected_work_name
    assert work.description == "Did you succeed?"
    assert lecture.name == expected_lecture_name
    assert lecture.description == "How was the lecture?"


@pytest.mark.django_db
@pytest.mark.usefixtures(
    "daily_review_module",
    "daily_review_template_exercise",
    "daily_review_base_exercise",
)
@pytest.mark.parametrize(
    ("hide_details_in_review", "students_see_subject", "show_lesson_names", "expected_name"),
    [
        # hide_details_in_review=True hides details, unless students_see_subject overrides it
        (True, False, False, "עע"),
        (True, False, True, "עע"),
        (True, True, False, "עע - Python - Exceptions"),
        (True, True, True, "עע - Python - Exceptions"),
        # hide_details_in_review=False respects students_see_subject and show_lesson_names
        (False, False, False, "עע - Python"),
        (False, False, True, "עע - Python - Exceptions"),
        (False, True, False, "עע - Python - Exceptions"),
        (False, True, True, "עע - Python - Exceptions"),
    ],
)
def test_daily_review_hide_details_in_review(
    hide_details_in_review: bool,  # noqa: FBT001
    students_see_subject: bool,  # noqa: FBT001
    show_lesson_names: bool,  # noqa: FBT001
    expected_name: str,
    epoch: datetime.datetime,
    python_subject: Subject,
    python_lesson: Lesson,
) -> None:
    category, _ = EventCategory.objects.update_or_create(
        name="עע",
        defaults={
            "color": "#000000",
            "has_lesson": True,
            "hide_details_in_review": hide_details_in_review,
            "students_see_subject": students_see_subject,
        },
    )
    EventFactory.create(
        subject=python_subject,
        lesson=python_lesson,
        category=category,
        start=epoch,
        end=epoch + datetime.timedelta(hours=1),
    )

    review_module = DailyReviewCreator(epoch, show_lesson_names=show_lesson_names).create()

    created_exercise: Exercise = review_module.child_exercises.first()  # type: ignore[assignment]
    field = created_exercise.form_fields.exclude(name="Comment").exclude(name="What is your favorite animal?").get()
    assert field.name == expected_name


@pytest.mark.django_db
@pytest.mark.usefixtures("daily_review_module", "daily_review_template_exercise", "daily_review_base_exercise")
def test_daily_review_create_multiple_reviews_order(epoch: datetime.datetime) -> None:
    review_module = DailyReviewCreator(epoch, show_lesson_names=False).create()
    DailyReviewCreator(epoch + datetime.timedelta(days=1), show_lesson_names=False).create()

    queue = Queue.objects.get(module=review_module)
    items: list[QueueItem] = list(queue.queue_items.all())
    assert len(items) == 2
    assert items[0].order == 0
    assert items[0].exercise.name == "Daily Review 1970.01.02"  # type: ignore[union-attr]
    assert items[1].order == 1
    assert items[1].exercise.name == "Daily Review 1970.01.01"  # type: ignore[union-attr]


@pytest.mark.django_db
@pytest.mark.usefixtures("daily_review_module", "daily_review_template_exercise", "daily_review_base_exercise")
@pytest.mark.parametrize("schedule_mode", [ScheduleMode.INTERNAL, ScheduleMode.EXTERNAL])
def test_daily_review_can_be_generated_in_any_schedule_mode(
    schedule_mode: ScheduleMode,
    drf: APIClient,
    segel: CourseUser,
    epoch: datetime.datetime,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("core.schedule.permissions.HIVE_SCHEDULE_MODE", schedule_mode)
    drf.force_authenticate(segel)

    response = drf.post("/schedule/daily_review/", {"date": epoch.isoformat(), "show_lesson_names": False})

    assert response.status_code == status.HTTP_200_OK
    assert Module.objects.filter(name="Daily Review", order="01").exists()

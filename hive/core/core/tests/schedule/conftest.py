import datetime

import pytest

from core.course.models import Subject
from core.management.models import Class
from core.schedule.models import EventCategory, Lesson
from core.tests.course.factories import ModuleFactory
from core.tests.management.factories import ClassFactory
from core.tests.schedule.factories import LessonFactory


@pytest.fixture(autouse=True)
def _set_global_fs_location(set_global_fs_location: None) -> None:
    """Prevent schedule tests from writing to the real dummy course filesystem."""


@pytest.fixture
def work_category() -> EventCategory:
    category, _ = EventCategory.objects.get_or_create(
        name="עע",
        defaults={"color": "#000000", "students_see_subject": False, "has_lesson": True},
    )
    return category


@pytest.fixture
def class_for_calendar_event(subject: Subject) -> Class:
    return ClassFactory.create(name="Narnia", email="narnia@gmail.com", program=subject.parent_program)


@pytest.fixture
def lesson_for_calendar_event(subject: Subject) -> Lesson:
    module = ModuleFactory.create(parent_subject=subject)
    return LessonFactory.create(name="Lesson Name", module=module, subject=module.parent_subject)


@pytest.fixture
def second_lesson_for_calendar_event(subject: Subject) -> Lesson:
    module = ModuleFactory.create(parent_subject=subject)
    return LessonFactory.create(name="Second Lesson Name", module=module, subject=module.parent_subject)


@pytest.fixture
def ics_with_two_events(
    subject: Subject,
    class_for_calendar_event: Class,
    lesson_for_calendar_event: Lesson,
    second_lesson_for_calendar_event: Lesson,
    work_category: EventCategory,  # noqa: ARG001 fixture must exist in DB before ICS import
) -> str:
    date_format = "%Y%m%dT%H%M%S"
    # remove a minute to make sure there isn't a race in the tests, and that we will be inside the event
    start = datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(minutes=1)
    end = start + datetime.timedelta(hours=3)

    start2 = end
    end2 = end + datetime.timedelta(hours=1)

    event1 = f"""\
BEGIN:VEVENT
ATTENDEE;CN="Hiver";CUTYPE=INDIVIDUAL;EMAIL="{class_for_calendar_event.email}
 ";PARTSTAT=NEEDS-ACTION:mailto:{class_for_calendar_event.email}
CREATED:20250119T153222Z
DTEND;TZID=UTC:{end.strftime(date_format)}
DTSTAMP:20250310T105645Z
DTSTART;TZID=UTC:{start.strftime(date_format)}
LAST-MODIFIED:20250119T155754Z
LOCATION:{class_for_calendar_event.name}
SEQUENCE:8
SUMMARY:עע - {subject.name} - {lesson_for_calendar_event.name}
TRANSP:OPAQUE
UID:787D100F-5804-4322-B8C3-65539B2C2B75
END:VEVENT"""

    event2 = f"""\
BEGIN:VEVENT
ATTENDEE;CN="Hiver";CUTYPE=INDIVIDUAL;EMAIL="{class_for_calendar_event.email}
 ";PARTSTAT=NEEDS-ACTION:mailto:{class_for_calendar_event.email}
CREATED:20250119T153222Z
DTEND;TZID=UTC:{end2.strftime(date_format)}
DTSTAMP:20250310T105645Z
DTSTART;TZID=UTC:{start2.strftime(date_format)}
LAST-MODIFIED:20250119T155754Z
LOCATION:{class_for_calendar_event.name}
SEQUENCE:8
SUMMARY:עע - {subject.name} - {second_lesson_for_calendar_event.name}
TRANSP:OPAQUE
UID:787D100F-1234-5678-B8C3-65539B2C2B75
END:VEVENT"""

    return f"""BEGIN:VCALENDAR
{event1}\n{event2}
END:VCALENDAR"""

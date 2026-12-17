import datetime
from dataclasses import dataclass, field
from typing import Any

import pytest

from core.course.models import Program, Subject
from core.management.models import Class, ClassType
from core.schedule.ics import load_ical_events
from core.schedule.models import Event, EventCategory, Lesson
from core.schedule.utils import convert_events_to_ical, parse_attendee_emails, parse_ical_events, split_on_separator
from core.tests.course.factories import ModuleFactory
from core.tests.schedule.factories import LessonFactory


@dataclass
class FakeICalEvent:
    summary: str | None = ""
    location: str | None = None
    all_day: bool = False
    start: datetime.datetime | None = field(default_factory=lambda: datetime.datetime.now(tz=datetime.UTC))
    end: datetime.datetime | None = field(
        default_factory=lambda: datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1)
    )
    attendee: Any = None
    uid: str = "test-uid"
    recurrence_id: datetime.datetime | datetime.date | None = None
    recurring: bool = False


def _make_ical_event(summary: str = "", location: str | None = None) -> FakeICalEvent:
    return FakeICalEvent(summary=summary, location=location)


# ---------------------------------------------------------------------------
# Pure parsing tests (no DB)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(None, [], id="none"),
        pytest.param("None", [], id="string-none"),
        pytest.param("", [""], id="empty-string"),
        pytest.param("mailto:a@b.com", ["a@b.com"], id="single-mailto"),
        pytest.param(["mailto:a@b.com", "mailto:c@d.com"], ["a@b.com", "c@d.com"], id="multiple-mailto"),
    ],
)
def test_parse_attendee_emails(raw: str | list[str] | None, expected: list[str]) -> None:
    assert parse_attendee_emails(raw) == expected


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        pytest.param("", ("", None), id="empty string"),
        pytest.param("-", ("-", None), id="dash without spaces"),
        pytest.param("start - end", ("start", "end"), id="regular"),
        pytest.param("start - end - and then more", ("start", "end - and then more"), id="multiple dashes"),
    ],
)
def test_split_on_separator(title: str, expected: tuple[str, str | None]) -> None:
    assert split_on_separator(title) == expected


def test_parse_ical_events_with_lesson_category() -> None:
    """has_lesson categories parse as {category} - {subject}[ - {lesson}]."""
    ical = _make_ical_event(summary="עע - Python - tests")
    result = parse_ical_events([ical], has_lesson_categories={"עע"})
    assert len(result) == 1
    assert result[0].category_name == "עע"
    assert result[0].subject_name == "Python"
    assert result[0].lesson_name == "tests"
    assert result[0].title == ""


def test_parse_ical_events_without_lesson_category() -> None:
    """Non-lesson categories parse as {category}[ - {name}]."""
    ical = _make_ical_event(summary="ארוחה - Special Lunch")
    result = parse_ical_events([ical], has_lesson_categories=set())
    assert len(result) == 1
    assert result[0].category_name == "ארוחה"
    assert result[0].subject_name is None
    assert result[0].lesson_name is None
    assert result[0].title == "Special Lunch"


def test_parse_ical_events_category_only() -> None:
    """Event with just a category name, no separator."""
    ical = _make_ical_event(summary="סיור")
    result = parse_ical_events([ical], has_lesson_categories=set())
    assert len(result) == 1
    assert result[0].category_name == "סיור"
    assert result[0].title == ""
    assert result[0].subject_name is None


# ---------------------------------------------------------------------------
# Integration tests (DB)
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_convert_events_to_ical(ics_with_two_events: str, class_for_calendar_event: Class) -> None:
    ical_events = convert_events_to_ical(ics_with_two_events)
    assert len(ical_events) == 2
    event = ical_events[0]
    # testing only a single part of the event - checking more than that would basically be like testing `icalevents`
    assert event.location == class_for_calendar_event.name


@pytest.mark.django_db
def test_load_events(
    subject: Subject,
    ics_with_two_events: str,
    lesson_for_calendar_event: Lesson,
    second_lesson_for_calendar_event: Lesson,
    class_for_calendar_event: Class,
) -> None:
    # work_category fixture (via ics_with_two_events) ensures "עע" exists with has_lesson=True
    load_ical_events(convert_events_to_ical(ics_with_two_events))

    event1, event2 = Event.objects.all()
    assert event1.lesson == lesson_for_calendar_event
    assert event1.lesson.subject == subject
    assert list(event1.attendees.all()) == [class_for_calendar_event]
    assert event1.room is not None
    assert event1.room.name == class_for_calendar_event.name

    assert event2.lesson == second_lesson_for_calendar_event
    assert event2.lesson.subject == subject
    assert list(event2.attendees.all()) == [class_for_calendar_event]
    assert event2.room is not None
    assert event2.room.name == class_for_calendar_event.name


@pytest.mark.django_db
def test_load_events_creates_room_with_subject_program(
    subject: Subject,
    class_for_calendar_event: Class,
) -> None:
    """When ICS import creates a new room, it uses the event's subject program."""
    module = ModuleFactory.create(parent_subject=subject)
    LessonFactory.create(name="RoomTest", module=module, subject=module.parent_subject)

    start = datetime.datetime.now(tz=datetime.UTC)
    end = start + datetime.timedelta(hours=1)
    date_format = "%Y%m%dT%H%M%S"

    ics = f"""\
BEGIN:VCALENDAR
BEGIN:VEVENT
ATTENDEE:mailto:{class_for_calendar_event.email}
DTEND;TZID=UTC:{end.strftime(date_format)}
DTSTART;TZID=UTC:{start.strftime(date_format)}
LOCATION:Brand New Room
SUMMARY:עע - {subject.name} - RoomTest
UID:test-room-program-uid
END:VEVENT
END:VCALENDAR"""

    load_ical_events(convert_events_to_ical(ics))

    event = Event.objects.get()
    assert event.room is not None
    assert event.room.name == "Brand New Room"
    assert event.room.type == ClassType.Room
    assert event.room.program == subject.parent_program


@pytest.mark.django_db
def test_load_events_creates_room_with_fallback_program(
    program: Program,
    class_for_calendar_event: Class,
) -> None:
    """When ICS event has no subject, room gets the first available program."""
    # Create a non-lesson category (no subject resolution)
    EventCategory.objects.get_or_create(
        name="ארוחה",
        defaults={"color": "#000000", "has_lesson": False},
    )

    start = datetime.datetime.now(tz=datetime.UTC)
    end = start + datetime.timedelta(hours=1)
    date_format = "%Y%m%dT%H%M%S"

    ics = f"""\
BEGIN:VCALENDAR
BEGIN:VEVENT
ATTENDEE:mailto:{class_for_calendar_event.email}
DTEND;TZID=UTC:{end.strftime(date_format)}
DTSTART;TZID=UTC:{start.strftime(date_format)}
LOCATION:Cafeteria
SUMMARY:ארוחה - Lunch
UID:test-room-fallback-uid
END:VEVENT
END:VCALENDAR"""

    load_ical_events(convert_events_to_ical(ics))

    event = Event.objects.get()
    assert event.room is not None
    assert event.room.name == "Cafeteria"
    assert event.room.type == ClassType.Room
    assert event.room.program == program

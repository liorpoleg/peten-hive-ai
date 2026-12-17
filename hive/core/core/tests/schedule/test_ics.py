"""Tests for the ICS upsert/diff logic in ICSImporter."""

from __future__ import annotations

import datetime
import uuid
from typing import TYPE_CHECKING, cast

import pytest

if TYPE_CHECKING:
    from core.course.models import Program

from core.schedule.ics import load_ical_events
from core.schedule.models import Event, EventAttendee, EventCategory
from core.schedule.utils import convert_events_to_ical
from core.tests.management.factories import ClassFactory


def _make_ics(*events: dict[str, object]) -> str:
    date_format = "%Y%m%dT%H%M%S"
    lines = ["BEGIN:VCALENDAR"]
    for ev in events:
        start = cast("datetime.datetime", ev["start"])
        end = cast("datetime.datetime", ev["end"])
        lines += [
            "BEGIN:VEVENT",
            f"UID:{ev['uid']}",
            f"DTSTART;TZID=UTC:{start.strftime(date_format)}",
            f"DTEND;TZID=UTC:{end.strftime(date_format)}",
            f"SUMMARY:{ev['summary']}",
        ]
        for attendee in cast("list[str]", ev.get("attendees") or []):
            lines.append(f"ATTENDEE:mailto:{attendee}")
        if location := ev.get("location"):
            lines.append(f"LOCATION:{location}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\n".join(lines)


def _now() -> datetime.datetime:
    return datetime.datetime.now(tz=datetime.UTC)


def _ev(uid: str, summary: str = "Cat", offset_hours: int = 0, attendees: list[str] | None = None) -> dict[str, object]:
    start = _now() + datetime.timedelta(hours=offset_hours)
    return {
        "uid": uid,
        "summary": summary,
        "start": start,
        "end": start + datetime.timedelta(hours=1),
        "attendees": attendees or [],
    }


def _make_recurring_ics(uid: str, start: datetime.datetime, rrule: str) -> str:
    fmt = "%Y%m%dT%H%M%S"
    return "\r\n".join(
        [
            "BEGIN:VCALENDAR",
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTART;TZID=UTC:{start.strftime(fmt)}",
            f"DTEND;TZID=UTC:{(start + datetime.timedelta(hours=1)).strftime(fmt)}",
            "SUMMARY:Recess",
            f"RRULE:{rrule}",
            "END:VEVENT",
            "END:VCALENDAR",
        ]
    )


@pytest.mark.django_db
def test_first_import_sets_ics_uid() -> None:
    uid = str(uuid.uuid4())
    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid))))
    event = Event.objects.get()
    assert event.ics_uid == uid
    assert event.ics_recurrence_id is None


@pytest.mark.django_db
def test_reimport_identical_preserves_id() -> None:
    uid = str(uuid.uuid4())
    ics = _make_ics(_ev(uid))
    load_ical_events(convert_events_to_ical(ics))
    event_id = Event.objects.get().id

    load_ical_events(convert_events_to_ical(ics))
    assert Event.objects.count() == 1
    assert Event.objects.get().id == event_id


@pytest.mark.django_db
def test_update_ics_fields_preserves_id() -> None:
    uid = str(uuid.uuid4())
    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid, summary="Cat"))))
    event_id = Event.objects.get().id

    EventCategory.objects.get_or_create(name="Cat2", defaults={"color": "#111111", "has_lesson": False})
    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid, summary="Cat2"))))

    event = Event.objects.get()
    assert event.id == event_id
    assert event.category is not None
    assert event.category.name == "Cat2"


@pytest.mark.django_db
def test_removed_event_is_deleted() -> None:
    uid1, uid2 = str(uuid.uuid4()), str(uuid.uuid4())
    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid1), _ev(uid2, offset_hours=1))))
    assert Event.objects.count() == 2

    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid1))))
    assert Event.objects.count() == 1
    assert Event.objects.get().ics_uid == uid1


@pytest.mark.django_db
def test_reimport_preserves_hidden_from_students() -> None:
    uid = str(uuid.uuid4())
    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid))))
    event = Event.objects.get()

    # hiding a category cascades hidden_from_students onto its events
    category = event.category
    assert category is not None
    category.visible_to_students = False
    category.save()
    event.refresh_from_db()
    assert event.hidden_from_students is True

    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid))))

    event.refresh_from_db()
    assert event.hidden_from_students is True


@pytest.mark.django_db
def test_attendees_added_on_reimport(program: Program) -> None:
    ClassFactory.create(email="a@test.com", program=program)
    ClassFactory.create(email="b@test.com", program=program)
    uid = str(uuid.uuid4())

    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid, attendees=["a@test.com"]))))
    event = Event.objects.get()
    assert list(event.attendees.values_list("email", flat=True)) == ["a@test.com"]
    a_attendee_id = EventAttendee.objects.get().id

    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid, attendees=["a@test.com", "b@test.com"]))))
    event.refresh_from_db()
    assert sorted(event.attendees.values_list("email", flat=True)) == ["a@test.com", "b@test.com"]
    assert EventAttendee.objects.filter(id=a_attendee_id).exists()


@pytest.mark.django_db
def test_attendees_replaced_on_reimport(program: Program) -> None:
    ClassFactory.create(email="a@test.com", program=program)
    ClassFactory.create(email="b@test.com", program=program)
    uid = str(uuid.uuid4())

    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid, attendees=["a@test.com"]))))
    event = Event.objects.get()
    assert list(event.attendees.values_list("email", flat=True)) == ["a@test.com"]

    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid, attendees=["b@test.com"]))))
    event.refresh_from_db()
    assert list(event.attendees.values_list("email", flat=True)) == ["b@test.com"]


@pytest.mark.django_db
def test_internal_events_not_deleted() -> None:
    cat, _ = EventCategory.objects.get_or_create(name="Cat", defaults={"color": "#000000", "has_lesson": False})
    internal_event = Event.objects.create(
        start=_now(),
        end=_now() + datetime.timedelta(hours=1),
        category=cat,
    )
    uid = str(uuid.uuid4())
    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid))))

    assert Event.objects.filter(id=internal_event.id).exists()
    assert Event.objects.count() == 2


@pytest.mark.django_db
def test_unchanged_events_attendees_not_touched(program: Program) -> None:
    """Attendee rows for unchanged events are not deleted and re-created."""
    ClassFactory.create(email="x@test.com", program=program)
    uid = str(uuid.uuid4())
    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid, attendees=["x@test.com"]))))
    ea_id = EventAttendee.objects.get().id

    load_ical_events(convert_events_to_ical(_make_ics(_ev(uid, attendees=["x@test.com"]))))
    assert EventAttendee.objects.get().id == ea_id


@pytest.mark.django_db
def test_recurring_event_expands_to_one_row_per_occurrence() -> None:
    uid = str(uuid.uuid4())
    ics = _make_recurring_ics(uid, _now(), "FREQ=WEEKLY;COUNT=4")

    load_ical_events(convert_events_to_ical(ics))

    occurrences = Event.objects.filter(ics_uid=uid)
    assert occurrences.count() == 4
    assert occurrences.values("ics_recurrence_id").distinct().count() == 4


@pytest.mark.django_db
def test_recurring_event_reimport_is_stable() -> None:
    uid = str(uuid.uuid4())
    ics = _make_recurring_ics(uid, _now(), "FREQ=WEEKLY;COUNT=4")

    load_ical_events(convert_events_to_ical(ics))
    ids = set(Event.objects.filter(ics_uid=uid).values_list("id", flat=True))
    assert len(ids) == 4

    load_ical_events(convert_events_to_ical(ics))
    assert set(Event.objects.filter(ics_uid=uid).values_list("id", flat=True)) == ids

import datetime
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from django.utils import timezone
from icalevents import icalparser


@runtime_checkable
class ICalEvent(Protocol):
    """Duck-typed protocol for ICS event objects (icalparser.Event or test mocks)."""

    uid: str
    summary: str | None
    all_day: bool
    start: datetime.datetime | None
    end: datetime.datetime | None
    location: str | None
    attendee: Any
    recurrence_id: datetime.datetime | datetime.date | None
    recurring: bool


# ---------------------------------------------------------------------------
# ICS text parsing (no DB access)
# ---------------------------------------------------------------------------


def split_on_separator(title: str) -> tuple[str, str | None]:
    """Splits a string on the first ' - ' separator.

    Returns:
        Tuple of (first_part, rest_or_none).
    """
    split = title.split(" - ", 1)
    # PLR2004: we split at most 1 time, so len is either 1 or 2.
    return (split[0], split[1]) if len(split) == 2 else (split[0], None)  # noqa: PLR2004


def parse_attendee_emails(attendee: str | Sequence[str] | None) -> list[str]:
    """Extracts email addresses from ICS attendee field(s).

    Note: list[str] is invariant, so icalevents.Event.attendee (which subtypes str) cannot be
    passed directly, hence the str | Sequence[str] union.
    """
    if isinstance(attendee, str):
        if attendee == "None":
            return []
        return [attendee.replace("mailto:", "")]
    if isinstance(attendee, list):
        return [mail.replace("mailto:", "") for mail in attendee]
    return []


def convert_events_to_ical(data: str) -> list[icalparser.Event]:
    now = timezone.now()
    hundred_days = datetime.timedelta(days=100)

    # waiting on https://github.com/jazzband/icalevents/pull/175
    return icalparser.parse_events(data, start=now - hundred_days, end=now + hundred_days)  # type: ignore[no-any-return]


# ---------------------------------------------------------------------------
# Parsed event data structure
# ---------------------------------------------------------------------------


@dataclass
class ParsedEvent:
    """Intermediate representation of an ICS event."""

    start: datetime.datetime
    end: datetime.datetime
    category_name: str
    title: str
    subject_name: str | None
    lesson_name: str | None
    location: str | None
    uid: str | None
    recurrence_id: datetime.datetime | None
    attendee_emails: list[str] = field(default_factory=list)


def parse_ical_events(
    ical_events: Sequence[ICalEvent],
    has_lesson_categories: set[str],
) -> list[ParsedEvent]:
    """Converts raw ICS events into ParsedEvent data structures.

    Title format depends on whether the category has a lesson:
    - has_lesson: ``{category} - {subject}[ - {lesson}]``
    - no lesson:  ``{category}[ - {title}]``

    Skips all-day events and events missing summary/start/end.
    """
    parsed: list[ParsedEvent] = []
    for ical_event in ical_events:
        if not ical_event.summary or ical_event.all_day or ical_event.start is None or ical_event.end is None:
            continue

        category_name, rest = split_on_separator(ical_event.summary)
        title = ""
        subject_name = None
        lesson_name = None

        if rest and category_name in has_lesson_categories:
            subject_name, lesson_name = split_on_separator(rest)
        elif rest:
            title = rest

        raw_uid = ical_event.uid
        uid = raw_uid if raw_uid and raw_uid != "-1" else None
        recurrence_id = ical_event.recurrence_id
        if isinstance(recurrence_id, datetime.date) and not isinstance(recurrence_id, datetime.datetime):
            recurrence_id = datetime.datetime(
                recurrence_id.year, recurrence_id.month, recurrence_id.day, tzinfo=datetime.UTC
            )
        # RRULE occurrences share a UID and have no RECURRENCE-ID; key them by start
        if recurrence_id is None and ical_event.recurring:
            recurrence_id = ical_event.start

        parsed.append(
            ParsedEvent(
                start=ical_event.start,
                end=ical_event.end,
                category_name=category_name,
                title=title,
                subject_name=subject_name,
                lesson_name=lesson_name,
                location=ical_event.location,
                uid=uid,
                recurrence_id=recurrence_id,
                attendee_emails=parse_attendee_emails(ical_event.attendee),
            )
        )

    return parsed

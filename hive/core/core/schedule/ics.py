from __future__ import annotations

import logging
import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import datetime
    import uuid

    from icalevents import icalparser

from django.conf import settings
from django.db import transaction
from django.db.models import Q

from core.course.models import Program, Subject
from core.management.models import Class, ClassType
from core.schedule.models import Event, EventAttendee, EventCategory, Lesson
from core.schedule.utils import ParsedEvent, convert_events_to_ical, parse_ical_events

logger = logging.getLogger(__name__)

IcsKey = tuple[str, str | None]  # (non-empty ics_uid, ics_recurrence_id isoformat or None)


def _ics_key(uid: str, recurrence_id: datetime.datetime | datetime.date | None) -> IcsKey:
    """Stable dict key for a parsed or DB event."""
    return (uid, recurrence_id.isoformat() if recurrence_id is not None else None)


class ICSImporter:
    """Imports parsed ICS events into the database.

    Fetches all needed DB objects upfront (one read per table), creates any
    missing categories/rooms, then diffs against the existing Event rows keyed
    by (ics_uid, ics_recurrence_id) to insert/update/delete with bulk operations.
    """

    def __init__(self, parsed_events: list[ParsedEvent]) -> None:
        self.parsed_events = parsed_events

        # Lookup tables populated by _fetch_all()
        self.categories: dict[str, EventCategory] = {}
        self.subjects: dict[str, Subject] = {}
        self.lessons: dict[tuple[int, str], uuid.UUID] = {}
        self.rooms: dict[str, Class] = {}
        self.email_to_class_id: dict[str, int] = {}
        self.default_program_id: int | None = None

    # ------------------------------------------------------------------
    # DB fetching
    # ------------------------------------------------------------------

    def _fetch_all(self) -> None:
        """One read per table, filtered to only what the ICS file references."""
        subject_names = {e.subject_name for e in self.parsed_events if e.subject_name}
        lesson_names = {e.lesson_name for e in self.parsed_events if e.lesson_name}
        locations = {e.location for e in self.parsed_events if e.location}
        all_emails = {email for e in self.parsed_events for email in e.attendee_emails}

        self.subjects = {s.name: s for s in Subject.objects.filter(name__in=subject_names)}

        subject_ids = {s.id for s in self.subjects.values()}
        self.lessons = {
            (v["subject_id"], v["name"]): v["id"]
            for v in Lesson.objects.filter(subject_id__in=subject_ids, name__in=lesson_names).values(
                "id", "name", "subject_id"
            )
        }

        # One query for both rooms and attendees
        classes = list(
            Class.objects.filter(Q(email__in=all_emails) | Q(name__in=locations, type=ClassType.Room)).only(
                "id", "name", "type", "email"
            )
        )
        self.rooms = {c.name: c for c in classes if c.type == ClassType.Room}
        self.email_to_class_id = {c.email: c.id for c in classes if c.email in all_emails}

        self.default_program_id = Program.objects.values_list("id", flat=True).first()

    def _ensure_categories(self) -> None:
        """Create any categories referenced in ICS but missing from the DB."""
        for name in {e.category_name for e in self.parsed_events} - self.categories.keys():
            cat, _ = EventCategory.objects.get_or_create(
                name=name,
                defaults={"students_see_subject": False, "has_lesson": False},
            )
            self.categories[name] = cat

    def _ensure_rooms(self) -> None:
        """Create any rooms referenced in ICS but missing from the DB."""
        for e in self.parsed_events:
            if e.location and e.location not in self.rooms:
                subject = self.subjects.get(e.subject_name) if e.subject_name else None
                program_id = subject.parent_program_id if subject else self.default_program_id
                room, _ = Class.objects.get_or_create(
                    name=e.location,
                    type=ClassType.Room,
                    defaults={"program_id": program_id},
                )
                self.rooms[e.location] = room

    # ------------------------------------------------------------------
    # Event building
    # ------------------------------------------------------------------

    def _apply_parsed_to_event(self, event: Event, parsed: ParsedEvent) -> None:
        """Write ICS-owned fields from parsed onto event (in-place)."""
        event.start = parsed.start
        event.end = parsed.end
        event.category = self.categories[parsed.category_name]
        event.title = parsed.title
        event.subject = None
        event.lesson_id = None
        event.room = None

        if parsed.subject_name:
            subject = self.subjects.get(parsed.subject_name)
            if subject is not None:
                event.subject = subject
                lesson_id = self.lessons.get((subject.id, parsed.lesson_name)) if parsed.lesson_name else None
                if lesson_id is not None:
                    event.lesson_id = lesson_id
                elif parsed.lesson_name:
                    event.title = parsed.lesson_name
            else:
                parts = [parsed.subject_name]
                if parsed.lesson_name:
                    parts.append(parsed.lesson_name)
                event.title = " - ".join(parts)

        if parsed.location:
            room = self.rooms.get(parsed.location)
            if room:
                event.room = room

    # ------------------------------------------------------------------
    # Diff helpers
    # ------------------------------------------------------------------

    def _apply_event_diff(
        self,
        keyed_parsed: dict[IcsKey, ParsedEvent],
        existing_events: dict[IcsKey, Event],
    ) -> tuple[list[IcsKey], dict[IcsKey, Event]]:
        """Delete/update/create Event rows. Returns (matched_keys, created_key_map)."""
        incoming_keys = set(keyed_parsed)
        existing_keys = set(existing_events)

        to_delete_ids = [existing_events[k].id for k in existing_keys - incoming_keys]
        if to_delete_ids:
            Event.objects.filter(id__in=to_delete_ids).delete()

        _update_fields = ["start", "end", "title", "category_id", "room_id", "subject_id", "lesson_id"]
        matched_keys: list[IcsKey] = []
        events_to_update: list[Event] = []
        for key in existing_keys & incoming_keys:  # set intersection, order doesn't matter for updates
            event = existing_events[key]
            before = {f: getattr(event, f) for f in _update_fields}
            self._apply_parsed_to_event(event, keyed_parsed[key])
            matched_keys.append(key)
            if any(getattr(event, f) != before[f] for f in _update_fields):
                events_to_update.append(event)
        if events_to_update:
            Event.objects.bulk_update(events_to_update, fields=_update_fields)

        to_create_keys = incoming_keys - existing_keys
        new_events: list[Event] = []
        for key, parsed in keyed_parsed.items():
            if key not in to_create_keys:
                continue
            event = Event(ics_uid=key[0], ics_recurrence_id=parsed.recurrence_id)
            self._apply_parsed_to_event(event, parsed)
            new_events.append(event)
        if new_events:
            Event.objects.bulk_create(new_events)

        created_key_map = {_ics_key(e.ics_uid, e.ics_recurrence_id): e for e in new_events}
        return matched_keys, created_key_map

    def _apply_attendee_diff(
        self,
        keyed_parsed: dict[IcsKey, ParsedEvent],
        touched_events: dict[IcsKey, Event],
    ) -> None:
        """Sync EventAttendee rows for touched events using two bulk statements."""
        touched_ids = [e.id for e in touched_events.values()]

        existing_attendees: dict[object, set[int]] = {}
        for event_id, class_id in EventAttendee.objects.filter(event_id__in=touched_ids).values_list(
            "event_id", "attendee_class_id"
        ):
            existing_attendees.setdefault(event_id, set()).add(class_id)

        to_remove_q = Q()
        to_add: list[EventAttendee] = []
        for key, event in touched_events.items():
            parsed = keyed_parsed[key]
            desired_class_ids = {
                self.email_to_class_id[email] for email in parsed.attendee_emails if email in self.email_to_class_id
            }
            current_class_ids = existing_attendees.get(event.id, set())
            for class_id in current_class_ids - desired_class_ids:
                to_remove_q |= Q(event_id=event.id, attendee_class_id=class_id)
            to_add.extend(
                EventAttendee(event=event, attendee_class_id=class_id)
                for class_id in desired_class_ids - current_class_ids
            )

        if to_remove_q:
            EventAttendee.objects.filter(to_remove_q).delete()
        if to_add:
            EventAttendee.objects.bulk_create(to_add)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @transaction.atomic
    def load(self, categories: dict[str, EventCategory]) -> None:
        """Diff ICS events against the DB and apply inserts/updates/deletes in bulk."""
        self.categories = categories
        self._ensure_categories()
        self._fetch_all()
        self._ensure_rooms()

        keyed_parsed: dict[IcsKey, ParsedEvent] = {}
        for p in self.parsed_events:
            if p.uid is None:
                logger.warning("Skipping ICS event without UID: %s %s", p.start, p.title or p.category_name)
                continue
            keyed_parsed[_ics_key(p.uid, p.recurrence_id)] = p

        existing_events: dict[IcsKey, Event] = {
            _ics_key(e.ics_uid, e.ics_recurrence_id): e
            for e in Event.objects.exclude(ics_uid="").select_related("category", "room", "subject", "lesson")
        }

        matched_keys, created_key_map = self._apply_event_diff(keyed_parsed, existing_events)

        touched_events: dict[IcsKey, Event] = {
            **{k: existing_events[k] for k in matched_keys},
            **created_key_map,
        }
        if touched_events:
            self._apply_attendee_diff(keyed_parsed, touched_events)


def load_ical_events(ical_events: list[icalparser.Event]) -> None:
    """Parse and import ICS events into the database."""
    categories = {cat.name: cat for cat in EventCategory.objects.all()}
    has_lesson_names = {name for name, cat in categories.items() if cat.has_lesson}

    parsed_events = parse_ical_events(ical_events, has_lesson_names)
    ICSImporter(parsed_events).load(categories)


def load_events() -> None:
    """Load events from the ICS file on disk into the database."""
    if not os.path.isfile(settings.CALENDARS_PATH):
        return

    with open(settings.CALENDARS_PATH) as f:
        data = f.read()
    load_ical_events(convert_events_to_ical(data))

"""Presentation helpers for the /ai/ templates.

Timestamps are stored as UTC ISO-8601 because that is the right thing to store. It is not the
right thing to show a staff member, who is standing in Asia/Jerusalem looking at when someone
changed the egress ceiling, so the conversion happens here at the edge rather than in the store.
"""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def when(value: str, time_zone: str) -> str:
    """Render a stored UTC timestamp in the course's own time zone.

    Anything unparseable is returned unchanged: a log entry with a surprising timestamp should
    still show whatever was recorded rather than disappear behind an error.
    """
    if not value:
        return "—"
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return value
    try:
        zone = ZoneInfo(time_zone)
    except (ZoneInfoNotFoundError, ValueError):
        return moment.strftime("%d %b %Y, %H:%M")
    return moment.astimezone(zone).strftime("%d %b %Y, %H:%M")

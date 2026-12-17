"""Ingest polling: resumable, idempotent, and never a trigger in this phase."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest

from hive_ai.hive.readonly_db import AssignmentChange
from hive_ai.ingest.poller import STREAM_ASSIGNMENTS, AssignmentPoller, Watermarks
from hive_ai.store import db


class FakeDatabase:
    """A read-only Hive database with a scripted set of changes."""

    def __init__(self, changes: list[AssignmentChange]) -> None:
        self._changes = changes
        self.calls: list[datetime] = []

    def assignments_changed_since(self, watermark: datetime, limit: int = 500) -> list[AssignmentChange]:
        self.calls.append(watermark)
        return [change for change in self._changes if change.last_updated > watermark][:limit]


def _change(assignment_id: int, minute: int) -> AssignmentChange:
    return AssignmentChange(
        assignment_id=assignment_id,
        hanich_id=7,
        exercise_id=5,
        assignment_status=3,
        last_updated=datetime(2026, 8, 15, 12, minute, tzinfo=UTC),
        submission_count=1,
        total_check_count=1,
        manual_check_count=0,
    )


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    conn = db.connect(":memory:")
    yield conn
    conn.close()


def test_first_poll_reads_from_the_epoch(connection: sqlite3.Connection) -> None:
    database = FakeDatabase([_change(1, 0), _change(2, 1)])
    poller = AssignmentPoller(connection, database)  # type: ignore[arg-type]
    assert poller.poll_once() == 2
    assert database.calls[0].year == 1970


def test_watermark_advances_so_a_restart_resumes(connection: sqlite3.Connection) -> None:
    database = FakeDatabase([_change(1, 0), _change(2, 1)])
    poller = AssignmentPoller(connection, database)  # type: ignore[arg-type]
    poller.poll_once()

    assert Watermarks(connection).get(STREAM_ASSIGNMENTS) == datetime(2026, 8, 15, 12, 1, tzinfo=UTC)
    assert poller.poll_once() == 0


def test_replayed_event_is_recorded_once(connection: sqlite3.Connection) -> None:
    """A rewound watermark must not double-record the same observation."""
    database = FakeDatabase([_change(1, 0)])
    poller = AssignmentPoller(connection, database)  # type: ignore[arg-type]
    assert poller.poll_once() == 1

    Watermarks(connection).set(STREAM_ASSIGNMENTS, datetime(1970, 1, 1, tzinfo=UTC))
    assert poller.poll_once() == 0


def test_status_reports_never_polled_before_the_first_pass(connection: sqlite3.Connection) -> None:
    database = FakeDatabase([])
    poller = AssignmentPoller(connection, database)  # type: ignore[arg-type]
    assert poller.status()["watermark"] == "never polled"

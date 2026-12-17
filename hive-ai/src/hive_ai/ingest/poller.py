"""Polling ingest over Hive's read-only database.

Polling on ``last_updated`` is deliberately the starting point rather than logical
replication. A replication slot retains WAL while the sidecar is down and can fill Hive's
disk; a missed poll just catches up. Replication is the upgrade path if polling proves too
slow, and the publication already exists when that day comes.

The poller observes and records; it triggers nothing. AI budget refresh is driven by Hive's
explicit, persisted re-run-autocheck action and is verified synchronously on the check path.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime

from hive_ai.hive.readonly_db import AssignmentChange, ReadOnlyHiveDatabase

STREAM_ASSIGNMENTS = "assignments.last_updated"
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


class Watermarks:
    """Persisted poll positions, so a restart resumes instead of replaying."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Wrap an open state database."""
        self._connection = connection

    def get(self, stream: str) -> datetime:
        """Return a stream's position, defaulting to the epoch."""
        row = self._connection.execute(
            "SELECT position FROM ingest_watermarks WHERE stream = ?",
            (stream,),
        ).fetchone()
        if row is None:
            return _EPOCH
        return datetime.fromisoformat(str(row["position"]))

    def set(self, stream: str, position: datetime) -> None:
        """Advance a stream's position."""
        self._connection.execute(
            "INSERT INTO ingest_watermarks (stream, position, updated_at) VALUES (?, ?, ?)"
            " ON CONFLICT(stream) DO UPDATE SET position = excluded.position,"
            " updated_at = excluded.updated_at",
            (stream, position.isoformat(), datetime.now(UTC).isoformat()),
        )


class AssignmentPoller:
    """One poll pass over assignments that changed since the last watermark."""

    def __init__(self, connection: sqlite3.Connection, database: ReadOnlyHiveDatabase) -> None:
        """Wrap the state database and a read-only Hive database."""
        self._connection = connection
        self._database = database
        self._watermarks = Watermarks(connection)

    def _record(self, change: AssignmentChange) -> bool:
        """Record one observation. Returns False when it was already seen."""
        natural_key = f"assignment:{change.assignment_id}:{change.last_updated.isoformat()}"
        summary = (
            f"assignment {change.assignment_id} for hanich {change.hanich_id} "
            f"status={change.assignment_status} submissions={change.submission_count} "
            f"checks={change.total_check_count} human={change.manual_check_count}"
        )
        try:
            self._connection.execute(
                "INSERT INTO observed_events (stream, natural_key, observed_at, summary) VALUES (?, ?, ?, ?)",
                (STREAM_ASSIGNMENTS, natural_key, datetime.now(UTC).isoformat(), summary),
            )
        except sqlite3.IntegrityError:
            return False
        return True

    def poll_once(self, limit: int = 500) -> int:
        """Run one poll pass and return how many new events were recorded."""
        watermark = self._watermarks.get(STREAM_ASSIGNMENTS)
        changes = self._database.assignments_changed_since(watermark, limit=limit)
        recorded = 0
        for change in changes:
            if self._record(change):
                recorded += 1
        if changes:
            self._watermarks.set(STREAM_ASSIGNMENTS, changes[-1].last_updated)
        return recorded

    def status(self) -> dict[str, str]:
        """Return a small status view for the /ai/ dashboard."""
        watermark = self._watermarks.get(STREAM_ASSIGNMENTS)
        row = self._connection.execute(
            "SELECT COUNT(*) AS total FROM observed_events WHERE stream = ?",
            (STREAM_ASSIGNMENTS,),
        ).fetchone()
        return {
            "stream": STREAM_ASSIGNMENTS,
            "watermark": "never polled" if watermark == _EPOCH else watermark.isoformat(),
            "observed_events": str(int(row["total"])),
        }

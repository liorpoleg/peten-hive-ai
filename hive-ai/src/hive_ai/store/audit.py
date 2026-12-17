"""Audit log and the unhelpful flag.

Every AI action, who triggered it, and how far the data travelled. Staff will ask, and it is
also the dataset that improves prompts, which beats a regenerate button.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime

from hive_ai.egress import EgressClass


@dataclass(frozen=True, slots=True)
class AuditEntry:
    """One recorded action."""

    id: int
    at: str
    actor: str
    action: str
    subject: str
    detail: str
    egress_class: str


@dataclass(frozen=True, slots=True)
class FeedbackFlag:
    """A checker's judgement on one AI output."""

    output_ref: str
    helpful: bool
    note: str
    actor: str
    at: str


class AuditLog:
    """Append-only record of what the sidecar did and who asked for it."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Wrap an open state database."""
        self._connection = connection

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    def record(
        self,
        *,
        actor: str,
        action: str,
        subject: str = "",
        detail: str = "",
        egress_class: EgressClass | None = None,
    ) -> None:
        """Append one entry.

        ``egress_class`` records how far data travelled for this action; configuration changes
        and other local actions record ``none``.
        """
        self._connection.execute(
            "INSERT INTO audit_log (at, actor, action, subject, detail, egress_class) VALUES (?, ?, ?, ?, ?, ?)",
            (
                self._now(),
                actor,
                action,
                subject,
                detail,
                egress_class.wire_name if egress_class is not None else "none",
            ),
        )

    def recent(self, limit: int = 100) -> list[AuditEntry]:
        """Return the most recent entries, newest first."""
        rows = self._connection.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            AuditEntry(
                id=int(row["id"]),
                at=str(row["at"]),
                actor=str(row["actor"]),
                action=str(row["action"]),
                subject=str(row["subject"]),
                detail=str(row["detail"]),
                egress_class=str(row["egress_class"]),
            )
            for row in rows
        ]

    def count(self) -> int:
        """Return how many entries the log holds."""
        row = self._connection.execute("SELECT COUNT(*) AS total FROM audit_log").fetchone()
        return int(row["total"])


class FeedbackStore:
    """The unhelpful flag: one row per AI output, no Hive change, no retry path."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Wrap an open state database."""
        self._connection = connection

    def flag(self, *, output_ref: str, helpful: bool, note: str, actor: str) -> None:
        """Record or update a checker's judgement on one output."""
        self._connection.execute(
            "INSERT INTO feedback_flags (output_ref, helpful, note, actor, at) VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT(output_ref) DO UPDATE SET helpful = excluded.helpful,"
            " note = excluded.note, actor = excluded.actor, at = excluded.at",
            (output_ref, int(helpful), note, actor, datetime.now(UTC).isoformat()),
        )

    def recent(self, limit: int = 100) -> list[FeedbackFlag]:
        """Return the most recent flags, newest first."""
        rows = self._connection.execute(
            "SELECT * FROM feedback_flags ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            FeedbackFlag(
                output_ref=str(row["output_ref"]),
                helpful=bool(row["helpful"]),
                note=str(row["note"]),
                actor=str(row["actor"]),
                at=str(row["at"]),
            )
            for row in rows
        ]

    def unhelpful_count(self) -> int:
        """Return how many outputs were marked unhelpful."""
        row = self._connection.execute(
            "SELECT COUNT(*) AS total FROM feedback_flags WHERE helpful = 0",
        ).fetchone()
        return int(row["total"])

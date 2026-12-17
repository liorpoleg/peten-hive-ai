"""Durable, idempotent storage for generated help-reply drafts."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime

from hive_ai.store.db import transaction

STATUS_PENDING = "pending"
STATUS_READY = "ready"
STATUS_FAILED = "failed"


@dataclass(frozen=True, slots=True)
class HelpReplyDraft:
    """One draft or the durable record of an attempted draft."""

    output_ref: str
    help_id: int
    assignment_id: int
    context_hash: str
    status: str
    content: str
    failure_reason: str
    requested_by: str
    model: str
    egress_class: str


@dataclass(frozen=True, slots=True)
class DraftReservation:
    """A cached/in-progress record or permission to call the model once."""

    draft: HelpReplyDraft
    should_generate: bool
    reason: str


class HelpReplyDraftStore:
    """Atomically claim one provider call per unchanged help-thread context."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Wrap the sidecar's durable SQLite connection."""
        self._connection = connection

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _row(row: sqlite3.Row) -> HelpReplyDraft:
        return HelpReplyDraft(
            output_ref=str(row["output_ref"]),
            help_id=int(row["help_id"]),
            assignment_id=int(row["assignment_id"]),
            context_hash=str(row["context_hash"]),
            status=str(row["status"]),
            content=str(row["content"]),
            failure_reason=str(row["failure_reason"]),
            requested_by=str(row["requested_by"]),
            model=str(row["model"]),
            egress_class=str(row["egress_class"]),
        )

    def _by_hash(self, context_hash: str) -> HelpReplyDraft | None:
        row = self._connection.execute(
            "SELECT * FROM help_reply_drafts WHERE context_hash = ?",
            (context_hash,),
        ).fetchone()
        return self._row(row) if row is not None else None

    def reserve(
        self,
        *,
        help_id: int,
        assignment_id: int,
        context_hash: str,
        output_ref: str,
        actor: str,
    ) -> DraftReservation:
        """Return a cache record or atomically claim one staff-triggered generation."""
        with transaction(self._connection):
            existing = self._by_hash(context_hash)
            if existing is not None:
                if existing.status == STATUS_FAILED:
                    now = self._now()
                    self._connection.execute(
                        "UPDATE help_reply_drafts SET status = ?, content = '', failure_reason = '', "
                        "requested_by = ?, model = '', egress_class = '', created_at = ?, completed_at = '' "
                        "WHERE context_hash = ? AND status = ?",
                        (STATUS_PENDING, actor, now, context_hash, STATUS_FAILED),
                    )
                    retried = self._by_hash(context_hash)
                    if retried is None:
                        msg = "Draft reservation disappeared before retry"
                        raise RuntimeError(msg)
                    return DraftReservation(draft=retried, should_generate=True, reason="retried")
                return DraftReservation(
                    draft=existing,
                    should_generate=False,
                    reason=existing.status,
                )

            now = self._now()
            self._connection.execute(
                "INSERT INTO help_reply_drafts "
                "(output_ref, help_id, assignment_id, context_hash, status, requested_by, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (output_ref, help_id, assignment_id, context_hash, STATUS_PENDING, actor, now),
            )
            stored_draft = self._by_hash(context_hash)
            if stored_draft is None:
                msg = "Draft reservation disappeared before generation"
                raise RuntimeError(msg)
            return DraftReservation(
                draft=stored_draft,
                should_generate=True,
                reason="reserved",
            )

    def complete(self, output_ref: str, *, content: str, model: str, egress_class: str) -> HelpReplyDraft:
        """Persist a successful provider answer."""
        self._connection.execute(
            "UPDATE help_reply_drafts SET status = ?, content = ?, model = ?, egress_class = ?, completed_at = ? "
            "WHERE output_ref = ?",
            (STATUS_READY, content, model, egress_class, self._now(), output_ref),
        )
        row = self._connection.execute("SELECT * FROM help_reply_drafts WHERE output_ref = ?", (output_ref,)).fetchone()
        if row is None:
            msg = "Draft disappeared while completing generation"
            raise RuntimeError(msg)
        return self._row(row)

    def fail(self, output_ref: str, reason: str, *, egress_class: str = "") -> HelpReplyDraft:
        """Persist a safe failure that a later explicit staff click may retry."""
        self._connection.execute(
            "UPDATE help_reply_drafts SET status = ?, failure_reason = ?, egress_class = ?, completed_at = ? "
            "WHERE output_ref = ?",
            (STATUS_FAILED, reason, egress_class, self._now(), output_ref),
        )
        row = self._connection.execute("SELECT * FROM help_reply_drafts WHERE output_ref = ?", (output_ref,)).fetchone()
        if row is None:
            msg = "Draft disappeared while recording generation failure"
            raise RuntimeError(msg)
        return self._row(row)

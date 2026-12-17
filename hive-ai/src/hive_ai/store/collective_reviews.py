"""Durable cache and idempotency records for staff-reviewed cohort grading."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True, slots=True)
class StoredCollectivePreview:
    """One generated preview, without retaining the source submissions."""

    preview_id: str
    exercise_id: int
    source_hash: str
    relative_weight: int
    rubrics: list[dict[str, Any]]
    generation: list[dict[str, Any]]
    results: list[dict[str, Any]]
    model: str
    egress_class: str
    input_tokens: int | None
    output_tokens: int | None
    applied: bool


class CollectiveReviewStore:
    """Cache model output and make posting a preview retry-safe."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Wrap the sidecar's durable SQLite connection."""
        self._connection = connection

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    @staticmethod
    def _decode(row: sqlite3.Row) -> StoredCollectivePreview:
        return StoredCollectivePreview(
            preview_id=str(row["preview_id"]),
            exercise_id=int(row["exercise_id"]),
            source_hash=str(row["source_hash"]),
            relative_weight=int(row["relative_weight"]),
            rubrics=json.loads(str(row["rubrics_json"])),
            generation=json.loads(str(row["generation_json"])),
            results=json.loads(str(row["results_json"])),
            model=str(row["model"]),
            egress_class=str(row["egress_class"]),
            input_tokens=int(row["input_tokens"]) if row["input_tokens"] is not None else None,
            output_tokens=int(row["output_tokens"]) if row["output_tokens"] is not None else None,
            applied=bool(row["applied_at"]),
        )

    def get(self, preview_id: str) -> StoredCollectivePreview | None:
        """Return a preview by its unguessable id."""
        row = self._connection.execute(
            "SELECT * FROM collective_review_previews WHERE preview_id = ?",
            (preview_id,),
        ).fetchone()
        return self._decode(row) if row is not None else None

    def latest_for_source(self, source_hash: str) -> StoredCollectivePreview | None:
        """Return the newest preview produced from an unchanged cohort."""
        row = self._connection.execute(
            "SELECT * FROM collective_review_previews WHERE source_hash = ? "
            "ORDER BY created_at DESC LIMIT 1",
            (source_hash,),
        ).fetchone()
        return self._decode(row) if row is not None else None

    def save(  # noqa: PLR0913 - persistence keeps the stored record explicit
        self,
        *,
        preview_id: str,
        exercise_id: int,
        source_hash: str,
        relative_weight: int,
        rubrics: list[dict[str, Any]],
        generation: list[dict[str, Any]],
        results: list[dict[str, Any]],
        model: str,
        egress_class: str,
        input_tokens: int | None,
        output_tokens: int | None,
        actor: str,
    ) -> StoredCollectivePreview:
        """Persist a validated preview and its provider accounting."""
        self._connection.execute(
            "INSERT INTO collective_review_previews "
            "(preview_id, exercise_id, source_hash, relative_weight, rubrics_json, generation_json, "
            "results_json, model, egress_class, input_tokens, output_tokens, requested_by, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                preview_id,
                exercise_id,
                source_hash,
                relative_weight,
                json.dumps(rubrics, ensure_ascii=False, separators=(",", ":")),
                json.dumps(generation, ensure_ascii=False, separators=(",", ":")),
                json.dumps(results, ensure_ascii=False, separators=(",", ":")),
                model,
                egress_class,
                input_tokens,
                output_tokens,
                actor,
                self._now(),
            ),
        )
        stored = self.get(preview_id)
        if stored is None:
            msg = "Collective preview disappeared while being stored"
            raise RuntimeError(msg)
        return stored

    def posted_assignments(self, preview_id: str) -> set[int]:
        """Return assignment ids already posted for an interrupted apply operation."""
        rows = self._connection.execute(
            "SELECT assignment_id FROM collective_review_posts WHERE preview_id = ?",
            (preview_id,),
        ).fetchall()
        return {int(row["assignment_id"]) for row in rows}

    def record_post(self, preview_id: str, assignment_id: int, response_id: int) -> None:
        """Record one successful Hive response creation idempotently."""
        self._connection.execute(
            "INSERT OR IGNORE INTO collective_review_posts "
            "(preview_id, assignment_id, response_id, posted_at) VALUES (?, ?, ?, ?)",
            (preview_id, assignment_id, response_id, self._now()),
        )

    def mark_applied(self, preview_id: str) -> None:
        """Mark the preview complete after every assignment was posted."""
        self._connection.execute(
            "UPDATE collective_review_previews SET applied_at = ? WHERE preview_id = ?",
            (self._now(), preview_id),
        )

from __future__ import annotations

from hive_ai.store import db
from hive_ai.store.collective_reviews import CollectiveReviewStore


def test_preview_cache_and_apply_journal_are_durable_and_idempotent() -> None:
    connection = db.connect(":memory:")
    store = CollectiveReviewStore(connection)
    preview = store.save(
        preview_id="collective:test-preview",
        exercise_id=9,
        source_hash="source",
        relative_weight=35,
        rubrics=[{"field_id": 41}],
        generation=[{"assignment_id": 10, "rubrics": []}],
        results=[{"assignment_id": 10, "rubrics": []}],
        model="model",
        egress_class="in_cluster",
        input_tokens=12,
        output_tokens=4,
        actor="segel1",
    )

    assert store.latest_for_source("source") == preview
    store.record_post(preview.preview_id, 10, 900)
    store.record_post(preview.preview_id, 10, 900)
    assert store.posted_assignments(preview.preview_id) == {10}
    store.mark_applied(preview.preview_id)
    assert store.get(preview.preview_id).applied is True  # type: ignore[union-attr]
    connection.close()

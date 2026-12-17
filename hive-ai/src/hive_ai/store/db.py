"""SQLite state for the sidecar.

The ledger is load-bearing, so state is durable and every write that could be replayed has a
natural key with a UNIQUE constraint behind it. Ingest restarts and duplicate events are
expected, not exceptional.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

SCHEMA_VERSION = 4
_IDENTITY_SCHEMA_VERSION = 2

_SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER NOT NULL
);

-- Feature toggles, quota values and provider configuration, as edited in /ai/.
CREATE TABLE IF NOT EXISTS settings (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    updated_by TEXT NOT NULL
);

-- The one prompt layer with no home in Hive's schema: a markdown persona per program.
CREATE TABLE IF NOT EXISTS personas (
    program_id   INTEGER PRIMARY KEY,
    program_name TEXT NOT NULL,
    markdown     TEXT NOT NULL,
    updated_at   TEXT NOT NULL,
    updated_by   TEXT NOT NULL
);

-- Per-task base prompts. Staff own tone and pedagogy; they cannot own the invariants.
CREATE TABLE IF NOT EXISTS prompts (
    task       TEXT PRIMARY KEY,
    markdown   TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    updated_by TEXT NOT NULL
);

-- Budget granted against one assignment. grant_key makes a replayed event a no-op.
CREATE TABLE IF NOT EXISTS budget_grants (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    assignment_id INTEGER NOT NULL,
    grant_key     TEXT NOT NULL UNIQUE,
    amount        INTEGER NOT NULL,
    reason        TEXT NOT NULL,
    granted_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS budget_grants_assignment ON budget_grants (assignment_id);

-- Budget spent against one assignment by any feature: the cross-feature ledger.
CREATE TABLE IF NOT EXISTS budget_spends (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    assignment_id   INTEGER NOT NULL,
    feature         TEXT NOT NULL,
    spend_key       TEXT NOT NULL UNIQUE,
    hanich_id       INTEGER NOT NULL,
    spent_at        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS budget_spends_assignment ON budget_spends (assignment_id);

-- Every AI action, who triggered it, and how far the data travelled.
CREATE TABLE IF NOT EXISTS audit_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    at           TEXT NOT NULL,
    actor        TEXT NOT NULL,
    action       TEXT NOT NULL,
    subject      TEXT NOT NULL,
    detail       TEXT NOT NULL,
    egress_class TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS audit_log_at ON audit_log (at DESC);

-- The cheap feedback signal that replaces a regenerate button.
CREATE TABLE IF NOT EXISTS feedback_flags (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    output_ref TEXT NOT NULL UNIQUE,
    helpful    INTEGER NOT NULL,
    note       TEXT NOT NULL,
    actor      TEXT NOT NULL,
    at         TEXT NOT NULL
);

-- A generated draft is durable solely to make a retried browser request safe. Raw prompts and
-- uploaded bytes never enter this table.
CREATE TABLE IF NOT EXISTS help_reply_drafts (
    output_ref     TEXT PRIMARY KEY,
    help_id        INTEGER NOT NULL,
    assignment_id  INTEGER NOT NULL,
    context_hash   TEXT NOT NULL UNIQUE,
    status         TEXT NOT NULL,
    content        TEXT NOT NULL DEFAULT '',
    failure_reason TEXT NOT NULL DEFAULT '',
    requested_by   TEXT NOT NULL,
    model          TEXT NOT NULL DEFAULT '',
    egress_class   TEXT NOT NULL DEFAULT '',
    created_at     TEXT NOT NULL,
    completed_at   TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS help_reply_drafts_help ON help_reply_drafts (help_id, created_at DESC);

-- Staff-triggered cohort rubric previews. Student source is represented only by a hash; the
-- durable payload contains the model's proposed staff-only rubric values and explanations.
CREATE TABLE IF NOT EXISTS collective_review_previews (
    preview_id       TEXT PRIMARY KEY,
    exercise_id      INTEGER NOT NULL,
    source_hash      TEXT NOT NULL,
    relative_weight  INTEGER NOT NULL,
    rubrics_json     TEXT NOT NULL,
    generation_json  TEXT NOT NULL,
    results_json     TEXT NOT NULL,
    model             TEXT NOT NULL,
    egress_class      TEXT NOT NULL,
    input_tokens      INTEGER,
    output_tokens     INTEGER,
    requested_by      TEXT NOT NULL,
    created_at        TEXT NOT NULL,
    applied_at        TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS collective_review_source
ON collective_review_previews (source_hash, created_at DESC);

-- Applying a preview is retry-safe per assignment. A partial network failure can be resumed
-- without posting a second staff-only rubric response to assignments that already succeeded.
CREATE TABLE IF NOT EXISTS collective_review_posts (
    preview_id    TEXT NOT NULL,
    assignment_id INTEGER NOT NULL,
    response_id   INTEGER NOT NULL,
    posted_at     TEXT NOT NULL,
    PRIMARY KEY (preview_id, assignment_id),
    FOREIGN KEY (preview_id) REFERENCES collective_review_previews(preview_id)
);

-- Poll watermarks, so a restart resumes rather than replays from the beginning.
CREATE TABLE IF NOT EXISTS ingest_watermarks (
    stream     TEXT PRIMARY KEY,
    position   TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- What ingest has seen. natural_key makes re-observation idempotent.
CREATE TABLE IF NOT EXISTS observed_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    stream      TEXT NOT NULL,
    natural_key TEXT NOT NULL UNIQUE,
    observed_at TEXT NOT NULL,
    summary     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS observed_events_observed_at ON observed_events (observed_at DESC);
"""


def connect(path: Path | str) -> sqlite3.Connection:
    """Open the state database, creating and migrating it if needed."""
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA foreign_keys=ON")
    connection.executescript(_SCHEMA)
    stored = connection.execute("SELECT version FROM schema_version").fetchone()
    if stored is None:
        connection.execute("INSERT INTO schema_version (version) VALUES (?)", (SCHEMA_VERSION,))
    else:
        version = int(stored["version"])
        if version < _IDENTITY_SCHEMA_VERSION:
            connection.execute("ALTER TABLE budget_spends RENAME COLUMN hanich_username TO hanich_id")
        if version < SCHEMA_VERSION:
            connection.execute("UPDATE schema_version SET version = ?", (SCHEMA_VERSION,))
    return connection


@contextmanager
def transaction(connection: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Run a block inside one immediate transaction.

    IMMEDIATE takes the write lock up front, so a concurrent spend cannot read a remaining
    balance that another writer is about to consume.
    """
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield connection
    except Exception:
        connection.execute("ROLLBACK")
        raise
    connection.execute("COMMIT")

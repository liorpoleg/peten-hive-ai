"""Read-only Postgres access through Hive's existing grafanareader role.

Reads only. Every write goes through the REST API, because the API is the contract that
survives a Hive upgrade and the schema is not. The role itself enforces this: grafanareader
holds pg_read_all_data and nothing more.

Response types are stored as human-readable strings in this column, not as integers. Verified
against the running instance: Submission, Work In Progress, Comment, AutoCheck, Done, Redo.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import psycopg
from psycopg.rows import dict_row

# Hive's own machine-versus-human discriminator, hardcoded in assignments/receivers.py.
AUTOCHECK_SERVICE_USERNAME = "autocheck"
AUTOCHECK_RUN_TRIGGER_INITIAL = "initial"
AUTOCHECK_RUN_TRIGGER_MANUAL = "manual_rerun"

RESPONSE_TYPE_SUBMISSION = "Submission"
RESPONSE_TYPE_WORK_IN_PROGRESS = "Work In Progress"
RESPONSE_TYPE_COMMENT = "Comment"
RESPONSE_TYPE_AUTOCHECK = "AutoCheck"
RESPONSE_TYPE_DONE = "Done"
RESPONSE_TYPE_REDO = "Redo"

RESPONSE_TYPES = frozenset(
    {
        RESPONSE_TYPE_SUBMISSION,
        RESPONSE_TYPE_WORK_IN_PROGRESS,
        RESPONSE_TYPE_COMMENT,
        RESPONSE_TYPE_AUTOCHECK,
        RESPONSE_TYPE_DONE,
        RESPONSE_TYPE_REDO,
    }
)

# Reviewed columns returned by the grafanareader path. Keep this list narrow: the
# role bypasses DRF clearance and must never become a second user-data API.
READONLY_COLUMN_ALLOWLIST = frozenset(
    {
        "assignment_id",
        "hanich_id",
        "exercise_id",
        "assignment_status",
        "last_updated",
        "submission_count",
        "total_check_count",
        "manual_check_count",
        "id",
        # Curriculum names, for the persona lookup and the prompt's context header. These name
        # course objects, never people, which is why they can be added to a list this narrow.
        "program_id",
        "program_name",
        "subject_name",
        "module_name",
        "exercise_name",
        # Staff-authored exercise configuration: the Assignment Service's repository description
        # and an optional review-spec path, plus the exercise's staff brief for the reviewer.
        "on_creation_data",
        "segel_brief",
        # Used only to derive the hanich's GitLab repository path. Never placed in a prompt,
        # never rendered, never returned by any route.
        "hanich_username",
    }
)


@dataclass(frozen=True, slots=True)
class Program:
    """One curriculum program, which is the scope an AI persona is authored for."""

    id: int
    name: str


@dataclass(frozen=True, slots=True)
class ExerciseContext:
    """Where one assignment's exercise sits in the curriculum.

    Resolved from the assignment id rather than taken from the caller. An autocheck container is
    an unprivileged caller holding a shared token, so which hanich and which program a check is
    about must be established here, not asserted there.
    """

    program_id: int
    program_name: str
    subject_name: str
    module_name: str
    exercise_name: str
    hanich_id: int
    on_creation_data: Mapping[str, Any] = field(default_factory=dict)
    segel_brief: str = ""
    #: Only for deriving the GitLab repository path; must never reach a prompt or a response.
    hanich_username: str = ""


@dataclass(frozen=True, slots=True)
class AssignmentChange:
    """One assignment observed as changed since the last poll."""

    assignment_id: int
    hanich_id: int
    exercise_id: int
    assignment_status: int
    last_updated: datetime
    submission_count: int
    total_check_count: int
    manual_check_count: int


class ReadOnlyHiveDatabase:
    """Analytical reads over Hive's tables. Never writes."""

    def __init__(self, dsn: str) -> None:
        """Store the connection string; connections are opened per query."""
        self._dsn = dsn

    def _query(self, sql: str, parameters: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        with psycopg.connect(self._dsn, row_factory=dict_row) as connection:
            connection.read_only = True
            with connection.cursor() as cursor:
                cursor.execute(sql, parameters)
                return list(cursor.fetchall())

    def check(self) -> bool:
        """Return True when the read-only role can reach the database."""
        try:
            self._query("SELECT 1 AS ok")
        except psycopg.Error:
            return False
        return True

    def programs(self) -> list[Program]:
        """List programs, so the persona editor can offer one page per program."""
        rows = self._query("SELECT id, name FROM course_program ORDER BY id")
        return [Program(id=int(row["id"]), name=str(row["name"])) for row in rows]

    def assignments_changed_since(self, watermark: datetime, limit: int = 500) -> list[AssignmentChange]:
        """Return assignments whose last_updated has moved past the watermark.

        Polling on last_updated is the safe ingest: a replication slot retains WAL and can fill
        a disk if the sidecar is down, while a missed poll simply catches up on the next pass.
        Logical replication is the upgrade path if polling proves too slow, not the starting
        point.
        """
        rows = self._query(
            """
            SELECT a.id                AS assignment_id,
                   u.id                AS hanich_id,
                   a.exercise_id       AS exercise_id,
                   a.assignment_status AS assignment_status,
                   a.last_updated      AS last_updated,
                   a.submission_count  AS submission_count,
                   a.total_check_count AS total_check_count,
                   a.manual_check_count AS manual_check_count
            FROM assignments_assignment a
            JOIN management_courseuser u ON u.id = a.user_id
            WHERE a.last_updated > %s
            ORDER BY a.last_updated ASC
            LIMIT %s
            """,
            (watermark, limit),
        )
        return [
            AssignmentChange(
                assignment_id=int(row["assignment_id"]),
                hanich_id=int(row["hanich_id"]),
                exercise_id=int(row["exercise_id"]),
                assignment_status=int(row["assignment_status"]),
                last_updated=row["last_updated"],
                submission_count=int(row["submission_count"]),
                total_check_count=int(row["total_check_count"]),
                manual_check_count=int(row["manual_check_count"]),
            )
            for row in rows
        ]

    def exercise_context(self, assignment_id: int) -> ExerciseContext | None:
        """Resolve one assignment to its hanich and its place in the curriculum.

        The persona is authored per program, and an autocheck container has no idea which program
        it is running inside -- it knows an assignment id and nothing else. Walking the chain here
        also means the hanich the budget is charged to is read from Hive rather than claimed by
        the caller, which matters because the caller is an unprivileged container holding a token
        shared by every course.

        Returns None for an assignment that does not exist, which the caller reports as a refusal
        rather than treating as an error: a container racing a deleted assignment is not a fault.
        """
        rows = self._query(
            """
            SELECT p.id   AS program_id,
                   p.name AS program_name,
                   s.name AS subject_name,
                   m.name AS module_name,
                   e.name AS exercise_name,
                   e.on_creation_data AS on_creation_data,
                   e.segel_brief AS segel_brief,
                   a.user_id AS hanich_id,
                   u.username AS hanich_username
            FROM assignments_assignment a
            JOIN management_courseuser u ON u.id = a.user_id
            JOIN course_exercise e ON e.id = a.exercise_id
            JOIN course_module   m ON m.id = e.parent_module_id
            JOIN course_subject  s ON s.id = m.parent_subject_id
            JOIN course_program  p ON p.id = s.parent_program_id
            WHERE a.id = %s
            """,
            (assignment_id,),
        )
        if not rows:
            return None
        row = rows[0]
        return ExerciseContext(
            program_id=int(row["program_id"]),
            program_name=str(row["program_name"]),
            subject_name=str(row["subject_name"]),
            module_name=str(row["module_name"]),
            exercise_name=str(row["exercise_name"]),
            hanich_id=int(row["hanich_id"]),
            on_creation_data=row["on_creation_data"] if isinstance(row["on_creation_data"], dict) else {},
            segel_brief=str(row["segel_brief"] or ""),
            hanich_username=str(row["hanich_username"] or ""),
        )

    def manual_autocheck_rerun_ids(self, assignment_id: int) -> list[int]:
        """Return verified manual re-run ids for one assignment, oldest first."""
        rows = self._query(
            """
            SELECT run.id AS id
            FROM autocheck_autocheckrun run
            JOIN assignments_assignmentresponse response ON response.id = run.response_id
            WHERE response.thread_id = %s AND run.trigger = %s
            ORDER BY run.id ASC
            """,
            (assignment_id, AUTOCHECK_RUN_TRIGGER_MANUAL),
        )
        return [int(row["id"]) for row in rows]

    def autocheck_run_trigger(
        self,
        assignment_id: int,
        response_id: int,
        run_id: int,
    ) -> str | None:
        """Return the trusted trigger for an exact persisted Hive autocheck run."""
        rows = self._query(
            """
            SELECT run.trigger AS trigger
            FROM autocheck_autocheckrun run
            JOIN assignments_assignmentresponse response ON response.id = run.response_id
            WHERE run.id = %s
              AND response.id = %s
              AND response.thread_id = %s
              AND response.response_type = %s
            """,
            (run_id, response_id, assignment_id, "Submission"),
        )
        return str(rows[0]["trigger"]) if rows else None

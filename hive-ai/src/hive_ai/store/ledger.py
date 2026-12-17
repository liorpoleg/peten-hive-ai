"""The AI budget ledger.

Rationing is pedagogical before it is financial: a student who can re-trigger AI review by
resubmitting brute-forces the reviewer instead of reasoning. So budget refreshes on human
action and never on student action, and the ledger is per-student and cross-feature, keyed by
Hive's ``Assignment`` — which already means exactly one (student x exercise) pair.

Every write carries a natural key so that a replayed ingest event cannot double-charge or
double-grant.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from hive_ai.store.db import transaction

INITIAL_GRANT_REASON = "initial"
AUTOCHECK_RERUN_GRANT_REASON = "autocheck_rerun"


@dataclass(frozen=True, slots=True)
class Quota:
    """Staff-configurable quota values.

    The gating rule is the sharp one: do not spend a model on code that does not compile or
    fails the deterministic tests. An exercise with a traditional autocheck therefore gets one
    AI check, and only once the cheap check has passed.
    """

    with_traditional_autocheck: int = 1
    without_traditional_autocheck: int = 2
    require_traditional_autocheck_pass: bool = True

    def initial_amount(self, *, has_traditional_autocheck: bool) -> int:
        """Return the budget an assignment starts with."""
        if has_traditional_autocheck:
            return self.with_traditional_autocheck
        return self.without_traditional_autocheck


@dataclass(frozen=True, slots=True)
class SpendOutcome:
    """The result of asking the ledger for permission to generate."""

    allowed: bool
    remaining: int
    reason: str

    @property
    def denied(self) -> bool:
        """Report whether the request was refused."""
        return not self.allowed


@dataclass(frozen=True, slots=True)
class HiveCounters:
    """The Hive-side counters the ledger reconciles against."""

    submission_count: int
    total_check_count: int
    manual_check_count: int


@dataclass(frozen=True, slots=True)
class Reconciliation:
    """The state of one assignment's budget after a rebuild, with Hive's own view alongside."""

    assignment_id: int
    granted: int
    spent: int
    remaining: int
    hive_machine_checks: int

    @property
    def disagrees_with_hive(self) -> bool:
        """Report whether Hive has seen machine checks this ledger cannot account for.

        Not necessarily a bug: traditional autochecks are machine checks too, and they cost no
        AI budget. It is a signal worth surfacing, not a condition worth acting on.
        """
        return self.hive_machine_checks > self.spent


class Ledger:
    """Durable, idempotent, rebuildable AI budget accounting."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        """Wrap an open state database."""
        self._connection = connection

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    def grant(self, assignment_id: int, grant_key: str, amount: int, reason: str) -> bool:
        """Grant budget once. Returns False if this exact grant was already recorded."""
        if amount <= 0:
            msg = "A grant must be positive"
            raise ValueError(msg)
        try:
            self._connection.execute(
                "INSERT INTO budget_grants (assignment_id, grant_key, amount, reason, granted_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (assignment_id, grant_key, amount, reason, self._now()),
            )
        except sqlite3.IntegrityError:
            return False
        return True

    def ensure_initial_grant(
        self,
        assignment_id: int,
        quota: Quota,
        *,
        has_traditional_autocheck: bool,
    ) -> bool:
        """Give an assignment its opening budget, exactly once."""
        return self.grant(
            assignment_id,
            grant_key=f"assignment:{assignment_id}:initial",
            amount=quota.initial_amount(has_traditional_autocheck=has_traditional_autocheck),
            reason=INITIAL_GRANT_REASON,
        )

    def refresh_on_autocheck_rerun(self, assignment_id: int, run_id: int) -> bool:
        """Grant one check for a verified click on Hive's re-run-autochecks action.

        The run id is persisted by Hive and unique per scheduled execution. Replayed sidecar
        requests therefore grant once, while a later deliberate click has a new identity.
        """
        return self.grant(
            assignment_id,
            grant_key=f"assignment:{assignment_id}:autocheck-rerun:{run_id}",
            amount=1,
            reason=AUTOCHECK_RERUN_GRANT_REASON,
        )

    def granted(self, assignment_id: int) -> int:
        """Return total budget ever granted to an assignment."""
        row = self._connection.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM budget_grants WHERE assignment_id = ?",
            (assignment_id,),
        ).fetchone()
        return int(row["total"])

    def spent(self, assignment_id: int) -> int:
        """Return how much budget an assignment has consumed, across all features."""
        row = self._connection.execute(
            "SELECT COUNT(*) AS total FROM budget_spends WHERE assignment_id = ?",
            (assignment_id,),
        ).fetchone()
        return int(row["total"])

    def remaining(self, assignment_id: int) -> int:
        """Return the budget still available. Never negative."""
        return max(0, self.granted(assignment_id) - self.spent(assignment_id))

    def try_spend(
        self,
        assignment_id: int,
        *,
        feature: str,
        spend_key: str,
        hanich_id: int,
    ) -> SpendOutcome:
        """Reserve one unit of budget before any generation happens.

        Called before the model, never after. A caller that skips this cannot be metered, which
        is why Phase 3 makes it a fixture the course author cannot bypass.
        """
        with transaction(self._connection):
            existing = self._connection.execute(
                "SELECT 1 FROM budget_spends WHERE spend_key = ?",
                (spend_key,),
            ).fetchone()
            if existing is not None:
                return SpendOutcome(
                    allowed=True,
                    remaining=self.remaining(assignment_id),
                    reason="already_spent",
                )
            remaining = self.remaining(assignment_id)
            if remaining <= 0:
                return SpendOutcome(allowed=False, remaining=0, reason="exhausted")
            self._connection.execute(
                "INSERT INTO budget_spends (assignment_id, feature, spend_key, hanich_id, spent_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (assignment_id, feature, spend_key, hanich_id, self._now()),
            )
            return SpendOutcome(allowed=True, remaining=remaining - 1, reason="granted")

    def rebuild(
        self,
        assignment_id: int,
        counters: HiveCounters,
        quota: Quota,
        *,
        has_traditional_autocheck: bool,
        manual_autocheck_rerun_ids: Sequence[int],
    ) -> Reconciliation:
        """Reconstruct one assignment's grants from Hive's own data.

        The refresh keys are the same ones the live path writes, so a rebuild converges onto
        exactly the live ledger rather than inflating it. Only persisted manual rerun ids are
        accepted; a Redo, resubmission, or duplicate task delivery earns nothing.

        Hive's counters are still used, as a reconciliation check: it separates human from
        machine checks for free (``manual_check_count`` only increments for non-autocheck
        users), so machine checks Hive has seen can be compared against budget we recorded
        spending. A mismatch is a real signal, so it is reported rather than silently fixed.
        """
        self.ensure_initial_grant(assignment_id, quota, has_traditional_autocheck=has_traditional_autocheck)
        for run_id in manual_autocheck_rerun_ids:
            self.refresh_on_autocheck_rerun(assignment_id, run_id)
        machine_checks = max(0, counters.total_check_count - counters.manual_check_count)
        return Reconciliation(
            assignment_id=assignment_id,
            granted=self.granted(assignment_id),
            spent=self.spent(assignment_id),
            remaining=self.remaining(assignment_id),
            hive_machine_checks=machine_checks,
        )

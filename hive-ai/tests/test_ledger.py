"""The ledger: quota, idempotency, and who is allowed to refresh a budget."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator

import pytest

from hive_ai.store import db
from hive_ai.store.ledger import HiveCounters, Ledger, Quota

ASSIGNMENT = 4242


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    conn = db.connect(":memory:")
    yield conn
    conn.close()


@pytest.fixture
def ledger(connection: sqlite3.Connection) -> Ledger:
    return Ledger(connection)


def test_exercise_with_traditional_autocheck_gets_one_check(ledger: Ledger) -> None:
    ledger.ensure_initial_grant(ASSIGNMENT, Quota(), has_traditional_autocheck=True)
    assert ledger.remaining(ASSIGNMENT) == 1


def test_exercise_without_traditional_autocheck_gets_two_checks(ledger: Ledger) -> None:
    ledger.ensure_initial_grant(ASSIGNMENT, Quota(), has_traditional_autocheck=False)
    assert ledger.remaining(ASSIGNMENT) == 2


def test_initial_grant_is_idempotent(ledger: Ledger) -> None:
    assert ledger.ensure_initial_grant(ASSIGNMENT, Quota(), has_traditional_autocheck=False) is True
    assert ledger.ensure_initial_grant(ASSIGNMENT, Quota(), has_traditional_autocheck=False) is False
    assert ledger.remaining(ASSIGNMENT) == 2


def test_spend_reduces_remaining_and_then_denies(ledger: Ledger) -> None:
    ledger.ensure_initial_grant(ASSIGNMENT, Quota(), has_traditional_autocheck=True)
    first = ledger.try_spend(ASSIGNMENT, feature="ai_autocheck", spend_key="s1", hanich_id=7)
    assert first.allowed is True
    assert first.remaining == 0

    second = ledger.try_spend(ASSIGNMENT, feature="ai_autocheck", spend_key="s2", hanich_id=7)
    assert second.denied is True
    assert second.reason == "exhausted"


def test_replayed_spend_does_not_double_charge(ledger: Ledger) -> None:
    """Ingest restarts mean seeing the same event twice; a natural key absorbs that."""
    ledger.ensure_initial_grant(ASSIGNMENT, Quota(), has_traditional_autocheck=False)
    ledger.try_spend(ASSIGNMENT, feature="ai_autocheck", spend_key="same", hanich_id=7)
    replay = ledger.try_spend(ASSIGNMENT, feature="ai_autocheck", spend_key="same", hanich_id=7)
    assert replay.allowed is True
    assert replay.reason == "already_spent"
    assert ledger.spent(ASSIGNMENT) == 1


def test_budget_is_shared_across_features(ledger: Ledger) -> None:
    """One budget per student, spent by whichever feature is invoked."""
    ledger.ensure_initial_grant(ASSIGNMENT, Quota(), has_traditional_autocheck=False)
    ledger.try_spend(ASSIGNMENT, feature="ai_autocheck", spend_key="a", hanich_id=7)
    ledger.try_spend(ASSIGNMENT, feature="tutor", spend_key="b", hanich_id=7)
    denied = ledger.try_spend(ASSIGNMENT, feature="tutor", spend_key="c", hanich_id=7)
    assert denied.denied is True


def test_manual_autocheck_rerun_refreshes_budget_once_per_run(ledger: Ledger) -> None:
    ledger.ensure_initial_grant(ASSIGNMENT, Quota(), has_traditional_autocheck=True)
    ledger.try_spend(ASSIGNMENT, feature="ai_autocheck", spend_key="s1", hanich_id=7)
    assert ledger.remaining(ASSIGNMENT) == 0

    assert ledger.refresh_on_autocheck_rerun(ASSIGNMENT, run_id=99) is True
    assert ledger.remaining(ASSIGNMENT) == 1
    assert ledger.refresh_on_autocheck_rerun(ASSIGNMENT, run_id=99) is False
    assert ledger.remaining(ASSIGNMENT) == 1


def test_a_redo_does_not_refresh_budget(ledger: Ledger) -> None:
    """Only explicit re-run ids feed rebuild; Redo counters do not imply a grant."""
    ledger.ensure_initial_grant(ASSIGNMENT, Quota(), has_traditional_autocheck=True)
    ledger.try_spend(ASSIGNMENT, feature="ai_autocheck", spend_key="s1", hanich_id=7)
    assert ledger.remaining(ASSIGNMENT) == 0

    # A rebuild driven by a query that (correctly) excludes the autocheck account.
    report = ledger.rebuild(
        ASSIGNMENT,
        HiveCounters(submission_count=1, total_check_count=2, manual_check_count=0),
        Quota(),
        has_traditional_autocheck=True,
        manual_autocheck_rerun_ids=[],
    )
    assert report.remaining == 0
    assert report.granted == 1


def test_rebuild_converges_on_the_live_ledger(ledger: Ledger, connection: sqlite3.Connection) -> None:
    """A rebuild must reproduce the live ledger exactly, never inflate it."""
    ledger.ensure_initial_grant(ASSIGNMENT, Quota(), has_traditional_autocheck=True)
    ledger.refresh_on_autocheck_rerun(ASSIGNMENT, run_id=7)
    ledger.try_spend(ASSIGNMENT, feature="ai_autocheck", spend_key="s1", hanich_id=7)
    live_remaining = ledger.remaining(ASSIGNMENT)

    report = Ledger(connection).rebuild(
        ASSIGNMENT,
        HiveCounters(submission_count=2, total_check_count=3, manual_check_count=1),
        Quota(),
        has_traditional_autocheck=True,
        manual_autocheck_rerun_ids=[7],
    )
    assert report.remaining == live_remaining
    assert report.granted == 2


def test_rebuild_on_empty_state_reproduces_expected_budget(ledger: Ledger) -> None:
    report = ledger.rebuild(
        ASSIGNMENT,
        HiveCounters(submission_count=3, total_check_count=4, manual_check_count=2),
        Quota(),
        has_traditional_autocheck=False,
        manual_autocheck_rerun_ids=[11, 12],
    )
    assert report.granted == 4
    assert report.spent == 0
    assert report.remaining == 4
    assert report.hive_machine_checks == 2
    assert report.disagrees_with_hive is True


def test_quota_values_are_staff_configurable(ledger: Ledger) -> None:
    generous = Quota(with_traditional_autocheck=3, without_traditional_autocheck=5)
    ledger.ensure_initial_grant(ASSIGNMENT, generous, has_traditional_autocheck=False)
    assert ledger.remaining(ASSIGNMENT) == 5

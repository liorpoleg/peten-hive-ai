"""The pytest plugin pytest loads automatically, via this package's ``pytest11`` entry point.

Installing this package is the entire opt-in. There is no flag to pass, no conftest to write and
no line to change in the framework's ``pytest -p autocheck.plugin`` entrypoint -- and an image
without the package behaves exactly as stock, because nothing in the framework refers to it.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from hive_ai_autocheck.fixtures import (
    AI_REVIEW_FIXTURE,
    ai_autocheck_run,
    ai_check_client,
    ai_review,
    ai_submission,
    ai_submission_files,
)
from hive_ai_autocheck.settings import settings

DEFAULT_AI_TEST_FILENAME = "test_hive_ai_autocheck.py"
DEFAULT_AI_TEST_NODE_ID = f"{DEFAULT_AI_TEST_FILENAME}::test_ai_review"

__all__ = [
    "AI_REVIEW_FIXTURE",
    "ai_autocheck_run",
    "ai_check_client",
    "ai_review",
    "ai_submission",
    "ai_submission_files",
    "order_ai_checks_last",
    "pytest_collection_modifyitems",
    "pytest_sessionfinish",
    "pytest_sessionstart",
]


@pytest.hookimpl(trylast=True)
def pytest_sessionstart(session: pytest.Session) -> None:
    """Expose the generic reviewer to pytest only in sidecar-configured containers."""
    if not settings.configured:
        return
    destination = Path.cwd() / DEFAULT_AI_TEST_FILENAME
    if destination.exists():
        raise RuntimeError(f"{destination} is reserved for Hive's built-in AI autocheck")
    shutil.copyfile(Path(__file__).with_name("default_test.py"), destination)
    session.hive_ai_default_test = destination  # type: ignore[attr-defined]


@pytest.hookimpl(tryfirst=True)
def pytest_sessionfinish(session: pytest.Session) -> None:
    """Remove the temporary generic reviewer before the framework leaves its test directory."""
    path = getattr(session, "hive_ai_default_test", None)
    if path is not None:
        path.unlink(missing_ok=True)


def order_ai_checks_last[ItemT](items: list[ItemT]) -> list[ItemT]:
    """Return the same items with every AI check after every deterministic one.

    Generic rather than pinned to ``pytest.Item`` because a ``fixturenames`` attribute is
    genuinely all this needs, which also makes it testable without a real collected item.

    Order within each group is preserved. Two reasons, both about the budget rather than tidiness:
    an AI check asks the sidecar whether the deterministic tests passed, and that question has no
    answer until they have run; and the sidecar's quota gate declines to spend a model on work
    that already failed a deterministic test, which it can only do if it is asked afterwards.

    Membership is decided by whether a test requests the ``ai_review`` fixture rather than by a
    marker, because that fixture is the only route to a model -- nothing that reaches one can be
    missed here by forgetting to mark it.
    """
    ai_checks = [item for item in items if AI_REVIEW_FIXTURE in getattr(item, "fixturenames", ())]
    if not ai_checks:
        return items
    remaining = [item for item in items if item not in ai_checks]
    return remaining + ai_checks


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(session: pytest.Session, items: list[pytest.Item]) -> None:
    """Order AI checks last, after the framework has finished selecting which tests run.

    ``trylast`` matters: the framework's own hook replaces ``session.items`` with the subset the
    exercise's metadata selected, and reordering before that would be discarded. Both the session
    and the list pytest holds are updated, because the framework rebinds one and pytest reads the
    other, and leaving them disagreeing is how a test silently does not run.
    """
    ordered = order_ai_checks_last(list(session.items))
    session.items = ordered
    items[:] = ordered

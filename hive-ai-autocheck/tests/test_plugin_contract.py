"""What makes this a plugin rather than a fork, pinned so it stays one."""

from __future__ import annotations

import os
import subprocess
import sys
from importlib.metadata import entry_points
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING

from autocheck import autocheck as framework

from hive_ai_autocheck import plugin
from hive_ai_autocheck.plugin import DEFAULT_AI_TEST_FILENAME, order_ai_checks_last
from hive_ai_autocheck.registry import REGISTRY_ATTRIBUTE

if TYPE_CHECKING:
    import pytest


class FakeItem:
    """Enough of a pytest item to exercise ordering: a name and its fixture names."""

    def __init__(self, name: str, *fixturenames: str) -> None:
        self.name = name
        self.fixturenames = fixturenames

    def __repr__(self) -> str:
        return self.name


def test_the_pytest_entry_point_is_declared() -> None:
    """Installing this package is the entire opt-in, and this is what makes that true."""
    declared = {entry.name: entry.value for entry in entry_points(group="pytest11")}
    assert declared.get("hive_ai_autocheck") == "hive_ai_autocheck.plugin"


def test_the_plugin_imports_without_the_framework_being_configured() -> None:
    """The regression that restructuring introduced, and the reason the imports are lazy.

    pytest loads this plugin through its entry point *before* any conftest runs. The framework's
    own Settings has required fields and raises at import when they are unset, so importing the
    framework at plugin-load time would make merely installing this package break every pytest
    session in an image that has not configured the framework. A subprocess with a scrubbed
    environment is the only honest way to check it: this process has those variables set.
    """
    framework_variables = (
        "SEGEL_GITLAB_HOST",
        "SEGEL_GITLAB_TOKEN",
        "HANICH_GITLAB_HOST",
        "HANICH_GITLAB_TOKEN",
        "TESTS_REPOSITORY_URL",
        "TESTS_REPOSITORY_REF",
        "HIVE_URL",
    )
    result = subprocess.run(
        [sys.executable, "-c", "import hive_ai_autocheck.plugin; import hive_ai_autocheck"],
        capture_output=True,
        text=True,
        env={
            "PATH": "",
            "PYTHONPATH": os.pathsep.join(
                [
                    str(Path(__file__).resolve().parents[1] / "src"),
                    str(Path(__file__).resolve().parents[2] / "autocheck-framework"),
                ],
            ),
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        },
        check=False,
    )
    assert result.returncode == 0, result.stderr
    for variable in framework_variables:
        assert variable not in result.stderr


def test_the_framework_still_keeps_its_registry_where_we_look_for_it() -> None:
    """The one private thing this plugin touches. A rename must fail here, loudly and early."""
    assert hasattr(framework, REGISTRY_ATTRIBUTE)


def test_ai_checks_are_ordered_after_deterministic_ones() -> None:
    deterministic = FakeItem("compiles", "exercise")
    ai = FakeItem("reviews", "ai_review", "exercise")
    other = FakeItem("runs", "submitted_file")

    assert order_ai_checks_last([ai, deterministic, other]) == [deterministic, other, ai]


def test_ordering_preserves_the_order_within_each_group() -> None:
    first = FakeItem("first", "exercise")
    second = FakeItem("second", "exercise")
    ai_one = FakeItem("ai_one", "ai_review")
    ai_two = FakeItem("ai_two", "ai_review")

    ordered = order_ai_checks_last([ai_one, first, ai_two, second])
    assert ordered == [first, second, ai_one, ai_two]


def test_a_session_with_no_ai_checks_is_left_exactly_as_it_was() -> None:
    items = [FakeItem("a", "exercise"), FakeItem("b", "submitted_file")]
    assert order_ai_checks_last(items) is items


def test_configured_plugin_exposes_and_removes_the_generic_reviewer(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(plugin.settings, "url", "https://hive.example")
    monkeypatch.setattr(plugin.settings, "token", "short-lived")
    session = SimpleNamespace()

    plugin.pytest_sessionstart(session)  # type: ignore[arg-type]
    generated = tmp_path / DEFAULT_AI_TEST_FILENAME
    assert generated.is_file()
    assert "def test_ai_review" in generated.read_text(encoding="utf-8")

    plugin.pytest_sessionfinish(session)  # type: ignore[arg-type]
    assert not generated.exists()

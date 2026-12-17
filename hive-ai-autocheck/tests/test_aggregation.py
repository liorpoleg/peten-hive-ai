"""Aggregation: an AI check rides along with the deterministic ones and never outvotes them."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from autocheck.autocheck import (
    AutocheckResponse,
    ContentDescriptor,
    autocheck,
    write_output,
)
from autocheck.exercise import Exercise
from autocheck.output import ResponseType
from autocheck.settings import settings

from hive_ai_autocheck.decorator import ai_autocheck
from hive_ai_autocheck.registry import reset_responses

if TYPE_CHECKING:
    from collections.abc import Iterator


@pytest.fixture(autouse=True)
def _empty_registry() -> None:
    reset_responses()


@pytest.fixture
def exercise(framework_examples: Path) -> Exercise:
    """The exercise shape the aggregation needs, assembled from the two shipped examples.

    They are stored apart because Hive serves them apart, and neither is a whole Exercise on
    its own: exercise.json carries no id and no fields. Building the fixture from both keeps
    this suite pinned to the real payloads rather than to a hand-written imitation of them.
    """
    data = json.loads((framework_examples / "exercise.json").read_text(encoding="utf-8"))
    data["fields"] = json.loads((framework_examples / "exercise_fields.json").read_text(encoding="utf-8"))
    data["id"] = 1
    return Exercise.model_validate(data)


@pytest.fixture
def output_path(tmp_path: Path) -> Iterator[Path]:
    path = tmp_path / "output.json"
    original = settings.hive_output_json_path
    settings.hive_output_json_path = path
    yield path
    settings.hive_output_json_path = original


def _written(path: Path) -> list[dict[str, object]]:
    return json.loads(path.read_text(encoding="utf-8"))


def test_a_deterministic_redo_beats_an_ai_comment(exercise: Exercise, output_path: Path) -> None:
    """The load-bearing case. The clamp is per-response and before max(), so a real failure
    survives an AI check that had nothing bad to say."""

    @autocheck()
    def deterministic() -> AutocheckResponse:
        return AutocheckResponse([ContentDescriptor("segfault", None)], ResponseType.Redo)

    @ai_autocheck()
    def ai() -> AutocheckResponse:
        return AutocheckResponse([ContentDescriptor("reads nicely", None)], ResponseType.AutoCheck)

    deterministic()
    ai()
    write_output(exercise)

    segel = next(entry for entry in _written(output_path) if entry["segel_only"])
    assert segel["type"] == ResponseType.Redo


def test_a_deterministic_autocheck_beats_an_ai_comment(exercise: Exercise, output_path: Path) -> None:
    @autocheck()
    def deterministic() -> AutocheckResponse:
        return AutocheckResponse([ContentDescriptor("tests pass", None)], ResponseType.AutoCheck)

    @ai_autocheck()
    def ai() -> AutocheckResponse:
        return AutocheckResponse([ContentDescriptor("some concerns", None)], ResponseType.Comment)

    deterministic()
    ai()
    write_output(exercise)

    segel = next(entry for entry in _written(output_path) if entry["segel_only"])
    assert segel["type"] == ResponseType.AutoCheck


def test_an_ai_check_alone_can_still_only_reach_autocheck(exercise: Exercise, output_path: Path) -> None:
    @ai_autocheck()
    def ai() -> AutocheckResponse:
        return AutocheckResponse([ContentDescriptor("looks right", None)], ResponseType.Done)

    ai()
    write_output(exercise)

    segel = next(entry for entry in _written(output_path) if entry["segel_only"])
    assert segel["type"] == ResponseType.Comment


def test_both_sets_of_findings_reach_the_checker(exercise: Exercise, output_path: Path) -> None:
    """Losing the vote must not mean losing the text."""

    @autocheck()
    def deterministic() -> AutocheckResponse:
        return AutocheckResponse([ContentDescriptor("segfault on empty input", None)], ResponseType.Redo)

    @ai_autocheck()
    def ai() -> AutocheckResponse:
        return AutocheckResponse([ContentDescriptor("the free() is missing", None)], ResponseType.Comment)

    deterministic()
    ai()
    write_output(exercise)

    segel = next(entry for entry in _written(output_path) if entry["segel_only"])
    contents = " ".join(str(item["content"]) for item in segel["contents"])
    assert "segfault on empty input" in contents
    assert "the free() is missing" in contents


def test_a_response_can_supply_its_program_specific_title(exercise: Exercise, output_path: Path) -> None:
    @ai_autocheck()
    def ai() -> AutocheckResponse:
        return AutocheckResponse(
            [ContentDescriptor("looks good", None)],
            ResponseType.Comment,
            title="Cyber mentor",
        )

    ai()
    write_output(exercise)

    contents = " ".join(str(item["content"]) for item in _written(output_path)[0]["contents"])
    assert "### Cyber mentor:" in contents
    assert "### ai:" not in contents


def test_a_raw_value_targets_an_exact_field_without_a_markdown_heading(
    exercise: Exercise,
    output_path: Path,
) -> None:
    @ai_autocheck()
    def ai() -> AutocheckResponse:
        return AutocheckResponse(
            [ContentDescriptor("4", None, raw=True, field_id=2)],
            ResponseType.Comment,
            segel_only=False,
        )

    ai()
    write_output(exercise)

    response = _written(output_path)[0]
    assert response["contents"] == [{"field": 2, "content": "4"}]


def test_an_ai_check_returning_a_boolean_is_a_framework_error(exercise: Exercise, output_path: Path) -> None:
    """bool maps False to Redo, and quietly clamping that would read as the AI failing a hanich."""

    @ai_autocheck()
    def ai() -> bool:
        return False

    with pytest.raises(TypeError):
        ai()

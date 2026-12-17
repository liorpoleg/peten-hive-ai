"""The AI ceiling: what an AI check may express, and what happens to anything stronger."""

from __future__ import annotations

import pytest
from autocheck.autocheck import AutocheckResponse, ContentDescriptor
from autocheck.output import ResponseType

from hive_ai_autocheck.decorator import AI_CEILING, clamp_response, clamp_to_ai_ceiling
from hive_ai_autocheck.registry import reset_responses


@pytest.fixture(autouse=True)
def _empty_registry() -> None:
    """Start every test from an empty aggregation; the registry is module state."""
    reset_responses()


def _response(response_type: ResponseType) -> AutocheckResponse:
    return AutocheckResponse([ContentDescriptor("text", "Comment")], response_type)


@pytest.mark.parametrize("allowed", sorted(AI_CEILING))
def test_the_two_permitted_types_pass_through(allowed: ResponseType) -> None:
    assert clamp_to_ai_ceiling(allowed) == allowed


@pytest.mark.parametrize("decisive", [ResponseType.Done, ResponseType.Redo])
def test_a_decisive_verdict_becomes_a_status_neutral_comment(decisive: ResponseType) -> None:
    """Not AutoCheck: mapping the AI's worst judgement onto something that can advance a hanich
    would turn its strongest complaint into progress."""
    assert clamp_to_ai_ceiling(decisive) == ResponseType.Comment


def test_clamping_preserves_everything_except_the_verdict() -> None:
    original = AutocheckResponse(
        [ContentDescriptor("findings", "Comment")],
        ResponseType.Redo,
        segel_only=True,
        hide_checker_name=False,
    )
    clamped = clamp_response(original)
    assert clamped.response_type == ResponseType.Comment
    assert clamped.content_descriptors == original.content_descriptors
    assert clamped.segel_only is True
    assert clamped.hide_checker_name is False

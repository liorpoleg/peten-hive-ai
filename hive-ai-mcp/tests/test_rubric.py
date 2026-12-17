"""Rubric scores are the only competency signal, so their arithmetic has to be defensible."""

from __future__ import annotations

import pytest

from hive_mcp.rubric import (
    MIN_SCORES_FOR_CONFIDENCE,
    Placement,
    RubricField,
    RubricScore,
    band_for,
    group_scores,
    rubric_fields,
    scores_from_responses,
)

FOUR_POINT = RubricField(
    id=1,
    name="Checker rubric",
    description="1 = no direction, 4 = understood how and why",
    exercise_id=10,
    lower_limit=1,
    upper_limit=4,
    segel_only=True,
)
SIX_POINT = RubricField(
    id=2, name="Wider rubric", description="", exercise_id=11, lower_limit=1, upper_limit=6, segel_only=True
)

PLACEMENT = Placement(subject="C", module="Pointers", exercise_name="Rainfall", assignment_id=99)

#: Raw 4 sits four fifths of the way up a 1-6 scale but at the top of a 1-4 one.
FOUR_ON_A_SIX_POINT_SCALE = 0.6
#: Mean of a 0.0 and a 0.2 score in the same area.
WEAK_AREA_MEAN = 0.1
WEAK_AREA_SCORES = 2
#: Mean of two perfect and two zero scores merged into one subject.
MERGED_DIMENSIONS_MEAN = 0.5


def test_only_numeric_staff_fields_with_a_real_scale_are_rubrics() -> None:
    """A hanich-facing answer box and an unbounded number are both not rubric scores."""
    payload = [
        {"id": 1, "type": "number", "staff_responses": True, "lower_limit": 1, "upper_limit": 4, "name": "rubric"},
        {"id": 2, "type": "text", "staff_responses": True, "lower_limit": 1, "upper_limit": 4, "name": "comment"},
        {"id": 3, "type": "number", "staff_responses": False, "lower_limit": 1, "upper_limit": 4, "name": "answer"},
        {"id": 4, "type": "number", "staff_responses": True, "lower_limit": None, "upper_limit": None, "name": "n"},
        {"id": 5, "type": "number", "staff_responses": True, "lower_limit": 3, "upper_limit": 3, "name": "degenerate"},
    ]
    assert [field.id for field in rubric_fields(payload, exercise_id=10)] == [1]


def test_scales_are_normalised_so_a_1_to_6_field_does_not_outweigh_a_1_to_4_one() -> None:
    """The top of each scale is 100%, whatever number the scale happens to end at."""
    assert FOUR_POINT.normalise(4) == 1.0
    assert SIX_POINT.normalise(6) == 1.0
    assert FOUR_POINT.normalise(1) == 0.0
    # A raw 4 is perfect on one scale and mediocre on the other; raw averaging would hide that.
    assert SIX_POINT.normalise(4) == FOUR_ON_A_SIX_POINT_SCALE


def test_a_value_outside_its_declared_scale_is_excluded_rather_than_averaged() -> None:
    """Real data contains percentages typed into a 1-4 box; those must not inflate a mean."""
    assert FOUR_POINT.normalise(85) is None
    responses = [{"contents": [{"field": 1, "content": "85"}, {"field": 1, "content": "3"}]}]
    scores, out_of_range = scores_from_responses(responses, {1: FOUR_POINT}, PLACEMENT)
    assert out_of_range == 1
    assert [score.raw for score in scores] == [3.0]


def test_scores_are_read_out_of_the_response_contents_and_placed_in_the_curriculum() -> None:
    """A score is only useful if it knows which subject it belongs to."""
    responses = [{"contents": [{"field": 1, "content": "4"}]}, {"contents": [{"field": 99, "content": "2"}]}]
    scores, _ = scores_from_responses(responses, {1: FOUR_POINT}, PLACEMENT)
    assert len(scores) == 1
    assert scores[0].subject == "C"
    assert scores[0].module == "Pointers"
    assert scores[0].normalised == 1.0


def test_non_numeric_and_malformed_content_is_ignored_without_raising() -> None:
    """Checker free text lands in the same contents array as rubric numbers."""
    responses = [
        {"contents": [{"field": 1, "content": "well done"}, {"field": 1, "content": ""}]},
        {"contents": "not a list"},
        {},
    ]
    scores, out_of_range = scores_from_responses(responses, {1: FOUR_POINT}, PLACEMENT)
    assert scores == ()
    assert out_of_range == 0


def test_areas_are_grouped_weakest_first() -> None:
    """The point of the report is to surface the weak area, so it must sort to the top."""
    strong = Placement(subject="Python", module="Basics", exercise_name="x", assignment_id=1)
    weak = Placement(subject="C", module="Pointers", exercise_name="y", assignment_id=2)
    scores = [
        RubricScore(field=FOUR_POINT, raw=4, normalised=1.0, placement=strong),
        RubricScore(field=FOUR_POINT, raw=1, normalised=0.0, placement=weak),
        RubricScore(field=FOUR_POINT, raw=2, normalised=0.2, placement=weak),
    ]
    estimates = group_scores(scores)
    assert [estimate.area for estimate in estimates] == ["C", "Python"]
    assert estimates[0].mean == WEAK_AREA_MEAN
    assert estimates[0].count == WEAK_AREA_SCORES


def test_grouping_by_dimension_separates_what_a_subject_average_merges() -> None:
    """Checkers rate several different things, and a hanich is routinely good at one and bad at another.

    Averaging "the code works" together with "it follows conventions" produces a middling subject
    number that describes neither, so the dimension slice is what makes the score actionable.
    """
    works = RubricField(
        id=1, name="Code runs", description="", exercise_id=10, lower_limit=1, upper_limit=4, segel_only=True
    )
    style = RubricField(
        id=2, name="Conventions", description="", exercise_id=10, lower_limit=1, upper_limit=4, segel_only=True
    )
    scores = [
        RubricScore(field=works, raw=4, normalised=1.0, placement=PLACEMENT),
        RubricScore(field=works, raw=4, normalised=1.0, placement=PLACEMENT),
        RubricScore(field=style, raw=1, normalised=0.0, placement=PLACEMENT),
        RubricScore(field=style, raw=1, normalised=0.0, placement=PLACEMENT),
    ]
    by_subject = group_scores(scores, "subject")
    assert len(by_subject) == 1
    assert by_subject[0].mean == MERGED_DIMENSIONS_MEAN  # a single number that describes neither dimension

    by_dimension = group_scores(scores, "dimension")
    assert [estimate.area for estimate in by_dimension] == ["Conventions", "Code runs"]
    assert by_dimension[0].mean == 0.0
    assert by_dimension[-1].mean == 1.0


def test_an_unknown_grouping_is_refused_rather_than_silently_defaulted() -> None:
    """A typo from a calling model must not quietly return a subject table labelled as something else."""
    with pytest.raises(ValueError, match="grouping must be one of"):
        group_scores([], "vibes")


def test_a_thin_sample_is_flagged_rather_than_presented_as_a_finding() -> None:
    """One score is an anecdote; the report has to say so."""
    single = [RubricScore(field=FOUR_POINT, raw=1, normalised=0.0, placement=PLACEMENT)]
    assert not group_scores(single)[0].confident
    many = single * MIN_SCORES_FOR_CONFIDENCE
    assert group_scores(many)[0].confident


def test_bands_are_ordered_and_total() -> None:
    """Every mean between 0 and 1 gets exactly one honest label."""
    assert band_for(1.0) == "consistently strong"
    assert band_for(0.0) == "consistently weak"
    assert band_for(0.6) == "mixed"

"""Checker-assigned rubric scores, the one competency signal Hive already holds.

Many Hive exercises carry a numeric, staff-only form field whose description spells out a scale —
for example "1 = the hanich had no direction, ... 4 = succeeded and understood how and why it
worked". Checkers fill these in while marking. They are therefore a human judgement of
understanding that already exists in the data, and nothing here infers, predicts, or models it.

Two details make naive averaging wrong, and both are handled below:

* Scales differ per field. Some run 1-4, others 1-6. Averaging raw values across exercises would
  silently weight a 1-6 field more heavily than a 1-4 one, so every value is normalised onto 0-1
  using its own field's declared limits.
* Real data contains values outside the declared range (a percentage typed into a 1-4 box). Those
  are excluded from the mean and reported separately rather than dragging an average upwards.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

NUMERIC_FIELD_TYPE = "number"

#: Below this many scores an average says more about sampling than about the hanich.
MIN_SCORES_FOR_CONFIDENCE = 5

#: Descriptive bands for a normalised 0-1 rubric mean. These name what checkers recorded; they are
#: not grades, and the report says so wherever they appear.
_BANDS = (
    (0.85, "consistently strong"),
    (0.70, "solid"),
    (0.55, "mixed"),
    (0.40, "struggling"),
    (0.00, "consistently weak"),
)


@dataclass(frozen=True, slots=True)
class RubricField:
    """One numeric, staff-filled form field that carries a scale."""

    id: int
    name: str
    description: str
    exercise_id: int
    lower_limit: float
    upper_limit: float
    segel_only: bool

    @property
    def scale(self) -> str:
        """Render the declared range the way a checker sees it."""
        return f"{_number(self.lower_limit)}-{_number(self.upper_limit)}"

    def normalise(self, value: float) -> float | None:
        """Map a raw score onto 0-1, or None when it falls outside the declared scale."""
        span = self.upper_limit - self.lower_limit
        if span <= 0 or not self.lower_limit <= value <= self.upper_limit:
            return None
        return (value - self.lower_limit) / span


@dataclass(frozen=True, slots=True)
class Placement:
    """Where in the curriculum a score was earned."""

    subject: str
    module: str
    exercise_name: str
    assignment_id: int


@dataclass(frozen=True, slots=True)
class RubricScore:
    """One checker-assigned score, placed in the curriculum."""

    field: RubricField
    raw: float
    normalised: float
    placement: Placement

    @property
    def subject(self) -> str:
        """The subject this score was earned in."""
        return self.placement.subject

    @property
    def module(self) -> str:
        """The module this score was earned in."""
        return self.placement.module


@dataclass(frozen=True, slots=True)
class CompetencyEstimate:
    """Aggregated rubric scores for one curriculum area."""

    area: str
    scores: tuple[RubricScore, ...]

    @property
    def count(self) -> int:
        """How many checker scores back this estimate."""
        return len(self.scores)

    @property
    def mean(self) -> float:
        """Mean normalised score across the area."""
        return sum(score.normalised for score in self.scores) / len(self.scores)

    @property
    def band(self) -> str:
        """Name the band this mean falls into."""
        return band_for(self.mean)

    @property
    def confident(self) -> bool:
        """Whether enough scores exist for the mean to mean anything."""
        return self.count >= MIN_SCORES_FOR_CONFIDENCE

    @property
    def percent(self) -> int:
        """The mean as a whole percentage of the way up each scale."""
        return round(self.mean * 100)


def band_for(mean: float) -> str:
    """Return the descriptive band for a normalised mean."""
    return next(label for threshold, label in _BANDS if mean >= threshold)


def _number(value: float) -> str:
    return str(int(value)) if value == int(value) else str(value)


def _as_float(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return None
    return None


def rubric_fields(payload: Iterable[Mapping[str, Any]], exercise_id: int) -> tuple[RubricField, ...]:
    """Select the numeric, staff-filled fields of one exercise that declare a usable scale."""
    selected = []
    for field in payload:
        lower = _as_float(field.get("lower_limit"))
        upper = _as_float(field.get("upper_limit"))
        field_id = field.get("id")
        if (
            field.get("type") != NUMERIC_FIELD_TYPE
            or not field.get("staff_responses")
            or lower is None
            or upper is None
            or upper <= lower
            or not isinstance(field_id, int)
        ):
            continue
        selected.append(
            RubricField(
                id=field_id,
                name=str(field.get("name") or f"field {field_id}"),
                description=str(field.get("description") or ""),
                exercise_id=exercise_id,
                lower_limit=lower,
                upper_limit=upper,
                segel_only=bool(field.get("segel_only")),
            )
        )
    return tuple(selected)


def scores_from_responses(
    responses: Iterable[Mapping[str, Any]],
    fields: Mapping[int, RubricField],
    placement: Placement,
) -> tuple[tuple[RubricScore, ...], int]:
    """Extract rubric scores from one assignment's responses.

    Returns the usable scores and a count of values that fell outside their declared scale.
    """
    found: list[RubricScore] = []
    out_of_range = 0
    for response in responses:
        contents = response.get("contents")
        if not isinstance(contents, list):
            continue
        for entry in contents:
            if not isinstance(entry, dict):
                continue
            field_id = entry.get("field")
            field = fields.get(field_id) if isinstance(field_id, int) else None
            raw = _as_float(entry.get("content"))
            if field is None or raw is None:
                continue
            normalised = field.normalise(raw)
            if normalised is None:
                out_of_range += 1
                continue
            found.append(RubricScore(field=field, raw=raw, normalised=normalised, placement=placement))
    return tuple(found), out_of_range


#: The three ways of slicing the same scores. "dimension" is the one that turns a number into an
#: instruction: checkers rate several different things per exercise — whether the code works, whether
#: conventions were followed, whether the work was decomposed into functions — and a hanich is
#: routinely strong on one and weak on another. Averaging them into a single subject figure hides
#: exactly the part a checker would act on.
GROUPINGS = ("subject", "module", "dimension")


def _group_key(score: RubricScore, grouping: str) -> str:
    if grouping == "module":
        return f"{score.subject} - {score.module}"
    if grouping == "dimension":
        return score.field.name
    return score.subject


def group_scores(scores: Sequence[RubricScore], grouping: str = "subject") -> tuple[CompetencyEstimate, ...]:
    """Aggregate scores by subject, subject and module, or rubric dimension; weakest first."""
    if grouping not in GROUPINGS:
        msg = f"grouping must be one of {', '.join(GROUPINGS)}"
        raise ValueError(msg)
    grouped: dict[str, list[RubricScore]] = defaultdict(list)
    for score in scores:
        grouped[_group_key(score, grouping)].append(score)
    estimates = (CompetencyEstimate(area=area, scores=tuple(items)) for area, items in grouped.items())
    return tuple(sorted(estimates, key=lambda estimate: (estimate.mean, estimate.area)))

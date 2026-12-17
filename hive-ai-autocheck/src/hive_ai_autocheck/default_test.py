"""The generic AI review Hive enables for an opted-in exercise."""

from __future__ import annotations

from typing import TYPE_CHECKING

from autocheck.autocheck import AutocheckResponse, ContentDescriptor

from hive_ai_autocheck.decorator import ai_autocheck

if TYPE_CHECKING:
    from autocheck.input import AutocheckInput

    from hive_ai_autocheck.client import AICheckResult


def build_ai_response(ai_review: AICheckResult, autocheck_input: AutocheckInput) -> AutocheckResponse:
    """Build student feedback and raw staff-only rubric values as one Hive response."""
    visible_text_field_ids = [
        int(field["id"])
        for field in autocheck_input.form_fields
        if field.get("staff_responses")
        and field.get("has_value")
        and not field.get("segel_only")
        and field.get("type") == "text"
    ]
    descriptors = [
        ContentDescriptor(ai_review.content, None, field_id=field_id)
        for field_id in visible_text_field_ids
    ]
    descriptors.extend(
        ContentDescriptor(value.content, None, raw=True, field_id=value.field_id)
        for value in ai_review.rubric_values
    )
    if not descriptors:
        descriptors.append(ContentDescriptor(ai_review.content, None))
    return AutocheckResponse(
        descriptors,
        ai_review.response_type,
        segel_only=not autocheck_input.ai_autocheck.student_visible,
        title=ai_review.autocheck_title,
    )


@ai_autocheck(test_title="AI review")
def test_ai_review(ai_review: AICheckResult, autocheck_input: AutocheckInput) -> AutocheckResponse:
    """Publish the already validated AI review."""
    return build_ai_response(ai_review, autocheck_input)

from typing import Any, Literal

from pydantic import BaseModel, Field

from autocheck.exercise import Exercise


class AIAutocheckInput(BaseModel):
    """Exercise-owned presentation options for Hive's built-in AI review."""

    enabled: bool = False
    student_visible: bool = True
    default_review: bool = True


class AutocheckInput(BaseModel):
    """Autocheck input mounted by Hive.

    The exact structure is derived
    from:    `autocheck/autocheck/check/checker.py`
    at:      `__upload_check_request`
    in the Hive sources.
    """

    file: str | None
    file_name: str
    contents: list[dict[str, Any]]
    form_fields: list[dict[str, Any]]
    assignment_id: int
    response_id: int | None = None
    autocheck_run_id: int | None = None
    description: str | None
    exercise: Exercise | None = None
    autocheck_tests: list[str] | None = None
    additional_autocheck_tests: list[str] = Field(default_factory=list)
    ai_autocheck: AIAutocheckInput = Field(default_factory=AIAutocheckInput)

    """
    The type hints are derived
    from:    `core/core/management/models.py`
    at:      `class Gender[...]`
    in the Hive sources.
    """
    user_gender: Literal["Male", "Female", "NonBinary"]

    def get_field_content(self, field_name: str) -> str | None:
        entries = list(
            filter(lambda entry: entry["name"] == field_name, self.form_fields),
        )
        if len(entries) == 0:
            return None

        entry_id: int = entries[0]["id"]
        content: str = next(
            filter(lambda entry: entry["field"] == entry_id, self.contents),
        )["content"]
        return content

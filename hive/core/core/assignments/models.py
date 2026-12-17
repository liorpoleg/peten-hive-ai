from __future__ import annotations

import logging

from django.db import models
from django.db.models import Q
from django_prometheus.models import ExportModelOperationsMixin

from core.course.models import Exercise, ExercisePatbasRule
from core.messages.models import Response, Thread

logger = logging.getLogger(__name__)


class AssignmentStatus(models.IntegerChoices):
    New = 0, "New"
    WorkInProgress = 1, "Work In Progress"
    Redo = 2, "Redo"
    Submitted = 3, "Submitted"
    AutoChecked = 4, "AutoChecked"
    Done = 5, "Done"


# This is used in DRF Spectacular's ENUM_NAME_OVERRIDES in settings.py
# to understand the name of the enum
AssignmentStatusNames = [status.label for status in AssignmentStatus]


class AssignmentResponseType(models.TextChoices):
    Comment = "Comment"
    WorkInProgress = "Work In Progress"
    Submission = "Submission"
    AutoCheck = "AutoCheck"
    Redo = "Redo"
    Done = "Done"


class Assignment(ExportModelOperationsMixin("assignment"), Thread):  # type: ignore[misc]
    """
    Table holding all given assignments to students
    """

    user = models.ForeignKey("management.CourseUser", on_delete=models.CASCADE, related_name="assignments")

    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name="assignments")

    assignment_status = models.IntegerField(choices=AssignmentStatus.choices)

    student_assignment_status = models.IntegerField(null=True, choices=AssignmentStatus.choices)

    work_time = models.IntegerField(default=0)

    description = models.TextField(default="", blank=True)

    submission_count = models.IntegerField(default=0)

    total_check_count = models.IntegerField(default=0)

    manual_check_count = models.IntegerField(default=0)

    timer = models.DurationField(null=True)

    flagged = models.BooleanField(default=False)

    @property
    def patbas(self) -> bool:
        match self.exercise.patbas:
            case ExercisePatbasRule.Always:
                return True
            case ExercisePatbasRule.OnDone:
                return self.assignment_status == AssignmentStatus.Done
            case ExercisePatbasRule.Never:
                return False
            case ExercisePatbasRule.StaffOnly:
                return False
        return False

    def __str__(self) -> str:
        user = self.user
        return f"Assignment: {self.exercise.name} - {user}"

    class Meta:
        # Don't allow the same student to be assigned the same exercise
        constraints = [models.UniqueConstraint("exercise", "user", name="one_assignment_per_exercise_and_user")]

    def recalculate_status(self) -> None:
        """
        Recalculate status based on the last response
        NOTE: THIS FUNCTION DOES NOT SAVE THE OBJECT!
        you must call assignment.save() after calling this function
        """
        last_response = self.responses.filter(~Q(response_type=AssignmentResponseType.Comment.value)).last()
        last_student_visible_response = self.responses.filter(
            Q(segel_only=False) & ~Q(response_type=AssignmentResponseType.Comment.value),
        ).last()

        previous_status = self.assignment_status

        self.assignment_status = self.get_assignment_status(last_response)
        self.student_assignment_status = self.get_assignment_status(last_student_visible_response)

        # If real status changed, recalculate current assignment for the user.
        if not previous_status or self.assignment_status != previous_status:
            logger.info(f"Assignment {self} changed status, invalidating current assignment")
            self.user.valid = False
            self.user.save()

    def get_assignment_status(self, response: AssignmentResponse | None) -> AssignmentStatus:
        """Get assignment status according to the last response"""
        if response is None:
            return AssignmentStatus.New

        if response.response_type == AssignmentResponseType.Submission:
            if self.exercise.autodone:
                return AssignmentStatus.Done
            # Status is named differently from the response type
            return AssignmentStatus.Submitted

        # Status is named differently from the response type
        if response.response_type == AssignmentResponseType.AutoCheck:
            return AssignmentStatus.AutoChecked

        # Some response types have spaces in their name, but enum members cannot have spaces (grammar doesn't support that)
        return AssignmentStatus[response.response_type.replace(" ", "")]


class AssignmentResponse(ExportModelOperationsMixin("assignmentresponse"), Response[Assignment]):  # type: ignore[misc]
    """
    Table holding all responses to an assignments
    """

    thread = models.ForeignKey(
        Assignment,
        related_name="responses",
        on_delete=models.CASCADE,
        blank=False,
        null=False,
    )

    response_type = models.CharField(max_length=20, choices=AssignmentResponseType.choices)

    work_time = models.IntegerField(default=0)

    base_file_directory = "responses"

    def __str__(self) -> str:
        return f"AssignmentResponse: {self.thread.exercise.name} - {self.user}"


class AssignmentResponseContent(ExportModelOperationsMixin("assignmentresponsecontent"), models.Model):  # type: ignore[misc]
    response = models.ForeignKey(
        AssignmentResponse,
        related_name="contents",
        on_delete=models.CASCADE,
        blank=False,
        null=False,
    )

    field = models.ForeignKey(
        "fields.FormField",
        on_delete=models.CASCADE,
        related_name="responses",
        blank=False,
        null=False,
    )

    content = models.TextField(null=False, blank=False)

    class Meta:
        constraints = [models.UniqueConstraint("field", "response", name="one_response_per_field")]
        ordering = ["field__order"]

    def __str__(self) -> str:
        return f"{self.content}"

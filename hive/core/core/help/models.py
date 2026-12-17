from __future__ import annotations

from django.db import models
from django.db.models import Q
from django_prometheus.models import ExportModelOperationsMixin

from core.course.models import Exercise
from core.messages.models import Response, Thread


class HelpType(models.TextChoices):
    Exercise = "Exercise"
    Medical = "Medical"
    Error = "Error"
    Music = "Music"
    Request = "Request"
    Other = "Other"
    Chat = "Chat"


class HelpResponseType(models.TextChoices):
    Resolve = "Resolve"
    Open = "Open"
    Comment = "Comment"


class HelpStatus(models.TextChoices):
    Resolved = "Resolved"
    Open = "Open"


class HelpVisibility(models.TextChoices):
    AllStaff = "All Staff"
    AllStaffAndCheckers = "All Staff And Checkers"
    AuthorOnly = "Author Only"


class Help(ExportModelOperationsMixin("help"), Thread):  # type: ignore[misc]
    author = models.ForeignKey("management.CourseUser", null=True, on_delete=models.CASCADE, related_name="helps")

    help_type = models.CharField(max_length=20, choices=HelpType.choices, db_index=True)

    help_status = models.CharField(max_length=20, choices=HelpStatus.choices, db_index=True, default=HelpStatus.Open)

    for_exercise = models.ForeignKey(Exercise, blank=True, null=True, on_delete=models.CASCADE)

    visibility = models.CharField(
        max_length=50,
        choices=HelpVisibility.choices,
        db_index=True,
        default=HelpVisibility.AllStaff,
    )

    title = models.CharField(max_length=30, null=False, blank=True)

    def __str__(self) -> str:
        return f"Help: {self.id}"

    class Meta:
        constraints = [
            models.CheckConstraint(
                name="%(app_label)s_%(class)s_require_exercise_if_exercisetype",
                condition=(
                    (Q(help_type=HelpType.Exercise) & Q(for_exercise__isnull=False)) | ~Q(help_type=HelpType.Exercise)
                ),
            ),
        ]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["help_status", "help_type"]),
            models.Index(fields=["for_exercise"]),
        ]


class HelpResponse(ExportModelOperationsMixin("helpresponse"), Response[Help]):  # type: ignore[misc]
    thread = models.ForeignKey(
        Help,
        related_name="responses",
        on_delete=models.CASCADE,
        blank=False,
        null=False,
    )

    contents = models.TextField(default="", blank=True)

    response_type = models.CharField(max_length=20, choices=HelpResponseType.choices, null=False, blank=False)

    base_file_directory = "helps"

    def __str__(self) -> str:
        return f"HelpResponse: by {self.user}"

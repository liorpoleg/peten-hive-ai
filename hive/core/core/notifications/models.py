from django.db import models
from django.db.models import Q
from django_prometheus.models import ExportModelOperationsMixin

from core.assignments.models import Assignment, AssignmentResponseType
from core.help.models import Help, HelpResponseType
from core.management.models import CourseUser


class Notification(ExportModelOperationsMixin("notification"), models.Model):  # type: ignore[misc]
    user = models.ForeignKey(CourseUser, on_delete=models.CASCADE, related_name="notifications")

    time = models.DateTimeField(auto_now_add=True)

    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    help = models.ForeignKey(Help, on_delete=models.CASCADE, null=True, blank=True, related_name="notifications")

    response_type = models.CharField(
        max_length=20,
        default="",
        blank=True,
        choices=AssignmentResponseType.choices + HelpResponseType.choices,
    )
    from_user = models.ForeignKey(CourseUser, on_delete=models.CASCADE, null=True, related_name="sent_notifications")

    comment = models.TextField(blank=True)

    was_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-time", "-id"]
        constraints = [
            # A notification must have either a help or an assignment
            models.CheckConstraint(
                name="notification_has_item",
                condition=(
                    Q(assignment__isnull=True, help__isnull=False) | Q(assignment__isnull=False, help__isnull=True)
                ),
            ),
        ]

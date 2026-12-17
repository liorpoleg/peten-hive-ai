from __future__ import annotations

from django.db import models
from django_prometheus.models import ExportModelOperationsMixin

from core.assignments.models import AssignmentResponse


class AutoCheckStatus(models.TextChoices):
    Handling = "Handling"
    NoCheck = "No Check"
    Built = "Built"
    Finished = "Finished"
    Sending = "Sending"
    Error = "Error"
    Success = "Success"


class AutoCheckRunTrigger(models.TextChoices):
    Initial = "initial", "Initial submission"
    ManualRerun = "manual_rerun", "Manual re-run"


class AutoCheckRun(ExportModelOperationsMixin("autocheckrun"), models.Model):  # type: ignore[misc]
    """One durable, idempotent request to run autochecks for a submission."""

    response = models.ForeignKey(AssignmentResponse, on_delete=models.CASCADE, related_name="autocheck_runs")
    trigger = models.CharField(max_length=20, choices=AutoCheckRunTrigger.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["response"],
                condition=models.Q(trigger=AutoCheckRunTrigger.Initial),
                name="one_initial_autocheck_run_per_response",
            ),
        ]


class Status(ExportModelOperationsMixin("autocheckstatus"), models.Model):  # type: ignore[misc]
    response = models.ForeignKey(AssignmentResponse, on_delete=models.CASCADE, related_name="autocheck_statuses")
    time = models.DateTimeField(auto_now=True)
    action = models.CharField(max_length=20, choices=AutoCheckStatus.choices)
    payload = models.TextField(blank=True, default="")

from typing import Any

from celery import shared_task
from django.utils import timezone

from core.autocheck.checker import Checker
from core.autocheck.models import AutoCheckRun


@shared_task
def run_auto_check(pk: int) -> Any:
    """Claim and execute one persisted run; duplicate task delivery is a no-op."""
    claimed = AutoCheckRun.objects.filter(pk=pk, started_at__isnull=True).update(started_at=timezone.now())
    if not claimed:
        return "AutoCheck run was already started"
    run = AutoCheckRun.objects.select_related("response").get(pk=pk)
    checker = Checker(run.response, run_id=run.pk)
    return checker.check()

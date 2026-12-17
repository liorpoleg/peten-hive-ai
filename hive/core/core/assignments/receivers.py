# ruff: noqa: ARG001
# ARG001: receivers have many kwargs we don't really need
import logging
from functools import partial
from typing import Any

from django.conf import settings
from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from core.api.tracing import tracer
from core.assignments.models import (
    Assignment,
    AssignmentResponse,
    AssignmentResponseType,
)
from core.assignments.signals import response_created
from core.assignments.tasks import assignment_created
from core.autocheck.models import AutoCheckRun, AutoCheckRunTrigger
from core.autocheck.tasks import run_auto_check
from core.management.models import CourseUser

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Assignment)
def assignment_created_hook(*, instance: Assignment, created: bool, **kwargs: Any) -> None:
    if created and settings.HIVE_API_URL:
        assignment_created.delay(instance.pk)


@receiver(response_created, sender=AssignmentResponse)
def auto_check(
    *,
    instance: AssignmentResponse,
    trigger: AutoCheckRunTrigger = AutoCheckRunTrigger.Initial,
    **kwargs: Any,
) -> None:
    """Persist a run before enqueueing it, absorbing duplicate initial signals."""
    if trigger == AutoCheckRunTrigger.Initial:
        run, created = AutoCheckRun.objects.get_or_create(response=instance, trigger=trigger)
    else:
        run = AutoCheckRun.objects.create(response=instance, trigger=trigger)
        created = True
    if created:
        transaction.on_commit(partial(run_auto_check.delay, run.pk))


@receiver(post_delete, sender=Assignment)
def assignment_deleted_signal(*, instance: Assignment, **kwargs: Any) -> None:
    logger.info(f"Assignment {instance.id} deleted, invalidating current assignment")
    # We only want to change valid to not potentially cause races
    # But we can't .save the user because it might still have a pointer to the assignment
    # Nor do we want to trigger signals
    CourseUser.objects.filter(id=instance.user_id).update(valid=False)


@receiver(post_save, sender=AssignmentResponse)
def set_assignment_status(
    *,
    instance: AssignmentResponse,
    created: bool,
    **kwargs: Any,
) -> None:
    with tracer.start_as_current_span("signal.set_assignment_status"):
        _set_assignment_status(instance=instance, created=created)


def _set_assignment_status(*, instance: AssignmentResponse, created: bool) -> None:
    # Update last updated time
    if not instance.segel_only:
        instance.thread.last_updated = instance.date
    instance.thread.last_staff_updated = instance.date

    # Increase check count if this is a newly created check and decide which field to update based on if it's the Autocheck user:
    if created and instance.response_type in [
        AssignmentResponseType.Redo,
        AssignmentResponseType.Done,
    ]:
        if instance.user.username != "autocheck":
            instance.thread.manual_check_count += 1
        instance.thread.total_check_count += 1

    elif created and instance.response_type == AssignmentResponseType.AutoCheck:
        instance.thread.total_check_count += 1

    # Recalculate assignment status
    instance.thread.recalculate_status()

    instance.thread.save()


@receiver(post_delete, sender=AssignmentResponse)
def reset_assignment_status(*, instance: AssignmentResponse, **_: Any) -> None:
    # If deleting the thread, do nothing
    if not instance.thread.responses:
        return

    # Decrease submission count if this is a submission
    if instance.response_type == AssignmentResponseType.Submission:
        instance.thread.submission_count -= 1

    # Decrease check count if this is a check
    elif instance.response_type in [
        AssignmentResponseType.Redo,
        AssignmentResponseType.Done,
    ]:
        if instance.user.username != "autocheck":
            instance.thread.manual_check_count -= 1
        instance.thread.total_check_count -= 1

    elif instance.response_type == AssignmentResponseType.AutoCheck:
        instance.thread.total_check_count -= 1

    # Recalculate assignment status
    instance.thread.recalculate_status()

    instance.thread.save()

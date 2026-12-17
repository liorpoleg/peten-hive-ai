from typing import Any

from django.db.models.signals import post_save
from django.dispatch import receiver

from core.assignments.models import AssignmentResponse
from core.help.models import HelpResponse
from core.notifications.models import Notification


@receiver(post_save, sender=AssignmentResponse)
def assignment_response_created_signal(
    *,
    instance: AssignmentResponse,
    created: bool,
    **_: Any,
) -> None:
    if created:
        notifications = []
        if instance.thread.user != instance.user and not instance.segel_only:
            notifications.append(
                Notification(
                    user=instance.thread.user,
                    assignment=instance.thread,
                    response_type=instance.response_type,
                ),
            )
        for user in instance.thread.subscribed.all():
            if user == instance.user:
                continue
            notifications.append(
                Notification(user=user, assignment=instance.thread, response_type=instance.response_type),
            )
        Notification.objects.filter(assignment=instance.thread, from_user=None).delete()
        Notification.objects.bulk_create(notifications)


@receiver(post_save, sender=HelpResponse)
def help_response_created_signal(*, instance: HelpResponse, created: bool, **_: Any) -> None:
    if created:
        notifications = []
        if instance.thread.user != instance.user and not instance.segel_only:
            notifications.append(
                Notification(user=instance.thread.user, help=instance.thread, response_type=instance.response_type),
            )

        for user in instance.thread.subscribed.all():
            if user == instance.user:
                continue
            notifications.append(Notification(user=user, help=instance.thread, response_type=instance.response_type))
        Notification.objects.filter(help=instance.thread, from_user=None).delete()
        Notification.objects.bulk_create(notifications)

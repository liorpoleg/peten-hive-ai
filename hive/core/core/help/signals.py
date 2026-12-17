from typing import Any

from django.db.models import Q
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from core.help.models import (
    Help,
    HelpResponse,
    HelpResponseType,
    HelpStatus,
    HelpType,
    HelpVisibility,
)
from core.notifications.models import Notification


@receiver(post_save, sender=HelpResponse)
def set_status_and_last_updated(*, instance: HelpResponse, **_: Any) -> None:
    if not instance.segel_only:
        instance.thread.last_updated = instance.date
    instance.thread.last_staff_updated = instance.date

    if instance.thread.responses.filter(segel_only=False).last() == instance:
        match instance.response_type:
            case HelpResponseType.Resolve:
                instance.thread.help_status = HelpStatus.Resolved
            case _:
                instance.thread.help_status = HelpStatus.Open
    instance.thread.save()


@receiver(post_delete, sender=HelpResponse)
def reset_help_status(*, instance: HelpResponse, **kwargs: Any) -> None:
    try:
        # If deleting the thread, do nothing
        if not instance.thread:
            return
    except Help.DoesNotExist:
        return

    last = instance.thread.responses.filter(segel_only=False).last()

    if last:
        match last.response_type:
            case HelpResponseType.Resolve:
                last.thread.help_status = HelpStatus.Resolved
            case _:
                last.thread.help_status = HelpStatus.Open
        last.thread.save()
    else:
        instance.thread.delete()


@receiver(post_save, sender=Help)
def help_post_save_signal(*, instance: Help, **_: Any) -> None:
    # For chats with AuthorOnly visibility,
    # remove subscriptions and notifications for users other than the creator and author.
    if instance.help_type == HelpType.Chat and instance.visibility == HelpVisibility.AuthorOnly and instance.author:
        excluded_subscribers = instance.subscribed.exclude(Q(id__in=[instance.user.id, instance.author.id]))
        if excluded_subscribers.exists():
            instance.subscribed.remove(*excluded_subscribers)

        Notification.objects.filter(help=instance).exclude(Q(user__in=[instance.user, instance.author])).delete()

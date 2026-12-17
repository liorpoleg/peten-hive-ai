import logging
from typing import Any

from django.db import transaction
from django.db.models import Q
from django.db.models.signals import post_delete, post_save, pre_delete
from django.dispatch import receiver

from core.management.models import CourseUser
from core.queues.fs import save_queues_task
from core.queues.models import Queue, QueueClosure, QueueItem
from core.schedule.fs import save_lessons_task

logger = logging.getLogger(__name__)


def queue_updated_signal(instance: Queue, *, prestored: bool = False) -> None:
    """
    General signal for queue updates (both saving and deleting).
    Update current assignment to all students affected by this queue.
    If this is a module queue, save any affected lessons and queues to disk.
    """
    # Get all related objects if they haven't been stored yet
    if not prestored:
        instance.store_related_objects()

    # Set all students whose current queue or user queue contains this queue, and whose state is valid, to invalid.
    CourseUser.objects.filter(id__in=instance.current_students).update(valid=False)

    # If this is a module queue, save any affected lessons and queues to disk.
    if instance.module:
        transaction.on_commit(lambda: save_queues_task.delay(instance.queue_modules))
        transaction.on_commit(lambda: save_lessons_task.delay(instance.lesson_modules))


@receiver(post_save, sender=Queue)
def queue_saved_signal(*, instance: Queue, created: bool = False, **_: Any) -> None:
    # Queues have a closure pointing to themselves for easy fetching of items, create it.
    if created:
        logger.info(
            f"Queue {instance.id} created, saving to disk, invalidating current assignments & creating closures",
        )
        QueueClosure.objects.create(queue=instance, nested_queue=instance, order=[], path=[])
    else:
        logger.info(f"Queue {instance.id} updated, saving to disk & invalidating current assignments")

    queue_updated_signal(instance)


@receiver(post_delete, sender=QueueItem)
def queueitem_deleted_signal(*, instance: QueueItem, **_: Any) -> None:
    # Delete the old closure
    QueueClosure.objects.filter(Q(path__contains=[instance.id])).delete()

    # Fix the order of all items after
    items = list(instance.queue.queue_items.order_by("order").only("id", "order"))
    for item in items[instance.order :]:
        item.order -= 1

    # Update items and closures
    QueueItem.objects.bulk_update(items, ["order"])
    QueueClosure.update_closures(items, instance.queue)

    # Tell parent queue to update
    if not instance.queue.is_deleting:
        queue_updated_signal(instance.queue)


@receiver(pre_delete, sender=Queue)
def queue_pre_deleted_signal(*, instance: Queue, **_: Any) -> None:
    # Mark this queue as deleting to prevent saving children to disk
    Queue.objects.filter(id=instance.id).update(is_deleting=True)
    # Save all related objects for updating during post_delete, as they will no longer be accessible from the DB
    instance.store_related_objects()


@receiver(post_delete, sender=Queue)
def queue_deleted_signal(*, instance: Queue, **_: Any) -> None:
    logger.info(f"Queue {instance.id} deleted, saving to disk & invalidating current assignments")
    # Only now that the queue is updated in db,
    # can we actually save the related objects to disk and recalculate current assignments
    queue_updated_signal(instance, prestored=True)

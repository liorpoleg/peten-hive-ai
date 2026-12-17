from typing import Any

from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_delete, pre_save
from django.dispatch import receiver

from core.course.tasks import update_exercises_by_ids_task
from core.tags.fs import save_tags
from core.tags.models import Tag


@receiver(pre_delete, sender=Tag)
@receiver(pre_save, sender=Tag)
def tag_pre_edited_or_created_or_deleted(*, instance: Tag, **kwargs: Any) -> None:
    # make sure we fetch exercise ids - but not when creating the tag object, only when modifying/deleting it.
    if instance.pk and not instance.exercise_ids:
        instance.store_related_objects()


@receiver(post_delete, sender=Tag)
@receiver(post_save, sender=Tag)
def tag_edited_or_created_or_deleted(*, instance: Tag, **kwargs: Any) -> None:
    save_tags()

    if instance.exercise_ids:
        transaction.on_commit(lambda: update_exercises_by_ids_task.delay(instance.exercise_ids))

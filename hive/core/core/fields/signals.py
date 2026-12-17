from typing import Any

from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from core.course.models import CourseSyncStatus
from core.fields.fs import save_fields
from core.fields.models import FormField


@receiver(post_save, sender=FormField)
@receiver(post_delete, sender=FormField)
def form_edited_or_created_or_deleted(*, instance: FormField, **kwargs: dict[str, Any]) -> None:
    if instance.exercise.sync_status == CourseSyncStatus.Normal:
        transaction.on_commit(lambda: save_fields.delay(instance.exercise.id))

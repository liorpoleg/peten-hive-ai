import os

from celery import shared_task
from django.db.models import QuerySet
from rest_framework.exceptions import ValidationError

from core.api.fs import read_json, write_json
from core.course.fs import DiskLoadingError, create_folders
from core.course.models import Module
from core.queues.serializers import QueueDiskDeserializer, QueueDiskSerializer


@shared_task
def save_queues_task(ids: list[int]) -> None:
    # Save all queue files that reference this queue
    save_queues(Module.objects.filter(id__in=ids))


def save_queues(modules: QuerySet[Module]) -> None:
    modules = modules.prefetch_related("queues", "queues__queue_items")
    for module in modules:
        serialized = QueueDiskSerializer(module.queues.all(), many=True).data
        create_folders(module)
        write_json(serialized, os.path.join(module.local_metadata_path, "queues.json"))


def load_queues(modules: QuerySet[Module]) -> None:
    for module in modules:
        queues_file = os.path.join(module.local_metadata_path, "queues.json")
        if os.path.isfile(queues_file):
            queues = read_json(queues_file)
            queues_with_object = [{"module": module.pk, **queue} for queue in queues]
            try:
                deserialized = QueueDiskDeserializer(data=queues_with_object, many=True)
                deserialized.is_valid(raise_exception=True)
                deserialized.save()
            except ValidationError as e:
                raise DiskLoadingError(f"Invalid file {module}/queues.json: {e.detail}") from None

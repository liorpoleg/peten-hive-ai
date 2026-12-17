import os

from celery import shared_task
from django.conf import settings

from core.api.fs import read_json, write_json
from core.tags.models import Tag
from core.tags.serializers import TagDiskSerializer


@shared_task
def save_tags() -> None:
    """Saves all tags to disk"""
    tags = Tag.objects.all()
    serialized = TagDiskSerializer(tags, many=True).data
    write_json(serialized, os.path.join(settings.GLOBAL_FS_LOCATION, "tags.json"))


def load_tags() -> None:
    """Loads all tags from disk"""
    tags_file = os.path.join(settings.GLOBAL_FS_LOCATION, "tags.json")
    if os.path.isfile(tags_file):
        tags = read_json(tags_file)
        for tag in tags:
            try:
                tag_object = Tag.objects.get(name=tag["name"])
            except Tag.DoesNotExist:
                tag_object = None
            deserialized = TagDiskSerializer(instance=tag_object, data=tag)
            deserialized.is_valid(raise_exception=True)
            deserialized.save()
    # Always save after load to update to latest format
    save_tags()

from typing import Any

from django.core.management.base import BaseCommand
from django.db import transaction

from core.tags.fs import load_tags


class Command(BaseCommand):
    help = "Loads tags from disk"

    @transaction.atomic
    def handle(self, *_: Any, **__: Any) -> None:
        load_tags()

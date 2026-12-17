from typing import Any

from django.core.management.base import BaseCommand
from django.db import transaction

from core.schedule.fs import load_event_tags


class Command(BaseCommand):
    help = "Loads event tags from disk"

    @transaction.atomic
    def handle(self, *_: Any, **__: Any) -> None:
        load_event_tags()

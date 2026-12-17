from typing import Any

from django.core.management.base import BaseCommand
from django.db import transaction

from core.schedule.fs import load_event_categories


class Command(BaseCommand):
    help = "Loads event categories from disk (backward-compatible with event_colors.json)"

    @transaction.atomic
    def handle(self, *_: Any, **__: Any) -> None:
        load_event_categories()

from typing import Any

from django.core.management.base import BaseCommand

from core.course.tasks import load_programs


class Command(BaseCommand):
    help = "Loads programs from disk"

    def handle(self, *_: Any, **__: Any) -> None:
        load_programs()

from typing import Any

from django.core.management.base import BaseCommand
from django.db import transaction

from core.management.models import Clearance, CourseUser, Gender, Status


class Command(BaseCommand):
    help = "Creates service accounts for APIs"

    @transaction.atomic
    def handle(self, *_: Any, **__: Any) -> None:
        CourseUser.objects.create(
            username="api",
            first_name="API",
            last_name="Account",
            clearance=Clearance.Segel,
            gender=Gender.Female,
            status=Status.Present,
        )

        CourseUser.objects.create(
            username="autocheck",
            first_name="Autocheck",
            last_name="Account",
            clearance=Clearance.Segel,
            gender=Gender.Female,
            status=Status.Present,
        )

        print("Created service accounts for APIs")

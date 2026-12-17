from typing import Any

from django.contrib.auth.models import AnonymousUser
from drf_spectacular.generators import SchemaGenerator

from core.management.models import Clearance


class AnonymousCourseUser(AnonymousUser):
    clearance = Clearance.Hanich


class HanichSchemaGenerator(SchemaGenerator):
    def __init__(self, *args: list[Any], **kwargs: dict[str, Any]) -> None:
        super().__init__(*args, **kwargs)  # type: ignore[no-untyped-call]
        AnonymousCourseUser.clearance = Clearance.Hanich


class CheckerSchemaGenerator(SchemaGenerator):
    def __init__(self, *args: list[Any], **kwargs: dict[str, Any]) -> None:
        super().__init__(*args, **kwargs)  # type: ignore[no-untyped-call]
        AnonymousCourseUser.clearance = Clearance.Checker


class SegelSchemaGenerator(SchemaGenerator):
    def __init__(self, *args: list[Any], **kwargs: dict[str, Any]) -> None:
        super().__init__(*args, **kwargs)  # type: ignore[no-untyped-call]
        AnonymousCourseUser.clearance = Clearance.Segel


class AdminSchemaGenerator(SchemaGenerator):
    def __init__(self, *args: list[Any], **kwargs: dict[str, Any]) -> None:
        super().__init__(*args, **kwargs)  # type: ignore[no-untyped-call]
        AnonymousCourseUser.clearance = Clearance.Admin

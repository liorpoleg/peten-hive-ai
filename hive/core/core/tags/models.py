from __future__ import annotations

from django.db import models
from django_prometheus.models import ExportModelOperationsMixin

from core.api.fields import ColorField


class Tag(ExportModelOperationsMixin("tag"), models.Model):  # type: ignore[misc]
    """
    Allows marking and coloring exercises.
    """

    name = models.CharField(max_length=100, unique=True)
    color = ColorField()
    exercise_ids: list[int] = []

    class Meta:
        ordering = ["name"]

    def store_related_objects(self) -> None:
        """
        Store related objects that need to be updated on delete.
        """
        self.exercise_ids = list(self.exercise_set.values_list("id", flat=True))

from __future__ import annotations

from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.forms import model_to_dict
from django_prometheus.models import ExportModelOperationsMixin

from core.course.models import Exercise
from core.management.models import Class


class FormFieldType(models.TextChoices):
    text = "text"
    number = "number"
    multiple = "multiple"
    multiResponse = "multiResponse"  # noqa: N815


class FormField(ExportModelOperationsMixin("formfield"), models.Model):  # type: ignore[misc]
    """
    Response Form Field
    """

    name = models.TextField(blank=False, null=False)
    description = models.TextField(blank=True, null=False)
    metadata = models.JSONField(default=dict)
    type = models.CharField(max_length=25, choices=FormFieldType.choices, blank=False, null=False)
    order = models.IntegerField(blank=False, null=False)
    required = models.BooleanField()
    hanich_responses = models.BooleanField()
    staff_responses = models.BooleanField()
    segel_only = models.BooleanField()
    has_value = models.BooleanField()
    lower_limit = models.IntegerField(blank=True, null=True)
    upper_limit = models.IntegerField(blank=True, null=True)
    exercise = models.ForeignKey(
        Exercise,
        blank=False,
        null=False,
        on_delete=models.CASCADE,
        related_name="form_fields",
    )
    choices = ArrayField(models.CharField(max_length=100, blank=True), blank=True, null=True)
    groups = models.ManyToManyField(Class, blank=True)

    class Meta:
        ordering = ["order"]

    def __str__(self) -> str:
        return f"{self.exercise.name} - {self.name}({self.type})"

    def copy(self, name: str | None, exercise: Exercise, order: int) -> FormField:
        """Create a copy of the field with the given name, exercise and order

        Args:
            name (str | None): The new name, or None to keep the same name
            exercise (Exercise): The new exercise
            order (int): The new order

        Returns:
            FormField: The new field
        """
        field_data = model_to_dict(self, exclude=["id", "groups"])
        field_data.update({"name": name or self.name, "exercise": exercise, "order": order})
        return FormField(**field_data)

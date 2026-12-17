from typing import Any

from rest_framework import serializers

from core.api.models import MT


class CreatableSlugRelatedField(serializers.SlugRelatedField[MT]):
    """A SlugRelatedField that creates the related field if it doesn't exist when fetching it."""

    def to_internal_value(self, data: Any) -> Any:
        try:
            return self.get_queryset().get_or_create(**{self.slug_field: data})[0]
        except (TypeError, ValueError):
            self.fail("invalid")

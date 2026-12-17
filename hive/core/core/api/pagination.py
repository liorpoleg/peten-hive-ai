from collections.abc import Sequence

from django.db.models import QuerySet
from rest_framework.pagination import LimitOffsetPagination

from core.api.models import MT


class PerformanceLimitOffsetPagination(LimitOffsetPagination):
    def get_count(self, queryset: QuerySet[MT] | Sequence[MT]) -> int:
        """
        Use only id when doing count, to speed up query
        """
        try:
            return queryset.values("id").count()  # type: ignore[union-attr]
        except (AttributeError, TypeError):
            return len(queryset)

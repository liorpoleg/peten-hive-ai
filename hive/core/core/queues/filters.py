from django.db.models import QuerySet
from rest_framework.views import APIView

from core.api.filters import ClearanceFilter
from core.api.models import MT
from core.api.types import CourseRequest
from core.queues.models import Queue, QueueItem


class QueueFilter(ClearanceFilter[Queue]):
    model = Queue

    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset.filter(module__isnull=False)

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class QueueItemFilter(ClearanceFilter[QueueItem]):
    model = QueueItem

    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset.filter(module__isnull=False)

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset

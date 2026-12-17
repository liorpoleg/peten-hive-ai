from django.db.models import Q, QuerySet
from rest_framework.views import APIView

from core.api.filters import ClearanceFilter
from core.api.models import MT
from core.api.types import CourseRequest
from core.messages.models import ResponseType, ThreadType


class ThreadFilter(ClearanceFilter[ThreadType]):
    def filter_hanich(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        # Allow hanich to see only threads where they are the user
        return queryset.filter(user=request.user)


class ResponseFilter(ClearanceFilter[ResponseType]):
    def filter_hanich(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        # Allow hanich to see only responses where they are the user of the thread
        return queryset.filter(Q(thread__user=request.user) & Q(segel_only=False))

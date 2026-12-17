from django.db.models import QuerySet
from rest_framework.views import APIView

from core.api.filters import ClearanceFilter
from core.api.models import MT
from core.api.types import CourseRequest
from core.tags.models import Tag


class TagFiler(ClearanceFilter[Tag]):
    model = Tag

    # Allow checkers to see all tags
    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset

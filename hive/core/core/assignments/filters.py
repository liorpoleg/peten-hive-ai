from django.db.models import QuerySet
from rest_framework.views import APIView

from core.api.models import MT
from core.api.types import CourseRequest
from core.assignments.models import Assignment, AssignmentResponse
from core.messages.filters import ResponseFilter, ThreadFilter


class AssignmentFilter(ThreadFilter[Assignment]):
    model = Assignment

    # Allow all staff (checkers, segel) to see all assignments
    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class AssignmentResponseFilter(ResponseFilter[AssignmentResponse]):
    model = AssignmentResponse

    # Allow all staff (checkers, segel) to see all assignment responses
    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset

from django.db.models import Exists, OuterRef, Q, QuerySet
from rest_framework.views import APIView

from core.api.filters import ClearanceFilter
from core.api.models import MT
from core.api.types import CourseRequest
from core.assignments.models import AssignmentResponse
from core.help.models import HelpResponse
from core.management.models import Class, CourseUser, Seating
from core.schedule.models import Event


class CourseUserFilter(ClearanceFilter[CourseUser]):
    model = CourseUser

    def filter_hanich(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        assignment_subquery = AssignmentResponse.objects.filter(
            Q(thread__user=request.user) & Q(user_id=OuterRef("pk")) & Q(hide_checker_name=False) & Q(segel_only=False),
        )
        help_subquery = HelpResponse.objects.filter(
            Q(thread__user=request.user) & Q(user_id=OuterRef("pk")) & Q(hide_checker_name=False) & Q(segel_only=False),
        )
        return queryset.filter(
            Q(id=request.user.id)
            | Q(program_checker=request.user.program)
            | Exists(help_subquery)
            | Exists(assignment_subquery),
        )

    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class ClassFilter(ClearanceFilter[Class]):
    model = Class

    # Allow students to view only event classes
    def filter_hanich(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        filtered = queryset.filter(Exists(Event.objects.filter(attendees=OuterRef("pk"))))
        if request.user.program and request.user.program.hanich_classes_only:
            return filtered.filter(users=request.user)
        return filtered

    # Allow only segel to view these
    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class SeatingFilter(ClearanceFilter[Seating]):
    model = Seating

    # Allow only segel to view these
    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset

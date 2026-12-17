from django.db.models import QuerySet
from rest_framework.views import APIView

from core.api.filters import ClearanceFilter
from core.api.models import MT
from core.api.types import CourseRequest
from core.course.models import Exercise, Module, Program, Subject


class ProgramFilter(ClearanceFilter[Program]):
    model = Program

    # Allow all staff (checkers, segel) to see all programs
    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class SubjectFilter(ClearanceFilter[Subject]):
    model = Subject

    # Allow students to see subjects where at least one assignment is assigned to them
    def filter_hanich(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset.filter(child_modules__child_exercises__assignments__user=request.user).distinct()

    # Allow all staff (checkers, segel) to see all subjects
    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class ModuleFilter(ClearanceFilter[Module]):
    model = Module

    # Allow students to see modules where at least one assignment is assigned to them
    def filter_hanich(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset.filter(child_exercises__assignments__user=request.user).distinct()

    # Allow all staff (checkers, segel) to all modules
    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class ExerciseFilter(ClearanceFilter[Exercise]):
    model = Exercise

    # Allow students to see exercises where at least one assignment is assigned to them
    def filter_hanich(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset.filter(assignments__user=request.user).distinct()

    # Allow all staff (checkers, segel) to see all exercises
    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset

from django.db.models import QuerySet
from rest_framework.views import APIView

from core.api.filters import ClearanceFilter
from core.api.models import MT
from core.api.types import CourseRequest
from core.schedule.models import (
    Event,
    EventAttendee,
    EventCategory,
    EventInstructor,
    EventTag,
    EventTagging,
    Lesson,
    LessonRule,
)


class LessonFilter(ClearanceFilter[Lesson]):
    model = Lesson

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class LessonRuleFilter(ClearanceFilter[LessonRule]):
    model = LessonRule

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class EventFilter(ClearanceFilter[Event]):
    model = Event

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class EventAttendeeFilter(ClearanceFilter[EventAttendee]):
    model = EventAttendee

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class EventCategoryFilter(ClearanceFilter[EventCategory]):
    model = EventCategory

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class EventInstructorFilter(ClearanceFilter[EventInstructor]):
    model = EventInstructor

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class EventTagFilter(ClearanceFilter[EventTag]):
    model = EventTag

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset


class EventTaggingFilter(ClearanceFilter[EventTagging]):
    model = EventTagging

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset

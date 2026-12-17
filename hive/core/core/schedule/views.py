from typing import Any

from drf_spectacular.utils import extend_schema
from rest_framework.response import Response

from core.api.permissions import Permission, PermissionView
from core.api.types import CourseRequest
from core.api.views import ClearanceViewSet, NestedClearanceViewSet, ParentModel
from core.course.serializers import ModuleSegel
from core.management.models import Clearance
from core.schedule.daily_review import DailyReviewCreator
from core.schedule.filters import (
    EventAttendeeFilter,
    EventCategoryFilter,
    EventFilter,
    EventInstructorFilter,
    EventTagFilter,
    EventTaggingFilter,
    LessonFilter,
    LessonRuleFilter,
)
from core.schedule.filtersets import EventFilterSet, LessonFilterSet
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
from core.schedule.permissions import InternalSchedulePermission
from core.schedule.serializers import (
    DailyReviewSerializer,
    EventAttendeeSerializer,
    EventCategorySerializer,
    EventInstructorSerializer,
    EventSerializer,
    EventTaggingSerializer,
    EventTagSerializer,
    LessonRuleSerializer,
    LessonSerializer,
)


@Permission.All(Clearance.Segel)
class LessonViewSet(ClearanceViewSet[Lesson]):
    """
    Lessons
    """

    serializers_class = LessonSerializer
    queryset = (
        Lesson.objects.all()
        .select_related("module", "module__parent_subject", "module__parent_subject__parent_program")
        .order_by(
            "module__parent_subject__parent_program__name",
            "module__parent_subject__symbol",
            "module__parent_subject__name",
            "module__order",
            "module__name",
            "name",
        )
    )
    filter_backends = [LessonFilter]
    filtersets_class = LessonFilterSet


@Permission.All(Clearance.Segel)
class LessonRuleViewSet(NestedClearanceViewSet[LessonRule]):
    """
    Lesson Rules
    """

    serializers_class = LessonRuleSerializer
    queryset = (
        LessonRule.objects.all()
        .select_related(
            "queue__module",
            "queue__module__parent_subject",
            "queue__module__parent_subject__parent_program",
        )
        .prefetch_related("student_groups__program", "student_groups__users")
    )
    filter_backends = [LessonRuleFilter]
    parent_model = ParentModel("lesson", Lesson)


@Permission.All(Clearance.Segel)
class EventViewSet(ClearanceViewSet[Event]):
    """
    Events
    """

    serializers_class = EventSerializer
    queryset = Event.objects.all().select_related("category", "subject").prefetch_related("attendees")
    filter_backends = [EventFilter]
    filtersets_class = EventFilterSet
    permission_classes = [InternalSchedulePermission]


@Permission.Create(Clearance.Segel)
@Permission.Delete(Clearance.Segel)
class EventAttendeeViewSet(ClearanceViewSet[EventAttendee]):
    """
    Event Attendees
    """

    serializers_class = EventAttendeeSerializer
    queryset = EventAttendee.objects.all()
    filter_backends = [EventAttendeeFilter]
    permission_classes = [InternalSchedulePermission]


@Permission.Write(Clearance.Segel)
class EventCategoryViewSet(ClearanceViewSet[EventCategory]):
    """
    Event Categories
    """

    serializers_class = EventCategorySerializer
    queryset = EventCategory.objects.all()
    filter_backends = [EventCategoryFilter]


@Permission.Create(Clearance.Segel)
@Permission.Delete(Clearance.Segel)
class EventInstructorViewSet(ClearanceViewSet[EventInstructor]):
    """
    Event Instructors
    """

    serializers_class = EventInstructorSerializer
    queryset = EventInstructor.objects.all()
    filter_backends = [EventInstructorFilter]
    permission_classes = [InternalSchedulePermission]


@Permission.Write(Clearance.Segel)
class EventTagViewSet(ClearanceViewSet[EventTag]):
    """
    Event Tags
    """

    serializers_class = EventTagSerializer
    queryset = EventTag.objects.all()
    filter_backends = [EventTagFilter]
    permission_classes = [InternalSchedulePermission]


@Permission.Create(Clearance.Segel)
@Permission.Delete(Clearance.Segel)
class EventTaggingViewSet(ClearanceViewSet[EventTagging]):
    """
    Event Taggings
    """

    serializers_class = EventTaggingSerializer
    queryset = EventTagging.objects.all()
    filter_backends = [EventTaggingFilter]
    permission_classes = [InternalSchedulePermission]


@Permission.All(Clearance.Segel)
class DailyReviewView(PermissionView):
    @extend_schema(
        request=DailyReviewSerializer,
        responses=ModuleSegel,
    )
    def post(self, request: CourseRequest, *args: Any, **kwargs: Any) -> Response:
        """
        Create the Daily Review
        """
        serializer = DailyReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        module = DailyReviewCreator(
            date=serializer.validated_data["date"],
            show_lesson_names=serializer.validated_data["show_lesson_names"],
        ).create()
        return Response(ModuleSegel(module).data)

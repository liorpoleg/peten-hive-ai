import time

from django.db.models import (
    Case,
    OuterRef,
    Prefetch,
    Subquery,
    When,
    prefetch_related_objects,
)
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.mixins import CreateModelMixin
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from core.api.permissions import Permission
from core.api.renderers import DownloadRenderer
from core.api.responses import AuthResponse
from core.api.types import CourseRequest
from core.api.views import ClearanceViewSet
from core.assignments.models import Assignment
from core.management.filters import ClassFilter, CourseUserFilter, SeatingFilter
from core.management.filtersets import (
    ClassFilterSet,
    CourseUserFilterSet,
    SeatingFilterSet,
)
from core.management.models import Class, Clearance, CourseUser, Seating
from core.management.permissions import CourseUserMePermission
from core.management.serializers import (
    ClassSerializer,
    CourseUserSerializer,
    MeSerializer,
    RegisterCourseUserSerializer,
    SeatingSerializer,
    SetLessonSerializer,
    SetQueueSerializer,
)

CHECK_IN_MIN_INTERVAL_SECONDS = 10
CHECK_IN_THRESHOLD_FOR_WORK_TIME_SECONDS = 100


@Permission.All(Clearance.Segel)
class SeatingViewSet(ClearanceViewSet[Seating]):
    """
    Maps between user and class, adding seat location
    """

    serializers_class = SeatingSerializer
    queryset = Seating.objects.all()
    filter_backends = [SeatingFilter]
    filtersets_class = SeatingFilterSet


@Permission.Read(Clearance.Hanich)
@Permission.All(Clearance.Segel)
class ClassesViewSet(ClearanceViewSet[Class]):
    """
    Classes
    """

    serializers_class = ClassSerializer
    queryset = Class.objects.all().select_related("program").prefetch_related("users")
    filter_backends = [ClassFilter]
    filtersets_class = ClassFilterSet

    @extend_schema(
        request=SetQueueSerializer,
        responses=None,
    )
    @action(detail=True, methods=["post"])
    def queue(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Sets a queue for all hanichim in a class
        """
        class_obj = self.get_object()
        serializer = SetQueueSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            queue = serializer.validated_data["queue"]
            class_obj.queue = queue
            return Response(status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        request=SetLessonSerializer,
        responses=None,
    )
    @action(detail=True, methods=["post"])
    def lesson(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Sets a lesson for all hanichim in a class
        """
        class_obj = self.get_object()
        serializer = SetLessonSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            lesson = serializer.validated_data["lesson"]
            class_obj.lesson = lesson
            return Response(status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        request=None,
        responses=None,
    )
    @action(detail=True, methods=["post"])
    def auto_seat(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Sets a lesson for all hanichim in a class
        """
        class_obj = self.get_object()
        Seating.objects.filter(classroom=class_obj).update(
            hanich=Case(
                When(hostname__isnull=True, then=None),
                default=Subquery(CourseUser.objects.filter(hostname=OuterRef("hostname")).values("id")[:1]),
            ),
        )
        return Response(status=status.HTTP_200_OK)

    @action(detail=True, methods=["patch"])
    def unassign_override_queues(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Unassigns override queues from all students in this class who have them
        """
        class_obj = self.get_object()
        students_with_override = CourseUser.objects.filter(
            classes__id=class_obj.id,
            clearance=Clearance.Hanich,
            override_queue__isnull=False,
        )
        students_with_override.update(override_queue=None, valid=False)
        return Response(status=status.HTTP_200_OK)


class RegisterCourseUserViewSet(GenericViewSet, CreateModelMixin):  # type: ignore[type-arg]
    """
    Special View for registration
    """

    model = CourseUser
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterCourseUserSerializer


@Permission.Read(Clearance.Hanich)
@Permission.Update(Clearance.Segel)
@Permission.All(Clearance.Admin)
class CourseUserViewSet(ClearanceViewSet[CourseUser]):
    """
    Users
    """

    serializers_class = CourseUserSerializer
    queryset = CourseUser.objects.all().prefetch_related("classes", "mentees")
    filter_backends = [CourseUserFilter]
    filtersets_class = CourseUserFilterSet

    @extend_schema(
        request=MeSerializer,
        responses=MeSerializer,
    )
    @action(detail=False, methods=["GET", "PATCH"], permission_classes=[CourseUserMePermission])
    def me(self, request: CourseRequest) -> HttpResponse:
        """
        Returns full profile details of the current user
        """
        prefetch_related_objects(
            [request.user],
            Prefetch(
                "current_assignment_options",
                queryset=Assignment.objects.order_by(
                    "exercise__parent_module__parent_subject__symbol",
                    "exercise__parent_module__parent_subject__name",
                    "exercise__parent_module__order",
                    "exercise__parent_module__name",
                    "id",  # The order the user got the exercises
                ),
            ),
            "current_assignment_options__exercise",
            "current_assignment_options__exercise__parent_module",
            "current_assignment_options__exercise__parent_module__parent_subject",
        )

        if request.method == "PATCH":
            serializer = MeSerializer(request.user, data=request.data, partial=True, context={"request": request})
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)
        serializer = MeSerializer(request.user)
        return Response(serializer.data)

    @extend_schema(exclude=True)
    @action(detail=False, methods=["GET"])
    def is_segel(self, request: CourseRequest) -> HttpResponse:
        """
        Checks if Segel
        """
        if request.user.clearance < Clearance.Segel:
            raise PermissionDenied

        return Response()

    @extend_schema(exclude=True)
    @action(detail=False, methods=["GET"])
    def is_checker(self, request: CourseRequest) -> HttpResponse:
        """Checks whether the current user may act as a checker."""
        if request.user.clearance < Clearance.Checker:
            raise PermissionDenied

        return Response()

    @extend_schema(exclude=True)
    @action(detail=False, methods=["GET"])
    def is_admin(self, request: CourseRequest) -> HttpResponse:
        """
        Checks if Admin
        """
        if request.user.clearance < Clearance.Admin:
            raise PermissionDenied

        return Response()

    @extend_schema(request=None, responses={(200, "application/json"): OpenApiTypes.OBJECT})
    @action(detail=False, methods=["PUT"], permission_classes=[CourseUserMePermission])
    def check_in(self, request: CourseRequest) -> HttpResponse:
        """
        Checks in, informing the system that the student is present
        """
        current_time = round(time.time())
        delta = current_time - request.user.last_checked_in

        # If last checked in less than 10s ago, do nothing
        if delta < CHECK_IN_MIN_INTERVAL_SECONDS:
            return Response()

        # Update last check in time
        request.user.last_checked_in = current_time
        request.user.save()

        # If last checked in no more than 100s ago, count it as work time
        if delta < CHECK_IN_THRESHOLD_FOR_WORK_TIME_SECONDS:
            current_assignment = request.user.current_assignment
            if current_assignment:
                current_assignment.work_time += delta
                current_assignment.save()

        return Response()

    @extend_schema(
        request=None,
        responses={
            (200, "application/octet-stream"): OpenApiTypes.BINARY,
        },
    )
    @action(detail=True, renderer_classes=[DownloadRenderer])
    def avatar(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        User Avatars
        """
        user = self.get_object()
        if not user.avatar or not user.avatar_filename:
            raise NotFound
        return AuthResponse(
            name=user.avatar_filename,
            path=user.avatar.url,
        )

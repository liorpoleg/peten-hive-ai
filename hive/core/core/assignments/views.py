from django.db.models import Prefetch, Q, QuerySet
from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.api.permissions import AllowNone, Permission
from core.api.types import CourseRequest
from core.api.views import ClearanceViewSet, ParentModel
from core.assignments.filters import AssignmentFilter, AssignmentResponseFilter
from core.assignments.filtersets import AssignmentFilterSet, AssignmentNotificationFilterSet
from core.assignments.models import (
    Assignment,
    AssignmentResponse,
    AssignmentResponseContent,
    AssignmentResponseType,
    AssignmentStatus,
)
from core.assignments.serializers import (
    AssignmentNotificationSerializer,
    AssignmentResponseSerializer,
    AssignmentSerializer,
)
from core.assignments.signals import response_created
from core.autocheck.models import AutoCheckRunTrigger
from core.management.models import Clearance
from core.messages.views import ResponseViewSet, ThreadViewSet
from core.notifications.models import Notification


class AssignmentViewSet(ThreadViewSet[Assignment]):
    """
    Assignments
    """

    serializers_class = AssignmentSerializer
    filter_backends = [AssignmentFilter]  # type: ignore[assignment]
    filtersets_class = AssignmentFilterSet

    def get_queryset(self) -> QuerySet[Assignment]:
        notification_filter = Q(user=self.request.user) & Q(from_user__isnull=False) if self.request.user.id else Q()

        return (
            Assignment.objects.all()
            .select_related("user", "exercise", "checker")
            .prefetch_related(
                "subscribed",
                Prefetch(
                    "notifications",
                    queryset=Notification.objects.filter(notification_filter),
                ),
            )
        )


@Permission.Read(Clearance.Segel)
class AssignmentNotificationViewSet(ClearanceViewSet[Assignment]):
    """
    Assignment Notifications
    """

    serializers_class = AssignmentNotificationSerializer
    queryset = (
        Assignment.objects.filter(assignment_status=AssignmentStatus.Submitted)
        .order_by("last_staff_updated", "id")
        .select_related("exercise", "user", "exercise__parent_module")
    )
    filter_backends = [AssignmentFilter]
    filtersets_class = AssignmentNotificationFilterSet

    def get_permissions(self) -> list[type[IsAuthenticated]]:  # type: ignore[override]
        """
        Don't allow retrieve
        """
        if self.action in ["retrieve"]:
            self.permission_classes = [AllowNone]
        return super().get_permissions()  # type: ignore[return-value]

    def filter_queryset(self, queryset: QuerySet[Assignment]) -> QuerySet[Assignment]:
        return super().filter_queryset(queryset)[:100]


# This inherits its permissions from ResponseViewSet
class AssignmentResponseViewSet(ResponseViewSet[AssignmentResponse]):
    """
    Assignment Response
    """

    serializers_class = AssignmentResponseSerializer
    queryset = AssignmentResponse.objects.all().prefetch_related("autocheck_statuses")
    filter_backends = [AssignmentResponseFilter]
    parent_model = ParentModel("thread", Assignment)
    model = AssignmentResponse

    def get_queryset(self) -> QuerySet[AssignmentResponse]:
        """Prefetch and filter response content such that students do not see segel only fields

        Returns:
            QuerySet[AssignmentResponse]: The queryset of this view, with contents prefetched
        """
        queryset: QuerySet[AssignmentResponse] = super().get_queryset()
        contents_queryset = (
            AssignmentResponseContent.objects.all()
            if self.request.user.clearance >= Clearance.Checker
            else AssignmentResponseContent.objects.filter(
                Q(field__segel_only=False)
                & Q(Q(field__groups__isnull=True) | Q(field__groups__users__in=[self.request.user])),
            )
        )
        return queryset.prefetch_related(Prefetch("contents", queryset=contents_queryset))

    # N803: parentId is part of the url, and named after naming conventions frontend
    @extend_schema(
        request=None,
        responses=None,
    )
    @action(detail=True, filter_backends=[], methods=["post"])
    def rerun_autochecks(self, request: CourseRequest, pk: int, parentId: int) -> HttpResponse:  # noqa: N803
        """
        Gets items from queue and all nested queues
        """
        response = self.get_object()
        if response.response_type != AssignmentResponseType.Submission:
            raise RuntimeError("AutoChecks can only be run on submissions")
        response_created.send(
            sender=AssignmentResponse,
            instance=response,
            trigger=AutoCheckRunTrigger.ManualRerun,
        )
        return Response(status=status.HTTP_200_OK)

from django.db.models import Count, F, Prefetch, Q, QuerySet
from django.db.models.signals import post_save
from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from core.api.models import MT
from core.api.pagination import PerformanceLimitOffsetPagination
from core.api.permissions import AllowNone, Permission
from core.api.types import CourseRequest
from core.api.views import ClearanceViewSet, ParentModel
from core.help.filters import HelpFilter, HelpResponseFilter
from core.help.filtersets import HelpFilterSet, HelpNotificationFilterSet
from core.help.models import Help, HelpResponse, HelpStatus, HelpType
from core.help.permissions import HelpBulkRespondPermission, TopHelpResponsePermission
from core.help.serializers import (
    HelpNotificationSerializer,
    HelpResponseBulk,
    HelpResponseSegel,
    HelpResponseSerializer,
    HelpSerializer,
    TopHelpResponseChecker,
)
from core.management.models import Clearance
from core.messages.views import ResponseViewSet, ThreadViewSet
from core.notifications.models import Notification


@Permission.Create(Clearance.Hanich)
class HelpViewSet(ThreadViewSet[Help]):
    """
    Helps
    """

    pagination_class = PerformanceLimitOffsetPagination
    serializers_class = HelpSerializer
    filter_backends = [OrderingFilter, HelpFilter]  # type: ignore[assignment]
    ordering_fields = ["last_response"]
    ordering = ["last_response"]
    filtersets_class = HelpFilterSet

    def get_queryset(self) -> QuerySet[Help]:
        clearance_filter = Q(segel_only=False) if self.request.user.clearance < Clearance.Checker else Q()
        last_response = (
            F("last_updated") if self.request.user.clearance < Clearance.Checker else F("last_staff_updated")
        )
        notification_filter = Q(user=self.request.user) & Q(from_user__isnull=False) if self.request.user.id else Q()

        return (
            Help.objects.all()
            .annotate(last_response=last_response)
            .select_related(
                "for_exercise",
                "for_exercise__parent_module",
                "for_exercise__parent_module__parent_subject",
                "checker",
            )
            .prefetch_related(
                Prefetch("responses", queryset=HelpResponse.objects.filter(clearance_filter)),
                "for_exercise__tags",
                "subscribed",
                Prefetch(
                    "notifications",
                    queryset=Notification.objects.filter(notification_filter),
                ),
            )
        )

    def perform_create(self, serializer: BaseSerializer[MT]) -> None:
        if self.request.user.clearance < Clearance.Segel:
            serializer.save(user=self.request.user)
        else:
            serializer.save(author=self.request.user)

    @extend_schema(
        request=HelpResponseBulk(),
        responses=HelpResponseSegel(many=True),
    )
    @action(detail=False, methods=["POST"], pagination_class=None, permission_classes=[HelpBulkRespondPermission])
    def bulk_respond(self, request: CourseRequest) -> HttpResponse:
        """
        Respond in bulk to all filtered helps
        """
        serializer = HelpResponseBulk(data=request.data)
        serializer.is_valid(raise_exception=True)
        helps = self.filter_queryset(self.get_queryset())
        responses = HelpResponse.objects.bulk_create(
            [
                HelpResponse(thread=help_object, user=self.request.user, **serializer.validated_data)
                for help_object in helps
            ],
        )
        for response in responses:
            post_save.send(sender=HelpResponse, instance=response, created=True)
        output_serializer = HelpResponseSegel(responses, many=True)
        headers = self.get_success_headers(output_serializer.data)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    @extend_schema(
        responses=TopHelpResponseChecker(many=True),
    )
    @action(
        detail=True,
        methods=["GET"],
        pagination_class=None,
        filter_backends=[],
        permission_classes=[TopHelpResponsePermission],
    )
    def top_responses(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Gets top responses for this help - never for chats.
        """
        help_object = self.get_object()
        query = (
            Q(thread__for_exercise=help_object.for_exercise)
            if help_object.for_exercise
            else Q(thread__help_type__in=[help_object.help_type if help_object.help_type != HelpType.Chat else None])
        )
        responses = (
            HelpResponse.objects.filter(query & Q(user__clearance__gte=Clearance.Checker))
            .values("contents")
            .annotate(contents_count=Count("contents"))
            .order_by("-contents_count")[:3]
        )
        serializer = TopHelpResponseChecker(responses, many=True)  # type: ignore[arg-type]
        return Response(serializer.data, status=status.HTTP_200_OK)


@Permission.Read(Clearance.Segel)
class HelpNotificationViewSet(ClearanceViewSet[Help]):
    """
    Help Notifications
    """

    serializers_class = HelpNotificationSerializer
    queryset = (
        Help.objects.filter(help_status=HelpStatus.Open).order_by("last_staff_updated", "id").select_related("user")
    )

    filter_backends = [HelpFilter]
    filtersets_class = HelpNotificationFilterSet

    def get_permissions(self) -> list[type[IsAuthenticated]]:  # type: ignore[override]
        """
        Don't allow retrieve
        """
        if self.action in ["retrieve"]:
            self.permission_classes = [AllowNone]
        return super().get_permissions()  # type: ignore[return-value]

    def filter_queryset(self, queryset: QuerySet[Help]) -> QuerySet[Help]:
        return super().filter_queryset(queryset)[:100]


class HelpResponseViewSet(ResponseViewSet[HelpResponse]):
    """
    Help Responses
    """

    serializers_class = HelpResponseSerializer
    queryset = HelpResponse.objects.all()
    filter_backends = [HelpResponseFilter]
    parent_model = ParentModel("thread", Help)
    model = HelpResponse

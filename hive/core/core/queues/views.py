from django.db import transaction
from django.http import HttpResponse
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from core.api.permissions import Permission
from core.api.types import CourseRequest
from core.api.views import ClearanceViewSet, NestedClearanceViewSet, ParentModel
from core.assignments.models import Assignment, AssignmentStatus
from core.management.models import Clearance
from core.queues.filters import QueueFilter, QueueItemFilter
from core.queues.filtersets import QueueFilterSet
from core.queues.models import Queue, QueueItem, QueueRule
from core.queues.serializers import (
    DuplicateQueueSerializer,
    QueueItemMoveSerializer,
    QueueItemSerializer,
    QueueSegel,
    QueueSerializer,
)


@Permission.Read(Clearance.Checker)
@Permission.All(Clearance.Segel)
class QueueViewSet(ClearanceViewSet[Queue]):
    """
    Queues.
    """

    serializers_class = QueueSerializer
    queryset = (
        Queue.objects.all()
        .order_by(
            "module__parent_subject__parent_program__name",
            "module__parent_subject__symbol",
            "module__parent_subject__name",
            "module__order",
            "module__name",
            "user__number",
            "name",
        )
        .select_related(
            "module",
            "module__parent_subject",
            "module__parent_subject__parent_program",
            "user",
            "user__program",
        )
    )
    filter_backends = [QueueFilter]
    filtersets_class = QueueFilterSet

    @extend_schema(
        request=None,
        responses=None,
    )
    @action(detail=True, filter_backends=[], methods=["post"])
    def delete_new(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Delete all new assignments
        """
        queue = self.get_object()
        Assignment.objects.filter(
            assignment_status=AssignmentStatus.New,
            exercise__used_in_queues__queue__ancestors__queue=queue,
        ).delete()
        return Response()

    @extend_schema(
        request=DuplicateQueueSerializer,
        responses={
            200: OpenApiResponse(response=QueueSegel()),
        },
    )
    @action(detail=True, filter_backends=[], methods=["post"])
    @transaction.atomic
    def duplicate(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Make a copy of the queue
        """
        queue = self.get_object()
        serializer = DuplicateQueueSerializer(
            data={
                **request.data,
                "module": queue.module.id if queue.module is not None else None,
                "user": queue.user.id if queue.user is not None else None,
            },
        )
        serializer.is_valid(raise_exception=True)
        new_queue = Queue.objects.create(name=serializer.validated_data["name"], module=queue.module, user=queue.user)
        QueueItem.objects.create(
            queue=new_queue,
            nested_queue=queue,
            order=0,
            enabled=True,
            queue_rule=QueueRule.WaitForDone,
        ).expand()
        response_serializer = QueueSegel(new_queue, context={"request": request})
        return Response(response_serializer.data)


@Permission.All(Clearance.Segel)
class QueueItemViewSet(NestedClearanceViewSet[QueueItem]):
    """
    Queue Items
    """

    model = QueueItem
    serializers_class = QueueItemSerializer
    queryset = QueueItem.objects.all().prefetch_related(
        "exercise",
        "exercise__tags",
        "exercise__parent_module",
        "exercise__parent_module__parent_subject",
        "nested_queue",
        "nested_queue__module",
    )
    filter_backends = [QueueItemFilter]
    parent_model = ParentModel("queue", Queue)

    # N803: parentId is part of the url, and named after naming conventions frontend
    @extend_schema(
        request=None,
        responses=None,
    )
    @action(detail=True, filter_backends=[], methods=["post"])
    def expand(self, request: CourseRequest, pk: int, parentId: int) -> HttpResponse:  # noqa: N803
        """
        Gets items from queue and all nested queues
        """
        queue_item = self.get_object()
        queue_item.expand()
        return Response(status=status.HTTP_200_OK)

    # N803: parentId is part of the url, and named after naming conventions frontend
    @extend_schema(
        request=QueueItemMoveSerializer,
        responses=QueueItemSerializer.Segel,
    )
    @action(detail=True, methods=["post"])
    def move(self, request: CourseRequest, pk: int, parentId: int) -> Response:  # noqa: N803
        item = self.get_object()
        serializer = QueueItemMoveSerializer(item, data=request.data)
        serializer.is_valid(raise_exception=True)
        item = serializer.save()
        return Response(QueueItemSerializer.Segel(item, context={"request": request}).data, status=status.HTTP_200_OK)

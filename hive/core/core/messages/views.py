from abc import ABC
from collections.abc import Sequence

from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from core.api.filters import ClearanceFilter
from core.api.models import MT
from core.api.permissions import Permission
from core.api.renderers import DownloadRenderer
from core.api.responses import AuthResponse
from core.api.types import CourseRequest
from core.api.views import ClearanceViewSet, NestedClearanceViewSet
from core.management.models import Clearance
from core.messages.models import ResponseType, ThreadType


@Permission.Read(Clearance.Hanich)
@Permission.Update(Clearance.Checker)
@Permission.All(Clearance.Segel)
class ThreadViewSet(
    ClearanceViewSet[ThreadType],
    ABC,
):
    """
    Threads
    """

    @extend_schema(
        request=None,
        responses=None,
    )
    @action(detail=True, methods=["put"])
    def subscribe(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Subscribe to receive notifications from a thread
        """
        if request.user.clearance < Clearance.Checker:
            raise PermissionDenied("You do not have permission to perform this action")
        thread = self.get_object()
        thread.subscribed.add(request.user)
        return Response(status=status.HTTP_200_OK)

    @extend_schema(
        request=None,
        responses=None,
    )
    @action(detail=True, methods=["put"])
    def unsubscribe(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Unsubscribe
        """
        if request.user.clearance < Clearance.Checker:
            raise PermissionDenied("You do not have permission to perform this action")
        thread = self.get_object()
        thread.subscribed.remove(request.user)
        return Response(status=status.HTTP_200_OK)

    @extend_schema(
        request=None,
        responses=None,
    )
    @action(detail=True, methods=["put"])
    def lock(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Lock a thread for editing
        """
        if request.user.clearance < Clearance.Checker:
            raise PermissionDenied("You do not have permission to perform this action")
        thread = self.get_object()
        thread.checker = request.user
        thread.save()
        return Response(status=status.HTTP_200_OK)

    @extend_schema(
        request=None,
        responses=None,
    )
    @action(detail=True, methods=["put"])
    def unlock(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Unlock thread editing
        """
        if request.user.clearance < Clearance.Checker:
            raise PermissionDenied("You do not have permission to perform this action")
        thread = self.get_object()
        thread.checker = None
        thread.save()
        return Response(status=status.HTTP_200_OK)


@Permission.Read(Clearance.Hanich)
@Permission.Update(Clearance.Checker)
@Permission.Create(Clearance.Hanich)
@Permission.All(Clearance.Segel)
class ResponseViewSet(NestedClearanceViewSet[ResponseType], ABC):
    """
    Responses
    """

    filter_backends: Sequence[type[ClearanceFilter[ResponseType]]]  # type: ignore[assignment]

    def perform_create(self, serializer: BaseSerializer[MT]) -> None:
        serializer.save(user=self.request.user)

    # N803: parentId is part of the url, and named after naming conventions frontend
    @extend_schema(
        request=None,
        responses={
            (200, "application/octet-stream"): OpenApiTypes.BINARY,
        },
    )
    @action(detail=True, renderer_classes=[DownloadRenderer])
    def student_files(self, request: CourseRequest, parentId: int, pk: int) -> HttpResponse:  # noqa: N803
        """
        Files attached to a response
        """
        response_object = self.get_object()
        if not response_object.file or not response_object.file_name:
            raise NotFound

        return AuthResponse(
            name=response_object.file_name,
            path=response_object.file.url,
        )

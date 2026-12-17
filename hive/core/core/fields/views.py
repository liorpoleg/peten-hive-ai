from typing import Any

from django.contrib.postgres.expressions import ArraySubquery
from django.db import transaction
from django.db.models import Count, F, OuterRef
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.decorators import action
from rest_framework.response import Response

from core.api.permissions import Permission
from core.api.types import CourseRequest
from core.api.views import NestedClearanceViewSet, ParentModel
from core.assignments.models import AssignmentResponseContent, AssignmentResponseType
from core.course.models import Exercise
from core.fields.filters import FormFieldFilter
from core.fields.models import FormField
from core.fields.permissions import TopFieldResponsePermission
from core.fields.serializers import (
    DuplicateFormFieldSerializer,
    FormFieldChecker,
    FormFieldSerializer,
    FormFieldTopResponse,
)
from core.management.models import Clearance


@Permission.Read(Clearance.Hanich)
@Permission.All(Clearance.Segel)
class FormFieldViewSet(NestedClearanceViewSet[FormField]):
    """
    Exercise Form Fields
    """

    model = FormField
    serializers_class = FormFieldSerializer
    queryset = FormField.objects.all().prefetch_related("groups")
    filter_backends = [FormFieldFilter]
    parent_model = ParentModel("exercise", Exercise)

    @extend_schema(
        responses={
            200: OpenApiResponse(response=FormFieldTopResponse(many=True)),
        },
        request=None,  # Specify if there are any request parameters
    )
    @action(detail=False, methods=["GET"], pagination_class=None, permission_classes=[TopFieldResponsePermission])
    def list_with_top_results(self, request: CourseRequest, *args: Any, **kwargs: Any) -> Response:
        queryset = self.filter_queryset(
            self.get_queryset().annotate(
                top_responses=ArraySubquery(
                    AssignmentResponseContent.objects.filter(
                        field__pk=OuterRef("pk"),
                        response__response_type__in=[
                            AssignmentResponseType.Done,
                            AssignmentResponseType.Redo,
                            AssignmentResponseType.Comment,
                        ],
                        response__user__clearance__gte=Clearance.Checker,
                    )
                    .values("content")
                    .annotate(content_count=Count("content"))
                    .order_by("-content_count")
                    .values("content")[:3],
                ),
            ),
        )

        serializer = FormFieldTopResponse(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        request=DuplicateFormFieldSerializer,
        responses={
            200: OpenApiResponse(response=FormFieldChecker()),
        },
    )
    @action(detail=True, filter_backends=[], methods=["post"])
    @transaction.atomic
    def duplicate(self, request: CourseRequest, parentId: int, pk: int) -> Response:  # noqa: N803
        """
        Make a copy of the field
        """
        field = self.get_object()
        serializer = DuplicateFormFieldSerializer(data={**request.data})
        serializer.is_valid(raise_exception=True)

        # Move the fields after us
        FormField.objects.filter(exercise=field.exercise, order__gt=field.order).update(order=F("order") + 1)

        # Create new field as copy of original with new name and order
        new_field = field.copy(name=serializer.validated_data["name"], exercise=field.exercise, order=field.order + 1)
        new_field.save()

        # Copy groups
        new_field.groups.set(field.groups.all())

        response_serializer = FormFieldChecker(new_field)
        return Response(response_serializer.data)

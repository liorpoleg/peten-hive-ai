from django.db.models import Q, QuerySet
from rest_framework.views import APIView

from core.api.filters import ClearanceFilter
from core.api.models import MT
from core.api.types import CourseRequest
from core.fields.models import FormField


class FormFieldFilter(ClearanceFilter[FormField]):
    model = FormField

    def filter_hanich(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset.filter(
            Q(exercise__assignments__user=request.user)
            & Q(segel_only=False)
            & Q(Q(groups__isnull=True) | Q(groups__users__in=[request.user])),
        ).distinct()  # Remove duplicates in case hanich is in multiple groups

    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset

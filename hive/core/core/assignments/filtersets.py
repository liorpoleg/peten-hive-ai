from django.db.models import Q, QuerySet
from django_filters import FilterSet, ModelChoiceFilter, ModelMultipleChoiceFilter
from django_filters.fields import CSVWidget
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from core.api.filters import ClearanceFilterSet
from core.assignments.models import Assignment
from core.queues.models import Queue
from core.tags.models import Tag


class AssignmentHanich(FilterSet):
    class Meta:
        model = Assignment
        fields = {
            "exercise__id": ["exact"],
            "exercise__parent_module__id": ["exact"],
        }


class AssignmentChecker(AssignmentHanich):
    queue__id = extend_schema_field(OpenApiTypes.INT)(
        ModelChoiceFilter(queryset=Queue.objects.all(), method="filter_queue"),
    )  # type: ignore[type-var]

    def filter_queue(self, queryset: QuerySet[Assignment], name: str, value: Queue) -> QuerySet[Assignment]:
        return queryset.filter(Q(exercise__used_in_queues__queue__ancestors__queue=value))

    exercise__tags__id__in = extend_schema_field(OpenApiTypes.INT)(
        ModelMultipleChoiceFilter(widget=CSVWidget, lookup_expr="in", queryset=Tag.objects.all(), method="filter_tags"),
    )  # type: ignore[type-var]

    def filter_tags(self, queryset: QuerySet[Assignment], name: str, value: list[Tag]) -> QuerySet[Assignment]:
        if not value:
            return queryset
        return queryset.filter(exercise__tags__in=value).distinct()

    class Meta(AssignmentHanich.Meta):
        fields = {
            **AssignmentHanich.Meta.fields,
            "user__id": ["in"],
            "exercise__id": ["exact"],
            "exercise__parent_module__parent_subject__id": ["exact"],
        }


class AssignmentSegel(AssignmentChecker):
    class Meta(AssignmentChecker.Meta):
        fields = {
            **AssignmentChecker.Meta.fields,
            "user__classes__id": ["exact", "in"],  # see filter_queryset() for removing duplicates
            "user__mentor__id": ["exact", "in"],
            "user__program__id": ["in"],
        }

    def filter_queryset(self, queryset: QuerySet[Assignment]) -> QuerySet[Assignment]:
        queryset = super().filter_queryset(queryset)
        # filtering based on the user's class returns duplicates if the user is seated more than once in the same class, so we remove them
        return queryset.distinct()


AssignmentFilterSet = ClearanceFilterSet(
    "AssignmentFilterSet",
    hanich=AssignmentHanich,
    checker=AssignmentChecker,
    segel=AssignmentSegel,
)


class AssignmentNotificationHanich(FilterSet):
    class Meta:
        model = Assignment
        fields: dict[str, list[str]] = {}


class AssignmentNotificationSegel(AssignmentNotificationHanich):
    class Meta(AssignmentNotificationHanich.Meta):
        fields = {
            **AssignmentNotificationHanich.Meta.fields,
            "user__id": ["in"],
            "user__classes__id": ["exact"],  # see filter_queryset() for removing duplicates
            "user__mentor__id": ["exact"],
            "last_staff_updated": ["gt"],
        }

    def filter_queryset(self, queryset: QuerySet[Assignment]) -> QuerySet[Assignment]:
        queryset = super().filter_queryset(queryset)
        # filtering based on the user's class returns duplicates if the user is seated more than once in the same class, so we remove them
        return queryset.distinct()


AssignmentNotificationFilterSet = ClearanceFilterSet(
    "AssignmentNotificationFilterSet",
    hanich=AssignmentNotificationHanich,
    segel=AssignmentNotificationSegel,
)

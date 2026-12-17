from django.db.models import Q, QuerySet
from django_filters import FilterSet, ModelChoiceFilter, ModelMultipleChoiceFilter
from django_filters.fields import CSVWidget
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from core.api.filters import ClearanceFilterSet
from core.course.models import Program
from core.management.models import Class, Clearance, CourseUser
from core.queues.models import Queue


class QueueHanich(FilterSet):
    class Meta:
        model = Queue
        fields: dict[str, list[str]] = {}


class QueueChecker(QueueHanich):
    """Filter queues"""

    class Meta(QueueHanich.Meta):
        fields = {
            **QueueHanich.Meta.fields,
            "module": ["exact", "isnull"],
        }


class QueueSegel(QueueChecker):
    """Filter queues"""

    program__id__in = extend_schema_field(OpenApiTypes.INT)(
        ModelMultipleChoiceFilter(
            widget=CSVWidget,
            lookup_expr="in",
            queryset=Program.objects.all(),
            method="filter_programs",
        ),
    )  # type: ignore[type-var]

    class__id = extend_schema_field(OpenApiTypes.INT)(
        ModelChoiceFilter(queryset=Class.objects.all(), method="filter_class"),
    )  # type: ignore[type-var]

    mentor__id = extend_schema_field(OpenApiTypes.INT)(
        ModelChoiceFilter(queryset=CourseUser.objects.filter(clearance__gte=Clearance.Segel), method="filter_mentor"),
    )  # type: ignore[type-var]

    def filter_programs(self, queryset: QuerySet[Queue], name: str, value: list[Program]) -> QuerySet[Queue]:
        if not value:
            return queryset
        return queryset.filter(Q(module__parent_subject__parent_program__in=value) | Q(user__program__in=value))

    def filter_class(self, queryset: QuerySet[Queue], name: str, value: Class) -> QuerySet[Queue]:
        return queryset.filter(
            Q(users__classes=value) | Q(user_queue_users__classes=value) | Q(override_queue_users__classes=value),
        ).distinct()

    def filter_mentor(self, queryset: QuerySet[Queue], name: str, value: CourseUser) -> QuerySet[Queue]:
        return queryset.filter(
            Q(users__mentor=value) | Q(user_queue_users__mentor=value) | Q(override_queue_users__mentor=value),
        ).distinct()

    class Meta(QueueHanich.Meta):
        fields = {
            **QueueChecker.Meta.fields,
            "user": ["exact", "isnull"],
        }


QueueFilterSet = ClearanceFilterSet(
    "QueueFilterSet",
    hanich=QueueHanich,
    checker=QueueChecker,
    segel=QueueSegel,
)

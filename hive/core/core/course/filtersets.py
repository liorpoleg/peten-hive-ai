from django.db.models import F, Q, QuerySet
from django_filters import FilterSet, ModelChoiceFilter, ModelMultipleChoiceFilter
from django_filters.fields import CSVWidget
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from core.api.filters import ClearanceFilterSet
from core.api.models import ArrayAppend
from core.course.models import Exercise, Module, Program, Subject
from core.queues.models import Queue
from core.tags.models import Tag


class ProgramHanich(FilterSet):
    class Meta:
        model = Program
        fields: dict[str, list[str]] = {}


class ProgramChecker(ProgramHanich):
    class Meta(ProgramHanich.Meta):
        fields = {
            **ProgramHanich.Meta.fields,
            "id": ["in"],
        }


ProgramFilterSet = ClearanceFilterSet(
    "ProgramFilterSet",
    hanich=ProgramHanich,
    checker=ProgramChecker,
)


class SubjectHanich(FilterSet):
    class Meta:
        model = Subject
        fields: dict[str, list[str]] = {}


class SubjectChecker(SubjectHanich):
    class Meta(SubjectHanich.Meta):
        fields = {
            **SubjectHanich.Meta.fields,
            "parent_program__id": ["in"],
        }


SubjectFilterSet = ClearanceFilterSet(
    "SubjectFilterSet",
    hanich=SubjectHanich,
    checker=SubjectChecker,
)


class ModuleHanich(FilterSet):
    class Meta:
        model = Module
        fields = {
            "parent_subject__id": ["exact"],
        }


class ModuleChecker(ModuleHanich):
    class Meta(ModuleHanich.Meta):
        fields = {
            **ModuleHanich.Meta.fields,
            "parent_subject__parent_program__id": ["in"],
        }


ModuleFilterSet = ClearanceFilterSet(
    "ModuleFilterSet",
    hanich=ModuleHanich,
    checker=ModuleChecker,
)


class ExerciseHanich(FilterSet):
    class Meta:
        model = Exercise
        fields = {
            "parent_module__id": ["exact"],
        }


class ExerciseChecker(ExerciseHanich):
    queue__id = extend_schema_field(OpenApiTypes.NUMBER)(
        ModelChoiceFilter(queryset=Queue.objects.all(), method="filter_queue"),
    )  # type: ignore[type-var]

    def filter_queue(self, queryset: QuerySet[Exercise], name: str, value: Queue) -> QuerySet[Exercise]:
        return (
            queryset.filter(Q(used_in_queues__queue__ancestors__queue=value, used_in_queues__enabled=True))
            .annotate(full_order=ArrayAppend(F("used_in_queues__queue__ancestors__order"), F("used_in_queues__order")))
            .order_by("full_order")
        )

    tags__id__in = extend_schema_field(OpenApiTypes.INT)(
        ModelMultipleChoiceFilter(widget=CSVWidget, lookup_expr="in", queryset=Tag.objects.all(), method="filter_tags"),
    )  # type: ignore[type-var]

    def filter_tags(self, queryset: QuerySet[Exercise], name: str, value: list[Tag]) -> QuerySet[Exercise]:
        if not value:
            return queryset
        return queryset.filter(tags__in=value).distinct()

    class Meta(ExerciseHanich.Meta):
        fields = {
            **ExerciseHanich.Meta.fields,
            "parent_module__parent_subject__id": ["exact"],
            "parent_module__parent_subject__parent_program__id": ["in"],
            "id": ["exact"],
        }


ExerciseFilterSet = ClearanceFilterSet(
    "ExerciseFilterSet",
    hanich=ExerciseHanich,
    checker=ExerciseChecker,
)

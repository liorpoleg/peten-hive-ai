from django.db.models import QuerySet
from django_filters import FilterSet, ModelMultipleChoiceFilter
from django_filters.fields import CSVWidget
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from core.api.filters import ClearanceFilterSet
from core.management.models import Class, CourseUser, Seating


class SeatingHanich(FilterSet):
    class Meta:
        model = Seating
        fields: dict[str, list[str]] = {}


class SeatingSegel(SeatingHanich):
    class Meta(SeatingHanich.Meta):
        fields = {
            **SeatingHanich.Meta.fields,
            "classroom__id": ["exact"],
        }


SeatingFilterSet = ClearanceFilterSet(
    "SeatingFilterSet",
    hanich=SeatingHanich,
    segel=SeatingSegel,
)


class CourseUserHanich(FilterSet):
    class Meta:
        model = CourseUser
        fields: dict[str, list[str]] = {}


class CourseUserChecker(CourseUserHanich):
    class Meta(CourseUserHanich.Meta):
        fields = {
            **CourseUserHanich.Meta.fields,
            "program__id": ["in"],
            "clearance": ["in"],
            "id": ["in"],
        }


class CourseUserSegel(CourseUserChecker):
    classes__id__in = extend_schema_field(OpenApiTypes.INT)(
        ModelMultipleChoiceFilter(
            widget=CSVWidget,
            lookup_expr="in",
            queryset=Class.objects.all(),
            method="filter_classes",
        ),
    )  # type: ignore[type-var]

    def filter_classes(self, queryset: QuerySet[CourseUser], name: str, value: list[Class]) -> QuerySet[CourseUser]:
        if not value:
            return queryset
        return queryset.filter(classes__in=value).distinct()

    class Meta(CourseUserChecker.Meta):
        fields = {
            **CourseUserChecker.Meta.fields,
            "clearance": ["in"],
            "mentor__id": ["exact", "in"],
            "program_checker__id": ["in"],
        }


CourseUserFilterSet = ClearanceFilterSet(
    "CourseUserFilterSet",
    hanich=CourseUserHanich,
    checker=CourseUserChecker,
    segel=CourseUserSegel,
)


class ClassHanich(FilterSet):
    class Meta:
        model = Class
        fields: dict[str, list[str]] = {}


class ClassSegel(ClassHanich):
    class Meta(ClassHanich.Meta):
        fields = {
            **ClassHanich.Meta.fields,
            "name": ["exact"],
            "program__id": ["in"],
            "type": ["exact"],
            "id": ["in"],
        }


ClassFilterSet = ClearanceFilterSet(
    "ClassFilterSet",
    hanich=ClassHanich,
    segel=ClassSegel,
)

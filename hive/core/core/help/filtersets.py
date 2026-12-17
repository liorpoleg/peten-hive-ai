from django.db.models import Exists, F, OuterRef, Q, QuerySet
from django_filters import BooleanFilter, CharFilter, FilterSet, NumberFilter

from core.api.filters import ClearanceFilterSet
from core.help.models import Help, HelpResponse


class HelpHanich(FilterSet):
    class Meta:
        model = Help
        fields = {
            "help_status": ["in"],
            "help_type": ["in"],
            "for_exercise__id": ["exact"],
        }


class HelpChecker(FilterSet):
    free_text = CharFilter(method="filter_by_free_text")

    class Meta(HelpHanich.Meta):
        model = Help
        fields = {
            **HelpHanich.Meta.fields,
            "user__id": ["in"],
            "for_exercise__parent_module__id": ["exact"],
            "for_exercise__parent_module__parent_subject__id": ["exact"],
            "user__program__id": ["in"],
        }

    def filter_by_free_text(self, queryset: QuerySet[Help], name: str, value: str) -> QuerySet[Help]:
        subquery = HelpResponse.objects.filter(contents__icontains=value, thread=OuterRef("pk"))
        queryset = queryset.annotate(has_matching_results=Exists(subquery))
        return queryset.filter(has_matching_results=True)


class HelpSegel(HelpChecker):
    current = BooleanFilter(method="filter_current")

    created_by = NumberFilter(method="filter_created_by")

    def filter_created_by(self, queryset: QuerySet[Help], name: str, value: int) -> QuerySet[Help]:
        return queryset.filter(author__id=value)

    def filter_current(self, queryset: QuerySet[Help], name: str, value: bool) -> QuerySet[Help]:  # noqa: FBT001
        if not value:
            return queryset
        return queryset.filter(
            Q(for_exercise__isnull=True) | Q(for_exercise__in=F("user__current_assignment__exercise")),
        )

    class Meta(HelpChecker.Meta):
        model = Help
        fields = {
            **HelpChecker.Meta.fields,
            "user__classes__id": ["exact", "in"],  # see filter_queryset() for removing duplicates
            "user__mentor__id": ["exact", "in"],
        }

    def filter_queryset(self, queryset: QuerySet[Help]) -> QuerySet[Help]:
        queryset = super().filter_queryset(queryset)
        # filtering based on the user's class returns duplicates if the user is seated more than once in the same class, so we remove them
        return queryset.distinct()


HelpFilterSet = ClearanceFilterSet("HelpFilter", hanich=HelpHanich, checker=HelpChecker, segel=HelpSegel)


class HelpNotificationHanich(FilterSet):
    class Meta:
        model = Help
        fields: dict[str, list[str]] = {}


class HelpNotificationSegel(HelpNotificationHanich):
    class Meta(HelpNotificationHanich.Meta):
        fields = {
            **HelpNotificationHanich.Meta.fields,
            "help_type": ["in"],
            "user__id": ["in"],
            "user__classes__id": ["exact"],  # see filter_queryset() for removing duplicates
            "user__mentor__id": ["exact"],
            "last_staff_updated": ["gt"],
        }

    def filter_queryset(self, queryset: QuerySet[Help]) -> QuerySet[Help]:
        queryset = super().filter_queryset(queryset)
        # filtering based on the user's class returns duplicates if the user is seated more than once in the same class, so we remove them
        return queryset.distinct()


HelpNotificationFilterSet = ClearanceFilterSet(
    "HelpNotificationFilterSet",
    hanich=HelpNotificationHanich,
    segel=HelpNotificationSegel,
)

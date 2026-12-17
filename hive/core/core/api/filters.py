from typing import Generic

from django.core.exceptions import PermissionDenied
from django.db.models import QuerySet
from django_filters import FilterSet
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.contrib.django_filters import DjangoFilterExtension
from rest_framework.views import APIView

from core.api.models import MT
from core.api.types import CourseRequest
from core.management.models import Clearance

DjangoFilterExtension.match_subclasses = True


class ClearanceFilterSet:
    def __init__(
        self,
        name: str,
        hanich: type[FilterSet],
        checker: type[FilterSet] | None = None,
        segel: type[FilterSet] | None = None,
        admin: type[FilterSet] | None = None,
    ) -> None:
        self._name = name
        self.Hanich = hanich
        self.Hanich.__name__ = self._name

        # Set the serializer class for each permission, and default to the one before it
        # This makes finding the correct one in runtime easier.
        if checker:
            self.Checker = checker
            self.Checker.__name__ = self._name
        else:
            self.Checker = self.Hanich

        if segel:
            self.Segel = segel
            self.Segel.__name__ = self._name
        else:
            self.Segel = self.Checker

        if admin:
            self.Admin = admin
            self.Admin.__name__ = self._name
        else:
            self.Admin = self.Segel

    def __str__(self) -> str:
        return self._name

    def get_filterset(self, clearance: int) -> type[FilterSet]:
        match clearance:
            case Clearance.Admin:
                return self.Admin
            case Clearance.Segel:
                return self.Segel
            case Clearance.Checker:
                return self.Checker
            case Clearance.Hanich:
                return self.Hanich
            case _:
                raise PermissionDenied(f"Unknown clearance {clearance}")


class FilterView(APIView):
    filtersets_class: ClearanceFilterSet | None = None
    request: CourseRequest


class ClearanceFilter(DjangoFilterBackend, Generic[MT]):
    """
    This class is the parent class of all filters.
    The purpose of filters is to show only some objects returned from queries.
    For example, students can only view threads they participate in, and checkers only see certain subjects.

    Subclasses can override the functions filter_hanich, filter_checker, filter_segel and filter_admin.
    They can then set, within these functions and using django filters, what such a user can see.
    Users default to the highest filter they have - so if filer_segel is not defined but filter_checker is,
    segel will be filtered with filter_checker.
    By default, Admin will receive all objects. All others will receive nothing if subclass does not modify this.
    """

    model: type[MT]

    def filter_hanich(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT] | None:
        """
        Default Hanich filter, override this to actually use it.
        By returning None (and not an empty Queryset), this filter is ignored.
        """
        return None

    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT] | None:
        """
        Default Checker filter, override this to actually use it.
        By returning None (and not an empty Queryset), this filter is ignored.
        """
        return None

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT] | None:
        """
        Default Segel filter, override this to actually use it.
        By returning None (and not an empty Queryset), this filter is ignored.
        """
        return None

    def filter_admin(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT] | None:
        """
        Default Admin filter, override this if you want Admin not to be able to access unfiltered model.
        """
        return queryset

    def filter_queryset(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        """
        Does the query and returns it filtered, according to permissions.
        A user will allays receive the highest-ranking filter that did not return None.
        That is, if a child class implements filter_checker only, a Segel user will see the same view as a checker.
        By default, Admin will receive all objects in the model, and all others none.
        """

        # Call DjangoFilterBackend's filter_queryset to support filtering by field values
        queryset = DjangoFilterBackend.filter_queryset(self, request, queryset, view)

        # Check all the clearances and filter accordingly
        if (
            request.user.clearance == Clearance.Admin
            and (filtered_queryset := self.filter_admin(request, queryset, view)) is not None
        ):
            return filtered_queryset

        if (
            request.user.clearance >= Clearance.Segel
            and (filtered_queryset := self.filter_segel(request, queryset, view)) is not None
        ):
            return filtered_queryset

        if (
            request.user.clearance >= Clearance.Checker
            and (filtered_queryset := self.filter_checker(request, queryset, view)) is not None
        ):
            return filtered_queryset

        if (
            request.user.clearance >= Clearance.Hanich
            and (filtered_queryset := self.filter_hanich(request, queryset, view)) is not None
        ):
            return filtered_queryset

        return self.model.objects.none()  # type: ignore[no-any-return, attr-defined]

    def get_filterset_class(self, view: FilterView, queryset: QuerySet[MT] | None = None) -> type[FilterSet]:
        if view.filtersets_class:
            return view.filtersets_class.get_filterset(view.request.user.clearance)
        filterset: type[FilterSet] = super().get_filterset_class(view, queryset)
        return filterset

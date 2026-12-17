from collections.abc import Sequence
from typing import Any, Generic, NamedTuple

from django.db.models import Model, QuerySet
from rest_framework.exceptions import NotFound
from rest_framework.filters import SearchFilter
from rest_framework.serializers import BaseSerializer
from rest_framework.viewsets import ModelViewSet

from core.api.filters import ClearanceFilter, FilterView
from core.api.models import MT
from core.api.permissions import PermissionView
from core.api.serializers import ClearanceSerializer, HiddenPrimaryKeyRelatedField
from core.api.types import CourseRequest


class ClearanceViewSet(ModelViewSet, FilterView, PermissionView, Generic[MT]):  # type: ignore[type-arg]
    """
    Creates a viewset parent class, combining our filters, serializers, and permissions.
    """

    serializers_class: ClearanceSerializer[MT]
    filter_backends: Sequence[type[ClearanceFilter[MT]] | type[SearchFilter]]  # type: ignore[assignment]
    request: CourseRequest

    def get_serializer_class(self) -> type[BaseSerializer[Any]]:
        return self.serializers_class.get_serializer(self.request.user.clearance)

    def get_queryset(self) -> QuerySet[MT]:
        return super().get_queryset()


class ParentModel(NamedTuple, Generic[MT]):
    """
    Used to specify the parent in NestedClearanceViewSet
    """

    # Parent field name in the child model
    name: str
    # Model type for it
    model: type[MT]


class NestedClearanceViewSet(ClearanceViewSet[MT], Generic[MT]):
    """
    Special version of ClearanceViewSet.
    Used for our nested items - assumes {parent_id} is in the router, e.g.:
    (?P<parent_id>\\d+)/items

    To use, except for adding the parent ID to the router, specify the parent in parent_model.
    Use a matching NestedClearanceSerializer to allow calling verify_parent.
    """

    filter_backends: Sequence[type[ClearanceFilter[MT]]]

    parent_model: ParentModel[Model]

    model: type[MT]

    def get_queryset(self) -> QuerySet[MT]:
        """
        Filter the queryset based on the parent id
        """
        # During schema generation, parentId will be none, handle it gracefully
        if "parentId" not in self.kwargs:
            return self.model.objects.none()  # type: ignore[no-any-return, attr-defined]

        parent_id = self.kwargs["parentId"]
        if not self.parent_model.model.objects.filter(id=parent_id).exists():  # type: ignore[attr-defined]
            raise NotFound
        self.queryset = super().get_queryset()
        return self.queryset.filter(**{self.parent_model.name: parent_id})

    def get_serializer_class(self) -> type[BaseSerializer[Any]]:
        """
        Make the parent_model.name field hidden, so it can only be set by this viewset and not by the user directly.
        """
        serializer_class = super().get_serializer_class()

        # SLF001: we patch the serializer class, and need to change its declared fields
        declared_fields = serializer_class._declared_fields  # type: ignore[attr-defined]  # noqa: SLF001
        declared_fields[self.parent_model.name] = HiddenPrimaryKeyRelatedField(
            queryset=self.parent_model.model.objects.all(),  # type: ignore[attr-defined]
            write_only=True,
        )
        # SLF001: we patch the serializer class, and need to change its declared fields
        serializer_class._declared_fields = declared_fields  # type: ignore[attr-defined]  # noqa: SLF001

        return serializer_class

    def get_serializer(self, *args: Any, **kwargs: Any) -> BaseSerializer[Any]:
        """
        Add the parent to the data for (de)serialization
        """
        if "data" in kwargs:
            kwargs["data"] = kwargs["data"].copy()
            kwargs["data"][self.parent_model.name] = self.kwargs["parentId"]
        return super().get_serializer(*args, **kwargs)

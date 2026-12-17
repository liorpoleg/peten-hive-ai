# ruff: noqa: RUF012
# RUF012: django requires mutable class default, so we can't not use that

from __future__ import annotations

from abc import ABCMeta
from functools import partial
from typing import TYPE_CHECKING, Any

from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.api.types import CourseRequest, Method

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from core.management.models import Clearance


class MethodGroups:
    """
    Groups methods by their action type
    """

    Read = [Method.Get, Method.Head, Method.Options]
    Create = [Method.Post]
    Update = [Method.Put, Method.Patch]
    Delete = [Method.Delete]
    Write = [Method.Post, Method.Put, Method.Patch, Method.Delete]
    All = [
        Method.Get,
        Method.Head,
        Method.Options,
        Method.Post,
        Method.Put,
        Method.Patch,
        Method.Delete,
    ]


def permission_decorator(
    clearance: Clearance,
    method_group: list[Method],
) -> Callable[[type[PermissionView]], type[PermissionView]]:
    """
    Creates a decorator that injects permissions for a certain method and group to a View.
    """

    def decorator(cls: type[PermissionView]) -> type[PermissionView]:
        for method in method_group:
            cls.method_clearance[method] = clearance

        return cls

    return decorator


class Permission:
    """
    Creates permission partials, usage example: @Permission.Read(Segel).
    """

    Read = partial(permission_decorator, method_group=MethodGroups.Read)
    Create = partial(permission_decorator, method_group=MethodGroups.Create)
    Update = partial(permission_decorator, method_group=MethodGroups.Update)
    Delete = partial(permission_decorator, method_group=MethodGroups.Delete)
    Write = partial(permission_decorator, method_group=MethodGroups.Write)
    All = partial(permission_decorator, method_group=MethodGroups.All)


class PermissionViewType(type):
    """
    Metaclass for PermissionView, that causes children of PermissionView to have their own
    permissions and not modify their parent's.
    """

    def __init__(cls, name: str, bases: tuple[type, ...], clsdict: dict[str, Any]) -> None:
        cls.method_clearance: dict[str, Clearance] = cls.method_clearance.copy()
        super().__init__(name, bases, clsdict)


class AbstractPermissionViewType(PermissionViewType, ABCMeta):
    """
    Python syntax tricks to allow a class to have two metaclasses.
    """


class ClearancePermission(IsAuthenticated):
    """
    Permission model for using clearance, by checking a user's clearance against permissions,
    defined using the Permission decorator.
    """

    def has_permission(self, request: CourseRequest, view: PermissionView) -> bool:  # type: ignore[override]
        """
        Permissions for non specific object

        Args:
            request (CourseRequest): The request
            view (PermissionView): The view

        Returns:
            bool: Whether or not permitted
        """
        if not super().has_permission(request, view):
            return False

        # Check if an @Permission decorator specified this method
        permissions = view.method_clearance
        if request.method not in permissions:
            return False

        # Return if allowed
        return request.user.clearance >= permissions[request.method]


class AllowNone(IsAuthenticated):
    """
    Allow nobody to access.
    """

    # ARG002: drf's signature has request and view, but we don't need them
    def has_permission(self, request: CourseRequest, view: PermissionView) -> bool:  # type: ignore[override]  # noqa: ARG002
        return False


class PermissionView(APIView, metaclass=AbstractPermissionViewType):
    """
    Parent class for ViewSets, adding permissions.
    """

    method_clearance: dict[Method, Clearance] = {}
    permission_classes: Sequence[type[IsAuthenticated]] = [ClearancePermission]

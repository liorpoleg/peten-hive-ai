from rest_framework.permissions import IsAuthenticated

from core.api.permissions import MethodGroups, PermissionView
from core.api.types import CourseRequest


class CourseUserMePermission(IsAuthenticated):
    def has_permission(self, request: CourseRequest, view: PermissionView) -> bool:  # type: ignore[override]
        if not super().has_permission(request, view):
            return False
        return request.method in MethodGroups.Read + MethodGroups.Update

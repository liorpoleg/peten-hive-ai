from rest_framework.permissions import IsAuthenticated

from core.api.permissions import PermissionView
from core.api.types import CourseRequest
from core.management.models import Clearance


class NotifyStudentsPermission(IsAuthenticated):
    def has_permission(self, request: CourseRequest, view: PermissionView) -> bool:  # type: ignore[override]
        if not super().has_permission(request, view):
            return False
        return request.user.clearance >= Clearance.Segel

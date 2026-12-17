from core.api.permissions import ClearancePermission, PermissionView
from core.api.types import CourseRequest
from core.management.models import Clearance


class TopFieldResponsePermission(ClearancePermission):
    def has_permission(self, request: CourseRequest, view: PermissionView) -> bool:  # type: ignore[override]
        if request.user.clearance < Clearance.Checker:
            return False
        return super().has_permission(request, view)

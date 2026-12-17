from core.api.permissions import ClearancePermission, MethodGroups, PermissionView
from core.api.types import CourseRequest
from core.settings import HIVE_SCHEDULE_MODE, ScheduleMode


class InternalSchedulePermission(ClearancePermission):
    def has_permission(self, request: CourseRequest, view: PermissionView) -> bool:  # type: ignore[override]
        if request.method in MethodGroups.Write and HIVE_SCHEDULE_MODE == ScheduleMode.EXTERNAL:
            return False

        return super().has_permission(request, view)

from django.urls import include, path

from core.api.routers import create_router
from core.assignments.views import (
    AssignmentNotificationViewSet,
    AssignmentResponseViewSet,
    AssignmentViewSet,
)

assignment_router = create_router("Assignments", "Exercise to user mapping")
assignment_router.register("", AssignmentViewSet, basename="assignment")
notification_router = create_router("Notifications", "Latest assignments for notifications")
notification_router.register("", AssignmentNotificationViewSet)
response_router = create_router("AssignmentsResponse", "Assignment responses")
response_router.register("", AssignmentResponseViewSet)

urlpatterns = [
    path("latest/", include(notification_router.urls)),
    path("", include(assignment_router.urls)),
    path("<int:parentId>/responses/", include(response_router.urls)),
]

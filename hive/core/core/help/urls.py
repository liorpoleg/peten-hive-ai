from django.urls import include, path

from core.api.routers import create_router
from core.help.views import HelpNotificationViewSet, HelpResponseViewSet, HelpViewSet

help_router = create_router("Help", "Help threads")
help_router.register("", HelpViewSet, basename="help")
notification_router = create_router("Notifications", "Latest helps for notifications")
notification_router.register("", HelpNotificationViewSet)

response_router = create_router("HelpResponse", "Help responses")
response_router.register("", HelpResponseViewSet)

urlpatterns = [
    path("latest/", include(notification_router.urls)),
    path("", include(help_router.urls)),
    path("<int:parentId>/responses/", include(response_router.urls)),
]

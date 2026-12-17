import core.notifications.views
from core.api.routers import create_router

router = create_router("Notifications", "Informs when threads are responded to")

router.register(r"", core.notifications.views.NotificationViewSet)

urlpatterns = router.urls

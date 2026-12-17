from django.urls import include, path

from core.api.routers import create_router
from core.queues.views import QueueItemViewSet, QueueViewSet

queue_router = create_router("Queues", "User queues")
queue_router.register("", QueueViewSet)


item_router = create_router("QueueItem", "Queue items")
item_router.register("", QueueItemViewSet)

urlpatterns = [
    path("", include(queue_router.urls)),
    path("<int:parentId>/items/", include(item_router.urls)),
]

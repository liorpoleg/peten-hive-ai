from core.api.routers import create_router
from core.tags.views import TagViewSet

router = create_router("Tags", "Exercises tagging")

router.register(r"", TagViewSet)

urlpatterns = router.urls

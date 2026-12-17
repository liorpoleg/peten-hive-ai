from core.api.routers import create_router
from core.management.views import (
    ClassesViewSet,
    CourseUserViewSet,
    RegisterCourseUserViewSet,
    SeatingViewSet,
)

router = create_router("Management", "Users stuff")
router.register(r"users", CourseUserViewSet)
router.register(r"classes", ClassesViewSet)
router.register(r"seating", SeatingViewSet)
router.register(r"register", RegisterCourseUserViewSet, basename="register")

urlpatterns = router.urls

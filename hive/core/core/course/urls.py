from django.urls import include, path

import core.fields.urls
from core.api.routers import create_router
from core.course.views import (
    ExerciseViewSet,
    ModuleViewSet,
    ProgramViewSet,
    SubjectViewSet,
)

router = create_router("Course", "Exercises and their hierarchy")

router.register(r"programs", ProgramViewSet)
router.register(r"subjects", SubjectViewSet)
router.register(r"modules", ModuleViewSet)
router.register(r"exercises", ExerciseViewSet)

urlpatterns = [
    path("", include(router.urls)),
    path("exercises/<int:parentId>/fields/", include(core.fields.urls.router.urls)),
]

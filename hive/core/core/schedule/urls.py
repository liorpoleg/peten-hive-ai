from django.urls import include, path

from core.api.routers import create_router
from core.schedule.views import (
    DailyReviewView,
    EventAttendeeViewSet,
    EventCategoryViewSet,
    EventInstructorViewSet,
    EventTaggingViewSet,
    EventTagViewSet,
    EventViewSet,
    LessonRuleViewSet,
    LessonViewSet,
)

router = create_router("Schedule", "Schedule events")

router.register(r"events", EventViewSet)
router.register(r"event-attendees", EventAttendeeViewSet)
router.register(r"event-instructors", EventInstructorViewSet)
router.register(r"event-tags", EventTagViewSet)
router.register(r"event-taggings", EventTaggingViewSet)
router.register(r"categories", EventCategoryViewSet)

router.register(r"lessons", LessonViewSet)
rule_router = create_router("LessonRule", "Lesson Rules")
rule_router.register("", LessonRuleViewSet)

urlpatterns = [
    path("", include(router.urls)),
    path("lessons/<uuid:parentId>/rules/", include(rule_router.urls)),
    path("daily_review/", DailyReviewView.as_view()),
]

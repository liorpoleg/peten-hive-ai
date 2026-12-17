from django.db.models import Q, QuerySet
from rest_framework.views import APIView

from core.api.filters import ClearanceFilter
from core.api.models import MT
from core.api.types import CourseRequest
from core.notifications.models import Notification


class NotificationFilter(ClearanceFilter[Notification]):
    model = Notification

    # Allow students to see only unread notifications
    def filter_hanich(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset.filter(Q(user=request.user, was_read=False))

    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return queryset.filter(Q(user=request.user))

    # Admins should also only see their own notifications
    def filter_admin(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return self.filter_checker(request, queryset, view)

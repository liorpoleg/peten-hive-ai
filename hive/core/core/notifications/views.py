from rest_framework.serializers import BaseSerializer

from core.api.models import MT
from core.api.permissions import Permission
from core.api.views import ClearanceViewSet
from core.management.models import Clearance
from core.notifications.filters import NotificationFilter
from core.notifications.filtersets import NotificationFilterSet
from core.notifications.models import Notification
from core.notifications.serializers import NotificationSerializer


@Permission.Read(Clearance.Hanich)
@Permission.Delete(Clearance.Hanich)
@Permission.Write(Clearance.Hanich)
class NotificationViewSet(ClearanceViewSet[Notification]):
    """
    Notifications
    """

    serializers_class = NotificationSerializer
    queryset = Notification.objects.all().select_related(
        "assignment",
        "help",
        "from_user",
        "help__user",
        "help__for_exercise",
        "assignment__user",
        "assignment__exercise",
        "assignment__exercise__parent_module",
        "assignment__exercise__parent_module__parent_subject",
        "assignment__exercise__parent_module__parent_subject__parent_program",
    )
    filter_backends = [NotificationFilter]
    filtersets_class = NotificationFilterSet

    def perform_create(self, serializer: BaseSerializer[MT]) -> None:
        serializer.save(from_user=self.request.user)

from django_filters import FilterSet

from core.api.filters import ClearanceFilterSet
from core.notifications.models import Notification


class NotificationHanich(FilterSet):
    class Meta:
        model = Notification
        fields = {
            "assignment": ["exact"],
        }


class NotificationChecker(NotificationHanich):
    class Meta(NotificationHanich.Meta):
        fields = {
            **NotificationHanich.Meta.fields,
            "was_read": ["exact"],
            "from_user": ["isnull"],
            "assignment__exercise": ["exact", "in"],
            "help": ["exact", "in"],
        }


NotificationFilterSet = ClearanceFilterSet(
    "NotificationFilterSet",
    hanich=NotificationHanich,
    checker=NotificationChecker,
)

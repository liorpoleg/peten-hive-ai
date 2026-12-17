from django.apps import AppConfig


class NotificationsAppConfig(AppConfig):
    name = "core.notifications"

    def ready(self) -> None:
        import core.notifications.signals

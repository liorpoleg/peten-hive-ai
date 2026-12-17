from django.apps import AppConfig


class ManagementAppConfig(AppConfig):
    name = "core.management"

    def ready(self) -> None:
        import core.management.signals

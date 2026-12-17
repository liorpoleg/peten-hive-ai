from django.apps import AppConfig


class QueueAppConfig(AppConfig):
    name = "core.queues"

    def ready(self) -> None:
        import core.queues.signals

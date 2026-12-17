from django.apps import AppConfig


class ScheduleAppConfig(AppConfig):
    name = "core.schedule"

    def ready(self) -> None:
        import core.schedule.signals

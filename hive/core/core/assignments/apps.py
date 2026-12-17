from django.apps import AppConfig


class AssignmentAppConfig(AppConfig):
    name = "core.assignments"

    def ready(self) -> None:
        import core.assignments.receivers

from django.apps import AppConfig


class CourseAppConfig(AppConfig):
    name = "core.course"

    def ready(self) -> None:
        import core.course.signals

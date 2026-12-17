from django.apps import AppConfig


class TagsAppConfig(AppConfig):
    name = "core.tags"

    def ready(self) -> None:
        import core.tags.signals

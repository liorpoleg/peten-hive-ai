from django.apps import AppConfig


class HelpAppConfig(AppConfig):
    name = "core.help"

    def ready(self) -> None:
        import core.help.signals

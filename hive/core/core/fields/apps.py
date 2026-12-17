from django.apps import AppConfig


class FieldsAppConfig(AppConfig):
    name = "core.fields"

    def ready(self) -> None:
        import core.fields.signals

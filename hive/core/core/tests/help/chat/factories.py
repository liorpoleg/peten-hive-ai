import factory

from core.help.models import Help, HelpType


class ChatFactory(factory.django.DjangoModelFactory[Help]):
    help_type = HelpType.Chat

    class Meta:
        model = "help.Help"

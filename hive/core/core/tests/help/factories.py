from __future__ import annotations

import factory

from core.help.models import Help, HelpResponse, HelpResponseType, HelpStatus, HelpType


class HelpFactory(factory.django.DjangoModelFactory[Help]):
    help_type: factory.Faker[Help, HelpType] = factory.Faker(
        "random_element",
        elements=[HelpType.Error, HelpType.Medical, HelpType.Music, HelpType.Other, HelpType.Request],
    )
    help_status: factory.Faker[Help, HelpStatus] = factory.Faker("random_element", elements=HelpStatus)

    class Meta:
        model = "help.Help"


class HelpResponseFactory(factory.django.DjangoModelFactory[HelpResponse]):
    contents: factory.Faker[HelpResponse, str] = factory.Faker("paragraph")
    response_type: factory.Faker[HelpResponse, HelpResponseType] = factory.Faker(
        "random_element", elements=HelpResponseType
    )

    class Meta:
        model = "help.HelpResponse"

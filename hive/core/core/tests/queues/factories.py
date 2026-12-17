from __future__ import annotations

import factory

from core.queues.models import Queue, QueueItem, QueueRule


class QueueFactory(factory.django.DjangoModelFactory[Queue]):
    name: factory.Faker[Queue, str] = factory.Faker("company")
    description: factory.Faker[Queue, str] = factory.Faker("company")

    class Meta:
        model = "queues.Queue"


class QueueItemFactory(factory.django.DjangoModelFactory[QueueItem]):
    queue_rule: factory.Faker[QueueItem, QueueRule] = factory.Faker(
        "random_element",
        elements=[choice for choice in QueueRule if choice != QueueRule.Choose],
    )
    enabled = True
    continue_on_redo = False

    class Meta:
        model = "queues.QueueItem"

from __future__ import annotations

import factory

from core.tags.models import Tag
from core.tests.unique_faker import UniqueFaker


class TagFactory(factory.django.DjangoModelFactory[Tag]):
    name: UniqueFaker[Tag, str] = UniqueFaker("tag")
    color = "#c0ffee"

    class Meta:
        model = "tags.Tag"

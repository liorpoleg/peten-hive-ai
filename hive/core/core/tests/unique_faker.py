from __future__ import annotations

from typing import TYPE_CHECKING, Any

import factory
from factory import builder

if TYPE_CHECKING:
    from django.db.models import Model

    # https://github.com/FactoryBoy/factory_boy/issues/1131
    class UniqueFaker[T: Model, V](factory.Faker[T, V]):
        """
        Unique Values Faker

        Allows choosing a value from a list, and integrates correctly with factoryboy.
        """

        # ARG002: that's the signature of factory.Faker, we don't need instance or step
        def evaluate(
            self,
            instance: builder.Resolver[T],  # noqa: ARG002
            step: builder.BuildStep[T],  # noqa: ARG002
            extra: dict[str, Any],
        ) -> Any:
            locale = extra.pop("locale")
            subfaker = self._get_faker(locale)
            unique_proxy = subfaker.unique
            return unique_proxy.format(self.provider, **extra)


else:
    # https://github.com/FactoryBoy/factory_boy/issues/1131
    class UniqueFaker(factory.Faker):
        """
        Unique Values Faker

        Allows choosing a value from a list, and integrates correctly with factoryboy.
        """

        # ARG002: that's the signature of factory.Faker, we don't need instance or step
        def evaluate(
            self,
            instance: builder.Resolver,  # noqa: ARG002
            step: builder.BuildStep,  # noqa: ARG002
            extra: dict[str, Any],
        ) -> Any:
            locale = extra.pop("locale")
            subfaker = self._get_faker(locale)
            unique_proxy = subfaker.unique
            return unique_proxy.format(self.provider, **extra)

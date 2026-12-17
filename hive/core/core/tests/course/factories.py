from __future__ import annotations

from typing import TYPE_CHECKING

import factory

from core.course.models import Exercise, Module, Program, Subject
from core.tests.management.factories import CheckerFactory
from core.tests.unique_faker import UniqueFaker

if TYPE_CHECKING:
    from core.management.models import CourseUser


class ProgramFactory(factory.django.DjangoModelFactory[Program]):
    checker: factory.SubFactory[Program, CourseUser] = factory.SubFactory(CheckerFactory)
    name: UniqueFaker[Program, str] = UniqueFaker("country")

    class Meta:
        model = "course.Program"


class SubjectFactory(factory.django.DjangoModelFactory[Subject]):
    parent_program: factory.SubFactory[Subject, Program] = factory.SubFactory(ProgramFactory)
    symbol: factory.Faker[Subject, str] = factory.Faker("country_code")
    name: UniqueFaker[Program, str] = UniqueFaker("country")
    color: factory.Faker[Subject, str] = factory.Faker("hex_color")

    class Meta:
        model = "course.Subject"


class ModuleFactory(factory.django.DjangoModelFactory[Module]):
    parent_subject: factory.SubFactory[Module, Subject] = factory.SubFactory(SubjectFactory)
    int_order: factory.Faker[Module, int] = factory.Faker("random_int", min=1, max=99)
    order: factory.LazyAttribute[Module, str] = factory.LazyAttribute(lambda o: str(o.int_order))
    name: UniqueFaker[Program, str] = UniqueFaker("city")

    class Meta:
        model = "course.Module"
        exclude = ("int_order",)


class ExerciseFactory(factory.django.DjangoModelFactory[Exercise]):
    parent_module: factory.SubFactory[Exercise, Module] = factory.SubFactory(ModuleFactory)
    int_order: factory.Faker[Exercise, int] = factory.Faker("random_int", min=1, max=99)
    order: factory.LazyAttribute[Exercise, str] = factory.LazyAttribute(lambda o: str(o.int_order))
    name: UniqueFaker[Program, str] = UniqueFaker("street_name")
    patbas = "Never"
    download = False
    preview = "Disabled"
    autodone = False

    class Meta:
        model = "course.Exercise"
        exclude = ("int_order",)

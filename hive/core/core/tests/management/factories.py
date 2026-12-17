from __future__ import annotations

import factory
from django.contrib.auth.hashers import make_password

from core.management.models import Class, Clearance, CourseUser, Gender, Status


class CourseUserFactory(factory.django.DjangoModelFactory[CourseUser]):
    gender: factory.Faker[CourseUser, Gender] = factory.Faker("random_element", elements=Gender)
    status: factory.Faker[CourseUser, Status] | Status = Status.Present
    last_name: factory.Faker[CourseUser, str] = factory.Faker("last_name")
    password = make_password("123")

    class Meta:
        model = "management.CourseUser"


class AdminFactory(CourseUserFactory):
    username = factory.Sequence(lambda n: f"admin{n}")
    first_name = "Admin"
    clearance = Clearance.Admin


class SegelFactory(CourseUserFactory):
    username = factory.Sequence(lambda n: f"segel{n}")
    first_name = "Segel"
    clearance = Clearance.Segel


class CheckerFactory(CourseUserFactory):
    username = factory.Sequence(lambda n: f"checker{n}")
    first_name = "Checker"
    clearance = Clearance.Checker


class HanichFactory(CourseUserFactory):
    username = factory.Sequence(lambda n: f"hanich{n}")
    first_name = "Hanich"
    clearance = Clearance.Hanich
    checkers_brief: factory.Faker[CourseUser, str] = factory.Faker("paragraph")
    number = factory.Sequence(lambda n: n)
    status: factory.Faker[CourseUser, Status] = factory.Faker("random_element", elements=Status)


class ClassFactory(factory.django.DjangoModelFactory[Class]):
    name = factory.Sequence(lambda n: f"Class {n}")

    class Meta:
        model = "management.Class"

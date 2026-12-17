import factory

from core.schedule.models import Event, EventTag, Lesson, LessonRule


class LessonFactory(factory.django.DjangoModelFactory[Lesson]):
    class Meta:
        model = "schedule.Lesson"


class LessonRuleFactory(factory.django.DjangoModelFactory[LessonRule]):
    class Meta:
        model = "schedule.LessonRule"


class EventFactory(factory.django.DjangoModelFactory[Event]):
    class Meta:
        model = "schedule.Event"


class EventTagFactory(factory.django.DjangoModelFactory[EventTag]):
    name = factory.Sequence(lambda n: f"Tag {n}")
    color = "#FF0000"

    class Meta:
        model = "schedule.EventTag"

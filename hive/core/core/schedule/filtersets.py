from django_filters import FilterSet

from core.api.filters import ClearanceFilterSet
from core.schedule.models import Event, Lesson


class LessonHanich(FilterSet):
    class Meta:
        model = Lesson
        fields: dict[str, list[str]] = {}


class LessonSegel(FilterSet):
    class Meta:
        model = Lesson
        fields = {
            "module__id": ["exact"],
            "module__parent_subject__parent_program_id": ["in"],
        }


LessonFilterSet = ClearanceFilterSet("LessonFilterSet", hanich=LessonHanich, segel=LessonSegel)


class EventHanich(FilterSet):
    class Meta:
        model = Event
        fields: dict[str, list[str]] = {}


class EventSegel(EventHanich):
    class Meta:
        model = Event
        fields = {
            **EventHanich.Meta.fields,
            "lesson__id": ["exact"],
            "start": ["gte"],
            "end": ["lte"],
        }


EventFilterSet = ClearanceFilterSet("EventFilterSet", hanich=EventHanich, segel=EventSegel)

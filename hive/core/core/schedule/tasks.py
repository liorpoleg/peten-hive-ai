import logging

from celery import shared_task
from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from core.schedule.ics import load_events
from core.schedule.models import Event
from core.settings import ScheduleMode

logger = logging.getLogger(__name__)


@shared_task
def update_schedule() -> None:
    if settings.HIVE_SCHEDULE_MODE == ScheduleMode.EXTERNAL:
        load_events()

    # Auto-schedule: If any current events have a lesson, assign it to relevant classes
    for event in Event.objects.filter(
        Q(
            start__lte=timezone.now(),
            end__gte=timezone.now(),
            lesson__isnull=False,
        ),
    ):
        for classroom in event.attendees.filter(program__auto_schedule=True):
            if classroom.lesson != event.lesson:
                logger.info(f"Setting lesson {event.lesson} for class {classroom}")
                classroom.lesson = event.lesson

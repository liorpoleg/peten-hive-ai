from pathlib import Path

import pytest
from pytest_django.fixtures import SettingsWrapper

from core.management.models import Class
from core.schedule.models import Lesson
from core.schedule.tasks import update_schedule
from core.settings import ScheduleMode


@pytest.mark.django_db
def test_update_schedule(
    ics_with_two_events: str,
    settings: SettingsWrapper,
    class_for_calendar_event: Class,
    lesson_for_calendar_event: Lesson,
    tmp_path: Path,
) -> None:
    ics_file_path = tmp_path / "calendar.ics"
    ics_file_path.write_text(ics_with_two_events)
    settings.CALENDARS_PATH = str(ics_file_path)
    settings.HIVE_SCHEDULE_MODE = ScheduleMode.EXTERNAL

    assert class_for_calendar_event.lesson is None, "at first the class shouldn't have an event"

    program = class_for_calendar_event.program
    program.auto_schedule = True
    program.save()

    update_schedule()

    class_for_calendar_event.refresh_from_db()
    assert class_for_calendar_event.lesson == lesson_for_calendar_event

import datetime

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from core.course.models import Program
from core.management.models import CourseUser
from core.schedule.models import Event, EventAttendee
from core.tests.management.factories import ClassFactory
from core.tests.schedule.factories import EventFactory


@pytest.mark.django_db
class TestEventAttendeeAPI:
    @pytest.fixture
    def event(self) -> Event:
        return EventFactory.create(
            title="Attendee Event",
            start=datetime.datetime(2026, 1, 1, 8, 0, tzinfo=datetime.UTC),
            end=datetime.datetime(2026, 1, 1, 10, 0, tzinfo=datetime.UTC),
        )

    def test_segel_can_create_attendee(self, drf: APIClient, segel: CourseUser, event: Event, program: Program) -> None:
        cls = ClassFactory.create(program=program)
        drf.force_authenticate(segel)
        response = drf.post(
            "/schedule/event-attendees/",
            {"event_id": event.id, "attendee_class_id": cls.id},
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert EventAttendee.objects.filter(event=event, attendee_class=cls).exists()

    def test_segel_can_delete_attendee(self, drf: APIClient, segel: CourseUser, event: Event, program: Program) -> None:
        cls = ClassFactory.create(program=program)
        ea = EventAttendee.objects.create(event=event, attendee_class=cls)
        drf.force_authenticate(segel)
        response = drf.delete(f"/schedule/event-attendees/{ea.id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not EventAttendee.objects.filter(id=ea.id).exists()

    def test_hanich_and_checker_cannot_create_attendee(
        self, drf: APIClient, hanich: CourseUser, checker: CourseUser, event: Event, program: Program
    ) -> None:
        cls = ClassFactory.create(program=program)
        drf.force_authenticate(hanich)
        response = drf.post(
            "/schedule/event-attendees/",
            {"event_id": event.id, "attendee_class_id": cls.id},
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

        drf.force_authenticate(checker)
        response = drf.post(
            "/schedule/event-attendees/",
            {"event_id": event.id, "attendee_class_id": cls.id},
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_duplicate_attendee_rejected(
        self, drf: APIClient, segel: CourseUser, event: Event, program: Program
    ) -> None:
        cls = ClassFactory.create(program=program)
        EventAttendee.objects.create(event=event, attendee_class=cls)
        drf.force_authenticate(segel)
        response = drf.post(
            "/schedule/event-attendees/",
            {"event_id": event.id, "attendee_class_id": cls.id},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

import datetime

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from core.management.models import CourseUser
from core.schedule.models import Event, EventInstructor
from core.tests.schedule.factories import EventFactory


@pytest.mark.django_db
class TestEventInstructorAPI:
    @pytest.fixture
    def event(self) -> Event:
        return EventFactory.create(
            title="Test Event",
            start=datetime.datetime(2026, 1, 1, 8, 0, tzinfo=datetime.UTC),
            end=datetime.datetime(2026, 1, 1, 10, 0, tzinfo=datetime.UTC),
        )

    def test_segel_can_create_event_instructor(
        self, drf: APIClient, segel: CourseUser, checker: CourseUser, event: Event
    ) -> None:
        drf.force_authenticate(segel)
        response = drf.post(
            "/schedule/event-instructors/",
            {"event_id": event.id, "instructor_id": checker.id},
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert EventInstructor.objects.filter(event=event, instructor=checker).exists()

    def test_segel_can_delete_event_instructor(
        self, drf: APIClient, segel: CourseUser, checker: CourseUser, event: Event
    ) -> None:
        ei = EventInstructor.objects.create(event=event, instructor=checker)
        drf.force_authenticate(segel)
        response = drf.delete(f"/schedule/event-instructors/{ei.id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not EventInstructor.objects.filter(id=ei.id).exists()

    def test_hanich_and_checker_cannot_create_event_instructor(
        self, drf: APIClient, hanich: CourseUser, checker: CourseUser, event: Event
    ) -> None:
        drf.force_authenticate(hanich)
        response = drf.post(
            "/schedule/event-instructors/",
            {"event_id": event.id, "instructor_id": checker.id},
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

        drf.force_authenticate(checker)
        response = drf.post(
            "/schedule/event-instructors/",
            {"event_id": event.id, "instructor_id": checker.id},
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_cannot_assign_hanich_as_instructor(
        self, drf: APIClient, segel: CourseUser, hanich: CourseUser, event: Event
    ) -> None:
        drf.force_authenticate(segel)
        response = drf.post(
            "/schedule/event-instructors/",
            {"event_id": event.id, "instructor_id": hanich.id},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_duplicate_instructor_assignment_rejected(
        self, drf: APIClient, segel: CourseUser, checker: CourseUser, event: Event
    ) -> None:
        EventInstructor.objects.create(event=event, instructor=checker)
        drf.force_authenticate(segel)
        response = drf.post(
            "/schedule/event-instructors/",
            {"event_id": event.id, "instructor_id": checker.id},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

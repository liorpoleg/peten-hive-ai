import datetime
import json
import os

import pytest
from pytest_django.fixtures import SettingsWrapper
from rest_framework import status
from rest_framework.test import APIClient

from core.management.models import CourseUser
from core.schedule.fs import load_event_tags, save_event_tags
from core.schedule.models import Event, EventTag, EventTagging
from core.tests.schedule.factories import EventFactory, EventTagFactory


@pytest.mark.django_db
class TestEventTagAPI:
    def test_segel_can_create_tag(self, drf: APIClient, segel: CourseUser) -> None:
        drf.force_authenticate(segel)
        response = drf.post(
            "/schedule/event-tags/",
            {"name": "Critical", "color": "#FF0000"},
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert EventTag.objects.filter(name="Critical").exists()

    def test_segel_can_update_tag(self, drf: APIClient, segel: CourseUser) -> None:
        tag = EventTagFactory.create(name="Old Name")
        drf.force_authenticate(segel)
        response = drf.patch(
            f"/schedule/event-tags/{tag.id}/",
            {"name": "New Name"},
        )
        assert response.status_code == status.HTTP_200_OK
        tag.refresh_from_db()
        assert tag.name == "New Name"

    def test_segel_can_delete_tag(self, drf: APIClient, segel: CourseUser) -> None:
        tag = EventTagFactory.create()
        drf.force_authenticate(segel)
        response = drf.delete(f"/schedule/event-tags/{tag.id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not EventTag.objects.filter(id=tag.id).exists()

    def test_hanich_cannot_create_tag(self, drf: APIClient, hanich: CourseUser) -> None:
        drf.force_authenticate(hanich)
        response = drf.post(
            "/schedule/event-tags/",
            {"name": "Critical", "color": "#FF0000"},
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_duplicate_tag_name_rejected(self, drf: APIClient, segel: CourseUser) -> None:
        EventTagFactory.create(name="Critical")
        drf.force_authenticate(segel)
        response = drf.post(
            "/schedule/event-tags/",
            {"name": "Critical", "color": "#00FF00"},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestEventTaggingAPI:
    @pytest.fixture
    def event(self) -> Event:
        return EventFactory.create(
            title="Tagged Event",
            start=datetime.datetime(2026, 1, 1, 8, 0, tzinfo=datetime.UTC),
            end=datetime.datetime(2026, 1, 1, 10, 0, tzinfo=datetime.UTC),
        )

    @pytest.fixture
    def tag(self) -> EventTag:
        return EventTagFactory.create(name="Coordinated")

    def test_segel_can_create_tagging(self, drf: APIClient, segel: CourseUser, event: Event, tag: EventTag) -> None:
        drf.force_authenticate(segel)
        response = drf.post(
            "/schedule/event-taggings/",
            {"event_id": event.id, "tag_id": tag.id},
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert EventTagging.objects.filter(event=event, tag=tag).exists()

    def test_segel_can_delete_tagging(self, drf: APIClient, segel: CourseUser, event: Event, tag: EventTag) -> None:
        et = EventTagging.objects.create(event=event, tag=tag)
        drf.force_authenticate(segel)
        response = drf.delete(f"/schedule/event-taggings/{et.id}/")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not EventTagging.objects.filter(id=et.id).exists()

    def test_hanich_cannot_create_tagging(
        self, drf: APIClient, hanich: CourseUser, event: Event, tag: EventTag
    ) -> None:
        drf.force_authenticate(hanich)
        response = drf.post(
            "/schedule/event-taggings/",
            {"event_id": event.id, "tag_id": tag.id},
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_duplicate_tagging_rejected(self, drf: APIClient, segel: CourseUser, event: Event, tag: EventTag) -> None:
        EventTagging.objects.create(event=event, tag=tag)
        drf.force_authenticate(segel)
        response = drf.post(
            "/schedule/event-taggings/",
            {"event_id": event.id, "tag_id": tag.id},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestEventTagDiskSync:
    """EventTag save/load from event_tags.json."""

    @pytest.fixture(autouse=True)
    def _clean_tags(self) -> None:
        EventTag.objects.all().delete()

    def test_save_event_tags(self, settings: SettingsWrapper, tmp_path: os.PathLike[str]) -> None:
        settings.GLOBAL_FS_LOCATION = str(tmp_path)
        EventTag.objects.create(name="Coordinated", color="#ff0000")
        EventTag.objects.create(name="Special", color="#00ff00")

        save_event_tags()

        path = os.path.join(str(tmp_path), "event_tags.json")
        assert os.path.isfile(path)
        with open(path) as f:
            data = json.load(f)

        assert len(data) == 2
        names = {tag["name"] for tag in data}
        assert names == {"Coordinated", "Special"}

    def test_load_event_tags_creates(self, settings: SettingsWrapper, tmp_path: os.PathLike[str]) -> None:
        settings.GLOBAL_FS_LOCATION = str(tmp_path)
        path = os.path.join(str(tmp_path), "event_tags.json")
        with open(path, "w") as f:
            json.dump(
                [
                    {"name": "Coordinated", "color": "#ff0000"},
                    {"name": "Special", "color": "#00ff00"},
                ],
                f,
            )

        load_event_tags()

        assert EventTag.objects.count() == 2
        tag = EventTag.objects.get(name="Coordinated")
        assert tag.color == "#ff0000"

    def test_load_event_tags_updates(self, settings: SettingsWrapper, tmp_path: os.PathLike[str]) -> None:
        settings.GLOBAL_FS_LOCATION = str(tmp_path)
        EventTag.objects.create(name="Coordinated", color="#ff0000")

        path = os.path.join(str(tmp_path), "event_tags.json")
        with open(path, "w") as f:
            json.dump(
                [{"name": "Coordinated", "color": "#00ff00"}],
                f,
            )

        load_event_tags()

        tag = EventTag.objects.get(name="Coordinated")
        assert tag.color == "#00ff00"

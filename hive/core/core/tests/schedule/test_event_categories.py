"""Tests for EventCategory disk sync (save/load) and PowerSync stream permissions."""

import json
import os

import pytest
from pytest_django.fixtures import SettingsWrapper
from rest_framework import status
from rest_framework.test import APIClient

from core.management.models import CourseUser
from core.schedule.fs import load_event_categories, save_event_categories
from core.schedule.models import EventCategory
from core.settings import ScheduleMode


@pytest.mark.django_db
class TestEventCategoryDiskSync:
    """EventCategory save/load from event_categories.json.
    Load creates or updates categories present in the file.
    """

    @pytest.fixture(autouse=True)
    def _clean_categories(self) -> None:
        """Clear migration-created categories so tests control exact state."""
        EventCategory.objects.all().delete()

    @pytest.mark.parametrize(
        ("name", "fields"),
        [
            (
                "עע",
                {
                    "color": "#ff0000",
                    "has_lesson": True,
                    "students_see_subject": False,
                    "visible_to_students": True,
                    "hide_details_in_review": False,
                },
            ),
            (
                "הרצאה",
                {
                    "color": "#00ff00",
                    "has_lesson": True,
                    "students_see_subject": True,
                    "visible_to_students": False,
                    "hide_details_in_review": True,
                },
            ),
            (
                "הפסקה",
                {
                    "color": "#0000ff",
                    "has_lesson": False,
                    "students_see_subject": False,
                    "visible_to_students": True,
                    "hide_details_in_review": True,
                },
            ),
        ],
    )
    def test_save_event_category(
        self,
        settings: SettingsWrapper,
        tmp_path: os.PathLike[str],
        name: str,
        fields: dict[str, object],
    ) -> None:
        settings.GLOBAL_FS_LOCATION = str(tmp_path)
        EventCategory.objects.create(name=name, **fields)

        save_event_categories()

        path = os.path.join(str(tmp_path), "event_categories.json")
        with open(path) as f:
            data = json.load(f)

        assert len(data) == 1
        saved = data[0]
        assert saved["name"] == name
        for field, expected in fields.items():
            assert saved[field] == expected

    def test_load_event_categories_creates(self, settings: SettingsWrapper, tmp_path: os.PathLike[str]) -> None:
        settings.GLOBAL_FS_LOCATION = str(tmp_path)
        path = os.path.join(str(tmp_path), "event_categories.json")
        with open(path, "w") as f:
            json.dump(
                [
                    {
                        "name": "עע",
                        "color": "#ff0000",
                        "students_see_subject": False,
                        "has_lesson": True,
                    },
                    {
                        "name": "הפסקה",
                        "color": "#0000ff",
                        "students_see_subject": False,
                        "has_lesson": False,
                    },
                ],
                f,
            )

        load_event_categories()

        assert EventCategory.objects.count() == 2
        work = EventCategory.objects.get(name="עע")
        assert work.color == "#ff0000"
        assert work.has_lesson is True
        assert work.students_see_subject is False

    def test_load_event_categories_updates(self, settings: SettingsWrapper, tmp_path: os.PathLike[str]) -> None:
        settings.GLOBAL_FS_LOCATION = str(tmp_path)
        EventCategory.objects.create(name="עע", color="#ff0000")

        path = os.path.join(str(tmp_path), "event_categories.json")
        with open(path, "w") as f:
            json.dump(
                [
                    {
                        "name": "עע",
                        "color": "#00ff00",
                        "students_see_subject": True,
                        "has_lesson": True,
                    },
                ],
                f,
            )

        load_event_categories()

        work = EventCategory.objects.get(name="עע")
        assert work.color == "#00ff00"
        assert work.has_lesson is True


@pytest.mark.django_db
class TestEventCategoryAPIPermissions:
    """The "Manage Categories" menu lets segel create/edit/delete categories via the API.

    These used to be blocked in external schedule mode by InternalSchedulePermission; dropping
    it must keep them gated to segel. Running in external mode makes each test a regression
    guard: re-adding that permission would make these writes fail again.
    """

    @pytest.fixture(autouse=True)
    def _external_mode(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr("core.schedule.permissions.HIVE_SCHEDULE_MODE", ScheduleMode.EXTERNAL)

    def test_segel_can_create_category(self, drf: APIClient, segel: CourseUser) -> None:
        drf.force_authenticate(segel)

        response = drf.post("/schedule/categories/", {"name": "New Category", "color": "#123456"})

        assert response.status_code == status.HTTP_201_CREATED
        assert EventCategory.objects.filter(name="New Category", color="#123456").exists()

    def test_segel_can_edit_category(self, drf: APIClient, segel: CourseUser) -> None:
        category = EventCategory.objects.create(name="QA Test Category", color="#ff0000")
        drf.force_authenticate(segel)

        response = drf.patch(f"/schedule/categories/{category.id}/", {"color": "#00ff00"})

        assert response.status_code == status.HTTP_200_OK
        category.refresh_from_db()
        assert category.color == "#00ff00"

    def test_segel_can_delete_category(self, drf: APIClient, segel: CourseUser) -> None:
        category = EventCategory.objects.create(name="QA Test Category", color="#ff0000")
        drf.force_authenticate(segel)

        response = drf.delete(f"/schedule/categories/{category.id}/")

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not EventCategory.objects.filter(id=category.id).exists()

    def test_hanich_cannot_edit_category(self, drf: APIClient, hanich: CourseUser) -> None:
        category = EventCategory.objects.create(name="QA Test Category", color="#ff0000")
        drf.force_authenticate(hanich)

        response = drf.patch(f"/schedule/categories/{category.id}/", {"color": "#00ff00"})

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_checker_cannot_edit_category(self, drf: APIClient, checker: CourseUser) -> None:
        category = EventCategory.objects.create(name="QA Test Category", color="#ff0000")
        drf.force_authenticate(checker)

        response = drf.patch(f"/schedule/categories/{category.id}/", {"color": "#00ff00"})

        assert response.status_code == status.HTTP_403_FORBIDDEN

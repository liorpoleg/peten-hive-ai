import shutil

import pytest
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from core.course.models import Program
from core.course.serializers import validate_ai_autocheck_config
from core.management.models import CourseUser


def test_ai_autocheck_config_accepts_the_small_public_contract() -> None:
    assert validate_ai_autocheck_config(
        {"enabled": True, "student_visible": False, "default_review": False},
    ) == {
        "enabled": True,
        "student_visible": False,
        "default_review": False,
    }


@pytest.mark.parametrize(
    "value",
    [True, {"enabled": "yes"}, {"enabled": True, "provider_key": "never"}],
)
def test_ai_autocheck_config_rejects_unsafe_or_unknown_shapes(value: object) -> None:
    with pytest.raises(ValidationError):
        validate_ai_autocheck_config(value)


@pytest.mark.django_db
def test_program_directory_validation(admin: CourseUser, drf: APIClient, checker: CourseUser) -> None:
    program_name = "test_program"
    drf.force_authenticate(user=admin)
    auto_toilet = False

    response = drf.post(
        "/course/programs/",
        {
            "name": program_name,
            "checker": checker.id,
            "auto_toilet": auto_toilet,
            "auto_toilet_count": 0,
            "auto_room": False,
            "auto_schedule": False,
            "hanich_day_only": True,
            "hanich_classes_only": False,
            "hanich_raise_hand": False,
            "hanich_schedule": True,
        },
        format="json",
    )
    assert response.status_code == 201

    program = Program.objects.last()
    assert program is not None

    shutil.rmtree(program.local_metadata_path)
    auto_toilet = True

    response = drf.patch(
        f"/course/programs/{program.id}/",
        {
            "name": program_name,
            "checker": checker.id,
            "auto_toilet": auto_toilet,
            "auto_toilet_count": 0,
            "auto_room": False,
            "auto_schedule": False,
            "hanich_day_only": True,
            "hanich_classes_only": False,
            "hanich_raise_hand": False,
            "hanich_schedule": True,
        },
        format="json",
    )
    assert response.status_code == 400
    assert response.data == {
        "type": "validation_error",
        "errors": [
            {
                "code": "invalid",
                "detail": f"No such directory {program_name}",
                "attr": "name",
            }
        ],
    }

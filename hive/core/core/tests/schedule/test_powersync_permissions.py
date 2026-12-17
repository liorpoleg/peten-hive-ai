"""Tests for PowerSync JWT token generation.

Verifies that the PowerSync JWT contains correct claims for stream filtering.
Actual stream filtering is tested by the e2e integration tests (see tests/harness/).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import jwt
import pytest
from django.conf import settings as django_settings
from django.utils import timezone
from rest_framework.test import APIRequestFactory

from core.api.powersync import PowerSyncTokenView
from core.management.models import Clearance
from core.tests.management.factories import HanichFactory, SegelFactory

if TYPE_CHECKING:
    from core.api.types import CourseRequest
    from core.course.models import Program


@pytest.mark.django_db
class TestPowerSyncJWT:
    """Verify the PowerSync JWT contains correct claims for stream filtering."""

    def test_jwt_contains_clearance_for_staff(self) -> None:
        user = SegelFactory.create()
        factory = APIRequestFactory()
        request = factory.get("/api/core/powersync/token/")
        request.user = user

        response = PowerSyncTokenView().get(cast("CourseRequest", request))

        decoded = jwt.decode(
            response.data["token"],
            django_settings.SECRET_KEY,
            algorithms=["HS256"],
            audience="powersync",
        )
        assert decoded["clearance"] == Clearance.Segel

    def test_jwt_contains_clearance_for_student(self, program: Program) -> None:
        user = HanichFactory.create(program=program)
        factory = APIRequestFactory()
        request = factory.get("/api/core/powersync/token/")
        request.user = user

        response = PowerSyncTokenView().get(cast("CourseRequest", request))

        decoded = jwt.decode(
            response.data["token"],
            django_settings.SECRET_KEY,
            algorithms=["HS256"],
            audience="powersync",
        )
        assert decoded["clearance"] == Clearance.Hanich

    def test_jwt_contains_endpoint(self) -> None:
        user = SegelFactory.create()
        factory = APIRequestFactory()
        request = factory.get("/api/core/powersync/token/")
        request.user = user

        response = PowerSyncTokenView().get(cast("CourseRequest", request))

        assert response.data["endpoint"] == f"{django_settings.HOSTNAME}/powersync"

    def test_jwt_has_kid_header(self) -> None:
        user = SegelFactory.create()
        factory = APIRequestFactory()
        request = factory.get("/api/core/powersync/token/")
        request.user = user

        response = PowerSyncTokenView().get(cast("CourseRequest", request))

        header = jwt.get_unverified_header(response.data["token"])
        assert header["kid"] == "powersync"

    def test_jwt_contains_day(self) -> None:
        user = SegelFactory.create()
        factory = APIRequestFactory()
        request = factory.get("/api/core/powersync/token/")
        request.user = user

        response = PowerSyncTokenView().get(cast("CourseRequest", request))

        decoded = jwt.decode(
            response.data["token"],
            django_settings.SECRET_KEY,
            algorithms=["HS256"],
            audience="powersync",
        )
        assert decoded["day"] == timezone.localtime().date().isoformat()

    def test_jwt_has_audience(self) -> None:
        user = SegelFactory.create()
        factory = APIRequestFactory()
        request = factory.get("/api/core/powersync/token/")
        request.user = user

        response = PowerSyncTokenView().get(cast("CourseRequest", request))

        decoded = jwt.decode(
            response.data["token"],
            django_settings.SECRET_KEY,
            algorithms=["HS256"],
            audience="powersync",
        )
        assert decoded["aud"] == "powersync"

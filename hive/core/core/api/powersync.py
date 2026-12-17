import time
from collections.abc import Sequence

import jwt
from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.api.types import CourseRequest

EXPIRY_TIME_IN_SECONDS = 5 * 60


class PowerSyncTokenView(APIView):
    permission_classes: Sequence[type[IsAuthenticated]] = [IsAuthenticated]

    @extend_schema(
        responses=inline_serializer(
            name="PowerSyncToken",
            fields={
                "token": serializers.CharField(),
                "endpoint": serializers.CharField(),
                "expiresAt": serializers.IntegerField(),
            },
        ),
    )
    def get(self, request: CourseRequest) -> Response:
        now = int(time.time())
        user = request.user

        payload: dict[str, object] = {
            "sub": str(user.pk),
            "aud": "powersync",
            "iat": now,
            "exp": now + EXPIRY_TIME_IN_SECONDS,
            "clearance": user.clearance,
            "day": timezone.localtime().date().isoformat(),
        }

        token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256", headers={"kid": "powersync"})

        endpoint = f"{settings.HOSTNAME}/powersync"

        return Response(
            {
                "token": token,
                "endpoint": endpoint,
                "expiresAt": now + EXPIRY_TIME_IN_SECONDS,
            }
        )

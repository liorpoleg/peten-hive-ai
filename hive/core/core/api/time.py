from django.utils import timezone
from drf_spectacular.utils import OpenApiExample, extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView


class ServerTimeView(APIView):
    """Current server time"""

    authentication_classes = ()
    permission_classes = ()

    # ARG002: drf's signature has request, but we don't need it
    @extend_schema(
        responses={200: str},
        examples=[OpenApiExample("Success", value="2025-10-31T21:09:07.782223+00:00", response_only=True)],
    )
    def get(self, request: Request) -> Response:  # noqa: ARG002
        return Response(timezone.now().isoformat())

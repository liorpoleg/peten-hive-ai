from drf_spectacular.contrib.rest_framework_simplejwt import (
    TokenObtainPairSerializerExtension,
)
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import Token
from rest_framework_simplejwt.views import TokenObtainPairView

from core.management.models import CourseUser


class CourseTokenObtainPairSerializerExtension(TokenObtainPairSerializerExtension):  # type: ignore[no-untyped-call]
    target_class = "core.api.tokens.CourseTokenObtainPairSerializer"
    match_subclasses = True


class CourseTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user: CourseUser) -> Token:  # type: ignore[override]
        token = super().get_token(user)

        # Add custom claims
        token["clearance"] = user.clearance
        if user.program:
            token["program"] = user.program.name
        else:
            token["program"] = None
        token["user_id"] = user.pk
        return token


class CourseTokenObtainPairView(TokenObtainPairView):
    serializer_class = CourseTokenObtainPairSerializer

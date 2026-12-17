from rest_framework.serializers import ModelSerializer

from core.autocheck.models import Status


class StatusSerializer(ModelSerializer[Status]):
    class Meta:
        model = Status
        fields = ["id", "time", "action", "payload"]

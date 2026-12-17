from rest_framework.serializers import ModelSerializer

from core.api.serializers import ClearanceSerializer
from core.tags.models import Tag


class TagHanich(ModelSerializer[Tag]):
    class Meta:
        model = Tag
        fields: list[str] = []


class TagChecker(TagHanich):
    class Meta(TagHanich.Meta):
        fields = ["id", "name", "color"]


TagSerializer = ClearanceSerializer("TagSerializer", hanich=TagHanich, checker=TagChecker)


class TagDiskSerializer(ModelSerializer[Tag]):
    class Meta:
        model = Tag
        fields = ["name", "color"]

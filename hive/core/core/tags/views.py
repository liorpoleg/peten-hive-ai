from core.api.permissions import Permission
from core.api.views import ClearanceViewSet
from core.management.models import Clearance
from core.tags.filters import TagFiler
from core.tags.models import Tag
from core.tags.serializers import TagSerializer


@Permission.Read(Clearance.Checker)
@Permission.All(Clearance.Segel)
class TagViewSet(ClearanceViewSet[Tag]):
    """
    Tags
    """

    serializers_class = TagSerializer
    queryset = Tag.objects.all()
    filter_backends = [TagFiler]

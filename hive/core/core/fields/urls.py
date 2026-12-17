from core.api.routers import create_router
from core.fields.views import FormFieldViewSet

router = create_router("Fields", "Exercise Fields")
router.register("", FormFieldViewSet)

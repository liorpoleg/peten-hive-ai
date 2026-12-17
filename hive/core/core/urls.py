from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import token_refresh

import core.assignments.urls
import core.course.urls
import core.help.urls
import core.management.urls
import core.notifications.urls
import core.queues.urls
import core.schedule.urls
import core.settings
import core.tags.urls
from core.api.powersync import PowerSyncTokenView
from core.api.time import ServerTimeView
from core.api.tokens import CourseTokenObtainPairView

urlpatterns = [
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("management/", include(core.management.urls)),
    path("notification/", include(core.notifications.urls)),
    path("course/", include(core.course.urls)),
    path("tags/", include(core.tags.urls)),
    path("assignments/", include(core.assignments.urls)),
    path("help/", include(core.help.urls)),
    path("queues/", include(core.queues.urls)),
    path("schedule/", include(core.schedule.urls)),
    path("time/", ServerTimeView.as_view(), name="server-time"),
    path("token/", CourseTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", token_refresh, name="token_refresh"),
    path("powersync/token/", PowerSyncTokenView.as_view(), name="powersync_token"),
    path("", include("django_prometheus.urls")),
]

if core.settings.DEBUG and core.settings.DEBUG_TOOLBAR:
    urlpatterns += [
        path("__debug__/", include("debug_toolbar.urls")),
    ]

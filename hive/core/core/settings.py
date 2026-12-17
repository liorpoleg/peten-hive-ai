import datetime
import logging
import os
import sys
from enum import StrEnum

import django_stubs_ext
import environ
import toml
from celery import Task

settings = environ.Env()
settings.escape_proxy = True

# Django & Celery monkey patching
django_stubs_ext.monkeypatch()
# ARG005: this is what celery-types says to do: https://github.com/sbdchd/celery-types?tab=readme-ov-file#install
Task.__class_getitem__ = classmethod(lambda cls, *args, **kwargs: cls)  # type: ignore[attr-defined]  # noqa: ARG005

HIVE_API_URL = settings.str("HIVE_API_URL", "")

if settings.bool("TYPE_CHECKING", False) or settings.bool("READ_ENV_FILE", False):
    current_path = os.path.dirname(os.path.realpath(__file__))
    env_path = os.path.join(current_path, "../../.env")
    settings.read_env(env_path)

VERSION = toml.load("pyproject.toml")["project"]["version"] if os.path.isfile("pyproject.toml") else "5"

TIME_ZONE = settings.str("HIVE_TIME_ZONE")

HIVE_STAFF_FS = settings.str("HIVE_STAFF_FS")
HIVE_PROGRAM_METADATA_SUBDIRECTORY = settings.str("HIVE_PROGRAM_METADATA_SUBDIRECTORY")
HIVE_SUBJECT_METADATA_SUBDIRECTORY = settings.str("HIVE_SUBJECT_METADATA_SUBDIRECTORY")
HIVE_MODULE_METADATA_SUBDIRECTORY = settings.str("HIVE_MODULE_METADATA_SUBDIRECTORY")

HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY = settings.str("HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY")
HIVE_SUBJECT_MODULES_SUBDIRECTORY = settings.str("HIVE_SUBJECT_MODULES_SUBDIRECTORY")
HIVE_MODULE_EXERCISES_SUBDIRECTORY = settings.str("HIVE_MODULE_EXERCISES_SUBDIRECTORY")
HIVE_MODULE_LECTURES_SUBDIRECTORY = settings.str("HIVE_MODULE_LECTURES_SUBDIRECTORY")
if HIVE_MODULE_EXERCISES_SUBDIRECTORY == HIVE_MODULE_LECTURES_SUBDIRECTORY:
    raise ValueError("HIVE_MODULE_EXERCISES_SUBDIRECTORY must differ from HIVE_MODULE_LECTURES_SUBDIRECTORY")

HIVE_EXERCISE_FILES_SUBDIRECTORY = settings.str("HIVE_EXERCISE_FILES_SUBDIRECTORY")


class ScheduleMode(StrEnum):
    INTERNAL = "internal"
    EXTERNAL = "external"


HIVE_SCHEDULE_MODE = ScheduleMode(settings.str("HIVE_SCHEDULE_MODE"))

CALENDARS_PATH = "/mnt/calendars/Calendar.ics"
TRASH_PATH = "/mnt/trash/"
HIVE_DOCKER_SOCKET_URL = settings.str("HIVE_DOCKER_SOCKET_URL")
HIVE_WINDOWS_DOCKER_SOCKET_URL = settings.str("HIVE_WINDOWS_DOCKER_SOCKET_URL")

HIVE_EXERCISE_PATBAS_PATH = settings.str("HIVE_EXERCISE_PATBAS_PATH")
HIVE_EXERCISE_HANICH_PATH = settings.str("HIVE_EXERCISE_HANICH_PATH")
HIVE_EXERCISE_PREVIEW_PATH = settings.str("HIVE_EXERCISE_PREVIEW_PATH")
HIVE_EXERCISE_MD_FOLDER_PATH = settings.str("HIVE_EXERCISE_MD_FOLDER_PATH")
HIVE_EXERCISE_MD_FILE_PATH = settings.str("HIVE_EXERCISE_MD_FILE_PATH")
HIVE_EXERCISE_MD_MEDIA_PATH = settings.str("HIVE_EXERCISE_MD_MEDIA_PATH")
HIVE_EXERCISE_PATBAS_PREVIEW_PATH = settings.str("HIVE_EXERCISE_PATBAS_PREVIEW_PATH")
HIVE_EXERCISE_PATBAS_MD_FOLDER_PATH = settings.str("HIVE_EXERCISE_PATBAS_MD_FOLDER_PATH")
HIVE_EXERCISE_PATBAS_MD_FILE_PATH = settings.str("HIVE_EXERCISE_PATBAS_MD_FILE_PATH")

HIVE_DAILY_REVIEW_SUBJECT_NAME = settings.str("HIVE_DAILY_REVIEW_SUBJECT_NAME")
HIVE_DAILY_REVIEW_MODULE_ORDER = settings.str("HIVE_DAILY_REVIEW_MODULE_ORDER")
HIVE_DAILY_REVIEW_MODULE_NAME = settings.str("HIVE_DAILY_REVIEW_MODULE_NAME")
HIVE_DAILY_REVIEW_TEMPLATE_EXERCISE_ORDER = settings.str("HIVE_DAILY_REVIEW_TEMPLATE_EXERCISE_ORDER")
HIVE_DAILY_REVIEW_TEMPLATE_EXERCISE_NAME = settings.str("HIVE_DAILY_REVIEW_TEMPLATE_EXERCISE_NAME")
HIVE_DAILY_REVIEW_BASE_EXERCISE_ORDER = settings.str("HIVE_DAILY_REVIEW_BASE_EXERCISE_ORDER")
HIVE_DAILY_REVIEW_BASE_EXERCISE_NAME = settings.str("HIVE_DAILY_REVIEW_BASE_EXERCISE_NAME")

SECRET_KEY = settings.str("HIVE_SECRET_KEY")
HIVE_ENABLE_REGISTRATION = settings.bool("HIVE_ENABLE_REGISTRATION")
HIVE_REGISTRATION_SECRET = settings.str("HIVE_REGISTRATION_SECRET")
HIVE_ENABLE_PW_CHANGE = settings.bool("HIVE_ENABLE_PW_CHANGE")

HIVE_AUTOCHECK_CONTAINER_TIMEOUT_SECS = settings.int("HIVE_AUTOCHECK_CONTAINER_TIMEOUT_SECS")

HOSTNAME = settings.str("HIVE_HOSTNAME")
HIVE_AI_AUTOCHECK_IMAGE = settings.str("HIVE_AI_AUTOCHECK_IMAGE", "hive-autocheck:latest")
HIVE_AI_AUTOCHECK_URL = settings.str("HIVE_AI_AUTOCHECK_URL", HOSTNAME)
HIVE_AI_AUTOCHECK_TLS_MODE = settings.str("HIVE_AI_AUTOCHECK_TLS_MODE", "auto").lower()
HIVE_AI_AUTOCHECK_CA_FILE = settings.str("HIVE_AI_AUTOCHECK_CA_FILE", "/etc/hive-ai/ssl/ca.pem")
if HIVE_AI_AUTOCHECK_TLS_MODE not in {"auto", "system", "custom"}:
    raise ValueError("HIVE_AI_AUTOCHECK_TLS_MODE must be auto, system, or custom")

CACHES = {
    "default": {
        "BACKEND": "django_prometheus.cache.backends.redis.RedisCache",
        "LOCATION": "redis://redis:6379",
        "KEY_PREFIX": "core",
    },
}

CELERY_TIMEZONE = TIME_ZONE
CELERY_ENABLE_UTC = False
CELERY_BROKER_URL = CACHES["default"]["LOCATION"]
CELERY_TASK_DEFAULT_QUEUE = "core"
CELERY_WORKER_MAX_TASKS_PER_CHILD = 100
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

CELERY_BEAT_SCHEDULE = {
    "reload-schedules": {
        "task": "core.schedule.tasks.update_schedule",
        "schedule": 35.0,
        "options": {
            "expires": 15.0,
        },
    },
    "update-current-assignment": {
        "task": "core.management.tasks.update_current_assignment_task",
        "schedule": 10,
    },
}


FORCE_SCRIPT_NAME = "/api/core/"  # Make sure this ends with a /

STATIC_URL = FORCE_SCRIPT_NAME + "static/"
STATIC_ROOT = "/mnt/static/"

MEDIA_URL = FORCE_SCRIPT_NAME + "media/"
MEDIA_ROOT = "/mnt/media/"


CORE_URL_LOCATION = "/api/course/"
CORE_FS_LOCATION = "/mnt/hive/"
GLOBAL_FS_LOCATION = CORE_FS_LOCATION

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
    },
]

ALLOWED_HOSTS = ["*"]

LANGUAGE_CODE = "en-us"

USE_I18N = False
USE_TZ = True

X_FRAME_OPTIONS = "SAMEORIGIN"

CORS_ALLOWED_ORIGINS = [
    "http://localhost",
    "http://127.0.0.1",
    HOSTNAME,
]

PROMETHEUS_LATENCY_BUCKETS = (
    0.010,
    0.1,
    0.25,
    0.5,
    0.75,
    1.0,
    2.0,
    5.0,
    10.0,
    float("inf"),
)


MIDDLEWARE = [
    "django_prometheus.middleware.PrometheusBeforeMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django_prometheus.middleware.PrometheusAfterMiddleware",
]

ROOT_URLCONF = "core.urls"

INSTALLED_APPS = [
    "django_prometheus",
    "django_extensions",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "pgtrigger",
    "corsheaders",
    "django_filters",
    "rest_framework",
    "rest_framework_simplejwt",
    "drf_standardized_errors",
    "drf_spectacular",
    "drf_spectacular_sidecar",
    "core.management",
    "core.course",
    "core.fields",
    "core.tags",
    "core.assignments",
    "core.help",
    "core.queues",
    "core.notifications",
    "core.utils",
    "core.schedule",
    "core.autocheck",
]

SILENCED_SYSTEM_CHECKS = ["fields.W342"]

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[%(levelname)s %(asctime)s %(module)s] %(message)s",
        },
    },
    "handlers": {
        "console": {"level": "DEBUG", "class": "logging.StreamHandler", "stream": sys.stderr, "formatter": "verbose"},
    },
    "loggers": {
        "core": {
            "handlers": ["console"],
            "level": "DEBUG",
            "propagate": True,
        },
        "django": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": True,
        },
    },
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Core API",
    "DESCRIPTION": "Core Course System",
    "VERSION": VERSION,
    "SCHEMA_PATH_PREFIX_INSERT": FORCE_SCRIPT_NAME[:-1],  # Remove the last slash
    "SERVE_INCLUDE_SCHEMA": False,
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "COMPONENT_SPLIT_REQUEST": True,
    "DEFAULT_GENERATOR_CLASS": "core.api.generators.AdminSchemaGenerator",
    "SERVE_PUBLIC": False,
    "POSTPROCESSING_HOOKS": ["drf_standardized_errors.openapi_hooks.postprocess_schema_enums"],
    "ENUM_NAME_OVERRIDES": {
        "ValidationErrorEnum": "drf_standardized_errors.openapi_serializers.ValidationErrorEnum.choices",
        "ClientErrorEnum": "drf_standardized_errors.openapi_serializers.ClientErrorEnum.choices",
        "ServerErrorEnum": "drf_standardized_errors.openapi_serializers.ServerErrorEnum.choices",
        "ErrorCode401Enum": "drf_standardized_errors.openapi_serializers.ErrorCode401Enum.choices",
        "ErrorCode403Enum": "drf_standardized_errors.openapi_serializers.ErrorCode403Enum.choices",
        "ErrorCode404Enum": "drf_standardized_errors.openapi_serializers.ErrorCode404Enum.choices",
        "ErrorCode405Enum": "drf_standardized_errors.openapi_serializers.ErrorCode405Enum.choices",
        "ErrorCode406Enum": "drf_standardized_errors.openapi_serializers.ErrorCode406Enum.choices",
        "ErrorCode415Enum": "drf_standardized_errors.openapi_serializers.ErrorCode415Enum.choices",
        "ErrorCode429Enum": "drf_standardized_errors.openapi_serializers.ErrorCode429Enum.choices",
        "ErrorCode500Enum": "drf_standardized_errors.openapi_serializers.ErrorCode500Enum.choices",
        "ClearanceEnum": "core.management.models.Clearance",
        "AssignmentResponseTypeEnum": "core.assignments.models.AssignmentResponseType",
        "AssignmentStatusEnum": "core.assignments.models.AssignmentStatusNames",
        "HelpResponseTypeEnum": "core.help.models.HelpResponseType",
        "FormFieldTypeEnum": "core.fields.models.FormFieldType",
        "ExercisePreviewTypes": "core.course.models.ExercisePreviewTypes",
    },
    "SWAGGER_UI_SETTINGS": {
        "deepLinking": True,
        "persistAuthorization": True,
    },
    "APPEND_COMPONENTS": {
        "securitySchemes": {
            "jwtAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
            },
        },
    },
}
DRF_STANDARDIZED_ERRORS = {"EXCEPTION_HANDLER_CLASS": "core.api.exceptions.IntegrityExceptionHandler"}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": datetime.timedelta(minutes=settings.int("HIVE_ACCESS_TOKEN_LIFETIME_MINUTES", 60)),
    "REFRESH_TOKEN_LIFETIME": datetime.timedelta(days=settings.int("HIVE_REFRESH_TOKEN_LIFETIME_DAYS", 5)),
    "ROTATE_REFRESH_TOKENS": True,
    "USER_ID_FIELD": "username",
    "USER_ID_CLAIM": "username",
}

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

WSGI_APPLICATION = "core.wsgi.application"

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "EXCEPTION_HANDLER": "drf_standardized_errors.handler.exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_standardized_errors.openapi.AutoSchema",
    "UNAUTHENTICATED_USER": "core.api.generators.AnonymousCourseUser",
}

if settings.bool("HIVE_LDAP_AUTHENTICATION"):
    AUTHENTICATION_BACKENDS = ["core.management.auth.LDAPAuthenticationBackend"]
    if settings.bool("HIVE_ENABLE_REGISTRATION"):
        AUTHENTICATION_BACKENDS.append("core.management.auth.NonHanichAuthenticationBackend")
else:
    AUTHENTICATION_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]

LDAP_SETTINGS = {
    "HIVE_LDAP_PROVIDER": settings.str("HIVE_LDAP_PROVIDER"),
    "HIVE_LDAP_SEARCH_DN_PATH": settings.str("HIVE_LDAP_SEARCH_DN_PATH"),
    "HIVE_LDAP_MASTER_USER": settings.str("HIVE_LDAP_MASTER_USER"),
    "HIVE_LDAP_MASTER_PASSWORD": settings.str("HIVE_LDAP_MASTER_PASSWORD"),
    "HIVE_LDAP_SEARCH_FILTER": settings.str("HIVE_LDAP_SEARCH_FILTER"),
}

AUTH_USER_MODEL = "management.CourseUser"

DATABASES = {
    "default": {
        "CONN_MAX_AGE": None,
        "CONN_HEALTH_CHECKS": True,
        "ENGINE": "django_prometheus.db.backends.postgresql",
        "NAME": "core",
        "USER": "core",
        "PASSWORD": settings.str("HIVE_CORE_DATABASE_PASSWORD"),
        "HOST": "database",
        "PORT": 5432,
        "TEST": {"NAME": "core_test"},
    },
}


# Debug settings. Note that debug is disabled if pytesting
DEBUG = settings.bool("DEBUG", False) and "pytest" not in sys.modules
DEBUG_TOOLBAR = False
DEBUG_PORT = 5678

if DEBUG:
    # When generating dummy, we need this set to true.
    CELERY_TASK_ALWAYS_EAGER = settings.bool("EAGER_TASKS_FOR_DUMMY", False)

    # Enable debug toolbar only if HIVE_CORE_WORKERS is 1 - it cannot work with swagger otherwise
    # see https://django-debug-toolbar.readthedocs.io/en/latest/configuration.html#render-panels
    # (swagger requires the history feature, as it is the only way debug toolbar enables ajax)
    # see https://github.com/jazzband/django-debug-toolbar/pull/1250
    if settings.int("HIVE_CORE_WORKERS") == 1:
        DEBUG_TOOLBAR = True
        MIDDLEWARE += [
            "debug_toolbar.middleware.DebugToolbarMiddleware",
        ]
        INSTALLED_APPS += ["debug_toolbar"]
        DEBUG_TOOLBAR_CONFIG = {
            "SHOW_TOOLBAR_CALLBACK": lambda _request: True,
            "RESULTS_CACHE_SIZE": 1000,
        }

    # DJANGO and uwsgi may use more than one thread, so check this is the right one.
    if not os.getenv("RUN_MAIN"):
        # Open debug port
        # T100: we use debugpy on purpose :)
        import debugpy  # noqa: T100

        # Bug causes it to think uwsgi is python
        debugpy.configure({"python": "python3", "subProcess": True})

        # Try to listen, but don't crash if port is in use - e.g. someone is trying to run tests while the server is running
        try:
            # T100: we use debugpy on purpose :)
            # S104: we open it on all interfaces on purpose, this runs inside of docker
            debugpy.listen(("0.0.0.0", DEBUG_PORT))  # noqa: S104, T100
        except RuntimeError:
            logger = logging.getLogger(__name__)
            logger.debug("Not enabling debugging as address is in use")

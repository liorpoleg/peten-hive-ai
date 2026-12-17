from django.core.exceptions import SuspiciousFileOperation
from django.db import IntegrityError
from drf_standardized_errors.handler import ExceptionHandler
from rest_framework.exceptions import APIException, NotFound, ValidationError


class CoreIntegrityError(ValidationError):
    status_code = 400
    default_detail = "The attempted request is not valid"
    default_code = "integrity_error"


class IntegrityExceptionHandler(ExceptionHandler):
    def convert_known_exceptions(self, exc: Exception) -> Exception:
        if isinstance(exc, FileNotFoundError):
            return NotFound(exc)  # type: ignore[arg-type]
        if isinstance(exc, SuspiciousFileOperation):
            return APIException(exc)  # type: ignore[arg-type]
        if isinstance(exc, IntegrityError):
            return CoreIntegrityError(exc)  # type: ignore[arg-type]
        return super().convert_known_exceptions(exc)

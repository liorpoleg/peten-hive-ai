from __future__ import annotations

from typing import TYPE_CHECKING, Any, Generic, TypeVar

from django.db import models
from django_prometheus.models import ExportModelOperationsMixin


class Thread(ExportModelOperationsMixin("thread"), models.Model):  # type: ignore[misc]
    """
    Abstract thread class, Helps and Assignments inherit from this.
    """

    # The user this thread is for
    user = models.ForeignKey("management.CourseUser", on_delete=models.CASCADE)

    # Notifications
    subscribed = models.ManyToManyField(
        "management.CourseUser",
        related_name="%(class)ss_subscription",
    )

    # When was the thread created?
    date = models.DateTimeField(auto_now_add=True)

    # Is someone checking this thread + who
    checker = models.ForeignKey(
        "management.CourseUser",
        related_name="checking_%(class)ss",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )

    # Latest visible-to-students response time
    last_updated = models.DateTimeField(auto_now_add=True)

    # Latest response time
    last_staff_updated = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ["-date"]

    def __str__(self) -> str:
        return f"Thread: {self.user}"


ThreadType = TypeVar("ThreadType", bound=Thread)


def _get_file_dir(instance: Response[ThreadType], filename: str) -> str:
    return f"./{instance.base_file_directory}/{filename}"


# Really ugly magic because django kinda sucks with types
# see https://code.djangoproject.com/ticket/33174
if TYPE_CHECKING:
    from types import GenericAlias

    from django.db.models.expressions import Combinable

    class ResponseBase(Generic[ThreadType]):
        thread: models.ForeignKey[ThreadType | Combinable, ThreadType]

else:

    class ResponseBase:
        def __class_getitem__(cls, item: Any) -> GenericAlias:
            return cls


class Response(ExportModelOperationsMixin("response"), models.Model, ResponseBase[ThreadType]):  # type: ignore[misc]
    """
    An answer or a help message
    """

    thread: models.ForeignKey[ThreadType | Combinable, ThreadType]

    user = models.ForeignKey("management.CourseUser", on_delete=models.CASCADE, related_name="%(class)s_authored")

    date = models.DateTimeField(auto_now_add=True)

    # Should show checker name, or the name set in the program?
    hide_checker_name = models.BooleanField(default=False)

    # Should show only to Segel?
    segel_only = models.BooleanField(default=False)

    # Should response start with "Dear students?"
    dear_student = models.BooleanField(default=False)

    file = models.FileField(
        upload_to=_get_file_dir,
        max_length=255,
        blank=True,
        null=True,
    )

    file_name = models.CharField(
        max_length=255,
        blank=True,
    )

    base_file_directory: str = "files"

    class Meta:
        ordering = ["date"]
        get_latest_by = "date"
        abstract = True

    def __str__(self) -> str:
        return f"Response: by {self.user}"


ResponseType = TypeVar("ResponseType", bound=Response[Any])

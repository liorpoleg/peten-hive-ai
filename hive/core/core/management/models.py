from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, cast

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models, transaction
from django.db.models import Q
from django.utils import timezone
from django_prometheus.models import ExportModelOperationsMixin
from model_utils import FieldTracker

from core.api.tracing import tracer

if TYPE_CHECKING:
    from collections.abc import Iterable

    from django.db.models.base import ModelBase

    from core.queues.models import Queue
    from core.schedule.models import Lesson

logger = logging.getLogger(__name__)


class Clearance(models.IntegerChoices):
    Hanich = 1
    Checker = 2
    Segel = 3
    Admin = 5


class Status(models.TextChoices):
    Present = "Present"
    RaisedHand = "Raised Hand"
    ToiletRequest = "Toilet Request"
    Toilet = "Toilet"
    PersonalTalk = "Personal Talk"
    WorkTalk = "Work Talk"
    Medical = "Medical"
    Prayer = "Prayer"
    Room = "Room"
    Home = "Home"


class Gender(models.TextChoices):
    Male = "Male"
    Female = "Female"
    NonBinary = "NonBinary"


class ClassType(models.TextChoices):
    Room = "Room"
    StudentGroup = "Student Group"


class UserManager(BaseUserManager["CourseUser"]):
    """
    Our custom user manager exists for one reason only - it modifies
    `manage.py createsuperuser` to make the superuser an admin.
    This is required because the django admin site is disabled, so otherwise the DB
    must be manually edited to create the first admin user.
    """

    def create_user(self, username: str, password: str, **extra_fields: Any) -> CourseUser:
        if not username:
            raise ValueError("The username must be set")
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, username: str, password: str, **extra_fields: Any) -> CourseUser:
        extra_fields.setdefault("gender", Gender.Male)
        extra_fields.setdefault("status", Status.Present)
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        # This is where the magic happens and the superuser becomes an admin
        extra_fields.setdefault("clearance", Clearance.Admin)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        if extra_fields.get("clearance") is not Clearance.Admin:
            raise ValueError("Superuser must have is_staff=True.")
        return self.create_user(username, password, **extra_fields)


class CourseUser(ExportModelOperationsMixin("courseuser"), AbstractUser):  # type: ignore[misc]
    """
    Adds some fields to the default profile.
    """

    # Clearance level
    clearance = cast("Clearance", models.IntegerField(choices=Clearance.choices))
    teacher = models.BooleanField(default=False)

    # What is the hanich's program?
    program = models.ForeignKey(
        "course.Program",
        related_name="hanichim",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )

    # On which queue is the user currently working?
    queue = models.ForeignKey(
        "queues.Queue",
        related_name="users",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    disable_queue = models.BooleanField(default=True)

    # On which queue is the user currently working?
    user_queue = models.ForeignKey(
        "queues.Queue",
        related_name="user_queue_users",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    disable_user_queue = models.BooleanField(default=True)

    # Does the user have an Override Queue?
    override_queue = models.ForeignKey(
        "queues.Queue",
        related_name="override_queue_users",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )

    # Comment for checkers
    checkers_brief = models.TextField(default="", blank=True)

    # Metadata
    number = models.IntegerField(null=True, blank=True)
    gender = models.CharField(max_length=20, choices=Gender.choices)
    avatar = models.FileField(
        upload_to="avatars",
        max_length=255,
        blank=True,
        null=True,
    )
    avatar_filename = models.CharField(
        max_length=255,
        blank=True,
    )
    mentor = models.ForeignKey("management.CourseUser", related_name="mentees", null=True, on_delete=models.SET_NULL)

    # Status (outside, working...)
    status = models.CharField(max_length=20, choices=Status.choices)
    status_date = models.DateTimeField(default=timezone.now)
    last_checked_in = models.IntegerField(default=0)

    confirmed = models.BooleanField(default=False)

    # current assignment could be None because there is no assignment,
    # that's not a reason to keep re-checking it...
    valid = models.BooleanField(default=False)

    # Current assignment
    current_assignment = models.ForeignKey(
        "assignments.Assignment",
        related_name="current_users",
        null=True,
        on_delete=models.SET_NULL,
    )

    # Current assignment
    current_assignment_options = models.ManyToManyField("assignments.Assignment", related_name="current_optional_users")

    hostname = models.CharField(max_length=255, blank=True, default="")

    # _id names for FKs - the tracker checks deferred fields by attname, else it loads them and recurses on delete
    tracker = FieldTracker(
        fields=[
            "status",
            "queue_id",
            "user_queue_id",
            "override_queue_id",
            "disable_queue",
            "disable_user_queue",
            "current_assignment_id",
        ]
    )

    def update_current_assignment(self) -> None:
        with tracer.start_as_current_span(
            "user.update_current_assignment", attributes={"user.number": self.number or 0}
        ):
            self._update_current_assignment()

    def _update_current_assignment(self) -> None:
        # Updates the current assignment
        logger.info(f"Recalculating current assignment for user {self.number}")
        new_assignment_options = []
        current_assignment_options = self.current_assignment_options.all()

        # If override queue, get options from it first
        if self.override_queue:
            new_assignment_options = self.override_queue.current_assignment(self)

        # if not override queue, or override queue doesn't have any new assignment options, then class queue -> user queue
        if self.override_queue is None or new_assignment_options == []:
            # If regular queue isn't disabled, start with it
            if self.queue and not (self.override_queue is not None and self.disable_queue):
                new_assignment_options = self.queue.current_assignment(self)
            # Only if it is done / disabled, go on to user queue if it's also not disabled
            if (
                not new_assignment_options
                and self.user_queue
                and not (self.override_queue is not None and self.disable_user_queue)
            ):
                new_assignment_options = self.user_queue.current_assignment(self)

        # In a transaction to make sure we don't change the current_assignment_options without
        # current_assignment, confirmed and valid - in case the celery task times out
        with transaction.atomic():
            # If the options changed, update current assignment
            if set(new_assignment_options) != set(current_assignment_options):
                self.current_assignment_options.set(new_assignment_options)
                match len(new_assignment_options):
                    case 0:
                        # If we have no options, set current assignment to none
                        self.current_assignment = None
                        self.confirmed = True
                    case 1:
                        # If there's only one option, set it as current
                        self.current_assignment = new_assignment_options[0]
                        self.confirmed = False
                    case _:
                        # Otherwise, require the user to choose their current assignment
                        self.current_assignment = None
                        self.confirmed = False

            # Changed or unchanged we're done, mark as valid and save
            self.valid = True
            self.save()

    def display_name(self, user: CourseUser) -> str:
        """Displays a student's name nicely, based on requesting user's permissions

        Args:
            user (CourseUser): The requesting user

        Returns:
            str: How to display this user's name
        """
        if user.clearance == Clearance.Hanich:
            if self.clearance == Clearance.Hanich:
                return f"{self.first_name} {self.last_name}"
            return f"{self.first_name}"
        if user.clearance < Clearance.Segel:
            if self.clearance == Clearance.Hanich:
                return f"{self.number}"
            return f"{self.first_name} {self.last_name}"
        if self.clearance == Clearance.Hanich:
            return f"{'Teacher' if self.teacher else self.number} - {self.first_name} {self.last_name}"
        return f"{self.first_name} {self.last_name}"

    # Manager class
    objects: UserManager = UserManager()  # type: ignore[assignment, misc]

    def __str__(self) -> str:
        return str(self.id)

    # FBT001, FBT002: this is django's signature for save
    def save(
        self,
        force_insert: bool | tuple[ModelBase, ...] = False,  # noqa: FBT001, FBT002
        force_update: bool = False,  # noqa: FBT001, FBT002
        using: str | None = None,
        update_fields: Iterable[str] | None = None,
    ) -> None:
        # tracker reports everything changed on create, so only run on updates
        if not self._state.adding:
            # Update status time & create history log on status change
            if self.tracker.has_changed("status"):
                self.status_date = timezone.now()
                UserHistory.create_history(self).save()
            # Mark queue as invalid
            if (
                self.tracker.has_changed("queue_id")
                or self.tracker.has_changed("user_queue_id")
                or self.tracker.has_changed("override_queue_id")
                or self.tracker.has_changed("disable_queue")
                or self.tracker.has_changed("disable_user_queue")
            ):
                logger.info(f"User {self.number} queue changed, invalidating current assignment")
                self.valid = False
            # Update current assignment if chosen
            if self.tracker.has_changed("current_assignment_id"):
                UserHistory.create_history(self).save()

        return super().save(
            force_insert=force_insert,
            force_update=force_update,
            using=using,
            update_fields=update_fields,
        )

    class Meta:
        constraints = [
            models.CheckConstraint(
                name="hanich_required_fields",
                condition=(
                    Q(clearance=Clearance.Hanich, program__isnull=False, number__isnull=False)
                    | (~Q(clearance=Clearance.Hanich) & Q(program__isnull=True, number__isnull=True, teacher=False))
                ),
            ),
        ]
        ordering = ["number", "clearance", "first_name", "last_name", "id"]


class Class(ExportModelOperationsMixin("class"), models.Model):  # type: ignore[misc]
    """
    Allow grouping students
    """

    # Which program is this class a part of?
    program = models.ForeignKey(
        "course.Program",
        related_name="classes",
        on_delete=models.CASCADE,
    )

    # The class's name
    name = models.CharField(max_length=100, unique=True)

    # Description (invisible to students)
    description = models.CharField(max_length=100, blank=True, default="")

    # The class's mail
    email = models.EmailField(max_length=254, blank=True)

    # Users in it
    users = models.ManyToManyField(CourseUser, related_name="classes", through="Seating")  # type: ignore[var-annotated]

    # Type
    type = models.CharField(max_length=20, choices=ClassType.choices, default=ClassType.Room)

    # Current Lesson
    last_lesson = models.ForeignKey("schedule.Lesson", related_name="classes", on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ["program__name", "type", "name"]

    def __str__(self) -> str:
        return f"{self.type} {self.name} for program {self.program}"

    # Set a queue to all students in the group
    @property
    def queue(self) -> None:
        return

    @queue.setter
    def queue(self, queue: Queue) -> None:
        CourseUser.objects.filter(classes=self).update(queue=queue, valid=False)

    # Set a Lesson to all students in the group, preserving the current lesson
    @property
    def lesson(self) -> Lesson | None:
        return self.last_lesson

    @lesson.setter
    def lesson(self, lesson: Lesson | None) -> None:
        if lesson:
            lesson.assign(self)
        Class.objects.filter(id=self.id).update(last_lesson=lesson)


class Seating(ExportModelOperationsMixin("seating"), models.Model):  # type: ignore[misc]
    """
    Position of student seat in class
    """

    hostname = models.CharField(null=True, default=None, max_length=255, unique=True, db_index=True)  # noqa: DJ001  # see #1969
    hanich = models.ForeignKey(CourseUser, on_delete=models.CASCADE, null=True)
    classroom = models.ForeignKey(Class, on_delete=models.CASCADE)
    x = models.IntegerField(default=0)
    y = models.IntegerField(default=0)

    def __str__(self) -> str:
        return f"Student {self.hanich} sits at ({self.x}, {self.y}) in class {self.classroom.name}"


class UserHistory(ExportModelOperationsMixin("userhistory"), models.Model):  # type: ignore[misc]
    user = models.ForeignKey("management.CourseUser", on_delete=models.CASCADE, related_name="+")
    time = models.DateTimeField(auto_now=True)
    status = models.CharField(max_length=20, choices=Status.choices)

    assignment = models.ForeignKey("assignments.Assignment", null=True, on_delete=models.CASCADE, related_name="+")
    queue = models.ForeignKey("queues.Queue", null=True, on_delete=models.CASCADE, related_name="+")
    user_queue = models.ForeignKey("queues.Queue", null=True, on_delete=models.CASCADE, related_name="+")

    @staticmethod
    def create_history(user: CourseUser) -> UserHistory:
        return UserHistory(
            user=user,
            status=user.status,
            assignment=user.current_assignment,
            queue=user.queue,
            user_queue=user.user_queue,
        )

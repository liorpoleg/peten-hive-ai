from __future__ import annotations

from django.db import models, transaction
from django.db.models import Count, Q
from django.db.models.expressions import RawSQL
from django.db.models.functions import Lower
from django_prometheus.models import ExportModelOperationsMixin

from core.api.fields import ColorField
from core.api.models import TruncateManager, UUIDModel
from core.course.models import Module, Subject
from core.management.models import Class, ClassType, CourseUser
from core.queues.models import Queue

# Class key should be list of lists of class ids, for each rule in the nesting.
ClassKey = tuple[tuple[int, ...], ...]


class Lesson(ExportModelOperationsMixin("lesson"), UUIDModel):  # type: ignore[misc]
    name = models.CharField(max_length=100, db_index=True)
    description = models.TextField(blank=True, default="")

    # we denormalize the subject to enforce that it is unique with lesson name
    # unique constraints don't work cross table, and if it's not unique this will cause auto-schedule
    # to potentially assign the wrong queue, so we want to make sure it does not happen
    subject = models.ForeignKey(Subject, related_name="lessons", on_delete=models.CASCADE)
    module = models.ForeignKey(Module, related_name="lessons", on_delete=models.CASCADE)
    # Prevent multiple signals on deletion
    is_deleting = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("name"), "subject", name="unique_lessons"),
        ]

    def __str__(self) -> str:
        return f"Lesson: {self.subject.name} - {self.name}"

    def _flatten_rules(self) -> dict[ClassKey, Queue | None]:
        flattened_rules: dict[ClassKey, Queue | None] = {}

        def add_rule_to_map(rule: LessonRule, student_group_ids: ClassKey) -> None:
            # Add the current rule
            flattened_rules[student_group_ids] = rule.queue

            # Recursively add child rules
            for child_rule in rule.child_rules.all():
                add_rule_to_map(child_rule, student_group_ids + child_rule.student_group_ids)

        # Iterate over top-level rules
        for rule in self.rules.filter(parent_rule__isnull=True):
            add_rule_to_map(rule, rule.student_group_ids)

        return {
            tuple(group for group in student_group_ids if group): queue
            for student_group_ids, queue in flattened_rules.items()
        }

    def assign(self, classroom: Class) -> None:
        flattened_rules = self._flatten_rules()
        with transaction.atomic():
            # Iterate over every nesting
            for student_group_ids, queue in flattened_rules.items():
                # Get the users in the classroom
                users = CourseUser.objects.filter(classes=classroom)

                if student_group_ids:
                    for i, group_ids in enumerate(student_group_ids):
                        # Get users in relevant classes, by using "in" and then counting the number of matches.
                        # This does "or" on the classes of each nested level
                        group_filter = Q(classes__id__in=group_ids)
                        users = users.filter(group_filter).annotate(
                            **{f"group_match_{i}": Count("classes", filter=group_filter)},
                        )

                    # After adding the annotations, filter users who have matches for all group conditions
                    # This does "and" on all the nested levels
                    users = users.filter(
                        **{f"group_match_{i}__gt": 0 for i in range(len(student_group_ids))},
                    ).distinct()

                users.update(queue=queue, valid=False)


class LessonRule(ExportModelOperationsMixin("lessonrule"), UUIDModel):  # type: ignore[misc]
    lesson = models.ForeignKey(Lesson, related_name="rules", on_delete=models.CASCADE)
    parent_rule = models.ForeignKey(
        "schedule.LessonRule",
        related_name="child_rules",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )
    student_groups = models.ManyToManyField(Class, blank=True, related_name="lessons")
    queue = models.ForeignKey(Queue, null=True, blank=True, on_delete=models.SET_NULL)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    @property
    def student_group_ids(self) -> ClassKey:
        return (tuple(group.id for group in self.student_groups.all()),)


class EventCategory(ExportModelOperationsMixin("eventcategory"), UUIDModel):  # type: ignore[misc]
    name = models.CharField(max_length=100, unique=True)
    color = ColorField(blank=False)
    students_see_subject = models.BooleanField(default=False)
    visible_to_students = models.BooleanField(default=True)
    has_lesson = models.BooleanField(default=False)
    hide_details_in_review = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(students_see_subject=True, has_lesson=False),
                name="students_see_subject_requires_has_lesson",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class EventTag(ExportModelOperationsMixin("eventtag"), UUIDModel):  # type: ignore[misc]
    name = models.CharField(max_length=100, unique=True)
    color = ColorField(blank=False)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Event(ExportModelOperationsMixin("event"), UUIDModel):  # type: ignore[misc]
    start = models.DateTimeField()
    end = models.DateTimeField()

    attendees = models.ManyToManyField(Class, related_name="events", through="EventAttendee")  # type: ignore[var-annotated]
    instructors = models.ManyToManyField(
        CourseUser, related_name="instructor_events", through="EventInstructor", blank=True
    )  # type: ignore[var-annotated]
    tags = models.ManyToManyField(EventTag, related_name="events", through="EventTagging", blank=True)  # type: ignore[var-annotated]

    title = models.CharField(max_length=100, blank=True, default="")
    category = models.ForeignKey(EventCategory, null=True, blank=True, on_delete=models.SET_NULL)
    room = models.ForeignKey(
        Class,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        limit_choices_to={"type": ClassType.Room},
        related_name="room_events",
    )

    lesson = models.ForeignKey(Lesson, null=True, blank=True, on_delete=models.CASCADE)

    # we denormalize the subject because PowerSync does not support left joins, and we don't want students seeing the full path
    # so it's either this or showing them the lesson and module id for all lessons we show the subject for, which we don't want
    subject = models.ForeignKey(Subject, null=True, blank=True, on_delete=models.SET_NULL, related_name="events")

    # Generated column: local date of start time for PowerSync day-only filtering.
    # Uses the immutable hive_local_date() function defined in migrations.
    start_local_date = models.GeneratedField(
        expression=RawSQL("hive_local_date(start)", []),
        output_field=models.CharField(max_length=10),
        db_persist=True,
    )

    ics_uid = models.CharField(max_length=255, blank=True, default="", db_index=True)
    ics_recurrence_id = models.DateTimeField(null=True, blank=True)

    hidden_from_students = models.BooleanField(default=False)
    locked = models.BooleanField(default=False)
    description = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["ics_uid", "ics_recurrence_id"],
                name="unique_ics_event",
                condition=~models.Q(ics_uid=""),
                nulls_distinct=False,
            ),
        ]

    objects = TruncateManager()


class EventAttendee(ExportModelOperationsMixin("eventattendee"), UUIDModel):  # type: ignore[misc]
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    attendee_class = models.ForeignKey(Class, on_delete=models.CASCADE)

    class Meta:
        unique_together = [("event", "attendee_class")]


class EventInstructor(ExportModelOperationsMixin("eventinstructor"), UUIDModel):  # type: ignore[misc]
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    instructor = models.ForeignKey(CourseUser, on_delete=models.CASCADE)

    class Meta:
        unique_together = [("event", "instructor")]


class EventTagging(ExportModelOperationsMixin("eventtagging"), UUIDModel):  # type: ignore[misc]
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    tag = models.ForeignKey(EventTag, on_delete=models.CASCADE)

    class Meta:
        unique_together = [("event", "tag")]

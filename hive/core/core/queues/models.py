from __future__ import annotations

import logging
import time
from functools import reduce
from typing import Any

from django.contrib.postgres.fields import ArrayField
from django.core.exceptions import FieldError
from django.db import IntegrityError, models, transaction
from django.db.models import (
    Case,
    Deferrable,
    F,
    IntegerField,
    Min,
    Q,
    QuerySet,
    When,
    Window,
)
from django.db.models.signals import post_save
from django_prometheus.models import ExportModelOperationsMixin
from rest_framework.exceptions import ValidationError

from core.api.models import ArrayAppend
from core.assignments.models import Assignment, AssignmentStatus
from core.course.models import CourseSyncStatus, Exercise, Module
from core.management.models import Clearance, CourseUser
from core.metrics import (
    CLOSURE_UPDATE_DURATION,
    CLOSURE_UPDATE_ITEMS,
    QUEUE_ASSIGNMENT_DURATION,
    QUEUE_ASSIGNMENT_ITEMS,
)

logger = logging.getLogger(__name__)


class QueueRule(models.IntegerChoices):
    Choose = AssignmentStatus.New, "Choose"  # Let the student choose between this one and the next
    WaitForSubmitted = AssignmentStatus.Submitted, "Wait For Submitted"  # Continue immediately on submit
    WaitForAutoChecks = AssignmentStatus.AutoChecked, "Wait For AutoChecks"  # Continue after autochecks ran
    WaitForDone = AssignmentStatus.Done, "Wait For Done"  # Only continue to next exercise when last one is Done


class Queue(ExportModelOperationsMixin("queue"), models.Model):  # type: ignore[misc]
    """
    Stores a Queue
    """

    # Name of the queue
    name = models.CharField(max_length=100)

    # Optional description of the queue
    description = models.CharField(max_length=150, default="", blank=True)

    # Under what object does this queue live?
    module = models.ForeignKey(Module, related_name="queues", null=True, on_delete=models.CASCADE)
    user = models.ForeignKey("management.CourseUser", related_name="queues", null=True, on_delete=models.CASCADE)

    # Prevent multiple signals on deletion
    is_deleting = models.BooleanField(default=False)

    # Related objects that need to be updated on save and delete
    current_students: list[int] = []
    queue_modules: list[int] = []
    lesson_modules: list[int] = []

    class Meta:
        constraints = [
            models.UniqueConstraint("name", "module_id", "user_id", name="name_unique"),
            models.CheckConstraint(
                condition=(Q(module__isnull=False, user__isnull=True) | Q(module__isnull=True, user__isnull=False)),
                name="for_one_item",
            ),
        ]

    def __str__(self) -> str:
        return f"Queue: {self.module if self.module else self.user} - {self.name}"

    def store_related_objects(self) -> None:
        """
        Store related objects that need to be updated on save and delete.
        """
        self.current_students = list(
            CourseUser.objects.filter(
                Q(
                    Q(user_queue__descendants__nested_queue=self)
                    | Q(queue__descendants__nested_queue=self)
                    | Q(override_queue__descendants__nested_queue=self),
                )
                & Q(clearance=Clearance.Hanich)
                & Q(valid=True),
            )
            .distinct()
            .values_list("id", flat=True),
        )

        self.queue_modules = list(
            Module.objects.filter(
                Q(queues=self) | Q(queues__queue_items__nested_queue=self),
                sync_status=CourseSyncStatus.Normal,
            )
            .distinct()
            .values_list("id", flat=True),
        )
        self.lesson_modules = list(
            Module.objects.filter(lessons__rules__queue=self, sync_status=CourseSyncStatus.Normal)
            .distinct()
            .values_list("id", flat=True),
        )

    # Get all exercise items from the queue and any nested queues in it
    def flat(self) -> QuerySet[QueueItem]:
        """Fetch all QueueItems either directly in a queue or in nested queues (using closures),
        ordered by their respective positions in a single query.

        Args:
            queue (Queue): The parent queue for which to fetch items.

        Returns:
            QuerySet: A QuerySet of QueueItems ordered by closure order and nested queue item order.
        """
        return (
            QueueItem.objects.filter(
                # Get all QueueItems belonging to a queue that is a descendant of this queue
                Q(queue__ancestors__queue=self)
                # We only need enabled exercise items here - we just read the nesting based on the closures!
                & Q(exercise__isnull=False)
                & Q(enabled=True),
            )
            # Add the order of the closure to the order of the item in the queue, and order by that.
            .annotate(full_order=ArrayAppend(F("queue__ancestors__order"), F("order")))
            .order_by("full_order")
        )

    # Get the current assignment
    def current_assignment(self, user: CourseUser) -> list[Assignment]:
        """
        Gets the current assignment

        Args:
            user (CourseUser): The user

        Returns:
            Assignment | None: The assignment or none if this queue is done
        """
        start = time.monotonic()

        # Build rules for the item we are looking for
        is_choose = Q(queue_rule=QueueRule.Choose)
        is_not_lecture = Q(exercise__is_lecture=False)
        no_assignment_for_user = ~Q(exercise__assignments__user=user)
        has_assignment_for_user = Q(exercise__assignments__user=user) & is_not_lecture
        should_continue = Q(continue_on_redo=False) & Q(exercise__assignments__assignment_status__lt=F("queue_rule"))
        should_continue_redo = Q(continue_on_redo=True) & Q(
            exercise__assignments__assignment_status__lt=AssignmentStatus.Redo,
        )

        # Create a window function that marks the first non-lecture and non-choose exercise
        first_exercise = Window(
            expression=Min(
                Case(
                    When(is_not_lecture & ~is_choose, then=F("full_order")),
                    default=None,
                    output_field=ArrayField(base_field=IntegerField()),
                ),
            ),
        )

        # Find the first item(s) in the queue that matches - in a single query!
        items = (
            self.flat()
            .filter(
                is_choose
                | no_assignment_for_user
                | Q(has_assignment_for_user & Q(should_continue | should_continue_redo)),
            )
            .annotate(first_exercise=first_exercise)
            .filter(Q(first_exercise__isnull=True) | Q(full_order__lte=F("first_exercise")))
            .select_related("exercise")
        )

        # Split lectures from exercises
        lectures = []
        exercises = []
        for item in items:
            if item.exercise and item.exercise.is_lecture:
                lectures.append(item.exercise)
            else:
                exercises.append(item.exercise)

        # Create lectures
        Assignment.objects.bulk_create(
            [Assignment(user=user, exercise=lecture, assignment_status=AssignmentStatus.New) for lecture in lectures],
            ignore_conflicts=True,
        )

        # Create assignments
        Assignment.objects.bulk_create(
            [
                Assignment(user=user, exercise=exercise, assignment_status=AssignmentStatus.New)
                for exercise in exercises
            ],
            ignore_conflicts=True,
        )

        created_assignments = list(Assignment.objects.filter(user=user, exercise__in=exercises))
        for assignment in created_assignments:
            post_save.send(Assignment, instance=assignment, created=True)

        QUEUE_ASSIGNMENT_DURATION.observe(time.monotonic() - start)
        QUEUE_ASSIGNMENT_ITEMS.observe(len(created_assignments))
        return created_assignments

    def make_room(self, order: int, amount: int) -> None:
        """Make room to allow adding item(s) to a queue

        Args:
            order (int): The index where the new item(s) will be added
            amount (int): The amount of items to make room for

        Raises:
            ValidationError: If the amount is less than 1
        """
        if amount < 1:
            raise ValidationError("Cannot make room for less than 1 item")
        # Fetch all items at and after index.
        next_items = self.queue_items.filter(order__gte=order)
        # Move the next items by requested amount
        next_items.update(order=F("order") + amount)
        # Update closures
        QueueClosure.update_closures(next_items, self)


class QueueItem(ExportModelOperationsMixin("queueitem"), models.Model):  # type: ignore[misc]
    # What queue is this item in?
    queue = models.ForeignKey(
        Queue,
        related_name="queue_items",
        null=False,
        blank=False,
        on_delete=models.CASCADE,
    )

    # What index is this item in the queue?
    order = models.IntegerField()

    # A queue is either for an exercise...
    exercise = models.ForeignKey(
        Exercise,
        related_name="used_in_queues",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
    )

    # ...Or for another queue
    nested_queue = models.ForeignKey(
        Queue,
        related_name="used_in_queues",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
    )

    # Is this item enabled?
    enabled = models.BooleanField()

    # How are exercises open in this queue?
    queue_rule = models.IntegerField(choices=QueueRule.choices)

    # Should we skip to this item on Redo
    continue_on_redo = models.BooleanField(default=False)

    class Meta:
        constraints = [
            # A queue item must be either another queue or an exercise, not both nor neither
            models.CheckConstraint(
                name="has_item",
                condition=(
                    Q(nested_queue__isnull=True, exercise__isnull=False)
                    | Q(nested_queue__isnull=False, exercise__isnull=True)
                ),
            ),
            models.UniqueConstraint(
                name="unique_order_per_queue",
                fields=["queue", "order"],
                deferrable=Deferrable.DEFERRED,
            ),
        ]
        ordering = ["order"]

    def __str__(self) -> str:
        return f"{self.queue}: {self.nested_queue if self.nested_queue else self.exercise} ({self.order}{' - disabled' if not self.enabled else ''})"

    def save(self, *args: Any, **kwargs: Any) -> None:
        # Save must be atomic, as we need to roll it back if closures fail to create
        with transaction.atomic():
            super().save(*args, **kwargs)
            QueueClosure.update_closures([self], self.queue)

        post_save.send(Queue, instance=self.queue)

    @transaction.atomic
    def expand(self) -> QueueItem:
        """
        Replaces a nested queue item with the items of the queue
        """
        if not self.nested_queue:
            raise FieldError("Expand called on non-nested item")

        # Get the items
        nested_items = self.nested_queue.queue_items.all()

        # Move the next items so we have room for the current ones.
        self.queue.make_room(self.order, len(nested_items))

        # Create the new items
        items = QueueItem.objects.bulk_create(
            [
                QueueItem(
                    order=self.order + i,
                    queue=self.queue,
                    exercise=item.exercise,
                    nested_queue=item.nested_queue,
                    queue_rule=item.queue_rule,
                    enabled=item.enabled,
                )
                # starting at 1 higher since post-delete signal will reduce all order by 1
                for i, item in enumerate(nested_items, 1)
            ],
        )
        if len(items) == 0:
            raise ValidationError("Cannot expand empty queue")

        post_save.send(Queue, instance=self.queue)

        # Finally, delete the current item if it existed
        if self.id:
            self.delete()

        QueueClosure.update_closures(items, self.queue)

        return items[0]


class QueueClosure(ExportModelOperationsMixin("queueclosure"), models.Model):  # type: ignore[misc]
    """
    Closures store a mapping of all of a queue's nested queues.
    Fetching of exercises is done by fetching all a queue's closure queues, and fetching their items.
    Accordingly, there is always a self-closure of a queue in itself.
    Closures preserve the nested order of the queue as a list of its order in each descendant
    So if Queue A in in B at index 5, and B is in C at index 3, we will have the following closures:
    Nested Queue (is in) Queue at Order
               A    ->   A        []
               A    ->   B        [5]
               A    ->   C        [3,5]
               B    ->   B        []
               B    ->   C        [3]
               C    ->   C        []
    Note that closures are not created for exercise.
    See the flat() function in Queue to see how exercises are fetched.
    """

    queue = models.ForeignKey(Queue, related_name="descendants", on_delete=models.CASCADE)
    path = ArrayField(models.IntegerField())
    nested_queue = models.ForeignKey(Queue, related_name="ancestors", on_delete=models.CASCADE)
    order = ArrayField(models.IntegerField())

    class Meta:
        constraints = [
            # There cannot be more that a single queueitem -> queue mapping
            models.UniqueConstraint("queue", "path", name="one_closure_per_instance"),
            # A queue must never contain itself (except for the queue's self-closure, used to fetch its direct descendants,
            # that accordingly has no QueueItem)
            models.CheckConstraint(condition=~(Q(queue_id=F("nested_queue_id")) & ~Q(path__len=0)), name="no_loops"),
            # A closure must have a queueitem, except for a queue's self-closure.
            models.CheckConstraint(
                condition=~(~Q(queue_id=F("nested_queue_id")) & Q(path__len=0)),
                name="queue_item_required",
            ),
        ]
        ordering = ["order"]

    def __str__(self) -> str:
        return f"{self.nested_queue} -> {self.queue} ({self.order})"

    @staticmethod
    def update_closures(items: list[QueueItem] | QuerySet[QueueItem], parent_queue: Queue) -> None:
        """This function keeps the closure table up to date after queue items are changed,
        especially if they are re-ordered.

        Args:
            items (list[QueueItem]): The queue items that were moved
            parent_queue (Queue): The queue they belong to
        """
        start = time.monotonic()

        # We should only ever receive items from the same queue...
        if not all(item.queue == parent_queue for item in items):
            raise ValueError("When updating closures, all items must belong to the parent queue.")

        # Delete all existing child closures for this queue, ensuring a clean slate,
        # without disabled items, nested queues changed to exercises, etc.
        if items:
            QueueClosure.objects.filter(
                reduce(lambda x, y: x | y, [Q(path__contains=[item.id]) for item in items]),
            ).delete()

        # Filter only enabled items with a nested queue,
        # as we don't need closures for disabled items or exercise items.
        enabled_nested_queue_items = [item for item in items if item.enabled and item.nested_queue is not None]

        # Fetch all closures that contain our parent queue
        # We make sure to directly exclude the direct parent ancestor,
        # because we create it manually bellow to handle creation of new items.
        current_ancestor_closures = QueueClosure.objects.filter(Q(nested_queue=parent_queue) & ~Q(queue=parent_queue))

        # Fetch all child closures based on new nested queues, using a set to avoid duplicates
        nested_queues = {item.nested_queue for item in enabled_nested_queue_items}
        # To find places which are indirect, we fetch places where the link is through one of the nested queues
        current_child_closures = QueueClosure.objects.filter(Q(queue__in=nested_queues) & ~Q(queue=F("nested_queue")))

        # For each nesting of this queue and each closure, create a closure for this item.
        new_closures = []
        for item in enabled_nested_queue_items:
            # Make a closure for all our ancestors
            item_closures = [
                QueueClosure(
                    queue=current_ancestor_closure.queue,
                    path=[*current_ancestor_closure.path, item.id],
                    # If queue C is in queue B at place 5, and B is in A at place 2,
                    # we expect the order to say [2, 5], and so on.
                    # This way we can easily fetch exercises.
                    order=[*current_ancestor_closure.order, item.order],
                    nested_queue=item.nested_queue,
                )
                for current_ancestor_closure in current_ancestor_closures
            ]

            # Make a closure for ourselves in our parent queue
            # We do this manually to handle creation of new items
            item_closures += [
                QueueClosure(
                    queue=parent_queue,
                    path=[item.id],
                    order=[item.order],
                    nested_queue=item.nested_queue,
                ),
            ]

            # For every one of our ancestor closures, copy all of our child closures.
            item_closures += [
                QueueClosure(
                    queue=ancestor_closure.queue,
                    path=ancestor_closure.path + current_child_closure.path,
                    order=ancestor_closure.order + current_child_closure.order,
                    nested_queue=current_child_closure.nested_queue,
                )
                for ancestor_closure in item_closures
                for current_child_closure in current_child_closures
                # We fetched child_closures for all queue items to minimize queries,
                # filter out only the ones where the ancestor is this queue_item's nested queue
                if current_child_closure.queue == item.nested_queue
            ]
            # Add them
            new_closures += item_closures

        try:
            # Update or create the closures, in a single query!
            # We only need to make sure that a mapping exists between all ancestor queues
            # and all nested queue items, and that the order is up to date - as well as keep the nested queue in sync to prevent loops.
            QueueClosure.objects.bulk_create(
                new_closures,
                update_conflicts=True,
                update_fields=["order", "nested_queue"],
                unique_fields=["queue", "path"],
            )
        except IntegrityError:
            raise ValidationError("Adding this item causes a loop!") from None
        finally:
            CLOSURE_UPDATE_DURATION.observe(time.monotonic() - start)
            CLOSURE_UPDATE_ITEMS.observe(len(new_closures))

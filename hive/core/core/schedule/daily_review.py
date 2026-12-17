from collections import OrderedDict
from datetime import datetime, timedelta

from django.conf import settings
from django.db import IntegrityError
from django.db.models import F, Q, QuerySet
from django.db.models.signals import post_save
from rest_framework.exceptions import ValidationError

from core.course.models import Exercise, ExercisePatbasRule, ExercisePreviewTypes, Module, Subject
from core.fields.models import FormField
from core.management.models import Class
from core.queues.models import Queue, QueueItem, QueueRule
from core.schedule.models import Event, Lesson, LessonRule


class DailyReviewCreator:
    def __init__(self, date: datetime, *, show_lesson_names: bool) -> None:
        """Get base data"""
        self._date = date.replace(hour=0, minute=0, second=0, microsecond=0)
        self._show_lesson_names = show_lesson_names
        self._get_subject()
        self._get_template_and_base_fields()

    def create(self) -> Module:
        """Creates the daily review for the day, for every class marked as daily review,
        based on the configured template and base exercises.
        """
        self.create_daily_review_models()
        self._create_reviews()
        return self._module

    def _get_subject(self) -> None:
        """Find the daily review subject, based on configuration

        Raises:
            ValidationError: If the subject is not found
        """
        try:
            self._subject = Subject.objects.get(name=settings.HIVE_DAILY_REVIEW_SUBJECT_NAME)
        except Subject.DoesNotExist:
            raise ValidationError("Daily Review Subject not found, please create it") from None

    def _get_template_and_base_fields(self) -> None:
        """Gets the template & base fields

        Raises:
            ValidationError: If one of the exercises which hosts the fields was not found
        """
        # Template fields - for every event, we will create a field for each matching field in the template
        try:
            template = Exercise.objects.get(
                parent_module__parent_subject=self._subject,
                parent_module__order=settings.HIVE_DAILY_REVIEW_MODULE_ORDER,
                parent_module__name=settings.HIVE_DAILY_REVIEW_MODULE_NAME,
                order=settings.HIVE_DAILY_REVIEW_TEMPLATE_EXERCISE_ORDER,
                name=settings.HIVE_DAILY_REVIEW_TEMPLATE_EXERCISE_NAME,
            )
        except Exercise.DoesNotExist:
            raise ValidationError("Daily Review Template Exercise not found, please create it") from None
        self._template_fields = template.form_fields.all()

        # Base fields - will be added to the end of every review
        try:
            base = Exercise.objects.get(
                parent_module__parent_subject=self._subject,
                parent_module__order=settings.HIVE_DAILY_REVIEW_MODULE_ORDER,
                parent_module__name=settings.HIVE_DAILY_REVIEW_MODULE_NAME,
                order=settings.HIVE_DAILY_REVIEW_BASE_EXERCISE_ORDER,
                name=settings.HIVE_DAILY_REVIEW_BASE_EXERCISE_NAME,
            )
        except Exercise.DoesNotExist:
            raise ValidationError("Daily Review Base Exercise not found, please create it") from None
        self._base_fields: QuerySet[FormField, FormField] = base.form_fields.all()

    def create_daily_review_models(self) -> None:
        """Create a module, queue, lesson, lesson rules and everything needed for the daily review module

        Raises:
            ValidationError: If the exercise already exists
        """

        # Get or create using bulk_create to avoid the signals sent with a normal create.
        module_kwargs = {"parent_subject": self._subject, "order": "01", "name": "Daily Review"}
        try:
            self._module = Module.objects.get(**module_kwargs)
        except Module.DoesNotExist:
            self._module = Module.objects.bulk_create([Module(**module_kwargs)])[0]
            post_save.send(Module, instance=self._module, created=True, now=True)
            self._module.refresh_from_db()

        self._queue, _ = Queue.objects.get_or_create(name="Queue", module=self._module)

        # Using get or create in case the module folder already existed, had lessons - without the default one.
        self._lesson, _ = Lesson.objects.get_or_create(
            module=self._module,
            name=self._module.name,
            subject=self._module.parent_subject,
        )

        self._lesson_rule = LessonRule.objects.get_or_create(lesson=self._lesson, queue=self._queue)

        daily_review_date = self._date.strftime("%Y.%m.%d")
        try:
            self._exercise = Exercise.objects.bulk_create(
                [
                    Exercise(
                        order=daily_review_date,
                        name=f"Daily Review {daily_review_date}",
                        parent_module=self._module,
                        download=False,
                        patbas=ExercisePatbasRule.Never,
                        preview=ExercisePreviewTypes.Disabled,
                    ),
                ],
            )[0]
        except IntegrityError:
            raise ValidationError(f"Daily Review for {daily_review_date} already exists") from None

        # Trigger this manually, not in a task as usual, to prevent races and remove the default form fields.
        post_save.send(Exercise, instance=self._exercise, created=True, now=True)
        self._exercise.refresh_from_db()
        FormField.objects.filter(exercise=self._exercise).all().delete()

        # Create queue & queue item
        lowest_queue_item = QueueItem.objects.filter(queue=self._queue).order_by("order").first()
        self._queue_item = QueueItem.objects.create(
            queue=self._queue,
            exercise=self._exercise,
            order=lowest_queue_item.order - 1 if lowest_queue_item else 0,
            queue_rule=QueueRule.WaitForSubmitted,
            enabled=True,
        )

        # increase order of all items by one if this wasn't the first item - since `-1` is the new order we created
        if lowest_queue_item is not None:
            QueueItem.objects.filter(queue=self._queue).update(order=F("order") + 1)

    def _create_reviews(self) -> None:
        """Create the daily reviews for all classes"""

        events_fields: dict[str, tuple[list[FormField], set[Class]]] = OrderedDict()

        # Create field for every event.
        field_order = 0
        for event in (
            Event.objects.filter(
                Q(
                    start__gte=self._date,
                    start__lte=self._date + timedelta(days=1),
                )
                & Q(Q(lesson__isnull=True) | ~Q(lesson__subject__name=settings.HIVE_DAILY_REVIEW_SUBJECT_NAME)),
            )
            .prefetch_related("attendees")
            .order_by("start")
        ):
            # Event category determines the form field, fallback to title if undefined.
            category_name = event.category.name if event.category else event.title
            matching_fields: list[FormField] = [field for field in self._template_fields if field.name == category_name]
            if not matching_fields:
                continue

            event_attendees = event.attendees.all()

            # Store unique event attendees under event name, reuse form fields if name matches
            event_name = self._build_event_name(event)
            if event_name not in events_fields:
                events_fields[event_name] = ([], set(event_attendees))
                for field in matching_fields:
                    copied_field = field.copy(event_name, self._exercise, field_order)
                    field_order += 1
                    events_fields[event_name][0].append(copied_field)
            else:
                # Update attendees for events with the same name to avoid duplicate field for the same event.
                # Handle empty attendees (the field show be shown to everyone).
                _, existing_event_attendees = events_fields[event_name]
                if existing_event_attendees and event_attendees.exists():
                    existing_event_attendees.update(event_attendees)
                elif existing_event_attendees and not event_attendees.exists():
                    existing_event_attendees.clear()

        fields_attendees = [(field, attendees) for fields, attendees in events_fields.values() for field in fields]
        # Append any base fields needed for every review.
        for field in self._base_fields:
            fields_attendees.append((field.copy(None, self._exercise, field_order), set(field.groups.all())))
            field_order += 1

        self._save_fields(fields_attendees)

    def _build_event_name(self, event: Event) -> str:
        """Build display name for a daily review event, based on category, subject, and lesson."""
        name = event.category.name if event.category else ""

        # If the category hides details in review and students can't see the subject anyway, just return the category name.
        if event.category and event.category.hide_details_in_review and not event.category.students_see_subject:
            return name

        if event.lesson:
            name += f" - {event.lesson.subject.symbol}"

        if self._show_lesson_names or (event.category and event.category.students_see_subject):
            if event.lesson:
                return f"{name} - {event.lesson.name}"
            if event.title:
                return f"{name} - {event.title}"

        return name

    def _save_fields(self, fields_attendees: list[tuple[FormField, set[Class]]]) -> None:
        fields = []
        form_fields_groups = []
        for field, attendees in fields_attendees:
            fields.append(field)
            form_fields_groups.extend(
                [FormField.groups.through(formfield=field, **{"class": attendee}) for attendee in attendees]
            )

        FormField.objects.bulk_create(fields)
        FormField.groups.through.objects.bulk_create(form_fields_groups)
        for field in fields:
            post_save.send(sender=FormField, instance=field, created=True)

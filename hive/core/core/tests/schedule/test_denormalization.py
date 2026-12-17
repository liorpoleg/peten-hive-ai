"""Tests for denormalized field backpropagation.

Denormalizations:
- Lesson.subject should update when its module moves to a different subject
- Lesson.subject should auto-sync from module.parent_subject on save
- Event.subject should update when its lesson's subject changes
- Event.subject should update when lesson moves to a different module

Also tested:
- Event.hidden_from_students cascade when category becomes invisible
"""

import pytest
from django.utils import timezone

from core.course.models import Program
from core.schedule.models import EventCategory
from core.tests.course.factories import ModuleFactory, SubjectFactory
from core.tests.schedule.factories import EventFactory, LessonFactory


@pytest.mark.django_db
class TestLessonSubjectBackpropagation:
    """Lesson.subject is denormalized from lesson.module.parent_subject."""

    def test_lesson_subject_matches_module_subject_on_create(self, program: Program) -> None:
        subject = SubjectFactory.create(parent_program=program)
        module = ModuleFactory.create(parent_subject=subject)
        lesson = LessonFactory.create(module=module, subject=module.parent_subject, name="Test")
        assert lesson.subject == module.parent_subject

    def test_lesson_subject_auto_syncs_from_module_on_save(self, program: Program) -> None:
        """pre_save signal ensures lesson.subject always matches module.parent_subject."""
        subject = SubjectFactory.create(parent_program=program)
        module = ModuleFactory.create(parent_subject=subject)
        wrong_subject = SubjectFactory.create(parent_program=program)
        # Intentionally set wrong subject
        lesson = LessonFactory.create(module=module, subject=wrong_subject, name="Test")
        lesson.refresh_from_db()
        assert lesson.subject == module.parent_subject

    def test_lesson_subject_updates_when_module_moves_to_different_subject(self, program: Program) -> None:
        subject = SubjectFactory.create(parent_program=program)
        module = ModuleFactory.create(parent_subject=subject)
        lesson = LessonFactory.create(module=module, subject=module.parent_subject, name="Test")

        new_subject = SubjectFactory.create(parent_program=program)
        module.parent_subject = new_subject
        module.save()

        lesson.refresh_from_db()
        assert lesson.subject == new_subject

    def test_lesson_subject_updates_when_lesson_moves_to_different_module(self, program: Program) -> None:
        """When a lesson is moved to a different module, its subject should follow."""
        subject_a = SubjectFactory.create(parent_program=program)
        subject_b = SubjectFactory.create(parent_program=program)
        module_a = ModuleFactory.create(parent_subject=subject_a)
        module_b = ModuleFactory.create(parent_subject=subject_b)
        lesson = LessonFactory.create(module=module_a, subject=module_a.parent_subject, name="Test")
        assert lesson.subject == module_a.parent_subject

        lesson.module = module_b
        lesson.save()

        lesson.refresh_from_db()
        assert lesson.subject == module_b.parent_subject


@pytest.mark.django_db
class TestEventSubjectBackpropagation:
    """Event.subject is denormalized from event.lesson.subject."""

    def test_event_subject_set_on_create(self, program: Program) -> None:
        subject = SubjectFactory.create(parent_program=program)
        module = ModuleFactory.create(parent_subject=subject)
        lesson = LessonFactory.create(module=module, subject=module.parent_subject, name="Test")
        event = EventFactory.create(
            start=timezone.now(),
            end=timezone.now(),
            title="Test Event",
            lesson=lesson,
            subject=lesson.subject,
        )
        assert event.subject == lesson.subject

    def test_event_subject_updates_when_module_moves_subject(self, program: Program) -> None:
        """Full chain: module.parent_subject changes -> lesson.subject updates -> event.subject updates."""
        subject = SubjectFactory.create(parent_program=program)
        module = ModuleFactory.create(parent_subject=subject)
        lesson = LessonFactory.create(module=module, subject=module.parent_subject, name="Test")
        event = EventFactory.create(
            start=timezone.now(),
            end=timezone.now(),
            title="Test Event",
            lesson=lesson,
            subject=lesson.subject,
        )

        new_subject = SubjectFactory.create(parent_program=program)
        module.parent_subject = new_subject
        module.save()

        event.refresh_from_db()
        assert event.subject_id == new_subject.id

    def test_event_subject_updates_when_lesson_moves_to_different_module(self, program: Program) -> None:
        """When a lesson moves to a different module, events' subject should follow."""
        subject_a = SubjectFactory.create(parent_program=program)
        subject_b = SubjectFactory.create(parent_program=program)
        module_a = ModuleFactory.create(parent_subject=subject_a)
        module_b = ModuleFactory.create(parent_subject=subject_b)
        lesson = LessonFactory.create(module=module_a, subject=module_a.parent_subject, name="Test")
        event = EventFactory.create(
            start=timezone.now(),
            end=timezone.now(),
            title="Test Event",
            lesson=lesson,
            subject=lesson.subject,
        )

        lesson.module = module_b
        lesson.save()

        event.refresh_from_db()
        assert event.subject_id == module_b.parent_subject_id

    def test_multiple_events_update_when_lesson_subject_changes(self, program: Program) -> None:
        """All events for a lesson should update when the lesson's subject changes."""
        subject = SubjectFactory.create(parent_program=program)
        module = ModuleFactory.create(parent_subject=subject)
        lesson = LessonFactory.create(module=module, subject=module.parent_subject, name="Test")
        events = [
            EventFactory.create(
                start=timezone.now(),
                end=timezone.now(),
                title=f"Event {i}",
                lesson=lesson,
                subject=lesson.subject,
            )
            for i in range(3)
        ]

        new_subject = SubjectFactory.create(parent_program=program)
        module.parent_subject = new_subject
        module.save()

        for event in events:
            event.refresh_from_db()
            assert event.subject_id == new_subject.id


@pytest.mark.django_db
class TestEventSyncSubjectFromLesson:
    """pre_save signal on Event denormalizes subject from lesson."""

    def test_event_subject_auto_set_from_lesson_on_create(self, program: Program) -> None:
        subject = SubjectFactory.create(parent_program=program, symbol="Py", color="#aabbcc")
        module = ModuleFactory.create(parent_subject=subject)
        lesson = LessonFactory.create(module=module, subject=module.parent_subject, name="Test")
        event = EventFactory.create(
            start=timezone.now(),
            end=timezone.now(),
            title="Test Event",
            lesson=lesson,
        )
        assert event.subject == subject

    def test_event_subject_updates_when_lesson_changed(self, program: Program) -> None:
        subject_a = SubjectFactory.create(parent_program=program, symbol="A", color="#111111")
        subject_b = SubjectFactory.create(parent_program=program, symbol="B", color="#222222")
        module_a = ModuleFactory.create(parent_subject=subject_a)
        module_b = ModuleFactory.create(parent_subject=subject_b)
        lesson_a = LessonFactory.create(module=module_a, subject=module_a.parent_subject, name="LA")
        lesson_b = LessonFactory.create(module=module_b, subject=module_b.parent_subject, name="LB")
        event = EventFactory.create(
            start=timezone.now(),
            end=timezone.now(),
            title="Test Event",
            lesson=lesson_a,
        )

        event.lesson = lesson_b
        event.save()
        event.refresh_from_db()

        assert event.subject == subject_b

    def test_event_subject_cleared_when_lesson_removed(self, program: Program) -> None:
        subject = SubjectFactory.create(parent_program=program, symbol="Py", color="#aabbcc")
        module = ModuleFactory.create(parent_subject=subject)
        lesson = LessonFactory.create(module=module, subject=module.parent_subject, name="Test")
        event = EventFactory.create(
            start=timezone.now(),
            end=timezone.now(),
            title="Test Event",
            lesson=lesson,
        )
        assert event.subject == subject

        event.lesson = None
        event.save()
        event.refresh_from_db()

        assert event.subject is None


@pytest.mark.django_db
class TestCategoryVisibilityCascade:
    """When a category becomes invisible, all its events should be marked hidden_from_students."""

    def test_events_hidden_when_category_becomes_invisible(self) -> None:
        category = EventCategory.objects.create(name="Cat", color="#ff0000", visible_to_students=True)
        events = [
            EventFactory.create(
                start=timezone.now(),
                end=timezone.now(),
                title=f"E{i}",
                category=category,
                hidden_from_students=False,
            )
            for i in range(3)
        ]

        category.visible_to_students = False
        category.save()

        for event in events:
            event.refresh_from_db()
            assert event.hidden_from_students is True

    def test_already_hidden_events_stay_hidden(self) -> None:
        category = EventCategory.objects.create(name="Cat", color="#ff0000", visible_to_students=True)
        event = EventFactory.create(
            start=timezone.now(),
            end=timezone.now(),
            title="E",
            category=category,
            hidden_from_students=True,
        )

        category.visible_to_students = False
        category.save()

        event.refresh_from_db()
        assert event.hidden_from_students is True

    def test_events_not_unhidden_when_category_becomes_visible(self) -> None:
        """Making a category visible should NOT auto-unhide events."""
        category = EventCategory.objects.create(name="Cat", color="#ff0000", visible_to_students=False)
        event = EventFactory.create(
            start=timezone.now(),
            end=timezone.now(),
            title="E",
            category=category,
            hidden_from_students=True,
        )

        category.visible_to_students = True
        category.save()

        event.refresh_from_db()
        assert event.hidden_from_students is True

    def test_other_category_events_not_affected(self) -> None:
        cat_a = EventCategory.objects.create(name="A", color="#ff0000", visible_to_students=True)
        cat_b = EventCategory.objects.create(name="B", color="#00ff00", visible_to_students=True)
        event_a = EventFactory.create(
            start=timezone.now(), end=timezone.now(), title="EA", category=cat_a, hidden_from_students=False
        )
        event_b = EventFactory.create(
            start=timezone.now(), end=timezone.now(), title="EB", category=cat_b, hidden_from_students=False
        )

        cat_a.visible_to_students = False
        cat_a.save()

        event_a.refresh_from_db()
        event_b.refresh_from_db()
        assert event_a.hidden_from_students is True
        assert event_b.hidden_from_students is False

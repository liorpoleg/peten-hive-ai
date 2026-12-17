"""Management command to seed test data for PowerSync e2e tests."""

import datetime
import zoneinfo

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.assignments.models import Assignment, AssignmentStatus
from core.course.models import Exercise, ExercisePatbasRule, ExercisePreviewTypes, Module, Program, Subject
from core.management.models import Class, ClassType, Clearance, CourseUser, Status
from core.schedule.models import Event, EventCategory, EventInstructor, EventTag, EventTagging, Lesson


class Command(BaseCommand):
    help = "Seed PowerSync e2e test data (idempotent)"

    def handle(self, *_args: object, **_options: object) -> None:
        program, student, student_class, other_class = self._seed_users_and_classes()
        categories = self._seed_categories()
        visible_event = self._seed_events(program, student_class, other_class, categories)
        self._seed_subjects_and_lesson(program, student, student_class, categories["lesson"])
        self._seed_instructors_and_tags(visible_event)
        self._finalize_program(program, student_class, other_class)

    def _seed_users_and_classes(self) -> tuple[Program, CourseUser, Class, Class]:
        checker, _ = CourseUser.objects.get_or_create(
            username="checker", defaults={"clearance": Clearance.Checker, "status": Status.Present}
        )
        program, _ = Program.objects.get_or_create(name="E2E Test Program", defaults={"checker": checker})

        # Staff user
        CourseUser.objects.update_or_create(
            username="ps_staff",
            defaults={
                "password": make_password("123"),
                "clearance": Clearance.Segel,
                "first_name": "PS Staff",
                "last_name": "Test",
                "status": Status.Present,
            },
        )

        # Admin user
        CourseUser.objects.update_or_create(
            username="ps_admin",
            defaults={
                "password": make_password("123"),
                "clearance": Clearance.Admin,
                "first_name": "PS Admin",
                "last_name": "Test",
                "is_staff": True,
                "is_superuser": True,
                "status": Status.Present,
            },
        )

        # Student user
        student, _ = CourseUser.objects.update_or_create(
            username="ps_student",
            defaults={
                "password": make_password("123"),
                "clearance": Clearance.Hanich,
                "first_name": "PS Student",
                "last_name": "Test",
                "program": program,
                "number": 999,
                "status": Status.Present,
            },
        )

        student_class, _ = Class.objects.update_or_create(
            name="PS Test Class",
            defaults={"program": program, "type": ClassType.StudentGroup},
        )
        student_class.users.add(student)

        other_class, _ = Class.objects.update_or_create(
            name="PS Other Class",
            defaults={"program": program, "type": ClassType.StudentGroup},
        )

        return program, student, student_class, other_class

    def _seed_categories(self) -> dict[str, EventCategory]:
        normal, _ = EventCategory.objects.update_or_create(
            name="PS Normal",
            defaults={"color": "#00ff00", "students_see_subject": False, "has_lesson": False},
        )
        invisible, _ = EventCategory.objects.update_or_create(
            name="PS Invisible Category",
            defaults={"color": "#0000ff", "visible_to_students": False, "has_lesson": False},
        )
        lesson, _ = EventCategory.objects.update_or_create(
            name="PS Lesson Category",
            defaults={"color": "#9900ff", "students_see_subject": True, "has_lesson": True},
        )
        return {"normal": normal, "invisible": invisible, "lesson": lesson}

    def _seed_events(
        self,
        program: Program,
        student_class: Class,
        other_class: Class,
        categories: dict[str, EventCategory],
    ) -> Event:
        now = timezone.now()
        yesterday = now - datetime.timedelta(days=1)
        normal = categories["normal"]

        # Compute today's local midnight for timezone edge case events.
        # Asia/Jerusalem is UTC+2 (winter) or UTC+3 (summer/DST).
        local_tz = zoneinfo.ZoneInfo("Asia/Jerusalem")
        today_local = timezone.localtime(now, local_tz).date()
        today_midnight_local = datetime.datetime.combine(today_local, datetime.time.min, tzinfo=local_tz)
        yesterday_midnight_local = today_midnight_local - datetime.timedelta(days=1)

        # === Today's events ===
        # Use update_or_create so timestamps are refreshed on every run.

        room, _ = Class.objects.update_or_create(
            name="PS Test Room",
            type=ClassType.Room,
            defaults={"program": program},
        )

        visible_event, _ = Event.objects.update_or_create(
            title="PS Visible Event",
            defaults={
                "start": now,
                "end": now + datetime.timedelta(hours=1),
                "category": normal,
                "room": room,
                "hidden_from_students": False,
                "description": "Visible description",
            },
        )
        visible_event.attendees.add(student_class)

        hidden_event, _ = Event.objects.update_or_create(
            title="PS Hidden Event",
            defaults={
                "start": now,
                "end": now + datetime.timedelta(hours=1),
                "category": normal,
                "hidden_from_students": True,
                "description": "Secret description",
            },
        )
        hidden_event.attendees.add(student_class)

        other_class_event, _ = Event.objects.update_or_create(
            title="PS Other Class Event",
            defaults={
                "start": now,
                "end": now + datetime.timedelta(hours=1),
                "category": normal,
                "hidden_from_students": False,
            },
        )
        other_class_event.attendees.add(other_class)

        # === Yesterday's event (for day_only filtering) ===

        yesterday_event, _ = Event.objects.update_or_create(
            title="PS Yesterday Event",
            defaults={
                "start": yesterday,
                "end": yesterday + datetime.timedelta(hours=1),
                "category": normal,
                "hidden_from_students": False,
            },
        )
        yesterday_event.attendees.add(student_class)

        # === Event with invisible category (student sees event but not category info) ===

        invisible_cat_event, _ = Event.objects.update_or_create(
            title="PS Invisible Category Event",
            defaults={
                "start": now,
                "end": now + datetime.timedelta(hours=1),
                "category": categories["invisible"],
                "hidden_from_students": False,
            },
        )
        invisible_cat_event.attendees.add(student_class)

        # === Timezone edge case events ===
        # These test that start_local_date (generated column with AT TIME ZONE)
        # correctly handles events near midnight where UTC date != local date.

        # 00:30 local today = 21:30 UTC yesterday (in summer, UTC+3)
        # With day_only=today, student SHOULD see this (it's today in local time)
        late_night_event, _ = Event.objects.update_or_create(
            title="PS Late Night Event",
            defaults={
                "start": today_midnight_local + datetime.timedelta(minutes=30),
                "end": today_midnight_local + datetime.timedelta(hours=1, minutes=30),
                "category": normal,
                "hidden_from_students": False,
            },
        )
        late_night_event.attendees.add(student_class)

        # 23:30 local yesterday = 20:30 UTC yesterday (in summer, UTC+3)
        # With day_only=today, student should NOT see this (it's yesterday in local time)
        pre_midnight_event, _ = Event.objects.update_or_create(
            title="PS Pre-Midnight Event",
            defaults={
                "start": yesterday_midnight_local + datetime.timedelta(hours=23, minutes=30),
                "end": yesterday_midnight_local + datetime.timedelta(days=1, minutes=30),
                "category": normal,
                "hidden_from_students": False,
            },
        )
        pre_midnight_event.attendees.add(student_class)

        return visible_event

    def _seed_subjects_and_lesson(
        self,
        program: Program,
        student: CourseUser,
        student_class: Class,
        lesson_category: EventCategory,
    ) -> None:
        now = timezone.now()

        assigned_subject, _ = Subject.objects.update_or_create(
            name="PS Assigned Subject",
            defaults={"symbol": "AS", "color": "#11aa22", "parent_program": program},
        )
        Subject.objects.update_or_create(
            name="PS Unassigned Subject",
            defaults={"symbol": "US", "color": "#aa1122", "parent_program": program},
        )

        assigned_module, _ = Module.objects.update_or_create(
            name="PS Assigned Module",
            defaults={"order": "1", "parent_subject": assigned_subject},
        )
        assigned_exercise, _ = Exercise.objects.update_or_create(
            name="PS Assigned Exercise",
            defaults={
                "order": "1",
                "parent_module": assigned_module,
                "patbas": ExercisePatbasRule.Never,
                "preview": ExercisePreviewTypes.Disabled,
                "download": False,
            },
        )
        Assignment.objects.get_or_create(
            user=student,
            exercise=assigned_exercise,
            defaults={"assignment_status": AssignmentStatus.New},
        )

        # Lesson event
        ps_lesson, _ = Lesson.objects.update_or_create(
            name="PS Test Lesson",
            module=assigned_module,
            defaults={"subject": assigned_subject},
        )
        lesson_event, _ = Event.objects.update_or_create(
            title="",  # Lesson events have no title
            lesson=ps_lesson,
            defaults={
                "start": now,
                "end": now + datetime.timedelta(hours=1),
                "category": lesson_category,
                "hidden_from_students": False,
            },
        )
        lesson_event.attendees.add(student_class)

    def _seed_instructors_and_tags(self, visible_event: Event) -> None:
        staff_user = CourseUser.objects.get(username="ps_staff")
        EventInstructor.objects.get_or_create(event=visible_event, instructor=staff_user)

        ps_tag, _ = EventTag.objects.update_or_create(
            name="PS Test Tag",
            defaults={"color": "#ff00ff"},
        )
        EventTagging.objects.get_or_create(event=visible_event, tag=ps_tag)

    def _finalize_program(self, program: Program, student_class: Class, other_class: Class) -> None:
        # Set initial program defaults for test predictability
        # Tests will modify these via API as needed
        program.hanich_day_only = True
        program.hanich_classes_only = True
        program.save(update_fields=["hanich_day_only", "hanich_classes_only"])

        self.stdout.write(self.style.SUCCESS("E2E test data seeded"))
        self.stdout.write(f"  Program: {program.name} (id={program.pk})")
        self.stdout.write(f"  Student class: {student_class.name} (id={student_class.pk})")
        self.stdout.write(f"  Other class: {other_class.name} (id={other_class.pk})")
        self.stdout.write(f"  hanich_day_only={program.hanich_day_only}")
        self.stdout.write(f"  hanich_classes_only={program.hanich_classes_only}")

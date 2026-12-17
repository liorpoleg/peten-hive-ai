import uuid

import django.db.models.deletion
import django.db.models.expressions
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

import core.api.fields
from core.api.migrations import convert_pks_to_uuid


def migrate_data_forward(apps, schema_editor):
    """Create default categories from old EventType, migrate type->category and location->room."""
    Event = apps.get_model("schedule", "Event")
    EventCategory = apps.get_model("schedule", "EventCategory")
    Class = apps.get_model("management", "Class")

    EventCategory.objects.get_or_create(name="פתבס", defaults={"has_lesson": True, "color": "#808080", "students_see_subject": True})
    EventCategory.objects.get_or_create(name="הרצאה", defaults={"has_lesson": True, "color": "#808080", "students_see_subject": True})
    EventCategory.objects.get_or_create(name="עע", defaults={"has_lesson": True, "color": "#808080", "students_see_subject": False})

    for type_name in Event.objects.exclude(type="").values_list("type", flat=True).distinct():
        if not type_name:
            continue
        category, _ = EventCategory.objects.get_or_create(name=type_name, defaults={"has_lesson": False})
        Event.objects.filter(type=type_name, category__isnull=True).update(category=category)

    Program = apps.get_model("course", "Program")
    default_program = Program.objects.first()
    if default_program:
        for location in Event.objects.exclude(location="").values_list("location", flat=True).distinct():
            if not location:
                continue
            room, _ = Class.objects.get_or_create(name=location, type="Room", defaults={"program": default_program})
            Event.objects.filter(location=location, room__isnull=True).update(room=room)


def migrate_data_backward(apps, schema_editor):
    """Restore type/location from category/room for reverse migration."""
    Event = apps.get_model("schedule", "Event")
    EventCategory = apps.get_model("schedule", "EventCategory")

    for event in Event.objects.filter(category__isnull=False).select_related("category"):
        Event.objects.filter(pk=event.pk).update(type=event.category.name[:256])

    for event in Event.objects.filter(room__isnull=False).select_related("room"):
        Event.objects.filter(pk=event.pk).update(location=event.room.name[:100])

    long_cats = [cat.pk for cat in EventCategory.objects.all() if len(cat.name) > 20]
    if long_cats:
        Event.objects.filter(category_id__in=long_cats).update(category=None)
        EventCategory.objects.filter(pk__in=long_cats).delete()


def set_hide_details_for_visible_categories(apps, schema_editor):
    EventCategory = apps.get_model("schedule", "EventCategory")
    EventCategory.objects.filter(students_see_subject=True).update(hide_details_in_review=False)


class Migration(migrations.Migration):

    dependencies = [
        ('course', '0034_module_segel_brief_subject_segel_brief'),
        ('management', '0036_remove_last_lesson_for_uuid_migration'),
        ('schedule', '0010_alter_event_location_alter_lesson_description'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # ==================================================================
        # Truncate events (reloaded from ICS) and drop FKs to tables whose
        # PKs are about to change, so the PK conversion can proceed.
        # ==================================================================
        migrations.RunSQL("TRUNCATE TABLE schedule_event CASCADE;", migrations.RunSQL.noop),
        migrations.RemoveField(model_name='event', name='attendees'),
        migrations.RemoveField(model_name='event', name='color'),
        migrations.RemoveField(model_name='event', name='lesson'),

        # ==================================================================
        # Convert all schedule model PKs from int to UUID.
        # Lesson/LessonRule data is preserved; Event data was truncated above.
        # ==================================================================
        *convert_pks_to_uuid(
            models_to_convert=[
                dict(app_label="schedule", model_name="lesson", table_name="schedule_lesson"),
                dict(app_label="schedule", model_name="lessonrule", table_name="schedule_lessonrule"),
                dict(app_label="schedule", model_name="eventcolor", table_name="schedule_eventcolor"),
                dict(app_label="schedule", model_name="event", table_name="schedule_event"),
            ],
            fks=[
                dict(app_label="schedule", model_name="lessonrule", table_name="schedule_lessonrule",
                     fk_name="lesson", related_app="schedule", related_model="lesson"),
                dict(app_label="schedule", model_name="lessonrule", table_name="schedule_lessonrule",
                     fk_name="parent_rule", related_app="schedule", related_model="lessonrule"),
            ],
            through_tables=[
                dict(through_table="schedule_lessonrule_student_groups", fk_column="lessonrule_id",
                     related_table="schedule_lessonrule", unique_columns=("lessonrule_id", "class_id")),
            ],
        ),

        # ==================================================================
        # Add created_at to LessonRule for deterministic ordering (UUIDs
        # are random, so ordering=["id"] no longer gives creation order).
        # ==================================================================
        migrations.AddField(
            model_name='lessonrule',
            name='created_at',
            field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AlterModelOptions(
            name='lessonrule',
            options={'ordering': ['created_at']},
        ),

        # ==================================================================
        # New model: EventTag
        # ==================================================================
        migrations.CreateModel(
            name='EventTag',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=100, unique=True)),
                ('color', core.api.fields.ColorField(max_length=7)),
            ],
            options={'ordering': ['name']},
        ),

        # ==================================================================
        # Rename EventColor -> EventCategory, add new fields
        # ==================================================================
        migrations.RenameModel(old_name='EventColor', new_name='EventCategory'),
        migrations.AlterModelOptions(name='eventcategory', options={'ordering': ['name']}),
        migrations.AlterField(model_name='eventcategory', name='name', field=models.CharField(max_length=100, unique=True)),
        migrations.AddField(model_name='eventcategory', name='students_see_subject', field=models.BooleanField(default=False)),
        migrations.AddField(model_name='eventcategory', name='visible_to_students', field=models.BooleanField(default=True)),
        migrations.AddField(model_name='eventcategory', name='has_lesson', field=models.BooleanField(default=False)),

        # ==================================================================
        # Add new Event fields; re-add lesson FK (now UUID type)
        # ==================================================================
        migrations.AddField(model_name='event', name='category', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='schedule.eventcategory')),
        migrations.AddField(model_name='event', name='room', field=models.ForeignKey(blank=True, limit_choices_to={'type': 'Room'}, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='room_events', to='management.class')),
        migrations.AddField(model_name='event', name='lesson', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, to='schedule.lesson')),
        migrations.AddField(model_name='event', name='description', field=models.TextField(blank=True, default='')),
        migrations.AddField(model_name='event', name='hidden_from_students', field=models.BooleanField(default=False)),
        migrations.AddField(model_name='event', name='locked', field=models.BooleanField(default=False)),
        migrations.AlterField(model_name='event', name='type', field=models.CharField(max_length=256, blank=True, default='')),
        migrations.AlterField(model_name='event', name='title', field=models.CharField(blank=True, default='', max_length=100)),

        # ==================================================================
        # Migrate old Event.type/location -> new category/room fields
        # ==================================================================
        migrations.RunPython(migrate_data_forward, migrate_data_backward),

        # ==================================================================
        # Drop old Event fields (color was already removed above)
        # ==================================================================
        migrations.RunSQL("SET CONSTRAINTS ALL IMMEDIATE", "SET CONSTRAINTS ALL IMMEDIATE"),
        migrations.RemoveField(model_name='event', name='location'),
        migrations.RemoveField(model_name='event', name='type'),
        migrations.AlterField(model_name='event', name='subject', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='events', to='course.subject')),

        # ==================================================================
        # New model: EventAttendee (replaces implicit M2M)
        # ==================================================================
        migrations.CreateModel(
            name='EventAttendee',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('event', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='schedule.event')),
                ('attendee_class', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='management.class')),
            ],
            options={'unique_together': {('event', 'attendee_class')}},
        ),
        migrations.AddField(model_name='event', name='attendees', field=models.ManyToManyField(related_name='events', through='schedule.EventAttendee', to='management.class')),

        # ==================================================================
        # hive_local_date() for PowerSync day-only filtering
        # ==================================================================
        migrations.RunSQL(
            sql="""
            CREATE OR REPLACE FUNCTION hive_local_date(ts timestamptz)
            RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
                SELECT to_char(ts AT TIME ZONE 'Asia/Jerusalem', 'YYYY-MM-DD')
            $$;
            """,
            reverse_sql="DROP FUNCTION IF EXISTS hive_local_date(timestamptz);",
        ),
        migrations.AddField(
            model_name='event', name='start_local_date',
            field=models.GeneratedField(db_persist=True, expression=django.db.models.expressions.RawSQL('hive_local_date(start)', []), output_field=models.CharField(max_length=10)),
        ),

        # ==================================================================
        # New models: EventInstructor, EventTagging
        # ==================================================================
        migrations.CreateModel(
            name='EventInstructor',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('event', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='schedule.event')),
                ('instructor', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
            options={'unique_together': {('event', 'instructor')}},
        ),
        migrations.AddField(model_name='event', name='instructors', field=models.ManyToManyField(blank=True, related_name='instructor_events', through='schedule.EventInstructor', to=settings.AUTH_USER_MODEL)),
        migrations.CreateModel(
            name='EventTagging',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('event', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='schedule.event')),
                ('tag', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='schedule.eventtag')),
            ],
            options={'unique_together': {('event', 'tag')}},
        ),
        migrations.AddField(model_name='event', name='tags', field=models.ManyToManyField(blank=True, related_name='events', through='schedule.EventTagging', to='schedule.eventtag')),

        # ==================================================================
        # EventCategory constraints + hide_details_in_review field
        # ==================================================================
        migrations.AddConstraint(
            model_name='eventcategory',
            constraint=models.CheckConstraint(
                condition=~models.Q(students_see_subject=True, has_lesson=False),
                name='students_see_subject_requires_has_lesson',
            ),
        ),
        migrations.AddField(model_name='eventcategory', name='hide_details_in_review', field=models.BooleanField(default=True)),
        migrations.RunPython(set_hide_details_for_visible_categories, migrations.RunPython.noop),
    ]

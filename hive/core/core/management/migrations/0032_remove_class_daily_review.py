from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("management", "0031_student_group_missing_space"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="class",
            name="daily_review",
        ),
    ]

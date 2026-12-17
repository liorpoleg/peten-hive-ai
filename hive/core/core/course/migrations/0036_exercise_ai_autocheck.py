from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("course", "0035_remove_hanich_work_name_from_program"),
    ]

    operations = [
        migrations.AddField(
            model_name="exercise",
            name="ai_autocheck",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]

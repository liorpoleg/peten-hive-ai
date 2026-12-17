from django.db import migrations


def student_group_to_correct(apps, *args):
    Class = apps.get_model("management", "Class")
    Class.objects.filter(type="Studentgroup").update(type="Student Group")


def student_group_to_incorrect(apps, *args):
    Class = apps.get_model("management", "Class")
    Class.objects.filter(type="Student Group").update(type="Studentgroup")


class Migration(migrations.Migration):

    dependencies = [
        ("management", "0030_class_description"),
    ]

    operations = [
        migrations.RunPython(student_group_to_correct, student_group_to_incorrect),
    ]

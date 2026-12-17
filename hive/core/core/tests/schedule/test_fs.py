import json
import os

import pytest

from core.course.models import Module
from core.queues.models import Queue
from core.schedule.fs import load_lessons
from core.schedule.models import Lesson, LessonRule


@pytest.mark.django_db
def test_other_module_lesson_updates_on_module_rename(
    module: Module, other_module: Module, nested_module_queue: Queue, other_module_lesson: Lesson
) -> None:
    """
    Test that when a module is renamed, the lesson file in other_module is updated to reflect the change.
    """
    assert nested_module_queue.module is not None
    # Get the lesson file path
    lesson_file = os.path.join(other_module.local_metadata_path, "lessons.json")

    # Verify the lesson file exists
    assert os.path.isfile(lesson_file)

    # Read the lesson file content
    with open(lesson_file) as file:
        serialized = json.load(file)

    # Find our lesson and its rule
    lesson_data = next((lesson for lesson in serialized if lesson["name"] == other_module_lesson.name), None)
    assert lesson_data is not None

    rule_data = lesson_data["rules"][0]
    assert rule_data["queue_location"] == nested_module_queue.module.logical_path

    # Rename the module containing the nested queue
    original_name = module.name
    module.name = "RenamedModule"
    module.save()

    # Refresh the other module to ensure the lesson file is updated
    other_module.refresh_from_db()

    # Read the updated lesson file
    with open(lesson_file) as file:
        serialized = json.load(file)

    # Verify the path has been updated in the lesson file
    lesson_data = next((lesson for lesson in serialized if lesson["name"] == other_module_lesson.name), None)
    assert lesson_data is not None

    rule_data = lesson_data["rules"][0]
    assert rule_data["queue_location"] != original_name
    assert "RenamedModule" in rule_data["queue_location"]
    assert rule_data["queue_location"] == nested_module_queue.module.logical_path


@pytest.mark.django_db
def test_other_module_lesson_updates_on_queue_rename(
    other_module: Module, nested_module_queue: Queue, other_module_lesson: Lesson
) -> None:
    """
    Test that when a queue is renamed, the lesson file in other_module is updated to reflect the change.
    """
    # Get the lesson file path
    lesson_file = os.path.join(other_module.local_metadata_path, "lessons.json")

    # Verify the lesson file exists
    assert os.path.isfile(lesson_file)

    # Read the lesson file content
    with open(lesson_file) as file:
        serialized = json.load(file)

    # Find our lesson and its rule
    lesson_data = next((lesson for lesson in serialized if lesson["name"] == other_module_lesson.name), None)
    assert lesson_data is not None

    # Get the rule that references our queue
    rule_data = lesson_data["rules"][0]

    # Save the original name for comparison later
    original_name = nested_module_queue.name

    # Verify the queue name appears in the rule
    assert rule_data["queue_name"] == nested_module_queue.name

    # Rename the queue
    nested_module_queue.name = "RenamedQueue"
    nested_module_queue.save()

    # Refresh the other module to ensure the lesson file is updated
    other_module.refresh_from_db()

    # Read the updated lesson file
    with open(lesson_file) as file:
        serialized = json.load(file)

    # Verify the queue name has been updated in the lesson file
    lesson_data = next((lesson for lesson in serialized if lesson["name"] == other_module_lesson.name), None)
    assert lesson_data is not None

    rule_data = lesson_data["rules"][0]
    assert rule_data["queue_name"] != original_name
    assert rule_data["queue_name"] == "RenamedQueue"


@pytest.mark.django_db
def test_other_module_lesson_updates_on_queue_deletion(
    other_module: Module,
    nested_module_queue: Queue,
    other_module_lesson: Lesson,
    other_module_nested_queue: Queue,
) -> None:
    """
    Test that when a queue is deleted, the lesson file in other_module is updated to reflect the change.
    """
    assert nested_module_queue.module is not None
    # Get the lesson file path
    lesson_file = os.path.join(other_module.local_metadata_path, "lessons.json")

    # Get the queue file path
    queue_file = os.path.join(other_module.local_metadata_path, "queues.json")

    # Verify files exist
    assert os.path.isfile(lesson_file)
    assert os.path.isfile(queue_file)

    # Read the lesson file content
    with open(lesson_file) as file:
        serialized_lesson = json.load(file)

    # Read the queue file content
    with open(queue_file) as file:
        serialized_queue = json.load(file)

    # Find our lesson and its rule
    lesson_data = next((lesson for lesson in serialized_lesson if lesson["name"] == other_module_lesson.name), None)
    assert lesson_data is not None

    # Find the other_module queue with the nested queue
    queue_data = next((queue for queue in serialized_queue if queue["name"] == other_module_nested_queue.name), None)
    assert queue_data is not None

    # Verify queue item references nested_module_queue
    queue_item = queue_data["queue_items"][0]
    assert queue_item["nested_queue_location"] == nested_module_queue.module.logical_path

    # Now delete the nested queue
    nested_module_queue.delete()

    # Refresh the other module to ensure files are updated
    other_module.refresh_from_db()

    # Read the updated lesson file
    with open(lesson_file) as file:
        updated_lesson = json.load(file)

    # Verify the lesson rule has been updated (queue should be null or missing)
    updated_lesson_data = next(
        (lesson for lesson in updated_lesson if lesson["name"] == other_module_lesson.name),
        None,
    )
    assert updated_lesson_data is not None

    updated_rule_data = updated_lesson_data["rules"][0]
    assert "queue_name" not in updated_rule_data or updated_rule_data["queue_name"] is None


@pytest.mark.django_db
def test_lesson_old_description_format(module: Module) -> None:
    lesson_file_path = os.path.join(module.local_metadata_path, "lessons.json")
    assert os.path.isfile(lesson_file_path)
    with open(lesson_file_path) as f:
        file_data_json = json.load(f)
    assert file_data_json == [
        {
            "rules": [
                {
                    "child_rules": [],
                    "queue_location": module.logical_path,
                    "queue_name": "Queue",
                    "student_groups": [],
                }
            ],
            "name": module.name,
            "description": "",
        }
    ]

    # cannot load lessons if the lessons already exist, because of a unique constraint
    Lesson.objects.filter(module=module).delete()

    file_data_json.append({"rules": [], "name": "Best Lesson", "description": None})
    with open(lesson_file_path, "w") as f:
        json.dump(file_data_json, f)
    load_lessons(module)

    lesson = Lesson.objects.get(name="Best Lesson")
    assert lesson.description == ""

    with open(lesson_file_path) as f:
        file_data_json = json.load(f)
    assert file_data_json == [
        {
            "rules": [
                {
                    "child_rules": [],
                    "queue_location": module.logical_path,
                    "queue_name": "Queue",
                    "student_groups": [],
                }
            ],
            "name": module.name,
            "description": "",
        },
        {"rules": [], "name": "Best Lesson", "description": ""},
    ]


@pytest.mark.django_db
def test_load_lessons_child_rules(module: Module, module_queue: Queue) -> None:
    # create child rule
    assert module.queues.count() == 2, "not enough queues were created"
    lesson = module.lessons.first()
    assert lesson is not None, "no default lesson"
    assert lesson.rules.count() == 1, "default lesson created improperly"
    parent_lesson_rule = lesson.rules.first()
    assert parent_lesson_rule is not None, "no rule for default lesson"
    LessonRule.objects.create(lesson=lesson, queue=module_queue, parent_rule=parent_lesson_rule)

    # validate child rule is saved correctly to FS
    lesson_file_path = os.path.join(module.local_metadata_path, "lessons.json")
    assert os.path.isfile(lesson_file_path)
    with open(lesson_file_path) as f:
        file_data_json = json.load(f)
    assert file_data_json == [
        {
            "rules": [
                {
                    "child_rules": [
                        {
                            "child_rules": [],
                            "queue_location": module.logical_path,
                            "queue_name": module_queue.name,
                            "student_groups": [],
                        }
                    ],
                    "queue_location": module.logical_path,
                    "queue_name": "Queue",
                    "student_groups": [],
                }
            ],
            "name": module.name,
            "description": "",
        }
    ]

    # load lessons from FS, make sure all lessons and rules (and child rules) were correctly loaded
    Lesson.objects.filter(module=module).delete()
    with open(lesson_file_path, "w") as f:
        json.dump(file_data_json, f)
    load_lessons(module)

    parent_rule_after_recreate = Lesson.objects.get(module=module).rules.first()
    assert parent_rule_after_recreate is not None, "rule wasn't created after reload from disk"
    assert parent_rule_after_recreate.child_rules.count() == 1, "child rules weren't created after reload from disk"

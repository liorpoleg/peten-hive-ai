import json
import os
from typing import Any

import pytest

from core.course.models import Module
from core.queues.fs import load_queues
from core.queues.models import Queue, QueueRule
from core.queues.serializers import QueueDiskDeserializer, QueueDiskSerializer, QueueItemDiskSerializer


@pytest.mark.django_db
def test_module_queue_serialization_deserialization(module: Module, module_queue: Queue) -> None:
    queue_items = module_queue.queue_items.all()
    queue_item = queue_items[0]
    assert queue_item.exercise is not None

    serialized_item = QueueItemDiskSerializer(queue_item).data
    assert serialized_item["exercise_name"] == queue_item.exercise.logical_path
    assert serialized_item["queue_rule"] == QueueRule(queue_item.queue_rule).label
    assert serialized_item["continue_on_redo"] == queue_item.continue_on_redo
    assert serialized_item["enabled"] == queue_item.enabled

    serialized = QueueDiskSerializer(module_queue).data
    assert serialized["name"] == module_queue.name
    assert serialized["description"] == module_queue.description
    assert len(serialized["queue_items"]) == len(queue_items)

    module_queue.delete()
    serialized["module"] = module.pk
    serializer = QueueDiskDeserializer(data=serialized)
    serializer.is_valid(raise_exception=True)
    deserialized = serializer.save()
    assert len(deserialized.queue_items.all()) == len(queue_items)


@pytest.mark.django_db
def test_renaming(other_subject_queue: Queue) -> None:
    def _get_queue_from_disk(serialized: Any) -> Any:
        """Gets other_subject_queue from disk since the order of creation of queues isn't always the same"""
        queue_from_disk = next((item for item in serialized if item["name"] == other_subject_queue.name), None)
        assert queue_from_disk is not None, "queue wasn't saved to disk"
        return queue_from_disk

    assert other_subject_queue.module is not None
    queue_items = other_subject_queue.queue_items.all()
    exercise_item = queue_items[0]
    assert exercise_item.exercise is not None
    nested_item = queue_items[1]
    assert nested_item.nested_queue is not None
    assert nested_item.nested_queue.module is not None
    queue_file = os.path.join(other_subject_queue.module.local_metadata_path, "queues.json")
    assert os.path.isfile(queue_file)

    with open(queue_file) as file:
        serialized = json.load(file)

    queue_from_disk = _get_queue_from_disk(serialized)
    path = queue_from_disk["queue_items"][0]["exercise_name"]
    assert path == exercise_item.exercise.logical_path

    exercise_item.exercise.name = "renamed"
    exercise_item.exercise.save()
    with open(queue_file) as file:
        serialized = json.load(file)
    queue_from_disk = _get_queue_from_disk(serialized)
    path = queue_from_disk["queue_items"][0]["exercise_name"]
    assert path == exercise_item.exercise.logical_path
    assert "renamed" in path

    exercise_item.exercise.parent_module.name = "flying"
    exercise_item.exercise.parent_module.save()
    other_subject_queue.module.refresh_from_db()
    queue_file = os.path.join(other_subject_queue.module.local_metadata_path, "queues.json")
    with open(queue_file) as file:
        serialized = json.load(file)
    queue_from_disk = _get_queue_from_disk(serialized)
    path = queue_from_disk["queue_items"][0]["exercise_name"]
    assert path == exercise_item.exercise.logical_path
    assert "flying" in path

    nested_item.nested_queue.module.name = "nesting"
    nested_item.nested_queue.module.save()
    with open(queue_file) as file:
        serialized = json.load(file)
    queue_from_disk = _get_queue_from_disk(serialized)
    path = queue_from_disk["queue_items"][1]["nested_queue_location"]
    assert path == nested_item.nested_queue.module.logical_path
    assert "nesting" in path

    nested_item.nested_queue.module.parent_subject.name = "birds"
    nested_item.nested_queue.module.parent_subject.save()
    other_subject_queue.module.refresh_from_db()
    nested_item.nested_queue.module.refresh_from_db()
    queue_file = os.path.join(other_subject_queue.module.local_metadata_path, "queues.json")
    with open(queue_file) as file:
        serialized = json.load(file)
    queue_from_disk = _get_queue_from_disk(serialized)
    path = queue_from_disk["queue_items"][1]["nested_queue_location"]
    assert os.path.isfile(queue_file)
    assert path == nested_item.nested_queue.module.logical_path
    assert "birds" in path

    exercise_item.exercise.delete()
    with open(queue_file) as file:
        serialized = json.load(file)
    queue_from_disk = _get_queue_from_disk(serialized)
    path = queue_from_disk["queue_items"][0]["nested_queue_location"]
    assert os.path.isfile(queue_file)
    assert path == nested_item.nested_queue.module.logical_path
    assert "birds" in path


@pytest.mark.django_db
def test_queue_file_updates_on_module_rename(
    module: Module, other_module: Module, nested_module_queue: Queue, other_module_nested_queue: Queue
) -> None:
    """
    Test that when a module is renamed, the queues.json file in other_module is updated to reflect the change.
    """
    assert nested_module_queue.module is not None
    # Get the queue file path
    queue_file = os.path.join(other_module.local_metadata_path, "queues.json")

    # Verify the queue file exists
    assert os.path.isfile(queue_file)

    # Read the queue file content
    with open(queue_file) as file:
        serialized = json.load(file)

    # Find our queue and verify it has a nested queue item
    queue_data = next((queue for queue in serialized if queue["name"] == other_module_nested_queue.name), None)
    assert queue_data is not None

    queue_item = queue_data["queue_items"][0]
    assert queue_item["nested_queue_location"] == nested_module_queue.module.logical_path

    # Rename the module containing the nested queue
    original_path = nested_module_queue.module.logical_path
    module.name = "RenamedModuleForQueue"
    module.save()

    # Refresh nested_module_queue to get updated logical_path
    nested_module_queue.module.refresh_from_db()

    # Refresh the other module to ensure the queue file is updated
    other_module.refresh_from_db()

    # Read the updated queue file
    with open(queue_file) as file:
        serialized = json.load(file)

    # Verify the path has been updated in the queue file
    queue_data = next((queue for queue in serialized if queue["name"] == other_module_nested_queue.name), None)
    assert queue_data is not None

    queue_item = queue_data["queue_items"][0]
    assert queue_item["nested_queue_location"] != original_path
    assert "RenamedModuleForQueue" in queue_item["nested_queue_location"]
    assert queue_item["nested_queue_location"] == nested_module_queue.module.logical_path


@pytest.mark.django_db
def test_queue_file_updates_on_queue_rename(
    other_module: Module, nested_module_queue: Queue, other_module_nested_queue: Queue
) -> None:
    """
    Test that when a queue is renamed, the queues.json file in other_module is updated to reflect the change.
    """
    # Get the queue file path
    queue_file = os.path.join(other_module.local_metadata_path, "queues.json")

    # Verify the queue file exists
    assert os.path.isfile(queue_file)

    # Read the queue file content
    with open(queue_file) as file:
        serialized = json.load(file)

    # Find our queue and verify it has a nested queue item
    queue_data = next((queue for queue in serialized if queue["name"] == other_module_nested_queue.name), None)
    assert queue_data is not None

    # Get the index of the nested queue item (usually 0)
    queue_item_index = 0

    # Save the original nested queue name for comparison later
    original_name = nested_module_queue.name

    # Rename the nested queue
    nested_module_queue.name = "RenamedNestedQueue"
    nested_module_queue.save()

    # Refresh the other module to ensure the queue file is updated
    other_module.refresh_from_db()

    # Read the updated queue file
    with open(queue_file) as file:
        serialized = json.load(file)

    # Verify the queue name has been updated in the queue file
    updated_queue_data = next((queue for queue in serialized if queue["name"] == other_module_nested_queue.name), None)
    assert updated_queue_data is not None

    updated_queue_item = updated_queue_data["queue_items"][queue_item_index]
    # The new name should appear in the nested_queue_name field
    assert original_name != "RenamedNestedQueue"
    assert nested_module_queue.name == "RenamedNestedQueue"
    assert "nested_queue_name" in updated_queue_item
    assert updated_queue_item["nested_queue_name"] == "RenamedNestedQueue"


@pytest.mark.django_db
@pytest.mark.usefixtures("module")
def test_nested_queue_deletion_updates_other_module_queue_file(
    other_module: Module,
    nested_module_queue: Queue,
    other_module_nested_queue: Queue,
) -> None:
    """
    Test that when a nested queue is deleted, the queues.json file in other_module is properly updated.
    """
    assert nested_module_queue.module is not None
    # Get the queue file path
    queue_file = os.path.join(other_module.local_metadata_path, "queues.json")

    # Verify the queue file exists
    assert os.path.isfile(queue_file)

    # Read the queue file content
    with open(queue_file) as file:
        serialized = json.load(file)

    # Find our queue and verify it has a nested queue item
    queue_data = next((queue for queue in serialized if queue["name"] == other_module_nested_queue.name), None)
    assert queue_data is not None

    # Get the index of the nested queue item (usually 0)
    queue_item_index = 0
    queue_item = queue_data["queue_items"][queue_item_index]

    # Verify it has the references to the nested queue
    assert queue_item["nested_queue_location"] == nested_module_queue.module.logical_path
    assert "nested_queue_name" in queue_item
    assert queue_item["nested_queue_name"] == nested_module_queue.name

    # Delete the nested queue
    nested_module_queue.delete()

    # Refresh the other module to ensure the queue file is updated
    other_module.refresh_from_db()

    # Read the updated queue file
    with open(queue_file) as file:
        updated = json.load(file)

    # Verify the queue item has been updated to remove references to the deleted queue
    updated_queue_data = next((queue for queue in updated if queue["name"] == other_module_nested_queue.name), None)
    assert updated_queue_data is not None

    updated_queue_item = updated_queue_data["queue_items"][queue_item_index]
    # The item should either not have the nested_queue_name field or it should be null
    assert "nested_queue_name" not in updated_queue_item or updated_queue_item["nested_queue_name"] is None
    assert "nested_queue_location" not in updated_queue_item or updated_queue_item["nested_queue_location"] is None


@pytest.mark.django_db
def test_queue_old_description_format(module: Module) -> None:
    queue_file_path = os.path.join(module.local_metadata_path, "queues.json")
    assert os.path.isfile(queue_file_path)

    with open(queue_file_path) as f:
        file_data_json = json.load(f)

    assert file_data_json == [{"queue_items": [], "name": "Queue", "description": ""}]

    file_data_json.append({"queue_items": [], "name": "Best queue", "description": None})
    with open(queue_file_path, "w") as f:
        json.dump(file_data_json, f)

    load_queues(Module.objects.filter(id=module.id))
    queue = Queue.objects.get(name="Best queue")
    assert queue.description == ""

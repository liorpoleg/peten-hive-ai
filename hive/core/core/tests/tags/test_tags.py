import json
import os

import pytest

from core.course.models import Module
from core.tags.fs import load_tags
from core.tags.models import Tag
from core.tests.course.factories import ExerciseFactory
from core.tests.tags.factories import TagFactory


@pytest.mark.django_db
def test_load_tags() -> None:
    load_tags()
    tags = Tag.objects.all()
    assert len(tags) == 4
    assert {tag.name for tag in tags} == {"A", "B", "C", "מיוחד"}
    assert {tag.color for tag in tags} == {"#f44336", "#4caf50", "#607d8b", "#ffc107"}


@pytest.mark.django_db
@pytest.mark.usefixtures("set_global_fs_location")
def test_delete_tag(module: Module) -> None:
    tag1 = TagFactory.create(name="Tag1")
    tag2 = TagFactory.create(name="Tag2")

    exercise = ExerciseFactory.create(parent_module=module, name="כלב במים", order="חיה רטובה")
    # insert in reverse order - metadata should be sorted
    exercise.tags.add(tag2)
    exercise.tags.add(tag1)

    metadata_filepath = os.path.join(exercise.local_metadata_path, "metadata.json")
    with open(metadata_filepath) as f:
        assert json.load(f) == {
            "patbas": "Never",
            "preview": "Disabled",
            "download": False,
            "autodone": False,
            "tags": ["Tag1", "Tag2"],
            "on_creation_data": {},
            "expected_duration": None,
            "autocheck_tag": "",
            "ai_autocheck": {},
            "patbas_preview": "Disabled",
            "segel_brief": "",
        }

    tag1.delete()
    with open(metadata_filepath) as f:
        assert json.load(f) == {
            "patbas": "Never",
            "preview": "Disabled",
            "download": False,
            "autodone": False,
            "tags": ["Tag2"],
            "on_creation_data": {},
            "expected_duration": None,
            "autocheck_tag": "",
            "ai_autocheck": {},
            "patbas_preview": "Disabled",
            "segel_brief": "",
        }


@pytest.mark.django_db
@pytest.mark.usefixtures("set_global_fs_location")
def test_rename_tag(module: Module) -> None:
    tag = TagFactory.create(name="First Tag Name")

    exercise = ExerciseFactory.create(parent_module=module, name="כלב במים", order="חיה רטובה")
    exercise.tags.add(tag)
    metadata_filepath = os.path.join(exercise.local_metadata_path, "metadata.json")
    with open(metadata_filepath) as f:
        assert json.load(f) == {
            "patbas": "Never",
            "preview": "Disabled",
            "download": False,
            "autodone": False,
            "tags": ["First Tag Name"],
            "on_creation_data": {},
            "expected_duration": None,
            "autocheck_tag": "",
            "ai_autocheck": {},
            "patbas_preview": "Disabled",
            "segel_brief": "",
        }

    tag.name = "New Tag Name"
    tag.save()
    with open(metadata_filepath) as f:
        assert json.load(f) == {
            "patbas": "Never",
            "preview": "Disabled",
            "download": False,
            "autodone": False,
            "tags": ["New Tag Name"],
            "on_creation_data": {},
            "expected_duration": None,
            "autocheck_tag": "",
            "ai_autocheck": {},
            "patbas_preview": "Disabled",
            "segel_brief": "",
        }

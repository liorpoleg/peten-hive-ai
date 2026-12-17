import json
import os
import shutil
from collections.abc import Generator
from pathlib import Path

import pytest
from django.conf import settings
from pytest_django.fixtures import SettingsWrapper

from core.course.models import Exercise, Module, Program, Subject
from core.course.tasks import create_exercise_task, load_programs
from core.tags.fs import load_tags
from core.tags.models import Tag
from core.tests.course.factories import ExerciseFactory, ModuleFactory, ProgramFactory, SubjectFactory

"""
NOTICE: all these tests work by supplying an absolute path to program.name, causing fs prefix to be ignored.
"""


@pytest.fixture
def loaded_program(tmp_path: Path) -> Generator[None]:
    program_path = os.path.join(tmp_path, "aram", settings.HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY)
    subject_path = os.path.join(program_path, "Se. Test Subject", settings.HIVE_SUBJECT_MODULES_SUBDIRECTORY)
    module_path = os.path.join(subject_path, "Test Module", settings.HIVE_MODULE_EXERCISES_SUBDIRECTORY)
    exercise_path = os.path.join(module_path, "99 - תרגיל דוגמה", settings.HIVE_EXERCISE_FILES_SUBDIRECTORY)

    os.makedirs(exercise_path)

    ProgramFactory.create(name=os.path.join(tmp_path, "aram"))
    yield

    shutil.rmtree(program_path)


@pytest.mark.django_db
@pytest.mark.usefixtures("loaded_program")
def test_program_loading() -> None:
    programs = Program.objects.all()
    subjects = Subject.objects.all()
    modules = Module.objects.all()
    exercises = Exercise.objects.all()

    assert len(subjects) == 1
    assert subjects[0].name == "Test Subject"
    assert subjects[0].symbol == "Se"
    assert len(modules) == 1
    assert modules[0].name == "Test Module"
    assert modules[0].order == ""
    assert len(exercises) == 1
    assert exercises[0].name == "תרגיל דוגמה"
    assert exercises[0].order == "99"

    # Make sure deletion does NOT delete the FS
    location = programs[0].local_path
    exercise_locations = [exercise.local_metadata_path for exercise in exercises]
    programs[0].delete()
    assert os.path.exists(location)
    for location in exercise_locations:
        assert os.path.exists(location)


@pytest.mark.django_db
def test_default_program_loading() -> None:
    load_tags()
    load_programs()
    programs = Program.objects.all()
    assert len(programs) == 4
    assert [program.name for program in programs].sort() == ["גדול", "דוגמה", "קטן", "E2E Test Program"].sort()


@pytest.mark.django_db
def test_subject(program: Program, other_program: Program) -> None:
    # Creation
    subject = SubjectFactory.create(parent_program=program, name="test", symbol="t")
    module = ModuleFactory.create(parent_subject=subject)
    exercise = ExerciseFactory.create(parent_module=module)
    assert os.path.normpath(subject.local_path) == os.path.normpath(
        os.path.join(program.local_path, settings.HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY, "t. test"),
    )
    assert os.path.isdir(subject.local_path)

    # Status was changed by the creation task to "normal", refetch
    subject.refresh_from_db()

    # Rename
    prev_path = subject.local_path
    subject.name = "nice"
    subject.symbol = "Fish"
    subject.save()
    assert os.path.normpath(subject.local_path) == os.path.normpath(
        os.path.join(program.local_path, settings.HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY, "Fish. nice"),
    )
    assert os.path.isdir(subject.local_path)
    assert not os.path.exists(prev_path)

    # Change parent
    prev_path = subject.local_path
    subject.parent_program = other_program
    subject.save()
    assert os.path.normpath(subject.local_path) == os.path.normpath(
        os.path.join(other_program.local_path, settings.HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY, "Fish. nice"),
    )
    assert os.path.isdir(subject.local_path)
    assert not os.path.exists(prev_path)

    # Children
    module = Module.objects.get(pk=module.pk)
    exercise = Exercise.objects.get(pk=exercise.pk)
    assert os.path.normpath(module.local_path) == os.path.normpath(
        os.path.join(
            subject.local_path,
            settings.HIVE_SUBJECT_MODULES_SUBDIRECTORY,
            module.order + module.separator + module.name,
        ),
    )
    assert os.path.normpath(exercise.local_metadata_path) == os.path.normpath(
        os.path.join(
            module.local_path,
            settings.HIVE_MODULE_EXERCISES_SUBDIRECTORY,
            exercise.order + exercise.separator + exercise.name,
            settings.HIVE_EXERCISE_FILES_SUBDIRECTORY,
        ),
    )
    # Delete
    location = subject.local_path
    subject.delete()
    assert not os.path.exists(location)


@pytest.mark.django_db
def test_module(subject: Subject, other_subject: Subject) -> None:
    # Creation
    module = ModuleFactory.create(parent_subject=subject, name="כלב במים", order="חיה רטובה")
    exercise = ExerciseFactory.create(parent_module=module)
    assert os.path.normpath(module.local_path) == os.path.normpath(
        os.path.join(
            subject.local_path,
            settings.HIVE_SUBJECT_MODULES_SUBDIRECTORY,
            "חיה רטובה - כלב במים",
        ),
    )
    assert os.path.isdir(module.local_path)

    # Status was changed by the creation task to "normal", refetch
    module.refresh_from_db()

    # Rename
    prev_path = module.local_path
    module.name = "nice"
    module.order = "Fish"
    module.save()
    assert os.path.normpath(module.local_path) == os.path.normpath(
        os.path.join(
            subject.local_path,
            settings.HIVE_SUBJECT_MODULES_SUBDIRECTORY,
            "Fish - nice",
        ),
    )
    assert os.path.isdir(module.local_path)
    assert not os.path.exists(prev_path)

    # Change parent
    prev_path = module.local_path
    module.parent_subject = other_subject
    module.save()
    assert os.path.normpath(module.local_path) == os.path.normpath(
        os.path.join(
            other_subject.local_path,
            settings.HIVE_SUBJECT_MODULES_SUBDIRECTORY,
            "Fish - nice",
        ),
    )
    assert os.path.isdir(module.local_path)
    assert not os.path.exists(prev_path)

    # Children
    exercise = Exercise.objects.get(pk=exercise.pk)
    assert os.path.normpath(exercise.local_metadata_path) == os.path.normpath(
        os.path.join(
            module.local_path,
            settings.HIVE_MODULE_EXERCISES_SUBDIRECTORY,
            exercise.order + exercise.separator + exercise.name,
            settings.HIVE_EXERCISE_FILES_SUBDIRECTORY,
        ),
    )
    # Delete
    location = module.local_path
    module.delete()
    assert not os.path.exists(location)


@pytest.mark.django_db
def test_exercise(module: Module, other_module: Module) -> None:
    load_tags()

    # Creation
    exercise = ExerciseFactory.create(parent_module=module, name="כלב במים", order="חיה רטובה")

    assert os.path.normpath(exercise.local_path) == os.path.normpath(
        os.path.join(module.local_path, settings.HIVE_MODULE_EXERCISES_SUBDIRECTORY, "חיה רטובה - כלב במים"),
    )
    assert os.path.isdir(exercise.local_path)
    metadata_filepath = os.path.join(exercise.local_metadata_path, "metadata.json")
    assert os.path.isfile(metadata_filepath)
    with open(metadata_filepath) as f:
        assert json.load(f) == {
            "patbas": "Never",
            "preview": "Disabled",
            "download": False,
            "autodone": False,
            "tags": [],
            "on_creation_data": {},
            "expected_duration": None,
            "autocheck_tag": "",
            "ai_autocheck": {},
            "patbas_preview": "Disabled",
            "segel_brief": "",
        }

    # Status was changed by the creation task to "normal", refetch
    exercise.refresh_from_db()

    assert os.path.normpath(exercise.local_path) == os.path.normpath(
        os.path.join(module.local_path, settings.HIVE_MODULE_EXERCISES_SUBDIRECTORY, "חיה רטובה - כלב במים"),
    )
    assert os.path.isdir(exercise.local_path)

    # Status was changed by the creation task to "normal", refetch
    exercise.refresh_from_db()
    # Rename
    prev_path = exercise.local_path
    exercise.name = "nice"
    exercise.order = "Fish"
    exercise.save()

    assert os.path.normpath(exercise.local_path) == os.path.normpath(
        os.path.join(module.local_path, settings.HIVE_MODULE_EXERCISES_SUBDIRECTORY, "Fish - nice"),
    )
    assert os.path.isdir(exercise.local_path)
    assert not os.path.exists(prev_path)
    metadata_filepath = os.path.join(exercise.local_metadata_path, "metadata.json")
    assert os.path.isfile(metadata_filepath)

    # Change parent
    prev_path = exercise.local_path
    exercise.parent_module = other_module
    exercise.save()
    assert os.path.normpath(exercise.local_path) == os.path.normpath(
        os.path.join(other_module.local_path, settings.HIVE_MODULE_EXERCISES_SUBDIRECTORY, "Fish - nice"),
    )
    assert os.path.isdir(exercise.local_path)
    assert not os.path.exists(prev_path)
    metadata_filepath = os.path.join(exercise.local_metadata_path, "metadata.json")
    assert os.path.isfile(metadata_filepath)

    # Add tags
    tag1 = Tag.objects.get(name="A")
    tag2 = Tag.objects.get(name="B")
    exercise.tags.add(tag1)
    exercise.tags.add(tag2)

    with open(metadata_filepath) as f:
        assert json.load(f) == {
            "patbas": "Never",
            "preview": "Disabled",
            "download": False,
            "autodone": False,
            "tags": ["A", "B"],
            "on_creation_data": {},
            "expected_duration": None,
            "autocheck_tag": "",
            "ai_autocheck": {},
            "patbas_preview": "Disabled",
            "segel_brief": "",
        }

    # Remove a tag
    exercise.tags.remove(tag1)
    with open(metadata_filepath) as f:
        assert json.load(f) == {
            "patbas": "Never",
            "preview": "Disabled",
            "download": False,
            "autodone": False,
            "tags": ["B"],
            "on_creation_data": {},
            "expected_duration": None,
            "autocheck_tag": "",
            "ai_autocheck": {},
            "patbas_preview": "Disabled",
            "segel_brief": "",
        }

    # Delete
    location = exercise.local_path
    exercise.delete()
    assert not os.path.exists(location)


@pytest.mark.django_db
def test_exercise_old_autocheck_tag_format(module: Module) -> None:
    load_tags()

    # Creation
    exercise = ExerciseFactory.create(parent_module=module, name="כלב במים", order="חיה רטובה")

    assert os.path.normpath(exercise.local_path) == os.path.normpath(
        os.path.join(module.local_path, settings.HIVE_MODULE_EXERCISES_SUBDIRECTORY, "חיה רטובה - כלב במים"),
    )
    assert os.path.isdir(exercise.local_path)
    metadata_filepath = os.path.join(exercise.local_metadata_path, "metadata.json")
    with open(metadata_filepath) as f:
        file_data_json = json.load(f)

    assert file_data_json == {
        "patbas": "Never",
        "preview": "Disabled",
        "download": False,
        "autodone": False,
        "tags": [],
        "on_creation_data": {},
        "expected_duration": None,
        "autocheck_tag": "",
        "ai_autocheck": {},
        "patbas_preview": "Disabled",
        "segel_brief": "",
    }

    file_data_json["autocheck_tag"] = None
    # change something else to make sure changes were loaded correctly
    file_data_json["autodone"] = True
    with open(metadata_filepath, "w") as f:
        json.dump(file_data_json, f)

    create_exercise_task(exercise.id, nested=False)
    exercise.refresh_from_db()

    assert exercise.autocheck_tag == ""
    assert exercise.autodone is True


@pytest.mark.django_db
def test_subject_and_module_old_metadata_fs_format(program: Program) -> None:
    subject_name, subject_color, module_name = "Test Subject", "#0000ff", "Test Module"

    program_path = Path(program.local_path)
    subject_path: Path = program_path / settings.HIVE_PROGRAM_SUBJECTS_SUBDIRECTORY / f"Se. {subject_name}"
    module_path: Path = subject_path / settings.HIVE_SUBJECT_MODULES_SUBDIRECTORY / module_name
    module_path.mkdir(parents=True)

    subject_metadata_path: Path = subject_path / settings.HIVE_SUBJECT_METADATA_SUBDIRECTORY / "metadata.json"
    subject_metadata_path.write_text(json.dumps({"color": subject_color, "non_existent": 1}))

    module_metadata_path: Path = module_path / settings.HIVE_MODULE_METADATA_SUBDIRECTORY / "metadata.json"
    module_metadata_path.write_text(json.dumps({"non_existent": 1}))

    symbol, name = Subject.parse_name(subject_path.name)
    # Should create both the subject and the module we wrote to the file system
    subject = Subject.objects.create(parent_program=program, symbol=symbol, name=name, color="")

    subject.refresh_from_db()  # needed because we load the metadata after it's created (in a signal)
    assert subject.color == subject_color
    assert subject.segel_brief == ""

    module = Module.objects.get(parent_subject=subject, name=module_name)
    assert module.segel_brief == ""


@pytest.mark.django_db
@pytest.mark.usefixtures("set_global_fs_location")
def test_load_exercise_missing_tag(module: Module, settings: SettingsWrapper) -> None:
    module_metadata_path = Path(module.local_metadata_path)
    exercises_directory: Path = module_metadata_path / settings.HIVE_MODULE_EXERCISES_SUBDIRECTORY
    new_exercise_directory = exercises_directory / "01 - Test Exercise"
    new_exercise_directory.mkdir()

    metadata_file = new_exercise_directory / "metadata.json"
    metadata_file.write_text(
        json.dumps(
            {
                "patbas": "Never",
                "preview": "Disabled",
                "download": False,
                "autodone": False,
                "tags": ["test_tag"],
                "on_creation_data": {},
                "expected_duration": None,
                "autocheck_tag": "",
                "ai_autocheck": {},
                "patbas_preview": "Disabled",
                "segel_brief": "",
            }
        )
    )

    ExerciseFactory.create(parent_module=module, name="Test Exercise", order="01")
    assert Tag.objects.filter(name="test_tag").exists()
    # check that only our tag was created
    assert Tag.objects.filter().count() == 1

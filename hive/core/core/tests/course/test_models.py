import pytest
from django.db import IntegrityError
from django.db.models import ProtectedError

from core.course.models import Exercise, Module, Program, Subject
from core.tests.course.factories import (
    ExerciseFactory,
    ModuleFactory,
    ProgramFactory,
    SubjectFactory,
)


@pytest.mark.django_db
def test_unique_program_name(program: Program) -> None:
    with pytest.raises(IntegrityError):
        ProgramFactory.create(name=program.name)


@pytest.mark.django_db
def test_unique_subject(subject: Subject) -> None:
    with pytest.raises(IntegrityError):
        SubjectFactory.create(name=subject.name, symbol=subject.symbol, parent_program=subject.parent_program)


@pytest.mark.django_db
def test_non_unique_subject(subject: Subject, other_program: Program) -> None:
    SubjectFactory.create(name=subject.name + " hi", symbol=subject.symbol, parent_program=subject.parent_program)
    with pytest.raises(IntegrityError):
        SubjectFactory.create(name=subject.name, symbol=subject.symbol, parent_program=other_program)


@pytest.mark.django_db
def test_unique_module(module: Module) -> None:
    with pytest.raises(IntegrityError):
        ModuleFactory.create(name=module.name, order=module.order, parent_subject=module.parent_subject)


@pytest.mark.django_db
def test_non_unique_module(module: Module, other_subject: Subject) -> None:
    ModuleFactory.create(name=module.name + " hi", order=module.order, parent_subject=module.parent_subject)
    ModuleFactory.create(name=module.name, order=module.order, parent_subject=other_subject)


@pytest.mark.django_db
def test_unique_exercise(exercise: Exercise) -> None:
    with pytest.raises(IntegrityError):
        ExerciseFactory.create(name=exercise.name, order=exercise.order, parent_module=exercise.parent_module)


@pytest.mark.django_db
def test_non_unique_exercise(exercise: Exercise, other_module: Module) -> None:
    ExerciseFactory.create(name=exercise.name + " hi", order=exercise.order, parent_module=exercise.parent_module)
    ExerciseFactory.create(name=exercise.name, order=exercise.order + " hi", parent_module=exercise.parent_module)
    ExerciseFactory.create(name=exercise.name, order=exercise.order, parent_module=other_module)


@pytest.mark.django_db
@pytest.mark.usefixtures("hanich")
def test_delete_program_with_linked_users_raises_protected_error(program: Program) -> None:
    with pytest.raises(ProtectedError):
        program.delete()

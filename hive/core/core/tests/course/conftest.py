from typing import NamedTuple

import pytest

from core.course.models import Exercise, Module, Program, Subject

TYPE: dict[str, type[Program] | type[Subject] | type[Module] | type[Exercise]] = {
    "program": Program,
    "subject": Subject,
    "module": Module,
    "exercise": Exercise,
}
PARENT = {"subject": "program", "module": "subject", "exercise": "module"}


class CourseObjectTuple(NamedTuple):
    name: str
    type: type[Program] | type[Subject] | type[Module] | type[Exercise]
    object: Program | Subject | Module | Exercise


@pytest.fixture
def courseobject(request: pytest.FixtureRequest) -> CourseObjectTuple:
    """
    Util to get course object name and type.
    Usage: @pytest.mark.parametrize("courseobject", [...str name of course objects...], indirect=True)
    """
    return CourseObjectTuple(
        name=request.param, type=TYPE[request.param], object=request.getfixturevalue(request.param)
    )


class OtherCourseObject(NamedTuple):
    name: str
    type: type[Program] | type[Subject] | type[Module] | type[Exercise]
    object: Program | Subject | Module | Exercise
    other: Program | Subject | Module | Exercise


@pytest.fixture
def other_courseobject(request: pytest.FixtureRequest) -> OtherCourseObject:
    """
    Util to get course object name and type, as well a other_ course objects.
    Usage: @pytest.mark.parametrize("courseobject", [...str name of course objects...], indirect=True)
    """
    return OtherCourseObject(
        name=request.param,
        type=TYPE[request.param],
        object=request.getfixturevalue(f"{request.param}"),
        other=request.getfixturevalue(f"other_{request.param}"),
    )


class ParentCourseObject(NamedTuple):
    child: OtherCourseObject
    parent: OtherCourseObject


@pytest.fixture
def parent_courseobject(request: pytest.FixtureRequest) -> ParentCourseObject:
    """
    Util to get course object name and type, as well a other_ course objects.
    Usage: @pytest.mark.parametrize("courseobject", [...str name of course objects...], indirect=True)
    """
    return ParentCourseObject(
        child=OtherCourseObject(
            name=request.param,
            type=TYPE[request.param],
            object=request.getfixturevalue(f"{request.param}"),
            other=request.getfixturevalue(f"other_{request.param}"),
        ),
        parent=OtherCourseObject(
            name=PARENT[request.param],
            type=TYPE[PARENT[request.param]],
            object=request.getfixturevalue(f"{PARENT[request.param]}"),
            other=request.getfixturevalue(f"other_{PARENT[request.param]}"),
        ),
    )

import pytest
from rest_framework.test import APIClient

from core.assignments.models import Assignment, AssignmentResponseType, AssignmentStatus
from core.course.models import Exercise, ExercisePatbasRule, ExercisePreviewTypes, Module
from core.fields.models import FormField
from core.management.models import CourseUser
from core.tags.fs import load_tags
from core.tests.course.conftest import OtherCourseObject, ParentCourseObject
from core.tests.queues.factories import QueueFactory, QueueItemFactory


# =============================================================================
# =============================================================================
# ==================================== Get ====================================
# =============================================================================
# =============================================================================
@pytest.mark.django_db
@pytest.mark.parametrize("other_courseobject", ["subject", "module", "exercise"], indirect=True)
def test_hanich_none_permitted(drf: APIClient, hanich: CourseUser, other_courseobject: OtherCourseObject) -> None:
    """
    Hanichim should not be permitted to access any courseobject except program, if they don't have assignments
    """
    drf.force_authenticate(user=hanich)
    response = drf.get(f"/course/{other_courseobject.name}s/")
    assert response.status_code == 200
    assert len(response.data) == 0
    response = drf.get(f"/course/{other_courseobject.name}s/{other_courseobject.object.id}/")
    assert response.status_code == 404
    response = drf.get(f"/course/{other_courseobject.name}s/{other_courseobject.other.id}/")
    assert response.status_code == 404


@pytest.mark.django_db
@pytest.mark.usefixtures("assignment")
@pytest.mark.parametrize("other_courseobject", ["subject", "module", "exercise"], indirect=True)
def test_hanich_assigned_permitted(drf: APIClient, hanich: CourseUser, other_courseobject: OtherCourseObject) -> None:
    """
    Hanichim should be permitted to access all courseobject if they do have an assignment
    """
    drf.force_authenticate(user=hanich)
    response = drf.get(f"/course/{other_courseobject.name}s/")
    assert response.status_code == 200
    assert len(response.data) == 1
    response = drf.get(f"/course/{other_courseobject.name}s/{other_courseobject.object.id}/")
    assert response.status_code == 200
    response = drf.get(f"/course/{other_courseobject.name}s/{other_courseobject.other.id}/")
    assert response.status_code == 404


@pytest.mark.django_db
@pytest.mark.parametrize("user", ["admin", "segel", "checker"], indirect=True)
@pytest.mark.parametrize("other_courseobject", ["program", "subject", "module", "exercise"], indirect=True)
def test_admin_permitted(drf: APIClient, user: CourseUser, other_courseobject: OtherCourseObject) -> None:
    """
    Staff should be allowed to access everything
    """
    drf.force_authenticate(user=user)
    response = drf.get(f"/course/{other_courseobject.name}s/")
    assert response.status_code == 200
    assert len(response.data) == 2
    assert response.data[0]["id"] in [other_courseobject.object.id, other_courseobject.other.id]
    assert response.data[1]["id"] in [other_courseobject.object.id, other_courseobject.other.id]


@pytest.mark.django_db
@pytest.mark.usefixtures("assignment")
def test_preview_download(drf: APIClient, hanich: CourseUser, other_exercise: Exercise, exercise: Exercise) -> None:
    other_exercise.preview = ExercisePreviewTypes.PDF
    other_exercise.download = True
    other_exercise.save()
    drf.force_authenticate(user=hanich)

    # Unassigned exercise student files
    response = drf.get(f"/course/exercises/{other_exercise.id}/student_files/")
    assert response.status_code == 404

    # Unassigned exercise preview files
    response = drf.get(f"/course/exercises/{other_exercise.id}/preview_files/")
    assert response.status_code == 404

    # Assigned exercise student files, not enabled
    response = drf.get(f"/course/exercises/{exercise.id}/student_files/")
    assert response.status_code == 403

    # Assigned exercise preview files, not enabled
    response = drf.get(f"/course/exercises/{exercise.id}/preview/")
    assert response.status_code == 403

    exercise.preview = ExercisePreviewTypes.PDF
    exercise.download = True
    exercise.save()

    # Assigned exercise student files, enabled
    response = drf.get(f"/course/exercises/{exercise.id}/student_files/")
    assert response.status_code == 200

    # Assigned exercise preview files, enabled
    response = drf.get(f"/course/exercises/{exercise.id}/preview/")
    assert response.status_code == 200


@pytest.mark.django_db
def test_autodone(drf: APIClient, hanich: CourseUser, assignment: Assignment, required_field: FormField) -> None:
    """
    Autodone exercises AssignmentStatus should be Done after Submission
    """
    drf.force_authenticate(user=hanich)
    assignment.exercise.autodone = True
    assignment.exercise.save()

    # Create a submission response
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [{"content": "hi", "field": required_field.pk}],
            "response_type": AssignmentResponseType.Submission,
        },
        format="json",
    )
    assert response.status_code == 201

    # See that status is done
    response = drf.get(
        f"/assignments/{assignment.id}/",
    )
    assert response.status_code == 200
    assert response.data["assignment_status"] == AssignmentStatus.Done.label

    drf.force_authenticate(user=hanich)
    assignment.exercise.autodone = False
    assignment.exercise.save()

    # Create a submission response
    response = drf.post(
        f"/assignments/{assignment.id}/responses/",
        {
            "contents": [{"content": "hi", "field": required_field.pk}],
            "response_type": AssignmentResponseType.Submission,
        },
        format="json",
    )
    assert response.status_code == 201

    # See that status is submitted
    response = drf.get(
        f"/assignments/{assignment.id}/",
    )
    assert response.status_code == 200
    assert response.data["assignment_status"] == AssignmentStatus.Submitted.label


@pytest.mark.django_db
def test_patbas(drf: APIClient, hanich: CourseUser, exercise: Exercise, assignment: Assignment) -> None:
    """
    Hanichim should be permitted to get patbas based on rule
    """
    drf.force_authenticate(user=hanich)

    # Never patbas
    response = drf.get(f"/course/exercises/{exercise.id}/patbas_files/")
    assert response.status_code == 403

    # On done, not done
    exercise.patbas = ExercisePatbasRule.OnDone
    exercise.save()
    assignment.assignment_status = AssignmentStatus.New
    assignment.save()
    response = drf.get(f"/course/exercises/{exercise.id}/patbas_files/")
    assert response.status_code == 403

    # On done, done
    assignment.assignment_status = AssignmentStatus.Done
    assignment.save()
    response = drf.get(f"/course/exercises/{exercise.id}/patbas_files/")
    assert response.status_code == 200

    # Always patbas, done
    exercise.patbas = ExercisePatbasRule.Always
    exercise.save()
    response = drf.get(f"/course/exercises/{exercise.id}/patbas_files/")
    assert response.status_code == 200

    # Always patbas, not done
    assignment.assignment_status = AssignmentStatus.Submitted
    assignment.save()
    response = drf.get(f"/course/exercises/{exercise.id}/patbas_files/")
    assert response.status_code == 200

    # Never patbas again for sanity
    exercise.patbas = ExercisePatbasRule.Never
    exercise.save()
    response = drf.get(f"/course/exercises/{exercise.id}/patbas_files/")
    assert response.status_code == 403

    # Staff only patbas, hanich
    exercise.patbas = ExercisePatbasRule.StaffOnly
    exercise.save()
    response = drf.get(f"/course/exercises/{exercise.id}/patbas_files/")
    assert response.status_code == 403


# =============================================================================
# =============================================================================
# ================================== Create ===================================
# =============================================================================
# =============================================================================


@pytest.mark.django_db
@pytest.mark.parametrize("user", ["hanich", "checker"], indirect=True)
@pytest.mark.parametrize("other_courseobject", ["program", "subject", "module", "exercise"], indirect=True)
def test_hanich_checker_create_not_permitted(
    drf: APIClient, user: CourseUser, other_courseobject: OtherCourseObject
) -> None:
    """
    Checkers and Hanichim cannot create objects
    """
    drf.force_authenticate(user=user)
    response = drf.post(f"/course/{other_courseobject.name}s/", {"name": "test"}, format="json")
    assert response.status_code == 403


@pytest.mark.django_db
def test_segel_create_program_not_permitted(drf: APIClient, segel: CourseUser, animal: CourseUser) -> None:
    """
    Segel cannot create programs
    """
    drf.force_authenticate(user=segel)
    response = drf.post(
        "/course/programs/",
        {"name": "test", "checkers_brief": None, "checker": animal.id, "permitted": []},
        format="json",
    )
    assert response.status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize("parent_courseobject", ["subject", "module", "exercise"], indirect=True)
def test_segel_create_permitted(drf: APIClient, segel: CourseUser, parent_courseobject: ParentCourseObject) -> None:
    """
    Segel cannot create objects in non-permitted
    """
    drf.force_authenticate(user=segel)
    request = {
        "name": "test",
        "symbol": "hi",
        "order": 1,
        f"parent_{parent_courseobject.parent.name}": parent_courseobject.parent.object.id,
        "patbas": "Never",
        "tags": [],
        "download": True,
        "preview": "Disabled",
        "autodone": False,
        "color": "#ffffff",
    }
    response = drf.post(
        f"/course/{parent_courseobject.child.name}s/",
        request,
        format="json",
    )
    assert response.status_code == 201


@pytest.mark.django_db
def test_admin_create_program(drf: APIClient, admin: CourseUser, animal: CourseUser) -> None:
    """
    Admin should be allowed to create program
    """
    load_tags()
    drf.force_authenticate(user=admin)
    response = drf.post(
        "/course/programs/",
        {
            "name": "קטן",
            "checker": animal.id,
            "permitted": [],
            "location": "קטן",
        },
        format="json",
    )
    assert response.status_code == 201


@pytest.mark.django_db
@pytest.mark.parametrize("parent_courseobject", ["subject", "module", "exercise"], indirect=True)
def test_admin_create_permitted(drf: APIClient, admin: CourseUser, parent_courseobject: ParentCourseObject) -> None:
    """
    Admin should be allowed to create everything
    """
    drf.force_authenticate(user=admin)
    response = drf.post(
        f"/course/{parent_courseobject.child.name}s/",
        {
            "name": "test",
            "symbol": "hi",
            "order": 1,
            "patbas": "Never",
            "download": True,
            "preview": "Disabled",
            "autodone": False,
            "tags": [],
            "color": "#ffffff",
            f"parent_{parent_courseobject.parent.name}": parent_courseobject.parent.other.id,
        },
        format="json",
    )
    assert response.status_code == 201


# =============================================================================
# =============================================================================
# ================================== Update ===================================
# =============================================================================
# =============================================================================


@pytest.mark.django_db
@pytest.mark.parametrize("parent_courseobject", ["subject", "module", "exercise"], indirect=True)
@pytest.mark.parametrize("user", ["hanich", "checker"], indirect=True)
def test_hanich_checker_update_not_permitted(
    drf: APIClient, user: CourseUser, parent_courseobject: ParentCourseObject
) -> None:
    """
    Hanich and checker should not be allowed to patch anything
    """
    drf.force_authenticate(user=user)
    response = drf.patch(
        f"/course/{parent_courseobject.child.name}s/{parent_courseobject.child.other.id}/",
        {
            "name": "testss",
            "order": 3,
            "patbas": "Never",
            "tags": [],
            "download": True,
            "preview": "Disabled",
            "autodone": False,
        },
        format="json",
    )
    assert response.status_code == 403
    response = drf.put(
        f"/course/{parent_courseobject.child.name}s/{parent_courseobject.child.other.id}/",
        {
            "name": "testss",
            "order": 3,
            "patbas": "Never",
            "tags": [],
            f"parent_{parent_courseobject.parent.name}": parent_courseobject.parent.object.id,
            "download": True,
            "preview": "Disabled",
            "autodone": False,
        },
        format="json",
    )
    assert response.status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize("parent_courseobject", ["subject", "module", "exercise"], indirect=True)
def test_segel_update_permitted(drf: APIClient, segel: CourseUser, parent_courseobject: ParentCourseObject) -> None:
    """
    Segel should be allowed to patch permitted
    """
    drf.force_authenticate(user=segel)
    response = drf.patch(
        f"/course/{parent_courseobject.child.name}s/{parent_courseobject.child.object.id}/",
        {
            "name": "testss",
            "order": 3,
            "symbol": "hi",
            "patbas": "Never",
            "tags": [],
            "download": True,
            "preview": "Disabled",
            "autodone": False,
            "color": "#ffffff",
        },
        format="json",
    )
    assert response.status_code == 200
    response = drf.put(
        f"/course/{parent_courseobject.child.name}s/{parent_courseobject.child.object.id}/",
        {
            "name": "testss",
            "order": 3,
            "symbol": "hi",
            "patbas": "Never",
            "tags": [],
            "download": True,
            "preview": "Disabled",
            "autodone": False,
            "color": "#ffffff",
            f"parent_{parent_courseobject.parent.name}": parent_courseobject.parent.object.id,
        },
        format="json",
    )
    assert response.status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("parent_courseobject", ["subject", "module", "exercise"], indirect=True)
def test_segel_update_parent(drf: APIClient, segel: CourseUser, parent_courseobject: ParentCourseObject) -> None:
    """
    Segel should be allowed to patch
    """
    drf.force_authenticate(user=segel)
    response = drf.patch(
        f"/course/{parent_courseobject.child.name}s/{parent_courseobject.child.object.id}/",
        {f"parent_{parent_courseobject.parent.name}": parent_courseobject.parent.object.id},
        format="json",
    )
    assert response.status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("parent_courseobject", ["subject", "module", "exercise"], indirect=True)
def test_admin_update_permitted(drf: APIClient, admin: CourseUser, parent_courseobject: ParentCourseObject) -> None:
    """
    Admin should be allowed to patch everything
    """
    drf.force_authenticate(user=admin)
    response = drf.patch(
        f"/course/{parent_courseobject.child.name}s/{parent_courseobject.child.other.id}/",
        {
            "name": "testss",
            "order": 3,
            "symbol": "hi",
            "patbas": "Never",
            "tags": [],
            "download": True,
            "preview": "Disabled",
            "autodone": False,
            "color": "#ffffff",
        },
        format="json",
    )
    assert response.status_code == 200
    assert parent_courseobject.child.type.objects.get(id=parent_courseobject.child.other.id).name == "testss"
    response = drf.put(
        f"/course/{parent_courseobject.child.name}s/{parent_courseobject.child.other.id}/",
        {
            "name": "testss1",
            "order": 3,
            "symbol": "hi",
            "patbas": "Never",
            "tags": [],
            "download": True,
            "preview": "Disabled",
            "autodone": False,
            "color": "#ffffff",
            f"parent_{parent_courseobject.parent.name}": parent_courseobject.parent.object.id,
        },
        format="json",
    )
    assert response.status_code == 200
    assert parent_courseobject.child.type.objects.get(id=parent_courseobject.child.other.id).name == "testss1"


@pytest.mark.django_db
def test_exercises_enabled_only(
    drf: APIClient, admin: CourseUser, exercise: Exercise, other_exercise: Exercise, module: Module
) -> None:
    queue = QueueFactory.create(module=module)
    item1 = QueueItemFactory.create(exercise=exercise, queue=queue, order=0)
    item2 = QueueItemFactory.create(exercise=other_exercise, queue=queue, order=1)
    # for mypy
    assert item1.exercise is not None
    assert item2.exercise is not None

    drf.force_authenticate(user=admin)
    response = drf.get(f"/course/exercises/?queue__id={queue.id}")
    assert response.status_code == 200
    response_json = response.json()
    assert len(response_json) == 2
    assert response_json[0]["id"] == item1.exercise.id
    assert response_json[1]["id"] == item2.exercise.id

    item1.enabled = False
    item1.save()

    response = drf.get(f"/course/exercises/?queue__id={queue.id}")
    assert response.status_code == 200
    response_json = response.json()
    assert len(response_json) == 1
    assert response_json[0]["id"] == item2.exercise.id

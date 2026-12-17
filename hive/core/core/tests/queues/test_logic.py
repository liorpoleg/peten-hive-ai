import pytest
from rest_framework.test import APIClient

from core.assignments.models import Assignment, AssignmentResponse, AssignmentResponseType, AssignmentStatus
from core.course.models import Exercise, Module
from core.management.models import Class, CourseUser
from core.management.tasks import internal_update_current_assignment_task
from core.queues.models import Queue, QueueItem, QueueRule
from core.tests.assignments.factories import ResponseContentFactory, ResponseFactory
from core.tests.queues.factories import QueueFactory, QueueItemFactory


@pytest.mark.django_db
def test_queue_order(module: Module, many_exercises: list[Exercise], many_more_exercises: list[Exercise]) -> None:
    """
    Test that in nested queues items are ordered correctly
    """

    module_queue_a = QueueFactory.create(module=module)
    module_queue_b = QueueFactory.create(module=module)

    for i, exercise in enumerate(many_more_exercises):
        QueueItemFactory.create(queue=module_queue_a, exercise=exercise, order=i)

    for i, exercise in enumerate(many_exercises):
        QueueItemFactory.create(queue=module_queue_b, exercise=exercise, order=i)

    queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=queue, nested_queue=module_queue_a, order=1)
    QueueItemFactory.create(queue=queue, nested_queue=module_queue_b, order=2)

    flattened = queue.flat()
    for i, exercise in enumerate(many_more_exercises + many_exercises):
        assert flattened[i].exercise == exercise


def create_response(assignment: Assignment, response_type: AssignmentResponseType) -> AssignmentResponse:
    response = ResponseFactory.create(thread=assignment, user=assignment.user, response_type=response_type)
    ResponseContentFactory.create(field=assignment.exercise.form_fields.all()[0], response=response)
    return response


@pytest.mark.django_db
def test_queue_delete(hanich: CourseUser, subject_queue: Queue, many_exercises: list[Exercise]) -> None:
    """
    Test that in nested queues, the exercise rule is used and not the queue rule
    """
    hanich.queue = subject_queue
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    first_assignment = hanich.current_assignment
    assert first_assignment is not None
    assert first_assignment.exercise == many_exercises[0]
    subject_queue.delete()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment is None


@pytest.mark.django_db
def test_queue_nested_rule(hanich: CourseUser, many_exercises: list[Exercise], module: Module) -> None:
    """
    Test that in nested queues, the exercise rule is used and not the queue rule
    """

    module_queue = QueueFactory.create(module=module)
    QueueItemFactory.create(
        queue=module_queue, exercise=many_exercises[0], order=1, queue_rule=QueueRule.WaitForSubmitted
    )

    queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=queue, nested_queue=module_queue, order=1, queue_rule=QueueRule.WaitForDone)
    QueueItemFactory.create(queue=queue, exercise=many_exercises[1], order=2)

    hanich.queue = queue
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    first_assignment = hanich.current_assignment
    assert first_assignment is not None
    assert first_assignment.exercise == many_exercises[0]
    create_response(first_assignment, AssignmentResponseType.Submission)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[1]


@pytest.mark.django_db
def test_enabled_disabled(
    module: Module,
    disabled_queue: Queue,
    module_queue: Queue,
    disabled_queueitem: QueueItem,
    hanich: CourseUser,
    many_exercises: list[Exercise],
) -> None:
    assert disabled_queue.queue_items.all()[0].nested_queue == module_queue
    assert disabled_queue.queue_items.all()[1].exercise == many_exercises[0]

    hanich.queue = disabled_queue
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[0]
    disabled_queueitem.enabled = True
    disabled_queueitem.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[1]
    disabled_queueitem.enabled = False
    disabled_queueitem.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[0]

    parent_queue = QueueFactory.create(module=module)
    item = QueueItemFactory.create(
        queue=parent_queue,
        nested_queue=disabled_queue,
        enabled=False,
        order=0,
        queue_rule=QueueRule.WaitForSubmitted,
    )

    parent_queue2 = QueueFactory.create(module=module)
    QueueItemFactory.create(
        queue=parent_queue2, nested_queue=parent_queue, order=0, queue_rule=QueueRule.WaitForSubmitted
    )

    hanich.queue = parent_queue2
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert not hanich.current_assignment

    item.enabled = True
    item.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment.exercise == many_exercises[0]

    item.enabled = False
    item.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert not hanich.current_assignment


@pytest.mark.django_db
def test_enabled_disabled_exercise(
    disabled_queue: Queue, disabled_queueitem_exercise: QueueItem, hanich: CourseUser, many_exercises: list[Exercise]
) -> None:
    items = disabled_queue.queue_items.all()
    assert items[0].exercise == many_exercises[1]
    assert items[1].exercise == many_exercises[0]

    hanich.queue = disabled_queue
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[0]
    disabled_queueitem_exercise.enabled = True
    disabled_queueitem_exercise.save()
    disabled_queue.refresh_from_db()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[1]
    disabled_queueitem_exercise.enabled = False
    disabled_queueitem_exercise.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[0]


@pytest.mark.django_db
def test_queue_rules_including_nested(subject_queue: Queue, hanich: CourseUser, many_exercises: list[Exercise]) -> None:
    hanich.queue = subject_queue
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    first_assignment = hanich.current_assignment
    assert first_assignment is not None
    assert first_assignment.exercise == many_exercises[0]
    create_response(first_assignment, AssignmentResponseType.Submission)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignment = hanich.current_assignment
    assert assignment == first_assignment
    create_response(first_assignment, AssignmentResponseType.WorkInProgress)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignment = hanich.current_assignment
    assert assignment == first_assignment
    create_response(first_assignment, AssignmentResponseType.AutoCheck)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignment = hanich.current_assignment
    assert assignment == first_assignment
    create_response(first_assignment, AssignmentResponseType.Redo)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignment = hanich.current_assignment
    assert assignment == first_assignment

    first_assignment.assignment_status = AssignmentStatus.Redo
    first_assignment.save()
    first_queue_item = subject_queue.queue_items.first()
    assert first_queue_item is not None
    first_queue_item.continue_on_redo = True
    first_queue_item.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignment = hanich.current_assignment
    assert assignment != first_assignment
    assert assignment is not None
    assert assignment.exercise == many_exercises[1]
    first_queue_item.continue_on_redo = False
    first_queue_item.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignment = hanich.current_assignment
    assert assignment == first_assignment

    response = create_response(first_assignment, AssignmentResponseType.Done)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    second_assignment = hanich.current_assignment
    assert second_assignment != first_assignment
    assert second_assignment is not None
    assert second_assignment.exercise == many_exercises[1]

    response.delete()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment == first_assignment

    create_response(first_assignment, AssignmentResponseType.Done)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    second_assignment = hanich.current_assignment
    assert second_assignment != first_assignment
    assert second_assignment.exercise == many_exercises[1]

    create_response(second_assignment, AssignmentResponseType.Submission)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignment = hanich.current_assignment
    assert assignment == second_assignment
    create_response(second_assignment, AssignmentResponseType.WorkInProgress)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignment = hanich.current_assignment
    assert assignment == second_assignment
    create_response(second_assignment, AssignmentResponseType.Redo)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignment = hanich.current_assignment
    assert assignment == second_assignment
    create_response(second_assignment, AssignmentResponseType.AutoCheck)

    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    third_assignment = hanich.current_assignment
    assert third_assignment != first_assignment
    assert third_assignment.exercise == many_exercises[2]

    create_response(third_assignment, AssignmentResponseType.WorkInProgress)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignment = hanich.current_assignment
    assert assignment == third_assignment
    create_response(third_assignment, AssignmentResponseType.Redo)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignment = hanich.current_assignment
    assert assignment == third_assignment
    create_response(third_assignment, AssignmentResponseType.Submission)

    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    fourth_assignment = hanich.current_assignment
    assert assignment != fourth_assignment
    assert fourth_assignment.exercise == many_exercises[3]

    create_response(first_assignment, AssignmentResponseType.Redo)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment == first_assignment
    create_response(first_assignment, AssignmentResponseType.Done)

    create_response(third_assignment, AssignmentResponseType.Redo)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment == third_assignment


@pytest.mark.django_db
def test_user_queue(hanich: CourseUser, many_exercises: list[Exercise], module: Module) -> None:
    general_queue = QueueFactory.create(
        module=module,
    )
    user_queue = QueueFactory.create(
        module=module,
    )
    QueueItemFactory.create(queue=general_queue, queue_rule=QueueRule.WaitForDone, exercise=many_exercises[0], order=1)
    QueueItemFactory.create(queue=user_queue, queue_rule=QueueRule.WaitForDone, exercise=many_exercises[1], order=1)
    hanich.queue = general_queue
    hanich.user_queue = user_queue
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    first_assignment = hanich.current_assignment
    assert first_assignment is not None
    assert first_assignment.exercise == many_exercises[0]
    create_response(first_assignment, AssignmentResponseType.Done)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    second_assignment = hanich.current_assignment
    assert second_assignment is not None
    assert second_assignment.exercise == many_exercises[1]
    create_response(first_assignment, AssignmentResponseType.Redo)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    first_assignment = hanich.current_assignment
    assert first_assignment is not None
    assert first_assignment.exercise == many_exercises[0]


@pytest.mark.django_db
def test_class_queue(
    drf: APIClient, admin: CourseUser, subject_queue: Queue, classroom: Class, hanich: CourseUser
) -> None:
    """
    Make sure queues can be assigned to classes
    """
    assert hanich in classroom.users.all()
    drf.force_authenticate(user=admin)
    drf.post(
        f"/management/classes/{classroom.id}/queue/",
        {
            "queue": subject_queue.id,
        },
        format="json",
    )
    hanich = CourseUser.objects.get(id=hanich.id)
    assert hanich.queue == subject_queue
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == subject_queue.queue_items.all()[0].exercise


@pytest.mark.django_db
def test_override_queue(hanich: CourseUser, many_exercises: list[Exercise], module: Module) -> None:
    class_queue = QueueFactory.create(module=module)
    override_queue = QueueFactory.create(module=module)
    user_queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=class_queue, queue_rule=QueueRule.WaitForDone, exercise=many_exercises[0], order=1)
    QueueItemFactory.create(queue=override_queue, queue_rule=QueueRule.WaitForDone, exercise=many_exercises[1], order=1)
    QueueItemFactory.create(queue=user_queue, queue_rule=QueueRule.WaitForDone, exercise=many_exercises[2], order=1)

    hanich.queue = class_queue
    hanich.override_queue = override_queue
    hanich.user_queue = user_queue
    hanich.disable_queue = False
    hanich.disable_user_queue = False
    hanich.save()

    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    first_assignment = hanich.current_assignment
    # override queue is chosen since it has "open" exercises
    assert first_assignment is not None
    assert first_assignment.exercise == many_exercises[1]

    create_response(first_assignment, AssignmentResponseType.Done)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    second_assignment = hanich.current_assignment
    # class queue is chosen since override queue is "finished"
    assert second_assignment is not None
    assert second_assignment.exercise == many_exercises[0]

    hanich.disable_queue = True
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    # class queue is disabled, so user queue should be chosen
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[2]

    hanich.disable_user_queue = True
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    # both class queue and user queue are disabled, override queue is "finished" - so no assignment should be est
    assert hanich.current_assignment is None

    # https://github.com/typeddjango/django-stubs/issues/2755
    hanich.disable_queue = False  # type: ignore[unreachable]
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    # class queue isn't disabled so it should be chosen
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[0]

    # cleanup for rest of tests
    hanich.disable_user_queue = False
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()

    create_response(second_assignment, AssignmentResponseType.Done)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    third_assignment = hanich.current_assignment
    # user queue is chosen since both override and class queues are "finished"
    assert third_assignment is not None
    assert third_assignment.exercise == many_exercises[2]

    create_response(third_assignment, AssignmentResponseType.Done)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    # all queues are "finished" - the hanich shouldn't have an assignment
    assert hanich.current_assignment is None

    create_response(second_assignment, AssignmentResponseType.Redo)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    # queue goes to first Redo assignment, even though it's in class queue and not override queue
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[0]

    create_response(first_assignment, AssignmentResponseType.Redo)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    # queue goes to first Redo assignment, which is now the override queue and not the class queue
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[1]

    hanich.override_queue = None
    hanich.disable_queue = True
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    # queue goes to first Redo assignment, which is class queue since disable_queue shouldn't be considered if override queue is none
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[0]


@pytest.mark.django_db
def test_choose_only_queue(hanich: CourseUser, choose_only_queue: Queue) -> None:
    hanich.queue = choose_only_queue
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert hanich.current_assignment_options.all()


@pytest.mark.django_db
def test_choose_queue(hanich: CourseUser, many_exercises: list[Exercise], choice_queue: Queue) -> None:
    hanich.queue = choice_queue
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignments = hanich.current_assignment_options.all()
    assert {a.exercise for a in assignments} == set(many_exercises[0:3])

    assert assignments[2].exercise == many_exercises[2]
    create_response(assignments[2], AssignmentResponseType.Done)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignments = hanich.current_assignment_options.all()
    assert {a.exercise for a in assignments} == {many_exercises[0], many_exercises[1], many_exercises[3]}

    QueueItemFactory.create(
        queue=choice_queue, queue_rule=QueueRule.WaitForSubmitted, exercise=many_exercises[4], order=0
    )
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignments = hanich.current_assignment_options.all()
    assert {a.exercise for a in assignments} == {many_exercises[4]}

    create_response(assignments[0], AssignmentResponseType.Done)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignments = hanich.current_assignment_options.all()
    assert {a.exercise for a in assignments} == {many_exercises[0], many_exercises[1], many_exercises[3]}

    create_response(assignments[0], AssignmentResponseType.Done)
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assignments = hanich.current_assignment_options.all()
    assert {a.exercise for a in assignments} == {many_exercises[0], many_exercises[1], many_exercises[3]}


@pytest.mark.django_db
def test_queue_nested_delete(hanich: CourseUser, many_exercises: list[Exercise], module: Module) -> None:
    """
    Test that deeply nested queues work, and that deleting a nested item works
    """

    a = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=a, exercise=many_exercises[0], order=0, queue_rule=QueueRule.WaitForSubmitted)

    b = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=b, nested_queue=a, order=0, queue_rule=QueueRule.WaitForSubmitted)

    c = QueueFactory.create(module=module)
    item = QueueItemFactory.create(queue=c, nested_queue=b, order=0, queue_rule=QueueRule.WaitForSubmitted)

    d = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=d, nested_queue=c, order=0, queue_rule=QueueRule.WaitForSubmitted)

    hanich.queue = d
    hanich.save()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    d.refresh_from_db()
    assert d.flat()[0].exercise == many_exercises[0]
    assert len(d.descendants.all()) == 4
    assert hanich.current_assignment is not None
    assert hanich.current_assignment.exercise == many_exercises[0]
    item.delete()
    internal_update_current_assignment_task()
    hanich.refresh_from_db()
    assert len(d.descendants.all()) == 2
    assert not d.flat()
    assert not hanich.current_assignment


@pytest.mark.django_db
def test_queue_nested_change(very_many_exercises: list[Exercise], module: Module) -> None:
    """
    Test that changing queue items in various nested scenarios properly updates closures.
    This includes:
    1. Changing from nested queue to exercise
    2. Deep nesting (3+ levels) changes
    3. Multiple items in the same queue
    4. Changing from one queue to another
    5. Changing between queues in deep nesting
    """
    # Test 1: Single level nesting - change to exercise
    nested_queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=nested_queue, exercise=very_many_exercises[0], order=0)

    parent_queue = QueueFactory.create(module=module)
    item = QueueItemFactory.create(queue=parent_queue, nested_queue=nested_queue, order=0)

    # Change to exercise
    item.exercise = very_many_exercises[1]
    item.nested_queue = None
    item.save()

    # Verify no ghost closures
    assert not parent_queue.descendants.filter(nested_queue=nested_queue).exists()

    # Test 2: Deep nesting (3 levels) - change middle to exercise
    level1_queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=level1_queue, exercise=very_many_exercises[2], order=0)

    level2_queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=level2_queue, nested_queue=level1_queue, order=0)

    level3_queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=level3_queue, nested_queue=level2_queue, order=0)

    # Change middle queue to exercise
    middle_item = level2_queue.queue_items.first()
    assert middle_item is not None
    middle_item.exercise = very_many_exercises[3]
    middle_item.nested_queue = None
    middle_item.save()

    # Verify no ghost closures at any level
    assert not level3_queue.descendants.filter(nested_queue=level1_queue).exists()

    # Test 3: Multiple items in same queue - change both to exercises
    multi_queue = QueueFactory.create(module=module)
    item1 = QueueItemFactory.create(queue=multi_queue, nested_queue=level1_queue, order=0)
    item2 = QueueItemFactory.create(queue=multi_queue, nested_queue=level2_queue, order=1)

    # Change one item to exercise
    item1.exercise = very_many_exercises[4]
    item1.nested_queue = None
    item1.save()

    # Verify only correct closures remain
    assert not multi_queue.descendants.filter(nested_queue=level1_queue).exists()
    assert multi_queue.descendants.filter(nested_queue=level2_queue).exists()

    # Change the other item to exercise
    item2.exercise = very_many_exercises[5]
    item2.nested_queue = None
    item2.save()

    # Verify all closures are cleaned up
    assert not multi_queue.descendants.filter(nested_queue=level1_queue).exists()
    assert not multi_queue.descendants.filter(nested_queue=level2_queue).exists()

    # Test 4: Simple queue-to-queue change
    source_queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=source_queue, exercise=very_many_exercises[6], order=0)

    target_queue = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=target_queue, exercise=very_many_exercises[7], order=0)

    parent_queue = QueueFactory.create(module=module)
    item = QueueItemFactory.create(queue=parent_queue, nested_queue=source_queue, order=0)

    # Verify initial state
    assert parent_queue.descendants.filter(nested_queue=source_queue).exists()
    assert not parent_queue.descendants.filter(nested_queue=target_queue).exists()

    # Change from source_queue to target_queue
    item.nested_queue = target_queue
    item.save()

    # Verify old closures are removed and new ones are created
    assert not parent_queue.descendants.filter(nested_queue=source_queue).exists()
    assert parent_queue.descendants.filter(nested_queue=target_queue).exists()

    # Test 5: Deep nested queue-to-queue change
    deep_child = QueueFactory.create(module=module)
    deep_item = QueueItemFactory.create(queue=deep_child, nested_queue=source_queue, order=0)

    # Create a chain of queues
    chain_queue1 = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=chain_queue1, nested_queue=deep_child, order=0)

    chain_queue2 = QueueFactory.create(module=module)
    QueueItemFactory.create(queue=chain_queue2, nested_queue=chain_queue1, order=0)

    # Change the nested queue in the deep parent
    deep_item.nested_queue = target_queue
    deep_item.save()

    # Verify closures are updated correctly at all levels
    assert not chain_queue2.descendants.filter(nested_queue=source_queue).exists()
    assert chain_queue2.descendants.filter(nested_queue=target_queue).exists()
    assert chain_queue2.descendants.filter(nested_queue=deep_child).exists()
    assert chain_queue2.descendants.filter(nested_queue=chain_queue1).exists()


@pytest.mark.django_db
def test_queue_item_management(
    drf: APIClient, admin: CourseUser, module: Module, many_exercises: list[Exercise]
) -> None:
    """
    Test adding and removing items from queues using the API
    """
    # Create a queue
    queue = QueueFactory.create(module=module)

    # Authenticate as admin
    drf.force_authenticate(user=admin)

    # Add an exercise to the queue
    response = drf.post(
        f"/queues/{queue.id}/items/",
        {
            "set_exercise_id": many_exercises[0].id,
            "order": 0,
            "queue_rule": QueueRule.WaitForDone,
            "set_nested_queue_id": None,
            "set_module_id": None,
            "set_tags_id": [],
            "enabled": True,
        },
        format="json",
    )
    assert response.status_code == 201
    queue_item_id = response.data["id"]

    # Verify the item was added
    queue.refresh_from_db()
    assert queue.queue_items.count() == 1
    queue_item = queue.queue_items.first()
    assert queue_item is not None
    assert queue_item.exercise == many_exercises[0]

    # Add another exercise
    response = drf.post(
        f"/queues/{queue.id}/items/",
        {
            "set_exercise_id": many_exercises[1].id,
            "order": 1,
            "queue_rule": QueueRule.WaitForDone,
            "set_nested_queue_id": None,
            "set_module_id": None,
            "set_tags_id": [],
            "enabled": True,
        },
        format="json",
    )
    assert response.status_code == 201

    # Verify both items are in the queue
    queue.refresh_from_db()
    assert queue.queue_items.count() == 2
    assert {item.exercise for item in queue.queue_items.all()} == {many_exercises[0], many_exercises[1]}

    # Remove the first item
    response = drf.delete(f"/queues/{queue.id}/items/{queue_item_id}/")
    assert response.status_code == 204

    # Verify the item was removed
    queue.refresh_from_db()
    assert queue.queue_items.count() == 1

    queue_item = queue.queue_items.first()
    assert queue_item is not None
    assert queue_item.exercise == many_exercises[1]


@pytest.mark.django_db
def test_delete_middle_queue_item(drf: APIClient, admin: CourseUser, module: Module, exercises: list[Exercise]) -> None:
    queue = QueueFactory.create(module=module)

    drf.force_authenticate(user=admin)

    for index, exercise in enumerate(exercises):
        response = drf.post(
            f"/queues/{queue.id}/items/",
            {
                "set_exercise_id": exercise.id,
                "order": index,
                "queue_rule": QueueRule.WaitForDone,
                "set_nested_queue_id": None,
                "set_module_id": None,
                "set_tags_id": [],
                "enabled": True,
            },
            format="json",
        )
        assert response.status_code == 201

    middle_queue_item = QueueItem.objects.get(exercise=exercises[1])

    delete_response = drf.delete(f"/queues/{queue.id}/items/{middle_queue_item.id}/")
    assert delete_response.status_code == 204
    assert list(queue.queue_items.values_list("exercise_id", "order")) == [(exercises[0].id, 0), (exercises[2].id, 1)]

    last_queue_item = QueueItem.objects.get(exercise=exercises[2])

    move_response = drf.post(
        f"/queues/{queue.id}/items/{last_queue_item.id}/move/",
        {"new_order": 0},
        format="json",
    )
    assert move_response.status_code == 200
    assert list(queue.queue_items.values_list("exercise_id", "order")) == [(exercises[2].id, 0), (exercises[0].id, 1)]


@pytest.mark.django_db
def test_expand_nested_queue(module: Module, exercises: list[Exercise]) -> None:
    queue = QueueFactory.create(module=module)

    nested = QueueFactory.create(module=module)
    for i, item in enumerate(exercises):
        QueueItemFactory.create(queue=nested, exercise=item, order=i)

    nested_queue_item = QueueItemFactory.create(queue=queue, nested_queue=nested, order=0)

    nested_queue_item.expand()

    assert list(queue.queue_items.values_list("order", flat=True)) == list(range(len(exercises)))

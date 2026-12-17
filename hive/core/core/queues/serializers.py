from typing import Any

from django.db import transaction
from django.db.models.signals import post_save
from rest_framework.serializers import (
    CharField,
    IntegerField,
    ModelSerializer,
    PrimaryKeyRelatedField,
    SerializerMethodField,
    SlugRelatedField,
    ValidationError,
)
from rest_framework.validators import UniqueTogetherValidator

from core.api.fields import IntegerChoiceField
from core.api.serializers import ClearanceSerializer, create_get_attr
from core.course.fs import DiskLoadingError, exercise_from_path, module_from_path
from core.course.models import Exercise, Module, Program
from core.course.serializers import ExerciseSerializer
from core.queues.models import Queue, QueueClosure, QueueItem, QueueRule
from core.tags.models import Tag


class DuplicateQueueSerializer(ModelSerializer[Queue]):
    class Meta:
        model = Queue
        fields = [
            "name",
            "module",
            "user",
        ]
        validators = [
            UniqueTogetherValidator(
                queryset=Queue.objects.all(),
                fields=["name", "module", "user"],
                message="Queue name must be unique.",
            ),
        ]


class QueueHanich(ModelSerializer[Queue]):
    class Meta:
        model = Queue
        fields: list[str] = []


class QueueChecker(QueueHanich):
    class Meta(QueueHanich.Meta):
        fields = [
            "id",
            "name",
            "description",
            "module",
        ]


class QueueSegel(QueueChecker):
    module_order: str = SlugRelatedField(slug_field="order", source="module", read_only=True, allow_null=True)  # type: ignore[assignment]
    module_name: str = SlugRelatedField(slug_field="name", source="module", read_only=True, allow_null=True)  # type: ignore[assignment]
    subject_symbol: str = SlugRelatedField(
        slug_field="symbol", source="module.parent_subject", read_only=True, allow_null=True
    )  # type: ignore[assignment]
    subject_name: str = SlugRelatedField(
        slug_field="name", source="module.parent_subject", read_only=True, allow_null=True
    )  # type: ignore[assignment]
    subject_color: str = SlugRelatedField(
        slug_field="color", source="module.parent_subject", read_only=True, allow_null=True
    )  # type: ignore[assignment]
    subject_id: int = SlugRelatedField(slug_field="id", source="module.parent_subject", read_only=True, allow_null=True)  # type: ignore[assignment]
    user_name = SerializerMethodField()
    program_id = SerializerMethodField()
    program_name = SerializerMethodField()

    class Meta(QueueChecker.Meta):
        fields = [
            *QueueChecker.Meta.fields,
            "user",
            "user_id",
            "user_name",
            "subject_id",
            "subject_name",
            "subject_color",
            "subject_symbol",
            "module_id",
            "module_name",
            "module_order",
            "program_id",
            "program_name",
        ]
        validators = [
            UniqueTogetherValidator(
                queryset=Queue.objects.all(),
                fields=["name", "module", "user"],
                message="Queue name must be unique.",
            ),
        ]

    def get_user_name(self, obj: Queue) -> str | None:
        if obj.user:
            return obj.user.display_name(self.context["request"].user)
        return None

    def _get_program(self, obj: Queue) -> Program:
        if obj.user and obj.user.program:
            return obj.user.program
        if obj.module:
            return obj.module.program
        raise ValidationError("Queue does not belong to a valid object")

    def get_program_id(self, obj: Queue) -> int:
        return self._get_program(obj).id

    def get_program_name(self, obj: Queue) -> str:
        return self._get_program(obj).name


QueueSerializer = ClearanceSerializer("QueueSerializer", hanich=QueueHanich, checker=QueueChecker, segel=QueueSegel)


class QueueItemHanich(ModelSerializer[QueueItem]):
    class Meta:
        model = QueueItem
        fields = ["queue"]  # This is needed because this is used in nested serializer which injects this...


class QueueItemSegel(QueueItemHanich):
    exercise = ExerciseSerializer.Segel(read_only=True, allow_null=True)
    nested_queue = QueueSerializer.Segel(read_only=True, allow_null=True)
    set_exercise_id = PrimaryKeyRelatedField(
        write_only=True,
        source="exercise",
        queryset=Exercise.objects.all(),
        allow_null=True,
    )
    set_nested_queue_id = PrimaryKeyRelatedField(
        write_only=True,
        source="nested_queue",
        queryset=Queue.objects.all(),
        allow_null=True,
    )
    set_module_id = PrimaryKeyRelatedField(
        write_only=True,
        source="module",
        queryset=Module.objects.all(),
        allow_null=True,
    )
    set_tags_id = PrimaryKeyRelatedField(
        write_only=True,
        source="tags",
        queryset=Tag.objects.all(),
        allow_null=True,
        many=True,
    )
    queue_rule = IntegerChoiceField(choices=QueueRule)

    class Meta(QueueItemHanich.Meta):
        fields = [
            *QueueItemHanich.Meta.fields,
            "id",
            "order",
            "exercise",
            "set_exercise_id",
            "set_nested_queue_id",
            "set_module_id",
            "nested_queue",
            "queue_rule",
            "continue_on_redo",
            "enabled",
            "set_tags_id",
        ]

    def get_unique_together_validators(self) -> list[UniqueTogetherValidator]:
        """
        Ignore the unique together validator for queue and order
        On creation, we manually re-order items to make room at the requested index.
        When updating, we don't allow changing the order from here - a special endpoint is used for that (see below)
        """
        validators = super().get_unique_together_validators()
        return [v for v in validators if v.fields != ("queue", "order")]

    # A queueitem can either be an exercise or a queue, and nesting cannot recurse
    def validate(self, attrs: Any) -> Any:
        get_attr = create_get_attr(self.instance, attrs)

        exercise = get_attr("exercise")
        nested_queue = get_attr("nested_queue")
        module = get_attr("module")
        tags = get_attr("tags")
        queue = get_attr("queue")

        if self.instance and hasattr(self.instance, "order") and self.instance.order != attrs["order"]:
            raise ValidationError("Order can only be changed using the move endpoint")
        if self.instance and (module or tags):
            raise ValidationError("Module and/or tag filter cannot be set on existing items")
        if tags and not module:
            raise ValidationError("Tags can only be selected when adding a module")
        if sum(x is not None for x in [exercise, nested_queue, module]) != 1:
            raise ValidationError("A queue item must be exactly one of exercise, module or a nested queue")
        if queue and queue.module and nested_queue and nested_queue.user:
            raise ValidationError("User queues cannot be nested in module queues")

        return attrs

    def update(self, instance: QueueItem, validated_data: Any) -> QueueItem:
        """Updates a queue item"""
        # Remove module and tags when updating
        validated_data.pop("module", None)
        validated_data.pop("tags", None)
        return super().update(instance, validated_data)

    def create(self, validated_data: Any) -> QueueItem:
        """Creates a queue item"""
        nested_module = validated_data.pop("module", None)
        tags = validated_data.pop("tags", None)

        # We are adding a single exercise
        if not nested_module:
            return self._create_single_exercise(validated_data)

        # We are adding all exercises from a module
        return self._create_module(validated_data, nested_module, tags)

    @transaction.atomic  # To roll back moving items if anything fails
    def _create_single_exercise(self, validated_data: Any) -> QueueItem:
        """Adds a single exercise to the queue"""
        validated_data["queue"].make_room(validated_data["order"], 1)
        return super().create(validated_data)

    @transaction.atomic  # To roll back moving items if anything fails
    def _create_module(self, validated_data: Any, nested_module: Module, tags: list[Tag]) -> QueueItem:
        """Adds all exercises from a module to the queue, optionally filtered by tags"""
        # Filter all exercises for this module, and also by tags if provided
        exercises = Exercise.objects.filter(parent_module=nested_module)
        if tags:
            exercises = exercises.filter(tags__in=tags)

        # Make room for the exercises
        validated_data["queue"].make_room(validated_data["order"], len(exercises))

        # Create the items
        items = QueueItem.objects.bulk_create(
            [
                QueueItem(
                    queue=validated_data["queue"],
                    queue_rule=validated_data["queue_rule"],
                    exercise=exercise,
                    order=validated_data["order"] + i,
                    enabled=validated_data["enabled"],
                )
                for i, exercise in enumerate(exercises)
            ],
        )
        if len(items) == 0:
            raise ValidationError("The module and tags provided did not match any exercises")

        # Signal that our queue was updated.
        post_save.send(Queue, instance=validated_data["queue"])
        return items[0]


QueueItemSerializer = ClearanceSerializer("QueueItemSerializer", hanich=QueueItemHanich, segel=QueueItemSegel)


class QueueItemMoveSerializer(ModelSerializer[QueueItem]):
    """
    Special serializer for moving a queue item to a new position, allowing only reordering.
    This is done to handle the complex reordering logic, splitting it from the general updating logic.
    """

    new_order = IntegerField(write_only=True)

    class Meta:
        model = QueueItem
        fields = ["new_order"]

    @transaction.atomic
    def update(self, instance: QueueItem, validated_data: Any) -> QueueItem:
        """Move a queue item to a new position, reordering other items as needed."""

        # If the item is already in the new position, do nothing
        if instance.order == validated_data["new_order"]:
            return instance

        # Get all items and reorder them
        items = list(instance.queue.queue_items.order_by("order").only("id", "order"))
        moved_item = items.pop(instance.order)
        items.insert(validated_data["new_order"], moved_item)
        for i, item in enumerate(items):
            item.order = i

        # Update all orders
        QueueItem.objects.bulk_update(items, ["order"])

        # Update closures and send signal
        QueueClosure.update_closures(items, instance.queue)
        post_save.send(Queue, instance=instance.queue)

        # Get the updated instance
        instance.refresh_from_db()
        return instance


class QueueItemDiskSerializer(ModelSerializer[QueueItem]):
    exercise_name: str = SlugRelatedField(slug_field="logical_path", source="exercise", read_only=True)  # type: ignore[assignment]
    nested_queue_name: str = SlugRelatedField(slug_field="name", source="nested_queue", read_only=True)  # type: ignore[assignment]
    nested_queue_location: str = SlugRelatedField(
        slug_field="logical_path", source="nested_queue.module", read_only=True, allow_null=True
    )  # type: ignore[assignment]
    queue_rule = IntegerChoiceField(choices=QueueRule)

    class Meta:
        model = QueueItem
        fields = [
            "queue_rule",
            "continue_on_redo",
            "exercise_name",
            "nested_queue_name",
            "nested_queue_location",
            "enabled",
        ]


class QueueDiskSerializer(ModelSerializer[Queue]):
    queue_items = QueueItemDiskSerializer(many=True)

    class Meta:
        model = Queue
        fields = ["queue_items", "name", "description"]


class QueueItemDiskDeserializer(ModelSerializer[QueueItem]):
    exercise_name = CharField(allow_null=True)
    nested_queue_name = CharField(allow_null=True, required=False)
    nested_queue_location = CharField(allow_null=True, required=False)
    queue_rule = IntegerChoiceField(choices=QueueRule)

    def create(self, validated_data: Any) -> QueueItem:
        exercise_location = validated_data.pop("exercise_name", None)
        nested_queue_name = validated_data.pop("nested_queue_name", None)
        nested_queue_location = validated_data.pop("nested_queue_location", None)

        if nested_queue_name and nested_queue_location and exercise_location:
            raise ValidationError("Trying to load queue with both nested and exercise")

        if not nested_queue_name and not nested_queue_location and not exercise_location:
            raise ValidationError("Trying to load without nested or exercise")

        if nested_queue_name and nested_queue_location:
            parent_module = module_from_path(nested_queue_location)
            try:
                validated_data["nested_queue"], _ = parent_module.queues.get_or_create(name=nested_queue_name)
            except Queue.DoesNotExist:
                raise DiskLoadingError(f"No such queue {nested_queue_location}/{nested_queue_name}") from None

        if exercise_location:
            exercise = exercise_from_path(exercise_location)
            validated_data["exercise"] = exercise
        return QueueItem.objects.create(**validated_data)

    class Meta:
        model = QueueItem
        fields = [
            "queue",
            "queue_rule",
            "continue_on_redo",
            "exercise_name",
            "nested_queue_name",
            "nested_queue_location",
            "enabled",
            "order",  # This is not read from disk, but injected bu the QueueDiskDeserializer
        ]
        extra_kwargs = {
            "queue": {"write_only": True, "required": False},
            "exercise_name": {"write_only": True, "required": False},
            "nested_queue_name": {"write_only": True, "required": False},
            "nested_queue_location": {"write_only": True, "required": False},
            "order": {"write_only": True, "required": False},
        }

    def get_unique_together_validators(self) -> list[UniqueTogetherValidator]:
        """
        Ignore the unique together validator for queue and order, as order is going to be overridden by the QueueDiskDeserializer
        """
        validators = super().get_unique_together_validators()
        return [v for v in validators if v.fields != ("queue", "order")]


class QueueDiskDeserializer(ModelSerializer[Queue]):
    queue_items = QueueItemDiskDeserializer(many=True)
    description = CharField(max_length=150, default="", allow_blank=True, allow_null=True)

    def create(self, validated_data: Any) -> Queue:
        items = validated_data.pop("queue_items", [])
        module = validated_data["module"]
        name = validated_data["name"]
        queue, _ = Queue.objects.get_or_create(name=name, module=module, defaults=validated_data)
        if "description" in validated_data:
            queue.description = validated_data["description"]

        patched_items = [{"queue": queue.pk, "order": i, **item} for i, item in enumerate(items)]

        serializer = QueueItemDiskDeserializer(data=patched_items, many=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        queue.save()
        return queue

    class Meta:
        model = Queue
        fields = [
            "queue_items",
            "name",
            "description",
            "module",
        ]
        extra_kwargs = {"module": {"write_only": True}}

    def validate_description(self, value: str | None) -> str:
        return value or ""

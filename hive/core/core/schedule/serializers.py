from typing import Any, TypedDict

from rest_framework.exceptions import ValidationError
from rest_framework.fields import DateTimeField, DictField, ListField
from rest_framework.relations import PrimaryKeyRelatedField
from rest_framework.serializers import (
    BooleanField,
    CharField,
    ModelSerializer,
    Serializer,
    SerializerMethodField,
    SlugRelatedField,
)

from core.api.serializers import ClearanceSerializer, UUIDModelSerializer, create_get_attr
from core.course.fs import DiskLoadingError, module_from_path
from core.course.models import Module
from core.management.models import Class, ClassType, Clearance, CourseUser
from core.management.serializers import ClassSegel
from core.queues.models import Queue
from core.queues.serializers import QueueSegel
from core.schedule.models import (
    Event,
    EventAttendee,
    EventCategory,
    EventInstructor,
    EventTag,
    EventTagging,
    Lesson,
    LessonRule,
)


class DailyReviewSerializer(Serializer[Any]):
    date = DateTimeField(required=True)
    show_lesson_names = BooleanField(required=True)


class LessonSerializerHanich(UUIDModelSerializer[Lesson]):
    class Meta:
        model = Lesson
        fields: list[str] = []


class LessonSerializerSegel(LessonSerializerHanich):
    module_id = PrimaryKeyRelatedField(source="module", queryset=Module.objects.all())
    module_order: str = SlugRelatedField(slug_field="order", source="module", read_only=True)  # type: ignore[assignment]
    module_name: str = SlugRelatedField(slug_field="name", source="module", read_only=True)  # type: ignore[assignment]
    subject_symbol: str = SlugRelatedField(slug_field="symbol", source="module.parent_subject", read_only=True)  # type: ignore[assignment]
    subject_name: str = SlugRelatedField(slug_field="name", source="module.parent_subject", read_only=True)  # type: ignore[assignment]
    program_name: str = SlugRelatedField(
        slug_field="name", source="module.parent_subject.parent_program", read_only=True
    )  # type: ignore[assignment]

    class Meta(LessonSerializerHanich.Meta):
        fields = [
            "id",
            "name",
            "module_id",
            "module_order",
            "module_name",
            "subject_symbol",
            "subject_name",
            "program_name",
            "description",
        ]

    def validate(self, attrs: Any) -> Any:
        get_attr = create_get_attr(self.instance, attrs)
        module = get_attr("module")
        if (
            Lesson.objects.filter(
                module__parent_subject=module.parent_subject,
                name__iexact=get_attr("name"),
            )
            .exclude(id=get_attr("id"))
            .exists()
        ):
            raise ValidationError("Lesson name must be unique")

        return attrs

    def create(self, validated_data: Any) -> Lesson:
        validated_data["subject"] = validated_data["module"].parent_subject
        return super().create(validated_data)


LessonSerializer = ClearanceSerializer("LessonSerializer", hanich=LessonSerializerHanich, segel=LessonSerializerSegel)


class LessonRuleSerializerHanich(ModelSerializer[LessonRule]):
    class Meta:
        model = LessonRule
        fields: list[str] = []


class LessonRuleSerializerSegel(LessonRuleSerializerHanich):
    queue_data = QueueSegel(read_only=True, source="queue", allow_null=True)
    student_groups_data = ClassSegel(read_only=True, source="student_groups", allow_null=True, many=True)

    class Meta(LessonRuleSerializerHanich.Meta):
        fields = ["id", "lesson", "parent_rule", "student_groups", "queue", "queue_data", "student_groups_data"]

    def validate_student_groups(self, value: list[Class]) -> list[Class]:
        for obj in value:
            if obj.type != ClassType.StudentGroup:
                raise ValidationError("Rooms cannot be added to a lesson rules")
        return value

    def validate_queue(self, value: Queue) -> Queue:
        if value and not value.module:
            raise ValidationError("User queues cannot be added to a lesson rule")
        return value


LessonRuleSerializer = ClearanceSerializer(
    "LessonRuleSerializer",
    hanich=LessonRuleSerializerHanich,
    segel=LessonRuleSerializerSegel,
)


class LessonRuleDiskSerializer(ModelSerializer[LessonRule]):
    child_rules = SerializerMethodField()
    queue_name: str = SlugRelatedField(slug_field="name", source="queue", read_only=True)  # type: ignore[assignment]
    queue_location: str = SlugRelatedField(slug_field="module.logical_path", source="queue", read_only=True)  # type: ignore[assignment]
    student_groups: str = SlugRelatedField(slug_field="name", read_only=True, many=True)  # type: ignore[assignment]

    def get_child_rules(self, obj: LessonRule) -> list[dict[str, Any]]:
        if obj.child_rules:
            return LessonRuleDiskSerializer(obj.child_rules, many=True).data  # type: ignore[return-value]
        return []

    class Meta:
        model = LessonRule
        fields = ["student_groups", "queue_name", "queue_location", "child_rules"]


class LessonRuleDiskDeserializer(ModelSerializer[LessonRule]):
    queue_name = CharField(allow_null=True)
    queue_location = CharField(allow_null=True)
    child_rules = ListField(child=DictField(), required=False)
    student_groups = ListField(child=CharField(allow_null=True), required=False)

    def create(self, validated_data: Any) -> LessonRule:
        queue_name = validated_data.pop("queue_name", None)
        queue_location = validated_data.pop("queue_location", None)
        child_rules = validated_data.pop("child_rules", [])
        student_groups = validated_data.pop("student_groups", [])

        if queue_name and queue_location:
            module = module_from_path(queue_location)
            try:
                validated_data["queue"] = module.queues.get(name=queue_name)
            except Queue.DoesNotExist:
                raise DiskLoadingError(
                    f"Failed to load lesson, queue {queue_location}/{queue_name} does not exist"
                ) from None

        lesson_rule = LessonRule.objects.create(**validated_data)
        lesson_id = validated_data["lesson"].id

        for child_rule in child_rules:
            child_rule_serializer = LessonRuleDiskDeserializer(data={**child_rule, "lesson": lesson_id})
            if child_rule_serializer.is_valid():
                lesson_rule.child_rules.add(child_rule_serializer.save())

        lesson_rule.student_groups.set(Class.objects.filter(name__in=student_groups))

        return lesson_rule

    class Meta:
        model = LessonRule
        fields = ["lesson", "student_groups", "queue_name", "queue_location", "student_groups", "child_rules"]


class LessonDiskSerializer(ModelSerializer[Lesson]):
    rules = SerializerMethodField()

    class Meta:
        model = Lesson
        fields = ["rules", "name", "description"]

    def get_rules(self, obj: Lesson) -> Any:
        rules = obj.rules.filter(parent_rule__isnull=True)
        serializer = LessonRuleDiskSerializer(instance=rules, many=True)
        return serializer.data


class LessonDiskDeserializer(ModelSerializer[Lesson]):
    rules = ListField(child=DictField(), required=False)
    description = CharField(allow_blank=True, allow_null=True, default="")

    class Meta:
        model = Lesson
        fields = ["rules", "name", "module", "description"]

    def create(self, validated_data: Any) -> Lesson:
        rules = validated_data.pop("rules", [])

        validated_data["subject"] = validated_data["module"].parent_subject

        lesson = Lesson.objects.create(**validated_data)

        for rule in rules:
            rule_serializer = LessonRuleDiskDeserializer(data={**rule, "lesson": lesson.id})
            if rule_serializer.is_valid(raise_exception=True):
                lesson.rules.add(rule_serializer.save())

        return lesson

    def validate_description(self, value: str | None) -> str:
        return value or ""


class EventCategoryDiskSerializer(ModelSerializer[EventCategory]):
    class Meta:
        model = EventCategory
        fields = [
            "name",
            "color",
            "students_see_subject",
            "visible_to_students",
            "has_lesson",
            "hide_details_in_review",
        ]


class EventTagDiskSerializer(ModelSerializer[EventTag]):
    class Meta:
        model = EventTag
        fields = ["name", "color"]


class EventCategoryHanich(UUIDModelSerializer[EventCategory]):
    class Meta:
        model = EventCategory
        fields: list[str] = []


class EventCategorySegel(EventCategoryHanich):
    class Meta(EventCategoryHanich.Meta):
        fields = [
            "id",
            "name",
            "color",
            "students_see_subject",
            "visible_to_students",
            "has_lesson",
            "hide_details_in_review",
        ]

    def validate(self, attrs: Any) -> Any:
        get_attr = create_get_attr(self.instance, attrs)
        if get_attr("students_see_subject") and not get_attr("has_lesson"):
            raise ValidationError({"students_see_subject": "Can only be true when has_lesson is true."})
        return attrs


EventCategorySerializer = ClearanceSerializer(
    "EventCategorySerializer", hanich=EventCategoryHanich, segel=EventCategorySegel
)


class Attendee(TypedDict):
    description: str | None
    name: str
    id: int


class EventHanich(UUIDModelSerializer[Event]):
    class Meta:
        model = Event
        fields: list[str] = []


class EventSegel(EventHanich):
    description = CharField(allow_blank=True, allow_null=True, default="")

    category_id = PrimaryKeyRelatedField(
        source="category", queryset=EventCategory.objects.all(), required=False, allow_null=True
    )
    room_id = PrimaryKeyRelatedField(
        source="room", queryset=Class.objects.filter(type=ClassType.Room), required=False, allow_null=True
    )
    lesson_id = PrimaryKeyRelatedField(source="lesson", queryset=Lesson.objects.all(), required=False, allow_null=True)
    attendees = SerializerMethodField()
    color = SerializerMethodField()
    category_name = SlugRelatedField(slug_field="name", source="category", read_only=True)  # type: ignore[var-annotated]

    class Meta(EventHanich.Meta):
        fields = [
            "id",
            "title",
            "start",
            "end",
            "category_id",
            "room_id",
            "lesson_id",
            "attendees",
            "hidden_from_students",
            "locked",
            "description",
            "color",
            "category_name",
        ]
        read_only_fields = ["color", "category_name"]

    def validate_description(self, value: str | None) -> str:
        return value or ""

    def validate(self, attrs: Any) -> Any:
        get_attr = create_get_attr(self.instance, attrs)
        category = get_attr("category")
        lesson = get_attr("lesson")
        title = get_attr("title")

        # If category is for lessons, a lesson is required
        if category and category.has_lesson and not lesson:
            raise ValidationError({"lesson_id": "A lesson is required for this category."})

        # If category is not for lessons, a lesson cannot be set
        if category and not category.has_lesson and lesson:
            raise ValidationError({"lesson_id": "A lesson cannot be set for this category."})

        if category and category.has_lesson and title:
            raise ValidationError({"title": "A title cannot be set for this category."})

        return attrs

    def get_attendees(self, obj: Event) -> list[Attendee]:
        return [{"id": a.id, "name": a.name, "description": a.description} for a in obj.attendees.all()]

    def get_color(self, obj: Event) -> str:
        subject_color = obj.subject.color if obj.subject and obj.subject.color else None
        category_color = obj.category.color if obj.category and obj.category.color else None
        return subject_color if subject_color else category_color if category_color else "secondary.main"


EventSerializer = ClearanceSerializer("EventSerializer", hanich=EventHanich, segel=EventSegel)


class EventAttendeeHanich(UUIDModelSerializer[EventAttendee]):
    class Meta:
        model = EventAttendee
        fields: list[str] = []


class EventAttendeeSegel(EventAttendeeHanich):
    event_id = PrimaryKeyRelatedField(source="event", queryset=Event.objects.all())
    attendee_class_id = PrimaryKeyRelatedField(source="attendee_class", queryset=Class.objects.all())

    class Meta(EventAttendeeHanich.Meta):
        fields = ["id", "event_id", "attendee_class_id"]


EventAttendeeSerializer = ClearanceSerializer(
    "EventAttendeeSerializer", hanich=EventAttendeeHanich, segel=EventAttendeeSegel
)


class EventInstructorHanich(UUIDModelSerializer[EventInstructor]):
    class Meta:
        model = EventInstructor
        fields: list[str] = []


class EventInstructorSegel(EventInstructorHanich):
    event_id = PrimaryKeyRelatedField(source="event", queryset=Event.objects.all())
    instructor_id = PrimaryKeyRelatedField(source="instructor", queryset=CourseUser.objects.all())

    class Meta(EventInstructorHanich.Meta):
        fields = ["id", "event_id", "instructor_id"]

    def validate_instructor_id(self, value: CourseUser) -> CourseUser:
        if value.clearance < Clearance.Checker:
            raise ValidationError("Instructor must have at least Checker clearance.")
        return value


EventInstructorSerializer = ClearanceSerializer(
    "EventInstructorSerializer", hanich=EventInstructorHanich, segel=EventInstructorSegel
)


class EventTagHanich(UUIDModelSerializer[EventTag]):
    class Meta:
        model = EventTag
        fields: list[str] = []


class EventTagSegel(EventTagHanich):
    class Meta(EventTagHanich.Meta):
        fields = ["id", "name", "color"]


EventTagSerializer = ClearanceSerializer("EventTagSerializer", hanich=EventTagHanich, segel=EventTagSegel)


class EventTaggingHanich(UUIDModelSerializer[EventTagging]):
    class Meta:
        model = EventTagging
        fields: list[str] = []


class EventTaggingSegel(EventTaggingHanich):
    event_id = PrimaryKeyRelatedField(source="event", queryset=Event.objects.all())
    tag_id = PrimaryKeyRelatedField(source="tag", queryset=EventTag.objects.all())

    class Meta(EventTaggingHanich.Meta):
        fields = ["id", "event_id", "tag_id"]


EventTaggingSerializer = ClearanceSerializer(
    "EventTaggingSerializer", hanich=EventTaggingHanich, segel=EventTaggingSegel
)

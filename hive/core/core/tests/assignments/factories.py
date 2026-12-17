from __future__ import annotations

import factory

from core.assignments.models import (
    Assignment,
    AssignmentResponse,
    AssignmentResponseContent,
    AssignmentResponseType,
    AssignmentStatus,
)


class AssignmentFactory(factory.django.DjangoModelFactory[Assignment]):
    assignment_status: factory.Faker[Assignment, AssignmentStatus] = factory.Faker(
        "random_element", elements=AssignmentStatus
    )

    class Meta:
        model = "assignments.Assignment"


class ResponseContentFactory(factory.django.DjangoModelFactory[AssignmentResponseContent]):
    content: factory.Faker[AssignmentResponseContent, str] = factory.Faker("paragraph")

    class Meta:
        model = "assignments.AssignmentResponseContent"


class ResponseFactory(factory.django.DjangoModelFactory[AssignmentResponse]):
    class Meta:
        model = "assignments.AssignmentResponse"


class SubmitFactory(ResponseFactory):
    response_type: factory.Faker[AssignmentResponse, AssignmentResponseType] = factory.Faker(
        "random_element",
        elements=[
            AssignmentResponseType.Submission,
            AssignmentResponseType.WorkInProgress,
            AssignmentResponseType.Comment,
        ],
    )


class ReviewFactory(ResponseFactory):
    response_type: factory.Faker[AssignmentResponse, AssignmentResponseType] = factory.Faker(
        "random_element",
        elements=[AssignmentResponseType.AutoCheck, AssignmentResponseType.Redo, AssignmentResponseType.Done],
    )

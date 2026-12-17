from django.db.models import Q, QuerySet
from rest_framework.views import APIView

from core.api.models import MT
from core.api.types import CourseRequest
from core.help.models import Help, HelpResponse, HelpType, HelpVisibility
from core.messages.filters import ResponseFilter, ThreadFilter


class HelpFilter(ThreadFilter[Help]):
    model = Help

    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        # Allow if the help is for an assignment, or a checker-visible chat
        return queryset.filter(
            Q(for_exercise__isnull=False)
            | (Q(help_type=HelpType.Chat) & Q(visibility=HelpVisibility.AllStaffAndCheckers)),
        )

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        # Not author only chat, or author is this user.
        return queryset.filter(
            ~Q(help_type=HelpType.Chat, visibility=HelpVisibility.AuthorOnly) | Q(author=request.user),
        )

    def filter_admin(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return self.filter_segel(request, queryset, view)


class HelpResponseFilter(ResponseFilter[HelpResponse]):
    model = HelpResponse

    def filter_checker(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        # Allow if the help is for an assignment, or a checker-visible chat
        return queryset.filter(
            Q(thread__for_exercise__isnull=False)
            | (Q(thread__help_type=HelpType.Chat) & Q(thread__visibility=HelpVisibility.AllStaffAndCheckers)),
        )

    def filter_segel(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        # Not author only chat, or author is this user.
        return queryset.filter(
            ~Q(thread__help_type=HelpType.Chat, thread__visibility=HelpVisibility.AuthorOnly)
            | Q(thread__author=request.user),
        )

    def filter_admin(self, request: CourseRequest, queryset: QuerySet[MT], view: APIView) -> QuerySet[MT]:
        return self.filter_segel(request, queryset, view)

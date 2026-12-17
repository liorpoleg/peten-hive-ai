import os

from django.conf import settings
from django.db.models import Exists, OuterRef, QuerySet
from django.http import HttpResponse
from django.utils._os import safe_join
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response

from core.api.permissions import Permission
from core.api.renderers import PDFRenderer, ZIPRenderer
from core.api.responses import AuthResponse, FileResponse, TransferZipResponse
from core.api.types import CourseRequest
from core.api.views import ClearanceViewSet
from core.assignments.models import Assignment, AssignmentStatus
from core.assignments.serializers import (
    AssignmentResponseChecker,
    NotifyStudentsRequestSerializer,
)
from core.course.filters import (
    ExerciseFilter,
    ModuleFilter,
    ProgramFilter,
    SubjectFilter,
)
from core.course.filtersets import (
    ExerciseFilterSet,
    ModuleFilterSet,
    ProgramFilterSet,
    SubjectFilterSet,
)
from core.course.models import (
    Exercise,
    ExercisePatbasRule,
    ExercisePreviewTypes,
    Module,
    Program,
    Subject,
)
from core.course.permissions import NotifyStudentsPermission
from core.course.serializers import (
    ExerciseSerializer,
    ModuleSerializer,
    ProgramSerializer,
    SubjectSerializer,
)
from core.management.models import Clearance, CourseUser


@Permission.Read(Clearance.Checker)
@Permission.Update(Clearance.Segel)
@Permission.All(Clearance.Admin)
class ProgramViewSet(ClearanceViewSet[Program]):
    """
    Programs
    """

    serializers_class = ProgramSerializer
    queryset = Program.objects.all()
    filter_backends = [ProgramFilter]
    filtersets_class = ProgramFilterSet


@Permission.Read(Clearance.Hanich)
@Permission.All(Clearance.Segel)
class SubjectViewSet(ClearanceViewSet[Subject]):
    """
    Subjects
    """

    serializers_class = SubjectSerializer
    queryset = Subject.objects.all().select_related("parent_program")
    filter_backends = [SubjectFilter]
    filtersets_class = SubjectFilterSet


@Permission.Read(Clearance.Hanich)
@Permission.All(Clearance.Segel)
class ModuleViewSet(ClearanceViewSet[Module]):
    """
    Modules
    """

    serializers_class = ModuleSerializer
    queryset = Module.objects.all().select_related("parent_subject", "parent_subject__parent_program")
    filter_backends = [ModuleFilter]
    filtersets_class = ModuleFilterSet


@Permission.Read(Clearance.Hanich)
@Permission.All(Clearance.Segel)
class ExerciseViewSet(ClearanceViewSet[Exercise]):
    """
    Exercises
    """

    serializers_class = ExerciseSerializer
    queryset = (
        Exercise.objects.all()
        .select_related(
            "parent_module",
            "parent_module__parent_subject",
            "parent_module__parent_subject__parent_program",
        )
        .prefetch_related("tags")
    )
    filter_backends = [ExerciseFilter]
    filtersets_class = ExerciseFilterSet

    def get_queryset(self) -> QuerySet[Exercise]:
        """For students, order exercises by the order they opened in the module"""
        queryset = super().get_queryset()
        if self.request.user.clearance == Clearance.Hanich:
            queryset = queryset.order_by("assignments__id")
        return queryset

    @extend_schema(
        request=NotifyStudentsRequestSerializer(),
        responses=None,
    )
    @action(detail=True, methods=["POST"], pagination_class=None, permission_classes=[NotifyStudentsPermission])
    def notify_students(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Notify students
        """
        exercise = self.get_object()

        req_serializer = NotifyStudentsRequestSerializer(data=request.data)
        req_serializer.is_valid(raise_exception=True)

        payload = request.data.copy()
        classes = payload.pop("classes")
        currently_assigned = payload.pop("currently_assigned")

        assignments = Assignment.objects.filter(
            exercise=exercise,
            **({"user__classes__in": classes} if classes else {}),
        ).distinct()

        if currently_assigned:
            assignments = assignments.annotate(
                is_current_assignment=Exists(CourseUser.objects.filter(current_assignment=OuterRef("pk")))
            ).filter(is_current_assignment=True)

        serializer = AssignmentResponseChecker(
            data=[{**payload, "thread": assignment.id} for assignment in assignments],
            many=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(user=self.request.user)
        return Response(status=status.HTTP_201_CREATED)

    def send_zip(
        self,
        exercise: Exercise,
        input_zip_name: str,
        input_folder_name: str,
        output_name: str,
    ) -> HttpResponse:
        # If zip exists, send it
        if os.path.isfile(os.path.join(exercise.local_metadata_path, f"{input_zip_name}.zip")):
            return AuthResponse(
                name=f"{output_name}.zip",
                path=os.path.join(exercise.remote_metadata_path, f"{input_zip_name}.zip"),
            )

        # If not, try to zip the folder
        if os.path.isdir(os.path.join(exercise.local_metadata_path, input_folder_name)):
            return TransferZipResponse(
                zip_name=output_name,
                folder_name=input_folder_name,
                fs_path=exercise.local_metadata_path,
                url_path=exercise.remote_metadata_path,
            )

        raise NotFound

    def send_pdf(self, exercise: Exercise, file_name: str, path: str) -> HttpResponse:
        return AuthResponse(
            name=f"{file_name}.pdf",
            path=os.path.join(exercise.remote_metadata_path, path),
        )

    def send_asset(self, exercise: Exercise, prefix: str, asset: str, path: str) -> HttpResponse:
        if not asset.startswith(prefix):
            raise NotFound
        asset_path = asset.removeprefix(prefix)
        return AuthResponse(
            name=asset,
            path=safe_join(
                os.path.join(
                    exercise.remote_metadata_path,
                    path,
                    prefix,
                ),
                asset_path,
            ),
        )

    def send_md(self, exercise: Exercise, file_name: str, input_folder: str, input_file: str) -> HttpResponse:
        return AuthResponse(
            name=f"{file_name}.md",
            path=os.path.join(
                exercise.remote_metadata_path,
                input_folder,
                input_file,
            ),
        )

    @extend_schema(
        request=None,
        responses={
            (200, "application/zip"): OpenApiTypes.BINARY,
        },
    )
    @action(detail=True, renderer_classes=[ZIPRenderer])
    def student_files(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Downloads the student files
        """
        exercise = self.get_object()

        # Make sure download is enabled
        if not exercise.download:
            raise PermissionDenied

        return self.send_zip(exercise, "hanich", settings.HIVE_EXERCISE_HANICH_PATH, exercise.name)

    @extend_schema(
        request=None,
        responses={
            (200, "application/pdf"): OpenApiTypes.BINARY,
            (200, "text/markdown"): OpenApiTypes.BINARY,
        },
        parameters=[
            OpenApiParameter(
                name="asset",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Access Preview Assets",
            ),
        ],
    )
    @action(
        detail=True,
        renderer_classes=[PDFRenderer],
    )
    def preview(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Download preview files
        """
        exercise = self.get_object()

        match exercise.preview:
            case ExercisePreviewTypes.PDF:
                return self.send_pdf(exercise, exercise.name, settings.HIVE_EXERCISE_PREVIEW_PATH)
            case ExercisePreviewTypes.Markdown:
                asset = request.query_params.get("asset", None)
                if asset:
                    return self.send_asset(
                        exercise,
                        f"{settings.HIVE_EXERCISE_MD_MEDIA_PATH}/",
                        asset,
                        settings.HIVE_EXERCISE_MD_FOLDER_PATH,
                    )
                # Filter out presenter notes for students
                if exercise.is_lecture and request.user.clearance < Clearance.Segel and not request.user.teacher:
                    return FileResponse(name=f"{exercise.name}.md", content=exercise.cached_sanitized_preview())

                return self.send_md(
                    exercise,
                    exercise.name,
                    settings.HIVE_EXERCISE_MD_FOLDER_PATH,
                    settings.HIVE_EXERCISE_MD_FILE_PATH,
                )
            case _:
                raise PermissionDenied

    def patbas_permission(self, exercise: Exercise, request: CourseRequest) -> None:
        if exercise.is_lecture:
            raise NotFound
        if request.user.clearance == Clearance.Hanich:
            match exercise.patbas:
                case ExercisePatbasRule.Never:
                    raise PermissionDenied
                case ExercisePatbasRule.OnDone:
                    if exercise.assignments.filter(assignment_status=AssignmentStatus.Done).count() < 1:
                        raise PermissionDenied
                case ExercisePatbasRule.StaffOnly:
                    raise PermissionDenied

    @extend_schema(
        request=None,
        responses={
            (200, "application/zip"): OpenApiTypes.BINARY,
        },
    )
    @action(detail=True, renderer_classes=[ZIPRenderer])
    def patbas_files(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Downloads the school solution student files
        """
        exercise = self.get_object()

        # If a student, make sure can access patbas
        self.patbas_permission(exercise, request)

        # Make sure download is enabled
        if not exercise.patbas_download:
            raise PermissionDenied

        return self.send_zip(exercise, "patbas", settings.HIVE_EXERCISE_PATBAS_PATH, f"{exercise.name} Patbas")

    @extend_schema(
        request=None,
        responses={
            (200, "application/pdf"): OpenApiTypes.BINARY,
            (200, "text/markdown"): OpenApiTypes.BINARY,
        },
        parameters=[
            OpenApiParameter(
                name="asset",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Access Preview Assets",
            ),
        ],
    )
    @action(
        detail=True,
        renderer_classes=[PDFRenderer],
    )
    def patbas_preview(self, request: CourseRequest, pk: int) -> HttpResponse:
        """
        Download school solution preview files
        """
        exercise = self.get_object()

        # If a student, make sure can access patbas
        self.patbas_permission(exercise, request)

        match exercise.patbas_preview:
            case ExercisePreviewTypes.PDF:
                return self.send_pdf(exercise, f"{exercise.name} Patbas", settings.HIVE_EXERCISE_PATBAS_PREVIEW_PATH)
            case ExercisePreviewTypes.Markdown:
                asset = request.query_params.get("asset", None)
                if asset:
                    return self.send_asset(
                        exercise,
                        f"{settings.HIVE_EXERCISE_MD_MEDIA_PATH}/",
                        asset,
                        settings.HIVE_EXERCISE_PATBAS_MD_FOLDER_PATH,
                    )
                return self.send_md(
                    exercise,
                    f"{exercise.name} Patbas",
                    settings.HIVE_EXERCISE_PATBAS_MD_FOLDER_PATH,
                    settings.HIVE_EXERCISE_PATBAS_MD_FILE_PATH,
                )
            case _:
                raise PermissionDenied

from __future__ import annotations

import base64
import json
import os
import traceback
from typing import TYPE_CHECKING, Any

import docker
from django.conf import settings
from django.db import transaction
from requests.exceptions import ConnectionError  # noqa: A004  # not our fault requests is shadowing a Python builtin...
from rest_framework.exceptions import ValidationError

from core.api.tracing import tracer
from core.assignments.serializers import (
    AssignmentResponseChecker,
    AssignmentResponseContentSerializer,
)
from core.autocheck.models import AutoCheckStatus, Status
from core.autocheck.token import mint_autocheck_run_token
from core.autocheck.utils import create_autocheck_container, tar, untar
from core.fields.serializers import FormFieldChecker
from core.management.models import CourseUser

if TYPE_CHECKING:
    from core.assignments.models import AssignmentResponse

AUTOCHECK_LINUX_DOCKER_FILENAME = "autocheck.Dockerfile"
AUTOCHECK_WINDOWS_DOCKER_FILENAME = "autocheck.windows.Dockerfile"
DEFAULT_AI_TEST_NODE_ID = "test_hive_ai_autocheck.py::test_ai_review"
AutocheckResponse = dict[str, Any]


class Checker:
    def __init__(self, response: AssignmentResponse, *, run_id: int) -> None:
        self.__response = response
        self.__run_id = run_id
        self.__encoded_response_file: str | None = None
        self.__exercise_path = self.__response.thread.exercise.local_metadata_path
        self.__exercise_autocheck_tag = self.__response.thread.exercise.autocheck_tag
        self.__ai_autocheck = self.__response.thread.exercise.ai_autocheck
        self.__exercise_id = self.__response.thread.exercise.id

    @property
    def __ai_autocheck_enabled(self) -> bool:
        return bool(self.__ai_autocheck.get("enabled", False))

    def __log(self, action: AutoCheckStatus, payload: str = "") -> None:
        """Logs Errors

        Args:
            action: the status to log
            payload: optional message
        """
        Status.objects.create(
            response=self.__response,
            action=action,
            payload=payload,
        )

    def __set_docker_settings(self) -> None:
        """Set fields related to the autocheck docker"""
        autocheck_linux_dockerfile_path = os.path.join(self.__exercise_path, AUTOCHECK_LINUX_DOCKER_FILENAME)
        autocheck_windows_dockerfile_path = os.path.join(self.__exercise_path, AUTOCHECK_WINDOWS_DOCKER_FILENAME)

        linux_autocheck_exists = os.path.isfile(autocheck_linux_dockerfile_path)
        windows_autocheck_exists = os.path.isfile(autocheck_windows_dockerfile_path)

        self.__autocheck_docker_filename = None
        self.__prebuilt_image = False
        if linux_autocheck_exists and not windows_autocheck_exists:
            self.__autocheck_docker_filename = AUTOCHECK_LINUX_DOCKER_FILENAME
            docker_url = settings.HIVE_DOCKER_SOCKET_URL
        elif windows_autocheck_exists and not linux_autocheck_exists:
            self.__autocheck_docker_filename = AUTOCHECK_WINDOWS_DOCKER_FILENAME
            docker_url = settings.HIVE_WINDOWS_DOCKER_SOCKET_URL
        elif linux_autocheck_exists and windows_autocheck_exists:
            raise ValidationError("Autocheks support only one container type at a time")
        elif self.__ai_autocheck_enabled:
            docker_url = settings.HIVE_DOCKER_SOCKET_URL
            self.__prebuilt_image = True
        else:
            return

        self.__client = docker.DockerClient(base_url=docker_url)
        if self.__prebuilt_image:
            self.__image = self.__client.images.get(settings.HIVE_AI_AUTOCHECK_IMAGE)

    def __build_autocheck_image(self) -> None:
        """Builds an exercise Autocheck.Dockerfile"""
        image_tag = f"hive_autocheck_{self.__exercise_id}"
        if self.__exercise_autocheck_tag:
            image_tag += f"_{self.__exercise_autocheck_tag}"

        if self.__autocheck_docker_filename is None:
            raise RuntimeError("Autocheck docker filename is None! It must be specified!")
        self.__image = self.__client.images.build(
            path=self.__exercise_path,
            dockerfile=self.__autocheck_docker_filename,
            tag=f"hive_autocheck/{image_tag}:latest",
            rm=True,
            forcerm=True,
        )[0]

    def __upload_check_request(self) -> None:
        """Uploads the check request to the container"""
        exercise = self.__response.thread.exercise
        form_fields = FormFieldChecker(exercise.form_fields.all(), many=True).data
        data = tar(
            {
                "file": self.__encoded_response_file,
                "file_name": self.__response.file_name,
                "contents": AssignmentResponseContentSerializer(self.__response.contents.all(), many=True).data,
                "form_fields": form_fields,
                "assignment_id": self.__response.thread.pk,
                "response_id": self.__response.pk,
                "autocheck_run_id": self.__run_id,
                "user_gender": self.__response.thread.user.gender,
                "description": self.__response.thread.description,
                "exercise": {
                    "id": exercise.pk,
                    "name": exercise.name,
                    "parent_module_name": exercise.parent_module.name,
                    "parent_subject_symbol": exercise.parent_module.parent_subject.symbol,
                    "parent_subject_name": exercise.parent_module.parent_subject.name,
                    "fields": form_fields,
                    "on_creation_data": exercise.on_creation_data,
                },
                "autocheck_tests": [] if self.__prebuilt_image else None,
                "additional_autocheck_tests": (
                    [DEFAULT_AI_TEST_NODE_ID]
                    if self.__ai_autocheck_enabled and self.__ai_autocheck.get("default_review", True)
                    else []
                ),
                "ai_autocheck": {
                    "enabled": self.__ai_autocheck_enabled,
                    "student_visible": bool(self.__ai_autocheck.get("student_visible", True)),
                    "default_review": bool(self.__ai_autocheck.get("default_review", True)),
                },
            },
        )
        self.__client.api.put_archive(self.__container, "/mnt/autocheck", data)

    def __read_response_file(self) -> str | None:
        """Read the submitted attachment before allocating an autocheck container."""
        if not self.__response.file:
            return None

        try:
            with self.__response.file.open("rb") as response_file:
                return base64.b64encode(response_file.read()).decode("ascii")
        except FileNotFoundError:
            file_name = self.__response.file_name or self.__response.file.name
            message = (
                f'Submission attachment "{file_name}" is unavailable in Hive media storage. '
                "Restore the media file or ask the student to submit it again before rerunning autochecks."
            )
            self.__log(AutoCheckStatus.NoCheck, message)
            return None

    def __ai_environment(self) -> dict[str, str] | None:
        """Return runtime-only sidecar credentials and trust configuration for this run."""
        if not self.__ai_autocheck_enabled:
            return None
        lifetime = settings.HIVE_AUTOCHECK_CONTAINER_TIMEOUT_SECS + 300
        environment = {
            "HIVE_AI_URL": settings.HIVE_AI_AUTOCHECK_URL,
            "HIVE_AI_TOKEN": mint_autocheck_run_token(
                settings.SECRET_KEY,
                assignment_id=self.__response.thread_id,
                response_id=self.__response.pk,
                run_id=self.__run_id,
                lifetime_seconds=lifetime,
            ),
        }
        ca_file = settings.HIVE_AI_AUTOCHECK_CA_FILE
        mode = settings.HIVE_AI_AUTOCHECK_TLS_MODE
        if mode == "custom" and not os.path.isfile(ca_file):
            raise FileNotFoundError(f"Configured AI autocheck CA file does not exist: {ca_file}")
        if mode in {"auto", "custom"} and os.path.isfile(ca_file):
            with open(ca_file, encoding="utf-8") as certificate:
                environment["HIVE_AI_CA_PEM"] = certificate.read()
        return environment

    def __run_check(self) -> str:
        """Uploads the check request to the container

        Returns:
            str: container STDOUT
        """
        self.__client.api.start(self.__container)
        try:
            self.__client.api.wait(self.__container, timeout=settings.HIVE_AUTOCHECK_CONTAINER_TIMEOUT_SECS)  # type: ignore[call-arg]
        except ConnectionError as e:
            raise TimeoutError(f"Autocheck reached timeout {settings.HIVE_AUTOCHECK_CONTAINER_TIMEOUT_SECS}") from e
        logs = self.__client.api.logs(self.__container)
        try:
            return logs.decode()
        except ValueError:
            return str(logs)

    def __get_autocheck_output(self) -> list[bytes]:
        """Gets a checks output

        Return:
            list[bytes]: Tarred output file
        """
        try:
            stream, _ = self.__client.api.get_archive(self.__container, "/mnt/autocheck/output.json")
        except docker.errors.NotFound:
            raise FileNotFoundError("/mnt/autocheck/output.json file did not exist") from None
        return stream

    @transaction.atomic
    def __save_response(self, response: AutocheckResponse | list[AutocheckResponse]) -> None:
        """Saved the autocheck response

        Args:
            response (AutocheckResponse | list[AutocheckResponse]): One or more responses provided by the output.json
        """
        responses = response if isinstance(response, list) else [response]

        for resp in responses:
            user = CourseUser.objects.get(username="autocheck")

            resp["hide_checker_name"] = resp.get("hide_checker_name", True)
            resp["segel_only"] = resp.get("segel_only", False)
            resp["response_type"] = resp.get("type", "Autocheck")
            resp["thread"] = self.__response.thread.id

            deserialized = AssignmentResponseChecker(data=resp)
            deserialized.is_valid(raise_exception=True)
            deserialized.save(user=user)

    def check(self) -> Any:
        """Run the autocheck logic

        Returns:
            Any: The output from core or not found
        """
        with tracer.start_as_current_span("autocheck.check", attributes={"exercise.id": self.__exercise_id}):
            try:
                self.__log(AutoCheckStatus.Handling)

                self.__encoded_response_file = self.__read_response_file()
                if self.__response.file and self.__encoded_response_file is None:
                    return "Submission attachment is unavailable"

                self.__set_docker_settings()
                if self.__autocheck_docker_filename is None and not self.__prebuilt_image:
                    self.__log(AutoCheckStatus.NoCheck)
                    return "No autocheck for exercise"

                if not self.__prebuilt_image:
                    with tracer.start_as_current_span("autocheck.build_image"):
                        self.__build_autocheck_image()

                with create_autocheck_container(
                    self.__client,
                    self.__image,
                    environment=self.__ai_environment(),
                ) as container:
                    self.__container = container

                    self.__upload_check_request()
                    self.__log(AutoCheckStatus.Built)

                    with tracer.start_as_current_span("autocheck.run_container"):
                        check_stdout = self.__run_check()

                    self.__log(AutoCheckStatus.Finished, check_stdout)
                    tarred_response = self.__get_autocheck_output()

                response = untar(tarred_response)
                self.__log(AutoCheckStatus.Sending, json.dumps(response, indent=2))

                try:
                    with tracer.start_as_current_span("autocheck.save_response"):
                        self.__save_response(response)
                    self.__log(AutoCheckStatus.Success, json.dumps(response, indent=2))
                except ValidationError as e:
                    self.__log(AutoCheckStatus.Error, repr(e))

            except Exception:
                self.__log(
                    action=AutoCheckStatus.Error,
                    payload=traceback.format_exc(),
                )
                raise

            else:
                return response

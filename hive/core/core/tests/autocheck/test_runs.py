from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from django.dispatch import Signal
from pytest_django.fixtures import SettingsWrapper
from rest_framework.test import APIClient

from core.assignments.models import AssignmentResponse
from core.assignments.signals import response_created
from core.autocheck.checker import Checker
from core.autocheck.models import AutoCheckRun, AutoCheckRunTrigger
from core.autocheck.tasks import run_auto_check
from core.management.models import CourseUser


@pytest.mark.django_db
def test_duplicate_initial_signals_create_one_run(submission: AssignmentResponse) -> None:
    response_created.send(sender=AssignmentResponse, instance=submission)
    response_created.send(sender=AssignmentResponse, instance=submission)

    runs = AutoCheckRun.objects.filter(response=submission)
    assert runs.count() == 1
    assert runs.get().trigger == AutoCheckRunTrigger.Initial


@pytest.mark.django_db
def test_rerun_action_creates_a_new_manual_run_each_time(
    drf: APIClient,
    checker: CourseUser,
    submission: AssignmentResponse,
) -> None:
    drf.force_authenticate(user=checker)
    url = f"/assignments/{submission.thread_id}/responses/{submission.id}/rerun_autochecks/"

    assert drf.post(url).status_code == 200
    assert drf.post(url).status_code == 200

    assert AutoCheckRun.objects.filter(
        response=submission,
        trigger=AutoCheckRunTrigger.ManualRerun,
    ).count() == 2


@pytest.mark.django_db
def test_duplicate_task_delivery_executes_a_run_once(submission: AssignmentResponse) -> None:
    run = AutoCheckRun.objects.create(response=submission, trigger=AutoCheckRunTrigger.Initial)

    with patch("core.autocheck.tasks.Checker") as checker:
        assert run_auto_check(run.pk) == checker.return_value.check.return_value
        assert run_auto_check(run.pk) == "AutoCheck run was already started"

    checker.assert_called_once_with(submission, run_id=run.pk)
    checker.return_value.check.assert_called_once_with()


def test_response_created_is_a_django_signal() -> None:
    assert isinstance(response_created, Signal)


@pytest.mark.django_db
def test_ai_opt_in_uses_the_prebuilt_image_and_runtime_credentials(
    submission: AssignmentResponse,
    settings: SettingsWrapper,
) -> None:
    exercise = submission.thread.exercise
    exercise.ai_autocheck = {"enabled": True, "student_visible": True}
    exercise.save(update_fields=["ai_autocheck"])
    settings.HIVE_AI_AUTOCHECK_IMAGE = "hive-autocheck:test"
    settings.HIVE_AI_AUTOCHECK_URL = "https://hive.example"
    settings.HIVE_AI_AUTOCHECK_TLS_MODE = "system"

    with patch("core.autocheck.checker.docker.DockerClient") as docker_client:
        checker = Checker(submission, run_id=17)
        checker._Checker__set_docker_settings()  # noqa: SLF001
        environment = checker._Checker__ai_environment()  # noqa: SLF001

    docker_client.return_value.images.get.assert_called_once_with("hive-autocheck:test")
    assert environment is not None
    assert environment["HIVE_AI_URL"] == "https://hive.example"
    assert environment["HIVE_AI_TOKEN"].startswith("hive-ai-autocheck-run-v1.")
    assert "HIVE_AI_CA_PEM" not in environment


@pytest.mark.django_db
def test_ai_auto_tls_injects_a_private_ca_when_present(
    submission: AssignmentResponse,
    settings: SettingsWrapper,
    tmp_path: Path,
) -> None:
    exercise = submission.thread.exercise
    exercise.ai_autocheck = {"enabled": True}
    exercise.save(update_fields=["ai_autocheck"])
    ca_file = tmp_path / "ca.pem"
    ca_file.write_text("private ca", encoding="utf-8")
    settings.HIVE_AI_AUTOCHECK_URL = "https://hive.example"
    settings.HIVE_AI_AUTOCHECK_TLS_MODE = "auto"
    settings.HIVE_AI_AUTOCHECK_CA_FILE = str(ca_file)

    environment = Checker(submission, run_id=17)._Checker__ai_environment()  # noqa: SLF001

    assert environment is not None
    assert environment["HIVE_AI_CA_PEM"] == "private ca"


@pytest.mark.django_db
def test_ai_default_reviewer_can_be_disabled_for_a_custom_reviewer(
    submission: AssignmentResponse,
) -> None:
    exercise = submission.thread.exercise
    exercise.ai_autocheck = {"enabled": True, "default_review": False}
    exercise.save(update_fields=["ai_autocheck"])
    checker = Checker(submission, run_id=17)
    checker._Checker__prebuilt_image = True  # noqa: SLF001
    checker._Checker__client = MagicMock()  # noqa: SLF001
    checker._Checker__container = MagicMock()  # noqa: SLF001

    with patch("core.autocheck.checker.tar", side_effect=lambda payload: payload) as make_tar:
        checker._Checker__upload_check_request()  # noqa: SLF001

    payload = make_tar.call_args.args[0]
    assert payload["additional_autocheck_tests"] == []
    assert payload["ai_autocheck"]["default_review"] is False


@pytest.mark.django_db
def test_missing_submission_attachment_is_reported_as_not_checkable(
    submission: AssignmentResponse,
    settings: SettingsWrapper,
) -> None:
    submission.file.name = "responses/missing-file"
    submission.file_name = "main.py"
    submission.save(update_fields=["file", "file_name"])
    settings.MEDIA_ROOT = "/definitely-not-a-real-media-directory"

    with patch("core.autocheck.checker.docker.DockerClient") as docker_client:
        result = Checker(submission, run_id=17).check()

    assert result == "Submission attachment is unavailable"
    assert list(submission.autocheck_statuses.values_list("action", flat=True)) == ["Handling", "No Check"]
    assert "main.py" in submission.autocheck_statuses.get(action="No Check").payload
    docker_client.assert_not_called()

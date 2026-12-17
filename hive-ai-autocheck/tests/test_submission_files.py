"""Submission uploads cross the autocheck boundary without text-only conversion."""

from __future__ import annotations

from autocheck.input import AutocheckInput

from hive_ai_autocheck.fixtures import submission_files_for


def _input(*, filename: str, file: str | None) -> AutocheckInput:
    return AutocheckInput(
        file=file,
        file_name=filename,
        contents=[],
        form_fields=[],
        assignment_id=42,
        description=None,
        user_gender="NonBinary",
    )


def test_a_pdf_stays_base64_and_keeps_its_media_type() -> None:
    request = _input(filename="student name.pdf", file="JVBERi0=")
    files = submission_files_for(request)

    assert len(files) == 1
    assert files[0].filename == "submission.pdf"
    assert files[0].media_type == "application/pdf"
    assert files[0].data_base64 == "JVBERi0="


def test_an_unknown_file_type_is_forwarded_instead_of_dropped() -> None:
    request = _input(filename="answer.custom-format", file="AAEC")
    files = submission_files_for(request)

    assert len(files) == 1
    assert files[0].media_type == "application/octet-stream"


def test_no_upload_produces_no_file_inputs() -> None:
    assert submission_files_for(_input(filename="", file=None)) == ()


def test_windows_paths_cannot_leak_a_student_chosen_filename() -> None:
    files = submission_files_for(_input(filename=r"C:\\Users\\Dani\\project.tar.gz", file="AAEC"))
    assert files[0].filename == "submission.tar.gz"

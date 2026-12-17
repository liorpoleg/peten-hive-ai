"""Trusted, permission-filtered context loading for help-reply drafts."""

from __future__ import annotations

import httpx

from hive_ai.hive.help_client import HiveHelpClient


def test_help_context_uses_core_visible_data_and_anonymises_attachment_names() -> None:
    """The browser supplies only an id; all contextual data comes from bearer-authenticated Hive reads."""
    calls: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        assert request.headers["authorization"] == "Bearer checker-token"
        payloads: dict[str, object] = {
            "/help/12/": {
                "help_type": "Exercise",
                "checker": 5,
                "for_exercise": {
                    "id": 9,
                    "parent_subject": 3,
                    "parent_subject_name": "Subject",
                    "parent_module_name": "Module",
                    "name": "Exercise",
                    "preview": "PDF",
                },
                "user": 7,
                "title": "Why does this fail?",
                "responses": [
                    {"id": 1, "user": 7, "contents": "My output is wrong", "file_name": ""},
                    {"id": 2, "user": 5, "contents": "Show your trace", "file_name": "notes.py"},
                ],
            },
            "/assignments/": [{"id": 42}],
            "/management/users/7/": {"checkers_brief": "Use a short hint."},
            "/course/subjects/3/": {"parent_program": 2},
            "/course/programs/2/": {"name": "Program"},
        }
        if request.url.path == "/course/exercises/9/preview/":
            return httpx.Response(200, content=b"pdf", headers={"content-type": "application/pdf"})
        if request.url.path == "/help/12/responses/2/student_files/":
            return httpx.Response(200, content=b"print('hint')", headers={"content-type": "text/x-python"})
        return httpx.Response(200, json=payloads[request.url.path])

    client = HiveHelpClient("http://core:3000", "checker-token", transport=httpx.MockTransport(respond))
    try:
        context = client.load(12, acting_user_id=5)
    finally:
        client.close()

    assert context.assignment_id == 42
    assert context.messages[0].role == "Hanich"
    assert context.messages[1].role == "Staff"
    assert context.checkers_brief == "Use a short hint."
    assert [file.filename for file in context.files] == ["exercise-instructions.pdf", "thread-attachment-1.py"]
    assert all("notes.py" not in file.filename for file in context.files)
    assert {request.url.path for request in calls} >= {
        "/help/12/",
        "/assignments/",
        "/management/users/7/",
        "/course/subjects/3/",
        "/course/programs/2/",
    }


def test_file_downloads_use_nginx_route_and_never_include_empty_redirect_bodies() -> None:
    """Core delegates file bytes to nginx, so the file client must traverse that route."""
    calls: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.url.host == "nginx":
            return httpx.Response(200, content=b"pdf", headers={"content-type": "application/pdf"})
        return httpx.Response(
            200,
            content=b"",
            headers={"content-type": "application/pdf", "x-accel-redirect": "/api/course/file.pdf"},
        )

    client = HiveHelpClient(
        "http://core:3000",
        "checker-token",
        file_base_url="http://nginx/api/core",
        transport=httpx.MockTransport(respond),
    )
    try:
        file, warning = client._download_file("/course/exercises/9/preview/", "exercise-instructions.pdf")
    finally:
        client.close()

    assert warning is None
    assert file is not None
    assert file.data_base64 == "cGRm"
    assert calls[0].url == "http://nginx/api/core/course/exercises/9/preview/"


def test_empty_file_response_is_omitted_instead_of_sent_to_the_provider() -> None:
    def respond(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"", headers={"content-type": "application/pdf"})

    client = HiveHelpClient("http://core:3000", "checker-token", transport=httpx.MockTransport(respond))
    try:
        file, warning = client._download_file("/course/exercises/9/preview/", "exercise-instructions.pdf")
    finally:
        client.close()

    assert file is None
    assert warning == "An attachment was empty and could not be included."

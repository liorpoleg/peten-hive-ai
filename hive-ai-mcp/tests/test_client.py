"""Tests for JWT lifecycle and the structural read-only invariant."""

from __future__ import annotations

import threading
from collections import Counter

import httpx
import pytest

from hive_mcp.client import MAX_FILE_BYTES, HiveApiClient, HiveConnection, ReadOnlyViolationError
from hive_mcp.generated.api_contract import OPERATIONS

EXPECTED_RETRIED_GET_CALLS = 2
CONCURRENT_FETCHES = 12


def test_client_logs_in_refreshes_and_retries_get() -> None:
    """An expired access token is refreshed and the GET is retried once."""
    calls: Counter[str] = Counter()

    def handler(request: httpx.Request) -> httpx.Response:
        calls[request.url.path] += 1
        if request.url.path == OPERATIONS["token_create"]["path"]:
            return httpx.Response(200, json={"access": "access-1", "refresh": "refresh-1"})
        if request.url.path == OPERATIONS["token_refresh_create"]["path"]:
            return httpx.Response(200, json={"access": "access-2"})
        if request.url.path == OPERATIONS["assignments_list"]["path"]:
            if request.headers["Authorization"] == "Bearer access-1":
                return httpx.Response(401, json={"detail": "expired"})
            return httpx.Response(200, json=[{"id": 7}])
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    connection = HiveConnection(base_url="https://hive.test", username="hive_ai", password="secret")
    with HiveApiClient(connection, transport=transport) as client:
        assert client.get_collection("assignments_list") == [{"id": 7}]

    assert calls[str(OPERATIONS["token_create"]["path"])] == 1
    assert calls[str(OPERATIONS["token_refresh_create"]["path"])] == 1
    assert calls[str(OPERATIONS["assignments_list"]["path"])] == EXPECTED_RETRIED_GET_CALLS


def _client(handler: object) -> HiveApiClient:
    connection = HiveConnection(base_url="https://hive.test", username="hive_ai", password="secret")
    return HiveApiClient(connection, transport=httpx.MockTransport(handler))  # type: ignore[arg-type]


def _token_response(request: httpx.Request) -> httpx.Response | None:
    if request.url.path in {OPERATIONS["token_create"]["path"], OPERATIONS["token_refresh_create"]["path"]}:
        return httpx.Response(200, json={"access": "access-1", "refresh": "refresh-1"})
    return None


@pytest.mark.parametrize(
    ("display_name", "expected"),
    [
        ("המפקד בועז", "בועז"),
        ("המפקדת ספיר", "ספיר"),
        ('הסמק"ס הראל', "הראל"),  # noqa: RUF001 - intentional Hebrew title
        ('המק"ס בן', "בן"),  # noqa: RUF001 - intentional Hebrew title
    ],
)
def test_staff_role_prefix_is_not_mistaken_for_the_given_name(display_name: str, expected: str) -> None:
    """Production mentor accounts prefix the actual first name with a role title."""
    given, replacements = HiveApiClient._staff_identity(display_name, 20)
    assert given == expected
    assert expected not in replacements


def test_staff_identity_scrubs_surnames_without_corrupting_clearance_words() -> None:
    """Actual surnames are private, while a demo account's permission-like surname is harmless."""
    given, replacements = HiveApiClient._staff_identity("המפקד בועז כהן", 20)
    assert given == "בועז"
    assert replacements["כהן"] == "בועז (staff 20)"

    _, demo_replacements = HiveApiClient._staff_identity("Omer Admin", 2)
    assert "Admin" not in demo_replacements


def test_a_missing_student_file_is_not_an_error() -> None:
    """Hive keeps submission rows whose media has been pruned, so 404 means "not retained"."""

    def handler(request: httpx.Request) -> httpx.Response:
        return _token_response(request) or httpx.Response(404, json={"detail": "Not Found"})

    with _client(handler) as client:
        assert client.get_file(
            "assignments_responses_student_files_retrieve", path_parameters={"parentId": 1, "id": 2}
        ) is None


def test_a_student_file_is_returned_with_the_type_hive_actually_sent() -> None:
    """The schema declares octet-stream but Hive answers text/plain for source, so trust the wire."""

    def handler(request: httpx.Request) -> httpx.Response:
        return _token_response(request) or httpx.Response(
            200, content=b"int main(void){}", headers={"content-type": "text/plain; charset=utf-8"}
        )

    with _client(handler) as client:
        fetched = client.get_file(
            "assignments_responses_student_files_retrieve", path_parameters={"parentId": 1, "id": 2}
        )
    assert fetched is not None
    assert fetched.content_type == "text/plain"
    assert not fetched.truncated


def test_an_oversized_file_is_truncated_rather_than_streamed_into_a_report() -> None:
    """A packaging mistake should not be able to fill a caller's context window."""

    def handler(request: httpx.Request) -> httpx.Response:
        return _token_response(request) or httpx.Response(200, content=b"x" * (MAX_FILE_BYTES + 500))

    with _client(handler) as client:
        fetched = client.get_file(
            "assignments_responses_student_files_retrieve", path_parameters={"parentId": 1, "id": 2}
        )
    assert fetched is not None
    assert fetched.truncated
    assert len(fetched.content) == MAX_FILE_BYTES


def test_concurrent_fetches_authenticate_once_and_keep_input_order() -> None:
    """Reports fan out; several threads meeting the same 401 must not stampede the login route."""
    calls: Counter[str] = Counter()
    lock = threading.Lock()

    def handler(request: httpx.Request) -> httpx.Response:
        with lock:
            calls[request.url.path] += 1
        return _token_response(request) or httpx.Response(200, json=[{"id": int(request.url.path.split("/")[-3])}])

    with _client(handler) as client:
        results = client.fetch_many(
            list(range(CONCURRENT_FETCHES)),
            lambda index: client.get_json("assignments_responses_list", path_parameters={"parentId": index}),
        )

    assert [item[0]["id"] for item in results] == list(range(CONCURRENT_FETCHES))  # type: ignore[index]
    assert calls[str(OPERATIONS["token_create"]["path"])] == 1


def test_non_get_contract_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """A non-GET operation is rejected before network access."""
    monkeypatch.setitem(OPERATIONS, "unsafe_write", {"method": "POST", "path": "/unsafe/", "query_parameters": ()})
    connection = HiveConnection(base_url="https://hive.test", username="hive_ai", password="secret")
    with HiveApiClient(connection) as client, pytest.raises(ReadOnlyViolationError, match="forbids non-GET"):
        client.get_json("unsafe_write")

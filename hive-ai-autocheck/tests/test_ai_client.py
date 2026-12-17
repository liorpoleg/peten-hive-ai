"""The sidecar client: refusals, unavailability, and never inventing a verdict."""

from __future__ import annotations

import httpx
import pytest
from autocheck.output import ResponseType

from hive_ai_autocheck.client import (
    AICheckClient,
    AICheckFile,
    AICheckRefused,
    AICheckResult,
    AICheckRubricField,
    AICheckUnavailableError,
    TraditionalAutocheck,
)

BASE_URL = "https://hive.invalid"
TOKEN = "a-token-long-enough-to-be-plausible"


def _client(handler: object) -> AICheckClient:
    client = AICheckClient(BASE_URL, TOKEN)
    client._client = httpx.Client(
        base_url=BASE_URL,
        transport=httpx.MockTransport(handler),  # type: ignore[arg-type]
        headers={"Authorization": f"Bearer {TOKEN}"},
    )
    return client


def _ok(body: dict[str, object]) -> object:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=body)

    return handler


def test_a_granted_check_is_returned_with_its_verdict() -> None:
    client = _client(
        _ok(
            {
                "allowed": True,
                "reason": "generated",
                "outcome": "concerns",
                "content": "The loop never terminates.",
                "response_type": "Comment",
                "remaining": 1,
                "model": "a-model",
                "autocheck_title": "Cyber mentor",
            },
        ),
    )
    result = client.check(42, "attempt-1", "code")
    assert isinstance(result, AICheckResult)
    assert result.response_type == ResponseType.Comment
    assert result.remaining == 1
    assert result.autocheck_title == "Cyber mentor"


def test_an_older_sidecar_falls_back_to_the_shipped_title() -> None:
    result = _client(_ok({"allowed": True, "response_type": "Comment", "content": "x"})).check(
        42,
        "attempt-1",
        "code",
    )
    assert isinstance(result, AICheckResult)
    assert result.autocheck_title == "AI review"


def test_a_refusal_is_reported_rather_than_raised() -> None:
    client = _client(_ok({"allowed": False, "reason": "budget_exhausted"}))
    result = client.check(42, "attempt-1", "code")
    assert isinstance(result, AICheckRefused)
    assert result.reason == "budget_exhausted"


def test_an_unreachable_sidecar_is_unavailable_not_a_verdict() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route to host")

    with pytest.raises(AICheckUnavailableError):
        _client(handler).check(42, "attempt-1", "code")


def test_a_server_error_is_unavailable_not_a_verdict() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(502, text="bad gateway")

    with pytest.raises(AICheckUnavailableError):
        _client(handler).check(42, "attempt-1", "code")


def test_an_unknown_response_type_degrades_to_the_status_neutral_one() -> None:
    """A wire disagreement must not be able to move a hanich's status."""
    client = _client(_ok({"allowed": True, "response_type": "Done!", "content": "x"}))
    result = client.check(42, "attempt-1", "code")
    assert isinstance(result, AICheckResult)
    assert result.response_type == ResponseType.Comment


def test_the_request_carries_the_token_and_the_autocheck_state() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers.get("Authorization")
        seen["body"] = request.read().decode()
        return httpx.Response(200, json={"allowed": False, "reason": "feature_disabled"})

    _client(handler).check(
        42,
        "attempt-1",
        "code",
        traditional_autocheck=TraditionalAutocheck.PASSED,
    )
    assert seen["auth"] == f"Bearer {TOKEN}"
    assert '"traditional_autocheck":"passed"' in str(seen["body"])


def test_the_request_carries_raw_submission_files() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = request.read().decode()
        return httpx.Response(200, json={"allowed": False, "reason": "feature_disabled"})

    _client(handler).check(
        42,
        "attempt-1",
        "form answer",
        files=(
            AICheckFile(
                filename="submission.pdf",
                media_type="application/pdf",
                data_base64="JVBERi0=",
            ),
        ),
    )

    body = str(seen["body"])
    assert '"filename":"submission.pdf"' in body
    assert '"media_type":"application/pdf"' in body
    assert '"data_base64":"JVBERi0="' in body


def test_the_request_and_response_carry_every_rubric_field() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = request.read().decode()
        return httpx.Response(
            200,
            json={
                "allowed": True,
                "response_type": "Comment",
                "content": "Review",
                "rubric_values": [{"field_id": 41, "content": "4"}],
            },
        )

    result = _client(handler).check(
        42,
        "attempt-1",
        "form answer",
        rubric_fields=(AICheckRubricField(41, "תיעוד", "Score from 1 to 6", "number", 1, 6),),
    )

    assert isinstance(result, AICheckResult)
    assert result.rubric_values[0].field_id == 41
    assert result.rubric_values[0].content == "4"
    body = str(seen["body"])
    assert '"id":41' in body
    assert '"name":"תיעוד"' in body
    assert '"lower_limit":1' in body
    assert '"upper_limit":6' in body


def test_missing_rubric_values_are_treated_as_an_unavailable_sidecar() -> None:
    with pytest.raises(AICheckUnavailableError, match="incomplete rubric"):
        _client(_ok({"allowed": True, "response_type": "Comment", "content": "Review"})).check(
            42,
            "attempt-1",
            "form answer",
            rubric_fields=(AICheckRubricField(41, "Score", "", "number", 1, 6),),
        )

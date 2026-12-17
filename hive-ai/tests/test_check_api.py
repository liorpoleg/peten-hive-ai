"""The autocheck callback endpoint: who may call it, and what it will not do for them."""

from __future__ import annotations

import sqlite3
import time
from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from hive_ai.autocheck_token import mint_autocheck_run_token
from hive_ai.config import Settings, autocheck_bearer_token, mcp_bearer_token
from hive_ai.egress import EgressClass
from hive_ai.hive.identity import ActingUser, IdentityError, IdentityResolver
from hive_ai.hive.readonly_db import (
    AUTOCHECK_RUN_TRIGGER_INITIAL,
    AUTOCHECK_RUN_TRIGGER_MANUAL,
    ExerciseContext,
    ReadOnlyHiveDatabase,
)
from hive_ai.store import db
from hive_ai.web.app import Services, create_app

SECRET = "a-hive-secret-key-for-tests"
ASSIGNMENT = 4242
RESPONSE = 313
SEGEL = ActingUser(username="segel1", clearance=3)

CONTEXT = ExerciseContext(
    program_id=1,
    program_name="Cyber",
    subject_name="C",
    module_name="Pointers",
    exercise_name="Linked list",
    hanich_id=7,
)


class StubIdentityResolver(IdentityResolver):
    def __init__(self) -> None:
        return None

    def resolve(self, token: str) -> ActingUser:
        if token == "segel-token":
            return SEGEL
        msg = "Unknown session token"
        raise IdentityError(msg)

    def close(self) -> None:
        return None


class StubDatabase(ReadOnlyHiveDatabase):
    """Answer the one curriculum question the endpoint asks, without a Postgres."""

    def __init__(self, context: ExerciseContext | None = CONTEXT) -> None:
        self._context = context

    def exercise_context(self, assignment_id: int) -> ExerciseContext | None:
        return self._context if assignment_id == ASSIGNMENT else None

    def autocheck_run_trigger(self, assignment_id: int, response_id: int, run_id: int) -> str | None:
        if assignment_id != ASSIGNMENT or response_id != RESPONSE:
            return None
        return {17: AUTOCHECK_RUN_TRIGGER_INITIAL, 18: AUTOCHECK_RUN_TRIGGER_MANUAL}.get(run_id)


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    conn = db.connect(":memory:")
    yield conn
    conn.close()


@pytest.fixture
def services(connection: sqlite3.Connection) -> Services:
    return Services(
        settings=Settings(
            core_base_url="http://core:3000",
            readonly_database_url="",
            state_path="/tmp/unused",
            default_egress_ceiling=EgressClass.IN_CLUSTER,
            egress_ceiling_locked=False,
            public_base_url="/ai",
            time_zone="Asia/Jerusalem",
            poll_interval_seconds=30.0,
            hive_secret_key=SECRET,
        ),
        connection=connection,
        identity=StubIdentityResolver(),
        database=StubDatabase(),
    )


@pytest.fixture
def client(services: Services) -> TestClient:
    return TestClient(create_app(services))


def _token(services: Services) -> str:
    return autocheck_bearer_token(SECRET, services.store.autocheck_token_generation())


def _post(client: TestClient, token: str | None, **body: object) -> httpx.Response:
    payload = {"assignment_id": ASSIGNMENT, "attempt_key": "a1", "submission": "code"}
    payload.update(body)
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    response: httpx.Response = client.post("/ai/internal/check", json=payload, headers=headers)
    return response


def _run_token(*, assignment_id: int = ASSIGNMENT, response_id: int = RESPONSE, run_id: int = 17) -> str:
    return mint_autocheck_run_token(
        SECRET,
        assignment_id=assignment_id,
        response_id=response_id,
        run_id=run_id,
        expires_at=int(time.time()) + 60,
    )


def test_no_token_is_refused(client: TestClient) -> None:
    assert _post(client, None).status_code == 401


def test_a_wrong_token_is_refused(client: TestClient) -> None:
    assert _post(client, "not-the-token").status_code == 401


def test_a_run_scoped_token_authorizes_only_its_exact_run(client: TestClient) -> None:
    assert _post(
        client,
        _run_token(),
        response_id=RESPONSE,
        autocheck_run_id=17,
    ).status_code == 200
    assert _post(
        client,
        _run_token(),
        response_id=RESPONSE,
        autocheck_run_id=18,
    ).status_code == 401


def test_an_expired_run_scoped_token_is_refused(client: TestClient) -> None:
    token = mint_autocheck_run_token(
        SECRET,
        assignment_id=ASSIGNMENT,
        response_id=RESPONSE,
        run_id=17,
        expires_at=int(time.time()) - 1,
    )
    assert _post(client, token, response_id=RESPONSE, autocheck_run_id=17).status_code == 401


def test_a_staff_session_cookie_does_not_authenticate_this_endpoint(client: TestClient) -> None:
    """Deliberately not the staff gate: this endpoint answers containers, not people."""
    client.cookies.set("token", "segel-token")
    response = client.post(
        "/ai/internal/check",
        json={"assignment_id": ASSIGNMENT, "attempt_key": "a1"},
    )
    assert response.status_code == 401


def test_a_rotated_token_locks_out_the_previous_one(client: TestClient, services: Services) -> None:
    old = _token(services)
    services.store.rotate_autocheck_token("segel1")
    assert _post(client, old).status_code == 401
    assert _post(client, _token(services)).status_code == 200


def test_the_mcp_token_does_not_authenticate_a_check(client: TestClient, services: Services) -> None:
    """Both derive from Hive's secret; disclosing one must not grant the other."""
    mcp = mcp_bearer_token(SECRET, services.store.mcp_token_generation())
    assert _post(client, mcp).status_code == 401


def test_a_valid_token_with_the_feature_off_is_refused_rather_than_run(
    client: TestClient,
    services: Services,
) -> None:
    response = _post(client, _token(services))
    assert response.status_code == 200
    assert response.json()["allowed"] is False
    assert response.json()["reason"] == "feature_disabled"
    assert services.ledger.spent(ASSIGNMENT) == 0


def test_check_response_carries_the_trusted_program_title(client: TestClient, services: Services) -> None:
    services.store.set_autocheck_title(CONTEXT.program_id, "Cyber mentor", "segel1")

    response = _post(client, _token(services))

    assert response.json()["autocheck_title"] == "Cyber mentor"


def test_a_valid_inline_file_is_accepted_before_feature_policy_runs(
    client: TestClient,
    services: Services,
) -> None:
    response = _post(
        client,
        _token(services),
        files=[
            {
                "filename": "Dani project.pdf",
                "media_type": "application/pdf",
                "data_base64": "JVBERi0=",
            },
        ],
    )
    assert response.status_code == 200
    assert response.json()["reason"] == "feature_disabled"


def test_staff_rubrics_are_accepted_and_the_wire_always_returns_values(
    client: TestClient,
    services: Services,
) -> None:
    response = _post(
        client,
        _token(services),
        rubric_fields=[
            {
                "id": 41,
                "name": "תיעוד",
                "description": "Score from 1 to 6",
                "type": "number",
                "lower_limit": 1,
                "upper_limit": 6,
                "choices": [],
            },
        ],
    )
    assert response.status_code == 200
    assert response.json()["rubric_values"] == []


def test_an_impossible_rubric_range_is_rejected_before_spending(
    client: TestClient,
    services: Services,
) -> None:
    response = _post(
        client,
        _token(services),
        rubric_fields=[
            {
                "id": 41,
                "name": "Score",
                "type": "number",
                "lower_limit": 6,
                "upper_limit": 1,
            },
        ],
    )
    assert response.status_code == 422
    assert services.ledger.spent(ASSIGNMENT) == 0


def test_malformed_file_data_is_rejected_before_budget_is_spent(
    client: TestClient,
    services: Services,
) -> None:
    response = _post(
        client,
        _token(services),
        files=[
            {
                "filename": "project.pdf",
                "media_type": "application/pdf",
                "data_base64": "not Base64!",
            },
        ],
    )
    assert response.status_code == 422
    assert services.ledger.spent(ASSIGNMENT) == 0


def test_an_unknown_assignment_is_refused_without_spending(client: TestClient, services: Services) -> None:
    services.store.set_features({"ai_autocheck": True}, "segel1")
    response = _post(client, _token(services), assignment_id=999999)
    assert response.json()["reason"] == "unknown_assignment"
    assert services.ledger.spent(999999) == 0


def test_an_unverified_autocheck_run_is_refused_without_a_grant(
    client: TestClient,
    services: Services,
) -> None:
    response = _post(client, _token(services), response_id=RESPONSE, autocheck_run_id=999)
    assert response.json()["reason"] == "invalid_autocheck_rerun"
    assert services.ledger.granted(ASSIGNMENT) == 0


def test_an_initial_autocheck_run_does_not_refresh_budget(client: TestClient, services: Services) -> None:
    response = _post(client, _token(services), response_id=RESPONSE, autocheck_run_id=17)
    assert response.json()["reason"] == "feature_disabled"
    assert services.ledger.granted(ASSIGNMENT) == 0


def test_a_verified_manual_rerun_refreshes_budget_once(client: TestClient, services: Services) -> None:
    first = _post(client, _token(services), response_id=RESPONSE, autocheck_run_id=18)
    second = _post(client, _token(services), response_id=RESPONSE, autocheck_run_id=18)
    assert first.json()["reason"] == "feature_disabled"
    assert second.json()["reason"] == "feature_disabled"
    assert services.ledger.granted(ASSIGNMENT) == 1


def test_the_caller_cannot_choose_whose_budget_is_spent(client: TestClient, services: Services) -> None:
    """The hanich comes from Hive, not from the container: there is no field for it on the wire."""
    services.store.set_features({"ai_autocheck": True}, "segel1")
    response = _post(client, _token(services), hanich_id=1234)
    assert response.status_code == 200
    assert "hanich_id" not in response.json()

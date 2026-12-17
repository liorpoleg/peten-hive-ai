"""The /ai/ surface: staff-only, auditable, and refusing over-reaching providers."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from hive_ai import collective
from hive_ai.config import Settings
from hive_ai.egress import EgressClass
from hive_ai.hive.identity import ActingUser, IdentityError, IdentityResolver
from hive_ai.hive.readonly_db import Program, ReadOnlyHiveDatabase
from hive_ai.providers.base import ModelCatalog, ModelChoice
from hive_ai.store import db
from hive_ai.store.audit import AuditLog
from hive_ai.store.settings_store import SettingsStore
from hive_ai.web.app import Services, create_app

SEGEL = ActingUser(username="segel1", clearance=3)
HANICH = ActingUser(username="hanich7", clearance=1)


class StubIdentityResolver(IdentityResolver):
    """Resolve tokens without a running Hive."""

    def __init__(self, users: dict[str, ActingUser]) -> None:
        self._users = users

    def resolve(self, token: str) -> ActingUser:
        user = self._users.get(token)
        if user is None:
            msg = "Unknown session token"
            raise IdentityError(msg)
        return user

    def close(self) -> None:
        return None


class StubProgramDatabase(ReadOnlyHiveDatabase):
    def __init__(self) -> None:
        return None

    def programs(self) -> list[Program]:
        return [Program(id=2, name="גדול"), Program(id=7, name="Amnon")]


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    conn = db.connect(":memory:")
    yield conn
    conn.close()


def _settings(*, locked: bool = False) -> Settings:
    return Settings(
        core_base_url="http://core:3000",
        readonly_database_url="",
        state_path="/tmp/unused",
        default_egress_ceiling=EgressClass.IN_CLUSTER,
        egress_ceiling_locked=locked,
        public_base_url="/ai",
        time_zone="Asia/Jerusalem",
        poll_interval_seconds=30.0,
    )


@pytest.fixture
def services(connection: sqlite3.Connection) -> Services:
    settings = _settings()
    return Services(
        settings=settings,
        connection=connection,
        identity=StubIdentityResolver({"segel-token": SEGEL, "hanich-token": HANICH}),
        database=None,
    )


@pytest.fixture
def client(services: Services) -> Iterator[TestClient]:
    """Build a client already carrying a staff session cookie."""
    with TestClient(create_app(services), cookies={"token": "segel-token"}) as test_client:
        yield test_client


@pytest.fixture
def anonymous_client(services: Services) -> Iterator[TestClient]:
    """Build a client with no session at all."""
    with TestClient(create_app(services)) as test_client:
        yield test_client


@pytest.fixture
def hanich_client(services: Services) -> Iterator[TestClient]:
    """Build a client carrying a student's session cookie."""
    with TestClient(create_app(services), cookies={"token": "hanich-token"}) as test_client:
        yield test_client


def test_dashboard_requires_a_session(anonymous_client: TestClient) -> None:
    assert anonymous_client.get("/ai/").status_code == 401


def test_dashboard_refuses_a_hanich(hanich_client: TestClient) -> None:
    """Defence in depth: nginx blocks students first, and the sidecar blocks them again."""
    response = hanich_client.get("/ai/")
    assert response.status_code == 403


def test_dashboard_serves_staff(client: TestClient) -> None:
    response = client.get("/ai/")
    assert response.status_code == 200
    assert "in_cluster" in response.text


def test_healthz_needs_no_session(client: TestClient) -> None:
    response = client.get("/ai/healthz")
    assert response.status_code == 200
    assert response.json()["egress_ceiling"] == "in_cluster"


def test_help_draft_capabilities_require_a_checker_bearer_token(client: TestClient) -> None:
    """The JSON API never treats a staff cookie as authority to spend a budget."""
    assert client.get("/ai/api/capabilities").status_code == 401

    response = client.get("/ai/api/capabilities", headers={"Authorization": "Bearer segel-token"})
    assert response.status_code == 200
    assert response.json()["help_reply"] == {
        "enabled": False,
        "available": False,
        "reason": "feature_disabled",
    }
    assert response.json()["collective_autocheck"] == {
        "enabled": True,
        "available": False,
        "reason": "no_provider",
    }


def test_collective_preview_requires_a_provider(client: TestClient) -> None:
    response = client.post(
        "/ai/api/collective-reviews/preview",
        headers={"Authorization": "Bearer segel-token"},
        json={"exercise_id": 9, "relative_weight": 35},
    )
    assert response.status_code == 503
    assert response.json()["errors"][0]["code"] == "no_provider"


def test_collective_preview_is_generated_then_reweighted_without_a_second_model_call(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client.post(
        "/ai/settings/provider",
        data={
            "kind": "openai_compatible",
            "endpoint": "http://model:8080",
            "model": "review-model",
            "egress_class": "in_cluster",
        },
        follow_redirects=False,
    )
    context = collective.CollectiveContext(
        exercise_id=9,
        program_id=1,
        program_name="Cyber",
        subject_name="Python",
        module_name="Functions",
        exercise_name="Calculator",
        rubrics=(collective.CollectiveRubric(41, "Correctness", "", "number", 1, 4),),
        submissions=(
            collective.CollectiveSubmission(10, 7, 101, "assignment:10:response:101", "one"),
            collective.CollectiveSubmission(11, 8, 102, "assignment:11:response:102", "two"),
        ),
    )

    class StubCollectiveClient:
        def __init__(self, *_: object, **__: object) -> None:
            return None

        def load(self, exercise_id: int) -> collective.CollectiveContext:
            assert exercise_id == 9
            return context

        def close(self) -> None:
            return None

    calls = 0

    def generate(*_: object, **__: object) -> collective.GeneratedCollectiveReview:
        nonlocal calls
        calls += 1
        return collective.GeneratedCollectiveReview(
            generation=[
                {
                    "assignment_id": assignment_id,
                    "hanich_id": hanich_id,
                    "response_id": response_id,
                    "key": f"assignment:{assignment_id}:response:{response_id}",
                    "rubrics": [
                        {"field_id": 41, "absolute_score": 2, "cohort_score": 4, "explanation": "Evidence"}
                    ],
                }
                for assignment_id, hanich_id, response_id in ((10, 7, 101), (11, 8, 102))
            ],
            model="review-model",
            egress_class="in_cluster",
            input_tokens=20,
            output_tokens=10,
        )

    monkeypatch.setattr(collective, "HiveCollectiveClient", StubCollectiveClient)
    monkeypatch.setattr(collective, "generate", generate)
    headers = {"Authorization": "Bearer segel-token"}
    first = client.post(
        "/ai/api/collective-reviews/preview",
        headers=headers,
        json={"exercise_id": 9, "relative_weight": 35},
    )
    second = client.post(
        "/ai/api/collective-reviews/preview",
        headers=headers,
        json={"exercise_id": 9, "relative_weight": 100},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["results"][0]["rubrics"][0]["content"] == "3"
    assert second.json()["results"][0]["rubrics"][0]["content"] == "4"
    assert second.json()["reused_generation"] is True
    assert calls == 1


def test_persona_edit_is_stored_and_audited(client: TestClient, connection: sqlite3.Connection) -> None:
    response = client.post(
        "/ai/personas/2",
        data={"program_name": "גדול", "markdown": "# פרסונה\n\nטון ענייני, בעברית."},
        follow_redirects=False,
    )
    assert response.status_code == 303

    persona = SettingsStore(connection).persona(2, "גדול")
    assert "טון ענייני" in persona.markdown
    assert persona.updated_by == "segel1"

    actions = [entry.action for entry in AuditLog(connection).recent()]
    assert "persona.updated" in actions


def test_student_features_default_off_and_staff_preview_defaults_on(
    client: TestClient,
    connection: sqlite3.Connection,
) -> None:
    store = SettingsStore(connection)
    assert store.features() == {
        "ai_autocheck": False,
        "help_suggestion": False,
        "collective_rubric_review": True,
    }

    client.post(
        "/ai/settings/features",
        data={"ai_autocheck": "true"},
        follow_redirects=False,
    )
    features = store.features()
    assert features["ai_autocheck"] is True
    assert features["help_suggestion"] is False
    assert features["collective_rubric_review"] is False
    assert "features.updated" in [entry.action for entry in AuditLog(connection).recent()]


def test_program_autocheck_title_is_editable_and_audited(
    client: TestClient,
    services: Services,
    connection: sqlite3.Connection,
) -> None:
    services.database = StubProgramDatabase()

    page = client.get("/ai/settings")
    assert "גדול" in page.text
    assert 'value="AI review"' in page.text

    response = client.post(
        "/ai/settings/autocheck-title",
        data={"program_id": 2, "title": "בדיקת AI"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert SettingsStore(connection).autocheck_title(2) == "בדיקת AI"
    assert 'value="בדיקת AI"' in client.get("/ai/settings").text
    assert "settings.autocheck_title_changed" in [entry.action for entry in AuditLog(connection).recent()]


def test_blank_autocheck_title_restores_the_default(
    client: TestClient,
    services: Services,
    connection: sqlite3.Connection,
) -> None:
    services.database = StubProgramDatabase()
    store = SettingsStore(connection)
    store.set_autocheck_title(7, "Mentor bot", "segel1")

    client.post(
        "/ai/settings/autocheck-title",
        data={"program_id": 7, "title": ""},
        follow_redirects=False,
    )

    assert store.autocheck_title(7) == "AI review"


def test_provider_exceeding_the_ceiling_is_refused_and_not_stored(
    client: TestClient,
    connection: sqlite3.Connection,
) -> None:
    response = client.post(
        "/ai/settings/provider",
        data={
            "kind": "openai_compatible",
            "endpoint": "https://api.openai.com",
            "model": "some-model",
            "egress_class": "public_internet",
            "credential_env_var": "HIVE_AI_PROVIDER_KEY",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert SettingsStore(connection).provider() is None
    assert "provider.refused" in [entry.action for entry in AuditLog(connection).recent()]


def test_in_cluster_provider_is_accepted_and_stored(client: TestClient, connection: sqlite3.Connection) -> None:
    client.post(
        "/ai/settings/provider",
        data={
            "kind": "openai_compatible",
            "endpoint": "http://model:8080",
            "model": "big-open-model",
            "egress_class": "in_cluster",
        },
        follow_redirects=False,
    )
    provider = SettingsStore(connection).provider()
    assert provider is not None
    assert provider.model == "big-open-model"
    assert provider.egress_class is EgressClass.IN_CLUSTER


def test_credentials_are_referenced_by_name_never_stored(
    client: TestClient,
    connection: sqlite3.Connection,
) -> None:
    client.post(
        "/ai/settings/provider",
        data={
            "kind": "openai_compatible",
            "endpoint": "http://model:8080",
            "model": "big-open-model",
            "egress_class": "in_cluster",
            "credential_env_var": "HIVE_AI_PROVIDER_KEY",
        },
        follow_redirects=False,
    )
    stored = connection.execute("SELECT value FROM settings WHERE key = 'provider'").fetchone()
    assert "HIVE_AI_PROVIDER_KEY" in stored["value"]
    assert "secret" not in stored["value"]


def test_staff_can_raise_the_ceiling_and_then_trust_azure(
    client: TestClient,
    connection: sqlite3.Connection,
) -> None:
    """The ceiling is staff-owned: a course that trusts a VNet-attached Azure endpoint says so.

    Before raising it, a network-attached provider is refused. After, the same provider is
    accepted. Enforcement never went away; only the value staff chose changed.
    """
    azure = {
        "kind": "azure_ai_foundry",
        "endpoint": "https://course.privatelink.openai.azure.com",
        "model": "gpt-deployment",
        "egress_class": "network_attached",
        "credential_env_var": "HIVE_AI_PROVIDER_KEY",
    }
    client.post("/ai/settings/provider", data=azure, follow_redirects=False)
    assert SettingsStore(connection).provider() is None

    client.post("/ai/settings/egress", data={"egress_ceiling": "network_attached"}, follow_redirects=False)
    client.post("/ai/settings/provider", data=azure, follow_redirects=False)

    provider = SettingsStore(connection).provider()
    assert provider is not None
    assert provider.egress_class is EgressClass.NETWORK_ATTACHED


def test_ceiling_change_is_audited(client: TestClient, connection: sqlite3.Connection) -> None:
    client.post("/ai/settings/egress", data={"egress_ceiling": "public_internet"}, follow_redirects=False)
    entries = AuditLog(connection).recent()
    changed = [entry for entry in entries if entry.action == "egress_ceiling.changed"]
    assert changed
    assert "in_cluster -> public_internet" in changed[0].detail
    assert changed[0].actor == "segel1"


def test_lowering_the_ceiling_below_the_active_provider_is_refused(
    client: TestClient,
    connection: sqlite3.Connection,
) -> None:
    """Staff are told what to change rather than silently losing their provider."""
    client.post("/ai/settings/egress", data={"egress_ceiling": "network_attached"}, follow_redirects=False)
    client.post(
        "/ai/settings/provider",
        data={
            "kind": "azure_ai_foundry",
            "endpoint": "https://course.privatelink.openai.azure.com",
            "model": "gpt-deployment",
            "egress_class": "network_attached",
            "credential_env_var": "HIVE_AI_PROVIDER_KEY",
        },
        follow_redirects=False,
    )
    client.post("/ai/settings/egress", data={"egress_ceiling": "in_cluster"}, follow_redirects=False)

    store = SettingsStore(connection)
    assert store.egress_ceiling(EgressClass.IN_CLUSTER) is EgressClass.NETWORK_ATTACHED
    assert store.provider() is not None
    assert "egress_ceiling.refused" in [entry.action for entry in AuditLog(connection).recent()]


def test_removing_the_provider_unblocks_lowering_the_ceiling(
    client: TestClient,
    connection: sqlite3.Connection,
) -> None:
    """The full round trip: raise, select, stand down, lower again."""
    client.post("/ai/settings/egress", data={"egress_ceiling": "network_attached"}, follow_redirects=False)
    client.post(
        "/ai/settings/provider",
        data={
            "kind": "azure_ai_foundry",
            "endpoint": "https://course.privatelink.openai.azure.com",
            "model": "gpt-deployment",
            "egress_class": "network_attached",
            "credential_env_var": "HIVE_AI_PROVIDER_KEY",
        },
        follow_redirects=False,
    )
    client.post("/ai/settings/provider/clear", follow_redirects=False)
    client.post("/ai/settings/egress", data={"egress_ceiling": "in_cluster"}, follow_redirects=False)

    store = SettingsStore(connection)
    assert store.provider() is None
    assert store.egress_ceiling(EgressClass.IN_CLUSTER) is EgressClass.IN_CLUSTER
    assert "provider.cleared" in [entry.action for entry in AuditLog(connection).recent()]


def test_default_ceiling_is_still_no_egress(client: TestClient) -> None:
    """A course that never touches the setting has no egress."""
    assert client.get("/ai/healthz").json()["egress_ceiling"] == "in_cluster"


def test_a_locked_deployment_refuses_ceiling_changes(connection: sqlite3.Connection) -> None:
    """The opt-in escape hatch for a deployment with a policy obligation. Off by default."""
    services = Services(
        settings=_settings(locked=True),
        connection=connection,
        identity=StubIdentityResolver({"segel-token": SEGEL}),
        database=None,
    )
    with TestClient(create_app(services), cookies={"token": "segel-token"}) as locked_client:
        locked_client.post(
            "/ai/settings/egress",
            data={"egress_ceiling": "public_internet"},
            follow_redirects=False,
        )
    assert SettingsStore(connection).egress_ceiling(EgressClass.IN_CLUSTER) is EgressClass.IN_CLUSTER
    assert "egress_ceiling.refused" in [entry.action for entry in AuditLog(connection).recent()]


def test_checkers_brief_can_be_enabled_for_a_trusted_public_internet_provider(
    client: TestClient,
    services: Services,
    connection: sqlite3.Connection,
) -> None:
    client.post(
        "/ai/settings/egress",
        data={"egress_ceiling": "public_internet", "allow_checkers_brief_off_cluster": "true"},
        follow_redirects=False,
    )
    client.post(
        "/ai/settings/provider",
        data={
            "kind": "openai_compatible",
            "endpoint": "https://api.openai.com",
            "model": "some-model",
            "egress_class": "public_internet",
            "credential_env_var": "HIVE_AI_PROVIDER_KEY",
        },
        follow_redirects=False,
    )
    page = client.get("/ai/").text
    assert services.redaction_policy().include_checkers_brief is True
    assert "Checker notes are not included" not in page


def test_detecting_models_stores_a_catalog_and_never_a_provider(
    client: TestClient,
    connection: sqlite3.Connection,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Detection fills the picker. It is not a back door to saving an unchecked provider."""
    monkeypatch.setattr(
        "hive_ai.web.app.discover_models",
        lambda *_args, **_kwargs: ModelCatalog(models=(ModelChoice(id="llama-3.3-70b", description="vllm"),)),
    )
    response = client.post(
        "/ai/settings/provider/detect",
        data={
            "kind": "openai_compatible",
            "endpoint": "http://model:8080",
            "model": "",
            "egress_class": "in_cluster",
        },
    )
    assert response.status_code == 200
    # The list is rendered against the fields it was detected from, not after a redirect that
    # would have thrown the typed endpoint away.
    assert "llama-3.3-70b" in response.text
    assert 'value="http://model:8080"' in response.text

    store = SettingsStore(connection)
    assert store.provider() is None
    catalog = store.model_catalog("openai_compatible", "http://model:8080")
    assert catalog is not None
    assert catalog.models[0].id == "llama-3.3-70b"
    assert "provider.detected" in [entry.action for entry in AuditLog(connection).recent()]


def test_a_catalog_is_never_offered_for_a_different_endpoint(
    client: TestClient,
    connection: sqlite3.Connection,
) -> None:
    """Plausible-looking names that do not exist on this resource are worse than no names."""
    store = SettingsStore(connection)
    store.set_model_catalog(
        "openai_compatible",
        "http://model:8080",
        ModelCatalog(models=(ModelChoice(id="llama-3.3-70b"),)),
        "segel1",
    )
    assert store.model_catalog("openai_compatible", "http://other:8080") is None
    assert store.model_catalog("azure_ai_foundry", "http://model:8080") is None


def test_detection_above_the_ceiling_is_refused_and_audited(
    client: TestClient,
    connection: sqlite3.Connection,
) -> None:
    """The ceiling gates the listing call too, so it cannot be used to probe a banned endpoint."""
    response = client.post(
        "/ai/settings/provider/detect",
        data={
            "kind": "openai_compatible",
            "endpoint": "https://api.openai.com",
            "model": "",
            "egress_class": "public_internet",
            "credential_env_var": "HIVE_AI_PROVIDER_KEY",
        },
    )
    assert response.status_code == 200
    assert "exceeds the course ceiling" in response.text
    assert SettingsStore(connection).model_catalog("openai_compatible", "https://api.openai.com") is None
    assert "provider.detection_failed" in [entry.action for entry in AuditLog(connection).recent()]


def test_a_detected_api_version_fills_an_empty_field_but_not_a_chosen_one(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "hive_ai.web.app.discover_models",
        lambda *_args, **_kwargs: ModelCatalog(api_version="2024-10-21", api_versions=("2024-10-21",)),
    )
    azure = {
        "kind": "azure_ai_foundry",
        "endpoint": "https://course.privatelink.openai.azure.com",
        "model": "",
        "egress_class": "network_attached",
        "credential_env_var": "HIVE_AI_PROVIDER_KEY",
    }
    client.post("/ai/settings/egress", data={"egress_ceiling": "network_attached"}, follow_redirects=False)

    detected = client.post("/ai/settings/provider/detect", data={**azure, "api_version": ""})
    assert 'name="api_version" list="api-version-options"' in detected.text
    assert 'value="2024-10-21"' in detected.text

    kept = client.post("/ai/settings/provider/detect", data={**azure, "api_version": "2024-02-01"})
    assert 'value="2024-02-01"' in kept.text


def test_prompt_edit_is_stored(client: TestClient, connection: sqlite3.Connection) -> None:
    client.post(
        "/ai/prompts/review",
        data={"markdown": "Review the submission and explain every concern."},
        follow_redirects=False,
    )
    assert "explain every concern" in SettingsStore(connection).prompt("review")


def test_unknown_prompt_task_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/ai/prompts/not_a_task",
        data={"markdown": "x"},
        follow_redirects=False,
    )
    assert response.status_code == 400


def test_unhelpful_flag_is_recorded(client: TestClient, connection: sqlite3.Connection) -> None:
    client.post(
        "/ai/feedback",
        data={"output_ref": "assignment:1:review", "note": "contradicted the checker"},
        follow_redirects=False,
    )
    row = connection.execute("SELECT helpful FROM feedback_flags WHERE output_ref = ?", ("assignment:1:review",))
    assert row.fetchone()["helpful"] == 0


def test_audit_page_renders_for_staff(client: TestClient) -> None:
    response = client.get("/ai/audit")
    assert response.status_code == 200

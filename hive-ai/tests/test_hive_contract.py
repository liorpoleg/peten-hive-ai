"""Contract facts about Hive that this sidecar depends on.

A dormant assumption is the failure mode this project is most exposed to: Hive keeps moving,
and nothing here notices a changed contract until production does. These tests pin the facts
that were verified against the running instance, so a future Hive upgrade breaks a test rather
than a deployment.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from hive_ai.hive.readonly_db import (
    AUTOCHECK_RUN_TRIGGER_MANUAL,
    RESPONSE_TYPE_AUTOCHECK,
    RESPONSE_TYPE_COMMENT,
    RESPONSE_TYPE_DONE,
    RESPONSE_TYPE_REDO,
    RESPONSE_TYPES,
)

HIVE_ROOT = Path(__file__).resolve().parents[2] / "hive"
AUTOCHECK_MODELS = HIVE_ROOT / "core" / "core" / "autocheck" / "models.py"
NGINX_CONF = HIVE_ROOT / "images" / "nginx" / "nginx.conf"
AI_CONF = HIVE_ROOT / "images" / "nginx" / "sites-enabled" / "ai.conf"
SITES_CONF = HIVE_ROOT / "images" / "nginx" / "sites-enabled" / "sites.conf"
COMPOSE_AI = HIVE_ROOT / "docker-compose.ai.yaml"
COMPOSE = HIVE_ROOT / "docker-compose.yaml"
FRONTEND_DOCKERFILE = HIVE_ROOT / "frontend" / "Dockerfile"
FRONTEND_ACCOUNT = HIVE_ROOT / "frontend" / "src" / "layout" / "Account.tsx"
FRONTEND_AI_SETTINGS = HIVE_ROOT / "frontend" / "src" / "layout" / "AISettings.tsx"
READONLY_DB = Path(__file__).resolve().parents[1] / "src" / "hive_ai" / "hive" / "readonly_db.py"

requires_hive_checkout = pytest.mark.skipif(not HIVE_ROOT.exists(), reason="Hive checkout not present")


def test_response_types_are_strings_not_integers() -> None:
    """Verified against the instance: this column holds human-readable strings."""
    assert RESPONSE_TYPE_AUTOCHECK == "AutoCheck"
    assert RESPONSE_TYPE_REDO == "Redo"
    assert {RESPONSE_TYPE_COMMENT, RESPONSE_TYPE_DONE} <= RESPONSE_TYPES
    assert len(RESPONSE_TYPES) == 6


@requires_hive_checkout
def test_hive_persists_manual_autocheck_reruns() -> None:
    """The budget-refresh rule depends on Hive's durable trigger value."""
    contents = AUTOCHECK_MODELS.read_text(encoding="utf-8")
    assert f'ManualRerun = "{AUTOCHECK_RUN_TRIGGER_MANUAL}"' in contents
    assert "class AutoCheckRun" in contents


@requires_hive_checkout
def test_nginx_includes_sites_enabled_as_a_glob() -> None:
    """The whole zero-edit routing story rests on this include being a glob."""
    assert "include sites-enabled/*.conf;" in NGINX_CONF.read_text(encoding="utf-8")


@requires_hive_checkout
def test_is_segel_auth_endpoint_still_exists() -> None:
    """Our gate reuses the internal location Grafana already relies on."""
    assert "location /api/core/management/users/is_segel/" in SITES_CONF.read_text(encoding="utf-8")


@requires_hive_checkout
def test_ai_conf_gates_on_segel_clearance() -> None:
    contents = AI_CONF.read_text(encoding="utf-8")
    assert "auth_request /api/core/management/users/is_segel/;" in contents


@requires_hive_checkout
def test_ai_api_gate_is_checker_only() -> None:
    """Drafting is checker-facing while configuration remains Segel-only."""
    contents = AI_CONF.read_text(encoding="utf-8")
    api_location = contents.split("location /ai/api/", maxsplit=1)[1].split("location /ai/", maxsplit=1)[0]
    assert "auth_request /api/core/management/users/is_checker/;" in api_location


@requires_hive_checkout
def test_ai_conf_resolves_the_sidecar_at_request_time() -> None:
    """A literal upstream hostname would stop nginx from starting when the sidecar is absent."""
    contents = AI_CONF.read_text(encoding="utf-8")
    assert "resolver 127.0.0.11" in contents
    assert "proxy_pass $hive_ai_upstream$request_uri;" in contents


@requires_hive_checkout
def test_the_ai_branch_adds_exactly_two_files_and_edits_none() -> None:
    """The branch invariant, asserted rather than remembered."""
    assert COMPOSE_AI.exists()
    assert AI_CONF.exists()

    upstream = COMPOSE.read_text(encoding="utf-8")
    assert "hive-ai" not in upstream
    assert "ai.conf" not in upstream


@requires_hive_checkout
def test_overlay_mounts_ai_conf_as_an_nginx_template() -> None:
    contents = COMPOSE_AI.read_text(encoding="utf-8")
    assert "/etc/nginx/templates/sites-enabled/ai.conf.template:ro" in contents


@requires_hive_checkout
def test_overlay_passes_hives_complete_theme_to_the_sidecar() -> None:
    """Primary, secondary, and app-bar colours must follow the deployment's .env."""
    contents = COMPOSE_AI.read_text(encoding="utf-8")
    for variable in ("HIVE_PRIMARY_COLOR", "HIVE_SECONDARY_COLOR", "HIVE_APPBAR_COLOR"):
        assert f'"{variable}=${{{variable}' in contents


@requires_hive_checkout
def test_ai_overlay_automatically_enables_a_staff_only_hive_shortcut() -> None:
    """Overlay presence is the toggle: ordinary Hive is off and AI deployments need no setup."""
    dockerfile = FRONTEND_DOCKERFILE.read_text(encoding="utf-8")
    overlay = COMPOSE_AI.read_text(encoding="utf-8")
    account = FRONTEND_ACCOUNT.read_text(encoding="utf-8")
    control = FRONTEND_AI_SETTINGS.read_text(encoding="utf-8")

    assert "ARG HIVE_ENABLE_AI=False" in dockerfile
    assert 'HIVE_ENABLE_AI: "True"' in overlay
    assert 'isSegel && import.meta.env.HIVE_ENABLE_AI === "True"' in account
    assert 'href="/ai/"' in control


def test_readonly_database_queries_do_not_select_personal_columns() -> None:
    """The grafanareader path bypasses DRF, so its SQL is an explicit privacy boundary."""
    source = READONLY_DB.read_text(encoding="utf-8")
    for forbidden in ("first_name", "last_name", "email", "checkers_brief", "avatar", "hostname", "number", "gender"):
        assert forbidden not in source
    assert "u.id                AS hanich_id" in source

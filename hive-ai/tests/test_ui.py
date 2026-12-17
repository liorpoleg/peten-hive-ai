"""The /ai/ chrome: Hive's own branding, its own typeface, and its own nav.

These are not aesthetic assertions. Each one pins a fact that makes the surface read as part of
Hive rather than as a bolted-on tool, and each one breaks silently if it regresses: a hardcoded
colour survives a rebrand, a missing label renders an empty cell, an unmarked tab leaves the nav
with nothing highlighted.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hive_ai.config import Settings, darken
from hive_ai.egress import EgressClass
from hive_ai.hive.identity import ActingUser, IdentityError, IdentityResolver
from hive_ai.store import db
from hive_ai.store.settings_store import FEATURE_FLAGS, PROMPT_TASKS
from hive_ai.web.app import STATIC_DIRECTORY, TEMPLATES_DIRECTORY, Services, _active_tab, create_app
from hive_ai.web.formatting import when
from hive_ai.web.labels import EGRESS_LABELS, FEATURE_LABELS, PROMPT_LABELS

SEGEL = ActingUser(username="segel1", clearance=3)


class StubIdentityResolver(IdentityResolver):
    """Resolve one staff token without a running Hive."""

    def __init__(self) -> None:
        return None

    def resolve(self, token: str) -> ActingUser:
        if token != "segel-token":
            msg = "Unknown session token"
            raise IdentityError(msg)
        return SEGEL

    def close(self) -> None:
        return None


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    conn = db.connect(":memory:")
    yield conn
    conn.close()


def _settings(**overrides: object) -> Settings:
    defaults: dict[str, object] = {
        "core_base_url": "http://core:3000",
        "readonly_database_url": "",
        "state_path": "/tmp/unused",
        "default_egress_ceiling": EgressClass.IN_CLUSTER,
        "egress_ceiling_locked": False,
        "public_base_url": "/ai",
        "time_zone": "Asia/Jerusalem",
        "poll_interval_seconds": 30.0,
    }
    return Settings(**{**defaults, **overrides})  # type: ignore[arg-type]


def _client(connection: sqlite3.Connection, settings: Settings) -> TestClient:
    services = Services(
        settings=settings,
        connection=connection,
        identity=StubIdentityResolver(),
        database=None,
    )
    return TestClient(create_app(services), cookies={"token": "segel-token"})


@pytest.fixture
def client(connection: sqlite3.Connection) -> Iterator[TestClient]:
    with _client(connection, _settings()) as test_client:
        yield test_client


def test_the_page_wears_hives_branding_not_a_hardcoded_one(connection: sqlite3.Connection) -> None:
    """A course that rebrands Hive rebrands /ai/ with it.

    The colours and the logo come from the same environment variables Hive's own frontend
    reads, so this is the test that a rebrand does not leave the sidecar green.
    """
    settings = _settings(
        site_title="Kehila",
        logo_filename="kehila.svg",
        brand_color="#8b1fa9",
        secondary_color="#d97706",
        appbar_color="#31114a",
    )
    with _client(connection, settings) as client:
        page = client.get("/ai/").text

    assert "--brand: #8b1fa9" in page
    assert "--secondary: #d97706" in page
    assert "--appbar: #31114a" in page
    assert 'src="/static/kehila.svg"' in page
    assert "Kehila" in page
    assert "#0da779" not in page


def test_hives_three_theme_colours_are_read_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The sidecar consumes the same complete palette as Hive's frontend."""
    monkeypatch.setenv("HIVE_PRIMARY_COLOR", "#102030")
    monkeypatch.setenv("HIVE_SECONDARY_COLOR", "#405060")
    monkeypatch.setenv("HIVE_APPBAR_COLOR", "#708090")

    settings = Settings.from_environment()

    assert settings.brand_color == "#102030"
    assert settings.secondary_color == "#405060"
    assert settings.appbar_color == "#708090"


def test_the_navigation_is_centered_like_hives(client: TestClient) -> None:
    """Equal outer tracks keep the menu centred despite different side content widths."""
    page = client.get("/ai/").text
    stylesheet = (STATIC_DIRECTORY / "hive-ai.css").read_text(encoding="utf-8")

    assert 'class="appbar__brand"' in page
    assert 'class="appbar__actions"' in page
    assert "appbar__spacer" not in page
    assert "grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);" in stylesheet
    assert "justify-self: center;" in stylesheet


def test_the_appbar_has_hives_mui_elevation_overlay() -> None:
    """Hive's AppBar keeps Paper's elevation-4 dark-mode overlay even without a shadow."""
    stylesheet = (STATIC_DIRECTORY / "hive-ai.css").read_text(encoding="utf-8")

    assert "background-color: var(--appbar);" in stylesheet
    assert "linear-gradient(rgba(255 255 255 / 0.092), rgba(255 255 255 / 0.092))" in stylesheet


def test_the_navigation_moves_like_hives(client: TestClient) -> None:
    """The selected indicator glides across pages and tab presses retain MUI's ripple."""
    page = client.get("/ai/").text
    stylesheet = (STATIC_DIRECTORY / "hive-ai.css").read_text(encoding="utf-8")

    assert page.count('class="tab__indicator"') == 1
    assert "view-transition-name: ai-tab-indicator;" in stylesheet
    assert "::view-transition-group(ai-tab-indicator)" in stylesheet
    assert ".tab:active::before" in stylesheet
    assert "@media (prefers-reduced-motion: reduce)" in stylesheet
    hover_rule = stylesheet.split(".tab:hover {", 1)[1].split("}", 1)[0]
    assert "background" not in hover_rule


def test_the_logo_is_hives_own_url_not_a_vendored_copy(client: TestClient) -> None:
    """Loading the logo from /static/ keeps one source of truth for it.

    nginx already serves that path, so the sidecar never holds a second copy that could drift
    from whatever Hive is actually displaying.
    """
    assert 'src="/static/logo.svg"' in client.get("/ai/").text


def test_the_brand_hover_shade_matches_muis_derivation() -> None:
    """MUI computes palette.primary.dark rather than reading it, so we compute it the same way."""
    assert darken("#0da779") == "#097555"
    # 255 * 0.7 lands just below 178.5 in binary floating point, so it rounds down, exactly as
    # it does in MUI's own JavaScript.
    assert darken("#ffffff") == "#b2b2b2"
    assert darken("#fff") == "#b2b2b2"
    assert darken("not a colour") == "not a colour"


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/ai/", "Overview"),
        ("/ai/personas", "Personas"),
        ("/ai/prompts", "Prompts"),
        ("/ai/settings", "Settings"),
        ("/ai/audit", "Audit"),
    ],
)
def test_the_current_section_is_marked_in_the_nav(client: TestClient, path: str, expected: str) -> None:
    """Exactly one tab carries aria-current, and it is the one the request landed on."""
    page = client.get(path).text
    marked = [line for line in page.splitlines() if 'aria-current="page"' in line]
    assert len(marked) == 1
    # The label sits on the line after the anchor's attributes.
    index = page.splitlines().index(marked[0])
    assert expected in "\n".join(page.splitlines()[index : index + 3])


def test_a_nested_page_still_marks_its_section() -> None:
    """/ai/personas/2 belongs to Personas, not to Overview."""
    assert _active_tab("/ai/personas/2") == "/ai/personas"
    assert _active_tab("/ai/settings") == "/ai/settings"
    assert _active_tab("/ai/") == "/ai/"


def test_the_stylesheet_and_both_typefaces_are_served(client: TestClient) -> None:
    """Hive's body face is vendored, because an air-gapped deployment cannot fetch it."""
    assert client.get("/ai/static/hive-ai.css").status_code == 200
    for face in (
        "open-sans-latin-wght-normal",
        "open-sans-hebrew-wght-normal",
        "miriam-libre-latin-400-normal",
        "miriam-libre-hebrew-400-normal",
    ):
        response = client.get(f"/ai/static/fonts/{face}.woff2")
        assert response.status_code == 200, face
        assert response.content[:4] == b"wOF2", face


def test_every_vendored_font_ships_its_licence() -> None:
    """Both faces are redistributed under the SIL Open Font License, which travels with them."""
    fonts = STATIC_DIRECTORY / "fonts"
    for licence in ("LICENSE-open-sans.txt", "LICENSE-miriam-libre.txt"):
        assert (fonts / licence).is_file(), licence


def test_the_hebrew_subset_is_present_because_course_content_is_hebrew() -> None:
    """A Latin-only subset would render every persona in a fallback face."""
    css = (STATIC_DIRECTORY / "hive-ai.css").read_text(encoding="utf-8")
    # U+0590-05FF is the Hebrew block; both families must declare it.
    assert css.count("U+0590-05FF") == 2


def test_every_stored_key_has_a_label() -> None:
    """An unlabelled key renders as a blank cell rather than failing loudly, so pin it here."""
    assert set(FEATURE_FLAGS) == {"ai_autocheck", "help_suggestion", "collective_rubric_review"}
    assert set(PROMPT_TASKS) == {"review", "help_reply", "tutor", "suggestion"}
    assert set(FEATURE_LABELS) == set(FEATURE_FLAGS)
    assert set(PROMPT_LABELS) == set(PROMPT_TASKS)
    assert set(EGRESS_LABELS) == {option.wire_name for option in EgressClass}


def test_raw_storage_keys_do_not_leak_into_the_settings_page(client: TestClient) -> None:
    """Staff read what a feature does; ai_autocheck is a column name, not a label."""
    page = client.get("/ai/settings").text
    for label in FEATURE_LABELS.values():
        assert label.name in page


def test_timestamps_are_shown_in_the_courses_time_zone() -> None:
    """Stored UTC, displayed local. Asia/Jerusalem is UTC+3 in August."""
    assert when("2026-08-17T07:55:12.579314+00:00", "Asia/Jerusalem") == "17 Aug 2026, 10:55"
    assert when("", "Asia/Jerusalem") == "—"
    # An unparseable value is shown as stored rather than swallowed.
    assert when("whenever", "Asia/Jerusalem") == "whenever"
    # An unknown zone still formats rather than raising.
    assert "17 Aug 2026" in when("2026-08-17T07:55:12+00:00", "Mars/Olympus")


def test_a_local_action_shows_no_egress(client: TestClient) -> None:
    """The store records "none" for a settings change; rendering it as a chip implies travel."""
    client.post("/ai/settings/features", data={"ai_autocheck": "true"}, follow_redirects=False)
    page = client.get("/ai/audit").text
    assert "features.updated" in page
    assert ">none<" not in page


def test_the_chrome_is_english_while_content_keeps_its_own_direction(client: TestClient) -> None:
    """Hive's UI is English; only course content is Hebrew-first."""
    page = client.get("/ai/audit").text
    assert 'lang="en"' in page
    assert 'dir="ltr"' in page
    # The note field takes Hebrew, so it resolves its own direction rather than inheriting the
    # page's.
    assert 'dir="auto"' in page


def test_mcp_page_includes_the_codex_streamable_http_command() -> None:
    page = (TEMPLATES_DIRECTORY / "mcp.html").read_text(encoding="utf-8")
    assert "codex mcp add hive-mcp" in page
    assert "--bearer-token-env-var HIVE_MCP_TOKEN" in page
    assert "rejects an HTTP-to-HTTPS redirect" in page


def test_mcp_page_uses_the_configured_public_https_origin(connection: sqlite3.Connection) -> None:
    """The private HTTP proxy hop must never leak into the command copied by staff."""
    settings = _settings(public_base_url="https://hive.org/ai", hive_secret_key="test-secret")
    with _client(connection, settings) as client:
        page = client.get("/ai/mcp").text

    assert "--url https://hive.org/mcp" in page
    assert "--url http://testserver/mcp" not in page


def test_no_asset_is_fetched_from_the_internet() -> None:
    """The deployment is air-gapped, so a CDN reference would simply fail to load."""
    for path in [STATIC_DIRECTORY / "hive-ai.css", *Path(STATIC_DIRECTORY).glob("../templates/*.html")]:
        text = path.read_text(encoding="utf-8")
        assert "https://fonts." not in text, path.name
        assert "cdn." not in text, path.name

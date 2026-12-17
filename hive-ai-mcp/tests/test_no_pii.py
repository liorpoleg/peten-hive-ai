"""The acceptance gate: no planted structural identity, or known staff identity, may survive.

This drives the **real** stack -- a real `HiveApiClient` over a mock transport, the real field
allowlist, the real staff lexicon and the real `scrub()` choke point in `server.py` -- and calls
every registered tool through `mcp.call_tool`, the same entry point an MCP client uses. Asserting
against `scrub()` directly would prove only that the lexicon contains a name; the point of the
design is that the choke point catches fields a tool author forgot, so the test must go through it.

Two things are covered here, and only two: hanich identity fields dropped by the structural
allowlist (`Katzenelson` as `last_name`, `dcohen42` as `username`, and so on -- see
`FORBIDDEN_STRUCTURED`), and a staff member's own name in free text, which `scrub()` removes from
the lexicon Hive still sends at clearance 2. A hanich's *given* name typed into free text by a
human -- a checker's brief, a response, a help title -- is not covered: the scrubber does not
maintain a wordlist to catch it generically, and segel and students are trusted not to write it
into a field a checker can see. That is a deliberate policy choice, not an oversight, and this
file must not be "fixed" to plant and assert against it again; see `scrub.py`.
"""

from __future__ import annotations

import asyncio
import io
import zipfile
from collections.abc import Iterator
from typing import Any

import httpx
import pytest

from hive_mcp import server
from hive_mcp.client import HiveApiClient, HiveConnection

HANICH_ID = 7
HANICH_NUMBER = 6
STAFF_ID = 2

#: Planted in structured fields Hive would send at a higher clearance. The allowlist must drop these.
#: "Katzenelson" does double duty: it is both the hanich's `last_name` (allowlist's job) and the
#: staff member's surname planted into free text below (the lexicon scrubber's job).
FORBIDDEN_STRUCTURED = ("Katzenelson", "dcohen42", "dani.cohen@example.com", "avatar_9.png", "zzgender")

#: Staff given names are exposed on purpose so the mentorship tools can answer usefully.
STAFF_GIVEN_NAME = "Tamar"

FORBIDDEN = FORBIDDEN_STRUCTURED


def _archive() -> bytes:
    """Build a submitted zip whose member paths carry the hanich's name, as real ones do."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("Cohen_Dani/main.c", "/* written by Dani, reviewed with נועם */\nint main(void){return 0;}\n")
        archive.writestr("Cohen_Dani/notes_noam.txt", "handed to Noam")
    return buffer.getvalue()


_USERS = [
    {
        "id": HANICH_ID,
        "clearance": 1,
        "program": 3,
        "mentor": STAFF_ID,
        # "Dani" and "נועם" here are hanich free text -- outside this module's guarantee, so
        # they are deliberately not asserted against below. See the module docstring.
        "checkers_brief": "Dani is improving, but נועם still helps him too much",
        # Everything below is name-bearing and must be dropped by the allowlist, not the scrubber.
        "display_name": "990042",
        "username": "dcohen42",
        "first_name": "Dani",
        "last_name": "Katzenelson",
        "email": "dani.cohen@example.com",
        "avatar": "avatar_9.png",
        "number": HANICH_NUMBER,
        "gender": "zzgender",
    },
    # Staff names still arrive at clearance 2; they seed the lexicon and must not be printed.
    {"id": STAFF_ID, "clearance": 2, "display_name": "Tamar Katzenelson", "username": "tkatz"},
]

_RESPONSES = [
    {
        "id": 503,
        "user": STAFF_ID,
        "date": "2026-03-04T10:00:00Z",
        "response_type": "Redo",
        "hide_checker_name": True,
        "contents": [{"field": 900, "content": "Dani: retry the loop, ask נועם if stuck"}],
        "autocheck_statuses": [{"action": "rejected submission from Dani"}],
        "file_name": "ex1_dani.zip",
    },
]

_FIELDS = [
    {
        "id": 900,
        "name": "Rubric marked by Tamar Katzenelson",
        "description": "Marked with Dani present",
        "type": "number",
        "segel_only": True,
        "lower_limit": 1,
        "upper_limit": 4,
    },
]

_COLLECTIONS: dict[str, Any] = {
    "/api/core/management/users/": _USERS,
    "/api/core/assignments/": [
        {
            "id": 11,
            "user": HANICH_ID,
            "exercise": 101,
            "assignment_status": "Redo",
            "submission_count": 2,
            "total_check_count": 3,
        },
    ],
    "/api/core/help/": [
        {
            "id": 50,
            "user": HANICH_ID,
            "title": "Dani needs help with pointers",
            "help_status": "Open",
            "for_exercise": {"id": 101, "name": "Rainfall"},
        },
    ],
    "/api/core/course/exercises/": [
        {"id": 101, "name": "Rainfall", "parent_subject_name": "C", "parent_module_name": "Pointers"},
    ],
    "/api/core/course/programs/": [{"id": 3, "name": "Systems"}],
}


#: Every request the tools actually made, so the scoping contract can be asserted on real traffic.
SENT_REQUESTS: list[httpx.URL] = []

#: Segel-only filters. django-filter *drops unknown parameters silently*, so sending one of these
#: at Checker clearance widens a per-hanich query to the whole course with no error at all.
SEGEL_ONLY_FILTERS = ("mentor__id", "user__mentor__id", "user__classes__id")


def _handler(request: httpx.Request) -> httpx.Response:
    """Serve a Hive whose every free-text field carries a planted name."""
    SENT_REQUESTS.append(request.url)
    path = request.url.path
    if path in {"/api/core/token/", "/api/core/token/refresh/"}:
        return httpx.Response(200, json={"access": "access-1", "refresh": "refresh-1"})
    if path in _COLLECTIONS:
        return httpx.Response(200, json=_COLLECTIONS[path])
    if path.endswith("/student_files/"):
        return httpx.Response(200, content=_archive(), headers={"content-type": "application/zip"})
    if path.endswith("/responses/"):
        return httpx.Response(200, json=_RESPONSES)
    if path.endswith("/fields/"):
        return httpx.Response(200, json=_FIELDS)
    return httpx.Response(404, json={"detail": "Not Found"})


@pytest.fixture
def planted_hive() -> Iterator[HiveApiClient]:
    """Point every server-level service at the planted Hive, then restore the real wiring."""
    connection = HiveConnection(base_url="https://hive.test", username="hive_mcp", password="secret")
    client = HiveApiClient(connection, transport=httpx.MockTransport(_handler))
    caches = (server._client, server._service, server._feedback, server._staff)
    for cached in caches:
        cached.cache_clear()
    SENT_REQUESTS.clear()
    original = server._client
    server._client = lambda: client  # type: ignore[assignment]
    try:
        yield client
    finally:
        server._client = original  # type: ignore[assignment]
        for cached in caches:
            cached.cache_clear()
        client.close()


#: Every registered tool, with arguments that reach as much of its rendering as possible.
TOOL_CALLS: tuple[tuple[str, dict[str, Any]], ...] = (
    ("summarize_hanich_progress", {"hanich_number": HANICH_NUMBER}),
    ("list_hanich_assignments_needing_attention", {"hanich_number": HANICH_NUMBER}),
    ("assess_hanich_competency", {"hanich_number": HANICH_NUMBER}),
    ("list_hanich_submissions", {"hanich_number": HANICH_NUMBER}),
    ("review_hanich_submission", {"hanich_number": HANICH_NUMBER, "assignment_id": 11}),
    ("build_hanich_feedback_report", {"hanich_number": HANICH_NUMBER}),
    ("find_hanich_mentor", {"hanich_number": HANICH_NUMBER}),
    ("list_segel_mentees", {"staff_id": STAFF_ID}),
    ("map_mentorship", {}),
)


def _render(name: str, arguments: dict[str, Any]) -> str:
    """Call one tool exactly as an MCP client would, and flatten its content to text."""
    contents, _ = asyncio.run(server.mcp.call_tool(name, arguments))
    return "\n".join(getattr(item, "text", "") for item in contents)


def test_every_registered_tool_has_a_planted_case() -> None:
    """A tool added without a no-PII case here would otherwise be silently untested."""
    registered = {tool.name for tool in asyncio.run(server.mcp.list_tools())}
    assert {name for name, _ in TOOL_CALLS} == registered


@pytest.mark.parametrize(("name", "arguments"), TOOL_CALLS, ids=[name for name, _ in TOOL_CALLS])
def test_no_tool_discloses_a_planted_identity(
    name: str,
    arguments: dict[str, Any],
    planted_hive: HiveApiClient,
) -> None:
    """No name, username, email, avatar, or other forbidden identity reaches any tool output."""
    del planted_hive
    output = _render(name, arguments)
    leaked = sorted({needle for needle in FORBIDDEN if needle.lower() in output.lower()})
    assert not leaked, f"{name} disclosed {leaked}\n---\n{output}"


def test_redaction_leaves_a_report_that_is_still_worth_reading(planted_hive: HiveApiClient) -> None:
    """A staff name in free text is redacted to a readable label, not dropped or left verbatim."""
    del planted_hive
    output = _render("review_hanich_submission", {"hanich_number": HANICH_NUMBER, "assignment_id": 11})
    assert "Rainfall" in output
    assert "hanich #6" in output
    assert "Katzenelson" not in output
    assert f"{STAFF_GIVEN_NAME} (staff {STAFF_ID})" in output, "the planted staff name should be visibly relabelled"


@pytest.mark.parametrize(("name", "arguments"), TOOL_CALLS, ids=[name for name, _ in TOOL_CALLS])
def test_no_tool_sends_a_segel_only_filter(
    name: str,
    arguments: dict[str, Any],
    planted_hive: HiveApiClient,
) -> None:
    """A filter Hive ignores at clearance 2 returns the whole course instead of one hanich.

    That failure is invisible -- no exception, no empty result, just a confident answer about the
    wrong population -- so it has to be pinned here rather than noticed in review.
    """
    del planted_hive
    _render(name, arguments)
    sent = {key for url in SENT_REQUESTS for key in url.params}
    assert not sent.intersection(SEGEL_ONLY_FILTERS)


def test_per_hanich_scoping_filter_is_actually_sent(planted_hive: HiveApiClient) -> None:
    """The counterpart to the test above: the filter that *does* work must still be present.

    Without this, dropping `user__id__in` entirely would pass the negative test while quietly
    reporting the whole course's assignments as one hanich's.
    """
    del planted_hive
    _render("summarize_hanich_progress", {"hanich_number": HANICH_NUMBER})
    scoped = [url for url in SENT_REQUESTS if url.path in {"/api/core/assignments/", "/api/core/help/"}]
    assert scoped, "the progress tool must query assignments and help"
    for url in scoped:
        assert url.params.get("user__id__in") == str(HANICH_ID)


def test_a_segel_given_name_is_shown_so_mentorship_can_be_answered(planted_hive: HiveApiClient) -> None:
    """"staff 2" is not a usable answer to "who mentors this hanich"; the given name must survive.

    This is the deliberate counterweight to the test below: the lexicon excludes a staff member's
    own given name from what it replaces, while still removing the surname.
    """
    del planted_hive
    for tool in ("find_hanich_mentor", "list_segel_mentees", "map_mentorship"):
        arguments = {"hanich_number": HANICH_NUMBER} if tool == "find_hanich_mentor" else {}
        if tool == "list_segel_mentees":
            arguments = {"staff_id": STAFF_ID}
        output = _render(tool, arguments)
        assert STAFF_GIVEN_NAME in output, f"{tool} should name the segel"
        assert "Katzenelson" not in output, f"{tool} leaked a surname"


def test_a_segel_surname_is_still_removed_from_free_text(planted_hive: HiveApiClient) -> None:
    """Exposing given names must not quietly become exposing full names."""
    del planted_hive
    output = _render("review_hanich_submission", {"hanich_number": HANICH_NUMBER, "assignment_id": 11})
    assert "Katzenelson" not in output
    assert f"{STAFF_GIVEN_NAME} (staff {STAFF_ID})" in output

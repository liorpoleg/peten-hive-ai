"""HiveMCP server entry point."""

from __future__ import annotations

from functools import lru_cache

import uvicorn
from mcp.server.fastmcp import FastMCP

from hive_mcp.client import HiveApiClient, HiveConnection
from hive_mcp.config import HttpSettings, Settings, transport_from_environment
from hive_mcp.feedback import HiveFeedbackService
from hive_mcp.http import build_http_app
from hive_mcp.service import HiveProgressService
from hive_mcp.staff import HiveStaffService

mcp = FastMCP(
    "HiveMCP",
    instructions=(
        "Read-only staff tools for Hive LMS. Hanich means student, Segel means staff, and a Queue is an ordered "
        "exercise playlist—not a help waiting line.\n\n"
        "Two kinds of signal are available and they must not be confused. Assignment and help *counts* are "
        "mechanical workflow state and say nothing about understanding. Rubric *scores* are numeric judgements "
        "that human checkers recorded while marking, and are the only competency evidence here; never present a "
        "workflow count as a skill assessment, and never invent a score where checkers left none.\n\n"
        "Hanichim are identified by their course number. Internal Hive user ids are resolved server-side and "
        "are never shown to callers. "
        "Segel are shown as a given name and an id, like 'Tamar (staff 12)', so that mentorship answers "
        "are usable; segel surnames and usernames are never available. Never guess or reconstruct a "
        "hanich's name, and never pass a hanich's name back in if you happen to know it.\n\n"
        "Work from coarse to fine: summarize_hanich_progress or "
        "assess_hanich_competency for the shape, "
        "list_hanich_submissions to choose what matters, review_hanich_submission for one piece of work in full, "
        "and build_hanich_feedback_report when a single composed document is wanted.\n\n"
        "For 'whose hanich is this', use find_hanich_mentor, list_segel_mentees, or map_mentorship. The mentor is "
        "a formal assignment on the hanich's account and is frequently not the person who actually marks their "
        "work, which is reported separately; do not answer one of those questions with the other.\n\n"
        "Output includes staff-only rubric fields and checker commentary about the selected hanich. It is written "
        "for staff and must not be passed to a hanich unedited."
    ),
)


@lru_cache(maxsize=1)
def _client() -> HiveApiClient:
    settings = Settings.from_environment()
    return HiveApiClient(
        HiveConnection(
            base_url=settings.hive_url,
            username=settings.username,
            password=settings.password,
            verify_tls=settings.verify_tls,
            timeout_seconds=settings.timeout_seconds,
        ),
    )


@lru_cache(maxsize=1)
def _service() -> HiveProgressService:
    return HiveProgressService(_client())


@lru_cache(maxsize=1)
def _feedback() -> HiveFeedbackService:
    return HiveFeedbackService(_client())


@lru_cache(maxsize=1)
def _staff() -> HiveStaffService:
    return HiveStaffService(_client())


def _out(value: str) -> str:
    """Apply the mandatory final egress scrub to every tool response."""
    return _client().scrub_text(value)


@mcp.tool()
def summarize_hanich_progress(hanich_number: int) -> str:
    """Summarize one hanich's progress and weak spots from assignment/help workflow counts; returns no raw JSON."""
    return _out(_service().summarize_hanich_progress(hanich_number))


@mcp.tool()
def list_hanich_assignments_needing_attention(hanich_number: int, limit: int = 20) -> str:
    """List a bounded set of one hanich's unfinished assignments, ordered by mechanical workflow urgency."""
    return _out(_service().list_assignments_needing_attention(hanich_number, limit=limit))


@mcp.tool()
def assess_hanich_competency(hanich_number: int, group_by: str = "subject", subject: str | None = None) -> str:
    """Estimate how strong one hanich is, from rubric scores human checkers recorded while marking.

    This is the only competency signal available and it is not inferred: each score was entered by a
    checker on a scale that exercise declares, and scores are normalised per scale before averaging.

    group_by selects the slice, and "dimension" is usually the most actionable: checkers rate
    several separate things per exercise (does the code work, were conventions followed, was it
    decomposed into functions), and a hanich is commonly strong on one and weak on another, which a
    per-subject average hides. Use "subject" for the overview, "module" to localise a weakness, and
    subject= to restrict to one subject.
    """
    return _out(_feedback().assess_competency(hanich_number, grouping=group_by, subject=subject))


@mcp.tool()
def list_hanich_submissions(
    hanich_number: int,
    subject: str | None = None,
    status: str | None = None,
    limit: int = 20,
) -> str:
    """List one hanich's submissions with rubric scores, weakest first, to choose what to review.

    Filter by subject name (substring) or exact status (New, Work In Progress, Redo, Submitted,
    AutoChecked, Done). Returns assignment ids to pass to review_hanich_submission.
    """
    return _out(_feedback().list_submissions(hanich_number, subject=subject, status=status, limit=limit))


@mcp.tool()
def review_hanich_submission(hanich_number: int, assignment_id: int, include_files: bool = True) -> str:
    """Render one submission in full: answers per field, every checker reply, and the source written.

    Includes staff-only fields and the exercise's staff brief. Set include_files=False to name
    attached files without fetching their contents.
    """
    return _out(_feedback().review_submission(hanich_number, assignment_id, include_files=include_files))


@mcp.tool()
def build_hanich_feedback_report(hanich_number: int, subject: str | None = None, max_submissions: int = 3) -> str:
    """Compose a full staff feedback report: standing, competency by subject, questions, and examples.

    The worked examples are the lowest-scored submissions, rendered in full as evidence for the
    competency table. Set max_submissions=0 to omit them, or restrict the whole report to one subject.
    """
    return _out(_feedback().build_report(hanich_number, subject=subject, max_submissions=max_submissions))


@mcp.tool()
def find_hanich_mentor(hanich_number: int) -> str:
    """Name the segel one hanich is assigned to, and who else that segel mentors.

    This is the formal assignment recorded on the hanich's Hive account. Who actually marks their
    work is a separate question and frequently a different person; build_hanich_feedback_report
    reports that alongside it.
    """
    return _out(_staff().find_mentor(hanich_number))


@mcp.tool()
def list_segel_mentees(staff_id: int) -> str:
    """List the hanichim assigned to one staff account by numeric Hive id."""
    return _out(_staff().list_mentees(staff_id))


@mcp.tool()
def map_mentorship() -> str:
    """Show the whole mentor-to-hanich assignment at once, including hanichim who have no mentor.

    Use this for questions about coverage or workload spread rather than about one person.
    """
    return _out(_staff().mentorship_map())


def main() -> None:
    """Run HiveMCP over stdio, or over HTTP when the deployment asks for it.

    stdio stays the default so an existing per-client configuration keeps working untouched.
    """
    if transport_from_environment() == "stdio":
        mcp.run()
        return

    settings = HttpSettings.from_environment()
    uvicorn.run(
        build_http_app(mcp, settings),
        host=settings.host,
        port=settings.port,
        # Hive's nginx terminates TLS and is the only thing in front, so its X-Forwarded-* headers
        # are what the access log should believe about who is calling.
        proxy_headers=True,
        forwarded_allow_ips="*",
        log_level="info",
    )


if __name__ == "__main__":
    main()

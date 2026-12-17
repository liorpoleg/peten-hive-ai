"""Small verification CLI using the exact service behind the MCP tools."""

from __future__ import annotations

import argparse
import io
import sys
from collections.abc import Callable

from hive_mcp.client import HiveApiClient, HiveConnection
from hive_mcp.config import Settings
from hive_mcp.feedback import HiveFeedbackService
from hive_mcp.rubric import GROUPINGS
from hive_mcp.service import HiveProgressService
from hive_mcp.staff import HiveStaffService

VIEWS = (
    "progress",
    "attention",
    "competency",
    "submissions",
    "submission",
    "report",
    "mentor",
    "mentees",
    "mentorship",
)


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description="Verify HiveMCP progress summaries")
    parser.add_argument("identifier", type=int, help="Hanich course number (or staff Hive id for the mentees view)")
    parser.add_argument(
        "--view",
        choices=VIEWS,
        default="progress",
    )
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--group-by", choices=GROUPINGS, default="subject", help="competency view only")
    parser.add_argument("--subject", default=None, help="restrict to one subject (substring match)")
    parser.add_argument("--status", default=None, help="submissions view only, e.g. Redo")
    parser.add_argument("--assignment", type=int, default=None, help="submission view only")
    parser.add_argument("--examples", type=int, default=3, help="report view only: submissions to render in full")
    parser.add_argument(
        "--insecure",
        "--no-verify-tls",
        dest="insecure",
        action="store_true",
        help="Disable TLS certificate verification (useful for local self-signed certificates)",
    )
    return parser.parse_args()


def _render(client: HiveApiClient, args: argparse.Namespace) -> str:
    """Dispatch one view against the same services the MCP tools use."""
    progress = HiveProgressService(client)
    feedback = HiveFeedbackService(client)
    staff = HiveStaffService(client)
    if args.view == "submission" and args.assignment is None:
        msg = "--assignment is required for the submission view"
        raise SystemExit(msg)
    views: dict[str, Callable[[], str]] = {
        "progress": lambda: progress.summarize_hanich_progress(args.identifier),
        "attention": lambda: progress.list_assignments_needing_attention(args.identifier, limit=args.limit),
        "competency": lambda: feedback.assess_competency(
            args.identifier, grouping=args.group_by, subject=args.subject
        ),
        "submissions": lambda: feedback.list_submissions(
            args.identifier, subject=args.subject, status=args.status, limit=args.limit
        ),
        "submission": lambda: feedback.review_submission(args.identifier, args.assignment),
        "report": lambda: feedback.build_report(
            args.identifier, subject=args.subject, max_submissions=args.examples
        ),
        "mentor": lambda: staff.find_mentor(args.identifier),
        "mentees": lambda: staff.list_mentees(args.identifier),
        "mentorship": staff.mentorship_map,
    }
    return views[args.view]()


def main() -> None:
    """Render one purpose-shaped response without an MCP client."""
    args = parse_args()
    settings = Settings.from_environment()
    verify_tls = False if args.insecure else settings.verify_tls
    with HiveApiClient(
        HiveConnection(
            base_url=settings.hive_url,
            username=settings.username,
            password=settings.password,
            verify_tls=verify_tls,
            timeout_seconds=settings.timeout_seconds,
        ),
    ) as client:
        output = client.scrub_text(_render(client, args))
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()

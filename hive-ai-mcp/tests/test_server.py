"""MCP surface contract tests."""

from __future__ import annotations

import asyncio

from hive_mcp.server import mcp

EXPECTED_TOOL_NAMES = {
    "assess_hanich_competency",
    "build_hanich_feedback_report",
    "find_hanich_mentor",
    "list_hanich_assignments_needing_attention",
    "list_hanich_submissions",
    "list_segel_mentees",
    "map_mentorship",
    "review_hanich_submission",
    "summarize_hanich_progress",
}

#: Shorter than this and a description cannot state both what the tool does and what it costs.
MIN_DESCRIPTION_CHARS = 40


def test_mcp_exposes_only_the_intended_read_only_staff_tools() -> None:
    """The public MCP surface contains only the intended purpose-shaped tools."""
    tools = asyncio.run(mcp.list_tools())
    assert {tool.name for tool in tools} == EXPECTED_TOOL_NAMES


def test_every_tool_documents_itself() -> None:
    """An MCP client picks tools by description, so an undocumented tool is an unusable one."""
    tools = asyncio.run(mcp.list_tools())
    assert all(len(tool.description or "") > MIN_DESCRIPTION_CHARS for tool in tools)


def test_the_granularity_ladder_is_discoverable_from_the_server_instructions() -> None:
    """The instructions must name the coarse-to-fine path, or a caller will not find it."""
    instructions = mcp.instructions or ""
    for tool in ("assess_hanich_competency", "list_hanich_submissions", "review_hanich_submission"):
        assert tool in instructions


def test_instructions_keep_the_mentor_apart_from_whoever_marks_the_work() -> None:
    """On real data the two disagree, so a caller must not answer one question with the other."""
    instructions = mcp.instructions or ""
    assert "find_hanich_mentor" in instructions
    assert "do not answer one of those questions with the other" in instructions


def test_instructions_separate_workflow_counts_from_checker_judgements() -> None:
    """The single most misleading thing a caller could do is read a status count as a skill level."""
    instructions = (mcp.instructions or "").casefold()
    assert "workflow" in instructions
    assert "never present a workflow count as a skill assessment" in instructions

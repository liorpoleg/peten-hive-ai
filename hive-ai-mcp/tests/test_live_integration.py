"""Opt-in mechanical verification against a running Hive dev instance."""

from __future__ import annotations

import os

import pytest

from hive_mcp.client import HiveApiClient, HiveConnection
from hive_mcp.config import Settings
from hive_mcp.service import HiveProgressService


@pytest.mark.integration
def test_hanich7_progress_against_live_hive() -> None:
    """Build the Phase 1 acceptance answer against the configured dev instance."""
    if os.environ.get("HIVE_INTEGRATION") != "1":
        pytest.skip("set HIVE_INTEGRATION=1 to call the configured Hive instance")
    settings = Settings.from_environment()
    with HiveApiClient(
        HiveConnection(
            base_url=settings.hive_url,
            username=settings.username,
            password=settings.password,
            verify_tls=settings.verify_tls,
            timeout_seconds=settings.timeout_seconds,
        ),
    ) as client:
        output = HiveProgressService(client).summarize_hanich_progress("hanich7")
    assert "# Progress summary: hanich7" in output
    assert "Assignment statuses:" in output
    assert "workflow counts" in output
    assert "raw JSON" not in output

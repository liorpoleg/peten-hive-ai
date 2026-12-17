"""Contract checks against the upstream Hive OpenAPI specification."""

from __future__ import annotations

from pathlib import Path

import pytest

from hive_mcp.contract_codegen import extract_contract
from hive_mcp.generated.api_contract import OPERATIONS, SPEC_VERSION

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
HIVE_SPEC = REPOSITORY_ROOT.parent / "hive" / "api" / "core.yaml"


def test_generated_contract_matches_workspace_hive() -> None:
    """Fail when upstream Hive changes a path, method, or filter used by HiveMCP."""
    if not HIVE_SPEC.exists():
        pytest.skip("Hive source checkout is not adjacent to hive-ai-mcp")
    version, operations = extract_contract(HIVE_SPEC)
    assert version == SPEC_VERSION
    assert operations == OPERATIONS


def test_verified_filter_contract() -> None:
    """Protect facts verified directly against Hive's filtersets and generated spec."""
    user_filters = set(OPERATIONS["management_users_list"]["query_parameters"])
    assignment_filters = set(OPERATIONS["assignments_list"]["query_parameters"])
    assert "id__in" in user_filters
    assert "clearance__in" in user_filters
    assert "username" not in user_filters
    assert "clearance__gte" not in user_filters
    assert "user__id__in" in assignment_filters
    assert "assignment_status__in" not in assignment_filters


def test_contract_version_is_explicit() -> None:
    """Make the supported Hive version visible in test output and releases."""
    version, _operations = extract_contract(HIVE_SPEC)
    assert SPEC_VERSION == version == "7.2.0"

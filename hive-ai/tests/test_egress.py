"""Egress ceiling enforcement: the invariant that keeps student writing on-network."""

from __future__ import annotations

import pytest

from hive_ai.egress import (
    EgressCeilingExceededError,
    EgressClass,
    EgressConfigurationError,
    RedactionPolicy,
    classify_endpoint,
    enforce_ceiling,
    validate_declaration,
)


def test_default_ceiling_refuses_public_internet() -> None:
    with pytest.raises(EgressCeilingExceededError):
        enforce_ceiling(EgressClass.PUBLIC_INTERNET, EgressClass.IN_CLUSTER)


def test_ceiling_refuses_network_attached_when_in_cluster_only() -> None:
    with pytest.raises(EgressCeilingExceededError):
        enforce_ceiling(EgressClass.NETWORK_ATTACHED, EgressClass.IN_CLUSTER)


def test_ceiling_permits_equal_and_lower_classes() -> None:
    enforce_ceiling(EgressClass.IN_CLUSTER, EgressClass.IN_CLUSTER)
    enforce_ceiling(EgressClass.IN_CLUSTER, EgressClass.PUBLIC_INTERNET)
    enforce_ceiling(EgressClass.NETWORK_ATTACHED, EgressClass.NETWORK_ATTACHED)


@pytest.mark.parametrize(
    ("endpoint", "expected"),
    [
        ("http://model:8080", EgressClass.IN_CLUSTER),
        ("http://localhost:8080", EgressClass.IN_CLUSTER),
        ("http://127.0.0.1:8080", EgressClass.IN_CLUSTER),
        ("http://model.svc.cluster.local", EgressClass.IN_CLUSTER),
        ("https://10.1.2.3", EgressClass.NETWORK_ATTACHED),
        ("https://x.privatelink.openai.azure.com", EgressClass.NETWORK_ATTACHED),
        ("https://api.openai.com", EgressClass.PUBLIC_INTERNET),
        ("https://x.openai.azure.com", EgressClass.PUBLIC_INTERNET),
    ],
)
def test_endpoint_classification(endpoint: str, expected: EgressClass) -> None:
    assert classify_endpoint(endpoint) == expected


def test_declaration_weaker_than_endpoint_is_refused() -> None:
    """A public endpoint declared in-cluster is the misconfiguration that leaks data."""
    with pytest.raises(EgressConfigurationError):
        validate_declaration("https://api.openai.com", EgressClass.IN_CLUSTER)


def test_declaration_stronger_than_endpoint_is_allowed() -> None:
    validate_declaration("http://model:8080", EgressClass.PUBLIC_INTERNET)


def test_checkers_brief_needs_opt_in_for_public_internet() -> None:
    assert RedactionPolicy.for_egress(EgressClass.PUBLIC_INTERNET).include_checkers_brief is False
    opted_in = RedactionPolicy.for_egress(
        EgressClass.PUBLIC_INTERNET,
        allow_checkers_brief_off_cluster=True,
    )
    assert opted_in.include_checkers_brief is True


def test_checkers_brief_needs_opt_in_when_network_attached() -> None:
    assert RedactionPolicy.for_egress(EgressClass.NETWORK_ATTACHED).include_checkers_brief is False
    opted_in = RedactionPolicy.for_egress(EgressClass.NETWORK_ATTACHED, allow_checkers_brief_off_cluster=True)
    assert opted_in.include_checkers_brief is True


def test_redaction_policy_never_includes_identities() -> None:
    """Names and usernames are an invariant, not an egress-level preference."""
    assert RedactionPolicy.for_egress(EgressClass.IN_CLUSTER).include_identities is False
    assert RedactionPolicy.for_egress(EgressClass.PUBLIC_INTERNET).include_identities is False


def test_unknown_egress_class_is_rejected() -> None:
    with pytest.raises(EgressConfigurationError):
        EgressClass.parse("anywhere")

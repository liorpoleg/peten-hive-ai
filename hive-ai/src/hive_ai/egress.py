"""Egress classification and the course egress ceiling.

The axis that matters is not "local versus cloud" but whether the model endpoint sits inside
the network trust boundary. Three classes, ordered by how far student writing travels. The
course sets a ceiling; a provider whose class exceeds it is refused at construction time, in
code, so no prompt text and no staff edit can widen it.
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass
from enum import IntEnum
from urllib.parse import urlparse


class EgressClass(IntEnum):
    """How far student writing travels to reach the model endpoint."""

    IN_CLUSTER = 0
    NETWORK_ATTACHED = 1
    PUBLIC_INTERNET = 2

    @property
    def wire_name(self) -> str:
        """Return the lower-case name used in configuration and audit records."""
        return self.name.lower()

    @classmethod
    def parse(cls, value: str) -> EgressClass:
        """Parse a configured egress class name, rejecting anything unrecognised."""
        normalized = value.strip().lower()
        for member in cls:
            if member.wire_name == normalized:
                return member
        allowed = ", ".join(member.wire_name for member in cls)
        msg = f"Unknown egress class {value!r}; expected one of: {allowed}"
        raise EgressConfigurationError(msg)


class EgressConfigurationError(ValueError):
    """Raised when egress configuration is absent, unparseable or self-contradictory."""


class EgressCeilingExceededError(RuntimeError):
    """Raised when a provider would send data further than the course permits."""


def enforce_ceiling(provider_class: EgressClass, ceiling: EgressClass) -> None:
    """Refuse a provider whose egress class exceeds the course ceiling.

    Called before a provider object exists, so an over-reaching provider is never constructed
    and therefore never callable.
    """
    if provider_class > ceiling:
        msg = (
            f"Provider egress class {provider_class.wire_name!r} exceeds the course ceiling "
            f"{ceiling.wire_name!r}; refusing to start it"
        )
        raise EgressCeilingExceededError(msg)


_IN_CLUSTER_SUFFIXES = (".local", ".internal", ".svc", ".svc.cluster.local")


def _classify_address(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> EgressClass:
    if address.is_loopback:
        return EgressClass.IN_CLUSTER
    if address.is_private:
        return EgressClass.NETWORK_ATTACHED
    return EgressClass.PUBLIC_INTERNET


def _classify_hostname(host: str) -> EgressClass:
    # A bare label is a compose service name or container alias.
    if "." not in host or host.endswith(_IN_CLUSTER_SUFFIXES):
        return EgressClass.IN_CLUSTER
    if "privatelink" in host:
        return EgressClass.NETWORK_ATTACHED
    return EgressClass.PUBLIC_INTERNET


def classify_endpoint(endpoint: str) -> EgressClass:
    """Infer the weakest egress class an endpoint could plausibly have.

    A hostname that resolves inside the compose network or a private address range could be
    in-cluster; a public hostname certainly is not. Used to catch a declaration that claims
    less egress than the endpoint can deliver, which is the misconfiguration that would
    silently ship student writing off-network.
    """
    host = urlparse(endpoint).hostname
    if not host:
        msg = f"Endpoint {endpoint!r} has no host component"
        raise EgressConfigurationError(msg)
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return _classify_hostname(host)
    return _classify_address(address)


def validate_declaration(endpoint: str, declared: EgressClass) -> None:
    """Reject a declared class weaker than the endpoint itself implies.

    Declaring a *stronger* class than necessary is allowed: an operator may reasonably treat a
    private address as public-internet if they are unsure where it routes.
    """
    implied = classify_endpoint(endpoint)
    if declared < implied:
        msg = (
            f"Endpoint {endpoint!r} implies egress class {implied.wire_name!r} but was declared "
            f"{declared.wire_name!r}; refusing the weaker declaration"
        )
        raise EgressConfigurationError(msg)


@dataclass(frozen=True, slots=True)
class RedactionPolicy:
    """What may be included in a prompt for a given egress class.

    ``checkers_brief`` is staff commentary about a named individual, plausibly the most
    sensitive free text in Hive. It needs a deliberate per-course opt-in whenever the model
    runs outside this compose cluster, including at an internet-routable managed endpoint.
    """

    include_identities: bool
    include_checkers_brief: bool
    include_student_writing: bool

    @classmethod
    def for_egress(
        cls,
        egress_class: EgressClass,
        *,
        allow_checkers_brief_off_cluster: bool = False,
    ) -> RedactionPolicy:
        """Derive the redaction policy that applies to one provider."""
        if egress_class is EgressClass.IN_CLUSTER:
            return cls(include_identities=False, include_checkers_brief=True, include_student_writing=True)
        return cls(
            include_identities=False,
            include_checkers_brief=allow_checkers_brief_off_cluster,
            include_student_writing=True,
        )

"""Environment-backed sidecar configuration."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from dataclasses import dataclass

from hive_ai.egress import EgressClass


class ConfigurationError(ValueError):
    """Raised when required sidecar configuration is absent or invalid."""


def _environment(name: str, default: str) -> str:
    value = os.environ.get(name, "").strip()
    return value or default


def darken(color: str, coefficient: float = 0.3) -> str:
    """Darken a ``#rrggbb`` colour the way MUI derives ``palette.primary.dark``.

    The sidecar needs a hover shade for whatever brand colour Hive is running, and MUI
    computes that shade rather than reading it from configuration. Reproducing the same
    arithmetic keeps a rebranded Hive and its sidecar in step instead of leaving the
    sidecar hovering to a stale green.
    """
    text = color.strip().lstrip("#")
    if len(text) == 3:  # noqa: PLR2004 - the three-digit CSS shorthand, expanded pairwise
        text = "".join(character * 2 for character in text)
    try:
        channels = [int(text[index : index + 2], 16) for index in (0, 2, 4)]
    except (ValueError, IndexError):
        return color
    return "#" + "".join(f"{round(channel * (1 - coefficient)):02x}" for channel in channels)


def _boolean_environment(name: str, *, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    msg = f"{name} must be a boolean value"
    raise ConfigurationError(msg)


@dataclass(frozen=True, slots=True)
class Settings:
    """Everything the sidecar needs to start."""

    core_base_url: str
    readonly_database_url: str
    state_path: str
    default_egress_ceiling: EgressClass
    egress_ceiling_locked: bool
    public_base_url: str
    time_zone: str
    poll_interval_seconds: float
    file_base_url: str = "http://nginx/api/core"

    # Branding, read from the same variables Hive's own frontend reads, so the sidecar
    # follows a rebrand rather than pinning today's green. Defaults match Hive's shipped
    # .env, which keeps the surface correct even when compose passes nothing through.
    site_title: str = "Hive"
    logo_filename: str = "logo.svg"
    brand_color: str = "#0da779"
    secondary_color: str = "#0588b3"
    appbar_color: str = "#0da779"
    hive_secret_key: str = ""

    # GitLab merge-request review. Empty URL or token means the feature is unconfigured, and an
    # exercise that asks for it is refused rather than reviewed without its repository.
    gitlab_url: str = ""
    gitlab_token: str = ""
    gitlab_verify_tls: bool = True
    gitlab_ca_bundle: str = ""

    # The staff curriculum mirror, mounted read-only. Per-exercise review specs live here.
    curriculum_path: str = "/mnt/hive"

    @property
    def gitlab_verify(self) -> bool | str:
        """Return what httpx should verify GitLab's certificate against."""
        if self.gitlab_ca_bundle:
            return self.gitlab_ca_bundle
        return self.gitlab_verify_tls

    @property
    def state_database_path(self) -> str:
        """Return the path of the SQLite state database."""
        return f"{self.state_path.rstrip('/')}/hive-ai.sqlite3"

    @property
    def brand_color_dark(self) -> str:
        """Return the hover shade of the brand colour, as MUI would derive it."""
        return darken(self.brand_color)

    @classmethod
    def from_environment(cls) -> Settings:
        """Build settings from process environment variables.

        ``HIVE_AI_EGRESS_CEILING`` is the *initial* ceiling, not a fixed one: staff own where
        student data may travel and set it in /ai/. It defaults to ``in_cluster``, so a course
        that never touches the setting still has no egress.

        ``HIVE_AI_EGRESS_CEILING_LOCKED`` exists for deployments that must guarantee the
        ceiling regardless of what staff do — an air-gapped network with a policy obligation,
        say. It defaults to unlocked, so the normal case is staff-controlled.
        """
        interval_text = _environment("HIVE_AI_POLL_INTERVAL_SECONDS", "30")
        try:
            interval = float(interval_text)
        except ValueError as error:
            msg = "HIVE_AI_POLL_INTERVAL_SECONDS must be numeric"
            raise ConfigurationError(msg) from error
        if interval <= 0:
            msg = "HIVE_AI_POLL_INTERVAL_SECONDS must be positive"
            raise ConfigurationError(msg)
        return cls(
            core_base_url=_environment("HIVE_AI_CORE_BASE_URL", "http://core:3000"),
            readonly_database_url=_environment("HIVE_AI_READONLY_DATABASE_URL", ""),
            state_path=_environment("HIVE_AI_STATE_PATH", "/var/lib/hive-ai"),
            default_egress_ceiling=EgressClass.parse(_environment("HIVE_AI_EGRESS_CEILING", "in_cluster")),
            egress_ceiling_locked=_boolean_environment("HIVE_AI_EGRESS_CEILING_LOCKED", default=False),
            public_base_url=_environment("HIVE_AI_PUBLIC_BASE_URL", "/ai"),
            time_zone=_environment("HIVE_AI_TIME_ZONE", "Asia/Jerusalem"),
            poll_interval_seconds=interval,
            file_base_url=_environment("HIVE_AI_FILE_BASE_URL", "http://nginx/api/core"),
            site_title=_environment("HIVE_SITE_TITLE", "Hive"),
            logo_filename=_environment("HIVE_LOGO_FILENAME", "logo.svg"),
            brand_color=_environment("HIVE_PRIMARY_COLOR", "#0da779"),
            secondary_color=_environment("HIVE_SECONDARY_COLOR", "#0588b3"),
            appbar_color=_environment("HIVE_APPBAR_COLOR", _environment("HIVE_PRIMARY_COLOR", "#0da779")),
            hive_secret_key=_environment("HIVE_SECRET_KEY", ""),
            gitlab_url=_environment("HIVE_AI_GITLAB_URL", ""),
            gitlab_token=_environment("HIVE_AI_GITLAB_TOKEN", ""),
            gitlab_verify_tls=_boolean_environment("HIVE_AI_GITLAB_VERIFY_TLS", default=True),
            gitlab_ca_bundle=_environment("HIVE_AI_GITLAB_CA_BUNDLE", ""),
            curriculum_path=_environment("HIVE_AI_CURRICULUM_PATH", "/mnt/hive"),
        )


def _derive_token(secret_key: str, purpose: str, generation: int, what: str) -> str:
    """Derive one bearer token from Hive's root secret, its purpose and its generation.

    Deriving rather than storing means a token can be rotated by advancing a counter, and a
    backup of the state database still contains no credential. The purpose string separates the
    keyspaces: the MCP token and the autocheck token are both derived from the same secret and
    must never come out equal, so one being disclosed cannot authenticate the other.
    """
    if not secret_key:
        raise ConfigurationError(f"HIVE_SECRET_KEY is required to rotate the {what} token")
    digest = hmac.new(secret_key.encode(), f"{purpose}:{generation}".encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")[:43]


def mcp_bearer_token(secret_key: str, generation: int) -> str:
    """Derive the MCP token deterministically from Hive's existing root secret."""
    return _derive_token(secret_key, "hive-mcp:bearer", generation, "MCP")


def autocheck_bearer_token(secret_key: str, generation: int) -> str:
    """Derive the token the AI autocheck image carries when it calls back for a check.

    Baked into a course's autocheck image at build time, because Hive starts autocheck containers
    with no environment and no network configuration, so there is no other way to hand one a
    secret. Rotating it therefore means rebuilding the image, which is why it has its own
    generation counter rather than sharing the MCP one.
    """
    return _derive_token(secret_key, "hive-ai:autocheck", generation, "autocheck")

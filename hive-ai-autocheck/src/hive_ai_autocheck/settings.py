"""Configuration for AI checks, read from the environment at import time.

Every field has a default, deliberately. This package is loaded into every autocheck session by a
pytest entry point, including sessions that never intended to run an AI check, so importing it
must never stop a deterministic checker. For opted-in exercises, Hive supplies the sidecar URL,
short-lived run credential, and optional private CA at container creation time.
"""

from __future__ import annotations

import ssl
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class AISettings(BaseSettings):
    """Where the Hive AI sidecar is, and how to trust it."""

    model_config = SettingsConfigDict(env_prefix="HIVE_AI_", extra="ignore")

    url: str = ""
    """The sidecar's base URL. Empty is the default and means this image runs no AI checks."""

    token: str = ""
    """Hive's short-lived bearer credential for exactly this autocheck run."""

    timeout_seconds: float = 300.0
    """A model call is not a web request and can legitimately take minutes."""

    verify_tls: bool = True
    ca_bundle: Path | None = None
    ca_pem: str = ""
    """Additional trust material for Hive's own certificate."""

    @property
    def configured(self) -> bool:
        """Report whether Hive configured this container to run an AI check."""
        return bool(self.url and self.token)

    @property
    def verify(self) -> bool | str | ssl.SSLContext:
        """Return the system trust store, a bundle path, or system roots plus an injected CA."""
        if self.ca_pem:
            return ssl.create_default_context(cadata=self.ca_pem)
        return str(self.ca_bundle) if self.ca_bundle else self.verify_tls


settings = AISettings()

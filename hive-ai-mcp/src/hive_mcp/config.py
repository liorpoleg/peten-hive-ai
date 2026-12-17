"""Environment-backed HiveMCP configuration."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from dataclasses import dataclass
from pathlib import Path

#: How the server talks to its clients. `stdio` is one process per client, launched by that client.
#: `http` serves many clients over the network, which is what lets staff use the tools without
#: installing anything.
TRANSPORTS = ("stdio", "http")

#: A shared bearer token is the only thing between the network and a Segel-clearance view of real
#: student data, so a short one is refused outright rather than warned about. 32 characters is the
#: length of `secrets.token_urlsafe(24)`.
MIN_TOKEN_LENGTH = 32


class ConfigurationError(ValueError):
    """Raised when required HiveMCP configuration is absent or invalid."""


def _required_environment(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        msg = f"Required environment variable {name} is not set"
        raise ConfigurationError(msg)
    return value


def _derived_secret(key: str, purpose: str, *, urlsafe: bool = False) -> str:
    encoded = hmac.new(key.encode(), purpose.encode(), hashlib.sha256).digest()
    value = base64.urlsafe_b64encode(encoded) if urlsafe else base64.b64encode(encoded)
    return value.decode().rstrip("=")


def _service_password() -> str:
    key = _required_environment("HIVE_SECRET_KEY")
    return _derived_secret(key, "hive-mcp:service-password")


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
    """Connection settings for one Hive instance."""

    hive_url: str
    username: str
    password: str
    verify_tls: bool = True
    timeout_seconds: float = 30.0

    @classmethod
    def from_environment(cls) -> Settings:
        """Build settings from process environment variables."""
        timeout_text = os.environ.get("HIVE_TIMEOUT_SECONDS", "30")
        try:
            timeout = float(timeout_text)
        except ValueError as error:
            msg = "HIVE_TIMEOUT_SECONDS must be numeric"
            raise ConfigurationError(msg) from error
        if timeout <= 0:
            msg = "HIVE_TIMEOUT_SECONDS must be positive"
            raise ConfigurationError(msg)
        return cls(
            hive_url=_required_environment("HIVE_URL"),
            username=(os.environ.get("HIVE_MCP_USERNAME") or os.environ.get("HIVE_USERNAME") or "hive_mcp").strip(),
            password=(os.environ.get("HIVE_MCP_PASSWORD") or os.environ.get("HIVE_PASSWORD") or "").strip()
            or _service_password(),
            verify_tls=_boolean_environment("HIVE_VERIFY_TLS", default=True),
            timeout_seconds=timeout,
        )


def transport_from_environment() -> str:
    """Read which transport to serve, defaulting to the one-process-per-client stdio mode."""
    transport = os.environ.get("HIVE_MCP_TRANSPORT", "stdio").strip().lower() or "stdio"
    if transport not in TRANSPORTS:
        msg = f"HIVE_MCP_TRANSPORT must be one of {', '.join(TRANSPORTS)}"
        raise ConfigurationError(msg)
    return transport


@dataclass(frozen=True, slots=True)
class HttpSettings:
    """How to serve the MCP over the network."""

    token: str
    token_path: str = "/var/lib/hive-ai/mcp_token"
    host: str = "127.0.0.1"
    port: int = 8000
    path: str = "/mcp"
    allowed_hosts: tuple[str, ...] = ()

    @classmethod
    def from_environment(cls) -> HttpSettings:
        """Build HTTP settings, refusing to serve without a usable token.

        Failing closed is the point. An HTTP server that starts without a token would expose every
        hanich's submissions, checker commentary and staff-only rubric scores to anyone who can
        reach the port, and it would do so silently.
        """
        token = os.environ.get("HIVE_MCP_TOKEN", "").strip()
        if not token:
            secret_key = os.environ.get("HIVE_SECRET_KEY", "").strip()
            if not secret_key:
                msg = "HIVE_MCP_TOKEN or HIVE_SECRET_KEY is required; server will not start without a bearer token"
                raise ConfigurationError(msg)
            token = _derived_secret(secret_key, "hive-mcp:bearer:0", urlsafe=True)[:43]
        if not token:
            msg = "Hive MCP bearer token could not be derived"
            raise ConfigurationError(msg)
        if len(token) < MIN_TOKEN_LENGTH:
            msg = f"HIVE_MCP_TOKEN must be at least {MIN_TOKEN_LENGTH} characters"
            raise ConfigurationError(msg)

        port_text = os.environ.get("HIVE_MCP_PORT", "8000")
        try:
            port = int(port_text)
        except ValueError as error:
            msg = "HIVE_MCP_PORT must be an integer"
            raise ConfigurationError(msg) from error

        path = "/" + os.environ.get("HIVE_MCP_PATH", "/mcp").strip().strip("/")
        hosts = os.environ.get("HIVE_MCP_ALLOWED_HOSTS", "")
        return cls(
            token=token,
            host=os.environ.get("HIVE_MCP_HOST", "127.0.0.1").strip() or "127.0.0.1",
            port=port,
            path=path,
            allowed_hosts=tuple(item.strip() for item in hosts.split(",") if item.strip()),
            token_path=os.environ.get("HIVE_MCP_TOKEN_PATH", "/var/lib/hive-ai/mcp_token").strip(),
        )

    def current_token(self) -> str:
        """Return a rotated token when available, otherwise the derived generation-zero token."""
        try:
            token = Path(self.token_path).read_text(encoding="utf-8").strip()
        except OSError:
            token = ""
        return token or self.token

"""The HTTP transport puts real student data on a network port, so the guard in front of it is tested.

These are the tests that matter most in this repository. Over stdio a mistake here is invisible;
over HTTP it is a disclosure.
"""

from __future__ import annotations

from collections.abc import Iterator

import httpx
import pytest
from mcp.server.fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.testclient import TestClient

from hive_mcp.config import MIN_TOKEN_LENGTH, ConfigurationError, HttpSettings, transport_from_environment
from hive_mcp.http import HEALTH_PATH, build_http_app

OK = 200
UNAUTHORIZED = 401
TEST_PORT = 9000
#: Statuses that all mean "you got nothing"; what must never appear on a guarded path is a 2xx.
REFUSED = {401, 404, 405}

TOKEN = "a" * MIN_TOKEN_LENGTH
OTHER_TOKEN = "b" * MIN_TOKEN_LENGTH


def _app() -> Starlette:
    server = FastMCP("TestMCP")

    @server.tool()
    def secret() -> str:
        """Stand in for a tool that returns student data."""
        return "checkers_brief"

    return build_http_app(server, HttpSettings(token=TOKEN, path="/mcp"))


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Yield a client over the real app, entered so the session manager's task group runs."""
    with TestClient(_app()) as running:
        yield running


def _initialize(client: TestClient, token: str | None) -> httpx.Response:
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "1"},
        },
    }
    return client.post("/mcp", json=body, headers=headers)


def test_a_request_without_a_token_is_refused(client: TestClient) -> None:
    """The default answer to an anonymous caller is no."""
    response = _initialize(client, None)
    assert response.status_code == UNAUTHORIZED
    assert "Bearer" in response.headers["www-authenticate"]


def test_a_request_with_the_wrong_token_is_refused(client: TestClient) -> None:
    """A token from somewhere else is worth exactly as much as none."""
    assert _initialize(client, OTHER_TOKEN).status_code == UNAUTHORIZED


def test_a_malformed_authorization_header_is_refused(client: TestClient) -> None:
    """Basic auth, a bare token, and an empty scheme must not slip through the prefix check."""
    for header in (TOKEN, f"Basic {TOKEN}", "Bearer", "Bearer ", f"Token {TOKEN}"):
        response = client.post("/mcp", json={}, headers={"Authorization": header})
        assert response.status_code == UNAUTHORIZED, header


def test_the_right_token_reaches_the_server(client: TestClient) -> None:
    """And the guard does not break the protocol it is guarding."""
    response = _initialize(client, TOKEN)
    assert response.status_code == OK
    assert "TestMCP" in response.text


def test_no_route_is_reachable_without_the_token_except_health(client: TestClient) -> None:
    """A path the guard forgot would be a hole; only the health check is meant to be open."""
    for path in ("/mcp", "/mcp/", "/", "/sse", "/messages/", "/anything"):
        assert client.get(path).status_code in REFUSED, path
        assert client.post(path, json={}).status_code in REFUSED, path


def test_the_health_endpoint_needs_no_credential_and_leaks_nothing(client: TestClient) -> None:
    """An orchestrator has to be able to check liveness without holding a Segel credential."""
    response = client.get(HEALTH_PATH)
    assert response.status_code == OK
    assert response.json() == {"status": "ok"}


def test_serving_over_http_without_a_token_is_refused_at_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    """Failing closed is the whole design: no token, no server."""
    monkeypatch.delenv("HIVE_MCP_TOKEN", raising=False)
    with pytest.raises(ConfigurationError, match="will not start without a bearer token"):
        HttpSettings.from_environment()


def test_a_short_token_is_refused_rather_than_warned_about(monkeypatch: pytest.MonkeyPatch) -> None:
    """A guessable token is not meaningfully different from no token."""
    monkeypatch.setenv("HIVE_MCP_TOKEN", "short")
    with pytest.raises(ConfigurationError, match="at least"):
        HttpSettings.from_environment()


def test_settings_come_off_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Including the path, which has to agree with the nginx location and the client's URL."""
    monkeypatch.setenv("HIVE_MCP_TOKEN", TOKEN)
    monkeypatch.setenv("HIVE_MCP_HOST", "0.0.0.0")
    monkeypatch.setenv("HIVE_MCP_PORT", "9000")
    monkeypatch.setenv("HIVE_MCP_PATH", "hive-mcp/")
    monkeypatch.setenv("HIVE_MCP_ALLOWED_HOSTS", "hive.example.com, hive.example.com:443 ,")
    settings = HttpSettings.from_environment()
    assert settings.host == "0.0.0.0"
    assert settings.port == TEST_PORT
    assert settings.path == "/hive-mcp"  # normalised, however it was written
    assert settings.allowed_hosts == ("hive.example.com", "hive.example.com:443")


def test_stdio_stays_the_default_transport(monkeypatch: pytest.MonkeyPatch) -> None:
    """An existing per-client configuration must not start serving on a port after an upgrade."""
    monkeypatch.delenv("HIVE_MCP_TRANSPORT", raising=False)
    assert transport_from_environment() == "stdio"


def test_an_unknown_transport_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """A typo must not silently fall back to serving on a network port."""
    monkeypatch.setenv("HIVE_MCP_TRANSPORT", "htp")
    with pytest.raises(ConfigurationError, match="must be one of"):
        transport_from_environment()


def test_dns_rebinding_protection_is_off_unless_hosts_are_named() -> None:
    """The SDK rejects every request when protection is on with an empty allow-list.

    Configuring it unconditionally would produce a server that starts cleanly and refuses
    everything, which is a hard failure to diagnose from the client side.
    """
    server = FastMCP("TestMCP")
    build_http_app(server, HttpSettings(token=TOKEN))
    assert server.settings.transport_security is None

    named = FastMCP("TestMCP")
    build_http_app(named, HttpSettings(token=TOKEN, allowed_hosts=("hive.example.com",)))
    assert named.settings.transport_security is not None
    assert named.settings.transport_security.allowed_hosts == ["hive.example.com"]


def test_the_served_app_is_stateless_so_it_can_sit_behind_a_proxy() -> None:
    """Every tool is an independent read, so nothing needs session affinity across requests."""
    server = FastMCP("TestMCP")
    build_http_app(server, HttpSettings(token=TOKEN))
    assert server.settings.stateless_http
    assert server.settings.json_response

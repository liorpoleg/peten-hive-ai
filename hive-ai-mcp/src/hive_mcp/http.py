"""Serve the MCP over HTTP, so staff do not each install a Python toolchain.

In stdio mode every client launches its own copy of this server and needs uv, Python and the
service-account credentials on their own machine. Served over HTTP from the Hive host instead,
there is one process, one credential, and clients only need a URL.

That trade has a consequence worth being explicit about. Over stdio the credential never leaves the
operator's machine; over HTTP the port is reachable by anything that can route to it, and behind it
sits a Segel-clearance view of real submissions, checker commentary and staff-only rubric scores. So
the bearer token here is not decoration: the server refuses to start without one, the comparison is
constant-time, and only the health endpoint is exempt.

The token is a *shared* secret. Every caller presenting it is the same Segel service account, so
this authenticates the deployment rather than the person — Hive's own audit trail cannot tell two
token holders apart. Treat it as an internal-network credential and rotate it like one.
"""

from __future__ import annotations

import hmac
from collections.abc import Awaitable, Callable, Iterable

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route
from starlette.types import Receive, Scope, Send

from hive_mcp.config import HttpSettings

#: Reachable without the token, so an orchestrator can check liveness without holding a credential.
#: It reports nothing about Hive or its data.
HEALTH_PATH = "/healthz"

_BEARER_PREFIX = "bearer "


def _header(scope: Scope, name: bytes) -> str:
    headers: Iterable[tuple[bytes, bytes]] = scope.get("headers") or []
    for key, value in headers:
        if key.lower() == name:
            return value.decode("latin-1")
    return ""


class BearerTokenMiddleware:
    """Reject any request that does not present the shared bearer token."""

    def __init__(
        self,
        app: Callable[[Scope, Receive, Send], Awaitable[None]],
        *,
        token: str | Callable[[], str],
        exempt_paths: Iterable[str] = (HEALTH_PATH,),
    ) -> None:
        """Wrap an ASGI app so every path but the exempt ones needs the token."""
        self._app = app
        self._token = token
        self._exempt = frozenset(exempt_paths)

    def _authorized(self, scope: Scope) -> bool:
        presented = _header(scope, b"authorization")
        if not presented.lower().startswith(_BEARER_PREFIX):
            return False
        # compare_digest rather than ==, so a wrong token cannot be recovered a character at a time
        # from how long the comparison took.
        expected = self._token() if callable(self._token) else self._token
        return hmac.compare_digest(presented[len(_BEARER_PREFIX) :].strip(), expected)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Pass authorized HTTP requests through and answer everything else with 401."""
        if scope["type"] != "http" or scope.get("path") in self._exempt:
            await self._app(scope, receive, send)
            return
        if not self._authorized(scope):
            response = JSONResponse(
                {"error": "unauthorized", "detail": "This endpoint requires a bearer token."},
                status_code=401,
                headers={"WWW-Authenticate": 'Bearer realm="hive-mcp"'},
            )
            await response(scope, receive, send)
            return
        await self._app(scope, receive, send)


async def health(_request: Request) -> Response:
    """Report that the process is up, and nothing else."""
    return JSONResponse({"status": "ok"})


def build_http_app(server: FastMCP, settings: HttpSettings) -> Starlette:
    """Build the token-guarded ASGI app that serves one FastMCP over Streamable HTTP.

    Stateless sessions are deliberate: every tool here is an independent read, so nothing needs to
    survive between requests, and a stateless server can sit behind a proxy without session
    affinity. JSON responses rather than a held-open event stream keep it working through a proxy
    that buffers.
    """
    server.settings.streamable_http_path = settings.path
    server.settings.stateless_http = True
    server.settings.json_response = True
    # The SDK enables DNS-rebinding protection whenever this object exists, and an empty allow-list
    # then rejects everything — so it is configured only when hosts were actually named.
    server.settings.transport_security = (
        TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=list(settings.allowed_hosts))
        if settings.allowed_hosts
        else None
    )

    app = server.streamable_http_app()
    app.router.routes.insert(0, Route(HEALTH_PATH, health, methods=["GET"]))
    app.add_middleware(BearerTokenMiddleware, token=settings.current_token)
    return app

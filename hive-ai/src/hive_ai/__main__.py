"""Sidecar entrypoint: serve /ai/ and run the ingest poll loop beside it."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from hive_ai.config import Settings
from hive_ai.ingest.poller import AssignmentPoller
from hive_ai.web.app import Services, build_services, create_app

LOGGER = logging.getLogger("hive_ai")


async def _poll_loop(services: Services) -> None:
    """Poll Hive for changed assignments until cancelled.

    Failures are logged and retried rather than fatal: the sidecar going quiet must never
    become Hive going down.
    """
    if services.database is None:
        LOGGER.warning("No read-only database configured; ingest is disabled")
        return
    poller = AssignmentPoller(services.connection, services.database)
    while True:
        try:
            recorded = await asyncio.to_thread(poller.poll_once)
            if recorded:
                LOGGER.info("Ingest recorded %d new assignment events", recorded)
        except Exception:
            LOGGER.exception("Ingest poll failed; retrying after the interval")
        await asyncio.sleep(services.settings.poll_interval_seconds)


def build_application(settings: Settings) -> FastAPI:
    """Build the application with the ingest loop attached to its lifespan."""
    services = build_services(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        task = asyncio.create_task(_poll_loop(services))
        try:
            yield
        finally:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    app = create_app(services)
    app.router.lifespan_context = lifespan
    return app


def main() -> None:
    """Run the sidecar."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = Settings.from_environment()
    LOGGER.info(
        "Starting Hive AI sidecar; default egress ceiling %s, staff-editable: %s",
        settings.default_egress_ceiling.wire_name,
        not settings.egress_ceiling_locked,
    )
    uvicorn.run(build_application(settings), host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()

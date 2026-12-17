"""Shared pieces of asking an endpoint what it serves.

Both backends speak the same listing shape — ``{"data": [{"id": ...}]}`` — and both fail in
the same handful of ways, so the parsing and the plain-English explanation of a failure live
here rather than being written twice with two different tones.
"""

from __future__ import annotations

import httpx

from hive_ai.providers.base import ModelChoice

_UNAUTHORIZED = (401, 403)
_NOT_FOUND = 404


def status_explanation(error: httpx.HTTPStatusError, *, listing_is_optional: bool = True) -> str:
    """Turn a failed listing into something a staff member can act on.

    An unauthorised listing is by far the most common outcome — the endpoint is right and the
    key is missing, wrong, or sitting in a variable compose never passed into the container —
    so it is said plainly rather than surfacing as a bare 401.
    """
    status = error.response.status_code
    if status in _UNAUTHORIZED:
        return (
            f"{error.request.url} rejected the credential ({status}). Check the value of the "
            "environment variable named below, and that compose passes it into this container."
        )
    if status == _NOT_FOUND and listing_is_optional:
        return f"{error.request.url} offers no model listing (404). Type the model name instead."
    return f"{error.request.url} answered {status}."


def parse_openai_listing(body: object, *, describe_with: str = "owned_by") -> tuple[ModelChoice, ...]:
    """Read an OpenAI-shaped ``{"data": [{"id": ...}]}`` listing.

    Servers decorate these entries differently and add fields freely, so an entry without a
    usable ``id`` is skipped rather than failing the whole listing: one odd row should not
    cost staff the other forty. ``describe_with`` names the field worth showing beside each
    id — the owner for a model, the underlying model for an Azure deployment.
    """
    if not isinstance(body, dict):
        return ()
    entries = body.get("data")
    if not isinstance(entries, list):
        return ()
    choices = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        identifier = entry.get("id")
        if not isinstance(identifier, str) or not identifier:
            continue
        description = entry.get(describe_with)
        choices.append(ModelChoice(id=identifier, description=description if isinstance(description, str) else ""))
    return tuple(sorted(choices, key=lambda choice: choice.id))

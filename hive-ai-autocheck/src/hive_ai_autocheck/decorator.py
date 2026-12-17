"""``@ai_autocheck()``: the framework's own decorator, under a hard ceiling.

This wraps the stock ``@autocheck()`` rather than reimplementing it. That is the whole reason the
framework needs no modification to support AI checks: the response is clamped on the way *into*
the framework, so it reaches the same registry, the same per-bucket ``max()`` and the same
``output.json`` as every deterministic test, with no seam added for us.

Because the clamp happens before registration, it is applied **per response, before** the
aggregation. Clamping the aggregate instead would be worse than useless: an AI comment and a
deterministic ``Redo`` aggregate to ``Redo``, and clamping that would discard a real failure.

Where a too-decisive verdict is sent is a deliberate choice and not the obvious one. The original
plan said "clamp to AutoCheck"; this sends ``Done`` and ``Redo`` to ``Comment`` instead, because
``AutoCheck`` is not status-neutral. Mapping the AI's most negative judgement onto a response type
that can *advance* a hanich waiting on autochecks would turn its strongest complaint into
progress. ``Comment`` delivers the same text and moves nothing.
"""

from __future__ import annotations

import functools
import logging
from collections.abc import Callable
from typing import cast

from autocheck.autocheck import AutocheckResponse, autocheck
from autocheck.output import ResponseType

logger = logging.getLogger(__name__)

#: The only response types an AI check may produce. Enforced here and, independently, in the
#: sidecar: neither side trusts the other to have done it.
AI_CEILING = frozenset({ResponseType.Comment, ResponseType.AutoCheck})

#: What an AI check function may return.
AICheckFunction = Callable[..., AutocheckResponse | None]


def clamp_to_ai_ceiling(response_type: ResponseType) -> ResponseType:
    """Return the strongest response type an AI check is allowed to express.

    ``AutoCheck`` and ``Comment`` pass through. ``Done`` and ``Redo`` become ``Comment``: the AI
    said something decisive, so its text is worth delivering, but the decision is not its to make.
    """
    if response_type in AI_CEILING:
        return response_type
    logger.info(f"Clamping an AI response type of {response_type} to {ResponseType.Comment}")
    return ResponseType.Comment


def clamp_response(response: AutocheckResponse) -> AutocheckResponse:
    """Return the same response with its verdict brought inside the AI ceiling."""
    clamped = clamp_to_ai_ceiling(response.response_type)
    if clamped == response.response_type:
        return response
    return AutocheckResponse(
        content_descriptors=response.content_descriptors,
        response_type=clamped,
        segel_only=response.segel_only,
        hide_checker_name=response.hide_checker_name,
        title=response.title,
    )


def _require_response(response: object) -> AutocheckResponse | None:
    """Accept an AutocheckResponse or nothing, and reject anything else by name.

    Unlike ``@autocheck()``, a boolean is not accepted. ``bool_to_response`` maps ``False`` to
    ``Redo``, and silently clamping that would read as an AI check that failed a hanich when it did
    nothing of the kind. An AI check states its own response type.
    """
    if response is None or isinstance(response, AutocheckResponse):
        return response
    msg = "An AI autocheck must return an AutocheckResponse or None"
    raise TypeError(msg)


def ai_autocheck(*, test_title: str | None = None) -> Callable[[AICheckFunction], AICheckFunction]:
    """Mark a test as an AI check, clamping whatever it returns to the AI ceiling.

    Otherwise identical to ``@autocheck()``: same registration, same aggregation, same error
    handling, because it *is* ``@autocheck()`` with a clamp in front. A test decorated with this
    cannot pass or fail a hanich no matter what it returns.
    """

    def decorate(function: AICheckFunction) -> AICheckFunction:
        @functools.wraps(function)
        def clamped(*args: object, **kwargs: object) -> AutocheckResponse | None:
            response = _require_response(function(*args, **kwargs))
            return clamp_response(response) if response is not None else None

        # The framework annotates `autocheck()` as returning `Callable[..., AutocheckResponse
        # | bool | None]` -- its *decorated function's* type rather than the decorator's. The
        # cast states what it actually returns. Fixing it upstream would be better, but this
        # fork's patch to the framework is deliberately confined to one file.
        apply = cast(
            "Callable[[AICheckFunction], AICheckFunction]",
            autocheck(test_title=test_title),
        )
        return apply(clamped)

    return decorate

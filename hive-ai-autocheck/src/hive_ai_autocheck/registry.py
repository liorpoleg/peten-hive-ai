"""The one place this plugin reaches into the framework's internals.

The framework keeps the responses each test registered in a module-level ``__test_responses``
dict, and exposes no public reader for it. An AI check needs one: the sidecar's quota gate asks
whether the deterministic tests passed, and the answer is exactly what those tests registered.

Reaching into a private name is a real coupling and it is isolated here rather than spread across
the plugin, so there is one place to change if the framework ever grows a public accessor. Two
things keep it honest:

- The leading double underscore is **not** name-mangled, because mangling only applies inside a
  class body. ``getattr(module, "__test_responses")`` is an ordinary attribute lookup.
- If the attribute disappears, this raises. It must never quietly report "no deterministic tests
  ran", because that is indistinguishable from an exercise that has none -- and it would silently
  hand every submission a model call the quota gate was supposed to withhold.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from autocheck.autocheck import AutocheckResponse
    from autocheck.output import ResponseType

#: The framework's private registry. Pinned by a test, because a rename must fail loudly.
REGISTRY_ATTRIBUTE = "__test_responses"


class RegistryUnavailableError(RuntimeError):
    """Raised when the framework no longer keeps its responses where this plugin expects."""


def recorded_responses() -> Mapping[str, AutocheckResponse]:
    """Return what the session has registered so far, read-only."""
    return MappingProxyType(_mutable_registry())


def _mutable_registry() -> dict[str, AutocheckResponse]:
    """Return the framework's registry itself, raising if it has moved."""
    # Imported here, not at module scope. pytest loads this plugin through its entry point
    # *before* any conftest runs, and importing autocheck.autocheck pulls in the framework's
    # Settings, which has required fields and raises at import if they are unset. At module
    # scope that would make merely having this package installed break every pytest session
    # in an image that has not configured the framework.
    from autocheck import autocheck as framework  # noqa: PLC0415

    try:
        registry: dict[str, AutocheckResponse] = getattr(framework, REGISTRY_ATTRIBUTE)
    except AttributeError as error:
        msg = (
            f"The autocheck framework has no {REGISTRY_ATTRIBUTE!r}; this plugin cannot tell "
            f"whether the deterministic tests passed and will not guess"
        )
        raise RegistryUnavailableError(msg) from error
    return registry


def reset_responses() -> None:
    """Clear the framework's registry.

    Test support. A real session fills the registry exactly once, so nothing in production has
    any reason to empty it; a suite that exercises more than one session-shaped scenario in one
    process does. It lives here rather than in the tests because this module is the one place
    that is allowed to know where the registry is.
    """
    _mutable_registry().clear()


def deterministic_verdict() -> ResponseType | None:
    """Return the most decisive verdict the deterministic tests reached, or None if none ran.

    Only meaningful because the plugin orders AI checks after every other test in the session.
    """
    responses = list(recorded_responses().values())
    if not responses:
        return None
    return max(response.response_type for response in responses)

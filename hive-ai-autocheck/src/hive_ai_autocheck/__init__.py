"""AI checks for Hive's autocheck framework, metered by the Hive AI sidecar.

This package adds an AI check to an **unmodified** framework. It holds no provider, no endpoint
and no credential: its only route to a model is the sidecar, and the sidecar spends a hanich's
budget before it generates. An unmetered AI check is therefore not something a course author can
write, rather than something they must remember not to.

Nothing here is imported eagerly, and that is load-bearing rather than an optimisation. pytest
loads this package's plugin through its ``pytest11`` entry point before any conftest runs, and the
framework's own ``Settings`` has required fields that raise at import when unset. Importing the
framework at package-import time would therefore make merely *installing* this package break every
pytest session in an image that has not configured the framework -- the opposite of opt-in.
"""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    # Re-exported with redundant aliases so a type checker treats them as public names of
    # this module. At runtime they are resolved by __getattr__ below instead.
    from hive_ai_autocheck.client import AICheckClient as AICheckClient
    from hive_ai_autocheck.client import AICheckFile as AICheckFile
    from hive_ai_autocheck.client import AICheckRefused as AICheckRefused
    from hive_ai_autocheck.client import AICheckResult as AICheckResult
    from hive_ai_autocheck.client import AICheckUnavailableError as AICheckUnavailableError
    from hive_ai_autocheck.client import TraditionalAutocheck as TraditionalAutocheck
    from hive_ai_autocheck.decorator import AI_CEILING as AI_CEILING
    from hive_ai_autocheck.decorator import ai_autocheck as ai_autocheck
    from hive_ai_autocheck.decorator import clamp_response as clamp_response
    from hive_ai_autocheck.decorator import clamp_to_ai_ceiling as clamp_to_ai_ceiling

__all__ = [
    "AI_CEILING",
    "AICheckClient",
    "AICheckFile",
    "AICheckRefused",
    "AICheckResult",
    "AICheckUnavailableError",
    "TraditionalAutocheck",
    "ai_autocheck",
    "clamp_response",
    "clamp_to_ai_ceiling",
]
_EXPORTS = {
    "AI_CEILING": "hive_ai_autocheck.decorator",
    "ai_autocheck": "hive_ai_autocheck.decorator",
    "clamp_response": "hive_ai_autocheck.decorator",
    "clamp_to_ai_ceiling": "hive_ai_autocheck.decorator",
    "AICheckClient": "hive_ai_autocheck.client",
    "AICheckFile": "hive_ai_autocheck.client",
    "AICheckRefused": "hive_ai_autocheck.client",
    "AICheckResult": "hive_ai_autocheck.client",
    "AICheckUnavailableError": "hive_ai_autocheck.client",
    "TraditionalAutocheck": "hive_ai_autocheck.client",
}


def __getattr__(name: str) -> Any:  # noqa: ANN401 - PEP 562 module __getattr__
    """Resolve a public name on first use, importing the framework no earlier than necessary."""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        msg = f"module {__name__!r} has no attribute {name!r}"
        raise AttributeError(msg)
    import importlib  # noqa: PLC0415 - deferred with everything else in this module

    return getattr(importlib.import_module(module_name), name)

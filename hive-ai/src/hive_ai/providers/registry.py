"""Provider construction, gated on the course egress ceiling.

Every path to a model call goes through :func:`build_provider`, and every such path checks
the ceiling before anything is constructed. This is the code half of "no safety property may
depend on prompt text".
"""

from __future__ import annotations

import httpx

from hive_ai.egress import EgressClass, enforce_ceiling, validate_declaration
from hive_ai.providers import azure_foundry, openai_compatible, openai_responses
from hive_ai.providers.base import (
    ModelCatalog,
    ModelProvider,
    ProviderConfig,
    ProviderConfigurationError,
)

KINDS = (openai_compatible.KIND, openai_responses.KIND, azure_foundry.KIND)


def build_provider(
    config: ProviderConfig,
    ceiling: EgressClass,
    *,
    require_model: bool = True,
    transport: httpx.BaseTransport | None = None,
) -> ModelProvider:
    """Construct a provider, or refuse if it would exceed the course egress ceiling.

    Order matters: the declaration is validated against the endpoint first, so an endpoint
    that under-declares its egress cannot slip past the ceiling check.

    ``require_model`` is relaxed only by :func:`discover_models`, whose whole purpose is to
    find the model name out. The egress checks above it are not conditional on anything.
    """
    if not config.endpoint:
        msg = "A provider needs an endpoint"
        raise ProviderConfigurationError(msg)
    validate_declaration(config.endpoint, config.egress_class)
    enforce_ceiling(config.egress_class, ceiling)

    if config.kind == openai_compatible.KIND:
        return openai_compatible.OpenAICompatibleProvider(
            config,
            require_model=require_model,
            transport=transport,
        )
    if config.kind == openai_responses.KIND:
        return openai_responses.OpenAIResponsesProvider(
            config,
            require_model=require_model,
            transport=transport,
        )
    if config.kind == azure_foundry.KIND:
        return azure_foundry.AzureAIFoundryProvider(config, require_model=require_model, transport=transport)
    msg = f"Unknown provider kind {config.kind!r}; expected one of: {', '.join(KINDS)}"
    raise ProviderConfigurationError(msg)


def discover_models(
    config: ProviderConfig,
    ceiling: EgressClass,
    *,
    transport: httpx.BaseTransport | None = None,
) -> ModelCatalog:
    """Ask an endpoint what it serves, through the same gate every other call goes through.

    Discovery is a real request to a real endpoint, carrying the deployment's credential, so
    it is exactly as much egress as a generation call and gets exactly the same treatment: the
    provider is built by :func:`build_provider` or it is not built at all. Routing it around
    the ceiling would make "which models can I pick from?" the one question that reaches a
    provider the course has refused.

    No student writing is sent — the request is a bare listing — but the connection itself is
    the thing being controlled, and it is still recorded in the audit log by the caller.
    """
    provider = build_provider(config, ceiling, require_model=False, transport=transport)
    return provider.discover()

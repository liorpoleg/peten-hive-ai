"""OpenAI-compatible chat-completions backend.

Covers a self-hosted large open model behind an OpenAI-shaped endpoint, which is the
in-cluster case, and any other server speaking the same protocol.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

from hive_ai.egress import EgressClass
from hive_ai.providers.base import (
    GenerationRequest,
    GenerationResult,
    ModelCatalog,
    ProviderConfig,
    ProviderConfigurationError,
    ProviderDiscoveryError,
    ProviderGenerationError,
    ProviderRejectedInputError,
)
from hive_ai.providers.content import chat_user_content
from hive_ai.providers.listing import parse_openai_listing, status_explanation

KIND = "openai_compatible"

MISSING_MODEL = "An OpenAI-compatible provider needs a model name"


class OpenAICompatibleProvider:
    """Chat-completions client for any OpenAI-compatible endpoint."""

    def __init__(
        self,
        config: ProviderConfig,
        *,
        require_model: bool = True,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        """Build the client; no request is made until generate() or discover() is called.

        ``require_model`` is relaxed only for discovery, which exists precisely to find out
        what the model names are. Nothing else is relaxed with it, and generate() checks
        again, so a provider built for discovery still cannot call a model nameless.
        """
        if require_model and not config.model:
            raise ProviderConfigurationError(MISSING_MODEL)
        self._config = config
        self._client = httpx.Client(
            base_url=config.endpoint.rstrip("/"),
            timeout=120.0,
            transport=transport,
        )

    @property
    def config(self) -> ProviderConfig:
        """Return the configuration this provider was constructed from."""
        return self._config

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self._config.credential_env_var:
            credential = os.environ.get(self._config.credential_env_var, "").strip()
            if not credential:
                msg = (
                    f"Provider references credential {self._config.credential_env_var} "
                    "but that environment variable is empty"
                )
                raise ProviderConfigurationError(msg)
            headers["Authorization"] = f"Bearer {credential}"
        return headers

    def discover(self) -> ModelCatalog:
        """List the models this endpoint serves.

        ``GET /v1/models`` is the one route the OpenAI-compatible ecosystem agrees on — vLLM,
        llama.cpp, Ollama's shim and the hosted services all answer it in the same shape — so
        staff pick a name from a list instead of guessing at one and finding out on the first
        real call. There is no API version in this protocol; the field stays empty rather than
        inventing a value for it.
        """
        try:
            response = self._client.get("/v1/models", headers=self._headers())
            response.raise_for_status()
            body = response.json()
        except httpx.HTTPStatusError as error:
            raise ProviderDiscoveryError(status_explanation(error)) from error
        except httpx.HTTPError as error:
            msg = f"Could not reach {self._config.endpoint}: {error}"
            raise ProviderDiscoveryError(msg) from error
        except ValueError as error:  # json.JSONDecodeError is a subclass
            msg = f"{self._config.endpoint} answered /v1/models with something that is not JSON"
            raise ProviderDiscoveryError(msg) from error
        return ModelCatalog(models=parse_openai_listing(body))

    def generate(self, request: GenerationRequest) -> GenerationResult:
        """Call the chat-completions endpoint once."""
        if not self._config.model:
            raise ProviderConfigurationError(MISSING_MODEL)
        payload: dict[str, Any] = {
            "model": self._config.model,
            "messages": [
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": chat_user_content(request)},
            ],
            "max_tokens": request.max_output_tokens,
            "temperature": request.temperature,
        }
        try:
            response = self._client.post("/v1/chat/completions", json=payload, headers=self._headers())
            response.raise_for_status()
            body = response.json()
        except httpx.HTTPStatusError as error:
            msg = f"OpenAI-compatible provider rejected generation with HTTP {error.response.status_code}"
            error_type = (
                ProviderRejectedInputError
                if error.response.status_code in {400, 413, 415, 422}
                else ProviderGenerationError
            )
            raise error_type(msg) from error
        except httpx.HTTPError as error:
            msg = f"OpenAI-compatible provider could not complete generation: {error}"
            raise ProviderGenerationError(msg) from error
        except ValueError as error:
            msg = "OpenAI-compatible provider returned generation output that is not JSON"
            raise ProviderGenerationError(msg) from error
        usage = body.get("usage") or {}
        return GenerationResult(
            text=str(body["choices"][0]["message"]["content"]),
            provider_kind=KIND,
            model=self._config.model,
            egress_class=EgressClass(self._config.egress_class),
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
        )

    def close(self) -> None:
        """Close the underlying connection pool."""
        self._client.close()

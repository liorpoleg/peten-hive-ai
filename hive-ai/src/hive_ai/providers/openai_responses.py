"""OpenAI Responses API backend.

The Responses API is a separate wire protocol from chat completions.  Azure's v1 gateway and
reasoning/Codex models expose this route, so treating them as merely another model name on the
chat-completions backend produces a late 404 or 400 after budget has already been reserved.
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
from hive_ai.providers.content import responses_input
from hive_ai.providers.listing import parse_openai_listing, status_explanation

KIND = "openai_responses"

MISSING_MODEL = "An OpenAI Responses provider needs a model name"
MISSING_OUTPUT = "The OpenAI Responses provider returned no output text"


class OpenAIResponsesProvider:
    """Client for ``POST /v1/responses`` and the shared model-listing route."""

    def __init__(
        self,
        config: ProviderConfig,
        *,
        require_model: bool = True,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        """Build the client without making a request until discovery or generation."""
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
        """Return the selected endpoint, model, credential reference and egress class."""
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
        """List the models advertised by the endpoint's OpenAI v1 surface."""
        try:
            response = self._client.get("/v1/models", headers=self._headers())
            response.raise_for_status()
            body = response.json()
        except httpx.HTTPStatusError as error:
            raise ProviderDiscoveryError(status_explanation(error)) from error
        except httpx.HTTPError as error:
            msg = f"Could not reach {self._config.endpoint}: {error}"
            raise ProviderDiscoveryError(msg) from error
        except ValueError as error:
            msg = f"{self._config.endpoint} answered /v1/models with something that is not JSON"
            raise ProviderDiscoveryError(msg) from error
        return ModelCatalog(models=parse_openai_listing(body))

    def generate(self, request: GenerationRequest) -> GenerationResult:
        """Generate through ``/v1/responses`` without chat-only parameters."""
        if not self._config.model:
            raise ProviderConfigurationError(MISSING_MODEL)
        payload: dict[str, Any] = {
            "model": self._config.model,
            "instructions": request.system_prompt,
            "input": responses_input(request),
            "max_output_tokens": request.max_output_tokens,
        }
        try:
            response = self._client.post("/v1/responses", json=payload, headers=self._headers())
            response.raise_for_status()
            body = response.json()
        except httpx.HTTPStatusError as error:
            msg = f"OpenAI Responses provider rejected generation with HTTP {error.response.status_code}"
            error_type = (
                ProviderRejectedInputError
                if error.response.status_code in {400, 413, 415, 422}
                else ProviderGenerationError
            )
            raise error_type(msg) from error
        except httpx.HTTPError as error:
            msg = f"OpenAI Responses provider could not complete generation: {error}"
            raise ProviderGenerationError(msg) from error
        except ValueError as error:
            msg = "OpenAI Responses provider returned generation output that is not JSON"
            raise ProviderGenerationError(msg) from error
        text = _output_text(body)
        if not text:
            raise ProviderConfigurationError(MISSING_OUTPUT)
        usage = body.get("usage") or {}
        return GenerationResult(
            text=text,
            provider_kind=KIND,
            model=self._config.model,
            egress_class=EgressClass(self._config.egress_class),
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
        )

    def close(self) -> None:
        """Close the underlying connection pool."""
        self._client.close()


def _output_text(body: object) -> str:
    """Extract text from both canonical and convenience Responses API shapes."""
    if not isinstance(body, dict):
        return ""
    direct = body.get("output_text")
    if isinstance(direct, str) and direct:
        return direct
    texts: list[str] = []
    output = body.get("output")
    if not isinstance(output, list):
        return ""
    for item in output:
        if not isinstance(item, dict):
            continue
        content = item.get("content")
        if not isinstance(content, list):
            continue
        for part in content:
            if not isinstance(part, dict) or part.get("type") != "output_text":
                continue
            text = part.get("text")
            if isinstance(text, str):
                texts.append(text)
    return "\n".join(texts)

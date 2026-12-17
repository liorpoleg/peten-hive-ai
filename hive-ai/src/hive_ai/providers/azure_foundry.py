"""Azure AI Foundry backend.

The concrete managed-provider case from the design. Reached over a VNet-linked private
endpoint it is network-attached; reached over its public hostname it is public-internet, and
the endpoint classifier in ``egress`` refuses a declaration that pretends otherwise.
"""

from __future__ import annotations

import os
import re
from typing import Any

import httpx

from hive_ai.egress import EgressClass
from hive_ai.providers.base import (
    GenerationRequest,
    GenerationResult,
    ModelCatalog,
    ModelChoice,
    ProviderConfig,
    ProviderConfigurationError,
    ProviderDiscoveryError,
    ProviderGenerationError,
    ProviderRejectedInputError,
)
from hive_ai.providers.content import chat_user_content
from hive_ai.providers.listing import parse_openai_listing, status_explanation

KIND = "azure_ai_foundry"
DEFAULT_API_VERSION = "2024-10-21"

MISSING_MODEL = "An Azure AI Foundry provider needs a deployment name in the model field"
MISSING_CREDENTIAL = "An Azure AI Foundry provider needs a credential environment variable name"

#: Sent only to be rejected. Azure answers an unknown api-version by naming the ones it does
#: accept, and that error message is the only enumeration the data plane offers — there is no
#: "list api versions" route. So we ask a question we know is wrong to read the answer.
PROBE_API_VERSION = "0000-00-00"

_API_VERSION = re.compile(r"\d{4}-\d{2}-\d{2}(?:-preview)?")


def parse_api_versions(text: str) -> tuple[str, ...]:
    """Pull the supported api-versions out of Azure's rejection of PROBE_API_VERSION.

    Scanning the whole body rather than a particular JSON field on purpose: the wording and
    the nesting of that error have changed more than once across Azure's own API generations,
    while the dated version strings inside it have not.
    """
    found = {match for match in _API_VERSION.findall(text) if match != PROBE_API_VERSION}
    return tuple(sorted(found))


def preferred_api_version(versions: tuple[str, ...]) -> str:
    """Choose the newest stable version, preferring anything stable over anything preview.

    A preview version can be withdrawn and can change shape under a deployment that is running
    fine, so it is only chosen when the endpoint offers nothing else. Dated names sort
    chronologically as strings, which is why ``max`` is enough here.
    """
    stable = [version for version in versions if not version.endswith("-preview")]
    if stable:
        return max(stable)
    return max(versions) if versions else ""


class AzureAIFoundryProvider:
    """Azure AI Foundry / Azure OpenAI deployment client."""

    def __init__(
        self,
        config: ProviderConfig,
        *,
        require_model: bool = True,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        """Build the client; no request is made until generate() or discover() is called.

        ``require_model`` is relaxed only for discovery, which exists to find out what the
        deployment names are. The credential is still required — Azure will not list anything
        without one — and generate() checks the deployment name again regardless.
        """
        if require_model and not config.model:
            raise ProviderConfigurationError(MISSING_MODEL)
        if not config.credential_env_var:
            raise ProviderConfigurationError(MISSING_CREDENTIAL)
        self._config = config
        self._api_version = config.api_version or DEFAULT_API_VERSION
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
        credential = os.environ.get(self._config.credential_env_var, "").strip()
        if not credential:
            msg = (
                f"Provider references credential {self._config.credential_env_var} "
                "but that environment variable is empty"
            )
            raise ProviderConfigurationError(msg)
        return {"Content-Type": "application/json", "api-key": credential}

    def _get(self, path: str, api_version: str) -> httpx.Response:
        """Issue one authenticated data-plane GET, or explain why it could not be made."""
        try:
            return self._client.get(path, params={"api-version": api_version}, headers=self._headers())
        except httpx.HTTPError as error:
            msg = f"Could not reach {self._config.endpoint}: {error}"
            raise ProviderDiscoveryError(msg) from error

    def detect_api_versions(self) -> tuple[str, ...]:
        """Ask the endpoint which api-versions it accepts, returning () when it will not say.

        Deliberately tolerant: an endpoint that answers the probe in an unexpected shape gives
        no versions rather than an error, and the caller falls back to the shipped default.
        Failing here would block configuring a deployment that works perfectly well.
        """
        response = self._get("/openai/deployments", PROBE_API_VERSION)
        return parse_api_versions(response.text)

    def _list(self, path: str, api_version: str, describe_with: str) -> tuple[ModelChoice, ...] | None:
        """Return one listing's choices, or None when this route is not offered here."""
        response = self._get(path, api_version)
        if response.status_code == httpx.codes.NOT_FOUND:
            return None
        try:
            response.raise_for_status()
            body = response.json()
        except httpx.HTTPStatusError as error:
            raise ProviderDiscoveryError(status_explanation(error, listing_is_optional=False)) from error
        except ValueError as error:  # json.JSONDecodeError is a subclass
            msg = f"{self._config.endpoint}{path} answered with something that is not JSON"
            raise ProviderDiscoveryError(msg) from error
        return parse_openai_listing(body, describe_with=describe_with)

    def discover(self) -> ModelCatalog:
        """Detect the api-version, then list this resource's deployments.

        Two steps because Azure needs both and neither is guessable: the deployment name is
        chosen by whoever created it in the portal, and an api-version that is merely close
        enough is rejected outright. Deployments come first because they are what the model
        field actually wants; the base-model listing is a fallback for a resource that does
        not expose the deployment route, and it is labelled as such so nobody pastes a model
        name where a deployment name belongs.
        """
        detected = self.detect_api_versions()
        api_version = self._config.api_version or preferred_api_version(detected) or DEFAULT_API_VERSION

        choices = self._list("/openai/deployments", api_version, describe_with="model")
        if choices is not None:
            note = f"{len(choices)} deployment(s) on this resource."
            return ModelCatalog(
                models=choices,
                api_version=api_version,
                api_versions=detected,
                note=note,
            )

        models = self._list("/openai/models", api_version, describe_with="lifecycle_status")
        if models is None:
            msg = (
                f"{self._config.endpoint} lists neither deployments nor models at api-version "
                f"{api_version}. Type the deployment name instead."
            )
            raise ProviderDiscoveryError(msg)
        note = (
            f"This resource does not list deployments, so these are the {len(models)} base models it "
            "offers. The model field needs your deployment's name, which may differ."
        )
        return ModelCatalog(
            models=models,
            api_version=api_version,
            api_versions=detected,
            note=note,
        )

    def generate(self, request: GenerationRequest) -> GenerationResult:
        """Call one deployment's chat-completions endpoint once."""
        if not self._config.model:
            raise ProviderConfigurationError(MISSING_MODEL)
        payload: dict[str, Any] = {
            "messages": [
                {"role": "system", "content": request.system_prompt},
                {"role": "user", "content": chat_user_content(request)},
            ],
            "max_tokens": request.max_output_tokens,
            "temperature": request.temperature,
        }
        try:
            response = self._client.post(
                f"/openai/deployments/{self._config.model}/chat/completions",
                params={"api-version": self._api_version},
                json=payload,
                headers=self._headers(),
            )
            response.raise_for_status()
            body = response.json()
        except httpx.HTTPStatusError as error:
            msg = f"Azure AI Foundry provider rejected generation with HTTP {error.response.status_code}"
            error_type = (
                ProviderRejectedInputError
                if error.response.status_code in {400, 413, 415, 422}
                else ProviderGenerationError
            )
            raise error_type(msg) from error
        except httpx.HTTPError as error:
            msg = f"Azure AI Foundry provider could not complete generation: {error}"
            raise ProviderGenerationError(msg) from error
        except ValueError as error:
            msg = "Azure AI Foundry provider returned generation output that is not JSON"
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

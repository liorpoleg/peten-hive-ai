"""Model provider interface.

One interface, several backends. Every provider carries an egress class, and the class is
checked before the provider is constructed rather than before it is called, so an
over-reaching provider never exists as a callable object in the first place.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from hive_ai.egress import EgressClass


class ProviderNotConfiguredError(RuntimeError):
    """Raised when generation is attempted with no provider selected."""


class ProviderConfigurationError(ValueError):
    """Raised when a provider's configuration is incomplete or invalid."""


class ProviderDiscoveryError(RuntimeError):
    """Raised when an endpoint could not be asked what it serves.

    Separate from :class:`ProviderConfigurationError` because the configuration may be
    perfectly valid and the endpoint simply unreachable, still starting, or answering with a
    shape we do not recognise. Staff can still type a model name by hand in every such case,
    so this is never fatal — it degrades the convenience, not the surface.
    """


class ProviderGenerationError(RuntimeError):
    """Raised when a configured provider cannot complete one generation request."""


class ProviderRejectedInputError(ProviderGenerationError):
    """Raised when a provider explicitly rejects the submitted request content."""


@dataclass(frozen=True, slots=True)
class ProviderConfig:
    """Course-level provider configuration, as stored and as edited in /ai/."""

    kind: str
    endpoint: str
    model: str
    egress_class: EgressClass
    credential_env_var: str = ""
    api_version: str = ""

    @property
    def has_credential_reference(self) -> bool:
        """Report whether a credential is referenced (by env var name, never by value)."""
        return bool(self.credential_env_var)


@dataclass(frozen=True, slots=True)
class GenerationFile:
    """One opaque submission file for a provider to ingest in its native format."""

    filename: str
    media_type: str
    data_base64: str


@dataclass(frozen=True, slots=True)
class GenerationRequest:
    """One model call, already assembled and already checked against the ledger."""

    system_prompt: str
    user_prompt: str
    max_output_tokens: int = 2048
    temperature: float = 0.2
    files: tuple[GenerationFile, ...] = ()


@dataclass(frozen=True, slots=True)
class GenerationResult:
    """A model response plus the accounting the audit log needs."""

    text: str
    provider_kind: str
    model: str
    egress_class: EgressClass
    input_tokens: int | None = None
    output_tokens: int | None = None


@dataclass(frozen=True, slots=True)
class ModelChoice:
    """One model or deployment an endpoint reports it can serve."""

    id: str
    description: str = ""


@dataclass(frozen=True, slots=True)
class ModelCatalog:
    """What an endpoint answered when asked what it serves.

    Both fields are advisory: they populate a picker so staff choose from a list instead of
    transcribing a deployment name, and nothing here relaxes a check. An empty catalog means
    the endpoint would not say, not that no model exists.
    """

    models: tuple[ModelChoice, ...] = ()
    api_version: str = ""
    api_versions: tuple[str, ...] = ()
    note: str = ""


@runtime_checkable
class ModelProvider(Protocol):
    """The contract every backend implements."""

    @property
    def config(self) -> ProviderConfig:
        """Return the configuration this provider was constructed from."""
        ...

    def generate(self, request: GenerationRequest) -> GenerationResult:
        """Call the model and return its text plus accounting metadata."""
        ...

    def discover(self) -> ModelCatalog:
        """Ask the endpoint what it serves, using the credential already configured."""
        ...

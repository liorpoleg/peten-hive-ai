"""Provider construction is where the egress ceiling is actually enforced."""

from __future__ import annotations

import json

import httpx
import pytest

from hive_ai.egress import EgressCeilingExceededError, EgressClass, EgressConfigurationError
from hive_ai.providers import azure_foundry, openai_compatible, openai_responses
from hive_ai.providers.azure_foundry import PROBE_API_VERSION, parse_api_versions, preferred_api_version
from hive_ai.providers.base import (
    GenerationFile,
    GenerationRequest,
    ProviderConfig,
    ProviderConfigurationError,
    ProviderDiscoveryError,
    ProviderRejectedInputError,
)
from hive_ai.providers.registry import build_provider, discover_models


def _config(**overrides: object) -> ProviderConfig:
    base = {
        "kind": openai_compatible.KIND,
        "endpoint": "http://model:8080",
        "model": "big-open-model",
        "egress_class": EgressClass.IN_CLUSTER,
    }
    base.update(overrides)
    return ProviderConfig(**base)  # type: ignore[arg-type]


def test_in_cluster_provider_builds_under_default_ceiling() -> None:
    provider = build_provider(_config(), EgressClass.IN_CLUSTER)
    assert provider.config.model == "big-open-model"


def test_public_provider_is_refused_under_default_ceiling() -> None:
    config = _config(
        endpoint="https://api.openai.com",
        egress_class=EgressClass.PUBLIC_INTERNET,
        credential_env_var="HIVE_AI_PROVIDER_KEY",
    )
    with pytest.raises(EgressCeilingExceededError):
        build_provider(config, EgressClass.IN_CLUSTER)


def test_underdeclared_endpoint_cannot_slip_past_the_ceiling() -> None:
    """Validation runs before the ceiling check, so lying about the class does not help."""
    config = _config(endpoint="https://api.openai.com", egress_class=EgressClass.IN_CLUSTER)
    with pytest.raises(EgressConfigurationError):
        build_provider(config, EgressClass.IN_CLUSTER)


def test_azure_provider_builds_when_ceiling_permits() -> None:
    config = _config(
        kind=azure_foundry.KIND,
        endpoint="https://course.privatelink.openai.azure.com",
        model="gpt-deployment",
        egress_class=EgressClass.NETWORK_ATTACHED,
        credential_env_var="HIVE_AI_PROVIDER_KEY",
    )
    provider = build_provider(config, EgressClass.NETWORK_ATTACHED)
    assert provider.config.kind == azure_foundry.KIND


def test_azure_provider_requires_a_credential_reference() -> None:
    config = _config(
        kind=azure_foundry.KIND,
        endpoint="https://course.privatelink.openai.azure.com",
        model="gpt-deployment",
        egress_class=EgressClass.NETWORK_ATTACHED,
    )
    with pytest.raises(ProviderConfigurationError):
        build_provider(config, EgressClass.NETWORK_ATTACHED)


def test_responses_provider_builds_when_ceiling_permits() -> None:
    config = _config(
        kind=openai_responses.KIND,
        endpoint="https://api.openai.com",
        model="gpt-5",
        egress_class=EgressClass.PUBLIC_INTERNET,
        credential_env_var="HIVE_AI_PROVIDER_KEY",
    )
    provider = build_provider(config, EgressClass.PUBLIC_INTERNET)
    assert provider.config.kind == openai_responses.KIND


def test_unknown_provider_kind_is_refused() -> None:
    with pytest.raises(ProviderConfigurationError):
        build_provider(_config(kind="some-other-vendor"), EgressClass.IN_CLUSTER)


def test_empty_endpoint_is_refused() -> None:
    with pytest.raises(ProviderConfigurationError):
        build_provider(_config(endpoint=""), EgressClass.IN_CLUSTER)


# Discovery -------------------------------------------------------------------
#
# Staff should pick a model from a list rather than transcribe one, and should never have to
# know an Azure api-version by heart. Both come off the endpoint. What must not come off the
# endpoint is any relaxation of the egress rules, which is what most of these tests are about.


AZURE = {
    "kind": azure_foundry.KIND,
    "endpoint": "https://course.privatelink.openai.azure.com",
    "egress_class": EgressClass.NETWORK_ATTACHED,
    "credential_env_var": "HIVE_AI_PROVIDER_KEY",
}

_AZURE_REJECTION = json.dumps(
    {
        "error": {
            "code": "InvalidApiVersion",
            "message": (
                f"Unsupported api-version '{PROBE_API_VERSION}'. The supported versions are "
                "'2023-05-15, 2024-02-01, 2024-10-21, 2025-01-01-preview'."
            ),
        }
    }
)


@pytest.fixture
def credential(monkeypatch: pytest.MonkeyPatch) -> None:
    """Put a credential in the environment: discovery authenticates like any other call."""
    monkeypatch.setenv("HIVE_AI_PROVIDER_KEY", "not-a-real-key")


def _transport(handler: object) -> httpx.MockTransport:
    return httpx.MockTransport(handler)  # type: ignore[arg-type]


def test_an_openai_compatible_endpoint_lists_its_models() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/models"
        return httpx.Response(
            200,
            json={
                "object": "list",
                "data": [
                    {"id": "qwen2.5-coder-32b", "owned_by": "vllm"},
                    {"id": "llama-3.3-70b", "owned_by": "vllm"},
                    {"no_id_at_all": True},
                ],
            },
        )

    catalog = discover_models(_config(model=""), EgressClass.IN_CLUSTER, transport=_transport(handler))
    assert [choice.id for choice in catalog.models] == ["llama-3.3-70b", "qwen2.5-coder-32b"]
    # There is no api-version in this protocol, so none is invented for it.
    assert catalog.api_version == ""


@pytest.mark.usefixtures("credential")
def test_responses_provider_uses_the_responses_wire_shape() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/responses"
        assert request.headers["authorization"] == "Bearer not-a-real-key"
        payload = json.loads(request.content)
        assert payload == {
            "model": "gpt-5",
            "instructions": "Review safely",
            "input": "student work",
            "max_output_tokens": 2048,
        }
        return httpx.Response(
            200,
            json={
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": "VERDICT: SATISFIED\nClear work."}],
                    }
                ],
                "usage": {"input_tokens": 12, "output_tokens": 7},
            },
        )

    config = _config(
        kind=openai_responses.KIND,
        endpoint="https://api.openai.com",
        model="gpt-5",
        egress_class=EgressClass.PUBLIC_INTERNET,
        credential_env_var="HIVE_AI_PROVIDER_KEY",
    )
    provider = build_provider(config, EgressClass.PUBLIC_INTERNET, transport=_transport(handler))
    result = provider.generate(GenerationRequest(system_prompt="Review safely", user_prompt="student work"))

    assert result.text == "VERDICT: SATISFIED\nClear work."
    assert result.provider_kind == openai_responses.KIND
    assert result.input_tokens == 12
    assert result.output_tokens == 7


@pytest.mark.usefixtures("credential")
def test_responses_provider_sends_documents_and_images_as_native_inputs() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        assert payload["input"] == [
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": "review every attachment"},
                    {
                        "type": "input_file",
                        "filename": "submission.pdf",
                        "file_data": "data:application/pdf;base64,JVBERi0=",
                    },
                    {
                        "type": "input_image",
                        "image_url": "data:image/png;base64,iVBORw0KGgo=",
                    },
                ],
            },
        ]
        return httpx.Response(200, json={"output_text": "VERDICT: CONCERNS\nCheck the diagram."})

    config = _config(
        kind=openai_responses.KIND,
        endpoint="https://api.openai.com",
        model="gpt-5",
        egress_class=EgressClass.PUBLIC_INTERNET,
        credential_env_var="HIVE_AI_PROVIDER_KEY",
    )
    provider = build_provider(config, EgressClass.PUBLIC_INTERNET, transport=_transport(handler))
    provider.generate(
        GenerationRequest(
            system_prompt="Review safely",
            user_prompt="review every attachment",
            files=(
                GenerationFile("submission.pdf", "application/pdf", "JVBERi0="),
                GenerationFile("submission.png", "image/png", "iVBORw0KGgo="),
            ),
        ),
    )


def test_chat_provider_uses_multimodal_file_content_when_files_are_present() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        assert payload["messages"][1]["content"] == [
            {"type": "text", "text": "review the upload"},
            {
                "type": "file",
                "file": {
                    "filename": "submission.docx",
                    "file_data": (
                        "data:application/vnd.openxmlformats-officedocument.wordprocessingml.document;base64,UEsDBA=="
                    ),
                },
            },
        ]
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "VERDICT: SATISFIED\nLooks good."}}]},
        )

    provider = build_provider(_config(), EgressClass.IN_CLUSTER, transport=_transport(handler))
    provider.generate(
        GenerationRequest(
            system_prompt="Review safely",
            user_prompt="review the upload",
            files=(
                GenerationFile(
                    "submission.docx",
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    "UEsDBA==",
                ),
            ),
        ),
    )


def test_a_provider_input_rejection_is_distinct_from_discovery_or_configuration() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(415, json={"error": "unsupported file type"})

    provider = build_provider(_config(), EgressClass.IN_CLUSTER, transport=_transport(handler))
    with pytest.raises(ProviderRejectedInputError):
        provider.generate(
            GenerationRequest(
                system_prompt="Review safely",
                user_prompt="review the upload",
                files=(GenerationFile("submission.bin", "application/octet-stream", "AAEC"),),
            ),
        )


def test_discovery_needs_no_model_name_but_generation_still_does() -> None:
    """The one thing discovery relaxes, and the proof it is not relaxed anywhere else."""
    provider = build_provider(_config(model=""), EgressClass.IN_CLUSTER, require_model=False)
    with pytest.raises(ProviderConfigurationError):
        provider.generate(GenerationRequest(system_prompt="s", user_prompt="u"))

    with pytest.raises(ProviderConfigurationError):
        build_provider(_config(model=""), EgressClass.IN_CLUSTER)


def test_discovery_is_refused_above_the_ceiling() -> None:
    """Asking a forbidden endpoint what it serves is still reaching a forbidden endpoint.

    No student writing travels, but the connection does, and it carries the course's
    credential. If this were exempt, the ceiling would gate generation while a listing call
    walked straight past it.
    """
    config = _config(
        endpoint="https://api.openai.com",
        model="",
        egress_class=EgressClass.PUBLIC_INTERNET,
        credential_env_var="HIVE_AI_PROVIDER_KEY",
    )
    with pytest.raises(EgressCeilingExceededError):
        discover_models(config, EgressClass.NETWORK_ATTACHED)


def test_discovery_cannot_be_used_to_underdeclare_an_endpoint() -> None:
    config = _config(endpoint="https://api.openai.com", model="", egress_class=EgressClass.IN_CLUSTER)
    with pytest.raises(EgressConfigurationError):
        discover_models(config, EgressClass.PUBLIC_INTERNET)


def test_a_rejected_credential_is_explained_rather_than_shown_as_a_401() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "unauthorized"})

    with pytest.raises(ProviderDiscoveryError, match="rejected the credential"):
        discover_models(_config(model=""), EgressClass.IN_CLUSTER, transport=_transport(handler))


def test_an_unreachable_endpoint_names_itself() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        msg = "nodename nor servname provided"
        raise httpx.ConnectError(msg)

    with pytest.raises(ProviderDiscoveryError, match="Could not reach"):
        discover_models(_config(model=""), EgressClass.IN_CLUSTER, transport=_transport(handler))


def test_azure_versions_are_read_out_of_its_own_rejection() -> None:
    """Azure has no "list api versions" route; it only names them when refusing a bad one."""
    versions = parse_api_versions(_AZURE_REJECTION)
    assert versions == ("2023-05-15", "2024-02-01", "2024-10-21", "2025-01-01-preview")
    assert PROBE_API_VERSION not in versions


def test_the_newest_stable_version_beats_a_newer_preview() -> None:
    """A preview can be withdrawn under a running deployment, so it is the last resort."""
    assert preferred_api_version(("2024-02-01", "2024-10-21", "2025-01-01-preview")) == "2024-10-21"
    assert preferred_api_version(("2025-01-01-preview", "2025-04-01-preview")) == "2025-04-01-preview"
    assert preferred_api_version(()) == ""


@pytest.mark.usefixtures("credential")
def test_azure_detects_its_api_version_and_lists_its_deployments() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        version = request.url.params["api-version"]
        seen.append(f"{request.url.path}?{version}")
        if version == PROBE_API_VERSION:
            return httpx.Response(400, content=_AZURE_REJECTION, headers={"content-type": "application/json"})
        return httpx.Response(
            200,
            json={"data": [{"id": "hive-gpt4o", "model": "gpt-4o", "status": "succeeded"}]},
        )

    config = ProviderConfig(model="", api_version="", **AZURE)  # type: ignore[arg-type]
    catalog = discover_models(config, EgressClass.NETWORK_ATTACHED, transport=_transport(handler))

    assert catalog.api_version == "2024-10-21"
    assert [choice.id for choice in catalog.models] == ["hive-gpt4o"]
    # The deployment name is what the model field wants; the base model is only a description.
    assert catalog.models[0].description == "gpt-4o"
    assert seen == [
        f"/openai/deployments?{PROBE_API_VERSION}",
        "/openai/deployments?2024-10-21",
    ]


@pytest.mark.usefixtures("credential")
def test_an_api_version_staff_typed_is_kept_over_the_detected_one() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params["api-version"] == PROBE_API_VERSION:
            return httpx.Response(400, content=_AZURE_REJECTION, headers={"content-type": "application/json"})
        assert request.url.params["api-version"] == "2024-02-01"
        return httpx.Response(200, json={"data": []})

    config = ProviderConfig(model="", api_version="2024-02-01", **AZURE)  # type: ignore[arg-type]
    catalog = discover_models(config, EgressClass.NETWORK_ATTACHED, transport=_transport(handler))
    assert catalog.api_version == "2024-02-01"


@pytest.mark.usefixtures("credential")
def test_azure_falls_back_to_base_models_and_says_so() -> None:
    """Not every resource exposes the deployment route, and the difference matters.

    A base model name pasted into the model field fails at the first real call, so the
    fallback is labelled rather than passed off as a deployment list.
    """

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params["api-version"] == PROBE_API_VERSION:
            return httpx.Response(400, content=_AZURE_REJECTION, headers={"content-type": "application/json"})
        if request.url.path == "/openai/deployments":
            return httpx.Response(404, json={"error": "not found"})
        return httpx.Response(200, json={"data": [{"id": "gpt-4o", "lifecycle_status": "generally-available"}]})

    config = ProviderConfig(model="", api_version="", **AZURE)  # type: ignore[arg-type]
    catalog = discover_models(config, EgressClass.NETWORK_ATTACHED, transport=_transport(handler))
    assert [choice.id for choice in catalog.models] == ["gpt-4o"]
    assert "may differ" in catalog.note


@pytest.mark.usefixtures("credential")
def test_an_endpoint_that_will_not_name_its_versions_still_works() -> None:
    """Detection is a convenience. It degrades to the shipped default instead of blocking."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params["api-version"] == PROBE_API_VERSION:
            return httpx.Response(400, json={"error": "bad request"})
        assert request.url.params["api-version"] == azure_foundry.DEFAULT_API_VERSION
        return httpx.Response(200, json={"data": [{"id": "hive-gpt4o", "model": "gpt-4o"}]})

    config = ProviderConfig(model="", api_version="", **AZURE)  # type: ignore[arg-type]
    catalog = discover_models(config, EgressClass.NETWORK_ATTACHED, transport=_transport(handler))
    assert catalog.api_version == azure_foundry.DEFAULT_API_VERSION
    assert catalog.api_versions == ()

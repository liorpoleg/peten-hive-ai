"""The client that asks the Hive AI sidecar for one metered check.

Deliberately the least capable component in the system. It cannot choose a model, cannot see a
credential, cannot decide whether a check is affordable, and cannot decide what response type a
verdict deserves. All of that lives in the sidecar, because the sidecar is inside the trust
boundary and this code runs in an autocheck container built from a course's own Dockerfile.

What it does own is failing usefully. A course that turns AI checks on must not start failing
hanichim because a sidecar restarted, so every error here surfaces as a refusal the caller
reports, never as a verdict.
"""

from __future__ import annotations

import logging
import ssl
from dataclasses import dataclass
from enum import StrEnum

import httpx
from autocheck.output import ResponseType

logger = logging.getLogger(__name__)

CHECK_PATH = "/ai/internal/check"


class TraditionalAutocheck(StrEnum):
    """What the exercise's deterministic tests did, as the sidecar's quota gate reads it."""

    ABSENT = "absent"
    PASSED = "passed"
    FAILED = "failed"


class AICheckUnavailableError(RuntimeError):
    """Raised when the sidecar could not be reached or would not answer.

    Distinct from a refusal: a refusal is the system working correctly and saying no, while this
    is the system being unreachable. Callers treat both as "no AI check happened", but only this
    one is worth an operator's attention.
    """


@dataclass(frozen=True, slots=True)
class AICheckRefused:
    """The sidecar declined to run a check, and said why."""

    reason: str


@dataclass(frozen=True, slots=True)
class AICheckResult:
    """A completed AI check.

    ``response_type`` is what the *sidecar* decided this verdict should post, under the course's
    pass-signal setting. It is re-clamped on this side before it reaches the aggregation, so a
    sidecar that answered with something outside the ceiling still cannot post it.
    """

    outcome: str
    content: str
    response_type: ResponseType
    remaining: int
    model: str
    autocheck_title: str = "AI review"
    rubric_values: tuple[AICheckRubricValue, ...] = ()


@dataclass(frozen=True, slots=True)
class AICheckRubricField:
    """One staff-only Hive field and the guidance needed to evaluate it."""

    field_id: int
    name: str
    description: str
    field_type: str
    lower_limit: int | None = None
    upper_limit: int | None = None
    choices: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class AICheckRubricValue:
    """One raw field value validated by the sidecar."""

    field_id: int
    content: str


@dataclass(frozen=True, slots=True)
class AICheckFile:
    """One submission attachment, still encoded exactly as Hive supplied it."""

    filename: str
    media_type: str
    data_base64: str


class AICheckClient:
    """Ask the sidecar for a check over one submission."""

    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        timeout_seconds: float = 300.0,
        verify: bool | str | ssl.SSLContext = True,
    ) -> None:
        """Bind a client to one sidecar.

        ``verify`` accepts a CA bundle path or SSL context as well as a boolean, because Hive's
        nginx commonly carries a privately signed certificate. Hive injects private trust material
        at runtime; passing False remains a real downgrade because student writing crosses this
        connection.
        """
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout_seconds,
            verify=verify,
            headers={"Authorization": f"Bearer {token}"},
        )

    def close(self) -> None:
        """Release the underlying connection pool."""
        self._client.close()

    def check(  # noqa: PLR0913 - the wire's required fields are clearer as named arguments
        self,
        assignment_id: int,
        attempt_key: str,
        submission: str,
        *,
        response_id: int | None = None,
        autocheck_run_id: int | None = None,
        traditional_autocheck: TraditionalAutocheck = TraditionalAutocheck.ABSENT,
        extra_context: dict[str, str] | None = None,
        files: tuple[AICheckFile, ...] = (),
        rubric_fields: tuple[AICheckRubricField, ...] = (),
    ) -> AICheckResult | AICheckRefused:
        """Request one metered check, or report why there was not one.

        ``attempt_key`` must be stable for one review of one submission and different for the
        next: it is the idempotency key the sidecar spends against, so a retried container pays
        once while a genuine second review pays again.
        """
        payload = {
            "assignment_id": assignment_id,
            "attempt_key": attempt_key,
            "submission": submission,
            "response_id": response_id,
            "autocheck_run_id": autocheck_run_id,
            "traditional_autocheck": traditional_autocheck.value,
            "extra_context": extra_context or {},
            "files": [
                {
                    "filename": file.filename,
                    "media_type": file.media_type,
                    "data_base64": file.data_base64,
                }
                for file in files
            ],
            "rubric_fields": [
                {
                    "id": field.field_id,
                    "name": field.name,
                    "description": field.description,
                    "type": field.field_type,
                    "lower_limit": field.lower_limit,
                    "upper_limit": field.upper_limit,
                    "choices": list(field.choices),
                }
                for field in rubric_fields
            ],
        }
        try:
            response = self._client.post(CHECK_PATH, json=payload)
            response.raise_for_status()
            body = response.json()
        except httpx.HTTPError as error:
            message = f"The Hive AI sidecar did not answer: {error}"
            raise AICheckUnavailableError(message) from error
        except ValueError as error:
            message = f"The Hive AI sidecar answered with something that is not JSON: {error}"
            raise AICheckUnavailableError(message) from error

        if not body.get("allowed"):
            reason = str(body.get("reason", "unknown"))
            logger.info(f"The Hive AI sidecar refused this check: {reason}")
            return AICheckRefused(reason=reason)

        try:
            rubric_values = tuple(
                AICheckRubricValue(
                    field_id=int(value["field_id"]),
                    content=str(value["content"]),
                )
                for value in body.get("rubric_values", [])
            )
        except (KeyError, TypeError, ValueError) as error:
            message = "The Hive AI sidecar answered with malformed rubric values"
            raise AICheckUnavailableError(message) from error
        expected_rubric_ids = {field.field_id for field in rubric_fields}
        returned_rubric_ids = {value.field_id for value in rubric_values}
        if returned_rubric_ids != expected_rubric_ids or len(returned_rubric_ids) != len(rubric_values):
            message = "The Hive AI sidecar answered with incomplete rubric values"
            raise AICheckUnavailableError(message)

        return AICheckResult(
            outcome=str(body.get("outcome", "concerns")),
            content=str(body.get("content", "")),
            response_type=_response_type_of(body.get("response_type")),
            remaining=int(body.get("remaining", 0)),
            model=str(body.get("model", "")),
            autocheck_title=str(body.get("autocheck_title") or "AI review"),
            rubric_values=rubric_values,
        )


def _response_type_of(value: object) -> ResponseType:
    """Read the sidecar's response type, defaulting to the status-neutral one.

    An unrecognised value means the two sides disagree about the wire contract. Reading it as
    Comment keeps a disagreement from moving a hanich's status, which is the failure mode that
    would matter.
    """
    try:
        return ResponseType(str(value))
    except ValueError:
        logger.warning(f"The Hive AI sidecar asked for an unknown response type {value!r}; using Comment")
        return ResponseType.Comment

"""Authenticated, structurally read-only Hive API client."""

from __future__ import annotations

import threading
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, Self, TypeVar

import httpx

from hive_mcp.generated.api_contract import OPERATIONS, Operation
from hive_mcp.identity import HANICH_CLEARANCE
from hive_mcp.scrub import given_name_of, scrub, staff_name_variants

JsonObject = dict[str, Any]
JsonPayload = JsonObject | list[JsonObject]
QueryValue = str | int | float | bool | None

T = TypeVar("T")
R = TypeVar("R")

#: A Hive deployment answers each detail route in tens of milliseconds locally but far slower over a
#: real network, and one report needs one call per assignment. Fetching a few at a time keeps a
#: report interactive without behaving like a scraper against a shared instance.
DEFAULT_FETCH_WORKERS = 8
MAX_FETCH_WORKERS = 16

#: Student files are source code, not archives of arbitrary size. Anything larger is a packaging
#: mistake rather than something a reviewer wants pasted into a report.
MAX_FILE_BYTES = 1_000_000

# Production Hive prefixes some Segel display names with a role, for example ``המפקד בועז``.
# These are presentation titles, not given names. Keep the list deliberately narrow so an
# arbitrary multi-token name can never cause a surname to be exposed as a given name.
STAFF_TITLE_PREFIXES = frozenset(
    {"המפקד", "המפקדת", 'הסמק"ס', 'המק"ס', "השייח'"}  # noqa: RUF001 - intentional Hebrew titles
)

# Demo/admin accounts can have permission words in the surname position. Adding one of these to
# the free-text scrub lexicon would corrupt ordinary output such as ``Clearance: Admin``.
NON_IDENTIFYING_STAFF_TOKENS = frozenset({"hanich", "checker", "segel", "admin", "clearance"})

USER_FIELDS = frozenset(
    {
        "id",
        "number",
        "clearance",
        "program",
        "mentor",
        "mentees",
        "classes",
        "current_assignment",
        "current_assignment_options",
        "checkers_brief",
        # Injected by the client for staff only; never present on an incoming hanich record.
        "given_name",
    }
)


@dataclass(frozen=True, slots=True)
class FetchedFile:
    """One file retrieved from Hive, still undecoded."""

    content: bytes
    content_type: str
    truncated: bool = False


class HiveApiError(RuntimeError):
    """Raised when Hive returns an unexpected response."""


class ReadOnlyViolationError(HiveApiError):
    """Raised when code attempts an operation other than an approved GET."""


class ContractViolationError(HiveApiError):
    """Raised when code attempts a request outside the generated contract."""


@dataclass(frozen=True, slots=True)
class HiveConnection:
    """Connection details for one Hive instance."""

    base_url: str
    username: str
    password: str
    verify_tls: bool = True
    timeout_seconds: float = 30.0


class HiveApiClient:
    """JWT client that permits only generated GET operations after authentication."""

    _LOGIN_OPERATION = "token_create"
    _REFRESH_OPERATION = "token_refresh_create"

    def __init__(
        self,
        connection: HiveConnection,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        """Create a lazy-authenticating client; no request is made until first use."""
        self._username = connection.username
        self._password = connection.password
        self._access_token: str | None = None
        self._refresh_token: str | None = None
        self._staff_name_replacements: dict[str, str] = {}
        #: Reports fan out across threads, and every one of them can meet a 401 at the same moment.
        #: Without this, several would race to re-authenticate and overwrite each other's tokens.
        self._auth_lock = threading.Lock()
        self._client = httpx.Client(
            base_url=f"{connection.base_url.rstrip('/')}/",
            verify=connection.verify_tls,
            timeout=connection.timeout_seconds,
            transport=transport,
            limits=httpx.Limits(max_connections=MAX_FETCH_WORKERS * 2),
        )

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self._client.close()

    def __enter__(self) -> Self:
        """Enter a context-managed client lifetime."""
        return self

    def __exit__(self, *_args: object) -> None:
        """Close the client when leaving a context-managed lifetime."""
        self.close()

    @staticmethod
    def _operation(operation_id: str) -> Operation:
        operation = OPERATIONS.get(operation_id)
        if operation is None:
            msg = f"Operation {operation_id!r} is not present in the generated Hive contract"
            raise ContractViolationError(msg)
        return operation

    @classmethod
    def _format_path(cls, operation_id: str, path_parameters: Mapping[str, object] | None = None) -> str:
        operation = cls._operation(operation_id)
        path = str(operation["path"])
        try:
            return path.format(**(path_parameters or {}))
        except KeyError as error:
            msg = f"Missing path parameter {error.args[0]!r} for {operation_id}"
            raise ContractViolationError(msg) from error

    @classmethod
    def _validate_query(cls, operation_id: str, query: Mapping[str, QueryValue] | None) -> None:
        if not query:
            return
        operation = cls._operation(operation_id)
        allowed = set(operation["query_parameters"])
        unexpected = sorted(set(query) - allowed)
        if unexpected:
            msg = f"Unsupported query parameters for {operation_id}: {', '.join(unexpected)}"
            raise ContractViolationError(msg)

    def _authenticate(self) -> None:
        operation = self._operation(self._LOGIN_OPERATION)
        response = self._client.request(
            str(operation["method"]),
            str(operation["path"]),
            json={"username": self._username, "password": self._password},
        )
        self._raise_for_status(response, self._LOGIN_OPERATION)
        payload = response.json()
        self._access_token = str(payload["access"])
        self._refresh_token = str(payload["refresh"])

    def _refresh(self) -> bool:
        if self._refresh_token is None:
            return False
        operation = self._operation(self._REFRESH_OPERATION)
        response = self._client.request(
            str(operation["method"]),
            str(operation["path"]),
            json={"refresh": self._refresh_token},
        )
        if response.status_code != httpx.codes.OK:
            return False
        payload = response.json()
        self._access_token = str(payload["access"])
        if "refresh" in payload:
            self._refresh_token = str(payload["refresh"])
        return True

    @staticmethod
    def _raise_for_status(response: httpx.Response, operation_id: str) -> None:
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            msg = f"Hive operation {operation_id} failed with HTTP {response.status_code}"
            raise HiveApiError(msg) from error

    def scrub_text(self, value: str) -> str:
        """Scrub free text using staff identities observed before roster filtering."""
        return scrub(value, self._staff_name_replacements)

    @staticmethod
    def _staff_identity(display_name: str, user_id: int) -> tuple[str, dict[str, str]]:
        """Derive a safe given-name label and surname lexicon from Hive presentation data."""
        parts = display_name.split()
        if parts and parts[0] in STAFF_TITLE_PREFIXES:
            parts = parts[1:]
        normalized = " ".join(parts)
        given = given_name_of(normalized)
        label = f"{given} (staff {user_id})" if given else f"staff {user_id}"
        replacements = staff_name_variants(normalized, label)
        replacements = {
            name: replacement
            for name, replacement in replacements.items()
            if name.casefold() != given.casefold() and name.casefold() not in NON_IDENTIFYING_STAFF_TOKENS
        }
        return given, replacements

    def _filter_management_users(self, payload: JsonPayload) -> JsonPayload:
        """Apply the strict user allowlist before any service can see personal fields."""
        def filtered(user: JsonObject) -> JsonObject:
            user_id = user.get("id")
            clearance = user.get("clearance")
            display_name = user.get("display_name")
            kept = {key: value for key, value in user.items() if key in USER_FIELDS}
            is_staff = isinstance(clearance, int) and clearance != HANICH_CLEARANCE
            # user_id is narrowed here rather than folded into is_staff: a bool variable does not
            # carry the isinstance narrowing to the call below, so mypy cannot see it is an int.
            if is_staff and isinstance(user_id, int) and isinstance(display_name, str):
                # Staff keep their given name; the surname is recorded only so the scrubber can
                # remove it from free text further downstream.
                given, replacements = self._staff_identity(display_name, user_id)
                self._staff_name_replacements.update(replacements)
                if given:
                    kept["given_name"] = given
            return kept

        if isinstance(payload, list):
            return [filtered(item) for item in payload]
        results = payload.get("results")
        if isinstance(results, list):
            return {**payload, "results": [filtered(item) for item in results if isinstance(item, dict)]}
        return filtered(payload)

    def _renew(self, stale_token: str | None) -> None:
        """Refresh or re-authenticate once, even when several threads notice the 401 together."""
        with self._auth_lock:
            if self._access_token != stale_token:
                return  # Another thread already renewed it; reuse what it obtained.
            if not self._refresh():
                self._authenticate()

    def _request(
        self,
        operation_id: str,
        path_parameters: Mapping[str, object] | None,
        query: Mapping[str, QueryValue] | None,
    ) -> httpx.Response:
        """Send one contracted GET, renewing the JWT at most once on expiry."""
        operation = self._operation(operation_id)
        if operation["method"] != "GET":
            msg = f"HiveMCP forbids non-GET operation {operation_id}"
            raise ReadOnlyViolationError(msg)
        self._validate_query(operation_id, query)
        path = self._format_path(operation_id, path_parameters)
        if self._access_token is None:
            with self._auth_lock:
                if self._access_token is None:
                    self._authenticate()

        token = self._access_token
        response = self._client.get(path, params=query, headers={"Authorization": f"Bearer {token}"})
        if response.status_code == httpx.codes.UNAUTHORIZED:
            self._renew(token)
            response = self._client.get(
                path, params=query, headers={"Authorization": f"Bearer {self._access_token}"}
            )
        return response

    def get_json(
        self,
        operation_id: str,
        *,
        path_parameters: Mapping[str, object] | None = None,
        query: Mapping[str, QueryValue] | None = None,
    ) -> JsonPayload:
        """Call one generated GET operation, refreshing the JWT once on expiry."""
        response = self._request(operation_id, path_parameters, query)
        self._raise_for_status(response, operation_id)
        payload: JsonPayload = response.json()
        if not isinstance(payload, (dict, list)):
            msg = f"Hive operation {operation_id} returned non-object JSON"
            raise HiveApiError(msg)
        if operation_id in {"management_users_list", "management_users_retrieve"}:
            return self._filter_management_users(payload)
        return payload

    def get_collection(
        self,
        operation_id: str,
        *,
        query: Mapping[str, QueryValue] | None = None,
        page_size: int = 200,
    ) -> list[JsonObject]:
        """Normalize Hive's mixed paginated and unpaginated collection contracts."""
        initial_query = dict(query or {})
        payload = self.get_json(operation_id, query=initial_query)
        if isinstance(payload, list):
            return payload
        results = payload.get("results")
        if not isinstance(results, list):
            msg = f"Hive operation {operation_id} did not return a collection"
            raise HiveApiError(msg)
        collected = list(results)
        total = int(payload.get("count", len(collected)))
        allowed_query = set(self._operation(operation_id)["query_parameters"])
        if total > len(collected) and {"limit", "offset"}.issubset(allowed_query):
            while len(collected) < total:
                page_query = {**initial_query, "limit": page_size, "offset": len(collected)}
                page = self.get_json(operation_id, query=page_query)
                if not isinstance(page, dict) or not isinstance(page.get("results"), list):
                    msg = f"Hive operation {operation_id} changed pagination shape"
                    raise HiveApiError(msg)
                page_results = page["results"]
                if not page_results:
                    break
                collected.extend(page_results)
        return collected

    def get_file(
        self,
        operation_id: str,
        *,
        path_parameters: Mapping[str, object] | None = None,
    ) -> FetchedFile | None:
        """Fetch one stored file, or None when Hive no longer holds it.

        A missing file is ordinary rather than exceptional: Hive keeps database rows describing a
        submission long after the media behind them has been pruned or restored without its media
        volume, so a 404 here means "not retained", not "something went wrong".
        """
        response = self._request(operation_id, path_parameters, None)
        if response.status_code == httpx.codes.NOT_FOUND:
            return None
        self._raise_for_status(response, operation_id)
        content = response.content
        truncated = len(content) > MAX_FILE_BYTES
        return FetchedFile(
            content=content[:MAX_FILE_BYTES],
            # Hive declares octet-stream in its schema but answers text/plain for source files, so
            # trust the response over the specification.
            content_type=response.headers.get("content-type", "application/octet-stream").split(";")[0].strip(),
            truncated=truncated,
        )

    def fetch_many(
        self,
        items: Sequence[T],
        fetch: Callable[[T], R],
        *,
        workers: int = DEFAULT_FETCH_WORKERS,
    ) -> list[R]:
        """Apply one read to many items concurrently, preserving input order."""
        if not items:
            return []
        if len(items) == 1:
            return [fetch(items[0])]
        with ThreadPoolExecutor(max_workers=min(workers, MAX_FETCH_WORKERS)) as pool:
            return list(pool.map(fetch, items))

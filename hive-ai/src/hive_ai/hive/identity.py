"""Who is acting.

nginx already gates /ai/ on Clearance.Segel via auth_request, but that check returns an empty
200 and tells the sidecar nothing about who passed it. The audit log needs a name, so the
sidecar re-resolves identity itself by asking core, using the same session cookie the browser
already sent. Identity therefore comes from Hive, never from a header the caller controls.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import httpx

# Clearance is a ladder of integers, not a role set. There is no 4.
CLEARANCE_HANICH = 1
CLEARANCE_CHECKER = 2
CLEARANCE_SEGEL = 3
CLEARANCE_ADMIN = 5


class IdentityError(RuntimeError):
    """Raised when the acting user cannot be established."""


@dataclass(frozen=True, slots=True)
class ActingUser:
    """The staff member whose session is driving this request."""

    username: str
    clearance: int
    id: int = 0

    @property
    def is_checker(self) -> bool:
        """Report whether this user may respond to exercise help threads."""
        return self.clearance >= CLEARANCE_CHECKER

    @property
    def is_segel(self) -> bool:
        """Report whether this user meets the staff clearance bar."""
        return self.clearance >= CLEARANCE_SEGEL


class IdentityResolver:
    """Resolve a Hive bearer token to a user, with a short cache."""

    def __init__(
        self,
        core_base_url: str,
        *,
        cache_seconds: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        """Build a resolver against one core instance."""
        self._client = httpx.Client(base_url=core_base_url.rstrip("/"), timeout=10.0, transport=transport)
        self._cache_seconds = cache_seconds
        self._cache: dict[str, tuple[float, ActingUser]] = {}

    def resolve(self, token: str) -> ActingUser:
        """Return the user behind a token, asking core when the cache is cold."""
        if not token:
            msg = "No Hive session token was presented"
            raise IdentityError(msg)
        cached = self._cache.get(token)
        now = time.monotonic()
        if cached is not None and now - cached[0] < self._cache_seconds:
            return cached[1]

        try:
            response = self._client.get(
                "/management/users/me/",
                headers={"Authorization": f"Bearer {token}"},
            )
        except httpx.HTTPError as error:
            msg = f"Could not reach Hive core to establish identity: {error}"
            raise IdentityError(msg) from error
        if response.status_code != httpx.codes.OK:
            msg = f"Hive core rejected the session token with HTTP {response.status_code}"
            raise IdentityError(msg)

        payload = response.json()
        user = ActingUser(
            username=str(payload.get("username", "")),
            clearance=int(payload.get("clearance", 0)),
            id=int(payload.get("id", 0)),
        )
        if not user.username or user.id <= 0:
            msg = "Hive core returned an incomplete user identity"
            raise IdentityError(msg)
        self._cache[token] = (now, user)
        return user

    def close(self) -> None:
        """Close the underlying connection pool."""
        self._client.close()

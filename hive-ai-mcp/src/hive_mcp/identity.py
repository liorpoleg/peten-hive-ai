"""Privacy-safe representations of Hive accounts."""

from __future__ import annotations

from dataclasses import dataclass

HANICH_CLEARANCE = 1


@dataclass(frozen=True, slots=True)
class Identity:
    """One person, as this system is allowed to know them.

    A hanich is only ever an id. Staff additionally carry a *given name*, because answering
    "who mentors this hanich" with "staff 12" forces the reader to resolve every id by hand in
    Hive's UI, which defeats the purpose of the mentorship tools. Surnames are never carried.
    """

    id: int
    clearance: int
    given_name: str | None = None
    number: int | None = None

    @property
    def is_hanich(self) -> bool:
        """Whether this account is a student rather than a staff member."""
        return self.clearance == HANICH_CLEARANCE

    @property
    def label(self) -> str:
        """Return the only human-readable account label exposed to clients."""
        if self.is_hanich:
            return f"hanich #{self.number}" if self.number is not None else "hanich #unknown"
        return f"{self.given_name} (staff {self.id})" if self.given_name else f"staff {self.id}"

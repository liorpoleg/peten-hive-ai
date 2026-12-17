"""Name-free mentorship summaries."""

from __future__ import annotations

from collections.abc import Mapping

import pytest

from hive_mcp.client import JsonObject, JsonPayload
from hive_mcp.staff import AccountNotFoundError, HiveStaffService, build_roster


class FakeClient:
    """A three-person roster: one segel and two of their hanichim."""

    def get_collection(
        self,
        operation_id: str,
        *,
        query: Mapping[str, object] | None = None,
        page_size: int = 200,
    ) -> list[JsonObject]:
        """Return the canned roster, whatever is asked for."""
        del operation_id, query, page_size
        return [
            {"id": 1, "clearance": 3, "given_name": "Tamar"},
            {"id": 10, "number": 6, "clearance": 1, "mentor": 1},
            {"id": 11, "number": 7, "clearance": 1, "mentor": 1},
        ]

    def get_json(
        self,
        operation_id: str,
        *,
        path_parameters: Mapping[str, object] | None = None,
        query: Mapping[str, object] | None = None,
    ) -> JsonPayload:
        """Return nothing; the staff service reads only the roster collection."""
        del operation_id, path_parameters, query
        return {}


def test_mentor_and_mentees_are_referred_to_by_number() -> None:
    """Hanichim use course numbers; the segel carries a given name so the answer is usable."""
    service = HiveStaffService(FakeClient())
    assert "Tamar (staff 1)" in service.find_mentor(6)
    assert "| 6 |" in service.list_mentees(1)


def test_roster_has_no_name_bearing_fields() -> None:
    """A username arriving from Hive must not survive onto the roster entry."""
    person = build_roster([{"id": 10, "number": 6, "clearance": 1, "username": "Dani"}]).people[0]
    assert person.label == "hanich #6"
    assert not hasattr(person, "username")


def test_listing_mentees_of_a_hanich_is_refused_rather_than_answered_emptily() -> None:
    """Staff-only listing rejects a Hanich's internal account id rather than returning "none"."""
    with pytest.raises(AccountNotFoundError, match="not a staff member"):
        HiveStaffService(FakeClient()).list_mentees(10)

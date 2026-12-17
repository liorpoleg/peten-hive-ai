"""Identity privacy invariants."""

from __future__ import annotations

from hive_mcp.identity import Identity


def test_a_hanich_is_only_ever_a_number() -> None:
    """Students are identified by their course number, never by name or internal id."""
    assert Identity(7, 1, number=6).label == "hanich #6"
    assert Identity(7, 1, given_name="Dani", number=6).label == "hanich #6", "a hanich name must never render"


def test_staff_render_with_their_given_name_when_one_is_known() -> None:
    """Mentorship answers are unusable without it, so staff given names are exposed on purpose."""
    assert Identity(12, 2, given_name="Tamar").label == "Tamar (staff 12)"
    assert Identity(12, 2).label == "staff 12"


def test_identity_carries_no_name_bearing_attribute_beyond_the_given_name() -> None:
    """No surname, username or display name may be reachable from an Identity."""
    identity = Identity(7, 1)
    for attribute in ("name", "username", "display_name", "last_name", "surname", "email"):
        assert not hasattr(identity, attribute)

"""Scrubber behaviour, including a regression case for each way it has leaked.

Every `test_leaks_*` case below failed before the corresponding fix. They are written as
input/output pairs rather than as booleans so a future change that quietly widens or narrows
the pattern shows up as a readable diff.
"""

from __future__ import annotations

import pytest

from hive_mcp.scrub import given_name_of, scrub, staff_name_variants

STAFF = {"Dani Cohen": "staff 12"}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # Underscores and digits separate a name; submitted work is where hanichim put theirs.
        ("Cohen_Dani Cohen/main.c", "Cohen_staff 12/main.c"),
        ("dir/Dani Cohen.c", "dir/staff 12.c"),
    ],
    ids=["leaks_underscore_prefixed_name", "leaks_suffixed_name"],
)
def test_names_are_redacted_across_boundaries_that_used_to_hide_them(text: str, expected: str) -> None:
    """Each of these returned the input unchanged before the boundary fixes."""
    assert scrub(text, STAFF) == expected


@pytest.mark.parametrize(
    "text",
    ["Danielle went to Adamson", "int bar = 5; char buf[10];", "the pointer arithmetic in the loop is wrong"],
    ids=["longer_name_not_truncated", "ordinary_identifier", "ordinary_prose"],
)
def test_ordinary_text_survives_untouched(text: str) -> None:
    """Without a matching staff name, nothing in ordinary text is touched."""
    assert scrub(text) == text
    assert scrub(text, STAFF) == text


def test_hanich_names_are_not_caught_generically() -> None:
    """The scrubber only removes names it can know about -- the staff lexicon.

    It does not maintain a wordlist of common given names to catch hanich names it never
    received. Segel and students are trusted not to write a hanich's name into a field a checker
    can see; see the module docstring for the trade-off.
    """
    assert scrub("Dani is improving, but Noam still helps him too much") == (
        "Dani is improving, but Noam still helps him too much"
    )


def test_staff_are_replaced_by_their_id_label_rather_than_a_placeholder() -> None:
    """Staff come from the lexicon, so the text can keep saying *which* staff member it meant."""
    assert scrub("Reviewed by Dani Cohen", STAFF) == "Reviewed by staff 12"


def test_a_staff_given_name_is_deliberately_left_alone() -> None:
    """Segel given names are exposed on purpose: "staff 2" cannot answer a mentorship question."""
    lexicon = staff_name_variants("Yevgeny Katzenelson", "Yevgeny (staff 2)")
    assert scrub("ask Yevgeny about it", lexicon) == "ask Yevgeny about it"


def test_a_staff_surname_is_still_replaced() -> None:
    """Exposing given names must not drift into exposing full names."""
    lexicon = staff_name_variants("Yevgeny Katzenelson", "Yevgeny (staff 2)")
    assert scrub("Katzenelson marked it", lexicon) == "Yevgeny (staff 2) marked it"
    assert scrub("Yevgeny Katzenelson marked it", lexicon) == "Yevgeny (staff 2) marked it"


def test_given_name_of_takes_only_the_first_token() -> None:
    """Surnames must never be derived as "the given name" by accident."""
    assert given_name_of("Yevgeny Katzenelson") == "Yevgeny"
    assert given_name_of("  Tamar   Shani ") == "Tamar"
    assert given_name_of("") == ""


def test_staff_variants_respect_the_length_floor() -> None:
    """A two-letter surname fragment would match far too much ordinary text."""
    assert "Li" not in staff_name_variants("Wu Li", "Wu (staff 3)")

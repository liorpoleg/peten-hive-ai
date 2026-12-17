"""Last-chance outbound PII scrubbing for every MCP response.

This is the final egress filter, not the primary control. The structural guarantee is the
field allowlist in `client.py`: at Checker clearance Hive does not send hanich names at all,
and the allowlist drops any name-bearing field a future Hive version might add. This module
covers the one channel the allowlist cannot reach -- free text that humans typed, and file
names that hanichim chose -- but only for names it can actually know about: the staff lexicon
of exact ``display_name``s that Hive does still send at clearance 2. A match is replaced with
that person's ``staff N`` label, so the sentence stays readable.

This module does not attempt to catch hanich names generically. An earlier version also matched
a bundled wordlist of common Hebrew and transliterated given names -- roster-independent, so it
also caught hanich names never received -- but it over-redacted ordinary prose into rows of
``[name]`` in exchange for that guarantee. Segel and students are trusted not to write hanich
names into fields a checker can see, so that trade-off was removed; the wordlist and its match
logic no longer exist here.

Word boundaries deliberately treat digits and underscores as separators rather than as name
characters, because submitted work is where hanichim put their own names: ``Cohen_Dani/main.c``
and ``ex1_dani.py`` both redact when "Dani" happens to also be a staff given name. Only letters
block a match, so a longer name containing a shorter one is left intact rather than mangled.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

#: Shorter entries collide with ordinary vocabulary far too often to be worth matching.
MIN_NAME_LENGTH = 3

#: Only letters continue a name. Digits and "_" separate one, so `ex1_dani.py` redacts.
_NAME_CHARACTER = r"[^\W\d_]"


def given_name_of(display_name: str) -> str:
    """Return the first token of a staff display name -- the part staff are allowed to see.

    Mapping hanichim to their segel is core MCP functionality, and "staff 12" is not a usable
    answer to "who mentors this hanich": the reader would have to resolve every id by hand in
    Hive's UI. Given names are therefore deliberately exposed for staff. Surnames are not, which
    keeps the output far short of a directory while still being answerable.
    """
    parts = display_name.split()
    return parts[0] if parts else ""


def staff_name_variants(display_name: str, label: str) -> dict[str, str]:
    """Map a staff member's full name and *surnames* to their label, leaving the given name alone.

    The given name is intentionally absent from this mapping so it survives to the reader. Every
    other part of the name is replaced, so "ask Yevgeny" reads naturally while "Katzenelson" and
    the full "Yevgeny Katzenelson" both collapse to the same labelled form.
    """
    full = " ".join(display_name.split())
    parts = full.split()
    variants = {full: label} if len(full) >= MIN_NAME_LENGTH else {}
    variants.update({part: label for part in parts[1:] if len(part) >= MIN_NAME_LENGTH})
    return variants


def scrub(value: str, staff_names: Mapping[str, str] | None = None) -> str:
    """Replace known staff names without changing surrounding structure.

    Only names present in `staff_names` -- the lexicon built from `display_name`s Hive sends at
    clearance 2 -- are removed. This module does not catch hanich names generically; see the
    module docstring.
    """
    cleaned = value
    for name, label in sorted((staff_names or {}).items(), key=lambda item: len(item[0]), reverse=True):
        if name.strip():
            cleaned = re.sub(
                rf"(?<!{_NAME_CHARACTER}){re.escape(name)}(?!{_NAME_CHARACTER})",
                label,
                cleaned,
                flags=re.IGNORECASE,
            )
    return cleaned


__all__ = [
    "MIN_NAME_LENGTH",
    "given_name_of",
    "scrub",
    "staff_name_variants",
]

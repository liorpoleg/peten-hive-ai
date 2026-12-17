"""The vendored scrubber must stay identical to its twin in the other repository.

Both repositories need the same redaction, and both must install offline, which rules out a git
dependency or a private index. The copy is therefore deliberate, and this pin is what stops the
two drifting: changing one without carrying the change across fails the build in *both* suites.

Hashes are taken over newline-normalised text so a CRLF checkout on Windows does not fail
spuriously. To re-pin after an intentional change, run the sync command in `test_guide.md` and
update the digests here and in the other repository.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from hive_mcp import scrub as _scrub_module

PACKAGE_ROOT = Path(_scrub_module.__file__).parent

VENDORED_DIGESTS = {
    "scrub.py": "635fcde892e025e6889ded6a7289fa4564cac20a274882698a52c6ce20079123",
}


@pytest.mark.parametrize(("filename", "expected"), sorted(VENDORED_DIGESTS.items()))
def test_the_vendored_scrubber_has_not_drifted(filename: str, expected: str) -> None:
    """A privacy filter that differs between the two egress paths is worse than none."""
    text = (PACKAGE_ROOT / filename).read_text(encoding="utf-8").replace("\r\n", "\n")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    assert digest == expected, (
        f"{filename} no longer matches the pinned copy. If the change is intentional, copy it to "
        f"the other repository and update VENDORED_DIGESTS in both test suites."
    )

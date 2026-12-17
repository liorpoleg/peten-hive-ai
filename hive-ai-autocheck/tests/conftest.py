"""Test configuration.

``autocheck.settings`` builds a pydantic ``Settings`` at import time and several of its fields are
required, so the environment has to be populated before anything under test is imported. Setting
it here rather than in a committed .env keeps a developer's real gitlab token out of the way.

Note what is *not* set: ``HIVE_AI_URL`` and ``HIVE_AI_TOKEN``. This suite never reaches a sidecar,
and leaving them unset is also the assertion that an unconfigured image is the default.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("SEGEL_GITLAB_HOST", "https://gitlab.invalid")
os.environ.setdefault("SEGEL_GITLAB_TOKEN", "unused-in-tests")
os.environ.setdefault("HANICH_GITLAB_HOST", "https://gitlab.invalid")
os.environ.setdefault("HANICH_GITLAB_TOKEN", "unused-in-tests")
os.environ.setdefault("TESTS_REPOSITORY_URL", "https://gitlab.invalid/tests.git")
os.environ.setdefault("TESTS_REPOSITORY_REF", "main")
os.environ.setdefault("HIVE_URL", "http://hive.invalid")
os.environ.setdefault("CLONE_SEGEL_REPO", "false")

#: The framework's shipped example payloads, which several contract tests read. Taken from the
#: sibling checkout rather than from the installed wheel, which does not carry them.
FRAMEWORK_EXAMPLES = Path(__file__).resolve().parents[2] / "autocheck-framework" / "examples"


@pytest.fixture(scope="session")
def framework_examples() -> Path:
    """Return the framework's examples directory, skipping if this is a standalone checkout."""
    if not FRAMEWORK_EXAMPLES.is_dir():
        pytest.skip(f"The framework checkout is not beside this one at {FRAMEWORK_EXAMPLES}")
    return FRAMEWORK_EXAMPLES

from pathlib import Path
from typing import Any

import pytest

from core.api.fs import read_json, write_json


@pytest.fixture
def test_data() -> dict[str, Any]:
    return {
        "key": ["list", "with", 4, "values"],
        "another": "thing",
    }


def test_write_json(test_data: dict[str, Any], tmp_path: Path) -> None:
    tmpfile = tmp_path / "test.json"
    write_json(test_data, str(tmpfile))
    assert (
        tmpfile.read_text()
        == """{
    "key": [
        "list",
        "with",
        4,
        "values"
    ],
    "another": "thing"
}
"""
    )


def test_json_serialize_roundtrip(test_data: dict[str, Any], tmp_path: Path) -> None:
    tmpfile = tmp_path / "test.json"
    write_json(test_data, str(tmpfile))
    assert read_json(tmpfile) == test_data

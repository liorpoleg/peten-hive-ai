import json
import os
from typing import Any


def write_json(data: Any, path: os.PathLike[str] | str) -> None:
    """Writes the data to the given path, adding a newline at the end of the file."""
    with open(path, "w") as fp:
        json.dump(data, fp, indent=4)
        fp.write("\n")


def read_json(path: os.PathLike[str] | str) -> Any:
    with open(path) as fp:
        return json.load(fp)

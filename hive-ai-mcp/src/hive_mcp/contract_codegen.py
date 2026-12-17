"""Generate a narrow operation map from Hive's OpenAPI specification."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

REQUIRED_OPERATION_IDS = (
    "assignments_list",
    "assignments_responses_list",
    "assignments_responses_student_files_retrieve",
    "course_exercises_fields_list",
    "course_exercises_list",
    "course_modules_list",
    "course_programs_list",
    "course_subjects_list",
    "help_list",
    "management_users_list",
    "queues_list",
    "queues_retrieve",
    "token_create",
    "token_refresh_create",
)
HTTP_METHODS = frozenset({"delete", "get", "patch", "post", "put"})


class ContractGenerationError(RuntimeError):
    """Raised when the source OpenAPI document no longer satisfies the MCP contract."""


def _query_parameter_names(operation: dict[str, Any]) -> tuple[str, ...]:
    parameters = operation.get("parameters", [])
    return tuple(sorted(parameter["name"] for parameter in parameters if parameter.get("in") == "query"))


def extract_contract(spec_path: Path) -> tuple[str, dict[str, dict[str, object]]]:
    """Extract the selected operations and their legal query parameters."""
    document = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    version = str(document["info"]["version"])
    selected: dict[str, dict[str, object]] = {}
    for path, path_item in document["paths"].items():
        for method, operation in path_item.items():
            if method not in HTTP_METHODS or not isinstance(operation, dict):
                continue
            operation_id = operation.get("operationId")
            if operation_id not in REQUIRED_OPERATION_IDS:
                continue
            selected[operation_id] = {
                "method": method.upper(),
                "path": path,
                "query_parameters": _query_parameter_names(operation),
            }

    missing = sorted(set(REQUIRED_OPERATION_IDS) - selected.keys())
    if missing:
        msg = f"OpenAPI spec is missing required operations: {', '.join(missing)}"
        raise ContractGenerationError(msg)
    return version, dict(sorted(selected.items()))


def _render_operation(operation_id: str, operation: dict[str, object]) -> str:
    """Render one operation at a fixed indent.

    Deliberately hand-rolled rather than pprint-formatted: pprint aligns nested values under their
    key, so a long path pushed past the line-length limit purely because of where it sat in the
    dictionary. A fixed indent keeps generated lines short and the diff stable between runs.
    """
    parameters = operation["query_parameters"]
    names = parameters if isinstance(parameters, tuple) else ()
    if not names:
        rendered = "()"
    else:
        entries = "".join(f"            {name!r},\n" for name in names)
        rendered = f"(\n{entries}        )"
    return (
        f"    {operation_id!r}: {{\n"
        f"        'method': {operation['method']!r},\n"
        f"        'path': {operation['path']!r},\n"
        f"        'query_parameters': {rendered},\n"
        f"    }},\n"
    )


def render_contract(spec_path: Path) -> str:
    """Render deterministic Python source for the selected operations."""
    version, operations = extract_contract(spec_path)
    body = "".join(_render_operation(operation_id, operation) for operation_id, operation in operations.items())
    return (
        '"""Generated from Hive api/core.yaml; do not edit by hand."""\n\n'
        "from typing import TypedDict\n\n\n"
        "class Operation(TypedDict):\n"
        '    """One generated OpenAPI operation used by HiveMCP."""\n\n'
        "    method: str\n"
        "    path: str\n"
        "    query_parameters: tuple[str, ...]\n\n\n"
        f"SPEC_VERSION = {version!r}\n\n"
        f"OPERATIONS: dict[str, Operation] = {{\n{body}}}\n"
    )

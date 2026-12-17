#!/usr/bin/env bash

# Source this file before launching Codex against the local Hive development stack.
# It keeps the bearer token out of Git and follows token rotations automatically.

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    echo "Source this script instead of executing it: source scripts/codex-mcp-env.sh" >&2
    exit 1
fi

_hive_stack_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
_hive_ca="${_hive_stack_root}/hive/ssl/fullchain.pem"

if [[ -r "${_hive_ca}" ]]; then
    export CODEX_CA_CERTIFICATE="${_hive_ca}"
fi

_hive_mcp_token="$(
    docker exec hive-mcp python -c \
        'from hive_mcp.config import HttpSettings; print(HttpSettings.from_environment().current_token())' \
        2>/dev/null
)" || _hive_mcp_token=""

if [[ -n "${_hive_mcp_token}" ]]; then
    export HIVE_MCP_TOKEN="${_hive_mcp_token}"
fi

unset _hive_mcp_token _hive_ca _hive_stack_root

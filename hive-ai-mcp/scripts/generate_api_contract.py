"""Generate the small Hive API contract consumed by HiveMCP."""

from __future__ import annotations

import argparse
from pathlib import Path

from hive_mcp.contract_codegen import render_contract


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    """Generate the contract file."""
    args = parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_contract(args.spec), encoding="utf-8")


if __name__ == "__main__":
    main()

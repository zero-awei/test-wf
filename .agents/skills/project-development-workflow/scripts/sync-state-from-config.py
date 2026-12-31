#!/usr/bin/env python3
"""Check or apply config.json's shared fields in the local state.json snapshot."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from workflow_config import (
    ConfigError,
    SHARED_FIELDS,
    STATE_FILE,
    load_config,
    read_json_object,
    state_config_mismatches,
)


def fail(message: str) -> None:
    print(f"ERROR {message}", file=sys.stderr)
    raise SystemExit(2)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--apply", action="store_true", help="copy matching config fields into state.json")
    args = parser.parse_args()
    top = subprocess.run(
        ["git", "-C", args.repo, "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    )
    if top.returncode != 0:
        fail(top.stderr.strip() or f"not a Git repository: {args.repo}")
    root = Path(top.stdout.strip())
    try:
        config = load_config(root)
        state_path = root / STATE_FILE
        state = read_json_object(state_path, "state.json")
    except ConfigError as exc:
        fail(f"{exc}; recover state.json from config.json first")
    mismatches = state_config_mismatches(config, state)
    if not mismatches:
        print("PASS config.json and state.json are synchronized")
        return 0
    for mismatch in mismatches:
        print(f"DIFF {mismatch}")
    if not args.apply:
        print("Run with --apply to copy only project/defaultBranch/projectsDir/assignments into local state.json.")
        return 1
    for field in SHARED_FIELDS:
        state[field] = config[field]
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("SYNCED state.json shared fields from config.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

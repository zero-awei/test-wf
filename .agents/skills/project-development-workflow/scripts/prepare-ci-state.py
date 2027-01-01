#!/usr/bin/env python3
"""Create an ephemeral local state.json from config for read-only CI checks."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from workflow_config import ConfigError, SHARED_FIELDS, STATE_FILE, load_config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    args = parser.parse_args()
    top = subprocess.run(
        ["git", "-C", args.repo, "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    )
    if top.returncode != 0:
        print(f"ERROR not a Git repository: {args.repo}", file=sys.stderr)
        return 2
    root = Path(top.stdout.strip())
    try:
        config = load_config(root)
        template = Path(__file__).resolve().parent.parent / "assets/state.template.json"
        state = json.loads(template.read_text(encoding="utf-8"))
    except (ConfigError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"ERROR cannot prepare CI state: {exc}", file=sys.stderr)
        return 2
    for field in SHARED_FIELDS:
        state[field] = config[field]
    state["notes"] = ["CI 临时 state：从 config.json 填入共享字段；仅用于只读范围检查，不提交。"]
    target = root / STATE_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"CREATED CI state: {STATE_FILE} (ephemeral, not committed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

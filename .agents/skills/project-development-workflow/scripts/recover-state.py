#!/usr/bin/env python3
"""Check or rebuild local state.json from branch/tag evidence and config.json."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from workflow_config import (
    ConfigError,
    SHARED_FIELDS,
    STATE_FILE,
    load_config,
    state_config_mismatches,
)


STEPS = ["S0.1", "S0.2", "S1", "S2.1", "S2.2", "S3.1", "S4", "S5.1", "S5.2"]


class RecoveryError(RuntimeError):
    pass


def git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def require_git(root: Path) -> None:
    p = git(root, "rev-parse", "--show-toplevel")
    if p.returncode != 0:
        raise RecoveryError(f"not a Git repository: {root}")


def collect_refs(root: Path) -> tuple[dict[str, set[str]], set[str]]:
    p = git(root, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes/origin", "refs/tags")
    if p.returncode != 0:
        raise RecoveryError(p.stderr.strip() or "cannot read Git refs")
    branches: dict[str, set[str]] = {}
    tags: set[str] = set()
    for ref in p.stdout.splitlines():
        if ref.startswith("refs/heads/"):
            name = ref.removeprefix("refs/heads/")
            branches.setdefault(name, set()).add(ref)
        elif ref.startswith("refs/remotes/origin/"):
            name = ref.removeprefix("refs/remotes/origin/")
            if name != "HEAD":
                branches.setdefault(name, set()).add(ref)
        elif ref.startswith("refs/tags/"):
            tags.add(ref.removeprefix("refs/tags/"))
    return branches, tags


def has_path(root: Path, refs: set[str], path: str) -> bool:
    for ref in refs:
        p = git(root, "cat-file", "-e", f"{ref}:{path}")
        if p.returncode == 0:
            return True
    return False


def semantic_versions(branches: dict[str, set[str]], tags: set[str]) -> tuple[int, int, int]:
    versions: set[tuple[int, int, int]] = set()
    for name in branches:
        for prefix in ("dev-", "v"):
            candidate = name.removeprefix(prefix) if name.startswith(prefix) else ""
            match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", candidate)
            if match:
                versions.add(tuple(int(part) for part in match.groups()))
    for name in tags:
        match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", name)
        if match:
            versions.add(tuple(int(part) for part in match.groups()))
    if not versions:
        return (1, 0, 0)
    return max(versions)


def evidence(root: Path, config: dict) -> dict:
    branches, tags = collect_refs(root)
    default = config["defaultBranch"]
    projects_dir = config["projectsDir"]
    version_tuple = semantic_versions(branches, tags)
    version = ".".join(str(part) for part in version_tuple)
    base = default in branches and has_path(root, branches[default], ".agents/project-workflow/config.json")
    doc = "doc" in branches
    arch = "arch" in branches
    arch_ready = arch and has_path(root, branches["arch"], f"{projects_dir}/README.md")
    dev = f"dev-{version}" in branches
    vbranch = f"v{version}" in branches
    tag = f"v{version}" in tags

    if tag:
        completed = STEPS[:]
    elif vbranch:
        completed = STEPS[:STEPS.index("S5.1") + 1]
    elif dev:
        completed = STEPS[:STEPS.index("S3.1") + 1]
    elif arch_ready:
        completed = STEPS[:STEPS.index("S2.1") + 1]
    elif arch:
        completed = STEPS[:STEPS.index("S1") + 1]
    elif doc:
        completed = STEPS[:STEPS.index("S0.2") + 1]
    elif base:
        completed = ["S0.1"]
    else:
        completed = []

    warnings = []
    if doc and not base:
        warnings.append("doc exists but default branch baseline is missing")
    if arch and not doc:
        warnings.append("arch exists but doc is missing")
    if arch and not arch_ready:
        warnings.append(f"arch exists but lacks {projects_dir}/README.md")
    if dev and not arch_ready:
        warnings.append(f"dev-{version} exists but arch baseline is incomplete")
    if vbranch and not dev:
        warnings.append(f"v{version} exists but dev-{version} is missing")
    if tag and not vbranch:
        warnings.append(f"tag v{version} exists but v{version} branch is missing")

    return {
        "branches": branches,
        "tags": tags,
        "version": version,
        "completed": completed,
        "warnings": warnings,
        "dev": dev,
        "vbranch": vbranch,
        "tag": tag,
        "arch": arch,
        "arch_ready": arch_ready,
        "doc": doc,
        "base": base,
    }


def supported_prefix(state: dict, ev: dict) -> list[str]:
    completed = state.get("completedSteps")
    if not isinstance(completed, list):
        return []
    result: list[str] = []
    for index, step in enumerate(STEPS):
        if index >= len(completed) or completed[index] != step:
            break
        ok = {
            "S0.1": ev["base"],
            "S0.2": ev["doc"],
            "S1": ev["doc"],
            "S2.1": ev["arch_ready"],
            "S2.2": ev["arch_ready"],
            "S3.1": ev["dev"],
            "S4": ev["dev"],
            "S5.1": ev["vbranch"],
            "S5.2": ev["tag"],
        }[step]
        if not ok:
            break
        result.append(step)
    return result


def target_state(existing: dict, config: dict, ev: dict, root: Path) -> tuple[dict, list[str], bool]:
    floor = ev["completed"]
    claimed = supported_prefix(existing, ev)
    completed = floor if len(floor) >= len(claimed) else claimed
    if completed == STEPS:
        current = None
        status = "completed"
    else:
        current = STEPS[len(completed)]
        status = "active"
    acceptance = "passed" if "S4" in completed else "pending"
    target = dict(existing)
    target["schemaVersion"] = 1
    for field in SHARED_FIELDS:
        target[field] = config[field]
    target["version"] = ev["version"]
    target["status"] = status
    target["currentStep"] = current
    target["completedSteps"] = completed
    target["finalAcceptance"] = {"code": acceptance, "product": acceptance}
    target.setdefault("blocked", None)
    target.setdefault("updatedByRole", None)
    if not isinstance(target.get("notes"), list):
        target["notes"] = []
    mismatches = state_config_mismatches(config, existing)
    return target, mismatches, claimed == completed and len(claimed) > 0 and len(claimed) > len(floor)


def print_diff(field: str, actual, expected) -> None:
    print(f"DIFF {field}: state={actual!r} expected={expected!r}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--apply", action="store_true", help="write recovered state to local state.json")
    args = parser.parse_args()
    root = Path(args.repo).resolve()
    try:
        require_git(root)
        config = load_config(root)
        ev = evidence(root, config)
        state_path = root / STATE_FILE
        existing = None
        if state_path.is_file():
            try:
                loaded = json.loads(state_path.read_text(encoding="utf-8-sig"))
                existing = loaded if isinstance(loaded, dict) else None
            except (OSError, UnicodeError, json.JSONDecodeError):
                existing = None
        if existing is None:
            if not args.apply:
                raise RecoveryError("state.json is missing or invalid; run recover-state.py --apply")
            template = root / ".agents/skills/project-development-workflow/assets/state.template.json"
            existing = json.loads(template.read_text(encoding="utf-8"))
        target, _misconfigured, _preserved = target_state(existing, config, ev, root)
        if args.apply:
            target["updatedAt"] = datetime.now().astimezone().isoformat(timespec="seconds")
            note = (
                "自动恢复：按分支与标签证据恢复，completedSteps="
                + (",".join(target["completedSteps"]) or "[]")
                + f"；version={target['version']}；共享字段来自 config.json"
            )
            if not any(isinstance(n, str) and n.startswith("自动恢复：") for n in target["notes"]):
                target["notes"].append(note)
            if ev["warnings"]:
                if not any(isinstance(n, str) and n.startswith("恢复警告：") for n in target["notes"]):
                    target["notes"].append("恢复警告：" + "；".join(ev["warnings"]))
            state_path.write_text(json.dumps(target, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(
                "RECOVERED state.json: status="
                f"{target['status']} currentStep={target['currentStep']} completed={len(target['completedSteps'])}"
            )
            return 0
        if existing is None:
            raise RecoveryError("state.json is missing or invalid; run recover-state.py --apply")
        invalid = False
        config_mismatches = state_config_mismatches(config, existing)
        for mismatch in config_mismatches:
            print(f"DIFF shared: {mismatch}")
            invalid = True
        for field in ("schemaVersion", "version", "status", "currentStep", "completedSteps", "finalAcceptance"):
            if existing.get(field) != target.get(field):
                print_diff(field, existing.get(field), target.get(field))
                invalid = True
        for warning in ev["warnings"]:
            print(f"WARN {warning}")
        if invalid:
            print("FAIL state.json does not match observable branch/tag evidence; run --apply to rebuild.")
            return 1
        print(
            f"PASS state.json matches evidence: status={existing['status']} "
            f"currentStep={existing['currentStep']} completed={len(existing['completedSteps'])}"
        )
        return 0
    except (ConfigError, RecoveryError, OSError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

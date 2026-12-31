#!/usr/bin/env python3
"""Read-only GitHub check for branch existence, protection, and classic-protection flags."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

from workflow_config import ConfigError, is_reserved_workflow_branch, load_config, state_config_mismatches


STATE_FILE = ".agents/project-workflow/state.json"


class CheckError(RuntimeError):
    pass


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def git_root(cwd: Path) -> Path | None:
    result = git(cwd, "rev-parse", "--show-toplevel")
    if result.returncode != 0:
        return None
    return Path(result.stdout.strip())


def read_state(cwd: Path) -> dict:
    root = git_root(cwd) or cwd
    path = root / STATE_FILE
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"WARN cannot read local state {path}: {exc}", file=sys.stderr)
        return {}
    return data if isinstance(data, dict) else {}


def infer_repo(cwd: Path) -> str | None:
    result = git(cwd, "remote", "get-url", "origin")
    if result.returncode != 0:
        return None
    url = result.stdout.strip().rstrip("/")
    match = re.search(r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?$", url)
    return f"{match.group(1)}/{match.group(2)}" if match else None


def gh_command(value: str | None) -> str:
    if value:
        return value
    for name in ("gh", "gh.exe", "gh.cmd"):
        found = shutil.which(name)
        if found:
            return found
    raise CheckError("gh CLI not found; install GitHub CLI or pass --gh-cmd")


def gh(command: str, *args: str):
    try:
        result = subprocess.run(
            [command, "api", *args],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            env=os.environ.copy(),
        )
    except OSError as exc:
        raise CheckError(f"cannot run gh CLI: {exc}") from exc
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "gh api failed"
        raise CheckError(detail)
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise CheckError(f"gh api returned invalid JSON: {exc}") from exc


def list_branches(command: str, repo: str) -> dict[str, dict]:
    pages = gh(command, "--paginate", "--slurp", f"repos/{repo}/branches")
    if not isinstance(pages, list):
        raise CheckError("GitHub branches endpoint did not return a list")
    rows: list = []
    if pages and all(isinstance(page, list) for page in pages):
        for page in pages:
            rows.extend(page)
    elif pages and all(isinstance(row, dict) for row in pages):
        rows = pages
    branches: dict[str, dict] = {}
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get("name"), str):
            branches[row["name"]] = row
    return branches


def branch_rules(command: str, repo: str, branch: str) -> set[str]:
    data = gh(command, f"repos/{repo}/rules/branches/{quote(branch, safe='')}")
    if not isinstance(data, list):
        raise CheckError("GitHub branch rules endpoint did not return a list")
    rules: set[str] = set()
    for rule in data:
        if isinstance(rule, dict) and isinstance(rule.get("type"), str):
            rules.add(rule["type"])
    return rules


def is_protected_family(name: str, default_branch: str) -> bool:
    return (
        name == default_branch
        or name in {"doc", "arch"}
        or re.fullmatch(r"dev-\d+\.\d+\.\d+", name) is not None
        or re.fullmatch(r"v\d+\.\d+\.\d+", name) is not None
    )


def expected_merger(name: str, default_branch: str, state: dict) -> str:
    assignments = state.get("assignments")
    if not isinstance(assignments, dict):
        assignments = {}
    if name == default_branch or re.fullmatch(r"v\d+\.\d+\.\d+", name):
        return "leader"
    if name == "doc":
        return str(assignments.get("docIntegrator", "product-manager"))
    if name == "arch":
        return "tech-lead"
    if name.startswith("dev-"):
        return str(assignments.get("devIntegrator", "leader"))
    return "manual-review"


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only GitHub check: branches exist and are protected. "
            "Classic protection flags are read when the GitHub API permits it."
        )
    )
    parser.add_argument("--repo", help="owner/repo; defaults to origin remote on github.com")
    parser.add_argument(
        "--branch",
        action="append",
        help="branch required to exist and be protected; repeatable; default checks existing protected families",
    )
    parser.add_argument("--gh-cmd", help="path to gh CLI; defaults to lookup on PATH")
    parser.add_argument(
        "--require-details",
        action="store_true",
        help="fail when neither classic branch protection nor ruleset rules can verify force-push/deletion",
    )
    args = parser.parse_args()
    cwd = Path.cwd()
    repo = args.repo or infer_repo(cwd)
    if not repo:
        print("ERROR cannot infer a GitHub owner/repo from origin; pass --repo owner/repo", file=sys.stderr)
        return 2
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        print(f"ERROR invalid owner/repo: {repo}", file=sys.stderr)
        return 2
    try:
        command = gh_command(args.gh_cmd)
        info = gh(command, f"repos/{repo}")
        if not isinstance(info, dict):
            raise CheckError("GitHub repository endpoint did not return an object")
        state = read_state(cwd)
        root = git_root(cwd) or cwd
        try:
            config = load_config(root)
        except ConfigError as exc:
            raise CheckError(str(exc))
        if state:
            mismatches = state_config_mismatches(config, state)
            if mismatches:
                raise CheckError(
                    "state.json differs from config.json; run sync-state-from-config.py --apply: "
                    + "; ".join(mismatches)
                )
        state_default = state.get("defaultBranch")
        api_default = info.get("default_branch")
        if state_default in (None, ""):
            raise CheckError(
                "state.defaultBranch is missing; initialize or recover state.json from config.json first"
            )
        if not isinstance(state_default, str):
            raise CheckError("state.defaultBranch must be a branch name string")
        if isinstance(api_default, str) and is_reserved_workflow_branch(api_default):
            raise CheckError(f"GitHub default branch {api_default} cannot be a workflow branch")
        if is_reserved_workflow_branch(state_default):
            raise CheckError(f"state.defaultBranch {state_default} cannot be a workflow branch")
        if isinstance(api_default, str) and api_default and state_default != api_default:
            raise CheckError(
                f"state.defaultBranch={state_default} differs from GitHub default_branch={api_default}; "
                "update config.json and restore state.json, or fix GitHub's default branch; "
                "refresh local origin/HEAD with: git remote set-head origin -a"
            )
        default_branch = state_default
        branches = list_branches(command, repo)
        targets = list(dict.fromkeys(args.branch)) if args.branch else [
            name for name in sorted(branches) if is_protected_family(name, default_branch)
        ]
        if not targets:
            print("FAIL no branches found to check", file=sys.stderr)
            return 1
        failures = 0
        details_unavailable = False
        print(f"repo={repo} default_branch={default_branch}")
        for name in targets:
            row = branches.get(name)
            owner = expected_merger(name, default_branch, state)
            if row is None:
                failures += 1
                print(f"FAIL branch={name} exists=false protected=unknown expected_merger={owner}")
                continue
            protected = row.get("protected") is True
            if not protected:
                failures += 1
                print(f"FAIL branch={name} exists=true protected=false expected_merger={owner}")
                continue
            classic = None
            classic_error = None
            rules = None
            rules_error = None
            try:
                details = gh(
                    command,
                    f"repos/{repo}/branches/{quote(name, safe='')}/protection",
                )
            except CheckError as exc:
                classic_error = str(exc)
            else:
                classic = details if isinstance(details, dict) else {}
            try:
                rules = branch_rules(command, repo, name)
            except CheckError as exc:
                rules_error = str(exc)

            force_allowed = None
            delete_allowed = None
            if classic is not None:
                force = classic.get("allow_force_pushes")
                delete = classic.get("allow_deletions")
                force_allowed = force.get("enabled") if isinstance(force, dict) else None
                delete_allowed = delete.get("enabled") if isinstance(delete, dict) else None
            if rules is not None:
                if "non_fast_forward" in rules:
                    force_allowed = False
                if "deletion" in rules:
                    delete_allowed = False
                if classic is None and rules:
                    if force_allowed is None:
                        force_allowed = "non_fast_forward" not in rules
                    if delete_allowed is None:
                        delete_allowed = "deletion" not in rules
            if force_allowed is None or delete_allowed is None:
                details_unavailable = True
                if classic_error:
                    print(f"WARN branch={name} classic-protection details unavailable: {classic_error}")
                if rules_error:
                    print(f"WARN branch={name} ruleset details unavailable: {rules_error}")
                if not classic_error and not rules_error:
                    print(f"WARN branch={name} protection details incomplete")
                if args.require_details:
                    failures += 1
                    print(f"FAIL branch={name} exists=true protected=true expected_merger={owner} details=unavailable")
                else:
                    print(f"PASS branch={name} exists=true protected=true expected_merger={owner} details=unavailable")
                continue
            source = "classic" if classic is not None else "rulesets"
            if classic is not None and rules:
                source = "classic+rulesets"
            if force_allowed is True or delete_allowed is True:
                failures += 1
                print(
                    f"FAIL branch={name} exists=true protected=true expected_merger={owner} source={source} "
                    f"force_push_allowed={str(force_allowed).lower()} delete_allowed={str(delete_allowed).lower()}"
                )
            else:
                print(
                    f"PASS branch={name} exists=true protected=true expected_merger={owner} source={source} "
                    f"force_push_allowed={str(force_allowed).lower()} delete_allowed={str(delete_allowed).lower()}"
                )
        if details_unavailable:
            print(
                "WARN GitHub details may be unavailable for rulesets or insufficient permissions; "
                "verify required review/merge restrictions in repository settings when details are unknown."
            )
        return 1 if failures else 0
    except CheckError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

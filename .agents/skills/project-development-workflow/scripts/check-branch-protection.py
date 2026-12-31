#!/usr/bin/env python3
"""Read-only Gitee check: protected branches exist and their protected flag is on."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from workflow_config import ConfigError, load_config, state_config_mismatches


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
    match = re.search(r"gitee\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?$", url)
    return f"{match.group(1)}/{match.group(2)}" if match else None


def gitee_command(value: str | None) -> str:
    if value:
        return value
    for name in ("gitee", "gitee.cmd"):
        found = shutil.which(name)
        if found:
            return found
    raise CheckError(
        "gitee CLI not found; activate the Node environment (fnm/nvm) or pass --gitee-cmd"
    )


def api(command: str, endpoint: str):
    try:
        if os.name == "nt" and command.lower().endswith((".cmd", ".bat")):
            if '"' in command or "\n" in command or "\r" in command:
                raise CheckError("--gitee-cmd contains unsupported quote/newline characters")
            # cmd.exe strips one layer of quotes, so wrap the whole invocation.
            command_line = f'cmd.exe /d /s /c ""{command}" api "{endpoint}""'
            result = subprocess.run(
                command_line,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
        else:
            result = subprocess.run(
                [command, "api", endpoint],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
    except OSError as exc:
        raise CheckError(f"cannot run gitee CLI: {exc}") from exc
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "gitee api failed"
        raise CheckError(f"GET {endpoint} failed: {detail}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise CheckError(f"GET {endpoint} returned invalid JSON: {exc}") from exc


def list_branches(command: str, repo: str) -> dict[str, dict]:
    branches: dict[str, dict] = {}
    page = 1
    while True:
        rows = api(command, f"/repos/{repo}/branches?per_page=100&page={page}")
        if not isinstance(rows, list):
            raise CheckError("Gitee branches endpoint did not return a list")
        for row in rows:
            if isinstance(row, dict) and isinstance(row.get("name"), str):
                branches[row["name"]] = row
        if len(rows) < 100:
            return branches
        page += 1
        if page > 100:
            raise CheckError("too many branch pages; refusing to keep paging")


def is_protected_family(name: str, default_branch: str) -> bool:
    return (
        name == default_branch
        or name in {"doc", "arch"}
        or re.fullmatch(r"dev-\d+\.\d+\.\d+", name) is not None
        or re.fullmatch(r"v\d+\.\d+\.\d+", name) is not None
    )


def is_reserved_workflow_branch(name: str) -> bool:
    return (
        name in {"doc", "arch"}
        or name.startswith(("doc-", "arch-", "dev-", "fun-", "fix-", "int-"))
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
            "Read-only Gitee check: branches exist and have the protected flag. "
            "Gitee's API does not expose force-push/delete or merger permission details."
        )
    )
    parser.add_argument("--repo", help="owner/repo; defaults to origin remote on gitee.com")
    parser.add_argument(
        "--branch",
        action="append",
        help="branch required to exist and be protected; repeatable; default checks existing protected families",
    )
    parser.add_argument("--gitee-cmd", help="path to gitee CLI; defaults to lookup on PATH")
    args = parser.parse_args()
    cwd = Path.cwd()
    repo = args.repo or infer_repo(cwd)
    if not repo:
        print(
            "ERROR cannot infer a Gitee owner/repo from origin; pass --repo owner/repo",
            file=sys.stderr,
        )
        return 2
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        print(f"ERROR invalid owner/repo: {repo}", file=sys.stderr)
        return 2
    try:
        command = gitee_command(args.gitee_cmd)
        info = api(command, f"/repos/{repo}")
        if not isinstance(info, dict):
            raise CheckError("Gitee repository endpoint did not return an object")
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
        default_branch = state_default
        if isinstance(api_default, str) and is_reserved_workflow_branch(api_default):
            raise CheckError(
                f"Gitee default branch {api_default} is a stage/task/version branch; "
                "the default branch must be the project self-description branch"
            )
        if isinstance(state_default, str) and is_reserved_workflow_branch(state_default):
            raise CheckError(
                f"state.defaultBranch {state_default} is a stage/task/version branch; "
                "the default branch must be the project self-description branch"
            )
        if is_reserved_workflow_branch(default_branch):
            raise CheckError(
                f"default branch {default_branch} is a stage/task/version branch; "
                "the default branch must be the project self-description branch"
            )
        if (
            isinstance(state_default, str)
            and state_default
            and isinstance(api_default, str)
            and api_default
            and state_default != api_default
        ):
            raise CheckError(
                f"state.defaultBranch={state_default} differs from Gitee default_branch={api_default}; "
                "update config.json and restore state.json, or fix the Gitee default branch; "
                "refresh local origin/HEAD with: git remote set-head origin -a"
            )
        branches = list_branches(command, repo)
        targets = list(dict.fromkeys(args.branch)) if args.branch else [
            name for name in sorted(branches) if is_protected_family(name, default_branch)
        ]
        if not targets:
            print("FAIL no branches found to check", file=sys.stderr)
            return 1
        failures = 0
        print(f"repo={repo} default_branch={default_branch}")
        for name in targets:
            row = branches.get(name)
            owner = expected_merger(name, default_branch, state)
            if row is None:
                failures += 1
                print(f"FAIL branch={name} exists=false protected=unknown expected_merger={owner}")
                continue
            protected = row.get("protected") is True
            status = "PASS" if protected else "FAIL"
            if not protected:
                failures += 1
            print(
                f"{status} branch={name} exists=true protected={str(protected).lower()} "
                f"expected_merger={owner}"
            )
        print(
            "WARN Gitee API exposes only the protected flag; manually verify "
            "no-force-push/no-delete and merger/pusher permissions in repository settings."
        )
        return 1 if failures else 0
    except CheckError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

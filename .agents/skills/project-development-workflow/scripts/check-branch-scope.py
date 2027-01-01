#!/usr/bin/env python3
"""Reject changes whose paths are outside the checked branch's responsibility."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable

from workflow_config import ConfigError, load_config, state_config_mismatches


STATE_FILE = ".agents/project-workflow/state.json"
PR_TEMPLATE_PATHS = {
    ".gitee/PULL_REQUEST_TEMPLATE.md",
    ".github/PULL_REQUEST_TEMPLATE.md",
}


def git(repo: str, *args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", "-C", repo, *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )


def fail(message: str, code: int = 2) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(code)


def under(path: str, directory: str) -> bool:
    return path.startswith(directory.rstrip("/") + "/")


def valid_projects_dir(value: object) -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and value not in {".", ".."}
        and "/" not in value
        and "\\" not in value
    )


def valid_branch_name(value: object) -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and value == value.strip()
        and not value.startswith("-")
        and ".." not in value
        and not any(ch.isspace() for ch in value)
    )


def is_reserved_workflow_branch(name: str) -> bool:
    """Stage, task, integration, and version branches cannot be the default branch."""
    return (
        name in {"doc", "arch"}
        or name.startswith(("doc-", "arch-", "dev-", "fun-", "fix-", "int-"))
        or re.fullmatch(r"v\d+\.\d+\.\d+", name) is not None
    )


def read_state(repo: str) -> dict | None:
    """Read the local state file, or return None when it does not exist."""
    top = git(repo, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        return None
    root = Path(top.stdout.decode("utf-8", "replace").strip())
    state_path = root / STATE_FILE
    if not state_path.is_file():
        return None
    try:
        data = json.loads(state_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        fail(f"ERROR cannot read {state_path}; pass explicit options or repair state ({exc})")
    return data if isinstance(data, dict) else None


def validate_config_sync(repo: str) -> None:
    top = git(repo, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        return
    root = Path(top.stdout.decode("utf-8", "replace").strip())
    state = read_state(repo)
    if state is None:
        return
    try:
        config = load_config(root)
    except ConfigError as exc:
        fail(f"ERROR {exc}")
    mismatches = state_config_mismatches(config, state)
    if mismatches:
        fail(
            "ERROR state.json differs from config.json; run sync-state-from-config.py --apply: "
            + "; ".join(mismatches)
        )


def projects_dir_from_state(repo: str) -> str | None:
    """Use state.projectsDir when --projects-dir was not passed explicitly."""
    data = read_state(repo)
    value = data.get("projectsDir") if data else None
    if value in (None, ""):
        return None
    if not valid_projects_dir(value):
        fail("ERROR state.projectsDir must be one directory name, not a path")
    return value


def default_branch_from_state(repo: str) -> str | None:
    data = read_state(repo)
    value = data.get("defaultBranch") if data else None
    if value in (None, ""):
        return None
    if not valid_branch_name(value):
        fail("ERROR state.defaultBranch must be one branch name")
    if is_reserved_workflow_branch(value):
        fail(f"ERROR state.defaultBranch cannot be a stage/task/version branch: {value}")
    return value


def scope_for(
    branch: str, projects_dir: str, default_branch: str
) -> tuple[str, Callable[[str], bool]]:
    if branch.startswith("int-"):
        source_branch = branch[4:]
        if not source_branch.startswith(("doc-", "arch-", "fun-", "fix-")):
            fail(f"ERROR unknown integration branch type: {branch}")
        source_scope, permitted = scope_for(source_branch, projects_dir, default_branch)
        return f"integration of {source_scope}", permitted
    if branch == default_branch:
        roots = {"README.md", "LICENSE", ".gitignore"}
        return (
            "default-branch self-description/root files",
            lambda p: p in roots
            or under(p, ".agents")
            or under(p, ".github/workflows")
            or under(p, "preview")
            or p in PR_TEMPLATE_PATHS,
        )
    if branch == "doc" or branch.startswith("doc-"):
        return "documents/", lambda p: under(p, "documents")
    if branch == "arch" or branch.startswith("arch-"):
        return f"{projects_dir}/", lambda p: under(p, projects_dir)
    if branch.startswith(("dev-", "fun-", "fix-")):
        return f"{projects_dir}/", lambda p: under(p, projects_dir)
    if re.fullmatch(r"v\d+\.\d+\.\d+", branch):
        return (
            f"documents/ and {projects_dir}/",
            lambda p: under(p, "documents") or under(p, projects_dir),
        )
    fail(f"ERROR unknown branch type: {branch}")
    raise AssertionError("unreachable")


def changed_paths(repo: str, args: argparse.Namespace) -> list[str]:
    if args.staged:
        command = ["-c", "core.quotepath=false", "diff", "--cached", "--name-only", "--no-renames", "-z"]
    else:
        if not args.base:
            fail("ERROR --base is required unless --staged is used")
        command = [
            "-c",
            "core.quotepath=false",
            "diff",
            "--name-only",
            "--no-renames",
            "-z",
            f"{args.base}...{args.head}",
        ]
    result = git(repo, *command)
    if result.returncode != 0:
        fail(result.stderr.decode("utf-8", "replace").strip() or "ERROR git diff failed")
    return [part.decode("utf-8", "replace") for part in result.stdout.split(b"\0") if part]


def current_branch(repo: str) -> str:
    result = git(repo, "symbolic-ref", "--quiet", "--short", "HEAD")
    if result.returncode != 0:
        fail("ERROR detached HEAD; pass --branch with the branch name being checked")
    return result.stdout.decode("utf-8", "replace").strip()


def blob(repo: str, revision: str) -> bytes | None:
    result = git(repo, "rev-parse", "--verify", "--quiet", revision)
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def origin_default_branch(repo: str) -> str | None:
    remote_head = git(repo, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    if remote_head.returncode == 0:
        ref = remote_head.stdout.decode("utf-8", "replace").strip()
        prefix = "refs/remotes/origin/"
        if ref.startswith(prefix) and ref[len(prefix) :]:
            return ref[len(prefix) :]
    return None


def default_branch_ref(repo: str, default_branch: str) -> str | None:
    """Find the fetched/default branch used as the baseline for sync exceptions."""
    remote_head = git(repo, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    candidates: list[str] = []
    if remote_head.returncode == 0:
        ref = remote_head.stdout.decode("utf-8", "replace").strip()
        if ref.endswith("/" + default_branch):
            candidates.append(ref)
    remote_refs = git(repo, "for-each-ref", "--format=%(refname)", "refs/remotes").stdout.decode(
        "utf-8", "replace"
    )
    candidates.extend(ref for ref in remote_refs.splitlines() if ref.endswith("/" + default_branch))
    candidates.append(f"refs/heads/{default_branch}")
    for ref in candidates:
        if blob(repo, f"{ref}^{{commit}}") is not None:
            return ref
    return None


def is_default_synced(
    repo: str,
    branch: str,
    path: str,
    staged: bool,
    head: str,
    projects_dir: str,
    default_branch: str,
    default_ref: str | None,
) -> bool:
    """Allow default-branch-owned files on other branches only when they match it."""
    if branch == default_branch or default_ref is None or path == STATE_FILE:
        return False
    _, is_default_path = scope_for(default_branch, projects_dir, default_branch)
    if not is_default_path(path):
        return False
    current = blob(repo, f":{path}" if staged else f"{head}:{path}")
    baseline = blob(repo, f"{default_ref}:{path}")
    return current == baseline


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--branch", help="branch name to check; defaults to current branch")
    parser.add_argument("--base", help="base ref; checks base...HEAD")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument(
        "--projects-dir",
        default=None,
        help="project directory name; defaults to state.projectsDir (filled from config.json)",
    )
    parser.add_argument("--staged", action="store_true", help="check staged changes only")
    args = parser.parse_args()

    if args.staged and args.base:
        fail("ERROR use either --staged or --base, not both")
    if not Path(args.repo).is_dir():
        fail(f"ERROR repository path not found: {args.repo}")
    validate_config_sync(args.repo)
    if args.projects_dir is None:
        args.projects_dir = projects_dir_from_state(args.repo)
        if args.projects_dir is None:
            fail(
                "ERROR state.projectsDir is missing; initialize or recover state.json from config.json "
                "before running checks"
            )
    elif not valid_projects_dir(args.projects_dir):
        fail("ERROR --projects-dir must be one directory name, not a path")

    default_branch = default_branch_from_state(args.repo)
    if default_branch is None:
        fail(
            "ERROR state.defaultBranch is missing; initialize or recover state.json from config.json "
            "before running checks"
        )
    remote_default = origin_default_branch(args.repo)
    if remote_default and is_reserved_workflow_branch(remote_default):
        fail(
            f"ERROR origin/HEAD points to a stage/task/version branch and cannot be the default: {remote_default}. "
            "If the remote default branch changed, run: git remote set-head origin -a"
        )
    if remote_default and remote_default != default_branch:
        fail(
            f"ERROR default branch mismatch: state.defaultBranch={default_branch} != origin/HEAD {remote_default}; "
            "update config.json and restore state.json, or fix the remote default branch; "
            "refresh local origin/HEAD with: git remote set-head origin -a"
        )

    branch = args.branch or current_branch(args.repo)
    scope, permitted = scope_for(branch, args.projects_dir, default_branch)
    paths = changed_paths(args.repo, args)
    checked = "staged changes" if args.staged else f"{args.base}...{args.head}"
    baseline_ref = default_branch_ref(args.repo, default_branch) if branch != default_branch else None
    bad: list[str] = []
    synced: list[str] = []
    for path in paths:
        if path != STATE_FILE and permitted(path):
            continue
        if is_default_synced(
            args.repo,
            branch,
            path,
            args.staged,
            args.head,
            args.projects_dir,
            default_branch,
            baseline_ref,
        ):
            synced.append(path)
            continue
        bad.append(path)
    if bad:
        print(f"FAIL branch={branch} scope={scope} range={checked}")
        for path in bad:
            reason = "local workflow state must not be committed" if path == STATE_FILE else "outside branch scope"
            print(f"  {path} ({reason})")
        return 1
    suffix = f" default_synced={len(synced)}" if synced else ""
    print(f"PASS branch={branch} scope={scope} range={checked} files={len(paths)}{suffix}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

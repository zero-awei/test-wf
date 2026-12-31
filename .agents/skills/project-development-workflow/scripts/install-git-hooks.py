#!/usr/bin/env python3
"""Install or verify this skill's pre-commit hook, or record an explicit exemption."""

from __future__ import annotations

import argparse
import json
import os
import stat
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


HOOKS_DIR = ".agents/skills/project-development-workflow/scripts/hooks"
HOOK_EXEMPTION_FILE = "project-workflow-hook-exemption.json"
EXEMPTION_POLICY = "disabled-by-user"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="Git repository path")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify the hook or report an explicit exemption")
    mode.add_argument(
        "--exempt",
        action="store_true",
        help="record a user-authorized exemption for this worktree and remove its unshared hook; requires --reason",
    )
    mode.add_argument(
        "--clear-exemption",
        action="store_true",
        help="remove the exemption for this worktree, then install the hook",
    )
    parser.add_argument("--reason", help="why the user authorized --exempt")
    args = parser.parse_args()
    if args.exempt and (not args.reason or not args.reason.strip()):
        print("ERROR --exempt requires a non-empty --reason", file=sys.stderr)
        return 2
    if args.reason is not None and not args.exempt:
        print("ERROR --reason can only be used with --exempt", file=sys.stderr)
        return 2
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(f"ERROR repository not found: {repo}", file=sys.stderr)
        return 2
    result = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        print(result.stderr.strip() or "ERROR not a Git repository", file=sys.stderr)
        return 2
    root = Path(result.stdout.strip()).resolve()
    hook_source = root / HOOKS_DIR / "pre-commit"
    if not hook_source.is_file():
        print(f"ERROR hook not found: {hook_source}", file=sys.stderr)
        return 2
    git_dir_result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--absolute-git-dir"],
        capture_output=True,
        text=True,
        check=False,
    )
    if git_dir_result.returncode != 0:
        print(git_dir_result.stderr.strip() or "ERROR cannot locate Git directory", file=sys.stderr)
        return 2
    git_dir = Path(git_dir_result.stdout.strip()).resolve()
    hooks_path = git_dir / "project-workflow-hooks"
    pre_commit = hooks_path / "pre-commit"
    exemption_path = git_dir / HOOK_EXEMPTION_FILE
    exemption = None
    if exemption_path.is_file():
        try:
            exemption = json.loads(exemption_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            print(f"ERROR cannot read hook exemption {exemption_path}: {exc}", file=sys.stderr)
            return 2
        if (
            not isinstance(exemption, dict)
            or exemption.get("policy") != EXEMPTION_POLICY
            or not isinstance(exemption.get("reason"), str)
            or not exemption["reason"].strip()
        ):
            print(f"ERROR invalid hook exemption marker: {exemption_path}", file=sys.stderr)
            return 2
    if args.exempt:
        marker = {
            "policy": EXEMPTION_POLICY,
            "reason": args.reason.strip(),
            "recordedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        try:
            exemption_path.write_text(
                json.dumps(marker, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        except OSError as exc:
            print(f"ERROR cannot record hook exemption {exemption_path}: {exc}", file=sys.stderr)
            return 2
        configured_result = subprocess.run(
            ["git", "-C", str(root), "config", "--get", "core.hooksPath"],
            capture_output=True,
            text=True,
            check=False,
        )
        configured = configured_result.stdout.strip() if configured_result.returncode == 0 else ""
        configured_matches = False
        if configured:
            configured_path = Path(configured)
            if not configured_path.is_absolute():
                configured_path = root / configured_path
            configured_matches = os.path.normcase(str(configured_path.resolve())) == os.path.normcase(
                str(hooks_path)
            )
        worktrees_result = subprocess.run(
            ["git", "-C", str(root), "worktree", "list", "--porcelain"],
            capture_output=True,
            text=True,
            check=False,
        )
        worktree_count = (
            sum(1 for line in worktrees_result.stdout.splitlines() if line.startswith("worktree "))
            if worktrees_result.returncode == 0
            else 0
        )
        shared_hook = worktree_count > 1
        removed_hook = False
        if not shared_hook and pre_commit.is_file():
            try:
                pre_commit.unlink()
            except OSError as exc:
                print(f"ERROR cannot remove installed hook {pre_commit}: {exc}", file=sys.stderr)
                return 2
            removed_hook = True
            try:
                hooks_path.rmdir()
            except OSError:
                pass
        if configured_matches and not shared_hook:
            unset = subprocess.run(
                ["git", "-C", str(root), "config", "--unset-all", "core.hooksPath"],
                capture_output=True,
                text=True,
                check=False,
            )
            if unset.returncode != 0:
                print(unset.stderr.strip() or "ERROR failed to unset core.hooksPath", file=sys.stderr)
                return 2
            print(f"Removed core.hooksPath for this worktree: {configured}")
        if removed_hook:
            print(f"Removed skill-managed pre-commit hook: {pre_commit}")
        print(f"EXEMPT pre-commit hook disabled by user for this worktree: {marker['reason']}")
        if shared_hook:
            print(
                f"Shared core.hooksPath detected across {worktree_count} worktrees; "
                "kept the shared hook and this worktree's marker makes it exit successfully."
            )
        elif pre_commit.is_file() and not removed_hook:
            print("Note: an installed hook at this worktree's path could not be associated with core.hooksPath; left intact.")
        return 0
    if exemption is not None:
        if args.check:
            print(f"EXEMPT pre-commit hook disabled by user for this worktree: {exemption['reason']}")
            return 0
        if not args.clear_exemption:
            print(
                "ERROR hook is disabled by user for this worktree; use --clear-exemption to re-enable it.",
                file=sys.stderr,
            )
            return 2
        try:
            exemption_path.unlink()
        except OSError as exc:
            print(f"ERROR cannot clear hook exemption {exemption_path}: {exc}", file=sys.stderr)
            return 2
        print("Cleared hook exemption for this worktree.")
    # Git for Windows shells cannot run a hook whose shebang contains CRLF.
    expected_hook = hook_source.read_bytes().replace(b"\r\n", b"\n")
    if args.check:
        problems: list[str] = []
        verification = subprocess.run(
            ["git", "-C", str(root), "config", "--get", "core.hooksPath"],
            capture_output=True,
            text=True,
            check=False,
        )
        configured = verification.stdout.strip() if verification.returncode == 0 else ""
        if not configured:
            problems.append("core.hooksPath is not set for this clone")
        else:
            configured_path = Path(configured)
            if not configured_path.is_absolute():
                configured_path = root / configured_path
            configured_hook = configured_path / "pre-commit"
            if not configured_hook.is_file():
                problems.append(f"hook missing: {configured_hook}")
            else:
                if configured_hook.read_bytes() != expected_hook:
                    problems.append("installed hook differs from the skill's current hook source")
                if os.name != "nt" and not (configured_hook.stat().st_mode & stat.S_IXUSR):
                    problems.append("installed hook is not executable")
        if problems:
            print("FAIL pre-commit hook is not ready:", file=sys.stderr)
            for problem in problems:
                print(f"- {problem}", file=sys.stderr)
            print("Run this script without --check to install or refresh the hook.", file=sys.stderr)
            return 1
        is_shared_path = os.path.normcase(str(configured_path.resolve())) != os.path.normcase(
            str(hooks_path.resolve())
        )
        if is_shared_path:
            print(f"PASS pre-commit hook is ready: shared core.hooksPath={configured_path.as_posix()}")
        else:
            print(f"PASS pre-commit hook is ready: core.hooksPath={hooks_path.as_posix()}")
        return 0
    configured_result = subprocess.run(
        ["git", "-C", str(root), "config", "--get", "core.hooksPath"],
        capture_output=True,
        text=True,
        check=False,
    )
    configured = configured_result.stdout.strip() if configured_result.returncode == 0 else ""
    if configured:
        configured_path = Path(configured)
        if not configured_path.is_absolute():
            configured_path = root / configured_path
        configured_hook = configured_path / "pre-commit"
        same_hook = False
        if configured_hook.is_file():
            try:
                same_hook = configured_hook.read_bytes().replace(b"\r\n", b"\n") == expected_hook
            except OSError:
                same_hook = False
        if same_hook:
            if os.name != "nt":
                configured_hook.chmod(
                    configured_hook.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
                )
            print(f"PASS pre-commit hook is ready: reused core.hooksPath={configured_path.as_posix()}")
            return 0
    hooks_path.mkdir(parents=True, exist_ok=True)
    pre_commit.write_bytes(expected_hook)
    if os.name != "nt":
        pre_commit.chmod(pre_commit.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    config = subprocess.run(
        ["git", "-C", str(root), "config", "core.hooksPath", hooks_path.as_posix()],
        capture_output=True,
        text=True,
        check=False,
    )
    if config.returncode != 0:
        print(config.stderr.strip() or "ERROR failed to set core.hooksPath", file=sys.stderr)
        return 2
    verification = subprocess.run(
        ["git", "-C", str(root), "config", "--get", "core.hooksPath"],
        capture_output=True,
        text=True,
        check=False,
    )
    if verification.returncode != 0 or verification.stdout.strip() != hooks_path.as_posix():
        print("ERROR core.hooksPath could not be verified", file=sys.stderr)
        return 2
    print(f"Installed pre-commit hook: core.hooksPath={hooks_path.as_posix()}")
    print("Run --check at every skill startup; install it in a fresh clone if the hook is missing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

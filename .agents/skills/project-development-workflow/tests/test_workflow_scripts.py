import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
TEMPLATE = SKILL / "assets" / "state.template.json"
PY = sys.executable
STATE_REL = Path(".agents/project-workflow/state.json")
CONFIG_REL = Path(".agents/project-workflow/config.json")


def run(args, cwd=None, check=False):
    p = subprocess.run(
        [str(arg) for arg in args],
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if check and p.returncode != 0:
        raise AssertionError(f"command failed rc={p.returncode}: {args}\n{p.stdout}\n{p.stderr}")
    return p


def git(repo, *args, check=True):
    p = run(["git", "-C", str(repo), *args])
    if check and p.returncode != 0:
        raise AssertionError(f"git failed: {args}\n{p.stdout}\n{p.stderr}")
    return p


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def config_data():
    return {
        "schemaVersion": 1,
        "project": "demo",
        "defaultBranch": "master",
        "projectsDir": "projects",
        "assignments": {"docIntegrator": "product-manager", "devIntegrator": "leader"},
    }


def init_repo(repo):
    repo.mkdir(parents=True, exist_ok=True)
    git(repo, "init", "-q", "-b", "master")
    git(repo, "config", "user.name", "Workflow Tester")
    git(repo, "config", "user.email", "tester@example.test")
    write(repo / "README.md", "# demo\n")
    write(repo / CONFIG_REL, json.dumps(config_data(), ensure_ascii=False, indent=2) + "\n")
    template_dst = repo / ".agents/skills/project-development-workflow/assets/state.template.json"
    template_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(TEMPLATE, template_dst)


def state_data():
    state = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    for field, value in config_data().items():
        if field in state:
            state[field] = value
    return state


class ScopeAndSyncTests(unittest.TestCase):
    def test_scope_config_mismatch_and_origin_head_hint(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            init_repo(repo)
            write(repo / STATE_REL, json.dumps(state_data(), ensure_ascii=False, indent=2))
            git(repo, "add", "README.md")
            git(repo, "commit", "-q", "-m", "base")
            write(repo / "README.md", "# changed\n")
            git(repo, "add", "README.md")
            checker = SCRIPTS / "check-branch-scope.py"
            p = run([PY, checker, "--repo", repo, "--staged"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

            state = state_data()
            state["projectsDir"] = "src"
            write(repo / STATE_REL, json.dumps(state, ensure_ascii=False, indent=2))
            p = run([PY, checker, "--repo", repo, "--staged"])
            self.assertEqual(p.returncode, 2)
            self.assertIn("state.json differs from config.json", p.stdout + p.stderr)
            state["projectsDir"] = "projects"
            write(repo / STATE_REL, json.dumps(state, ensure_ascii=False, indent=2))

            head = git(repo, "rev-parse", "HEAD").stdout.strip()
            git(repo, "update-ref", "refs/remotes/origin/release", head)
            git(repo, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/release")
            p = run([PY, checker, "--repo", repo, "--staged"])
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("git remote set-head origin -a", p.stdout + p.stderr)

    def test_sync_state_from_config_apply(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            init_repo(repo)
            git(repo, "add", "README.md", CONFIG_REL)
            git(repo, "commit", "-q", "-m", "base")
            state = state_data()
            state.update(
                {
                    "defaultBranch": "trunk",
                    "projectsDir": "old",
                    "assignments": {"docIntegrator": "leader", "devIntegrator": "leader"},
                    "currentStep": "S1",
                }
            )
            write(repo / STATE_REL, json.dumps(state, ensure_ascii=False, indent=2))
            script = SCRIPTS / "sync-state-from-config.py"
            p = run([PY, script, "--repo", repo])
            self.assertEqual(p.returncode, 1)
            self.assertIn("DIFF defaultBranch", p.stdout)
            p = run([PY, script, "--repo", repo, "--apply"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            updated = json.loads((repo / STATE_REL).read_text(encoding="utf-8"))
            self.assertEqual(updated["defaultBranch"], "master")
            self.assertEqual(updated["projectsDir"], "projects")
            self.assertEqual(updated["assignments"], config_data()["assignments"])
            self.assertEqual(updated["currentStep"], "S1")
            self.assertEqual(run([PY, script, "--repo", repo]).returncode, 0)


class ScopeMatrixTests(unittest.TestCase):
    @staticmethod
    def staged_check(repo, branch, path, content="matrix test\n"):
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        git(repo, "add", "--", path)
        p = run(
            [PY, SCRIPTS / "check-branch-scope.py", "--repo", repo, "--branch", branch, "--staged"]
        )
        git(repo, "reset", "-q", "HEAD", "--", path)
        return p

    def test_branch_scope_matrix(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            init_repo(repo)
            write(repo / STATE_REL, json.dumps(state_data(), ensure_ascii=False, indent=2))
            git(repo, "add", "README.md", CONFIG_REL)
            git(repo, "commit", "-q", "-m", "base")
            cases = [
                ("master", "preview/matrix.png", 0),
                ("master", ".gitee/PULL_REQUEST_TEMPLATE.md", 0),
                ("master", ".github/workflows/branch-scope.yml", 0),
                ("master", "documents/matrix.md", 1),
                ("master", "projects/matrix.md", 1),
                ("fun-matrix-owner", ".github/workflows/branch-scope.yml", 1),
                ("doc", "documents/matrix.md", 0),
                ("doc", "projects/matrix.md", 1),
                ("doc-prd", "documents/matrix.md", 0),
                ("arch", "projects/matrix.md", 0),
                ("arch-view", "documents/matrix.md", 1),
                ("dev-1.0.0", "projects/matrix.md", 0),
                ("dev-1.0.0", "documents/matrix.md", 1),
                ("fun-matrix-owner", "projects/matrix.md", 0),
                ("fix-matrix-owner", "projects/matrix.md", 0),
                ("int-doc-prd", "documents/matrix.md", 0),
                ("int-doc-prd", "projects/matrix.md", 1),
                ("int-fun-matrix-owner", "projects/matrix.md", 0),
                ("int-fun-matrix-owner", "documents/matrix.md", 1),
                ("v1.0.0", "documents/matrix.md", 0),
                ("v1.0.0", "projects/matrix.md", 0),
            ]
            for branch, path, expected in cases:
                with self.subTest(branch=branch, path=path):
                    p = self.staged_check(repo, branch, path)
                    self.assertEqual(p.returncode, expected, p.stdout + p.stderr)
            state_stage = self.staged_check(repo, "master", str(STATE_REL).replace("\\", "/"), json.dumps(state_data()))
            self.assertEqual(state_stage.returncode, 1, state_stage.stdout + state_stage.stderr)
            self.assertIn("local workflow state must not be committed", state_stage.stdout)

    def test_prepare_ci_state_from_config(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            init_repo(repo)
            git(repo, "add", "README.md", CONFIG_REL)
            git(repo, "commit", "-q", "-m", "base")
            self.assertFalse((repo / STATE_REL).exists())
            p = run([PY, SCRIPTS / "prepare-ci-state.py", "--repo", repo])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            state = json.loads((repo / STATE_REL).read_text(encoding="utf-8"))
            for field, value in config_data().items():
                if field in state:
                    self.assertEqual(state[field], value)
            self.assertEqual(state["currentStep"], "S0.1")
            self.assertEqual(state["notes"], ["CI 临时 state：从 config.json 填入共享字段；仅用于只读范围检查，不提交。"])

    def test_default_synced_exception_and_modified_default_file(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            init_repo(repo)
            write(repo / STATE_REL, json.dumps(state_data(), ensure_ascii=False, indent=2))
            write(repo / ".agents/project-workflow/.gitignore", "state.json\n")
            git(repo, "add", "README.md", CONFIG_REL, ".agents/project-workflow/.gitignore")
            git(repo, "commit", "-q", "-m", "base")
            base = git(repo, "rev-parse", "HEAD").stdout.strip()

            default_files = {
                ".gitee/PULL_REQUEST_TEMPLATE.md": "default template\n",
                "preview/demo.txt": "default preview\n",
            }
            for path, content in default_files.items():
                write(repo / path, content)
            git(repo, "add", ".gitee/PULL_REQUEST_TEMPLATE.md", "preview/demo.txt")
            git(repo, "commit", "-q", "-m", "default-owned files")

            git(repo, "switch", "-q", "-c", "fun-sync-test", base)
            for path, content in default_files.items():
                write(repo / path, content)
            git(repo, "add", ".gitee/PULL_REQUEST_TEMPLATE.md", "preview/demo.txt")
            git(repo, "commit", "-q", "-m", "sync default-owned files")
            p = run(
                [
                    PY,
                    SCRIPTS / "check-branch-scope.py",
                    "--repo",
                    repo,
                    "--branch",
                    "fun-sync-test",
                    "--base",
                    base,
                    "--head",
                    "HEAD",
                ]
            )
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("default_synced=2", p.stdout)

            write(repo / ".gitee/PULL_REQUEST_TEMPLATE.md", "modified template\n")
            git(repo, "add", ".gitee/PULL_REQUEST_TEMPLATE.md")
            p = run(
                [
                    PY,
                    SCRIPTS / "check-branch-scope.py",
                    "--repo",
                    repo,
                    "--branch",
                    "fun-sync-test",
                    "--staged",
                ]
            )
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            self.assertIn(".gitee/PULL_REQUEST_TEMPLATE.md (outside branch scope)", p.stdout)


class RecoverStateTests(unittest.TestCase):
    def test_recover_from_refs_and_tag(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            init_repo(repo)
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "S0.1 baseline")
            git(repo, "switch", "-q", "-c", "doc")
            write(repo / "documents/README.md", "# docs\n")
            git(repo, "add", "documents/README.md")
            git(repo, "commit", "-q", "-m", "S0.2 doc")
            git(repo, "switch", "-q", "master")
            git(repo, "switch", "-q", "-c", "arch")
            write(repo / "projects/README.md", "# architecture\n")
            git(repo, "add", "projects/README.md")
            git(repo, "commit", "-q", "-m", "S2.1 arch")
            git(repo, "branch", "dev-1.0.0", "arch")
            git(repo, "branch", "v1.0.0", "dev-1.0.0")
            git(repo, "tag", "v1.0.0", "v1.0.0")
            script = SCRIPTS / "recover-state.py"
            self.assertEqual(run([PY, script, "--repo", repo]).returncode, 2)
            p = run([PY, script, "--repo", repo, "--apply"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            state = json.loads((repo / STATE_REL).read_text(encoding="utf-8"))
            self.assertEqual(state["status"], "completed")
            self.assertIsNone(state["currentStep"])
            self.assertEqual(state["completedSteps"][-1], "S5.2")
            self.assertEqual(state["finalAcceptance"], {"code": "passed", "product": "passed"})
            self.assertEqual(run([PY, script, "--repo", repo]).returncode, 0)

            # Removing the tag means only the version branch remains as evidence.
            git(repo, "tag", "-d", "v1.0.0")
            p = run([PY, script, "--repo", repo])
            self.assertEqual(p.returncode, 1)
            self.assertIn("currentStep", p.stdout)
            self.assertEqual(run([PY, script, "--repo", repo, "--apply"]).returncode, 0)
            state = json.loads((repo / STATE_REL).read_text(encoding="utf-8"))
            self.assertEqual(state["status"], "active")
            self.assertEqual(state["currentStep"], "S5.2")

    def test_recover_preserves_confirmed_stage_prefix(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            init_repo(repo)
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "S0.1 baseline")
            git(repo, "switch", "-q", "-c", "doc")
            write(repo / "documents/README.md", "# docs\n")
            git(repo, "add", "documents/README.md")
            git(repo, "commit", "-q", "-m", "S0.2 doc")
            state = state_data()
            state.update(
                {
                    "currentStep": "S2.1",
                    "completedSteps": ["S0.1", "S0.2", "S1"],
                    "finalAcceptance": {"code": "pending", "product": "pending"},
                }
            )
            write(repo / STATE_REL, json.dumps(state, ensure_ascii=False, indent=2))
            p = run([PY, SCRIPTS / "recover-state.py", "--repo", repo])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("PASS state.json matches evidence", p.stdout)

    def test_empty_arch_branch_stops_at_s21(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            init_repo(repo)
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "S0.1 baseline")
            git(repo, "switch", "-q", "-c", "doc")
            write(repo / "documents/README.md", "# docs\n")
            git(repo, "add", "documents/README.md")
            git(repo, "commit", "-q", "-m", "S0.2 doc")
            git(repo, "switch", "-q", "master")
            git(repo, "branch", "arch")
            p = run([PY, SCRIPTS / "recover-state.py", "--repo", repo, "--apply"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            state = json.loads((repo / STATE_REL).read_text(encoding="utf-8"))
            self.assertEqual(state["currentStep"], "S2.1")
            self.assertEqual(state["completedSteps"], ["S0.1", "S0.2", "S1"])


class HookTests(unittest.TestCase):
    def test_invalid_exemption_marker_blocks_commit(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            init_repo(repo)
            git(repo, "add", "README.md", CONFIG_REL)
            git(repo, "commit", "-q", "-m", "base")
            scripts = repo / ".agents/skills/project-development-workflow/scripts"
            shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
            installer = scripts / "install-git-hooks.py"
            p = run([PY, installer, "--repo", repo])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            marker = repo / ".git/project-workflow-hook-exemption.json"
            write(marker, json.dumps({"policy": "disabled-by-user", "reason": ""}))
            write(repo / "out-of-scope.txt", "blocked\n")
            git(repo, "add", "out-of-scope.txt")
            p = run(["git", "-C", repo, "commit", "-q", "-m", "invalid marker"])
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("invalid hook exemption marker", p.stdout + p.stderr)
            write(marker, json.dumps({"policy": "disabled-by-user", "reason": "test marker"}))
            p = run(["git", "-C", repo, "commit", "-q", "-m", "valid marker"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_shared_worktree_exemption_and_clear_keep_shared_hooks_path(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "main"
            worktree = base / "linked"
            init_repo(repo)
            write(repo / STATE_REL, json.dumps(state_data(), ensure_ascii=False, indent=2))
            write(repo / ".agents/project-workflow/.gitignore", "state.json\n")
            scripts = repo / ".agents/skills/project-development-workflow/scripts"
            shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "base")
            installer = scripts / "install-git-hooks.py"
            self.assertEqual(run([PY, installer, "--repo", repo]).returncode, 0)
            git(repo, "worktree", "add", "-q", "-b", "fun-hook-wt", str(worktree))
            shutil.copy2(repo / STATE_REL, worktree / STATE_REL)
            hooks_before = git(worktree, "config", "--get", "core.hooksPath").stdout.strip()
            self.assertTrue(hooks_before)

            p = run([PY, installer, "--repo", worktree, "--check"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("shared core.hooksPath", p.stdout)
            p = run([PY, installer, "--repo", worktree, "--exempt", "--reason", "user requested"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("Shared core.hooksPath detected", p.stdout)
            self.assertEqual(run([PY, installer, "--repo", repo, "--check"]).returncode, 0)
            p = run([PY, installer, "--repo", worktree, "--check"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("EXEMPT", p.stdout)
            write(worktree / "bad-exempt.txt", "allowed while exempt\n")
            git(worktree, "add", "bad-exempt.txt")
            git(worktree, "commit", "-q", "-m", "exempt commit")

            p = run([PY, installer, "--repo", worktree, "--clear-exemption"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            hooks_after = git(worktree, "config", "--get", "core.hooksPath").stdout.strip()
            self.assertEqual(hooks_after, hooks_before, "clear-exemption overwrote the shared hooks path")
            p = run([PY, installer, "--repo", worktree, "--check"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            write(worktree / "bad-after-clear.txt", "must be blocked\n")
            git(worktree, "add", "bad-after-clear.txt")
            p = run(["git", "-C", worktree, "commit", "-q", "-m", "must fail"])
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("outside branch scope", p.stdout + p.stderr)


class GitHubProtectionTests(unittest.TestCase):
    def test_mock_gh_pass_and_force_push_fail(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "repo"
            init_repo(repo)
            state = state_data()
            write(repo / STATE_REL, json.dumps(state, ensure_ascii=False, indent=2))
            fake = base / "fake_gh.py"
            write(
                fake,
                """import json, sys
args = sys.argv[1:]
if args == ["api", "repos/acme/demo"]:
    print(json.dumps({"default_branch": "master", "private": True}))
elif args == ["api", "--paginate", "--slurp", "repos/acme/demo/branches"]:
    print(json.dumps([[{"name": "master", "protected": True},
                       {"name": "dev-1.0.0", "protected": True},
                       {"name": "arch", "protected": True},
                       {"name": "ruleset-ok", "protected": True},
                       {"name": "ruleset-force", "protected": True},
                       {"name": "combination", "protected": True}]]))
elif args == ["api", "repos/acme/demo/branches/master/protection"]:
    print(json.dumps({"allow_force_pushes": {"enabled": False},
                      "allow_deletions": {"enabled": False}}))
elif args == ["api", "repos/acme/demo/branches/dev-1.0.0/protection"]:
    print(json.dumps({"allow_force_pushes": {"enabled": True},
                      "allow_deletions": {"enabled": False}}))
elif args == ["api", "repos/acme/demo/rules/branches/master"]:
    print(json.dumps([]))
elif args == ["api", "repos/acme/demo/rules/branches/dev-1.0.0"]:
    print(json.dumps([]))
elif args == ["api", "repos/acme/demo/rules/branches/ruleset-ok"]:
    print(json.dumps([{"type": "deletion"}, {"type": "non_fast_forward"}]))
elif args == ["api", "repos/acme/demo/rules/branches/ruleset-force"]:
    print(json.dumps([{"type": "deletion"}]))
elif args == ["api", "repos/acme/demo/branches/combination/protection"]:
    print(json.dumps({"allow_force_pushes": {"enabled": True},
                      "allow_deletions": {"enabled": False}}))
elif args == ["api", "repos/acme/demo/rules/branches/combination"]:
    print(json.dumps([{"type": "non_fast_forward"}]))
else:
    sys.exit(64)
""",
            )
            if os.name == "nt":
                command = base / "gh.cmd"
                write(command, f'@echo off\r\n"{PY}" "{fake}" %*\r\n')
            else:
                command = base / "gh"
                write(command, f'#!/bin/sh\nexec "{PY}" "{fake}" "$@"\n')
                command.chmod(0o755)
            script = SCRIPTS / "check-github-branch-protection.py"
            p = run([PY, script, "--repo", "acme/demo", "--gh-cmd", command, "--branch", "master"], cwd=repo)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("force_push_allowed=false", p.stdout)
            self.assertIn("delete_allowed=false", p.stdout)
            self.assertIn("source=classic", p.stdout)
            self.assertNotIn("WARN GitHub details", p.stdout)
            p = run([PY, script, "--repo", "acme/demo", "--gh-cmd", command, "--branch", "dev-1.0.0"], cwd=repo)
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            self.assertIn("force_push_allowed=true", p.stdout)
            # Classic protection is unavailable (fake gh exits 64); Rulesets supply both restrictions.
            p = run([PY, script, "--repo", "acme/demo", "--gh-cmd", command, "--branch", "ruleset-ok"], cwd=repo)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("source=rulesets", p.stdout)
            self.assertIn("force_push_allowed=false", p.stdout)
            self.assertIn("delete_allowed=false", p.stdout)
            # Rulesets forbidding only deletion leave force push allowed: the script must fail.
            p = run([PY, script, "--repo", "acme/demo", "--gh-cmd", command, "--branch", "ruleset-force"], cwd=repo)
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            self.assertIn("source=rulesets", p.stdout)
            self.assertIn("force_push_allowed=true", p.stdout)
            # A ruleset can add a force-push restriction even when classic protection allows it.
            p = run([PY, script, "--repo", "acme/demo", "--gh-cmd", command, "--branch", "combination"], cwd=repo)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("source=classic+rulesets", p.stdout)
            self.assertIn("force_push_allowed=false", p.stdout)
            # protected=true but the classic-details request is unavailable: WARN, not a hard fail.
            p = run([PY, script, "--repo", "acme/demo", "--gh-cmd", command, "--branch", "arch"], cwd=repo)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("classic-protection details unavailable", p.stdout)
            self.assertIn("WARN GitHub details", p.stdout)
            p = run(
                [PY, script, "--repo", "acme/demo", "--gh-cmd", command, "--branch", "arch", "--require-details"],
                cwd=repo,
            )
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            self.assertIn("details=unavailable", p.stdout)


class DocsTests(unittest.TestCase):
    def test_platform_docs_are_linked_and_old_guidance_is_gone(self):
        refs = SKILL / "references"
        gitee = (refs / "gitee-cli.md").read_text(encoding="utf-8")
        github = (refs / "github-cli.md").read_text(encoding="utf-8")
        git_workflow = (refs / "git-workflow.md").read_text(encoding="utf-8")
        self.assertIn("refs/tags/v1.0.0", gitee)
        self.assertIn("target_commitish", gitee)
        self.assertNotIn("不额外为 Gitee", gitee)
        self.assertIn("check-github-branch-protection.py", github)
        self.assertNotIn("check-github-branch-protection.py", git_workflow)
        self.assertIn("github-cli.md#保护分支只读核验", git_workflow)

        files = list(refs.glob("*.md")) + [SKILL / "SKILL.md"]
        import re
        for path in files:
            text = path.read_text(encoding="utf-8")
            for match in re.finditer(r"\[[^\]]*\]\(([^)]+)\)", text):
                target = match.group(1).split("#", 1)[0]
                if not target or target.startswith(("http://", "https://")):
                    continue
                self.assertTrue((path.parent / target).resolve().is_file(), f"broken link in {path}: {target}")


if __name__ == "__main__":
    unittest.main()

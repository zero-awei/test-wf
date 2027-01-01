# Workflow skill regression tests

Run the offline regression tests from the repository root with standard-library unittest:

```text
python -m unittest discover -s .agents/skills/project-development-workflow/tests -v
```

On Windows, use `py -3` instead of `python` when needed.

## Coverage (12 tests)

- `config.json` / `state.json` mismatch detection and `sync-state-from-config.py --apply`;
- `prepare-ci-state.py` creates an ephemeral state from config when CI has no local state;
- branch-scope pass, config mismatch, `origin/HEAD` refresh hint, per-branch path matrix (`doc`, `arch`, `dev`, `fun`, `fix`, `int`, `v`, default), `.github/workflows/**` allowed on default branch only, `default_synced` preserved/modified files, and `state.json` rejection;
- `recover-state.py` from real Git branches/tags, tag evidence, empty `arch`, and preservation of confirmed progress;
- invalid hook-exemption marker blocks an actual `git commit`;
- linked worktree shared hook: `--check`, `--exempt`, actual exempt commit, `--clear-exemption` preserves the shared `core.hooksPath`, then out-of-scope commits are blocked again;
- GitHub protection script mock: classic PASS, force-push FAIL, ruleset-only PASS/FAIL, classic+rulesets combination, unavailable-detail WARN, and `--require-details` FAIL;
- platform documentation links and stale-guidance checks.

Tests create only temporary Git repositories. They do not push, call Gitee, GitHub, or the network.
The GitHub protection test uses a local fake `gh` command to validate parsing and decision logic.

The hook test executes a real `git commit` in a temporary repository. On Windows, Git for Windows provides the shell needed by the hook; a sandbox that blocks hook execution may need to run this suite with full local permission.

## Real GitHub validation (manual, 2026-12-31)

The automated suite stays offline. A separate manual validation was run with `gh 2.108.0`, logged in as `zero-awei`, against the public disposable repository `zero-awei/test-wf`:

- five test branches (`main`, `doc`, `arch`, `dev-1.0.0`, `v1.0.0`) started unprotected and the script correctly returned `FAIL protected=false`;
- after setting classic branch protection, all five branches returned `PASS` with `force_push_allowed=false delete_allowed=false`, and no detail-availability `WARN`;
- temporarily enabling `allow_force_pushes` and `allow_deletions` on a protected branch returned `FAIL ... force_push_allowed=true delete_allowed=true`;
- restoring strict protection returned all five branches to `PASS`.
- moving `v1.0.0` from classic protection to a Ruleset and removing its classic protection returned `PASS ... source=rulesets force_push_allowed=false delete_allowed=false`; removing the Ruleset's `non_fast_forward` rule returned `FAIL ... source=rulesets force_push_allowed=true`, and restoring it passed `--require-details`; the temporary Ruleset was deleted and the classic protection was restored.

GitHub Free private repositories reject classic branch protection and rulesets with HTTP 403; use a public repository or GitHub Pro for a live protection test. Live validation is kept outside `unittest` because it needs a logged-in `gh` and changes remote repository settings. The `test-wf` fixture is for protection checks only, not a full workflow run.

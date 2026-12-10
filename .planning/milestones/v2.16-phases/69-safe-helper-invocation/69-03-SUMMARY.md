---
phase: 69-safe-helper-invocation
plan: 03
subsystem: hook
tags: [hook, fail-closed, differential, python-startup, mutants]
requires:
  - phase: 69-01
    provides: "materialize_v215, PlantedRepo, hook_argv, spawn_hook, hook_python_call (reads the sh-wrapper shape), flag_problems"
provides:
  - "hooks.json sh exec-form wrapper: [ -f \"$1\" ] check, one-line recovery block (exit 2), exec python3 -E -s \"$1\" hook"
  - "test_hook_invocation_safe.py: HookFlags, HookPlanted, HookMissing, HookDifferential, HookPathSafety, HookResidual"
  - "test_gitguard.py _hooks_json_problems pins the wrapper; 7 new static mutants"
affects: [69-04, 69-05, 69-06, 71]
tech-stack:
  added: []
  patterns: ["two-sided differential against the literal d5acc19 hooks.json argv with per-side repos and path-token normalization", "start_outcome: cannot-start as an asserted outcome, not an uncaught FileNotFoundError"]
key-files:
  created:
    - plugins/vibe-check/scripts/test_hook_invocation_safe.py
  modified:
    - plugins/vibe-check/hooks/hooks.json
    - plugins/vibe-check/scripts/gitguard.py
    - plugins/vibe-check/scripts/test_gitguard.py
decisions:
  - "HOOK_SHELL_PIECES pins both full recovery commands (uninstall and install) in addition to the bare vibe-check@thejuran, so removing only one half is caught"
  - "HELP-01/HELP-02 left Pending in REQUIREMENTS.md: plans 69-04..06 still carry parts of both"
metrics:
  duration: "22 min"
  completed: 2026-11-30
  tasks: 2
  files: 4
---

# Phase 69 Plan 03: Hook sh wrapper, fail-closed missing script, 2.15.0 differential Summary

The git-safety hook now starts as `sh -c '<path check>; exec python3 -E -s "$1" hook' vibe-check-gitguard <root>/scripts/gitguard.py`: repository startup code cannot run through it, a missing script blocks with one out-of-session recovery line, and every present-script decision is byte-for-byte the 2.15.0 decision.

## Commits

| Task | Gate | Commit | Files |
|------|------|--------|-------|
| 1 | RED (`test(69-03)`) | fd4bc844 | test_hook_invocation_safe.py (new), test_gitguard.py |
| 2 | GREEN (`feat(69-03)`) | 771d8529 | hooks/hooks.json, scripts/gitguard.py (docstring only) |

`git diff --name-only fd4bc844~1..HEAD` lists exactly the four files in `files_modified`.

## Final block message (stderr, one line, exit 2)

```
vibe-check: the git-safety hook script is missing (<script path>), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code.
```

Written with `printf '%s\n'` (JSON source `'%s\\n'`), the path reaching the shell only as `$1`.

## Verification (observed)

- RED (on fd4bc844, unchanged hooks.json): `-k "HookFlags or HookPlanted or HookMissing or HookResidual or HooksJson"` → rc 1, 17 failed / 4 passed, 27 `AssertionError` lines, no ImportError/NameError/SyntaxError/FileNotFoundError. `-k must_not_differ` → 1 passed, 28 subtests passed. `test_gitguard.py -k "not HooksJson"` → 161 passed, 699 subtests. hooks.json and gitguard.py unchanged.
- GREEN: JSON shape check ok; `pytest test_hook_invocation_safe.py test_gitguard.py test_inline_python_isolated.py` → 186 passed, 775 subtests passed (rc 0); AST comparison against 7a7bb828 with docstrings blanked → identical (rc 0). `test_inline_python_isolated` EXPECTED_COUNTS unaffected.
- Full suite on the GREEN tree: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts` → 4894 passed, 3 skipped, 9196 subtests passed, rc 0 (12m51s). Scope is the scripts folder only, so the count is not comparable to 69-02's 5355 (different collection root); 69-02's CleanEnvDifferential and Inventory pins pass with this plan's changes in the tree.

### Differential

`HookDifferential.test_must_not_differ_from_2_15_0`: **28 cases** = 12 `HOOK_CASES` rows + 8 non-Bash guarded tools x (review agent, main session). Each side runs its literal hooks.json argv in its own fresh `_make_repo` repo with a clean env (no `GIT_*`, no `PYTHON*`); rc, stdout, stderr and block records are equal after replacing repo path and plugin root with tokens, and the candidate rc equals the row's expected rc. Passed on both the RED and GREEN commits.

`test_listed_differences_and_no_others`: exactly `startup-code` (old runs sitecustomize, new does not), `missing-script-message` (old `can't open file`, new recovery line, both rc 2), `python3-missing-notice` (old `cannot-start`, new 127, neither 2). Passes on GREEN.

### Static mutants (`_hooks_json_problems`)

All caught on the GREEN hooks.json: matcher without `Agent` (kept), `-E` removed, `-s` removed, `exit 2` → `exit 1`, `[ -f "$1" ]` → `[ -n "$1" ]`, `exec ` removed, path moved into the shell text (`plugin root spliced into the shell text`), recovery command removed. Plus one `TRUSTED_BYPASS_DENY` row: `python3 -E -s x/fixstage.py begin` still refused.

### Plugin validate

`claude plugin validate plugins/vibe-check` (command from 65-RELEASE-RECORD G9), run on the GREEN tree: hooks line shows `command sh ["-c", ... "vibe-check-gitguard","${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"]`, ends `✔ Validation passed`, rc 0.

### Pending for Phase 71

The in-session check of the block message (how Claude Code shows the exit-2 stderr to the model and user in a real session with the script missing) is NOT run here; it is pending for Phase 71 (69-06 live-check list).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Strengthened pin] Both recovery commands pinned**
- **Found during:** Task 1
- **Issue:** the plan's piece list pins `vibe-check@thejuran`, which would still be present if only the uninstall or only the install half were dropped.
- **Fix:** `HOOK_SHELL_PIECES` also holds `claude plugin uninstall vibe-check@thejuran` and `claude plugin install vibe-check@thejuran`; the plan's recovery-removed mutant still asserts the plan's named problem.
- **Cost if wrong:** one extra static problem line if the wording is ever changed; no runtime effect.
- **Files modified:** plugins/vibe-check/scripts/test_gitguard.py
- **Commit:** fd4bc844

Otherwise the plan executed as written.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register (T-69-11..16 mitigations implemented and tested as listed).

## Self-Check: PASSED

---
phase: 67-trusted-incremental-scope
plan: 03
subsystem: review-scope
tags: [scope-trust, wider-start, range-line, tdd, mutation-tests]
requires:
  - "67-02: _git, read_state, record_path, write_record, check, record, confirm --choice saved, run_cli, mutated_helper"
provides:
  - "scope_trust.py: wider_start, wider (seven facts), confirm --choice wider (widened|chosen), range_line (report and stop forms)"
  - "test_scope_trust.py: WiderRepo fixture kinds, cli_wider / cli_confirm_wider / cli_range_line, scenarios no_main_ref / gsd_empty_phase_start / confirm_wider_bound / confirm_wider_chosen, ancestor_use_problems lock, mutants 7-10"
affects: [67-04, 67-05, 67-06]
tech-stack:
  added: []
  patterns:
    - "main-branch detection: origin/HEAD target (only under refs/remotes/origin/), then MAIN_REFS; merge-base HEAD <ref>; equal to HEAD -> none"
    - "file counts are NUL entries of `git diff --name-only -z` (names never decoded)"
    - "ancestry lives in one function (_saved_on_branch), display only, AST-locked to callers wider/confirm"
key-files:
  created: []
  modified:
    - plugins/vibe-check/scripts/scope_trust.py
    - plugins/vibe-check/scripts/test_scope_trust.py
decisions:
  - "A GSD phase start equal to HEAD is no wider start (label none), so WIDER_START never equals HEAD in any mode"
  - "range-line --form stop is refused (REASON_ARGS) except for a default or GSD pass with a base: first-pass, PR and range modes never print a stop line (D-12)"
  - "range-line with an unreadable HEAD in stop form prints `STOP_LINE=No new changes since pass <N-1> (the compared range could not be read).` (report form as specified)"
  - "range ends: `a...b` splits on `...`, else `..`; an empty end is HEAD; an end starting with `-` is not resolved; the line prints `<a7>..<b7>` for both forms"
  - "wider/confirm --phase-start, range-line --base: non-empty values must be full 40/64 lowercase hex (carry_state._commit_sha), else REASON_ARGS"
metrics:
  duration: "~40 min"
  completed: 2026-11-20
  tasks: 2
  files: 2
---

# Phase 67 Plan 03: Wider start, skip counts and the effective-range line Summary

`scope_trust.py` now supplies every fact and line the owner sees: `wider` reports where a wider review would start (the phase start in GSD mode, otherwise the branch point with the main branch; never HEAD) and what the saved commit would skip; `confirm --choice wider` recomputes and binds that start, calling it `widened` only when it really reaches further back than the saved commit (else `chosen`) and writing nothing; `range-line` prints the fixed-wording `Reviewed: ...` line for every mode and basis, plus the `No new changes since pass N (compared ...)` stop line.

## Commits

| Gate | Commit | Subject |
|------|--------|---------|
| RED | `8609df34` | test(67-03): wider start, skip counts and range lines (RED) |
| GREEN | `a9662e2c` | feat(67-03): wider start, skip counts and the effective-range line |

No REFACTOR commit.

## What was built

- `_head`, `_present`, `_main_ref`, `_branch_point`, `wider_start(root, mode, phase_start)`: D-05/D-13 as in the behaviour block. GSD with an empty phase start takes the default-mode path.
- `_saved_on_branch(root, wider_sha, saved)`: the only place `is-ancestor` appears (two git calls: wider is an ancestor of saved, saved is an ancestor of HEAD). Docstring states it is display information and trust never rests on it. Called only from `wider` and the wider arm of `confirm`.
- `wider(...)`: argument check, then the seven lines; WIDER_FILES = `diff -z <wider>` entries; SKIP_COMMITS = `rev-list --count wider..saved`, SKIP_FILES = `diff -z wider saved` entries, both only when SAVED_ON_BRANCH=1.
- `confirm`: accepts `--choice wider`; same state check as `saved` (REASON_CHANGED), then REASON_NO_WIDER when no start; `basis = "widened" if reaches_back else "chosen"` where reaches_back = start != saved and on-branch.
- `range_line(...)`: closed-set validation, fixed fragments, SHORT=7 prefixes, DIFF_RANGE only for default/gsd report form.
- Module docstring: added the wider-start rule and the range-line argument rules (no printed line changed).
- `subprocess.run(` count stays 1; import set unchanged; `"head"` string absent.

## Tests (observed)

- RED (after `8609df34`): `-k "wider or range_line or mutant"` -> 74 failed, 20 passed; every failure `AssertionError` (none from import/collection). `-k "not wider and not range_line and not Wider and not RangeLine and not mutant"` -> 44 passed, 1 skipped. 67-02 mutants (`-k "mutant and not wider and not Wider"`) -> 7 passed.
- GREEN, `test_scope_trust.py` alone: 104 passed, 1 skipped (non-UTF-8 folder probe, macOS) on first run; after adding the stop-form rows, with `.github/scripts/test_stdlib_only.py`: 125 passed, 1 skipped, 102 subtests passed.
- `-k mutant` -> 11 passed (1-6, R, 7-10). `-k gsd_empty_phase_start` -> 5 passed. `-k "wider or range_line"` -> 53 passed.
- stdlib gate: `36 shipped .py files; third-party imports: none`, rc 0.
- `scope_trust.py range-line --root . --mode pr --pass 2` -> `RANGE_LINE=Reviewed: the whole pull request (pass 2, every change in it)`.
- Full offline suite (`pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`, local Mac, at a9662e2c): 4919 passed, 3 skipped, 7515 subtests passed in 657 s, rc 0 (53 more passes than 67-02's 4866).

### Mutation checks

| Mutant | Caught by |
|--------|-----------|
| 7: confirm --choice wider prints --saved | scenario_confirm_wider_bound (test_mutant_7) |
| 8: no main ref -> HEAD | scenario_no_main_ref (test_mutant_8) |
| 9: GSD empty phase start -> HEAD (pre-D-13) | scenario_gsd_empty_phase_start (WIDER_START != B0 and range source misses [3, 3]) |
| 10: always widened | scenario_confirm_wider_chosen (test_mutant_10) |
| ancestor lock: is-ancestor in another function / `_saved_on_branch` called from elsewhere | test_wider_ancestor_lock_trips (two snippets) |
| throwaway: drop `base == head` guard | on-main and never-HEAD rows: 6 failed |
| throwaway: drop `phase_start != head` | equal-to-head and never-HEAD rows: 6 failed |
| throwaway: stop line without reason | stop_with_reason: 3 failed |
| throwaway: stop form allowed for every mode | survived at first -> rows added (see deviation 2) -> 3 failed |

## Deviations from Plan

### Auto-fixed / adjusted

**1. [Rule 1 - stale test row] Removed the 67-02 row "choice wider (not yet)" from `test_confirm_bad_arguments_refuse`**
- **Found during:** Task 1
- **Issue:** the row pinned `confirm --choice wider` to REASON_ARGS, the pre-67-03 stub behaviour this plan replaces.
- **Fix:** row removed in the RED commit; the remaining bad-argument rows are unchanged.
- **Cost if wrong:** none; the wider choice is now covered by ConfirmWider.
- **Commit:** 8609df34

**2. [Rule 2 - guard without a test] Stop form refused outside a resumed default/GSD pass, with test rows**
- **Found during:** Task 2 throwaway mutation run
- **Issue:** the behaviour block does not define a stop line for first-pass, PR or range; the helper refuses them, but no row proved it (the mutant survived).
- **Fix:** three bad-argument rows (stop on first pass, in PR mode, in range mode); mutant now fails 3 tests.
- **Cost if wrong:** if prose ever wants a stop line for those modes, range-line refuses and the fence halts loudly rather than printing a wrong comparison.
- **Commit:** a9662e2c

**3. [Rule 2 - invariant] A GSD phase start equal to HEAD is no wider start**
- **Found during:** Task 1
- **Issue:** the behaviour row "gsd, phase_start = existing commit P -> (P, phase-start)" conflicts with "WIDER_START never equals HEAD" when P is HEAD.
- **Fix:** returns ("", "none"); row `test_wider_gsd_phase_start_equal_to_head_is_not_wider` and the never-HEAD sweep cover it.
- **Cost if wrong:** a GSD phase whose start commit is HEAD gets the "no wider start" prompt (saved or stop) instead of a no-op "wider" option.
- **Commit:** a9662e2c

**4. Extra coverage beyond the plan**
- WiderLocks (AST lock that `is-ancestor` lives only in `_saved_on_branch` and is called only from wider/confirm, plus two lock-trip snippets; `"head"` absent from code lines); confirm-wider then check is still unconfirmed (nothing written); committed-state shape facts (WIDER_FILES=2); range ends `a...b` and option-shaped ends; a tab in a file name in the `-z` count test.

## Known Stubs

None in the helper. Nothing in prose calls `wider`, `confirm --choice wider` or `range-line` yet (67-05, 67-06).

## Threat Flags

None beyond the plan's threat model. All new git calls are argv lists through `_git`; the origin/HEAD target is used only under `refs/remotes/origin/`; range ends starting with `-` are not resolved and resolution uses `--end-of-options`; diffs use `--no-ext-diff --no-textconv`; only short shas and counts are printed.

## TDD Gate Compliance

RED `8609df34` (`test(67-03)`) precedes GREEN `a9662e2c` (`feat(67-03)`).

## Self-Check: PASSED

- FOUND: plugins/vibe-check/scripts/scope_trust.py
- FOUND: plugins/vibe-check/scripts/test_scope_trust.py
- FOUND: commit 8609df34
- FOUND: commit a9662e2c
- No file deletions in either commit; only the two planned files changed

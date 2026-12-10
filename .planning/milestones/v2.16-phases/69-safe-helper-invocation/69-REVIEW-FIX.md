---
phase: 69-safe-helper-invocation
fixed_at: 2026-11-30
review_path: .planning/phases/69-safe-helper-invocation/69-REVIEW.md
iteration: 1
findings_in_scope: 4
fixed: 4
skipped: 0
rejected: 0
status: all_fixed
---

# Phase 69: Code Review Fix Report

**Fixed at:** 2026-11-30
**Source review:** .planning/phases/69-safe-helper-invocation/69-REVIEW.md
**Iteration:** 1
**Branch:** feat/v2.16-phase-69 (direct mode: commits made on the branch in the main checkout as the orchestrator directed; no worktree)

**Scope:** the orchestrator named four findings: CR-01, WR-01, IN-01, IN-02. WR-02, WR-03, SA-01 and SA-02 are out of scope and recorded by the orchestrator. WR-02 and WR-03 are also written into 69-REPLAY.md as residual 9 and pending live item (e).

**Summary:**
- Findings in scope: 4
- Fixed: 4 (each written test-first: RED shown, then GREEN)
- Skipped: 0
- Rejected: 0

## Fixed Issues

### CR-01: Git-safety hook fails open for review agents under a non-UTF-8 locale

**Files modified:** `plugins/vibe-check/hooks/hooks.json`, `plugins/vibe-check/scripts/test_hook_invocation_safe.py`, `plugins/vibe-check/scripts/test_gitguard.py`, `plugins/vibe-check/scripts/test_helper_invocation_safe.py`
**Commit:** adcc1b90
**Applied fix:** The hooks.json wrapper now runs `exec python3 -E -s -X utf8 "$1" hook`. gitguard.py is unchanged (`git diff --quiet bd6b532c HEAD -- gitguard.py` exits 0).

Tests:
- (a) Behavioural: `HookLocale` runs the live hook under `LC_ALL=ja_JP.eucJP` and is skipped only when that locale is not installed. Detection asks `python3 -I` for its preferred encoding and expects EUC-JP. The tests are:
  - the review agent's `git stash pop # é…`, sent as raw UTF-8 bytes, gives rc 2;
  - controls: an ASCII mutating command gives 2, a non-ASCII read-only command gives 0, and the main session gives 0;
  - a behavioural mutant: a hooks.json without `-X utf8` gives rc 0.
- (b) Static mutants:
  - `TestHooksJson::test_static_mutant_without_utf8_mode`. `HOOK_SHELL_PIECES` now pins `exec python3 -E -s -X utf8 "$1" hook`.
  - test_helper_invocation_safe.py gets `HOOK_OPTIONS` and `hook_flag_problems`. `WRAPPER_TEXT` is updated, the reader test has a no-`-X utf8` mutant, and the new `Inventory::test_live_hook_carries_the_hook_options` checks the live hook.
  - `HookFlags` expects `("-E", "-s", "-X", "utf8")`.
- (c) Differential: `LISTED_DIFFERENCES` gains `non-utf8-locale`. `HookDifferential::test_listed_difference_non_utf8_locale` shows 2.15.0 at rc 0 and the candidate at rc 2. In the 28 UTF-8 must-not-differ cases the two still match.

Results:
- RED, before the hooks.json change: 8 failed, all AssertionError.
- Mutation check: I removed `-X utf8` from hooks.json and the same 8 tests failed. After restoring it, all passed.
- Cross-check: both /opt/homebrew/bin/python3 and /usr/bin/python3 give rc 0 without the flag and rc 2 with it.

### WR-01: 05-state.md stop-line sentence does not fire for a helper that cannot run

**Files modified:** `plugins/vibe-check/phases/review/05-state.md`, `plugins/vibe-check/scripts/test_helper_consumers.py`
**Commit:** 2a848880
**Applied fix:** The sentence now reads: "If the fence prints no `STOP_LINE=` line (a `refused:` line, Python's `can't open file`, or nothing), STOP: the line could not be made, and the "No new changes" line is never written by hand." That adds 51 bytes. 69-05's sentences now total +529 bytes, still under the 900-byte budget.

Lock changes:
- The stop-line ruling fragment is now "If the fence prints no `STOP_LINE=` line".
- The house-form check (`tsbp.silent_fence_problems`, which asks for "neither a … line nor") is replaced for this ruling by `result_line_stop_holds`. That check requires the trigger, `STOP`, and no second ` nor ` condition.
- New test `D06NoBranch::test_stop_line_sentence_triggers_on_the_result_line_only` covers three mutants: the 69-05 wording, a refusal added as a second condition, and STOP removed.

RED: 3 failures, all AssertionError. GREEN: test_helper_consumers.py plus test_scope_bind_prose.py give 192 passed.

### IN-01: 06-config.md describes the config call in its old, notice-less form

**Files modified:** `plugins/vibe-check/phases/review/06-config.md`, `plugins/vibe-check/scripts/test_helper_invocation_safe.py`
**Commit:** c2fbff6b
**Applied fix:** Line 27 now points at the fence and gives its shape: `if [ -f "$CONFIG_PY" ]; then CONFIG_JSON=$(REPO_ROOT="…" python3 -E -s "$CONFIG_PY"); CONFIG_EXIT=$?; else CONFIG_JSON=""; CONFIG_EXIT=0; echo "<the notice line>" >&2; fi`. The `(4) DEGRADE` comment now reads "CONFIG_PY is empty or not a file; … the fence prints its notice line …". The heading now says "the `$CONFIG_PY`-empty-or-not-a-file arm". The change adds 81 bytes. The fence itself is unchanged, and the prose call is still the twelfth bound call, so `EXPECTED_COUNTS` is unchanged.

Lock: `config_description_problems`, plus the new `ConfigProse::test_descriptions_match_the_fence` and `::test_description_mutants_trip`. The mutants are the old call, the old comment and the old heading.

### IN-02: The bound-variable static lock accepts a `[ -f ]` check that does not gate the call

**Files modified:** `plugins/vibe-check/scripts/test_helper_invocation_safe.py`
**Commit:** 1fa057e5
**Applied fix:** `bound_var_guard_problems` now checks the last `[ -f "$VAR" ]` before the call. It must be joined to the call by `&&`, `; then`, or `|| { … exit …; }`, which is the scorer's halt shape. All 12 live sites pass.

New mutants in `BoundVar::test_static_mutants`:
- `semicolon`: `[ -f ]; python3`
- `or true`: `[ -f ] || true; python3`
- `if-semicolon`: `if true; then [ -f ]; python3`

Each one trips the lock; all three failed before the change. A scorer-shape positive case is pinned as accepted.

## Gate after the fixes (candidate 1fa057e5)

- Full suite: `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` gave **5419 passed, 3 skipped, 2 warnings, 10163 subtests passed in 1180.29s**, exit 0. That is 5410 plus 9 new tests. The 3 skips are the same macOS non-UTF-8 folder skips as before.
- Stdlib gate: 37 shipped .py files, no third-party imports.
- Replay: 170 compared, 0 differing. score.py sha256 is unchanged.
- Differentials (`-k differ`): 12 passed. Mutants: 63 passed, 166 subtests. D06: 18 passed.
- `claude plugin validate plugins/vibe-check` reports `✔ Validation passed`.
- Whole-file fingerprint hashes: none of the edited files is hash-pinned, and no hash moved.
- 69-REPLAY.md is updated with:
  - the new candidate and gate numbers;
  - intended difference 10 (CR-01) with its pinning tests;
  - residual 9 (WR-02);
  - pending live item (e) (WR-03);
  - an amendment to residual 5;
  - the byte deltas.

## Open item for the orchestrator (not fixed)

The four CR-01 locale tests use `skipUnless(ja_JP.eucJP installed)`, as directed. `.github/scripts/left_out_guard.py check-skips` needs the Linux runner's skip set to match `RECORDED_SKIPS` exactly, and that list is pinned. If ubuntu-24.04 does not have `ja_JP.eucJP`, these four skips will stop the Linux CI run. The options are:
- record the four skips (owner ruling D-20);
- install the locale on the runner (a workflow change);
- restructure the skip.

I made no change to the CI guard or the workflow.

---

_Fixed: 2026-11-30_
_Fixer: Claude (bm-code-fixer)_
_Iteration: 1_

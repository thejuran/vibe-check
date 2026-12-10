---
phase: 69-safe-helper-invocation
plan: 02
subsystem: instruction-files
tags: [python-startup, interpreter-flags, tree-wide-lock, differential, mutants]
requires:
  - phase: 69-01
    provides: "test_helper_invocation_safe.py inventory (all_calls, flag_problems, EXPECTED_COUNTS/TARGETS), PlantedRepo, materialize_v215, run_in"
provides:
  - "Every instruction-file helper call starts as `python3 -E -s` (91 calls, 19 files)"
  - "tier_a_calls() (contract for 69-05): the 79 `$VC_ROOT` calls, fence and prose"
  - "EveryCallCarriesFlags tree lock, TierA refusal table (bash+zsh), Planted, Sibling, FlagMutants, CleanEnvDifferential (37 pinned fences vs literal 2.15.0)"
affects: [69-03, 69-04, 69-05, 69-06, 71]
tech-stack:
  added: []
  patterns: ["differential selection judged on frozen commits only (d5acc19, 7a7bb828)", "mktemp names and plugin roots normalized to one token each before comparing"]
key-files:
  created: []
  modified:
    - plugins/vibe-check/scripts/test_helper_invocation_safe.py
    - plugins/vibe-check/phases/review/50-fix-loop.md
    - plugins/vibe-check/agents/fix.md
    - "(17 more instruction files, 15 more test files; full list below)"
decisions:
  - "Tier A refusal wording is Python's own `can't open file` line (exit 2, one stderr line, nothing on stdout); no per-site vibe-check text"
  - "`-I` breaks the two sibling importers on Python 3.9 as well as 3.14, so the `-I` mutant asserts ModuleNotFoundError on every version (no 3.11 branch)"
  - "Differential comparison treats each side's plugin root and each `mktemp .../vc.XXXXXX` name as one token; nothing else is normalized"
  - "Two prose digests re-pinned deliberately (agents/fix.md, 90-finalize.md fill rules): each differs from its old pin only by the flags"
metrics:
  duration: "~75 min"
  completed: 2026-11-30
  tasks: 2
  files: 36
---

# Phase 69 Plan 02: `-E -s` at every instruction-file helper call Summary

Every helper call in the 19 instruction files now starts as `python3 -E -s`, so a reviewed repository's `sitecustomize.py`, `usercustomize.py` or user-site code cannot run through vibe-check's helpers. A `$VC_ROOT` call whose root is empty or stale refuses in the same call with Python's one-line `can't open file` (exit 2) and runs nothing. A tree-wide lock, a per-site refusal table under bash and zsh, mutants for each flag, and a 37-fence differential against the literal 2.15.0 fences hold this in place.

## Commits

| Gate | Commit | Content |
|------|--------|---------|
| RED | `3aa297fb` | test(69-02): failing flag lock, Tier A table, Planted/Sibling/FlagMutants, clean-env differential (test file only) |
| GREEN | `f9a773f3` | feat(69-02): the sweep (19 instruction files) + needle moves + two digest re-pins, one commit |

RED observed (run, not inferred): `pytest ... -k "EveryCallCarriesFlags or TierA or Planted"` exit 1, 341 failed / 4 passed, 682 `AssertionError` lines, 0 import/name/syntax errors. `-k "materializer or Repro999_43 or Inventory or Sibling or static_mutants or must_not_differ or InterpreterFacts or selector or selection"`: 30 passed, 315 subtests. No instruction file in the RED commit (`git diff --quiet HEAD -- phases agents` exit 0).

## What was built

### Tests (test_helper_invocation_safe.py, now 38 tests, 799 subtests)

- `EveryCallCarriesFlags`: `flag_problems(instruction_calls()) == []`, every call's options exactly `("-E", "-s")`, and the call's own source text holds `python3 -E -s `. 91 calls (sum of EXPECTED_COUNTS minus the hook).
- `TierA`: `tier_a_calls()` is the single selector (79 calls: 76 fence + 3 prose); `test_selector_is_the_table` pins the count and shows a fence-only variant misses it. For every row and both shells, the call's own text (interpreter word through operand, extracted by `call_source`) run with `VC_ROOT=""` and with `VC_ROOT=<missing folder>` in a PlantedRepo: exit 2, empty stdout, exactly one stderr line holding `can't open file` and `/scripts/<name>.py`, no marker. 316 subtests.
- `Planted`: one call per distinct script (24 scripts: the 21 `$VC_ROOT` scripts + guard.py/config.py/score.py via `VARIABLE_SCRIPTS`), run as the site's interpreter + options + live script, stdin empty: no marker, no `ModuleNotFoundError`/`ImportError`.
- `Sibling`: the live 00-scope.md mode-1 `worktree_snap.py take` fence prints `REVIEWED_SNAPSHOT=<32 hex>`; the live 05-state-all.md statepath fence prints `STATE_FILE=.turingmind/state/format-53/by-mode/all/<12 hex>.json`; the 30-codex-collect.md fence runs `codex_translate.py` with no `ModuleNotFoundError` and prints the `codex-adversarial` object. Bash and zsh. Passed before and after the sweep.
- `FlagMutants`: from each Planted row's own options, removing `-E` lets `SITECUSTOMIZE_RAN` run, removing `-s` lets `USERCUSTOMIZE_SITE_RAN` run (24 rows each); `-I` in place of `-E -s` makes `worktree_snap.py` and `codex_translate.py` fail with `ModuleNotFoundError`; static mutants on 50-fix-loop.md (flags forced onto every call first): dropping ` -E -s` at one site, or `-I` at one site, gives exactly one `flag_problems` entry.
- `InterpreterFacts.test_control_env_encoding_override_is_ignored_under_the_flags`: `PYTHONIOENCODING=latin-1` gives latin-1 (`iso8859-1`) without flags and not under `-E -s`.
- `CleanEnvDifferential`: see the sample below. `test_selection_uses_frozen_commits_only` logs every blob lookup (only d5acc19 and 7a7bb828 are asked) and its mutant (working-tree hash of a scratch copy whose gitguard.py docstring changed) drops all three gitguard fences while the frozen selector keeps them.

### The sweep

`scratchpad/sweep.py` (outside the repo, refuses any path not in the 19-file list) applied the four exact substitutions: 91 replacements, per file exactly EXPECTED_COUNTS (minus the hook). `flag_problems` was empty afterwards, so no site needed a hand edit. `EXPECTED_COUNTS` and `EXPECTED_TARGETS` unchanged (91 + hook = 92; VC_ROOT 79, GUARD_PY 9, CONFIG_PY 2, SCORE_PY 1). `phases/shared/01-bootstrap.md` byte-identical to 7a7bb828; `git diff 7a7bb828 -- agents/fix.md` changes only `python3` call lines (resolver lines 22-23 untouched). No control flow, comment, `[ -n ]` check or sentence changed.

## Pinned differential sample (CleanEnvDifferential, 37 fences, each under bash and zsh)

Selected programmatically: live fences with an inventoried `$VC_ROOT` call, naming no `$GUARD_PY`/`$CONFIG_PY`/`$SCORE_PY`, whose text minus ` -E -s` is a d5acc19 fence of the same file, and whose every helper is one blob at d5acc19 and 7a7bb828. Fixture: a two-commit repo with fixed dates rebuilt at the same path for each side, `tsbp.clean_env()` without any `PYTHON*` variable. Exit codes read from a real run and checked against each fence's arms.

| File | Script (index) | rc | Arm / success literal |
|------|----------------|----|-----------------------|
| agents/fix.md | fixstage.py (0-4) | 0 | refusal (no finding.json; the fence's own refusal echo) |
| agents/fix.md | fixcheck.py (0) | 0 | refusal (attempt id `1` not 32 hex; `after-check exit 1`) |
| 01d-coverage.md | coverage_gate.py | 0 | success `"dispatch": ` |
| 30-codex-collect.md | codex_translate.py | 0 | success `"agent": "codex-adversarial"` |
| 02-chunk-plan.md | chunks.py | 0 | success `"chunk_total": 1` |
| 03-estimate-gate.md | chunks.py | 0 | success `"chunk_total": 1` |
| 05-state.md | gitsnap.py (+gitguard reset) | 0 | success `git-safety snapshot taken` |
| 10-triage.md | gitsnap.py (+gitguard reset) | 0 | success `git-safety snapshot taken` |
| 30-collect-score.md | gitsnap.py (+gitguard notices) | 0 | refusal (no before.json; `GIT STATE CHANGED`) |
| 30-collect-score.md | diff_ranges.py | 0 | success `{"src/a.py": [[2, 2]]}` |
| 40-render-all.md | coverage.py | 0 | success `"identity_ok": true` |
| 40-render-all.md | dedup.py | 0 | success `"occurrence_count": 1` |
| 50-fix-loop.md | batch_card.py (0, 1) | 1 | refusal (state `{}` malformed; fence `exit 1`) |
| 50-fix-loop.md | batch_card.py (2-7) | 0 | refusal (missing rows/state; fence echo arm) |
| 50-fix-loop.md | fixstage.py (0, 1) | 0 | success `fix preflight passed` |
| 50-fix-loop.md | fixstage.py (2-6) | 0 | refusal |
| 50-fix-loop.md | fixcheck.py (0) | 0 | refusal |
| 90-finalize.md | batch_card.py (0) | 1 | refusal (fence `exit 1`) |
| 90-finalize.md | batch_card.py (1-4) | 0 | refusal |

Success-arm rows with exit 0 cover 8 distinct scripts (coverage_gate, codex_translate, chunks, gitsnap, diff_ranges, coverage, dedup, fixstage); the test requires at least 4. Two of the success literals (`git-safety snapshot taken`, `fix preflight passed`) are the fence's own success-arm echo, printed only when the helper exits 0. Listed differences (`LISTED_DIFFERENCES`, exactly three, on the 02-chunk-plan fence): planted `PYTHONPATH` sitecustomize, fake-HOME user site, and empty root (old side runs sitecustomize before Python's refusal; candidate only the refusal).

## Needle edits

| Test file | Edit |
|-----------|------|
| test_diff_ranges.py | fence-shape needle `python3 -E -s "$VC_ROOT/scripts/diff_ranges.py"` |
| test_git_safety_prose.py | reset-removal mutant string (would no longer match the live text) |
| test_cross_call_vars.py | line 1271 `fence_holding` guard needle |
| test_finalize_archive_prose.py | `ARCHIVE_CALL`, `CHECKED_LINE` regex, the four mutant builders on live text |
| test_fix_loop_card.py | `SUBSET_ROWS_LINE`, `PLAIN_ROWS_LINE`, `STEP_B_FENCE`; `FIX_MD_SHA256` re-pinned (agents/fix.md digest; with ` -E -s` removed the file hashes to the old pin) |
| test_finalize_card.py | the two synthetic argv-mutant lines moved to the `-E -s` form (still flagged); `FILL_RULES_SHA256` re-pinned (with ` -E -s` removed the fill-rules text hashes to the 2.14.1 digest, recorded in the comment) |
| test_statepath.py | `MIGRATION` |
| test_lane_gating.py | `INVOCATION` |
| test_pasted_name_guard.py | `readers()` guard needle |
| test_resolver.py | `FIXSTAGE_INV`, `FIXCHECK_INV`, the guard-call count needle (count re-derived from agents/fix.md: still 2) |
| test_scope_bind_prose.py | `HELPER_LINE_NEEDLE` only (`git diff 7a7bb828 --stat`: 1 line) |
| test_scope_trust_prose.py | `RECORD_LINE` |
| test_inline_python_isolated.py | docstring example, scan row `'python3 -E -s "$VC_ROOT/scripts/score.py"': 0` added (old row kept), shipped-script test runs `python3 -E -s`; `EXPECTED_COUNTS` unchanged |
| test_carry_writers.py | the three injected second-writer strings moved to the `-E -s` form (still caught) |
| test_fixcommit.py | `-E -s` retired-CLI mutant row added; the old row kept |

Deliberately unchanged:
- test_finalize_inputs.py:1384,1433: the 2.14.1 guard line (frozen old text).
- test_finalize_card.py `P7_FENCE_2141`: the 2.14.1 fence body (frozen).
- test_scope_bind_prose.py `OLD_*` constants and `V215_FILES` (d5acc19 side).
- test_helper_invocation_safe.py `OLD_*` needles and the scan self-test rows (frozen old side / synthetic forms).
- test_cross_call_vars.py:639 and :745: synthetic Markdown for the cross-call detector, not live prose; the detector reads variable names, not flags. Line 786 `[ -n "$CONFIG_PY" ]` split: unchanged prose (69-04).
- test_gitguard.py:41 `FIXSTAGE_BYPASS`: hook-input corpus string; file owned by 69-03.

Test files changed that are not in files_modified: none. The two built-string pins the grep did not find (`FIX_MD_SHA256`, `FILL_RULES_SHA256`) live in test_fix_loop_card.py and test_finalize_card.py, both already listed.

## Byte counts (19 instruction files)

| File | Before | After | Delta |
|------|-------:|------:|------:|
| agents/codex-adversarial.md | 26793 | 26799 | +6 |
| agents/fix.md | 25734 | 25788 | +54 |
| phases/deep-review/01d-coverage.md | 26024 | 26036 | +12 |
| phases/deep-review/2c-codex-kickoff.md | 18012 | 18024 | +12 |
| phases/deep-review/30-codex-collect.md | 13443 | 13449 | +6 |
| phases/review/00-scope-all.md | 21326 | 21344 | +18 |
| phases/review/00-scope.md | 27488 | 27530 | +42 |
| phases/review/02-chunk-plan.md | 13075 | 13081 | +6 |
| phases/review/03-estimate-gate.md | 21150 | 21156 | +6 |
| phases/review/05-state-all.md | 7920 | 7932 | +12 |
| phases/review/05-state.md | 33023 | 33089 | +66 |
| phases/review/06-config.md | 16487 | 16499 | +12 |
| phases/review/10-triage.md | 7110 | 7122 | +12 |
| phases/review/30-collect-score.md | 50000 | 50048 | +48 |
| phases/review/40-render-all.md | 17653 | 17671 | +18 |
| phases/review/40-render.md | 26090 | 26096 | +6 |
| phases/review/45-persist.md | 12254 | 12266 | +12 |
| phases/review/50-fix-loop.md | 63177 | 63297 | +120 |
| phases/shared/90-finalize.md | 51905 | 51983 | +78 |
| **Total** | 478664 | 479210 | **+546** (91 x 6) |

Per review path (footprint.py `MODE_PATHS`, 3aa297fb -> f9a773f3): review-plain 224,637 -> 224,835 (+198, +0.09%); review-all 322,956 -> 323,214 (+258, +0.08%); deep-plain 301,928 -> 302,156 (+228, +0.08%); deep-all 400,247 -> 400,535 (+288, +0.07%); finalize 154,745 -> 154,943 (+198, +0.13%); fix-loop 287,814 -> 288,132 (+318, +0.11%).

## Verification (run, observed)

- Task 2 verify command: the six named test files after the digest fix pass (helper module alone: 38 passed, 799 subtests); `grep -rhoE 'python3 "\$(VC_ROOT/scripts/|GUARD_PY|CONFIG_PY|SCORE_PY)' phases agents | wc -l` -> 0; `grep -rhoF 'python3 -E -s "$' phases agents | wc -l` -> 91 (= 92 - hook); `git diff --quiet 7a7bb828 -- phases/shared/01-bootstrap.md` exit 0.
- `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` -> `37 shipped .py files; third-party imports: none`.
- Full suite, first run after the sweep (main checkout): `3 failed, 5352 passed, 3 skipped` - the three failures were the two digest pins above (`test_fill_rules_unchanged`, `test_fix_md_unchanged`, `test_fix_md_pin`), re-pinned in the GREEN commit; their two files then: 257 passed.
- Full suite on the GREEN commit: `5355 passed, 3 skipped, 2 warnings, 9426 subtests passed in 997.72s`, exit 0 (main checkout, `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`). Baseline 5317 + this phase's 38 tests in test_helper_invocation_safe.py = 5355.
- Skip set: the same three non-UTF-8 folder probes as the 69-01 baseline (test_closeout_fresh.py:1630, :1638, test_scope_trust.py:1204).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Encoding fact compared codec spellings**
- **Found during:** Task 1 (first run)
- **Issue:** `sys.stdout.encoding` reports `iso8859-1` for `PYTHONIOENCODING=latin-1`, so a string compare failed.
- **Fix:** compare `codecs.lookup(...).name` on both sides.
- **Cost if wrong:** none; the fact is still two-sided (latin-1 without flags, not latin-1 with them).
- **Files modified:** test_helper_invocation_safe.py
- **Commit:** 3aa297fb

**2. [Rule 1 - Bug] Two-equal-failures mutant used a shell syntax error**
- **Found during:** Task 2 (Task 2 verify run)
- **Issue:** leaving `<range source>` unfilled made both shells print a syntax error that quotes the fence line, which differs by the flags themselves, so the "two sides fail identically" premise did not hold after the sweep.
- **Fix:** the mutant now takes the 02-chunk-plan success row and leaves its input (`CHUNK_INPUT_JSON`) empty on both sides; the test asserts the two sides are equal, exit non-zero, and that `differential_problems` reports the pinned-exit and success-literal problems and no "differs" problem; the filled row still gives none.
- **Cost if wrong:** the mutant would only cover input-level failures, not placeholder-level ones; the per-row pinned exit codes still catch a placeholder that stops filling.
- **Files modified:** test_helper_invocation_safe.py
- **Commit:** f9a773f3

**3. [Rule 3 - Blocking] mktemp names normalized in the differential**
- **Found during:** Task 1
- **Issue:** 6 sampled fences print `mktemp` file names (`.../vc.XXXXXX`), random per run, so stdout could never be byte-equal.
- **Fix:** `run_diff_side` replaces each `/vc.<6 chars>` name with one token, as it does for the plugin root; both sides run at the same fixture paths so nothing else needs normalizing.
- **Cost if wrong:** a difference confined to a mktemp suffix would go unseen; the names are produced by the shell, not by a helper.
- **Files modified:** test_helper_invocation_safe.py
- **Commit:** 3aa297fb

**4. [Rule 3 - Blocking] Two prose digests re-pinned**
- **Found during:** Task 2 (full suite)
- **Issue:** `FIX_MD_SHA256` (agents/fix.md) and `FILL_RULES_SHA256` (90-finalize.md fill rules) pin whole-text digests.
- **Fix:** re-pinned; each new text with ` -E -s` removed hashes exactly to the old pin (checked), recorded in the comments.
- **Cost if wrong:** none beyond these pins; any further edit still trips them.
- **Files modified:** test_fix_loop_card.py, test_finalize_card.py
- **Commit:** f9a773f3

## Assumption Drift (advisory)

**1. `-I` breaks sibling imports below 3.11 too**
- **Found during:** Task 1
- **Planned:** the `-I` mutant asserts ModuleNotFoundError on 3.11+ and "the opposite (the folder stays)" below 3.11.
- **Actual:** `/usr/bin/python3` 3.9.6 `-I worktree_snap.py` -> `ModuleNotFoundError: No module named 'diff_ranges'`, and `-I codex_translate.py` -> `No module named 'guard'`, same as 3.14. Isolated mode has left the script folder out of `sys.path` since 3.4; `-P` is the 3.11 flag.
- **Why:** the plan conflated `-I` with `-P`.
- **Cost if wrong:** none for CI (3.14); the test asserts the observed behavior on every version instead of a branch that would fail on 3.9.

**2. FlagMutants `-s` mutant fails before the sweep**
- **Found during:** Task 1
- **Planned:** not listed in either the fail or pass list.
- **Actual:** with no flags, the repo's `usercustomize.py` on `PYTHONPATH` shadows the user-site one, so `USERCUSTOMIZE_SITE_RAN` only appears once `-E` is present; the mutant passes after the sweep (it is a mutant of the flagged form).
- **Cost if wrong:** none; the mutant is exercised on the live flagged form from the GREEN commit on.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path, file access or schema change; T-69-05..08 mitigations are the tests above.

## TDD Gate Compliance

RED `test(69-02)` 3aa297fb precedes GREEN `feat(69-02)` f9a773f3. No refactor commit.

## Self-Check: PASSED

- FOUND: plugins/vibe-check/scripts/test_helper_invocation_safe.py (38 tests)
- FOUND: commits 3aa297fb (RED), f9a773f3 (GREEN)
- GREEN commit touches 35 files, all in files_modified; no deletions

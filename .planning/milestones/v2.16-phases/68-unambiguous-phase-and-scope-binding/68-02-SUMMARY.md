---
phase: 68-unambiguous-phase-and-scope-binding
plan: 02
subsystem: review-scope
tags: [phase-lookup, prose-fence, differential, wording, 999.39]
requires: ["68-01"]
provides:
  - "00-scope.md mode-4 lookup fence wired to scope_bind.py phase (quoted here-document id, column-0 body and terminator)"
  - "test_scope_bind_prose.py: LOOKUP_NEEDLE, new_lookup/old_lookup, heredoc_column_problems, SILENT_FENCE_SITES + silent_fence_problems, lookup_state_path_problems, wr01_problems, LookupFence, OnlyIntendedLookup, LookupFenceMutants, Wr01Lock"
affects: [68-04, 68-06, 68-07]
tech-stack:
  added: []
  patterns:
    - "typed text enters a fence only as the body of a quoted here-document read at statement level, passed as one argv value"
    - "tree-wide text lock: every <<'VC_TYPED_ opener under phases/ has its body line and terminator at column 0"
key-files:
  created: []
  modified:
    - plugins/vibe-check/phases/review/00-scope.md
    - plugins/vibe-check/phases/review/05-state.md
    - README.md
    - plugins/vibe-check/scripts/test_scope_bind_prose.py
    - plugins/vibe-check/scripts/test_pasted_name_guard.py
    - plugins/vibe-check/scripts/test_cross_call_vars.py
decisions:
  - "The newline per-character case at the 00-scope.md PHASE_DIR site now uses a real folder named with a newline (scope_bind.py prints a unique match raw); the head() injection it used no longer reaches the new fence"
  - "The unquoted-here-document mutant uses the payload x$(touch PWNED): the read runs with IFS empty, so tpng.DOLLAR's ${IFS} expands to nothing and runs touchPWNED instead"
metrics:
  duration: "~35 min"
  completed: 2026-11-29
  tasks: 2
  files: 6
---

# Phase 68 Plan 02: Wire the phase lookup fence Summary

The shipped `00-scope.md` GSD lookup now runs `scope_bind.py phase`, with the typed id carried in a quoted here-document whose body line and terminator sit at column 0. Through the real fence, duplicate names, ambiguous short ids, container names and bad ids stop with the helper's message before any state is read. Unique phases resolve the same way in the flat and milestone-nested layouts. A two-sided differential against the literal d5acc19 fence shows only the listed cases differ. The WR-01 wording in `05-state.md` and README now claims only what the checks enforce.

## Commits

| Task | Commit | Subject |
|------|--------|---------|
| 1 (RED) | d7312dfc | test(68-02): RED lookup fence journeys, differential and WR-01 lock |
| 2 (GREEN) | 4bfc44f8 | feat(68-02): lookup fence refuses ambiguous and container phase ids; correct the state-isolation wording |

## RED evidence (Task 1)

On d7312dfc, `-k "fence or both_layouts or only_intended_lookup or wr01"` gave 28 failed, 5 passed. All 28 failures were `AssertionError` (tallied from the `E` lines). The plan's verify printed `VERIFY=0`. `-k "materializer or repro_sa01"` gave 7 passed. The file has 0 skip markers. The commit touched no prose and did not change README. On the first draft, one failure was a `KeyError` (`keys["01-setup"]`). I changed it to `keys.get(...)` before committing, so the RED failure is an assertion.

## Differential against 2.15.0 (OnlyIntendedLookup)

Grid of 19 (layout, typed id) cases, each run on both fences in the same repo, comparing (rc, PHASE_DIR values, PHASE_ID values).

**MUST_NOT_DIFFER (8):** each must give identical results and resolve:
flat `01-setup`, flat `01`, flat `02`, nested `01-setup`, nested `01`, nested `02-db`, space `02` (`phases/02-my phase`), punctuation `02` (`milestones/v1.2_(a)-phases/02-x+y,z`).

**LISTED (11).** For each case, the d5acc19 fence must do what the "2.15.0 must" column says, and the new fence must give rc 1 with no `PHASE_DIR=` or `PHASE_ID=` line:

| Case | 2.15.0 must |
|------|-------------|
| duplicate `01-setup` | rc 0, exactly 1 non-empty value (which one is never asserted) |
| two-archives `01` | rc 0, empty value |
| flat `phases` | resolves `.planning/phases` |
| nested `milestones` | resolves `.planning/milestones` |
| nested `v1-phases` | resolves `.planning/milestones/v1-phases` |
| nested `v1` (prefix reaching a container) | resolves `.planning/milestones/v1-phases` |
| prefix `01` (ambiguous) | rc 0, empty value |
| flat `99` (no match) | rc 0, empty value |
| subfolder `research` (folder inside a phase) | resolves `.planning/phases/01-setup/research` |
| odd-milestone `03-x` (milestone not ending -phases) | resolves `.planning/milestones/v2.0/03-x` |
| flat `a/b` (invalid id) | rc 0, empty value |

`test_only_intended_lookup_list_is_exhaustive` asserts the two lists together cover the grid exactly once, with no overlap.

## Mutant table

| Mutant test | Change | What trips |
|-------------|--------|------------|
| test_mutant_find_restored_trips | helper line replaced by the literal d5acc19 `find ... fi` lines | duplicate journey reports "not refused" (real fence asserted refused first) |
| test_mutant_heredoc_unquoted_trips | `<<'VC_TYPED_PHASE_3d9c'` → `<<VC_TYPED_PHASE_3d9c` | `x$(touch PWNED)` creates the marker (live fence asserted to create none first) |
| test_mutant_wr01_old_sentence_restored_trips | new 05-state.md clause replaced by the old one; README parenthetical re-added | wr01_problems reports each |
| test_mutant_heredoc_terminator_indented_trips | 3 spaces before the terminator line | heredoc_column_problems reports it, and the extracted fence for `01` (flat) gives exactly `(0, "", "")`, the silent failure |
| test_mutant_silent_fence_stop_sentence_removed_trips | the one STOP sentence removed | silent_fence_problems reports 1 problem (live text gives 0) |
| test_mutant_lookup_fence_names_state_path_trips | a `cat .turingmind/state/...` line added to the fence | lookup_state_path_problems == ["lookup fence names .turingmind"] (live gives []) |

Vacuity checks: `test_heredoc_lock_reports_vacuity` and `test_lookup_state_path_lock_reports_vacuity`.

## Existing test lines changed (before → after)

- test_pasted_name_guard.py `TestPhaseDirGuard.setter`: `fence_holding(SCOPE_REL, "PHASE_DIR=$(find")` → `fence_holding(SCOPE_REL, LOOKUP_NEEDLE)`
- test_pasted_name_guard.py `TestPhaseIdPrinted`: same needle change
- test_pasted_name_guard.py `TestEachCharacterAtEachSite.site_case`: same needle change
- test_pasted_name_guard.py: added the module constant `LOOKUP_NEEDLE = 'scope_bind.py" phase'`
- test_cross_call_vars.py `test_x1_phase_dir`: same needle change, plus the module constant `LOOKUP_NEEDLE`
- **test_pasted_name_guard.py `site_case`, newline at the 00-scope.md PHASE_DIR site.** This test failed for a reason other than the needle:
  - Before: the `if char == "\n":` branch ran `FAKE_HEAD + body` in an empty repo. A `head()` function injected the value, because `find | head -1` could not carry a newline.
  - Problem: the new fence never calls `head`, so the dropped-`\n` mutant found no phase and did not trip.
  - After: the branch is removed and the newline case uses a real folder `.planning/phases/02-x\ny` like every other character. `scope_bind.py` prints a unique match raw, so the newline reaches the guard. Both the refusal test and the mutant test pass with their assertions unchanged.
  - The `FAKE_HEAD` constant was then unused, so I removed it.

No assertion changed or weakened. No test was deleted. `test_without_the_guard_the_cases_fail` and `test_x1_phase_dir_print_removed_trips` pass unchanged. `test_footprint.py` passed with no pin change.

## Verification run

- Task 2 verify step 1 (prose, pasted-name, cross-call, scope_args, footprint): 180 passed, 563 subtests.
- Task 2 verify step 2: ran every module the grep lists (26 modules) under `bash -s`. Result: 2433 passed, 1 skipped, 4005 subtests. The skip is the existing macOS non-UTF-8 folder-name skip (test_scope_trust.py:1204), which is in the baseline.
- `-k "both_layouts or only_intended_lookup or wr01 or mutant or heredoc_fence_lines or silent_fence"`: 12 passed, including test_mutant_lookup_fence_names_state_path_trips.
- Plan verification: `test_scope_trust_prose.py test_diff_ranges.py` gave 186 passed.
- Acceptance greps (counts in 00-scope.md unless another file is named):
  - `scope_bind.py" phase` 1; `PHASE_DIR=$(find` 0
  - `^<arg>$` 1; `^VC_TYPED_PHASE_3d9c$` 1; the indented opener line 1
  - `dedent` in test_scope_bind_prose.py: 0
  - `printf 'PHASE_DIR=%s` 1; `git diff d5acc19` has no `-` line holding "the phase folder path holds"
  - 05-state.md: old clause 0, "refused at lookup" 1
  - README.md: old parenthetical 0
  - `git diff --stat HEAD~1` on scope_bind.py and test_scope_bind.py: empty
- Both shells: `test_both_shells_resolve_the_fence_as_extracted` runs the extracted fence under `/bin/bash -s` and `/bin/zsh -f -s`. Each prints `PHASE_DIR=.planning/phases/01-setup`.
- Full suite on 4bfc44f8: `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` exited 0. Result: 5066 passed, 3 skipped, 7677 subtests in 574.62s.
  - The 3 skips are the baseline macOS non-UTF-8 folder-name skips (test_closeout_fresh.py x2, test_scope_trust.py x1).
  - The 2 warnings are the existing informational GridSummary lines from test_finalize_parity_grid.py.
  - Baseline after 68-01 was 5045 passed / 3 skipped; +21 tests from this plan, no new skip.
- REQUIREMENTS.md: BIND-01 and BIND-02 are left Pending, because 68-10 (the phase gate) also lists them.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Test bug] Unquoted-here-document mutant payload**
- **Found during:** Task 2
- **Issue:** The plan named `tpng.DOLLAR` (`x$(touch${IFS}PWNED)`) as the payload. `read` runs with `IFS=` as a prefix assignment, so in the unquoted-body mutant `${IFS}` expands to nothing and the shell runs `touchPWNED`, which does not exist. No marker appears, so the mutant could not trip.
- **Fix:** The mutant uses `x$(touch PWNED)`, the same payload 68-01's repro uses on the old fence. The live-fence payload test still covers DOLLAR, BACKTICK and QUOTE.
- **Cost if wrong:** none; the mutant now proves the quoted delimiter is what keeps the body inert.
- **Commit:** 4bfc44f8

**2. [Rule 3 - Blocking] Newline per-character case re-carried through a real folder.** Details are under "Existing test lines changed". Cost if wrong: on a filesystem that refuses a newline in a folder name, this subtest would error rather than skip. macOS APFS accepts it, and CI ran this suite on macOS in Phase 67.

### Interpretations recorded
- The both-layouts test checks prefix ids (`01`, `02`) as well as exact names. Equal STATE_FILE values across layouts are asserted for the shared folder name `01-setup`. `02` resolves to different folder names in the two fixtures (`02-auth`, `02-db`), so each is checked against its own expected path.
- I added `test_both_shells_resolve_the_fence_as_extracted` to cover the acceptance line requiring both `/bin/bash` and `/bin/zsh`. zsh runs with `-f`, so the developer's startup files are not read.
- The plan said to leave the containment paragraph after the fence untouched, so it still describes `$PHASE_DIR` as "CWD-relative (`find` output)". The helper's output is CWD-relative in the same way, so the instruction is still correct; only the word `find` is stale.

## Known Stubs

None in this plan. The `scope_bind.py` `range`, `pr` and `target-*` stubs from 68-01 are unchanged; 68-03 and 68-05 implement them.

## Threat Flags

None beyond the register. The mitigations for T-68-06, T-68-07, T-68-08, T-68-09 and T-68-09b are each covered by the test or mutant named above.

## TDD Gate Compliance

RED `test(68-02)` d7312dfc precedes GREEN `feat(68-02)` 4bfc44f8.

## Self-Check: PASSED

Files present: 00-scope.md, 05-state.md, README.md, test_scope_bind_prose.py, test_pasted_name_guard.py, test_cross_call_vars.py (all modified), 68-02-SUMMARY.md. Commits present: d7312dfc, 4bfc44f8, 9b3bf0db (STATE/ROADMAP).

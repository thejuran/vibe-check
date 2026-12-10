---
phase: 69-safe-helper-invocation
plan: 06
subsystem: docs-and-gate
tags: [readme, gate, replay, differential, records]
requires:
  - phase: 69-03
    provides: "hook wrapper, final block message, plugin-validate record"
  - phase: 69-05
    provides: "consumer classes, walk table, owner rulings, three silent-fence sentences"
provides:
  - "plugins/vibe-check/README.md (new) and a root README 'after 2.15.0' block, both carrying the owner's D-10 note word for word"
  - "test_helper_invocation_safe.py Readme lock: HELPER_SAFETY_NOTE over both files, drop and reword mutants per copy"
  - "69-REPLAY.md: the offline phase gate on candidate bd6b532c, the closed intended-difference list, residuals, pending live list"
  - "69-VALIDATION.md closed; dated outcome notes on ROADMAP 999.43 and 999.38"
affects: [70, 71]
tech-stack:
  added: []
  patterns: ["one constant locks the same note in two READMEs, mutated per copy"]
key-files:
  created:
    - plugins/vibe-check/README.md
    - .planning/phases/69-safe-helper-invocation/69-REPLAY.md
  modified:
    - README.md
    - plugins/vibe-check/scripts/test_helper_invocation_safe.py
    - .planning/phases/69-safe-helper-invocation/69-VALIDATION.md
    - .planning/ROADMAP.md
decisions:
  - "Intended-difference list kept at nine entries: the four extra 69-04 ids (guard-prose-missing, guard-prose-directory, guard-fence-missing, score-missing) fall inside entries 3, 4 and 5; the list names all 17 test-checked ids (3 helper, 11 bound-variable, 3 hook) plus the 69-05 sentences"
  - "Entry 4 corrected: three guard fences differ, not four; the agents/fix.md step-0 fence already refused on 2.15.0 and is a must-not-differ cell"
  - "Ambient PYTHONSAFEPATH has no dedicated fixture; recorded with a hand run (without flags sibling imports fail, with -E -s they work) and the flag lock"
metrics:
  duration: "~75 min"
  completed: 2026-11-30
  tasks: 3
  files: 6
---

# Phase 69 Plan 06: README note and phase gate record Summary

Both READMEs now carry the owner's helper-safety note word for word, held together by one locked constant. On candidate `bd6b532c` the offline phase gate passed in full: 5410 passed with the three baseline skips, stdlib 37, replay 170 compared / 0 differing. Every difference from 2.15.0 is on a closed list of nine entries, each with a test that pins it.

## Candidate

`bd6b532c90d762d1f697bfe83269561a0f463f40` (feat/v2.16-phase-69). Base d5acc19 (2.15.0), branch base 7a7bb828. Evidence class: OFFLINE.

## Commits

| Task | Commit | Content |
|------|--------|---------|
| 1 | `bd6b532c` | docs(69-06): helper safety note in both READMEs, locked to one constant (README.md, plugins/vibe-check/README.md, test_helper_invocation_safe.py) |
| 2 | none | 69-REPLAY.md (gitignored planning file) |
| 3 | none | 69-VALIDATION.md (gitignored); ROADMAP.md edited and **left uncommitted for the phase-close commit** |

RED for Task 1 (observed): before the files existed, `-k Readme` gave 7 failed (the plugin README did not exist, and the root block heading count was 0 instead of 1). GREEN: the Task 1 verify (four modules) gave 415 passed and 2338 subtests passed. Both greps passed, and `grep -c python3 plugins/vibe-check/README.md` printed 0. The tests that walk plugin files (carry_writers, footprint, resolver, score, cross_call_vars) gave 668 passed. `EXPECTED_COUNTS` and test_inline_python_isolated's counts are unchanged.

## Gate lines (bd6b532c, main checkout)

- Full suite (`pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`, scripts collection): **5410 passed, 3 skipped, 2 warnings, 10149 subtests passed in 1233.61s**, exit 0. Baseline 5317. The new tests are 62 + 7 + 7 + 17 = 93, so 5317 + 93 = 5410. The skip set is the same three non-UTF-8 folder probes as the baseline.
- Stdlib: `37 shipped .py files; third-party imports: none`.
- Replay vs d5acc19: 170 compared, **0 differing**. score.py sha256 is equal at d5acc19 and HEAD (`c6488729…`).
- Earlier differentials: closeout_fresh 3 passed / 397 subtests; scope_trust_prose 2 passed / 3 subtests; scope_bind_prose 7 passed. 68-REPLAY.md recorded 6 on dd4428f7, and its WR-03 amendment added the seventh test.
- Phase 69 differentials: 11 passed. Reproductions: 15 passed, 78 subtests. Mutants: 60 passed, 160 subtests. D-06: 17 passed, 284 subtests.
- `01-bootstrap.md` is byte-identical to 7a7bb828. The only non-test script that changed is gitguard.py, and its AST is equal to 7a7bb828 once docstrings are blanked.
- Plugin validate (re-run): `✔ Validation passed`. It gives one new advisory: the plugin README has no marketplace install line. That is carried to Phase 70, which expands that README.

## Intended differences: 9 entries, no other difference

There are 9 entries (17 test-checked ids plus the 69-05 sentences). The plan expected nine, and after reconciliation it is still nine. The orchestrator ruling on 69-04's four extra ids is applied: each one is listed inside entries 3, 4 and 5 with its pinning test. Entry 4 is worded precisely: three guard fences differ, not four. The full list, with the pinning tests (each confirmed to exist by `--collect-only`), is in 69-REPLAY.md section 7. It ends with "No other difference from 2.15.0 was found."

## Owner rulings: what you see when each helper cannot run (from 69-05)

| Step | What you see | Continue or stop | Differs from 2.15.0? | Proof |
|------|--------------|------------------|----------------------|-------|
| Any step whose fence branches on the helper (58 fences) | that fence's own stop or "could not" line plus Python's `can't open file` line; nothing is written | stops (or the step's existing documented skip) | No | `D06Branching` (both shells, two-sided) |
| Snapshot at the start of a pass (`worktree_snap.py take`) | no snapshot line; the pass continues | continues; nothing recorded as reviewed, next pass re-asks decisions near changed code | No | `test_take_then_collect_degrades_to_nothing_recorded` |
| Snapshot collection before scoring (`worktree_snap.py collect`) | none of its three lines | continues with all three values empty: decisions re-asked, Close out refuses until a later pass records what it reviewed | **Wording added**; behavior is the 2.15.0 fallback | `test_empty_collect_values_cannot_keep_a_decision`, `test_empty_collect_values_cannot_close_out` |
| "No new changes since pass N" stop line | nothing from the fence | **STOP**: the line is never written by hand | **Wording added** | sentence lock + house STOP check |
| `Reviewed:` line in the report | `Reviewed: range could not be read` | continues; nothing later trusts a range | No | `test_missing_range_line_cannot_vouch_for_a_range` |
| Recording how far this machine reviewed (`scope_trust.py record`) | no record line | continues; next pass asks where to start | **Wording added** | `test_missing_scope_record_cannot_start_the_next_pass_from_it` |
| Git-safety check after the agents | "GIT STATE CHANGED DURING THE REVIEW — pass halted (rc=2)" | stops | No (names the wrong cause; allowed by D-05) | BRANCH_ROWS row + `git-safety` lock |
| Three helper commands the prose names | Python's one refusal line | informational | No | Tier A + lock |

**Tier A wording:** at the 79 `$VC_ROOT` sites the refusal line is Python's own `can't open file '<root>/scripts/<name>.py'` text (exit 2, one stderr line). There is no per-site vibe-check text. This was the default and was surfaced to the owner at plan review.

## Pending live checks (Phase 71, none recorded as passing)

- (a) The hook's block message as seen in a real Claude Code session with the script missing.
- (b) The config notice reaching the user's screen, with no config-health warning for it.
- (c) The model running the new one-line prose guard commands and the scorer stop as written.
- (d) The model following the three silent-fence sentences from 69-05.

The Linux CI run on the pushed commit has not happened yet (nothing was pushed). It is the next step before `/bm:verify-work`.

## Records

- 69-VALIDATION.md: all 18 per-task rows are ✅ green with real test names, and the Wave 0 items are ticked. `nyquist_compliant: true` and `wave_0_complete: true`. The manual-only row is carried to Phase 71. One sign-off item is left unticked with a truthful note: the whole quick-run command takes longer than 120 s (four modules took 263 s), although single-class runs stay well under it.
- ROADMAP.md: one dated "Repaired in Phase 69 (offline evidence; live checks pending Phase 71)" paragraph was added to 999.43, and one dated line to 999.38 (R2-WR-01/02 repaired; R2-WR-03 stays carried). No backlog item was added (28 `### 999.` headings before and after). The Phase 69 checkbox is still unticked. STATE.md and REQUIREMENTS.md were unchanged during Task 3 (`shasum -c` OK).
- **Reminder: `.planning/ROADMAP.md` is edited but uncommitted. It goes in the phase-close commit.**
- Carried, out of scope: the deferred-items.md agents/fix.md sibling-fence cross-call issue (69-REPLAY.md residual 8). It was not fixed.
- D-03: no compatibility need for Python startup settings appeared, so no backlog item was filed.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Lock strength] Two extra Readme tests**
- **Found during:** Task 1
- **Issue:** The plan's four behaviors did not check that the note is a single paragraph, or that the plugin README holds no helper invocation. The action requires both.
- **Fix:** Added `test_note_is_one_paragraph_in_every_copy` and `test_plugin_readme_holds_no_helper_invocation` (7 Readme tests in all).
- **Cost if wrong:** These would only trip if Phase 70 splits the note or adds a helper command to the plugin README. Either case should be a deliberate re-pin.
- **Files modified:** test_helper_invocation_safe.py
- **Commit:** bd6b532c

## Assumption Drift (advisory)

**1. Intended-difference entry 4 covers three fences, not four**
- **Found during:** Task 2
- **Planned:** "The four guard fences with a directory-valued `$GUARD_PY`: refused."
- **Actual:** Three fences differ. The agents/fix.md step-0 fence already refused on 2.15.0 (69-01 drift 1, 69-04 drift 1). The entry also includes the guard-fence-missing id.
- **Cost if wrong:** None. Both directions are checked cell by cell by `BoundVarDifferential`.

**2. Phase 68 differential count is 7, not 6**
- **Found during:** Task 2
- **Planned:** "same counts as 68-REPLAY.md records".
- **Actual:** 68-REPLAY.md section 3 says 6 on dd4428f7. Its amended section 3.2 adds the WR-03 mutant test, so 7 is the merged Phase 68 count. Phase 69 did not change any `only_intended` test.
- **Cost if wrong:** Low. The test list is printed in 69-REPLAY.md section 2.

## Known Stubs

`plugins/vibe-check/README.md` is deliberately minimal: a title, one sentence and the note. Phase 70 (PKG) expands it around the note. The plugin validator's advisory about a missing install line belongs to that work.

## Threat Flags

None. T-69-28/29/30 are mitigated as the plan lists: the verbatim lock with mutants, the PENDING-only live section, and one constant checked across both files.

## TDD Gate Compliance

Task 1 was run test-first: the tests were RED (7 failed) before the README files existed. Per the plan's action, tests and files were committed together as one `docs(69-06)` commit, so there is no separate `test(...)` commit for this plan.

## Self-Check: PASSED

- FOUND: plugins/vibe-check/README.md, README.md block, Readme class (7 tests)
- FOUND: commit bd6b532c
- FOUND: 69-REPLAY.md (14 sections), 69-VALIDATION.md closed, ROADMAP notes (uncommitted)

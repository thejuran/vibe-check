---
phase: 67-trusted-incremental-scope
plan: 07
subsystem: phase gate / records
tags: [gate, replay, differential, records]
requires: ["67-01..67-06 (candidate 16fc0472)"]
provides:
  - "67-REPLAY.md: OFFLINE gate record on 16fc0472 (replay, both differentials, reproduction, mutants, nine intended differences, suite, skip set, changed files, live PENDING)"
  - "67-VALIDATION.md: per-task map closed from real runs; wave_0_complete true; sign-off"
  - "ROADMAP.md ### 999.27: 'Repaired in Phase 67' outcome note + 'Carried from Phase 67 research' note (uncommitted, for the phase-close commit)"
affects: [phase 67 verification, Phase 71 release gate (live check pending)]
tech-stack:
  added: []
  patterns: []
key-files:
  created:
    - .planning/phases/67-trusted-incremental-scope/67-REPLAY.md
  modified:
    - .planning/phases/67-trusted-incremental-scope/67-VALIDATION.md
    - .planning/ROADMAP.md
decisions:
  - "Phase 67 offline gate passed on 16fc0472: replay 170/0, Finalize differential unchanged, bind differential only the 3 listed cases, changed-file set exact, no unexplained difference"
  - "SCOPE-01/02 left Pending in REQUIREMENTS.md: the plan assigns that status change to verification/orchestrator, and the live prompt check is still pending"
metrics:
  duration: "~45 min (dominated by the 18 min full suite)"
  completed: 2026-11-20
  tasks: 2
  files: 3
---

# Phase 67 Plan 07: Phase gate and records Summary

**Verdict.** The offline phase gate passed on candidate `16fc0472`:
- full suite: 4977 passed, 3 skipped, exit 0;
- stdlib gate: 36 files, no third-party imports;
- scorer replay against 2.15.0: 170 runs compared, 0 differing;
- Finalize differential: unchanged;
- bind differential against literal d5acc19: only its three listed cases differ, checked in both directions;
- the 999.27 reproduction fails on 2.15.0 and is covered on the candidate, and all 39 mutant tests trip.

All of this is recorded in 67-REPLAY.md. The live prompt check is recorded as PENDING.

## Commits

None. The plan changes no code. The new `.planning/` files are gitignored. The `.planning/ROADMAP.md` edit is left uncommitted for the phase-close commit, as the plan directs.

## Gate results (observed on 16fc0472, 2026-11-20)

| Gate | Command (abbrev.) | Result |
|------|-------------------|--------|
| Full suite | `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` | 4977 passed, 3 skipped, 2 warnings (parity-grid summaries), 7566 subtests, 1100.54 s, EXIT=0 |
| Stdlib | `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` | 36 shipped .py files; third-party imports: none; rc 0 |
| Replay | `replay.py diff --base rev:d5acc19 ...` | 170 compared, 0 differing (0 allowed, 0 unallowed); score.py sha256 c6488729... identical on both sides |
| Byte identity | `git diff --quiet a2f86b71 HEAD -- score.py carry_state.py finalize_inputs.py worktree_snap.py closeout_fresh.py fixtures/future-schema.json` | rc 0 |
| Finalize differential | `test_closeout_fresh.py -k only_intended` | 3 passed, 397 subtests |
| Bind differential | `test_scope_trust_prose.py -k only_intended` | 2 passed |
| Reproduction | `-k "repro_999_27 or ancestor"` over both new files | 16 passed |
| CR-01 refusal reasons | `test_scope_trust.py -k "cr01_control and refusal_reason"` | 1 passed |
| Mutants | `-k mutant` | test_scope_trust.py 11 passed; test_scope_trust_prose.py 28 passed |
| Task 1 verify (combined -k) | as in the plan | 55 passed, 38 subtests, rc 0 |
| Per-task map rows | every row command in 67-VALIDATION.md | all passed; non_utf8 skips on macOS |
| Quick command | as in 67-VALIDATION.md, run alone | 176 passed, 1 skipped, 162 subtests, 51.92 s |
| Linux check | throwaway python:3.14 container, both new test files at 16fc0472 | 162 passed, 0 skipped, 154 subtests |
| Changed files | `git diff --name-only a2f86b71 HEAD` | 18 code/doc files = the expected set exactly; plus `.planning/ROADMAP.md` and `.planning/STATE.md` from the plans commit 903e2f32 only |

**Skip set.** All 3 macOS skips are "non-UTF-8 folder name refused":
- the 2 Phase 66 Linux-only tests in test_closeout_fresh.py;
- the 1 new probe in test_scope_trust.py, which the plan allows.

The phase adds exactly one skip call in total (static diff check), and that probe ran and passed in the Linux container. The full Linux suite and the CI left-out guard were not run here, because nothing was pushed. CI on the pushed branch is the real confirmation.

## Intended differences vs 2.15.0 (recorded in 67-REPLAY.md section 5, each with its pinning test)

1. Bind with no matching private copy: `SAVED_SHA=` / `SCOPE_STATUS=` instead of `LAST_REVIEWED_SHA=`. Default and GSD reviews then ask the owner; scripted runs stop.
2. Trusted resume: one extra `SCOPE_BASIS=trusted` line; same bound sha and same ranges.
3. Missing state file: same exit and the same final halt line; the first stderr line is the helper's reason.
4. PR and range, pass >= 2: steps 3-5 no longer apply.
5. The `Reviewed: ...` line on every report; the step-4 stop names the compared range.
6. Phase 4.5 `scope_trust.py record` writes `<git dir>/vibe-check/scope-trust/<sha256>.json`; the contract and both spines name it.
7. `diff_range` holds the canonical effective range; the schema is unchanged.
8. The changed existing-test expectations (the 67-05 before/after table, plus the test_worktree_snap.py harness hook and the stdlib pin 35 -> 36).
9. Unchanged: the five helpers and future-schema.json (byte-identical), scorer replay, the Finalize differential, CR-01 refusals with their per-class reason lines, and `FINALIZE_MODE=1` binds.

Unexplained differences: none.

## Records

- **67-VALIDATION.md.**
  - All 27 map rows are green from runs on 16fc0472. The Non-UTF-8 row is green on Linux and skipped on macOS by design.
  - Wave 0 and the sign-off items are ticked, with the latency measured at 51.92 s. `wave_0_complete: true`, `status: complete`.
  - The Manual-Only live row is left not run.
- **ROADMAP.md `### 999.27`.** Two dated paragraphs were added inside the entry: "Repaired in Phase 67 (offline evidence, 2026-11-20)" and "Carried from Phase 67 research (note only, 2026-11-20)".
  - The `### 999.` heading count is unchanged (25 vs 25 at HEAD).
  - The Phase 67 checkbox is still unticked, and STATE.md was not edited by this plan's tasks.
- **REQUIREMENTS.md.** Not changed. SCOPE-01 and SCOPE-02 stay Pending:
  - Task 2 explicitly says not to change requirement status (verification and the orchestrator own it).
  - SCOPE-01's prompt and SCOPE-02's live `Reviewed:` line still have their live check pending.
  - Against the phase success criteria, SC-1, SC-2 and SC-3 are met on offline evidence. Whether the milestone finish line needs the live check is the Phase 71 release-gate question.

## Deviations from Plan

**1. [Rule 2 - stronger evidence] Linux container run of the two new test files**
- **Found during:** Task 1
- **Issue:** the plan wants "on Linux nothing new may skip", but nothing was pushed, so no CI run exists.
- **Fix:** a static diff showed the phase adds exactly one skip call. A throwaway python:3.14 container run of test_scope_trust.py + test_scope_trust_prose.py at 16fc0472 gave 162 passed, 0 skipped. This is offline, costs nothing and changed no files. The temp clone was removed afterwards.
- **Cost if wrong:** none. CI is still recorded as the real confirmation.

**2. `-rs` added to the full-suite command** so the skip reasons are listed. Selection and results are unaffected.

**3. Wrapper exit codes not used as evidence.** In the per-row batch, the printed `rc=` came from `PIPESTATUS` after a command substitution, so it does not reflect pytest's exit. Pass/fail was taken from each pytest summary line, and the Task 1 pytest step was re-run on its own (rc 0).

## Assumption Drift (advisory)

None material.

## Owner items pending

- **Live prompt check** (67-VALIDATION.md Manual-Only): not run. It needs an owner-approved bounded proposal and belongs to the Phase 71 release gate.
- **CI.** The Linux full suite and the left-out guard on the pushed branch need to run before merge.
- **SCOPE-01/02 status.** These need flipping at verification or phase close.

## Known Stubs

None.

## Threat Flags

None. T-67-15 and T-67-16 are mitigated as planned:
- numbers are copied from command output on a named commit;
- the live result is marked PENDING;
- the intended-difference list is closed;
- the changed-file list was compared with the expected set;
- byte identity and replay 0-differing are recorded.

## Self-Check: PASSED

- FOUND: 67-REPLAY.md (contains OFFLINE, "runs differing", exactly 1 "Live evidence: PENDING")
- FOUND: 67-VALIDATION.md with `wave_0_complete: true`
- FOUND: ROADMAP.md 999.27 notes (1 each, inside the entry)
- No commits expected or made; `git status --porcelain -- plugins .github README.md docs` empty

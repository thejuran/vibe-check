---
phase: 67-trusted-incremental-scope
plan: 04
subsystem: review-persist / plugin contract
tags: [scope-trust, persist, contract, prose-fence]
requires: [67-02 scope_trust.py record/check, 67-03]
provides:
  - "45-persist.md record fence (advisory, after the state write)"
  - "00-contract.md + both spines name the one write outside .turingmind/"
  - "real-chain harness persists through the record fence"
  - "test_scope_trust_prose.py: persist_holds / contract_holds locks, bind() seam for 67-05"
affects: [67-05 (bind switches to the trust check; bind() body replaced), 67-06, 67-07]
tech-stack:
  added: []
  patterns: ["prose fence read from file and run in fresh bash -s", "lock returns problems + mutants"]
key-files:
  created:
    - plugins/vibe-check/scripts/test_scope_trust_prose.py
  modified:
    - plugins/vibe-check/phases/review/45-persist.md
    - plugins/vibe-check/phases/shared/00-contract.md
    - plugins/vibe-check/commands/review.md
    - plugins/vibe-check/commands/deep-review.md
    - plugins/vibe-check/scripts/test_worktree_snap.py
decisions:
  - "The record step is advisory: SCOPE_RECORD=not-written never fails a pass; the next pass asks instead (D-01, D-02)"
  - "The one write outside .turingmind/ is named in the contract as an exception bullet; the original WRITE-only rule sentence stays verbatim"
metrics:
  duration: "~45 min"
  completed: 2026-11-20
  tasks: 2
  files: 6
---

# Phase 67 Plan 04: Persist records the reviewed commit; contract names the write Summary

Phase 4.5 now runs `scope_trust.py record` right after the state write, through a fence the real-chain harness executes from the prose, and the plugin contract plus both command spines name the scope-trust record under `<git dir>/vibe-check/scope-trust/` as the single write outside `.turingmind/`. Nothing reads the record yet (the bind is still the 2.15.0 one).

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 | fa71685d | feat(67-04): record the reviewed commit at persist |
| 2 | 082439ee | docs(67-04): name the scope-trust record in the write contract |

## What changed

- `45-persist.md`: one bash fence after "Append to `state.passes`, write to state file." and before "Optional: snapshot this run":
  `python3 "$VC_ROOT/scripts/scope_trust.py" record --root "$(git rev-parse --show-toplevel)" --state "$STATE_FILE"`, followed by one paragraph (literal substitution of the printed `STATE_FILE=`; every route; after the state write, never before; "never fails the pass"; no hand edits of the private copy). The pass-entry key list is untouched.
- `00-contract.md`: original "**WRITE only to `.turingmind/`** ..." bullet unchanged; one new bullet directly after it naming `scripts/scope_trust.py`, `<git dir>/vibe-check/scope-trust/`, both writers (Phase 4.5, and Phase 0.5 on the owner's saved-start choice), "never a ref, object, index entry or config", and that deleting it only makes the next review ask.
- `commands/review.md` and `commands/deep-review.md`: identical write line "- Write only to `.turingmind/` (plus the one starting-point record `scope_trust.py` keeps inside the git directory); never write to `.planning/`."
- `test_worktree_snap.py`: new `_record(case, repo, state_path)` reads the record fence from 45-persist.md and runs it under `bash -s`, asserting rc 0 and `SCOPE_RECORD=written`; called from `_Chain.persist` and `_CommittedChain.save` (the latter writes pass-1 state for the PR/range chains without going through `persist`). `test_closeout_fresh.py` chains inherit it via `tws._Chain`.
- `test_scope_trust_prose.py` (new, 352 lines): `PersistRecordFence`, `LegitResumeChain`, `WriteContract`. `bind()` currently calls `scope_trust.py check` directly; 67-05 replaces its body with the real 05-state.md bind fence. `PersistRecordFence` calls `check()` (not `bind`), so it is independent of 67-05.

## Tests (observed)

- RED, Task 1: `test_scope_trust_prose.py` -> 9 failed (no record fence). GREEN after prose: 9 passed, 2 subtests.
- Task 1 verify: `test_scope_trust_prose.py test_worktree_snap.py test_cross_call_vars.py test_state_shape.py` -> all passed (183 passed for the three non-worktree files; test_worktree_snap.py 127 passed, 87 subtests, 0 skipped); `test_closeout_fresh.py -k "last_reviewed or Shape1 or Chain"` -> 4 passed.
- Skip count: test_worktree_snap.py at HEAD before this plan (copied out and run) -> 127 passed, 0 skipped; after -> 127 passed, 0 skipped.
- Other prose-pinning suites after Task 1: test_carry_state, test_carry_writers, test_decision_continuity, test_score, test_footprint, test_git_safety_prose, test_tracecheck -> 1054 passed. `docs/design/lean-v2.15/tools` + `.github/scripts` -> 475 passed (no size/step pin moved).
- RED, Task 2: `-k contract` -> 5 failed. GREEN: 5 passed, 6 subtests. test_pause_batching / test_footprint / test_git_safety_prose / test_tracecheck / test_statepath -> 201 passed.
- Acceptance greps: record call count 1; "never fails the pass" 1; `vibe-check/scope-trust` in contract 1; `scope_trust.py` in review.md 1; spine write lines identical (bash `diff` empty). `scope_trust.py` / `test_scope_trust.py` untouched by this plan's commits.
- stdlib gate: `36 shipped .py files; third-party imports: none`, rc 0.
- Full offline suite: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` -> 4933 passed, 3 skipped, 7523 subtests, exit 0 (806 s). 4919 before + 14 new tests; this plan added no skip (test_worktree_snap.py and test_scope_trust_prose.py both 0 skipped)

## Mutation checks

| Guard | Mutant | Result |
|-------|--------|--------|
| persist_record_holds | fence deleted | lock reports problems (in-file mutant test) |
| persist_record_holds | fence moved above the "Append to" sentence | lock reports problems |
| persist_record_holds | "never fails the pass" / "printed after `STATE_FILE=`" removed | lock reports problems (2 subtests) |
| persist_record_holds | extra command added to the fence | lock reports problems |
| chain harness `_record` | fence removed from 45-persist.md (throwaway edit) | 13 failed in TestRangeRoute + TestFallsBackTowardAsking |
| chain harness `_record` | fence reads `$STATE_FILEX` (record not written) | 13 failed |
| contract_holds | new bullet removed | problems |
| contract_holds | each needle (incl. the kept WRITE-only sentence) replaced | problems (4 subtests) |
| contract_holds | deep-review.md write line differs from review.md | problems |
| contract_holds | spine loses "never write to `.planning/`" or `scope_trust.py` | problems (2 subtests) |

The throwaway prose mutants were restored from a backup; `git diff` confirmed only the intended 6-line addition remained before commit.

## Deviations from Plan

### Auto-fixed / adjusted

**1. [Rule 2 - stronger lock] Extra persist mutants beyond the two named**
- **Found during:** Task 1
- **Issue:** the plan named two mutants (fence deleted, fence moved). The lock also checks the paragraph needles and that the fence holds only the record call; without mutants those checks would be unproven.
- **Fix:** added `mutant_rule_paragraph_dropped` and `mutant_extra_command_in_fence`.
- **Cost if wrong:** none; more tests, same lock.
- **Commit:** fa71685d

**2. [Rule 3 - fixture] Legit-resume / rerun chains drop ScopeRepo's uncommitted line-5 edit first**
- **Found during:** Task 1
- **Issue:** `ScopeRepo("head")` leaves an uncommitted edit to line 5, so `git diff <H1>` would include it and "exactly the new change" could not hold.
- **Fix:** `_clean_repo()` runs `git checkout -- f.txt` and asserts a clean tree before the chain starts. `test_scope_trust.py` is not edited.
- **Cost if wrong:** the dirty-tree resume case is not covered here; 67-05's chain tests and test_worktree_snap's uncommitted-block chains cover dirty trees.
- **Commit:** fa71685d

### Not routed through the record step (by design)

Other direct state writes in test_worktree_snap.py (TestCollectInternals, the collect differential rows, the m4/m5 mutant rows, `collect_printed`) are helper-level `worktree_snap.py` fixtures with no or a non-sha `head_sha` (`"x"`); they never model a persisted pass, so a record would be `not-written` and meaningless. Left unchanged.

## Notes for later plans

- 67-05: replace `bind()`'s body in test_scope_trust_prose.py with the real 05-state.md bind fence; `LegitResumeChain` goes through `bind`, `PersistRecordFence` does not.
- `.planning/ROADMAP.md`, `STATE.md` and `HANDOFF.json` are tracked in git here (not gitignored as the executor brief says); they were already modified before this plan and are left uncommitted.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register (T-67-03, T-67-01, T-67-11 mitigated as planned: the contract names the single path and writer; the lock pins the fence after the state write; the blocked-store test shows exit 0 with `not-written`).

## TDD Gate Compliance

Each task was run RED before GREEN (Task 1: 9 failed; Task 2: 5 failed), but by the plan's instruction tests and prose land in one commit per task, so there is no separate `test(...)` commit for 67-04.

## Self-Check: PASSED

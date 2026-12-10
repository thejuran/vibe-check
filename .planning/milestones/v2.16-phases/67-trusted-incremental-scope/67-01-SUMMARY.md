---
phase: 67-trusted-incremental-scope
plan: 01
subsystem: review-scope
tags: [scope-trust, reproduction, differential, incremental-review, tdd-red]
requires: []
provides:
  - "scope_trust.py CLI contract (constants, subcommands, exit codes, read_state)"
  - "test_scope_trust.py: d5acc19 materializer, ScopeRepo fixture, run_check(helper=), refusal_reason_problems(helper=)"
  - "999.27 reproduction on literal 2.15.0 (both shapes) + candidate RED set"
affects: [67-02, 67-03, 67-05]
tech-stack:
  added: []
  patterns: ["literal-old-side materializer (git show d5acc19)", "parity by reuse of carry_state refusal constants"]
key-files:
  created:
    - plugins/vibe-check/scripts/scope_trust.py
    - plugins/vibe-check/scripts/test_scope_trust.py
  modified:
    - .github/scripts/test_stdlib_only.py
decisions:
  - "scope_trust read_state also maps RecursionError (deeply nested JSON) to REASON_STATE_JSON so the helper never tracebacks"
  - "Old-side halt line and pass>=2 placeholder are frozen literal copies in test_scope_trust.py (not tdr.HEAD_SHA_HALT / tdr.INCR_PLACEHOLDER), so 67-05 prose edits cannot move the old side"
metrics:
  duration: "~25 min"
  completed: 2026-11-20
  tasks: 2
  files: 3
---

# Phase 67 Plan 01: 999.27 reproduction + scope_trust contract (RED) Summary

The 999.27 hole is now a committed fixture that runs on byte-identical 2.15.0 (`d5acc19`) code: the old bind fence accepts a saved `head_sha` equal to HEAD (or carried by a committed state file), and the pass >= 2 range source built from it drops the committed line-3 change; `scope_trust.py` lays down the contract, and its `check` still answers like 2.15.0, so the candidate assertions are red.

## Commit

| Task | Commit | Files |
|------|--------|-------|
| 1 + 2 (one `test(67-01)` commit, as the plan directs) | `b003e758` | scope_trust.py, test_scope_trust.py, .github/scripts/test_stdlib_only.py |

## What was built

- `plugins/vibe-check/scripts/scope_trust.py`: every contract constant (GIT_TIMEOUT, STORE_NAME, RECORD_VERSION, SHORT, EXIT_*, MODES, BASES, WIDER_LABELS, STATUSES, MAIN_REFS, REASON_ARGS/CHANGED/NO_WIDER), the `run(argv)` option loop with per-subcommand known options (unknown/duplicate option, missing value or missing/non-directory `--root` -> `refused: scope_trust arguments`, exit 2), `read_state` (missing/unreadable -> REASON_HEAD_SHA; non-UTF-8 or invalid JSON -> REASON_STATE_JSON; malformed -> the `state_reason` line), `check` (refusals, then `carry_state.last_head_sha`, then still prints `LAST_REVIEWED_SHA=` + `SCOPE_BASIS=trusted`). `record`, `confirm`, `wider`, `range_line` exist with final signatures and refuse every call. Imports only os, sys + carry_state for now (the docstring states the final import set).
- `plugins/vibe-check/scripts/test_scope_trust.py` (398 lines): `materialize_v215_review`, `ScopeRepo` (shapes `head` and `committed-state`), `run_check(..., helper=)`, `run_old_cli`, `run_old_bind`, `old_ranges`, `refusal_reason_problems(case, old_root, helper=)`.
- `.github/scripts/test_stdlib_only.py`: both pins 35 -> 36 and `assertIn(scripts/scope_trust.py)`.

## Tests (observed)

- Task 1 verify: stdlib gate printed `36 shipped .py files; third-party imports: none`; `pytest ... test_stdlib_only.py test_carry_state.py -k "stdlib or real_tree or ImportSet or NoWritePath"` -> 27 passed.
- Task 1 acceptance: `scope_trust.py bogus` -> stderr `refused: scope_trust arguments`, rc 2; `not json` -> `refused: state is not valid JSON` rc 2; `{}` -> `refused: malformed state: passes` rc 2; greps 1 / 1 / 0; carry_state.py and worktree_snap.py diff empty; `grep -c 35` on the stdlib test is 0.
- Task 2 green set: `-k "materializer or repro_999_27_old or ancestor or cr01_control"` -> 7 passed, 11 subtests passed, 0 skipped.
- Task 2 RED set: `-k repro_999_27_candidate` -> 2 failed, both `AssertionError: 0 != 3 : saved starting point was not reported unconfirmed: 'LAST_REVIEWED_SHA=...\nSCOPE_BASIS=trusted\n'` (assertion failures, not import/collection/fixture errors).
- `-k "cr01_control and refusal_reason"` -> 1 passed (four rows inside).
- Plan verification: `pytest test_diff_ranges.py test_carry_state.py .github/scripts` -> 473 passed, 483 subtests passed.
- Full offline suite (`pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`, local Mac): 2 failed, 4822 passed, 2 skipped, 7424 subtests passed in 645 s. The 2 failures are exactly the RED set below; the 2 skips are not from test_scope_trust.py (it has no skip).

### RED set (must turn green in 67-02)

- `test_scope_trust.py::Repro999_27::test_repro_999_27_candidate_head`
- `test_scope_trust.py::Repro999_27::test_repro_999_27_candidate_committed_state`

### Mutation checks (owner rule: every guard must trip)

Run against mutated copies of scope_trust.py via the `helper=` parameter (throwaway script, not committed):

| Mutant | Caught by |
|--------|-----------|
| every state refusal collapsed to REASON_HEAD_SHA (mutant R) | refusal_reason_problems: 6 problems |
| state read through `carry_state.read_json_file` | refusal_reason_problems: 12 problems |
| CR-01 skipped (raw head_sha printed) | cr01 non-sha control: all 5 bad values |
| missing file answered REASON_STATE_JSON | missing-state-file control |

## Deviations from Plan

### Auto-fixed / adjusted

**1. [Rule 2 - CLAUDE.md "no GSD metadata in product code"] Comments in scope_trust.py describe behaviour, not plan numbers**
- **Found during:** Task 1
- **Issue:** the plan's action text asked for the comments "skeleton (67-01): ... lands in 67-02" and "implemented in 67-02/67-03".
- **Fix:** written as "Answers as 2.15.0 does for now: the saved head_sha is not yet compared with a private copy ..." and "Not implemented yet: refuses every call."
- **Cost if wrong:** none functionally; a later plan grepping for the literal "67-02" comment would not find it.
- **Commit:** b003e758

**2. [Rule 1 - robustness] RecursionError on deeply nested JSON maps to REASON_STATE_JSON**
- **Found during:** Task 1
- **Issue:** the contract says "never a traceback"; 2.15.0's CLI tracebacks on that input.
- **Fix:** `read_state` catches `(ValueError, RecursionError)`. Not covered by a differential row (the old side has no defined answer).
- **Cost if wrong:** a parity row for deep nesting would differ (old traceback rc 1 vs candidate rc 2); no shipped behaviour depends on it.

**3. [Rule 3 - test robustness] Old-side needles frozen**
- **Found during:** Task 2
- **Issue:** the plan compares the missing-file halt with `tdr.HEAD_SHA_HALT` and substitutes `tdr.INCR_PLACEHOLDER`; both follow the working-tree prose that 67-05 edits, which would break an old-side test that must stay literal 2.15.0.
- **Fix:** `OLD_HEAD_SHA_HALT` and `OLD_INCR_PLACEHOLDER` are frozen copies, and the materializer asserts the halt text is in the materialized d5acc19 fence.
- **Cost if wrong:** none; the values equal today's tdr constants.

**4. Extra old-side check in the CR-01 non-sha control**
- The injection/non-sha subtests also run the literal 2.15.0 bind fence (rc 1, empty stdout, no `pwned` marker), not only the old CLI.

**5. Commit granularity**
- One commit for both tasks, as the plan's Task 2 action directs (`test(67-01): ...` containing both tasks' files), instead of per-task commits.

## Notes for the orchestrator

- The two RED tests will fail the offline suite (and CI) until 67-02 lands; do not push/PR this commit alone.
- In this fixture both shapes produce the same commit ids (fixed identity, same second), which is harmless.
- `.planning/` is not committed (gitignored; not force-added).

## Known Stubs

- `scope_trust.py` `record`, `confirm`, `wider`, `range_line` refuse every call and `check` never reports unconfirmed — intentional contract skeleton; 67-02 (check/record/confirm saved) and 67-03 (wider/range-line/confirm wider) implement them. Nothing calls the helper from prose yet.

## Threat Flags

None beyond the plan's threat model (no git calls, no writes yet).

## TDD Gate Compliance

RED commit `b003e758` (`test(67-01)`) present. GREEN is 67-02 by design (RED-only probe plan).

## Self-Check: PASSED

- FOUND: plugins/vibe-check/scripts/scope_trust.py
- FOUND: plugins/vibe-check/scripts/test_scope_trust.py
- FOUND: commit b003e758

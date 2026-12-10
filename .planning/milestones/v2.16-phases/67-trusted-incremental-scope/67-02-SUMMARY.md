---
phase: 67-trusted-incremental-scope
plan: 02
subsystem: review-scope
tags: [scope-trust, private-copy, git-dir, mutation-tests, tdd]
requires:
  - "67-01: scope_trust.py contract, ScopeRepo, run_check, refusal_reason_problems, materialize_v215_review"
provides:
  - "scope_trust.py: _git, record_path, read_record, write_record, check (trusted/unconfirmed), record, confirm --choice saved, NOTE_NOT_WRITTEN"
  - "test_scope_trust.py: run_cli, mutated_helper, REASON_COLLAPSE_OLD/NEW, import_problems / subprocess_problems / write_site_problems AST locks, named scenarios (legit_resume, confirm_once, two_keys, candidate, cr01)"
affects: [67-03, 67-04, 67-05]
tech-stack:
  added: []
  patterns:
    - "private copy under `git rev-parse --git-path vibe-check/scope-trust`, file = sha256(fsencode(state path)).json"
    - "atomic write: makedirs 0o700, mkstemp in the store, fsync, os.replace, temp removed in finally"
    - "AST locks written as source -> problems functions so a lock can be proven to trip on an appended snippet"
key-files:
  created: []
  modified:
    - plugins/vibe-check/scripts/scope_trust.py
    - plugins/vibe-check/scripts/test_scope_trust.py
decisions:
  - "read_record accepts only an int version equal to 1 (JSON true and \"1\" are no-record), so a record cannot pass on Python's True == 1"
  - "confirm refuses with REASON_ARGS when --choice is not saved (wider stays refused until 67-03), --mode is not default|gsd, or --state/--saved is missing; a non-hex --saved, a changed state or an absent commit is REASON_CHANGED"
  - "record prints the same stderr note as confirm (NOTE_NOT_WRITTEN constant) whenever it does not write, including an invalid state"
metrics:
  duration: "~45 min"
  completed: 2026-11-20
  tasks: 2
  files: 2
---

# Phase 67 Plan 02: Private copy and the trusted / unconfirmed decision Summary

`scope_trust.py check` now trusts a saved `head_sha` only when it equals a private copy kept under the repository's git directory for the same state file, which commits, PRs and clones never carry; anything else is unconfirmed (exit 3, `SAVED_SHA=` + `SCOPE_STATUS=no-record|mismatch`). `record` writes that copy from the state file's own last `head_sha`, and `confirm --choice saved` writes it when the owner chooses the saved commit. The 999.27 candidate tests from 67-01 are green with no edits to their assertions.

## Commits

| Gate | Commit | Subject |
|------|--------|---------|
| RED | `2932ca52` | test(67-02): trust core, AST locks and mutants (RED) |
| GREEN | `fc8247bf` | feat(67-02): private copy and the trusted / unconfirmed decision |

No REFACTOR commit (nothing to clean up after GREEN).

## What was built

- `_git(root, args)`: argv list `["git", "--no-optional-locks", "-c", "core.fsmonitor=false", ...]`, `stdin=DEVNULL`, `timeout=GIT_TIMEOUT`; returns stdout bytes or None (OSError, ValueError, timeout, non-zero exit). Never raises.
- `record_path(root, state_path)`: `rev-parse --git-path vibe-check/scope-trust`, `os.fsdecode` of the output, joined with root when relative; name = sha256 of `os.fsencode(state_path)` as given. None on any failure.
- `read_record(path)` and `write_record(path, sha)`: read fails closed to None; the write is atomic and is the only write site in the helper.
- `check`: `read_state` and `carry_state.last_head_sha` first (unchanged CR-01 order and reasons), then string equality with the record. A comment at the comparison says ancestry plays no part and an absent store is never a reason to trust.
- `record`: always exit 0; `SCOPE_RECORD=written`, or `not-written` plus `note: starting point not remembered (private copy could not be written)`.
- `confirm --choice saved`: requires `--saved` hex, equal to the state's current last `head_sha`, and `cat-file -e <saved>^{commit}`; then writes and prints `LAST_REVIEWED_SHA=` / `SCOPE_BASIS=confirmed` (a failed write still confirms, with the note).

## Tests (observed)

- RED run (after `2932ca52`, skeleton helper): 51 failures, all `AssertionError` (none from collection or import); the 67-01 green set (`-k "(materializer or repro_999_27_old or ancestor or cr01_control) and not mutant"`) 7 passed; `-k lock_trips` 4 passed.
- GREEN, `test_scope_trust.py` alone: 51 passed, 1 skipped (the non-UTF-8 folder probe; macOS refuses the name), 38 subtests passed.
- `-k repro_999_27_candidate` 2 passed; `-k mutant` 7 passed; `-k refusal_reason` 2 passed; `-k imports` 7 passed (3 locks + 4 lock_trips).
- Task 2 verify: `test_scope_trust.py test_carry_state.py .github/scripts/test_stdlib_only.py -x` passed; stdlib gate `36 shipped .py files; third-party imports: none`, rc 0.
- Plan verification `-k "scope_trust or HeadSha or incremental"` over test_scope_trust.py + test_diff_ranges.py: 65 passed, 1 skipped, 46 subtests passed.
- `git diff --stat a2f86b71 -- carry_state.py worktree_snap.py`: empty. `grep -c is-ancestor scope_trust.py`: 0.
- Full offline suite (`pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`, local Mac): 4866 passed, 3 skipped, 7451 subtests passed, 0 failed, rc 0, 668 s. Compared with 67-01's run (2 failed, 4822 passed, 2 skipped), the 2 RED tests are green, 44 tests were added, and the third skip is the new non-UTF-8 probe. The 2 warnings are the existing finalize parity grid summaries.

## Mutant table

Plan mutants (committed tests, each run against a mutated helper copy via `mutated_helper`):

| # | Mutation (anchor -> replacement) | Named scenario broken | Test |
|---|----------------------------------|-----------------------|------|
| 1 | record's `write_record(...)` -> `written = False` | legit_resume (check says no-record) | test_mutant_1_record_writes_nothing_breaks_legit_resume |
| 2 | `if recorded == saved:` -> `if True:` | 999.27 candidate binds the crafted sha | test_mutant_2_compare_always_true_binds_candidate |
| 3 | compare -> `merge-base --is-ancestor saved HEAD` succeeds | 999.27 candidate binds the crafted sha | test_mutant_3_ancestor_compare_binds_candidate |
| 4 | `carry_state.last_head_sha(state)` -> raw `passes[-1]["head_sha"]` | CR-01 control (exit 3 instead of 2) | test_mutant_4_raw_head_sha_breaks_cr01_control |
| 5 | key `sha256(fsencode(state_path))` -> constant | two-key isolation (B trusts A's record) | test_mutant_5_key_ignores_state_path_breaks_two_keys |
| 6 | confirm's `write_record(...)` -> `written = True` | confirm_once (asks again) | test_mutant_6_confirm_does_not_write_asks_twice |
| R | check's `return EXIT_REFUSED, "", reason` -> REASON_HEAD_SHA | refusal_reason_problems vs literal d5acc19 | test_mutant_r_refusal_reason_collapse |

AST lock trips (committed): `shell=True` string call and string argv without timeout -> `subprocess_problems`; `import shutil` -> `import_problems`; `open(..., "w")` + `os.replace` outside `write_record` -> `write_site_problems`.

Ad-hoc mutants (throwaway, helper restored and byte-compared afterwards):

| Mutation | Caught by |
|----------|-----------|
| version check removed | no_record_wording v2 + unusable-record rows (no version, true, "1") |
| version check `!= 1` only (accepts `true`) | unusable-record row "version true" |
| temp file not removed on failure | test_contract_failed_write_leaves_no_temp_file |
| store created without mode 0o700 | test_contract_writes_only_the_store |
| status always no-record | test_check_mismatch_when_record_holds_another_commit |
| confirm skips the state-changed check | test_confirm_saved_refuses_changed_or_unavailable |
| confirm skips `cat-file -e` | test_confirm_saved_refuses_changed_or_unavailable |
| record writes `git rev-parse HEAD` | test_record_outside_a_repo_is_not_written / test_record_reads_the_state_not_head |
| `--git-path` decoded with utf-8 "replace" | NOT caught on macOS: the only test that can see it (NonUtf8) skips here; it runs on Linux CI |

## Deviations from Plan

### Auto-fixed / adjusted

**1. [Rule 2 - stronger guard] The "no git call on refusal" row uses a fake `git` that leaves a marker, not an empty PATH**
- **Found during:** Task 1
- **Issue:** with an empty PATH the row only shows that refusal does not need git; it cannot show git was not called.
- **Fix:** PATH holds a fake `git` that touches a marker; the four refusal classes leave no marker, and a control row with a valid state does create it (so the fake really is reachable).
- **Cost if wrong:** none; it is strictly stronger than the plan's row.
- **Commit:** 2932ca52

**2. [Rule 1 - grep contract] Reworded two `--is-ancestor` mentions**
- **Found during:** Task 2
- **Issue:** acceptance requires `grep -c "is-ancestor" scope_trust.py` = 0, but the 67-01 module docstring already said "`merge-base --is-ancestor`", and the new comparison comment said it too.
- **Fix:** both now say "git's merge-base ancestor test". Meaning unchanged; no code consults ancestry.
- **Cost if wrong:** none functionally; a 67-03 grep for the docstring's old wording would not find it.
- **Commit:** fc8247bf

**3. Scenario functions return a list of problems, not a bool**
- The plan asks for scenarios "returning a bool"; they return `[]` when the scenario holds, so the non-mutant tests print what broke. Mutant tests assert the list is non-empty.

**4. Extra rows beyond the behaviour block**
- `read_record` rows for JSON `true`, `"1"`, uppercase sha, not-UTF-8 and empty file; confirm rows for uppercase `--saved`, bad mode and missing `--saved` (REASON_ARGS); a failed-write temp-file row; a record-reads-the-state-not-HEAD row (Pitfall 4).

**5. Lock-trip tests: 4 instead of the minimum 3** (shell=True and string-argv variants are separate tests).

## Known Stubs

- `wider`, `range_line` and `confirm --choice wider` still refuse with REASON_ARGS, as planned; 67-03 implements them. Nothing in prose calls the helper yet (67-04/67-05).

## Threat Flags

None beyond the plan's threat model. New surface is exactly T-67-03's: one write path under `<git dir>/vibe-check/scope-trust/`, covered by the writes-only-the-store test and the write-site lock.

## Notes for the orchestrator

- The `fsdecode` path on a non-UTF-8 repo folder is only exercised on Linux (CI). Local macOS runs skip it by design.
- Pitfall 6 (the "WRITE only to `.turingmind/`" contract line in 00-contract.md and the spines) is not touched here; the helper now writes under the git dir, so the contract amendment is required before prose calls `record` (67-04 and 67-07 plan it).

## TDD Gate Compliance

RED `2932ca52` (`test(67-02)`) precedes GREEN `fc8247bf` (`feat(67-02)`). The 67-01 RED pair turned green in the same GREEN commit.

## Self-Check: PASSED

- FOUND: plugins/vibe-check/scripts/scope_trust.py
- FOUND: plugins/vibe-check/scripts/test_scope_trust.py (1228 lines)
- FOUND: commit 2932ca52
- FOUND: commit fc8247bf
- No file deletions in either commit

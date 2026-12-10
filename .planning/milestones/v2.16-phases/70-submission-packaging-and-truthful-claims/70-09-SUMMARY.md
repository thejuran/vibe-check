---
phase: 70-submission-packaging-and-truthful-claims
plan: 09
subsystem: CI (offline-suite matrix, left-out/skip guard)
tags: [ci, python-matrix, skip-guard, recording-run, evidence]
requires:
  - "70-05 CI matrix ['3.11', '3.14'] and per-version RECORDED_SKIPS with 3.11 = None"
  - "70-01..70-08 finished tree on feat/v2.16-phase-70"
provides:
  - "RECORDED_SKIPS['3.11'] pinned from recording run 46578455989 (commit a9044a3e), with provenance comment"
  - "TestPinnedSkipList311 + PINNED_311 literals: 3.11 entry must be recorded, break mutants per version"
  - "both offline (3.11) and offline (3.14) green on 0352eb53 (run 46581958134)"
  - "FROZEN_BASE in test_helper_invocation_safe.py now ff91927d (reachable from main)"
affects:
  - "70-10 / phase verification (PKG-02, PKG-05 CI half)"
  - "main: red since 90019f7b until Phase 70 merges"
tech-stack:
  added: []
  patterns: ["recording run first, pin copied from OBSERVED-SKIP lines, then a green run on the pinned commit"]
key-files:
  created: []
  modified:
    - .github/scripts/left_out_guard.py
    - .github/scripts/test_left_out_guard.py
    - plugins/vibe-check/scripts/test_helper_invocation_safe.py
decisions:
  - "Carried the FROZEN_BASE fix in Phase 70 (orchestrator decision; reproduced gate failure inherited from Phase 69 merge 90019f7b)"
  - "3.11 skip set equals the 3.14 set (same two approved pairs), as observed, not assumed"
  - "timeout-minutes left at 20: longest observed job 12m51s, suite step at most 741.55s"
metrics:
  duration: "~90 min (2026-12-01T04:06Z to 05:35Z)"
  completed: 2026-12-01
  tasks: 2
  files: 3
---

# Phase 70 Plan 09: CI matrix recording run and 3.11 skip-set pin Summary

The offline suite now runs green in CI under both Python 3.11.18 and 3.14.10 on the same commit (`0352eb53`, run 46581958134). The 3.11 skip set was copied from that version's real recording run (46578455989). Along the way a stale Phase 69 test baseline was found: it had kept every CI run red, `main` included, since the Phase 69 merge, and it is now fixed.

## Local pre-push gate (Task 1, before the first push)

Plan start HEAD: `2b3737d55b2a45ce9a3350d159226287a60b58e7`.

- Stdlib gate `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check`: `37 shipped .py files; third-party imports: none`, exit 0.
- Full suite on the PATH `python3` (Python 3.14.5): `5557 passed, 3 skipped, 2 warnings, 10290 subtests passed in 1531.81s (0:25:31)`, exit 0. Skipped (macOS filesystem only; CI on Linux does not skip them):
  - `test_closeout_fresh.py::TestClearableNonUtf8Folder::test_non_utf8_folder_refuse_review_write`
  - `test_closeout_fresh.py::TestClearableNonUtf8Folder::test_non_utf8_folder_unchanged_writes`
  - `test_scope_trust.py::NonUtf8::test_non_utf8_folder_record_then_trusted`
  - all three with the reason "this filesystem refuses a non-UTF-8 folder name (OSError)"

### Local 3.11 venv against 3.14 venv

| venv | Python | pytest summary |
|---|---|---|
| v311 | `Python 3.11.14 (main, Feb  4 2026, 00:01:31) [Clang 21.1.4 ]` | `26 failed, 5557 passed, 3 skipped, 2 warnings, 10264 subtests passed in 1414.58s (0:23:34)` |
| v314 | `Python 3.14.5 (main, May 10 2026, 10:21:34) [Clang 21.0.0 (clang-2100.0.123.102)]` | `26 failed, 5557 passed, 3 skipped, 2 warnings, 10264 subtests passed in 1599.68s (0:26:39)` |

Both venvs had pytest 9.0.3 installed. The two venvs fail the same three test functions (the 26 failures include subtests). These are the known venv user-site tests, failing because a venv turns off the user site folder:
- `test_helper_invocation_safe.py::CleanEnvDifferential::test_listed_differences_and_no_others`
- `test_helper_invocation_safe.py::FlagMutants::test_mutant_without_dash_s`
- `test_helper_invocation_safe.py::Repro999_43::test_user_site_marker_is_reachable_on_this_interpreter`

The two failed-or-errored ID sets are identical (diff empty), and the two skipped sets are identical too (diff empty: the three non-UTF-8 skips above). There were no 3.11-only failures, so there was nothing to classify under rule (a) or (b).

This local run is evidence for the pre-push gate only. It is not the CI result.

### Rule-(a) test fixes

None. No test failed only on 3.11, locally or on CI.

### Repository settings

- `gh api repos/thejuran/vibe-check/branches/main/protection` returned `{"message":"Branch not protected", ... "status":"404"}`.
- `gh api repos/thejuran/vibe-check/rulesets` returned `[]`.
- No status check named `offline` is required, so the matrix check names need no setting change.

## CI runs

### Run 1: first push, stop rule fired

https://github.com/thejuran/vibe-check/actions/runs/46576570089 on `2b3737d55b2a45ce9a3350d159226287a60b58e7`

| Job | Python | Duration | Offline suite |
|---|---|---|---|
| offline (3.14) | 3.14.10 | 8m14s | `6 failed, 5547 passed, 2 skipped, 5 deselected, 2 warnings, 10230 subtests passed in 455.71s` |
| offline (3.11) | 3.11.18 | 9m56s | `6 failed, 5547 passed, 2 skipped, 5 deselected, 2 warnings, 10230 subtests passed in 571.75s` |

Both versions failed the same six tests with `git rev-parse 7a7bb828:plugins/vibe-check/scripts/fixstage.py failed (needs full history): fatal: invalid object name '7a7bb828'`. Because the 3.14 job was not green, the plan stopped. The orchestrator then decided to carry the fix (see Deviations).

### Run 2: recording run

https://github.com/thejuran/vibe-check/actions/runs/46578455989 on `a9044a3e9ae3de117d84f67bf4d6c9a73b6b3a98`. Runner image: ubuntu-24.04, version 20261111.635.

| Job | Python | Duration | Result |
|---|---|---|---|
| offline (3.14) | 3.14.10 | 12m51s | success; suite `5553 passed, 2 skipped, 5 deselected, 2 warnings, 10309 subtests passed in 741.55s (0:12:21)`; Skip guard `skipped set matches the recorded 2 for Python 3.14` |
| offline (3.11) | 3.11.18 | 7m17s | failure, only at Skip guard; every earlier step succeeded (stdlib check, left-out list guard, offline suite, left-out count guard); suite `5553 passed, 2 skipped, 5 deselected, 2 warnings, 10309 subtests passed in 398.18s (0:06:38)` |

The 3.11 job's Skip guard output, exactly as printed (tabs shown as tabs):

```
SKIP LIST NOT YET RECORDED FOR PYTHON 3.11 — THIS IS A RECORDING RUN, NOT A GREEN RUN — STOPPING
PYTHON 3.11
OBSERVED-SKIP	plugins/vibe-check/scripts/test_lanearchive.py::TestSandboxTempRoot::test_real_sandbox_root_tmp_and_private_tmp_forms	no sandbox temp root on this machine
OBSERVED-SKIP	plugins/vibe-check/scripts/test_replay.py::TestReconstruction::test_transcript_recovery_covers_survivor_agents	Phase-40 transcripts are local-only (gitignored); a linked worktree has none to recover from
OBSERVED-SKIP-COUNT 2
```

Stop-rule check: both reasons are the two approved ones, and both IDs are in the approved files. No stop rule fired.

### Run 3: green run on the pinned commit

https://github.com/thejuran/vibe-check/actions/runs/46581958134 on `0352eb53b83245466c79c9dbde54dcc08363f828`. Conclusion: success.

| Job | Python | Duration | Offline suite | Skip guard |
|---|---|---|---|---|
| offline (3.11) | 3.11.18 | 7m22s | `5561 passed, 2 skipped, 5 deselected, 2 warnings, 10316 subtests passed in 400.84s (0:06:40)` | `OBSERVED-SKIP-COUNT 2`, `skipped set matches the recorded 2 for Python 3.11` |
| offline (3.14) | 3.14.10 | 10m08s | `5561 passed, 2 skipped, 5 deselected, 2 warnings, 10316 subtests passed in 579.01s (0:09:39)` | `OBSERVED-SKIP-COUNT 2`, `skipped set matches the recorded 2 for Python 3.14` |

`timeout-minutes` was not changed. No job was cancelled; the longest job took 12m51s against the 20-minute limit.

## Task 2: the pin

- RED (`bd765b9b`): added `PINNED_311`, with literals copied from run 46578455989. Made `TestPinnedSkipList` run against a `VERSION` attribute and added `TestPinnedSkipList311`, which covers recorded, unpatched-pass, real class/function IDs and the four break mutants (back to None, one pair removed, one added, reason changed). Added `test_every_version_is_recorded`, `test_311_entry_is_the_pinned_set_character_for_character` and `test_311_empty_tuple_means_no_skips_expected`. `test_311_unrecorded_is_a_recording_run` now forces 3.11 to None explicitly, in place of the old "is None" assertion on the live value. Result: 8 failed (all from the None entry), 90 passed.
- GREEN (`0352eb53`): `RECORDED_SKIPS["3.11"]` is now the two pairs, sorted by id. Its provenance comment names the runner image, Python 3.11.18, the run URL, the full commit id and 2026-12-01. A mechanical comparison of the pin with the job log's OBSERVED-SKIP pairs: equal. `skip_list_problems` = `[]`. Guard tests on the 3.14 PATH python and on the 3.11 venv: `119 passed, 88 subtests passed` each.
- `RECORDED_SKIPS["3.14"]`, `APPROVED_SKIP_REASONS`, `RECORDED_FIVE` and `.github/ci-left-out-tests.txt` are unchanged. `git diff 2b3737d5..HEAD -- left_out_guard.py` touches only the 3.11 entry.
- Plan verify command: exit 0.

## Deviations from Plan

### Auto-fixed Issues

**1. [Reproduced gate failure, carried by orchestrator decision] Clean-env differential baseline was unreachable outside the local clone**
- **Found during:** Task 1, CI run 46576570089
- **Issue:** `test_helper_invocation_safe.py` set `FROZEN_BASE = "7a7bb828"`, a commit that lived only on the Phase 69 branch, which was deleted after its squash merge. GitHub has no copy of it. Six tests failed on both versions in CI and passed locally, because the local clone still holds the object. `main` has been red since the Phase 69 merge `90019f7b` (run 46531815380); the previous commit `ff91927d` was green (run 46453777967). The failures were the same on both versions, so this was not a 3.11 rule-(a)/(b) case; the "3.14 not green" stop rule fired and was reported. The orchestrator then decided to carry the fix.
- **Fix:** `FROZEN_BASE = "ff91927d"` (the Phase 68 merge on `main`; `git diff --stat ff91927d 7a7bb828 -- plugins/` is empty), plus a comment explaining why. Test file only; no assertion loosened, no skip.
- **Proof:** locally, the six IDs passed (`6 passed, 79 subtests`) and the whole file passed (`65 passed, 1202 subtests`). In a fresh `git clone` from GitHub (HEAD 2b3737d5, where `7a7bb828` is "Not a valid object name"): before the fix `6 failed`; with the fix `6 passed, 79 subtests passed`; mutant `FROZEN_BASE = "0badc0de"` gave `6 failed`. CI runs 2 and 3 are green on this test.
- **Cost if wrong:** if `ff91927d` had a different `plugins/` tree, the differential would compare against the wrong baseline. The empty diff rules that out.
- **Files modified:** plugins/vibe-check/scripts/test_helper_invocation_safe.py
- **Commit:** a9044a3e
- **Note:** `main` itself stays red until Phase 70 merges.

`git diff 2b3737d5..HEAD --name-only` lists the two `.github/scripts` files and that test file only. `git diff 2b3737d5..HEAD | grep -E "^\+.*(skipTest|skipIf|expectedFailure)"` prints nothing.

## Assumption Drift (advisory)

- **Found during:** Task 1. **Planned:** the first push would be the 3.11 recording run, with 3.14 green. **Actual:** the first run was red on both versions because of an inherited Phase 69 defect. The recording run became the second run, on `a9044a3e`. **Why:** local runs could not show it, since the local clone holds the unreachable object. **Cost if wrong:** none for the pin; the provenance names the real recording run and commit.

## Known Stubs

None.

## Commits

- a9044a3e test(70-09): pin the clean-env differential baseline to ff91927d, reachable from main
- bd765b9b test(70-09): require a recorded Python 3.11 skip set, pinned from the CI run
- 0352eb53 ci(70-09): pin the Python 3.11 skip set from recording run 46578455989

No push to `main`, no PR, no tag.

## Self-Check: PASSED

Commits a9044a3e, bd765b9b, 0352eb53 exist and are on origin/feat/v2.16-phase-70; modified files exist.

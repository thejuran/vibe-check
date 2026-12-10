---
phase: 70-submission-packaging-and-truthful-claims
plan: 01
subsystem: test-suite / packaging
tags: [packaging, test-split, node-id-proof, size-limit, mutants]
requires: []
provides:
  - test_score.py and test_decision_continuity.py below the 256 KiB portal hold size
  - permanent size lock for tracked plugin files (test_package_limits.py)
  - node-ID identity evidence (before/after IDs, map, outcomes, compare script)
affects: [70-10 candidate checks (file-size scan), CI offline suite]
tech-stack:
  added: []
  patterns: [whole-class moves by ast line range, explicit-name helper imports from the host]
key-files:
  created:
    - plugins/vibe-check/scripts/test_score_grouping.py
    - plugins/vibe-check/scripts/test_score_verdicts.py
    - plugins/vibe-check/scripts/test_decision_continuity_passes.py
    - plugins/vibe-check/scripts/test_package_limits.py
  modified:
    - plugins/vibe-check/scripts/test_score.py
    - plugins/vibe-check/scripts/test_decision_continuity.py
decisions:
  - "70-01: test-file split moves whole TestCase classes only; a class referenced by name from another class (TestPhase57Mutants runs 8 sibling classes, TestRepro59Record checks 2) moves together with them, never by importing a TestCase across files"
  - "70-01: plugin size lock is size-only (262,144 bytes, images exempt); file-count and OS-metadata scans stay one-off records in 70-10"
metrics:
  duration: "~34 min"
  completed: 2026-12-01
  tasks: 3
  files: 6
---

# Phase 70 Plan 01: Test-file split and plugin size lock Summary

The two oversized test files are split along whole `TestCase` classes. Each resulting file is at most 188,642 bytes. A node-ID comparison shows all 5,422 original tests were collected again, under the same class and method names, with the same outcomes. A size lock with boundary checks now keeps every tracked non-image plugin file at or below 256 KiB.

## Run mode and base

- **Run mode:** main checkout (sequential executor on `feat/v2.16-phase-70`), **without** CI's left-out arguments. Every full-suite number below uses this mode.
- **Base commit:** `bd537112e6392eb9a1dfeeaef2bab0dda9cbdfd0` (the plan said db5bbb28; bd537112 is two docs-only commits later, and the measured file sizes match the plan's).
- Bare `pytest` here is pytest 9.0.3 on Homebrew Python 3.12. The before and after ID lists, junit outcomes and the full suite all came from that same interpreter. The Python 3.11 and 3.14 checks below were run separately in scratch venvs.

## Byte sizes

| File | Before | After |
|---|---|---|
| test_score.py | 403,253 | 188,642 |
| test_score_grouping.py | — | 96,334 |
| test_score_verdicts.py | — | 121,797 |
| test_decision_continuity.py | 277,721 | 172,695 |
| test_decision_continuity_passes.py | — | 107,272 |
| test_package_limits.py | — | 3,378 |

`git ls-files -z -- plugins/vibe-check | xargs -0 stat -f '%z %N' | awk '$1>262144'` printed nothing.

## Class-to-file assignment

- **test_score_grouping.py (11):** TestCrossConfirmGroup, TestIdiomFloor, TestIdiomFloorEnvelopeIntegration, TestLoneLaneCeiling, TestSiteGroupingHLane, TestSecondOpinionQualification, TestPerMemberCorroboration, TestLeadDecisionSurvival, TestMembersAcrossPasses, TestRollbackStateCompat, TestRetiredDomainCode
- **test_score_verdicts.py (19):** TestSnapshot, TestSnapshotByteSafety, TestVerdictPhase45Fixture, TestVerdictGuard, TestVerdictFixObsolete, TestVerdictMembers, TestVerdictByteSafety, TestKeptOpen, TestKeptOpenMembers, TestKeptOpenMultiPass, TestNeedsVerificationAdmission, TestNeedsVerificationRoute, TestNeedsVerificationPlaceholders, TestNeedsVerificationCarry, TestWeakNoteDropped, TestRollbackNeedsVerification, TestNearbyAt, TestPhase57Mutants, TestObligationPreservingDedup
- **test_decision_continuity_passes.py (15):** TestLineShift, TestNearbyEdit, TestSeverityDirection, TestRegrouping, TestSplitPassNearby, TestSameLaneRereport, TestWr01Guards, TestPooledEvidence, TestStaleDecisions59, TestPriorGate, TestDeferredStaysOpen, TestRepro59Record, TestDidNotReproducePins, TestPhase57EndToEnd, TestPhase57Mutants
- **Remaining in the hosts:** test_score.py has 39 classes and test_decision_continuity.py has 22, including every helper, constant, scenario function, `_Base`, `_MemberSpy` and the final `TITLE_B`/`TITLE_C` bindings.

### Classes kept in the host and the rule that kept each

| Class | Host | Rule |
|---|---|---|
| TestOutputShape | test_score.py | uses `__file__` (SCHEMA_PATH) |
| TestAgentConfidenceOffset | test_score.py | runs `TestAdditiveModifiers` (an early host class) by name; moving it would mean importing a TestCase that has tests |
| TestSingleWriterLock | test_score.py | `test_carry_writers.py` checks `hasattr(test_score, "TestSingleWriterLock")` (it was also outside the suggested ranges) |
| TestForcedReaskMutants | test_decision_continuity.py | patches `sys.modules[__name__]` |
| _Base, _RealChain, RealDiffRepo, _Shape1Bodies, _Differential | test_decision_continuity.py | base classes / referenced as `tdc.<Class>` by test_diff_ranges.py and test_worktree_snap.py |
| TestCrossModuleGuards | test_decision_continuity.py | `test_carry_state.py:2608` names it as `test_decision_continuity TestCrossModuleGuards`; it stays so that pointer remains accurate (the plan suggested moving it) |

Byte identity was checked by extracting every class with `ast` line ranges at HEAD and in the new files. For test_score, all 69 classes were byte-identical with none missing or extra; for test_decision_continuity, all 37 were. The non-moved host classes were checked as well. `git diff` of both hosts shows deletions only (4,049 and 2,027 lines).

### Patch-target check

The trip proof ran on a class known to patch its own module:
```
TestForcedReaskMutants hits=['__name__', 'sys.modules'] patches=5 own=['patch.object(sys.modules[__name__])', 'patch.object(sys.modules[__name__])', 'patch.object(sys.modules[__name__])']
```
No class moved out of `test_score.py` patches its own module (`own=[]` for all 30). Their patch targets are only `patch.object(score)`, `carry_state`, `statepath`, `shutil` and `patch('sys.stderr')`. The 15 classes moved out of test_decision_continuity.py also show `own=[]`; TestStaleDecisions59 patches `carry_state`, and TestPhase57Mutants patches `carry_state` and `score`. No moved file contains `sys.modules[__name__]` or `import *`.

## Node-ID identity (D-04)

- **Before:** 5,422 IDs; test_score.py 500 and test_decision_continuity.py 187. The outcomes file has 687 rows, all passed.
- **After:** 5,428 IDs. test_score.py has 228, test_score_grouping.py 98 and test_score_verdicts.py 174 (total 500). test_decision_continuity.py has 79 and test_decision_continuity_passes.py 108 (total 187). test_package_limits.py adds 6.
- **Map:** 380 rows (98 + 174 + 108).

Compare output on the final lists (exit 0):
```
ignored (file not in the before list or the map): plugins/vibe-check/scripts/test_package_limits.py 6
IDs before: 5422
IDs after (compared): 5422
IDs after (ignored): 6
rows mapped: 380
outcomes compared: 687
node-ID comparison: OK
```

Evidence mutation 1 removed one ID (exit 1):
```
missing (1):
  plugins/vibe-check/scripts/test_decision_continuity_passes.py::TestDeferredStaysOpen::test_deferred_covered_member_below_threshold_stays_open
node-ID comparison failed — STOPPING
```
Evidence mutation 2 duplicated one ID (exit 1):
```
duplicated (1):
  plugins/vibe-check/scripts/test_decision_continuity_passes.py::TestDeferredStaysOpen::test_deferred_covered_member_below_threshold_stays_open
node-ID comparison failed — STOPPING
```
Running `selftest` (exit 0, also under Python 3.11.14) detected all five failing shapes: missing, unexpected, duplicated, outcome changed, and a map that changes more than the file. It also passed both scope cases: an unrelated new file was ignored, and an extra ID in a before-list file was reported as unexpected.

Evidence files, all untracked and in the phase folder: `70-ids-before.txt`, `70-ids-after.txt`, `70-nodeid-map.tsv`, `70-outcomes-before.tsv`, `70-outcomes-after.tsv`, `70-nodeid-compare.py`.

## Test runs

- **Task 2 verify:** test_score.py, test_score_grouping.py, test_score_verdicts.py, test_carry_state.py, test_verified_fixes.py, test_confirmed_fix.py and test_carry_writers.py gave 936 passed and 1,258 subtests passed, with 0 failed.
- **Task 3 verify, widened to all importers:** test_package_limits.py, test_decision_continuity.py, test_decision_continuity_passes.py, test_closeout_fresh.py, test_diff_ranges.py, test_worktree_snap.py, test_helper_consumers.py, test_scope_bind_prose.py and test_batch_card.py gave 824 passed, 2 skipped and 1,870 subtests passed. The 2 skips are the test_closeout_fresh non-UTF-8 folder skips on this filesystem.
- **Python 3.11 vs 3.14 (scratch venvs, pytest 9.0.3):**
  - test_score.py, test_score_grouping.py and test_score_verdicts.py: 500 passed and 371 subtests on 3.11.14, and the same on 3.14.5. Both failing sets were empty.
  - test_package_limits.py, test_decision_continuity.py and test_decision_continuity_passes.py: 193 passed and 285 subtests on 3.11.14, and the same on 3.14.5. Both failing sets were empty.
- **RED/GREEN for the size lock:** before the split, `test_no_tracked_text_file_is_over_the_limit` failed with `['plugins/vibe-check/scripts/test_decision_continuity.py'] != []` (1 failed, 5 passed). After the split, all 6 passed.
- `test_package_limits` defines none of `MAX_FILES`, `file_count_problem` or `os_metadata`; `MAX_TEXT_FILE_BYTES == 262144`.
- **Full offline suite** (main checkout, no left-out arguments, `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`): **5425 passed, 3 skipped, 2 warnings, 10163 subtests passed in 1217.22s, rc=0.** There were 0 failures and 0 errors. The skipped IDs are local filesystem skips ("this filesystem refuses a non-UTF-8 folder name"):
  - test_closeout_fresh.py:1630
  - test_closeout_fresh.py:1638
  - test_scope_trust.py:1204

  These are the same 3 local skips as the Phase 69 gate (5,410 passed / 3 skipped). This was not a worktree run, so the comparison with CI's two recorded 3.14 skips does not apply here.
- `git diff --name-only bd537112..HEAD -- plugins .github` lists exactly the six files in `files_modified`, and no tracked file was deleted.

## Commits

| Task | Commit | Message |
|---|---|---|
| 1 | — | evidence and compare script are untracked `.planning` files (gitignored), so nothing to commit |
| 2 | 1824b56c | refactor(70-01): split test_score.py below the 256 KiB plugin file limit |
| 3 RED | 15087e95 | test(70-01): add failing size lock for tracked plugin files |
| 3 GREEN | 6224c311 | refactor(70-01): split test_decision_continuity.py below the 256 KiB limit |

## TDD Gate Compliance

- The RED gate `test(70-01)` (15087e95) comes before the GREEN commit (6224c311). The GREEN commit is typed `refactor` rather than `feat` because the split changes no behavior; it is still the commit that makes the RED test pass.
- Task 1 has `tdd="true"`, but its outputs are gitignored phase artifacts, so it has no commits. Its RED/GREEN evidence is the selftest, which shows each failing shape is detected.

## Deviations from Plan

**1. [Rule 3 - Blocking] Moved TestRepro59Record and TestWr01Guards/TestPriorGate with the decision-continuity cluster; kept TestCrossModuleGuards in the host**
- **Found during:** Task 3
- **Issue:** TestPhase57Mutants runs TestNearbyEdit, TestSplitPassNearby, TestSameLaneRereport, TestWr01Guards, TestPooledEvidence, TestPriorGate, TestDeferredStaysOpen and TestStaleDecisions59 by name. The host's TestRepro59Record looks up TestStaleDecisions59 and TestDeferredStaysOpen with `getattr`. A partial move would have required importing TestCase classes that have tests, which would make pytest collect them twice.
- **Fix:** I moved the whole cluster together, including TestRepro59Record. TestCrossModuleGuards stays in the host because of the `test_carry_state.py` pointer described above.
- **Cost if wrong:** low. Classes could be moved back without changing their bodies, and the identity proof would be re-run.
- **Commit:** 6224c311

**2. [Rule 3 - Size cap] Moved three more test_score classes into test_score_grouping.py, and kept TestOutputShape and TestAgentConfidenceOffset in the host**
- **Found during:** Task 2
- **Issue:** Two classes in the suggested grouping range fail the stay rules: TestOutputShape uses `__file__`, and TestAgentConfidenceOffset loads TestAdditiveModifiers. Keeping them, as the suggested split assumed, would have left the host at about 218 KB, above the 200,000-byte cap.
- **Fix:** I moved TestCrossConfirmGroup, TestIdiomFloor and TestIdiomFloorEnvelopeIntegration into the grouping file. All three are clean under the stay rules.
- **Cost if wrong:** cosmetic only; it affects which file a test lives in.
- **Commit:** 1824b56c

**3. [Process] Base commit and interpreter**
- The base commit was bd537112, not db5bbb28; the two commits between them are docs only. Bare `pytest` runs on Python 3.12, as recorded above.
- **Cost if wrong:** none for identity. Before and after were measured with the same interpreter.

## Known Stubs

None.

## Self-Check: PASSED
- All four new plugin files and both modified hosts exist at the sizes listed above.
- Commits 1824b56c, 15087e95 and 6224c311 are present in `git log`.
- All six evidence files are present in the phase folder.

---
phase: 70-submission-packaging-and-truthful-claims
plan: 05
subsystem: ci
tags: [ci, python-matrix, skip-guard, workflow-lock, mutants]
requires: []
provides:
  - "CI matrix python ['3.11', '3.14'] with fail-fast false"
  - "RECORDED_SKIPS keyed by Python minor version; 3.11 unrecorded (None)"
  - "matrix_holds workflow lock (4 clauses, 6 mutants)"
affects: [70-08 README version tie, 70-09 push + 3.11 recording run]
tech-stack:
  added: []
  patterns: ["per-version recorded skip set chosen by the guard's own interpreter version"]
key-files:
  created: []
  modified:
    - .github/workflows/offline-suite.yml
    - .github/scripts/left_out_guard.py
    - .github/scripts/test_left_out_guard.py
    - .github/scripts/test_workflow_shape.py
decisions:
  - "version_key_problems lives in test_left_out_guard.py (the guard keeps its {re, sys, xml} import set and never reads the workflow)"
  - "Recording-run message carries the version: 'SKIP LIST NOT YET RECORDED FOR PYTHON <v> — THIS IS A RECORDING RUN, NOT A GREEN RUN'"
metrics:
  duration: ~20 min
  completed: 2026-11-30
  tasks: 2
  files: 4
requirements: [PKG-02]
---

# Phase 70 Plan 05: Python 3.11 + 3.14 CI matrix with per-version skip sets Summary

The one CI workflow now runs the offline suite as a two-job matrix (Python 3.11 and 3.14, fail-fast off). The skip guard picks the recorded skip set for the interpreter it runs on: 3.14 keeps its 2026-11-14 pinned pairs unchanged, 3.11 is `None`, so the first 3.11 CI run is a recording run that prints what it saw and fails. A version with no entry stops; it never falls back to another version's set.

## Commits

| Gate | Commit | Message |
|------|--------|---------|
| RED | 5b6d6f45 | test(70-05): add failing locks for the 3.11/3.14 matrix and per-version skip sets |
| GREEN | ae92dad6 | feat(70-05): run CI on Python 3.11 and 3.14 with a skip set per version |

RED observed: the two test files exited 1 (36 AssertionError / `AttributeError ... running_python` hits, 0 import/syntax errors). `test_matrix` failed on `matrix-versions`, `fail-fast-false` and `setup-reads-matrix` for the single-version workflow; `no-expansion-in-run` held. `TestEveryClauseHasAMutant` and both `TestImportSet` classes passed. The workflow and `left_out_guard.py` were unchanged in the RED commit (`git diff --quiet HEAD~1` held).

## Workflow diff (GREEN)

```diff
@@ jobs.offline
     runs-on: ubuntu-24.04
     timeout-minutes: 20
+    strategy:
+      fail-fast: false
+      matrix:
+        python: ['3.11', '3.14']
     steps:
@@ Setup Python
-          python-version: '3.14'
+          python-version: ${{ matrix.python }}
@@ Skip guard comment
-      # recorded list (owner ruling D-20), matched by test id and reason. This step fails
-      # on any difference, and fails until the list has been recorded from the first real run.
+      # recorded list for this job's Python version (owner ruling D-20), matched by test id
+      # and reason. This step fails on any difference, and fails for a version until its
+      # list has been recorded from that version's first real run.
```

Nothing else changed: `runs-on: ubuntu-24.04` once, `timeout-minutes: 20`, pinned SHAs, `pytest==9.0.3`, the pytest line and the Skip guard command line are byte-identical (all prior `test_workflow_shape.py` checks pass).

## New workflow clauses and mutants (`matrix_holds`)

| Clause | Mutant(s) |
|--------|-----------|
| matrix-versions | list narrowed to `['3.14']`; `'3.12'` added (`['3.11', '3.12', '3.14']`) |
| fail-fast-false | `fail-fast: true`; the `fail-fast` line removed |
| setup-reads-matrix | `python-version` set back to `'3.14'` |
| no-expansion-in-run | `${{ matrix.python }}` appended to the Skip guard `run:` line |

Registered in `CLAUSES`; `TestWorkflowText.test_matrix` runs them.

## Skip-guard tests (`test_left_out_guard.py`)

- `SkipCase` now patches both `RECORDED_SKIPS` (a dict) and `running_python`; every existing check-skips class converted to the mapping form with all assertions kept.
- `TestPerVersionSkipList`: keys equal workflow matrix via `version_key_problems` + three mutants (`'3.12'` added to the matrix text -> "matrix version 3.12 has no recorded skip entry"; extra `"3.13"` key -> "recorded skip entry 3.13 is not in the workflow matrix"; `"3.11"` key removed -> "matrix version 3.11 has no recorded skip entry"), each asserting its input differs from the live one; 3.14 entry equals literal pairs in the test; 3.11 is `None`; every non-None entry passes `skip_list_problems`; 3.14 pinned set passes and names the version; 3.11 `None` is a recording run; a 3.11 run on a file that matches the 3.14 set is reported as a difference when 3.11 has its own set; 3.12 stops with `NO RECORDED SKIP LIST FOR PYTHON 3.12`; `running_python()` equals the interpreter version.
- `TestRecordedIdsExist` checks ids of every non-None entry.

## Verification (observed)

- Plan GREEN verify command: `132 passed, 81 subtests passed`; the `RECORDED_SKIPS` one-liner exited 0.
- `pytest -q -p no:cacheprovider .github/scripts`: 132 passed.
- Python 3.11 venv (3.11.14, pytest 9.0.3): `132 passed, 81 subtests passed`. Python 3.14 venv (3.14.5): `132 passed, 81 subtests passed`. Failing-ID sets both empty, so they match.
- 3.14 pairs in `left_out_guard.py` are identical to HEAD~2 (AST literal compare: True).
- `plugins/vibe-check/scripts/test_package_limits.py` (70-01 size lock): 6 passed.
- Nothing pushed: `feat/v2.16-phase-70` has no remote head on origin.

### Local `check-skips` on a hand-made result file holding the two 3.14 pairs

Python 3.11.14 (`uv python find 3.11`), exit 1:
```
PYTHON 3.11
OBSERVED-SKIP	plugins/vibe-check/scripts/test_lanearchive.py::TestSandboxTempRoot::test_real_sandbox_root_tmp_and_private_tmp_forms	no sandbox temp root on this machine
OBSERVED-SKIP	plugins/vibe-check/scripts/test_replay.py::TestReconstruction::test_transcript_recovery_covers_survivor_agents	Phase-40 transcripts are local-only (gitignored); a linked worktree has none to recover from
OBSERVED-SKIP-COUNT 2
SKIP LIST NOT YET RECORDED FOR PYTHON 3.11 — THIS IS A RECORDING RUN, NOT A GREEN RUN — STOPPING   (stderr)
exit=1
```

Python 3.14.5, exit 0:
```
PYTHON 3.14
OBSERVED-SKIP	plugins/vibe-check/scripts/test_lanearchive.py::TestSandboxTempRoot::test_real_sandbox_root_tmp_and_private_tmp_forms	no sandbox temp root on this machine
OBSERVED-SKIP	plugins/vibe-check/scripts/test_replay.py::TestReconstruction::test_transcript_recovery_covers_survivor_agents	Phase-40 transcripts are local-only (gitignored); a linked worktree has none to recover from
OBSERVED-SKIP-COUNT 2
skipped set matches the recorded 2 for Python 3.14
exit=0
```

Not verified here: the real GitHub runner behavior of the matrix (needs a push, owned by 70-09).

## Note for 70-09

The first CI run after the push is expected to show the **3.11 job failing at the Skip guard step as a recording run** (`SKIP LIST NOT YET RECORDED FOR PYTHON 3.11 ...`). Copy its `OBSERVED-SKIP` lines into `RECORDED_SKIPS["3.11"]` with the run URL and commit, check each entry passes `skip_list_problems`, and only a later run on that commit counts as green. The 3.14 job should pass unchanged. If the 3.11 job exceeds `timeout-minutes: 20`, decide with the real duration then.

## Deviations from Plan

None - plan executed exactly as written. (Design choice within the plan: `version_key_problems` and the workflow-matrix parser live in the test file so the guard's import lock and its "never reads the workflow" property stay intact.)

## Threat surface

No new surface beyond the plan's threat model: the matrix value is used only in a `with:` input (T-70-18 locked by `no-expansion-in-run`); T-70-19..22 mitigations are in place as listed above.

## Self-Check: PASSED

- FOUND: .github/workflows/offline-suite.yml, .github/scripts/left_out_guard.py, .github/scripts/test_left_out_guard.py, .github/scripts/test_workflow_shape.py
- FOUND commits: 5b6d6f45, ae92dad6

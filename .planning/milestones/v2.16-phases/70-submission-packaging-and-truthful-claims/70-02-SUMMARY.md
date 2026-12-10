---
phase: 70-submission-packaging-and-truthful-claims
plan: 02
subsystem: deep-review Codex fences
tags: [python-version, codex, fences, two-sided, mutants]
requires: []
provides:
  - "Codex collect / kickoff inline programs that compile on Python 3.11-3.14 in both copy forms"
  - "test_codex_fence_python.py compile lock + real-fence runs on the PATH python3"
  - "listed difference codex-fence-indent-below-3.14 in test_helper_invocation_safe.py"
affects: [70-03, 70-05, 70-08, 71]
tech-stack:
  added: []
  patterns: ["python3 -I -c 'if 1:' with a body four spaces deeper than the fence"]
key-files:
  created:
    - plugins/vibe-check/scripts/test_codex_fence_python.py
  modified:
    - plugins/vibe-check/scripts/test_helper_invocation_safe.py
    - plugins/vibe-check/phases/deep-review/30-codex-collect.md
    - plugins/vibe-check/phases/deep-review/2c-codex-kickoff.md
decisions:
  - "The 2.15.0 comparison of the collect fence is version-aware: equality on Python 3.14+, the named difference codex-fence-indent-below-3.14 below 3.14 (2.15.0 side untranslatable, candidate translates)"
  - "differential_selection pairs a live fence with its literal 2.15.0 body through without_if1_guard (the guard removed, body 4 spaces shallower), so the pinned 37-fence sample is unchanged"
requirements: [PKG-02]
metrics:
  duration: "~11 min"
  completed: 2026-12-01
  tasks: 2
  files: 4
---

# Phase 70 Plan 02: Indentation-independent Codex fence programs Summary

The three inline `python3 -I -c` programs in the Codex fences now start with `if 1:` on the `-c '` line, so they compile on Python 3.11, 3.12, 3.13 and 3.14 whether the list indentation is kept or removed. Before this, they only worked on 3.14, and on 3.11-3.13 a finished Codex review was reported as untranslatable. A compile lock, a two-sided reproduction and a version-aware 2.15.0 comparison back the fix.

## Commits

| Task | Gate | Commit | Files |
|------|------|--------|-------|
| 1 | RED | `d53f386b` test(70-02): add failing lock for indentation-dependent Codex fence programs | test_codex_fence_python.py (new, 306 lines), test_helper_invocation_safe.py |
| 2 | GREEN | `bc2145ee` fix(70-02): make the Codex fence programs independent of their indentation | 30-codex-collect.md, 2c-codex-kickoff.md |

## What was built

- **`test_codex_fence_python.py`**
  - `inline_programs(rel)` reads the program text from `tccv.bash_fences`, indentation kept, and measures the fence indent from the fence's opening line (3 for all three programs).
  - `program_problems(text, indent)` names each failing copy form ("as written: IndentationError ...", "list indent removed: ...").
  - `FencePrograms` runs `compile()`, which never dedents, so the lock holds on 3.14 too.
  - `FenceRuns` runs the real collect fence under bash and zsh in both copy forms, and runs the probe-facts and gate-input programs with the `python3` first on PATH.
- **`test_helper_invocation_safe.py`**
  - `path_python_version()` asks the PATH `python3` for its version once, through a subprocess.
  - `CODEX_INDENT_DIFFERENCE = "codex-fence-indent-below-3.14"` is added to `LISTED_DIFFERENCES`. `codex_indent_problems` checks it, and `test_must_not_differ_from_2_15_0` uses that check for the collect row when the PATH interpreter is below 3.14 (equality otherwise).
  - `test_listed_differences_and_no_others` now runs the new case on the collect fence in both shells and checks that the checker catches a candidate that is still untranslatable.
  - `without_if1_guard` lets `differential_selection` keep pairing the fixed fence with its literal 2.15.0 body.
- **The fix:** 32 lines out, 32 lines in, all inside the three program blocks: the opening line plus 12 body lines in collect, 1 + 13 for kickoff probe facts, 1 + 4 for kickoff gate input. Both files keep their line counts. Statements, closing quotes, trailing arguments and the surrounding shell lines are byte-identical.

## Two-sided evidence (failing IDs per version)

Venvs: `uv venv --python 3.11` (3.11.14) and `--python 3.14` (3.14.5), `pytest==9.0.3`, each venv's `bin` first on PATH. Command: `test_codex_fence_python.py`, `test_helper_invocation_safe.py::Sibling` and `::CleanEnvDifferential`.

**Before the fix (at d53f386b):**
- 3.11: 20 failed, 15 passed. 3.14: 9 failed, 15 passed.
- Failing in both (the version-independent compile lock, plus one venv artifact):
  - `FencePrograms::test_every_program_compiles_in_both_copy_forms`: all three programs, "as written: IndentationError: unexpected indent (line 2)".
  - `FencePrograms::test_mutant_without_the_guard_line`: all three (the guard is not there yet, so the text does not change).
  - `FencePrograms::test_mutant_body_at_list_indent_only`: kickoff#1 (gate input).
  - `FencePrograms::test_fully_flattened_body_is_a_named_unsupported_form`: kickoff#1 (see Assumption Drift).
  - `CleanEnvDifferential::test_listed_differences_and_no_others[case=fake-home-user-site]`: a venv artifact (a venv turns off the user site folder). It passes with the system `python3` outside a venv (checked: 1 passed).
- Failing only on 3.11:
  - `FenceRuns::test_collect_fence_translates_on_the_path_interpreter[as written, bash|zsh]`
  - `FenceRuns::test_kickoff_programs_run_on_the_path_interpreter[as written: probe-ready, probe-not-json, gate-input]`
  - `Sibling::test_real_fences_still_work[codex_translate, bash|zsh]`
  - `CleanEnvDifferential::test_must_not_differ_from_2_15_0[30-codex-collect.md/codex_translate.py, bash|zsh]`
  - `CleanEnvDifferential::test_listed_differences_and_no_others[codex-fence-indent-below-3.14, bash|zsh]`
- Failing only on 3.14: none.
- On 3.14 (system interpreter), `-k FenceRuns` passed before the fix: 2 passed, 10 subtests. 3.14 dedents the program on its own, so on 3.14 the compile lock is what catches the defect, not the run.

Reproduction line from the 3.11 run of the real collect fence, before the fix:

```
E   AssertionError: '__CODEX_UNTRANSLATABLE__' unexpectedly found in '__CODEX_UNTRANSLATABLE__\n' :   File "<string>", line 2
E       import json, sys
E   IndentationError: unexpected indent
```

**After the fix (at bc2145ee):**
- 3.11 venv: 1 failed, 15 passed. 3.14 venv: 1 failed, 15 passed. The failing-ID sets are equal: only `fake-home-user-site`, the venv artifact above.
- `test_codex_fence_python.py` alone, each run observed:
  - 3.11 venv: 9 passed, 27 subtests.
  - 3.14 venv: 9 passed, 27 subtests.
  - `python3` linked to `/opt/homebrew/bin/python3.12` (3.12.12): 9 passed.
  - `python3` linked to 3.13 (3.13.14): 9 passed.
  - The module run directly under 3.12 and 3.13 with `python -m unittest`, so `compile()` also runs on those versions: OK both.
- The Task 2 verify suite (10 files) on 3.14: 519 passed, 1825 subtests, exit 0.
- Under 3.11: `test_codex_collect.py`, `test_inline_python_isolated.py`, `test_codex_gate.py`, `test_codex_translate.py`: 144 passed.
- `test_inline_python_isolated.py` passes with `EXPECTED_COUNTS` unedited.

## Mutants

1. `test_mutant_without_the_guard_line`: `if 1:` removed from each program, so "as written" fails with IndentationError. Holds on every version, 3.14 included.
2. `test_mutant_body_at_list_indent_only`: each body line made 4 spaces shallower, so "list indent removed" fails with IndentationError.
3. `test_checker_names_each_failing_form`: the checker labels a single failing form and two failing forms correctly.
4. `test_program_counts`: a truncated program list (1 instead of 2 in kickoff) is named.
5. `_codex_indent_case`: `codex_indent_problems` names a candidate result that still prints `__CODEX_UNTRANSLATABLE__`.
6. `test_selection_is_the_pinned_sample`: this existing test catches a wrong `without_if1_guard`, because the collect row would drop out of the 37-fence sample.

## Supported copy forms

A copy that strips all leading whitespace from the program body is not a supported copy form: only "as written" and "list indent removed" are supported, and `test_fully_flattened_body_is_a_named_unsupported_form` pins that all three fixed programs fail to compile when fully flattened.

## Intended difference for Phase 71's record

**`codex-fence-indent-below-3.14`**: with a `python3` below 3.14 on PATH, the 2.15.0 Codex collect fence prints `__CODEX_UNTRANSLATABLE__` for a valid payload, and the candidate prints the translated object. On 3.14 and later the two sides are identical (rc, stdout, stderr).

## Deviations from Plan

**1. [Rule 3 - Blocking] The 2.15.0 sample selection had to recognise the fixed fence**
- **Found during:** Task 1, while designing the GREEN state.
- **Issue:** `differential_selection` keeps a live fence only if its text minus ` -E -s` equals a 2.15.0 fence. After the fix the collect fence would drop out, and `test_selection_is_the_pinned_sample` would fail.
- **Fix:** Added `without_if1_guard`, the exact inverse of the fix, applied before the match. The old side still runs the literal 2.15.0 bytes. It went into the RED commit, where it is a no-op.
- **Cost if wrong:** If the inverse were looser than the fix, a different edit to these programs could pass as "same as 2.15.0". It only touches `python3 -I -c 'if 1:` blocks, and the pinned-sample test fails if pairing breaks.
- **Files:** test_helper_invocation_safe.py. **Commit:** d53f386b.

**2. [Interpretation] "the two existing checks that compare the collect fence with 2.15.0"**
- **What I did:** I took these to be the bash and zsh subtests of `CleanEnvDifferential::test_must_not_differ_from_2_15_0`, and made both version-aware. `Sibling::test_real_fences_still_work` does not compare with 2.15.0, so it stays unchanged: it fails below 3.14 before the fix and passes after.
- **Addition:** The new listed name is also exercised in `test_listed_differences_and_no_others`. Without that, adding it to `LISTED_DIFFERENCES` would have left it unchecked there.
- **Cost if wrong:** One extra subtest pair (about 2 s). No assertion was weakened.

## Assumption Drift (advisory)

- **Found during:** Task 1, the RED run.
- **Planned:** `test_fully_flattened_body_is_a_named_unsupported_form` "passes before and after the fix on every version (the flattened form never compiled and still does not)".
- **Actual:** Before the fix it failed for kickoff#1 (gate input). That 2.15.0 program has no block statement, so its fully flattened text compiles. After the fix it passes for all three programs on 3.11-3.14.
- **Why:** The `if 1:` guard creates a block that a flattened body cannot satisfy. The old gate program had no block at all.
- **Cost if wrong:** None for the shipped fix. The pre-fix claim in the plan was only partly true.

## Known Stubs

None.

## Threat Flags

None. `-I` is kept on all three calls; no new surface.

## TDD Gate Compliance

RED `test(70-02)` d53f386b, then GREEN `fix(70-02)` bc2145ee. The plan named `fix` for the GREEN commit, in place of the usual `feat`. No refactor commit.

## Self-Check: PASSED
- FOUND: plugins/vibe-check/scripts/test_codex_fence_python.py
- FOUND: d53f386b, bc2145ee

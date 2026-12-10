---
phase: 71-release-gate-publication-readiness
plan: 03
subsystem: git-safety hook (tests)
tags: [hook, locks, differential, mutants, red]
requires: [71-01, 71-02]
provides:
  - test_gitguard.TARGET_HOOKS_JSON (the exact hooks.json 71-04 writes), _hooks_json_problems for two exec-form entries, portal_rule_problems, hooks_json_at (blob-checked old texts)
  - re-baselined behaviour, relative-path (D-20) and differential locks in test_hook_invocation_safe.py
  - thi.hook_argvs / hook_python_calls; exec-form reader takes -X/-W values
affects: [71-04]
key-files:
  modified:
    - plugins/vibe-check/scripts/test_gitguard.py
    - plugins/vibe-check/scripts/test_hook_invocation_safe.py
    - plugins/vibe-check/scripts/test_helper_invocation_safe.py
key-decisions:
  - "Path rows (relative / unexpanded root) are out of the fail-open matrix; under D-20 they are pinned two-sided as equal to 2.15.0 in HookRelativePath"
  - "Dry run: with TARGET_HOOKS_JSON written into hooks.json, all three files pass (278 tests, 2013 subtests); file restored byte-identical"
requirements-completed: []
duration: ~70 min
completed: 2026-12-01
status: complete
---

# Phase 71 Plan 03: Hook locks for the two-entry onFailure form Summary

**This plan rewrites every hook test for your chosen form: two plain `python3` entries, each with `"onFailure": "block"`. The tests fail now, by design, because the live hooks.json is still the Phase 70 `sh -c` form. A dry run with the target text in place passed all three test files, so 71-04 only needs to write `TARGET_HOOKS_JSON` and update the README text to turn them green.**

## RED: failing IDs for 71-04 to turn green

Every failure has the same reason: **the live hook is still the Phase 70 form.** Python 3.14.5 run: pytest exit 1, 36 failed, 0 errors.

test_hook_invocation_safe.py:
- HookFlags::test_hook_call_carries_the_flags
- HookPlanted::test_no_startup_code_through_the_hook
- HookMissing::test_one_broken_script_blocks_with_recovery (6 subtests)
- HookMissing::test_plugin_root_empty_or_absent_blocks (2 subtests)
- HookFailClosed::test_live_hook_blocks_every_case_but_one
- HookFailClosed::test_live_all_empty_is_the_one_known_limit
- HookRelativePath::test_planted_script_runs_as_in_2_15_0 (2 subtests)
- HookRelativePath::test_nothing_planted_blocks_on_both_sides (2 subtests)
- HookValidScript::test_live_hook_runs_a_valid_script
- HookDifferential::test_must_not_differ_from_2_15_0
- HookDifferential::test_listed_differences_and_no_others (8 subtests)
- HookPathSafety::test_unusual_plugin_paths (5 subtests)
- HookResidual::test_python3_missing_blocks

test_gitguard.py:
- TestHooksJson::test_static_contract
- TestHooksJson::test_live_file_is_the_target_text
- TestHooksJson::test_description_scopes_the_hook

test_helper_invocation_safe.py:
- Inventory::test_live_hook_carries_the_hook_options

Other test files that read hooks.json pass now. In the dry run with the target hooks.json, these three failed, and 71-04 turns them green when it rewrites the README text:
- test_readme_setup.py::HookDoc::test_hook_doc_live_entry_is_the_fallback_form
- test_readme_setup.py::HookDoc::test_hook_doc_live_readme_matches_live_hooks_json
- test_readme_setup.py::HookDoc::test_hook_doc_sh_form_with_interpreter_message_mutant

test_inline_python_isolated.py passes both ways.

## Final LISTED_DIFFERENCES

`("startup-code", "missing-script-message", "non-utf8-locale", "empty-script-blocked", "directory-blocked", "python3-missing-blocked", "timeout-blocked", "deep nesting")`. Each one has a subtest that runs both sides, and a closing assertion checks that the set of subtests equals the tuple.

## Locks removed and added

- **Removed:** `HOOK_SHELL_PIECES`, `ABSOLUTE_PATH_TEST`, `DESCRIPTION_MISSING_SCRIPT` and the 13 shell-text static mutants; the HookFailClosed shell mutants (`SIZE_TEST`, `FILE_TEST`, `JOINED`, `ABSOLUTE_TEST`, `NOT_ABSOLUTE_ARM`, `always_allow_text`, `_mutant_or_fail`); `NAMED_FAILURE_ROWS`; the HookRelativePath "blocks" tests; `HookResidual.test_python3_missing_is_non_blocking` with its D-14c docstring; the `python3-missing-notice` and `relative-script-path-blocked` differences.
- **Added in test_gitguard:**
  - `TARGET_HOOKS_JSON`, `DESCRIPTION_CANNOT_START` and `PHASE70_MISSING_SCRIPT` (now rejected)
  - per-entry `_entry_problems` and the rewritten `_hooks_json_problems`
  - `portal_rule_problems` (five clauses): a known-forms test (target and 2.15.0 clean; Phase 70 shows inline program, extra variable and wildcard) and one mutant per clause
  - `hooks_json_at("d5acc19" | "3400e72c")`, checked against fixed blob ids
  - 13 static mutants on the target: onFailure removed from entry 0 / entry 1, onFailure bogus, -X utf8 / -E / -s removed, entry 1 removed, entry order swapped, script outside scripts/, timeout missing / above 10, a matcher tool removed, command sh
  - 6 description mutants
- **Added in test_hook_invocation_safe:**
  - helpers `live_argvs`, `checked_live_argvs`, `spawn_entries`, `verdict`, `held_outcome`, `edited_target`, `differential_problems`
  - target-form tests that pass now: `test_target_rows`, `test_target_does_not_differ_from_2_15_0`
  - entry mutants: onFailure dropped adds "all scripts are directories"; entry 1 dropped gives "script 0 bytes"; always-allow fails open on every row; a scratch script that always exits 2 as entry 1 is caught by the 28-case differential
  - the one-known-limit pin for "all scripts 0 bytes" (both entries exit 0)
- **Added in test_helper_invocation_safe:**
  - `hook_argvs`, with `hook_argv` = entry 0
  - `hook_python_calls`
  - the inventory test now requires exactly two entries, checks the flags on each, and runs a per-entry mutant

## Commits

- test(71-03): hook locks re-baselined for the two-entry onFailure form (D-15, D-19, D-20). This commit changes test files only.

GREEN is in 71-04.

## Deviations from Plan

- **[Rule 1 - Bug in test helper] The exec-form hook reader mis-parsed `-X utf8`.** `thi.hook_python_call` treated `utf8` as the script operand, because Phase 70's shell form never reached that branch. It now takes `-X`/`-W` values, using the existing `VALUE_OPTIONS`. `target_class` also accepts the second entry's operand as HOOK. The dry run found both problems.
- **[Design] Path rows moved out of the fail-open matrix.** Under D-20 the planted repository script runs on the relative and unexpanded-root rows, so the matrix would have reported them as failures, contradicting the expected `["all scripts 0 bytes"]`. They are now pinned two-sided in HookRelativePath, which fails if either side changes. That replaces the old lock instead of loosening it.
- **[Re-point] The 71-01 test `HookHarness.test_live_entry_rows_unchanged` became `test_phase70_entry_rows_unchanged`.** It asserted the live file has no onFailure field, which 71-04 makes false. It now reads the blob-checked 3400e72c text.

**Total deviations:** 3. **Impact:** none on scope; every lock can still fail.

## Issues Encountered

- **Python 3.11 venv:** 62 failed. 36 of those are the same set as on 3.14. The other 26 are in test_helper_invocation_safe (user-site marker tests) and fail identically at HEAD before this plan (checked in a throwaway worktree), because the uv-built 3.11 interpreter does not process the user-site folder. They are not caused by Phase 71. Recording only; out of scope (owner scope rule).
- The project's v2.12 holdout PreToolUse guard refused two diagnostic shell commands. A `sed 's/ - .*//'` expression trips its glob test, and pytest's `-rf` next to `grep`/`cp` trips its recursion test. Both are documented, accepted false positives. The same checks were rerun without those expressions; nothing touched the holdout.

## Self-Check: PASSED

The tree stays red on the tests listed above until 71-04 Task 2. Ready for 71-04.

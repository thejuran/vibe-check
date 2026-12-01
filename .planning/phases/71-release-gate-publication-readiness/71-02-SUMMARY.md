---
phase: 71-release-gate-publication-readiness
plan: 02
subsystem: git-safety hook
tags: [hook, fail-closed, entry-script, tdd, mutants]
requires: [71-01]
provides:
  - plugins/vibe-check/scripts/gitguard_entry.py (`check`: sibling gitguard.py integrity, exit 0 or 2 only)
  - gitguard.py hook cross-check of gitguard_entry.py; RecursionError in hook_main's parse guard
  - HookEntryCheck and HookExitCodes test classes with mutants; ODD_PAYLOAD_DIFFERENCES
affects: [71-03, 71-04, 71-REPLAY]
key-files:
  created:
    - plugins/vibe-check/scripts/gitguard_entry.py
  modified:
    - plugins/vibe-check/scripts/gitguard.py
    - plugins/vibe-check/scripts/test_hook_invocation_safe.py
    - plugins/vibe-check/scripts/test_gitguard.py
    - .github/scripts/test_stdlib_only.py
key-decisions:
  - "Attribution guard dropped: not reproduced (the _is_subagent_call / agent_type lines only call dict.get on a dict and cannot raise)"
  - "Reproduced instead: deep-nesting payload (depth 1e6) exits 1 via RecursionError in json.loads, on 3.11.14 and 3.14.5, live and 2.15.0 alike; fixed by adding RecursionError to hook_main's existing parse guard (fails open for malformed input, as its docstring states), with a mutant"
  - "ODD_PAYLOAD_DIFFERENCES = ('deep nesting',)"
requirements-completed: [GATE-07]
duration: ~45 min
completed: 2026-12-01
status: complete
---

# Phase 71 Plan 02: Mutual script check for the two-entry hook Summary

**The hook now has a second script, `gitguard_entry.py check`, and `gitguard.py hook` checks it in turn. Each script blocks with the reinstall line if the other is missing, empty, not a regular file, or reached through a path that is not absolute. Both scripts can exit only 0 or 2. The live hooks.json is unchanged; 71-04 switches it.**

## RED

The new tests failed for product reasons only:
- 15 failures in HookEntryCheck and HookExitCodes. `gitguard_entry.py` was missing (FileNotFoundError when the mutant tests read its source), `gitguard.py` had no cross-check, and the deep-nesting payload exited 1.
- 2 failures in stdlib_only: 37 files found, 38 expected.
- 1 failure in test_gitguard: `gitguard_entry.py` was not yet among the plugin script names.

No ImportError, NameError or SyntaxError in the test files.

RED notes, from the current `gitguard.py hook` on 3.11.14 and 3.14.5:

| Payload | exit |
|---|---|
| empty stdin | 0 |
| null | 0 |
| JSON list | 0 |
| agent_id is a list | 0 |
| agent_type is a number | 0 |
| deep nesting (depth 1e6) | **1** (RecursionError) |
| invalid UTF-8 | 0 |
| 1 MB of spaces | 0 |

Depth 1e5 exits 1 on 3.11 but 0 on 3.14. Depth 1e6 exits 1 on both, so the tests use 1e6. Attribution guard: not reproduced, so it was dropped.

## GREEN

- New file `gitguard_entry.py`. It imports `os` and `sys` only and checks `os.path.join(dirname(sys.argv[0]), "gitguard.py")` for three things: absolute path, regular file, non-empty. On any failure, or when the check raises OSError, it prints the reinstall line and exits 2. Otherwise it reads and discards stdin and exits 0. A usage error exits 2. A last-resort `except BaseException` also exits 2.
- `gitguard.py` changes:
  - `run()`: the hook path checks `gitguard_entry.py` the same way before it reads stdin. The `notices` and `reset` paths are untouched.
  - `hook_main`: `except (TypeError, ValueError, RecursionError)`.
  - The module docstring gains one paragraph. The Residuals bullets are untouched: the D-14c grep count is 0, and 71-04 rewrites them.
- Mutants caught: size test removed, regular-file test removed, absolute-path test removed, refusal exit 1, cross-check removed, recursion guard removed.

## Pin moves (for 71-REPLAY.md)

- `.github/scripts/test_stdlib_only.py`: shipped .py count 37 → 38 in both places, plus an assertion that `scripts/gitguard_entry.py` is in the list.

## Commits

- c200187e test(71-02): failing tests for gitguard_entry check, mutual check and 0-or-2 exits
- a27ebfa2 feat(71-02): gitguard_entry check and mutual script check (D-15, D-19)

## Verification

- Plan verify: PASS. 308 tests and 1147 subtests passed across the six files; the stdlib gate reports "38 shipped .py files; third-party imports: none"; hooks.json is unchanged.
- `-k "HookEntryCheck or HookExitCodes"`: 10 tests and 22 subtests passed.
- Python 3.11 venv (pytest 9.0.3): 245 tests and 802 subtests passed for test_hook_invocation_safe, test_gitguard and test_stdlib_only, none failing.
- Full repo suite (plugins/vibe-check/scripts + .github/scripts): 5239 passed, 3 skipped, 0 failed.
- HookDifferential and HookValidScript still pass: the 28 valid-script cases still equal 2.15.0.

## Deviations from Plan

- **[Rule 1 - Bug] Reproduced exit 1 sits in the parse step, not the attribution lines.** Found during Task 1. The plan's conditional fix was to move the attribution lines inside a guard. Those lines cannot raise, so that fix was dropped. The reproducing crash is in `json.loads` (RecursionError), so `RecursionError` was added to the existing parse guard in `hook_main`, which keeps the function's stated fail-open rule for malformed input. The mutant test `test_mutant_recursion_guard_removed` replaces the planned `test_mutant_attribution_guard_removed`. Files: gitguard.py. Commit: a27ebfa2.
- **[Plan inconsistency] Relative-path acceptance line.** One acceptance line runs `gitguard_entry.py check` by a relative path and expects 0. The plan's own interface contract (path as invoked; a relative path refuses) and the relative-row test with its mutant require exit 2. The contract was kept. The same command with the absolute path exits 0 with no output.

**Total deviations:** 2 (1 bug fix in a different location than the plan anticipated, 1 plan inconsistency). **Impact:** the 0-or-2 exit contract holds on every odd payload, and no scope was added outside this plan's files.

## Issues Encountered

None.

## Self-Check: PASSED

Ready for 71-03.

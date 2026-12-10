---
phase: 71-release-gate-publication-readiness
plan: 01
subsystem: git-safety hook
tags: [hook, measurement, onFailure, harness, differential]
requires: []
provides:
  - 71-HOOK-DECISION.md (measured B1/F1/C5/C5+onFailure + control on 3.11.14 and 3.14.5, rulings D-19/D-20)
  - harness block rule entry_blocks/call_blocked, TIMED_OUT, start_outcome timeout, json_edit index
affects: [71-02, 71-03, 71-04]
key-files:
  created:
    - .planning/phases/71-release-gate-publication-readiness/71-HOOK-DECISION.md
  modified:
    - plugins/vibe-check/scripts/test_hook_invocation_safe.py
key-decisions:
  - "C5+onFailure measured equal to the research table in every row on both Python versions; stop rule not triggered"
  - "BLOCKED is reported by the Phase 71 exit rule; planted-startup markers reported in a separate column (B1 rows exit 2 but ran repo startup code)"
requirements-completed: [GATE-07]
duration: ~35 min
completed: 2026-12-01
status: complete
---

# Phase 71 Plan 01: Hook form measurements and onFailure harness rule Summary

**Measured all four hook start-up forms on Python 3.11.14 and 3.14.5 (identical results). The chosen two-entry + `onFailure: block` form blocks every failure row except "all scripts 0 bytes". The offline harness now judges blocks through a single function, `entry_blocks`, that knows the `onFailure` field.**

## Interpreters

- Python 3.11.14 (`uv python find 3.11`)
- Python 3.14.5 (Homebrew)

## C5+onFailure verdict rows (both versions)

| Row | Verdict |
|---|---|
| present (28 cases) | equal to 2.15.0 |
| one script missing / 0 bytes / directory (each script) | BLOCKED |
| plugin root empty / absent, plugin folder empty | BLOCKED |
| all scripts missing | BLOCKED |
| all scripts 0 bytes | NOT BLOCKED (exit 0/0) |
| all scripts are directories | BLOCKED (exit 1/1, onFailure) |
| python3 off PATH | BLOCKED (cannot start, onFailure) |
| hook timeout | BLOCKED (timed out, onFailure) |
| relative / not-expanded root | runs the planted script, as 2.15.0 (D-20) |

Static portal check: B1, C5, C5+onFailure "no problem"; F1 "inline program, extra variable ($1), wildcard". The always-allow control is NOT BLOCKED on every failure row.

**Rows that differed from the research table:** none.

## Harness additions (test_hook_invocation_safe.py)

- `TIMED_OUT = "timed-out"`
- `entry_blocks(outcome, entry)` and `call_blocked(pairs)`, which hold the one block rule
- `start_outcome(..., timeout=None)` returns `TIMED_OUT`, and the child is killed and reaped
- `fail_open_rows` now decides through `call_blocked` over (outcome, entry) pairs
- `json_edit(text, edit, index=0)`
- `HookHarness` class with 9 tests: rule, timeout, live-unchanged, always-allow control, field-only directories control (both directions), field-ignored mutant, entry-B edit

## Commits

- b4bb884a docs(71-01): hook form measurements and owner rulings D-19, D-20
- 66e459b6 test(71-01): add failing HookHarness tests (RED)
- 67b6e12d test(71-01): hook harness models onFailure block and timeouts (GREEN)

## Verification

- Task 1 automated verify: PASS. All 14 rows recorded per form, and no shipped hook file changed
- Full harness file: 36 passed, 77 subtests, on 3.14.5 and on a 3.11 venv (pytest 9.0.3)
- Mutation check: removing the field test from `entry_blocks` fails 8 HookHarness tests, including the directories control

## Deviations from Plan

- **[Rule 2 - Test design] Control used two harness texts.** The plan's control text (two `python3 /dev/null` entries) cannot produce an exit-1 "directories" row, so the control has two halves. The always-allow text with the field stays fail-open on every row. A two-entry plugin-path text (`gitguard.py hook`, `guard.py`) shows "all scripts are directories" blocked with the field and fail-open without it. Both directions are asserted, as the acceptance criterion requires.
- **[Process] RED and GREEN committed separately** (TDD mode on). Both commits touch only the harness file.

**Total deviations:** 2 (test design, process). **Impact:** none on scope.

## Issues Encountered

None.

## Self-Check: PASSED

Ready for 71-02.

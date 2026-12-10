---
phase: 71-release-gate-publication-readiness
plan: 07
subsystem: release
tags: [release-gate, code-review, security-review, offline-gates, replay, differential, evidence]
requires: ["71-06"]
provides: ["candidate C 0842472a0def816c8be22111e2c178e24b7ac088 reviewed and gated offline (GATE-07)"]
affects: ["71-08", "71-09", "71-10", "71-11", "71-12"]
key-files:
  created:
    - .planning/phases/71-release-gate-publication-readiness/71-CANDIDATE-REVIEW.md
    - .planning/phases/71-release-gate-publication-readiness/71-FIX1-REVIEW.md
    - .planning/phases/71-release-gate-publication-readiness/71-FIX2-REVIEW.md
    - .planning/phases/71-release-gate-publication-readiness/71-FIX3-REVIEW.md
    - .planning/phases/71-release-gate-publication-readiness/71-REPLAY.md
  modified:
    - plugins/vibe-check/scripts/gitguard.py
    - plugins/vibe-check/scripts/test_hook_invocation_safe.py
    - plugins/vibe-check/scripts/test_readme_setup.py
    - README.md
    - plugins/vibe-check/README.md
    - .planning/phases/71-release-gate-publication-readiness/71-CANDIDATE.md
    - .planning/phases/71-release-gate-publication-readiness/71-VALIDATION.md
key-decisions:
  - "WR-01 (review agent's deeply nested hook input allowed) fixed in code this phase changed: on RecursionError the hook reads the top-level object field by field (_shallow_object) and applies the usual rules; the first raw-text fix over-blocked other agents and was replaced in fix round 2"
  - "WR-02: both hook texts state that the timeout and missing-Python rows need Claude Code 2.1.295 or later"
  - "Older-Claude-Code behaviour with the new hook/manifest fields (SA-01, incl. the deep-payload timeout on <2.1.295) cannot be observed offline: carried to the 71-08 D-22 owner rulings"
  - "Repair-table rows that are not repairs of 2.15.0 behaviour (in-milestone defects, controls, bookkeeping, owner-accepted) carry 'n/a (reason)', not MISSING"
requirements-completed: [GATE-07]
status: complete
duration: ~4 h
completed: 2026-12-02
---

# Phase 71 Plan 07: Candidate review and offline release gates Summary

**Review of the 2.16.0 candidate found one real hook fail-open (deeply nested review-agent input) and one missing version caveat; both fixed test-first through three reviewed fix rounds. New candidate `0842472a` passes every offline gate (suite, replay 170/0, stdlib 38, validator, hook matrix on 3.11 and 3.14, CI) with no unexplained difference from 2.15.0.**

## Candidate

- Final C: `0842472a0def816c8be22111e2c178e24b7ac088` (parent `af9cb328e51762214066fbf48871ac19cbce26d3`), plugins tree `30650ede10526ae9625a0e9cf54e431fc532943a`, version 2.16.0
- Superseded: `6a50a02ba0534d29130dfa617a79a1d50e5e27e0` (71-06), by the 71-07 review fixes; no live session ran on it
- CI https://github.com/thejuran/vibe-check/actions/runs/46813688655:
  - offline (3.11), CPython 3.11.18: 5638 passed, 2 skipped, 5 deselected, 10427 subtests; skipped set matches the recorded 2
  - offline (3.14), CPython 3.14.10: 5638 passed, 2 skipped, 5 deselected, 10427 subtests; skipped set matches the recorded 2

## Review dispositions (71-CANDIDATE-REVIEW.md)

Candidate review (deep code review of 15 files + security review): 0 critical, 2 warning, 6 info, 3 set aside; security: no high-confidence finding.

| Finding | Disposition |
|---|---|
| WR-01 review agent's deeply nested hook input allowed (71-02 RecursionError catch) | fixed: `e357848b`/`f2731562` (round 1, over-blocked) → `134a7cfd`/`af9cb328` (round 2, top-level reader) → `0842472a` (compact-JSON tests) |
| WR-02 timeout row stated without its Claude Code version | fixed: `cedbe2c9`/`ce3c5d7f` (sentence in both READMEs); model-only evidence for timeout/python3-missing carried to live sessions H and P |
| IN-01, IN-02, IN-03, IN-06 test quality | carried to 999.52 |
| IN-04 GitHub Enterprise host not declarable | carried: known limit in the 71-11 release notes; lock to 999.52 |
| IN-05 plugin README remedy wording | carried to the 71-08 timeout ruling |
| SA-01 older Claude Code and the new fields | carried to the 71-08 D-22 owner rulings |
| SA-02, SA-03 | no change: owner rulings D-19, D-20 |

Fix rounds (each fix diff reviewed for code and security before the candidate was re-recorded):

| Round | Diff | Code review | Security review | Outcome |
|---|---|---|---|---|
| 1 | `6a50a02b..ce3c5d7f` | WR-01 fix over-blocks fix agent / agent_id null / other plugins; WR-02 prefix half untested; 4 info | no high-confidence finding | fixed in round 2 |
| 2 | `ce3c5d7f..af9cb328` | WR-01 compact-JSON test gap; 2 info; SA-01 (timeout on old Claude Code) | no high-confidence finding | test gap fixed in round 3 |
| 3 | `af9cb328..0842472a` (test-only) | 2 info | not applicable (test-only) | loop closed |

Open owner stops: 0.

## Offline gates on C (71-REPLAY.md, evidence class OFFLINE)

| Gate | Raw result |
|---|---|
| G1 full suite | `5642 passed, 3 skipped, 2 warnings, 10408 subtests passed in 983.89s (0:16:23)` (the 3 recorded macOS skips) |
| G2 CI-left-out tests | `5 passed, 10 subtests passed in 0.23s` |
| G3 Phase 66 | `21 passed, 5127 deselected, 438 subtests passed`; `test_closeout_fresh.py` `90 passed, 2 skipped, 613 subtests passed`; `-k only_intended` `3 passed, 89 deselected, 397 subtests passed` |
| G3 Phase 67 | `18 passed, 161 deselected, 9 subtests passed` |
| G3 Phase 68 | `24 passed, 150 deselected, 25 subtests passed` |
| G3 Phase 69 | `24 passed, 41 deselected, 285 subtests passed`; helper + hook `-k differ` `13 passed, 100 deselected, 231 subtests passed` |
| G3 Phase 70 | `-k listed_differences` `3 passed, 110 deselected, 102 subtests passed`; section-5 locks `537 passed, 496 subtests passed` |
| G4 replay | runs compared 170, runs differing 0; score.py sha256 unchanged `c6488729…` |
| G5 stdlib | `38 shipped .py files; third-party imports: none` |
| G6 validator | v2.15: success false (README_MISSING, owner-ruled 71-05), ICON_MISSING, hosts not declared; C: `✔ Validation passed`, `Hosts: api.github.com (declared)` |
| G7 hook matrix | 3.14: `104 passed, 115 deselected, 162 subtests passed`; 3.11.14: `104 passed, 115 deselected, 162 subtests passed` |
| G12 CI | run 46813688655, both required checks success |

Repair table: rows for Phases 66 to 71 including the two 71-07 fixes; no MISSING cell. Intended differences: hook `LISTED_DIFFERENCES` 6 → 9 names (removed `python3-missing-notice`, `relative-script-path-blocked`; added `directory-blocked`, `python3-missing-blocked`, `timeout-blocked`, `deep nesting`, `review agent push, deep nesting`); pin moves stdlib 37 → 38 and README heading constants; `unexplained differences: none`.

## Carried for backlog 999.52

- Candidate review IN-01 (recovery lines of the two scripts not compared), IN-02 (gitguard.py relative-path clause has no mutant), IN-03 (two tautological harness tests), IN-04 lock part (hosts lock is a constant), IN-06 (.svg exempt from the size check)
- Security review note: a payload that is not one JSON object is still allowed (pre-existing, same as 2.15.0)
- Fix round 1 IN-02 (docstring / hooks.json description wording on unreadable input)
- Fix round 2 IN-01 (four benign uncaught mutants in `_shallow_object`; no assertion that a deep deny writes the block record), IN-02 (`_shallow_object` docstring overclaims structure checking)
- Fix round 3 IN-01 (compact mode strips separators in other fields), IN-02 (only one test asserts its payload is compact)

## For the owner at 71-08 (D-22 rulings)

- SA-01: whether Claude Code before 2.1.295 / 2.1.328 loads the hook and manifest with the new `onFailure`, `network` and `icon` fields. If it rejects them, the guard is absent there with no message. Options: observe one older install, or state a plugin-wide minimum Claude Code version. Includes the fix-round-2 note that a very large nested payload could time out (allowed) on Claude Code before 2.1.295.

## Deviations

- The first WR-01 fix (raw-text test) over-blocked other agents; the fix-diff review caught it and round 2 replaced it. One differential subtest in round 1's RED commit judged each hook entry instead of the call; corrected in the round-1 fix commit (a call is blocked when any entry exits 2).
- The full suite on the round-1 tree was stopped unfinished when round 2 began; the suite ran in full on the round-2 tree (5642 passed, 3 skipped) and again as G1 on the final candidate.
- A security reviewer's test calls wrote 8 lines to the gitignored `.turingmind/git-guard/blocks.jsonl`; removed, the 2 earlier lines kept.
- Repair-table rows that are not repairs of 2.15.0 behaviour carry "n/a (reason)" (15 rows), not MISSING.

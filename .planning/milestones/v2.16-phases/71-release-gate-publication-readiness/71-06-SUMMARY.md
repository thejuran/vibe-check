---
phase: 71-release-gate-publication-readiness
plan: 06
subsystem: release
tags: [candidate, readme, known-limits, dependabot, ci, push]
requires: ["71-05"]
provides: ["candidate C 6a50a02ba0534d29130dfa617a79a1d50e5e27e0 recorded in 71-CANDIDATE.md"]
affects: ["71-07", "71-08", "71-12"]
key-files:
  created:
    - .planning/phases/71-release-gate-publication-readiness/71-CANDIDATE.md
  modified:
    - README.md
    - plugins/vibe-check/scripts/test_readme_setup.py
    - plugins/vibe-check/scripts/test_public_claims.py
    - plugins/vibe-check/scripts/test_helper_invocation_safe.py
    - plugins/vibe-check/scripts/test_scope_bind_prose.py
key-decisions:
  - "Upgrade known-limit bullet worded without the Phase 68 lock phrases ('After upgrading from 2.15.0', 'not carried forward'), which that lock requires exactly once; the lock was not loosened"
  - "Known-limits block added to root_readme_units so the fail-closed qualification lock scans it"
requirements-completed: [GATE-07, GATE-09]
status: complete
duration: ~75 min
completed: 2026-12-02
---

# Phase 71 Plan 06: README for release 2.16.0 and exact candidate C Summary

**Root README relabelled for release 2.16.0 with a locked 7-bullet "Known limits in 2.16.0" list; candidate C = `6a50a02ba0534d29130dfa617a79a1d50e5e27e0` pushed and green on offline (3.11) and offline (3.14).**

## Candidate

- C: `6a50a02ba0534d29130dfa617a79a1d50e5e27e0` (parent `05fd394f7f32aca97c8194dd969e0aecd583fb0c`), version 2.16.0, plugins tree `d3489e922b221c1b2e90b44cee6d24658ba31659`
- Local full suite on the edited tree: 5635 passed, 0 failed, 3 skipped (the recorded macOS non-UTF-8-folder skips)
- CI https://github.com/thejuran/vibe-check/actions/runs/46807035300:
  - offline (3.11), Python 3.11.18: 5631 passed, 2 skipped, 5 deselected; skipped set matches the recorded 2
  - offline (3.14), Python 3.14.10: 5631 passed, 2 skipped, 5 deselected; skipped set matches the recorded 2
- Record commit (`.planning` only): `docs(71-06): record release candidate`; `git diff --quiet C HEAD -- . ':(exclude).planning'` holds

## Dependabot (D-11)

- `gh api repos/thejuran/vibe-check/dependabot/alerts` → HTTP 403 "Dependabot alerts are disabled for this repository."
- `gh pr list --repo thejuran/vibe-check --author app/dependabot --state open` → empty
- `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` → `38 shipped .py files; third-party imports: none`
- No setting changed.

## Known-limit bullets and their sources

1. Python 3 missing → blocked until installed or plugin disabled; needs Claude Code 2.1.295+ — README setup section `PYTHON_MISSING_SENTENCE` + `MIN_CLAUDE_CODE_SENTENCE` (test_readme_setup.py), 71-HOOK-DECISION.md (D-19), gitguard.py docstring `GUARD_PY_MISSING`
2. Both hook scripts empty → not blocked — 71-HOOK-DECISION.md (the one NOT BLOCKED row), `LIMIT_BOTH_EMPTY_ROOT`, gitguard.py `GUARD_RESIDUALS`
3. 2.15.0 in-progress default/PR/range/`--all` reviews archived, restart at pass 1, findings not carried — README "which phase and which saved progress" block upgrade bullet; ROADMAP 999.45 outcome; 68-REPLAY.md
4. `/review 12` in a GSD project is a PR number, as in 2.15.0 — ROADMAP 999.50 SA-01
5. `feat/a` and `feat-a` share one saved-progress file — README branch bullet (`README_SHARED_FILE` lock in test_scope_bind_prose.py); 999.50 / 68 WR-01/WR-02
6. Three-dot range `Reviewed:` line names `main`'s tip — ROADMAP 999.49 WR-02
7. "2.16.0 was not B3- or holdout-measured; v2.11 remains the last measured result." — `V216_NOT_MEASURED` lock (test_public_claims.py)

Left out by rule: relative-path hook change (D-20), internal review leftovers (D-16), anything about the plugin directory/portal (D-17) or a live check.

## Tasks

- Task 1 (TDD): RED run 45 failed / 399 passed (heading constants moved, KnownLimits class with 9 tests incl. mutants, public-claims `V215_LEAD` relabel + `V216_LEAD`/`V216_NOT_MEASURED`/`this-release-is-2.16.0` with 3 mutants); GREEN after README edits; all acceptance greps pass (7 bullets; required terms present; no forbidden words).
- Task 2: Dependabot review, full suite, commit C, push, CI green, 71-CANDIDATE.md committed and pushed; plan verify fence printed VERIFY PASS.

## Deviations from Plan

**[Rule 1 - Bug] Upgrade bullet duplicated Phase 68 lock phrases** — Found during: Task 1 GREEN | Issue: test_scope_bind_prose ReadmeChangesBlock requires "After upgrading from 2.15.0" and "not carried forward" exactly once; the first bullet draft repeated both (4 failures) | Fix: reworded the bullet; lock unchanged | Files: README.md | Verification: ReadmeChangesBlock passes; full suite 0 failed | Commit: 6a50a02b

`test_scope_trust_prose.py` (listed in files_modified) pins no release heading; no change needed.

**Total deviations:** 1 auto-fixed (wording). **Impact:** none on scope.

## Issues Encountered

None.

## Self-Check: PASSED

Ready for 71-07.

---
phase: 71-release-gate-publication-readiness
plan: 04
subsystem: git-safety hook + READMEs
tags: [hook, readme, wording-lock, portal-rule, tdd, mutants]
requires: [71-03]
provides:
  - live hooks.json = test_gitguard.TARGET_HOOKS_JSON (two exec-form python3 entries, each "onFailure": "block")
  - README locks TESTED_CASE_TERMS, LIMIT_BOTH_EMPTY_ROOT/PLUGIN, MIN_CLAUDE_CODE_SENTENCE, OLDER_VERSION_CLAIMS, hook_form, guard_doc_problems
affects: [71-05, 71-06, 71-08]
key-files:
  modified:
    - plugins/vibe-check/scripts/test_readme_setup.py
    - plugins/vibe-check/hooks/hooks.json
    - plugins/vibe-check/scripts/gitguard.py
    - README.md
    - plugins/vibe-check/README.md
key-decisions:
  - "Every README sentence matched the C5+onFailure table as written; no sentence adjusted"
  - "A blocking claim counts as qualified only next to the full tested-case list, the python-missing sentence, or the release note's 'unless both of the hook's scripts are empty' clause"
  - "The GREEN README/docstring text was produced mechanically from the test constants (with_chosen_text), so the locks and the files cannot drift"
requirements-completed: [GATE-07]
duration: 44 min
completed: 2026-12-01
status: complete
---

# Phase 71 Plan 04: Live two-entry onFailure hook with truthful README text Summary

**The live git-safety hook is now two plain `python3` entries, each with `"onFailure": "block"`, and both READMEs list exactly the cases the measured table reads BLOCKED, the one case it does not (both scripts empty), the python-missing blocking behaviour and the minimum Claude Code version (2.1.295; 2.1.328 for the network disclosure).**

## RED — `1b6bf888` test(71-04)

`test_readme_setup.py` re-baselined: `TESTED_CASE_TERMS` replaces `FOUR_CASE_TERMS`; `FALLBACK_MISSING_FRAGMENT`/`COMPLIANT_MISSING_FRAGMENT` form detection removed; `hook_form` decides the form from the entry shape (`two-entry`, `two-entry without onFailure`, `sh`, `single-entry`); new checkers `tested_case_problems`, `phase70_wording_problems`, `older_version_problems`, `guard_doc_problems`; `python_missing_problems` requires sentences 1 and 2 together under Required; `fail_closed_claim_problems` no longer needs "Python is available". Mutants build the Phase 71 text in memory with `with_chosen_text` (Phase 70 span → Phase 71 sentence; a no-op once GREEN).

Run on 3.14.5: `-k mutant` 47 passed; `-k "not mutant"` exit 1, 11 failed, 0 errors — every failure a live-README, live-hook or live-docstring assertion.

Mutants (all report the named problem): each tested-case term removed (both READMEs); both-empty limit removed; Phase 70 bullet/paragraph restored (D-12 reproduction: "Phase 70 wording present", "tested case not named: 10 seconds"); case list removed from the root bullet and the plugin paragraph; release-note limit clause removed; "corrupted script" overclaim; "always blocks" bullet appended; python-missing sentence removed / flipped back / moved under Optional; minimum-version sentence removed / 2.1.295 changed; owner python3 sentence removed / flipped back; older-version claim appended (both READMEs); sh entry (Phase 69 and Phase 70 3400e72c hooks.json); single-entry; onFailure removed from the target; reinstall commands removed; script-case clause removed; gitguard docstring Phase 70 bullet and full Phase 70 residuals restored.

## GREEN — `3dec1f8c` feat(71-04)

- hooks.json written as `TARGET_HOOKS_JSON`; `grep -c '"sh"'` = 0.
- Both READMEs: sentences 1–6 from the plan applied via `with_chosen_text`; setup sections still byte-parity; plugin README has no literal `python3`; neither README states anything about older Claude Code versions.
- `gitguard.py`: residual bullets (a)–(d); `ast.dump` with the docstring removed equal before and after (docstring-only change).

### Tests

- Four hook/README files on 3.14.5: 351 passed, 2095 subtests, 0 failed.
- Same four files on a uv 3.11.14 venv (pytest 9.0.3): 351 passed, 26 failed — all 26 in `test_helper_invocation_safe.py` (FlagMutants 24, Repro 1, CleanEnvDifferential 1), the user-site venv artifact recorded in 71-03 as failing identically before this phase; none in README/hook files.
- Full offline suite (3.14.5, macOS): **5604 passed, 3 skipped** (the three recorded non-UTF-8 folder skips), 0 failed, 0 errors, 24 min.

### Linux CI

Run https://github.com/thejuran/vibe-check/actions/runs/46790192081 on `3dec1f8c`:
- `offline (3.14)` success — `5600 passed, 2 skipped, 5 deselected, 2 warnings, 10399 subtests passed in 601.88s`; skip guard: "skipped set matches the recorded 2 for Python 3.14"
- `offline (3.11)` success — `5600 passed, 2 skipped, 5 deselected, 2 warnings, 10399 subtests passed in 639.14s`; skip guard: "skipped set matches the recorded 2 for Python 3.11"

### Validator

`claude plugin validate --profile directory plugins/vibe-check`: **✔ Validation passed**, 3 warnings: ICON_MISSING (expected; 71-05) and two ARCHIVE_OS_METADATA_FILE for `.DS_Store` and `docs/.DS_Store` — both untracked and gitignored (`.gitignore:22`), so not part of the committed plugin. (Hosts advice not printed in this run.)

## Deviations from Plan

- **[Rule 3 - Blocker] `tested_case_problems` collected by pytest as a test** (name starts with `test`). Marked `__test__ = False`, the file's existing pattern for `tested_version_problems`. Fixed before the RED commit.
- **[Design] `RELEASE_NOTE_LIMIT` qualifier.** Sentence 5 ("An empty ... script now blocks calls ..., unless both of the hook's scripts are empty") carries neither the full case list nor the python-missing sentence; its own limit clause is accepted as the qualifier, and removing it is a mutant. The both-empty sentences in the root bullet / plugin paragraph are deliberately *not* qualifiers, so removing the case list there is still reported.
- **[Design] Term mutants remove every occurrence of the term in the unit** (e.g. "empty" also appears in the plugin-folder case and the limit), so each term mutant is decisive.

**Total deviations:** 3 (1 auto-fix, 2 design notes). **Impact:** none on scope; every lock can fail.

## Issues Encountered

- The v2.12 holdout PreToolUse guard refused one diagnostic shell command (a `sed 's/ - .*//'` expression, the documented false positive); rerun without it. Nothing touched the holdout.

## Next

Ready for 71-05 (owner stop: icon choice). "10 seconds" stays in `TESTED_CASE_TERMS` pending the live timeout observation at 71-08.

## Self-Check: PASSED

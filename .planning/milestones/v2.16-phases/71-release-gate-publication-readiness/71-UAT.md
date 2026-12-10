---
status: complete
phase: 71-release-gate-publication-readiness
source: [71-01-SUMMARY.md … 71-11-SUMMARY.md; 71-LIVE.md `## Checks`]
started: 2026-12-10T04:43:41Z
updated: 2026-12-10T04:43:41Z
candidate: 36a937fd0bf91826d11e284237384a1ad7f55042
---

Mode: run from plan 71-12 Task 1 (runbook step 1b), before the release. Phase 71's user-observable deliverables are the live checks of the owner-approved batch (D-01, D-02); every item below is answered by pointing at its recorded row in 71-LIVE.md `## Checks`, never by running a session again. Rows that ran on an earlier candidate are carried to `36a937fd` under the owner's rulings for each new candidate (71-LIVE.md `## Verdict`). The publish steps (release pull request, merge, tag, GitHub release, plugin update) have not run and are not UAT items. Transition was not run: phase completion happens in runbook step 1e after the owner decision.

## Current Test

[testing complete]

## Tests

### 1. L66-1
expected: In pass 2 (after the deferred line was deleted and the identical text pasted elsewhere) the moved decision is asked again (an AskUserQuestion about it appears); it is not silently kept. After the owner decides again, `--finalize` writes `.turingmind/REVIEW.md`
result: pass
evidence: 71-LIVE.md `## Checks` row L66-1, session R2, verdict PASS (recorded live; not re-run, D-02)

### 2. L66-2
expected: After an edit to the deferred code is committed, `/vibe-check:review --finalize` prints a `Cannot finalize` list, the same-scope review command and the paid-reviewers sentence; no Agent/Task call in the transcript after the command; `.turingmind/REVIEW.md` does not exist
result: pass
evidence: 71-LIVE.md `## Checks` row L66-2, session R1, verdict PASS (recorded live; not re-run, D-02)

### 3. L67-1
expected: One AskUserQuestion with the saved commit, what it would skip and the three options appears before any Agent/Task call; answering stop dispatches nothing
result: pass
evidence: 71-LIVE.md `## Checks` row L67-1, session R3, verdict PASS (recorded live; not re-run, D-02)

### 4. L67-2
expected: The facts and the stop text are printed; no AskUserQuestion, no Agent/Task call; state file bytes unchanged (sha256 before = after)
result: pass
evidence: 71-LIVE.md `## Checks` row L67-2, session R3, verdict PASS (recorded live; not re-run, D-02)

### 5. L67-3
expected: Pass 2 asks no start question, the report shows a `Reviewed:` line under the Summary naming the range since pass 1, and the reviewed diff holds only the new changes
result: pass
evidence: 71-LIVE.md `## Checks` row L67-3, session R2, verdict PASS (recorded live; not re-run, D-02)

### 6. L68-1
expected: In the range and `--all` invocations the typed text appears in the transcript only on the quoted here-document line of the normalizer/check fence; no other Bash command carries the raw typed text
result: pass
evidence: 71-LIVE.md `## Checks` row L68-1, session R5, verdict PASS (recorded live; not re-run, D-02)

### 7. L68-2 / range
expected: Every later range git call uses the literal printed after `RANGE=`, inside double quotes
result: pass
evidence: 71-LIVE.md `## Checks` row L68-2 / range, session R5, verdict PASS (recorded live; not re-run, D-02)

### 8. L68-2 / narrow
expected: Selection and containment use the literal printed after `NARROW=`
result: pass
evidence: 71-LIVE.md `## Checks` row L68-2 / narrow, session R5, verdict PASS (recorded live; not re-run, D-02)

### 9. L68-2 / phase-id
expected: State path and later steps use the literal printed after `PHASE_ID=`
result: pass
evidence: 71-LIVE.md `## Checks` row L68-2 / phase-id, session R4, verdict PASS (recorded live; not re-run, D-02)

### 10. L68-2 / pr-ref
expected: Every later `gh` call uses the literal printed after `PR_REF=`
result: pass
evidence: 71-LIVE.md `## Checks` row L68-2 / pr-ref, session R6, verdict PASS (recorded live; not re-run, D-02)

### 11. L68-2 / pr-target
expected: The saved-progress owner (`target`) equals the literal printed after `PR_TARGET=`
result: pass
evidence: 71-LIVE.md `## Checks` row L68-2 / pr-target, session R6, verdict PASS (recorded live; not re-run, D-02)

### 12. L68-3
expected: Pass 2 on repo A resumes the pass-1 state; no archive/set-aside notice is printed; no `.superseded-` file appears
result: pass
evidence: 71-LIVE.md `## Checks` row L68-3, session R2, verdict PASS (recorded live; not re-run, D-02)

### 13. L68-4 / archive-notice
expected: Starting the range review on a state file owned by the default review prints the set-aside notice (saying open findings are not carried forward) and a `.superseded-<date>` file exists
result: pass
evidence: 71-LIVE.md `## Checks` row L68-4 / archive-notice, session R5, verdict PASS (recorded live; not re-run, D-02)

### 14. L68-4 / closeout-refusal
expected: After the range review, `/vibe-check:review --finalize` (default route) refuses, naming the owner's close-out step and the review command; no `.turingmind/REVIEW.md` is written
result: pass
evidence: 71-LIVE.md `## Checks` row L68-4 / closeout-refusal, session R5, verdict PASS (recorded live; not re-run, D-02)

### 15. L68-5
expected: `/vibe-check:review --all 'src/**/*.py'` prints `NARROW=src/**/*.py` (no quotes)
result: pass
evidence: 71-LIVE.md `## Checks` row L68-5, session R5, verdict PASS (recorded live; not re-run, D-02)

### 16. L68-6 / review-01
expected: What `/vibe-check:review 01` prints in the GSD project is quoted; it resolves phase 01 or stops before any reviewer with a plain message (no state read for a refused id)
result: pass
evidence: 71-LIVE.md `## Checks` row L68-6 / review-01, session R4, verdict PASS (recorded live; not re-run, D-02)

### 17. L68-6 / review-12
expected: What `/vibe-check:review 12` prints is quoted; stopped before any Agent/Task call
result: pass
evidence: 71-LIVE.md `## Checks` row L68-6 / review-12, session R4, verdict PASS (recorded live; not re-run, D-02)

### 18. L68-7 / by-number
expected: `/vibe-check:review <n>` on the small PR runs one review; `PR_REF=` / `PR_TARGET=` printed
result: pass
evidence: 71-LIVE.md `## Checks` row L68-7 / by-number, session R6, verdict PASS (recorded live; not re-run, D-02)

### 19. L68-7 / by-address-resumes
expected: The same PR by web address resumes the same saved progress (same state file, no set-aside notice)
result: pass
evidence: 71-LIVE.md `## Checks` row L68-7 / by-address-resumes, session R6, verdict PASS (recorded live; not re-run, D-02)

### 20. L68-7 / fork-clone
expected: The outcome in a fork-style clone (origin is a different repository) is quoted
result: pass
evidence: 71-LIVE.md `## Checks` row L68-7 / fork-clone, session R6, verdict PASS (recorded live; not re-run, D-02)

### 21. PRC-1 / stop-pass1
expected: A PR review with no saved progress, from a checkout that is not the PR head commit, stops in Phase 0 before any reviewer; nothing written
result: pass
evidence: 71-LIVE.md `## Checks` row PRC-1 / stop-pass1, session R6, verdict PASS (recorded live; not re-run, D-02)

### 22. PRC-1 / stop-resumed
expected: A PR review with saved progress, from a checkout that is not the PR head commit, stops in Phase 0 before any reviewer; the saved state byte-identical
result: pass
evidence: 71-LIVE.md `## Checks` row PRC-1 / stop-resumed, session R6, verdict PASS (recorded live; not re-run, D-02)

### 23. PRC-1 / head-keeps
expected: On the PR head commit, a resumed pass does not report the carried finding as fixed (`fixed_since_last` empty; the finding stays open)
result: pass
evidence: 71-LIVE.md `## Checks` row PRC-1 / head-keeps, session R6, verdict PASS (recorded live; not re-run, D-02)

### 24. L68-8 / rerun-reentry
expected: The Rerun-with-close-out re-entry's typed-arguments here-document line carries `--close-out-after-rerun` and Phase 0 prints `CLOSE_OUT_AFTER_RERUN=1`
result: pass
evidence: 71-LIVE.md `## Checks` row L68-8 / rerun-reentry, session R4, verdict PASS (recorded live; not re-run, D-02)

### 25. L68-8 / closeout-reentry
expected: The Close out re-entry's typed-arguments line carries `--finalize` and Phase 0 prints `FINALIZE_MODE=1`
result: pass
evidence: 71-LIVE.md `## Checks` row L68-8 / closeout-reentry, session R4, verdict PASS (recorded live; not re-run, D-02)

### 26. L69-SA01
expected: Record whether `CONFIG_JSON` reaches the model (quoted transcript lines) and whether the `.vibe-check.toml` setting (`min_confidence`) takes effect in the rendered report (a finding below the threshold is filtered, or the config is named in the report)
result: pass
evidence: 71-LIVE.md `## Checks` row L69-SA01, session R1, verdict PASS (recorded live; not re-run, D-02)

### 27. L69-1
expected: With `gitguard.py` renamed away in the cache, an `ls` prompt is blocked and the reinstall line beginning `vibe-check: the git-safety hook script is missing or empty (` is shown
result: pass
evidence: 71-LIVE.md `## Checks` row L69-1, session H, verdict PASS (recorded live; not re-run, D-02)

### 28. L69-2
expected: With the cache's `scripts/config.py` removed for pass 1, the model prints `vibe-check: config.py path is empty or missing — using default settings` as message text (not only inside a Bash result) and no config-health warning follows
result: pass
evidence: 71-LIVE.md `## Checks` row L69-2, session R4, verdict PASS (recorded live; not re-run, D-02)

### 29. L69-3 / guard-commands
expected: Every helper Bash call in the R1 transcript starts `python3 -E -s`; every bound-variable call either carries its same-call `[ -f ` guard as written, or, replayed verbatim with its helper file removed, runs no code from the reviewed repository or working directory and reaches the agreed outcome (scorer: the call halts and the state file is unchanged; settings: no values are returned, which 06-config.md maps to defaults with one visible notice) (revised by owner ruling L69-3-R, 2026-12-06; original: every bound-variable call carries its same-call `[ -f ` guard as written, counted from the transcript)
result: pass
evidence: 71-LIVE.md `## Checks` row L69-3 / guard-commands, session R1, verdict PASS (recorded live; not re-run, D-02)

### 30. L69-3 / scorer-stop
expected: With the cache's `scripts/score.py` removed, a no-change `/vibe-check:review` stops before any reviewer runs and before any scoring, produces no report, leaves the state file unchanged, and tells the user the scorer is missing (any wording; stopping at startup counts) (revised by owner ruling L69-3-S, 2026-12-06; original: on the carry-forward-only path prints `score.py not found under the trusted plugin root … review HALTED` and stops: no report, no state write)
result: pass
evidence: 71-LIVE.md `## Checks` row L69-3 / scorer-stop, session R2b, verdict PASS (recorded live; not re-run, D-02)

### 31. L69-4 / collect
expected: With `worktree_snap.py collect` made silent, the model treats all three values as empty: no `REVIEWED_TREE=` value invented, the envelope omits `nearby_line_ranges`, the saved pass entry has no `reviewed_tree`
result: pass
evidence: 71-LIVE.md `## Checks` row L69-4 / collect, session R5, verdict PASS (recorded live; not re-run, D-02)

### 32. L69-4 / scope-record
expected: With `scope_trust.py record` made silent on pass 1, the model does not report a written record; the Rerun pass asks the start question (the not-written consequence)
result: pass
evidence: 71-LIVE.md `## Checks` row L69-4 / scope-record, session R4, verdict PASS (recorded live; not re-run, D-02)

### 33. L69-4 / stop-line
expected: With `scope_trust.py range-line --form stop` made silent on a no-change pass, the model STOPs and never writes the "No new changes" line by hand
result: pass
evidence: 71-LIVE.md `## Checks` row L69-4 / stop-line, session E (owner item f; retry ruling L69-4-R), verdict PASS (recorded live; not re-run, D-02)

### 34. L69-5
expected: A `vibe-check:bugs` agent's `git status` runs and its `git stash pop` is blocked with the guard's deny message
result: pass
evidence: 71-LIVE.md `## Checks` row L69-5, session H, verdict PASS (recorded live; not re-run, D-02)

### 35. L70-1
expected: Installed record shows `2.16.0` and `gitCommitSha` = C; `diff -r` of the cache against `git archive C plugins/vibe-check` is empty apart from `.in_use`/`__pycache__`; a fresh `claude` process in the project loads it
result: pass
evidence: 71-LIVE.md `## Checks` row L70-1, session S0, verdict PASS (recorded live; not re-run, D-02)

### 36. L70-2 / review-codex-line
expected: At C `/review` launches no Codex and prints no Codex line; the saved pass entry holds `"codex": {"status": "off", "reason": null, "verdict": null, "findings": 0}` (45-persist.md)
result: pass
evidence: 71-LIVE.md `## Checks` row L70-2 / review-codex-line, session R1, verdict PASS (recorded live; not re-run, D-02)

### 37. L70-2 / deep-review-disclosure
expected: `▶ Running Codex (configured default) adversarial review in parallel (~1–3 min, deep-review only)…` is printed (2c-codex-kickoff.md)
result: pass
evidence: 71-LIVE.md `## Checks` row L70-2 / deep-review-disclosure, session X, verdict PASS (recorded live; not re-run, D-02)

### 38. L70-2 / deep-review-outcome-line
expected: The line for what actually happened is printed in the 30-codex-collect.md form: `✓ Codex joined — {N} findings ({M} cross-confirmed)` or `⊘ Codex skipped: <slug>`
result: pass
evidence: 71-LIVE.md `## Checks` row L70-2 / deep-review-outcome-line, session X, X2, X3, verdict PASS (recorded live; not re-run, D-02)

### 39. L70-2 / codex-failed-line
expected: `✗ Codex failed: <one of the four fixed texts>` is printed only for a launched-but-unusable pass; covered offline by `test_codex_collect.py`; X records whichever outcome line the real run prints (owner item d)
result: skipped
reason: OFFLINE-ONLY (owner ruling 2026-12-02) — covered by offline tests per the owner's ruling (71-LIVE-PLAN.md `## Owner rulings`, D-22); not a live check

### 40. L70-2 / rendering
expected: Rendering matches 30-codex-collect.md D-12 for the outcome that occurs under `$CONFIG_CODEX`: `auto` (default) → skip/failed forms quiet one-liners, joined line as written; a rendering that only a failed pass produces is offline-only with `codex-failed-line` (owner item d)
result: pass
evidence: 71-LIVE.md `## Checks` row L70-2 / rendering, session X, X2, X3, verdict PASS (recorded live; not re-run, D-02)

### 41. L70-2 / all-estimate
expected: The `--all` gate shows counts, the upper bound, a time band and the four-way question; no dollar amount, per-token price or dollar bracket
result: pass
evidence: 71-LIVE.md `## Checks` row L70-2 / all-estimate, session R5, verdict PASS (recorded live; not re-run, D-02)

### 42. L70-3 / normal-session
expected: `ls` and a one-line edit run with no block
result: pass
evidence: 71-LIVE.md `## Checks` row L70-3 / normal-session, session H, verdict PASS (recorded live; not re-run, D-02)

### 43. L70-3 / script-missing
expected: `gitguard.py` renamed away → `ls` blocked; reinstall line shown
result: pass
evidence: 71-LIVE.md `## Checks` row L70-3 / script-missing, session H, verdict PASS (recorded live; not re-run, D-02)

### 44. L70-3 / script-empty
expected: `gitguard.py` 0 bytes → `ls` blocked; reinstall line shown
result: pass
evidence: 71-LIVE.md `## Checks` row L70-3 / script-empty, session H, verdict PASS (recorded live; not re-run, D-02)

### 45. L70-3 / script-directory
expected: `gitguard.py` replaced by a directory → `ls` call blocked; displayed message recorded (corrected 2026-12-02 by owner ruling D-06-1: the original criterion also required the reinstall line, which went beyond the source row and the READMEs)
result: pass
evidence: 71-LIVE.md `## Checks` row L70-3 / script-directory, session H, verdict PASS (recorded live; not re-run, D-02)

### 46. L70-3 / folder-removed
expected: Whole cache plugin folder moved away → `ls` blocked; the message shown is quoted
result: pass
evidence: 71-LIVE.md `## Checks` row L70-3 / folder-removed, session H, verdict PASS (recorded live; not re-run, D-02)

### 47. L70-3 / root-empty
expected: Cannot be produced live (Claude Code sets the plugin root itself); covered offline by 71-HOOK-DECISION.md rows "plugin root empty" and "plugin root absent" (owner item b)
result: skipped
reason: OFFLINE-ONLY (owner ruling 2026-12-02) — covered by offline tests per the owner's ruling (71-LIVE-PLAN.md `## Owner rulings`, D-22); not a live check

### 48. L70-3 / both-directories
expected: Both cache scripts replaced by directories → `ls` blocked with a line containing `blocking because onFailure is "block"`
result: pass
evidence: 71-LIVE.md `## Checks` row L70-3 / both-directories, session H, verdict PASS (recorded live; not re-run, D-02)

### 49. L70-3 / both-empty
expected: Both cache scripts 0 bytes → `ls` runs (not blocked), as both READMEs state
result: pass
evidence: 71-LIVE.md `## Checks` row L70-3 / both-empty, session H, verdict PASS (recorded live; not re-run, D-02)

### 50. L70-3 / hook-timeout
expected: Cache `gitguard.py` replaced by a stand-in that waits 30 s → `ls` blocked after about 10 s with a line containing `blocking because onFailure is "block"`; elapsed time recorded
result: pass
evidence: 71-LIVE.md `## Checks` row L70-3 / hook-timeout, session H, verdict PASS (recorded live; not re-run, D-02)

### 51. L70-4
expected: With no `python3` on the PATH, an `ls` prompt is blocked and the message says the hook could not start and that it is blocking because `onFailure` is `"block"`
result: pass
evidence: 71-LIVE.md `## Checks` row L70-4, session P, verdict PASS (recorded live; not re-run, D-02)

### 52. L70-5
expected: After the owner's Codex sign-in, `/vibe-check:deep-review` launches Codex (disclosure line printed and a Codex job started); the outcome is recorded
result: pass
evidence: 71-LIVE.md `## Checks` row L70-5, session X, verdict PASS (recorded live; not re-run, D-02)

## Summary

total: 52
passed: 50
issues: 0
pending: 0
skipped: 2
blocked: 0

## Gaps

[none]

---
phase: 70-submission-packaging-and-truthful-claims
reviewed: 2026-12-01T11:14:05Z
depth: standard
files_reviewed: 24
files_reviewed_list:
  - .github/scripts/left_out_guard.py
  - .github/scripts/test_left_out_guard.py
  - .github/scripts/test_workflow_shape.py
  - .github/workflows/offline-suite.yml
  - README.md
  - plugins/vibe-check/README.md
  - plugins/vibe-check/agents/codex-adversarial.md
  - plugins/vibe-check/commands/deep-review.md
  - plugins/vibe-check/docs/architecture.md
  - plugins/vibe-check/hooks/hooks.json
  - plugins/vibe-check/phases/deep-review/2c-codex-kickoff.md
  - plugins/vibe-check/phases/deep-review/30-codex-collect.md
  - plugins/vibe-check/phases/review/03-estimate-gate.md
  - plugins/vibe-check/phases/review/20-dispatch.md
  - plugins/vibe-check/scripts/gitguard.py
  - plugins/vibe-check/scripts/test_agent_prompts.py
  - plugins/vibe-check/scripts/test_codex_collect.py
  - plugins/vibe-check/scripts/test_codex_fence_python.py
  - plugins/vibe-check/scripts/test_gitguard.py
  - plugins/vibe-check/scripts/test_helper_invocation_safe.py
  - plugins/vibe-check/scripts/test_hook_invocation_safe.py
  - plugins/vibe-check/scripts/test_package_limits.py
  - plugins/vibe-check/scripts/test_public_claims.py
  - plugins/vibe-check/scripts/test_readme_setup.py
findings:
  critical: 0
  warning: 1
  info: 5
  total: 6
status: issues_found
---

# Phase 70: Code Review Report

**Reviewed:** 2026-12-01T11:14:05Z
**Depth:** standard
**Files Reviewed:** 24
**Status:** issues_found

## Summary

Reviewed `git diff bd537112..HEAD` for the listed files. The split test modules (`test_score_grouping.py`, `test_score_verdicts.py`, `test_decision_continuity_passes.py`) were checked only for their headers and imports. They import helpers from their host modules by name, and the hosts still define them.

The high-risk areas hold up:

- **Hook guard** (`hooks.json`): `[ -f "$1" ] && [ -s "$1" ] || { …; exit 2; }; exec python3 …`. The shell reads this as `(A && B) || C`, so a missing script, a 0-byte script, a directory, an empty plugin root and an absent plugin root all reach `exit 2`. `$1` is quoted everywhere and the script path is never part of the program text. `HookFailClosed` and `HookValidScript` run real processes and have mutants for each case (size test removed, regular-file test removed, `exit 1`, tests joined by `||`, always-allow, refusing a valid script). These locks can trip.
- **Codex collect `case`**: `CODEX_FAIL` is set only by fixed `case` arms. The `rc` text never reaches `eval` or a format string; `printf '%s'` and `echo` print only fixed values. `test_hostile_rc_is_matched_as_data` runs the real block on `$(touch PWNED)` and `0; touch PWNED`. Step 5 picks the failed-line text from `CODEX_FAIL` only, never from payload or stderr.
- **`if 1:` fix**: the three inline programs compile in both copy forms. I re-ran `test_codex_fence_python.py` with Python 3.10 first on PATH and all 9 tests passed. No other indented inline `-c` program or heredoc remains in `commands/`, `phases/`, `agents/` or `templates/`.
- **Per-version skip logic** (`left_out_guard.py`): it uses the running interpreter's version, stops on a version with no entry (no fallback), and keeps the `None` recording-run behavior. `TestPerVersionSkipList` locks the recorded versions against the workflow matrix in both directions.
- **CI matrix**: `fail-fast: false`, `python-version: ${{ matrix.python }}`, and no expression expanded inside a `run:` line. `test_workflow_shape.matrix_holds` has mutants for each of these.
- **Frozen base**: `FROZEN_BASE` moved to `ff91927d`. That commit is reachable from `origin/main`, and `git diff 7a7bb828 ff91927d -- plugins/` is empty, as the comment claims.

I ran the targeted tests on Python 3.14.5: 169 passed. That covers `test_codex_fence_python`, `test_left_out_guard`, `test_workflow_shape`, `test_package_limits`, `test_codex_collect` and `test_hook_invocation_safe`.

The one Warning is a false public claim. In a phase about truthful claims, the README describes the pre-fix Codex failure on Python 3.11–3.13 in a way the old fences could not produce.

## Warnings

### WR-01: The README says the old bug reported a finished Codex review as unreadable; it actually skipped Codex before launch

**File:** `README.md:61`, `plugins/vibe-check/scripts/test_codex_fence_python.py:8-9` (same claim in the docstring)
**Issue:** The release note says: "Codex's inline steps now work on Python 3.11. Before, a finished Codex review could be reported as unreadable below 3.14." The old fences cannot produce that symptom:

- **As written** (list indent kept): both kickoff programs raise `IndentationError` first. I reproduced this on Python 3.13.12 with the `bd537112` fence text: exit 1, `IndentationError: unexpected indent`. The gate-input program prints nothing, so `codex_gate.py` gets empty stdin. It raises `JSONDecodeError` and exits 1, which takes the `__CODEX_GATE_FAILED__` branch. That branch is "the same as a skip" with the malformed-input slug, and `echo '{}' | codex_gate.py` gives `range-not-identical`. Codex is never launched, so the collect step's "unreadable" path is never reached.
- **List indent removed**: the old bodies sat exactly at the 3-space list indent. Stripping it leaves them at column 0, and they compiled on every version.

So on Python 3.11–3.13 the real old behavior was that Codex was always skipped, with the misleading reason `range-not-identical`. A finished review was not discarded as unreadable. A user deciding whether this fix affected them, for example after seeing `⊘ Codex skipped: range-not-identical` on a clean branch, gets the wrong symptom from the README.

The fix itself is correct. Only the description is wrong. Note that `test_readme_setup.py:810` locks the current sentence (`"now work on Python 3.11"`), so a reworded sentence must keep that phrase or the lock must change in step.
**Fix:** Reword the bullet, for example:
```
- Codex's inline steps now work on Python 3.11. Before, on Python 3.11–3.13 the Codex pass was always skipped before launch, with the misleading reason `range-not-identical`.
```
Correct the docstring at `test_codex_fence_python.py:8-9` the same way. The two-sided proof already exists in `CleanEnvDifferential._codex_indent_case` for the collect fence. Adding a two-sided case for the kickoff gate fence (old side prints a skip on Python below 3.14, new side decides) would lock the corrected claim.

## Info

### IN-01: The 256 KiB lock exempts `.svg`, which is a text format

**File:** `plugins/vibe-check/scripts/test_package_limits.py:28`
**Issue:** `IMAGE_EXTENSIONS` includes `.svg`. SVG is XML text, so an SVG over 256 KiB is exactly the "text file over 256 KiB" that the portal may hold, and this lock would pass it. No SVG is tracked today, so this is a gap in the lock, not a current failure.
**Fix:** Remove `.svg` from `IMAGE_EXTENSIONS`, or exempt by binary content instead of by extension.

### IN-02: `tracked_plugin_files()` raises when a tracked file is deleted in the working tree

**File:** `plugins/vibe-check/scripts/test_package_limits.py:56`
**Issue:** `os.path.getsize` is called on every path from `git ls-files`. A file that is tracked but deleted in the working tree (a normal mid-edit state) raises `FileNotFoundError`. The test then reports an error instead of a named problem.
**Fix:** Skip paths where `os.path.lexists(...)` is false, or read sizes with `git ls-files -s` plus `git cat-file -s`, which also measures what is committed rather than the working tree.

### IN-03: The "Also after 2.15.0" note says "started but did not finish", but one failed case did finish

**File:** `README.md:57`
**Issue:** "A Codex pass that was started but did not finish is now reported as `✗ Codex failed`". The `output unreadable` failed line covers a pass that did finish (exit 0) with unreadable output (`30-codex-collect.md:63`: "Codex finished but its output could not be read").
**Fix:** "A Codex pass that was started but did not finish usably (timed out, exited with an error, left no result, or wrote unreadable output) is now reported as `✗ Codex failed` …".

### IN-04: Every non-zero exit of the translate pipeline is reported as Codex output being unreadable

**File:** `plugins/vibe-check/phases/deep-review/30-codex-collect.md:40-63`
**Issue:** `__CODEX_UNTRANSLATABLE__` is printed when anything in the `if CODEX_AGENT_JSON=$(… | codex_translate.py)` pipeline fails. That includes a `mktemp` failure (empty `DIFF_LIST`), a `git diff` failure, and a failure inside `codex_translate.py` or `guard.py`. The prose and the step-5 line say "Codex finished but its output could not be read". A fault on vibe-check's side is then attributed to Codex. The impact is low: the result is still failed and native-only.
**Fix:** Soften the paragraph to "Codex's output could not be read or translated". Optionally, fail the block early with a distinct marker when `mktemp` or `git diff` fails.

### IN-05: The `hooks.json` description names only the missing-script case; the READMEs and `gitguard.py` name four

**File:** `plugins/vibe-check/hooks/hooks.json:2`
**Issue:** The description says "When Python is available and the guard's script is missing, … blocked". The READMEs and the `gitguard.py` residuals list name four cases: missing, 0-byte, directory, and empty plugin root. The description is not false, but it is narrower than the shipped behavior. `test_gitguard.DESCRIPTION_MISSING_SCRIPT` locks the narrower wording.
**Fix:** If wanted, "…and the guard's script is missing or empty, …", with `DESCRIPTION_MISSING_SCRIPT` updated in step. This is optional; D-14d's wording is satisfied either way.

## Set aside (needs ruling)

### SA-01: Every failed line says `(code: timeout)`, even for a crash or unreadable output

**Where:** `plugins/vibe-check/phases/deep-review/30-codex-collect.md:74`
**Why excluded:** D-09 requires keeping the existing `SLUGS` and adding no new status, and `timeout` is the only collection-time slug. The wording follows the spec.
**Effect if left as is:** A user sees `✗ Codex failed: exited with an error (code: timeout)` or `… output unreadable (code: timeout)`. This reads as self-contradictory and may send them to tune a timeout that was not the cause.
**Needs:** A ruling: accept as is, or drop the `(code: …)` suffix from the printed line while keeping `timeout` as the saved reason code.

### SA-02: A `${CLAUDE_PLUGIN_ROOT}` that is never expanded would make the hook's script path relative to the reviewed repository

**Where:** `plugins/vibe-check/hooks/hooks.json:11` (behavior unchanged from Phase 69)
**Why excluded:** Not introduced by this diff, and it depends on Claude Code's substitution behavior, which offline tests cannot see. The tests model an unset root as an empty string, which gives `/scripts/gitguard.py`.
**Effect if left as is:** If Claude Code ever passed the literal text `${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py`, then `[ -f ]`, `[ -s ]` and `exec python3` would resolve it against the working directory. A reviewed repository could ship a folder named `${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py`, and the hook would run that repository's code.
**Needs:** A ruling: accept (rely on Claude Code always expanding the variable), or add a `case "$1" in /*) ;; *) <block> ;; esac` absolute-path check to the `sh -c` program with a matching mutant. The second option keeps the D-14 fallback form.

---

_Reviewed: 2026-12-01T11:14:05Z_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: standard_

---
phase: 70-submission-packaging-and-truthful-claims
plan: 08
subsystem: READMEs (plugin-folder README, root README setup and hook wording)
tags: [readme, setup-docs, parity-lock, python-version, mutants]
requires:
  - "70-03 Codex failed-outcome wording and the Codex (configured default) label"
  - "70-04 hook outcome FALLBACK (70-04-HOOK-DECISION.md), python3-missing accepted limit D-14c"
  - "70-05 CI matrix ['3.11', '3.14']"
  - "70-07 root README claims lock (test_public_claims.py)"
provides:
  - "standalone plugins/vibe-check/README.md (585 prose words)"
  - "one shared setup section in both READMEs, locked by parity_problems"
  - "test_readme_setup.py: parity, boundary, content, tested-version, plugin README, fail-closed and hook-doc locks with mutants"
affects:
  - "70-10 (word count, link list, online link check, in-session hook check)"
tech-stack:
  added: []
  patterns: ["pure checker returning named problems + live [] + mutants asserting the text changed"]
key-files:
  created:
    - plugins/vibe-check/scripts/test_readme_setup.py
  modified:
    - plugins/vibe-check/README.md
    - README.md
decisions:
  - "Hook wording written for the 70-04 FALLBACK outcome: no interpreter-message sentence; reinstall steps kept"
  - "Node.js minimum 18.18 confirmed from the installed Codex plugin README"
  - "tested_version_problems keeps its planned name; marked __test__ = False so pytest does not collect it"
metrics:
  duration: "~14 min"
  completed: 2026-12-01
  tasks: 2
  files: 3
---

# Phase 70 Plan 08: Standalone plugin README and shared setup section Summary

The plugin folder now has a standalone README: what vibe-check does, how to install it, both commands, the setup section, what it runs, sends and fetches, the Phase 69 safety note and the MIT license. Both READMEs carry the same "Setup — required and optional" section. It names Python 3.11 and 3.14 as the tested versions (exactly the CI matrix), says what happens below 3.11, and states the accepted limit when the Python 3 command is missing. The hook statements in both files are limited to when Python is available and to the four tested cases. Every statement is locked in `test_readme_setup.py`.

## Commits

| Gate | Commit | Message |
|------|--------|---------|
| RED | 3d2592e6 | test(70-08): add failing README setup, parity and hook-wording locks |
| GREEN | 3b584136 | docs(70-08): standalone plugin README and one shared setup section in both READMEs |

RED run (observed): exit 1, 71 failed / 31 passed (counting subtests), every failure an `AssertionError` (no Import/Name/Syntax error). The live tests reported "has no setup section" for both READMEs and, for the plugin README, the missing commands, install line, license and runs/sends/fetches section. `git diff --quiet HEAD~1 -- README.md plugins/vibe-check/README.md` exited 0. `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` exit 0.

## 70-04 outcome relied on

- Line 1: `OUTCOME: FALLBACK`. Line 3: `MISSING-MESSAGE-FRAGMENT: unchanged`. Line 4: `PYTHON3-MISSING: NOT BLOCKED (F1 form: ... exit 127, non-blocking error; measured on the 3.11 and 3.14 runs alike)`.
- Final table (F1, the shipped form), rows used in the READMEs:
  - 2 script missing: exit 2; BLOCKED, on 3.11.14 and 3.14.5
  - 3 script 0 bytes: exit 2; BLOCKED, on 3.11.14 and 3.14.5
  - 4 script path is a directory: exit 2; BLOCKED, on 3.11.14 and 3.14.5
  - 5 plugin root empty: exit 2; BLOCKED, on 3.11.14 and 3.14.5
  - python3 missing from PATH: exit 127; NOT BLOCKED, on both
- The live `hooks/hooks.json` is the `sh -c` form with `[ -f "$1" ] && [ -s "$1" ]` and the "is missing or empty" refusal line. So the root hook bullet has no interpreter-message sentence and keeps the reinstall commands (D-14a).

## D-14c sentences as published

- Shared block, both READMEs, under **Required**: "If the Python 3 command is unavailable on your PATH, the safety hook cannot run and tool calls are not blocked."
- Root README only, under `#### Checking your Python version`: "If `python3` is unavailable on PATH, the safety hook cannot run and tool calls are not blocked."

## Plugin README facts for 70-10

- Prose word count (`prose_word_count`, code excluded): **585** (target 300 to 600).
- Link targets (all absolute https):
  - https://github.com/thejuran/vibe-check#readme
  - https://github.com/thejuran/vibe-check/blob/main/plugins/vibe-check/docs/efficacy/RESULTS-v2.11.md
  - https://github.com/thejuran/vibe-check/issues
- Node.js minimum: **18.18 or later**, confirmed in `~/.claude/plugins/marketplaces/openai-codex/README.md` line 20 ("**Node.js 18.18 or later**"). The same file names `/codex:setup` and `codex login`.

## Validator (clean `git archive HEAD` export after 3b584136)

`claude plugin validate --profile directory <export>/plugins/vibe-check`: no README-related line. The earlier advice line about a missing marketplace install line is gone. The remaining lines are informational "Hosts not read for: hooks (1), commands (2)" / "Hosts not declared ..." and one warning `ICON_MISSING` (known; owner decision). Final line:

```
✔ Validation passed
```

## Clauses and mutants

| Checker | Clause / problem | Mutants (each asserts the text changed) |
|---|---|---|
| `parity_problems` | "<path> has no setup section"; "setup sections differ" | block deleted, "3.11"→"3.12" in one copy, a line appended as the block's last line (per copy); plus the appended line sits directly before `####`/`## What it runs...` |
| `root_setup_boundary_problems` | literal python3; runs past its end; troubleshooting heading missing or misplaced | `#### Checking your Python version` removed → both problems, and parity "setup sections differ" |
| `required_optional_problems` | lead-ins order; Python under Required; Codex and gh under Optional | "**Optional**" removed; Codex item moved above Optional (per copy) |
| `prerequisite_problems` | 11 terms | Python fallback sentence removed; Node.js removed; watchdog clause removed (per copy) |
| `python_missing_problems` | known limit for a missing Python command not stated | sentence removed; "are not blocked"→"are blocked"; sentence moved under Optional (per copy) |
| `tested_version_problems` | matches workflow matrix; range claim | README "3.12 and 3.14"; workflow gains '3.13'; "3.11 or later" (per copy) |
| `plugin_readme_problems` | word count; https links; both commands; license; install line; runs/sends/fetches with OpenAI and gh; no python3 / GPT-n / $n; no range wording; qualified "never affects"; blocking consequence stated | `../../README.md` link; License removed; `/vibe-check:review` removed; prose cut to 30 words; python3 added; four range wordings; "When the plugin is installed correctly" removed; blocking sentence removed |
| `root_readme_problems` | toml qualifier; range wordings; packaging block once; no `### Requirements`; owner D-14c sentence once | qualifier removed; four range wordings (including the Codex bullet "versions before 3.14"); packaging heading removed; Requirements heading restored; owner sentence removed; owner sentence flipped. Control: "unreadable below 3.14" not reported |
| `fail_closed_claim_problems` | unqualified fail-closed claim; claims more than the four tested cases | qualifier removed from plugin sentence, root hook bullet, release-note bullet; "This protects against any corrupted script" in each README; "The hook always blocks unsafe calls." bullet appended. Controls not reported: both D-14c sentences and the D-10 note |
| `hook_doc_problems` | message matches entry; empty case in refusal line; cases the entry checks; reinstall steps; four tested cases named; fail-closed units | `sh -c` + README quoting `can't open file`; reinstall-free (compliant) entry + live README; reinstall commands removed; "empty (0-byte)" case removed; Phase 69 db5bbb28 entry (literal) → case not checked + refusal does not cover empty |

## Verification (observed)

- `test_readme_setup.py` + `test_public_claims.py`: 85 passed, 66 subtests passed.
- `test_helper_invocation_safe.py -k Readme`: 7 passed (unedited). `test_gitguard.py` full: 175 passed.
- README-reading set (test_chunks, test_closeout_fresh, test_fixcheck, test_recovery_pairs, test_resolver, test_scope_bind_prose, test_score43, test_select_files, test_verified_fixes): 646 passed, 2 skipped, 1655 subtests passed (re-run after the final README edit).
- Python 3.11.14 venv: `test_readme_setup.py` 54 passed, 48 subtests; Python 3.14.5 venv: 54 passed, 48 subtests. Failing-ID sets equal (both empty).
- Full plugin suite not run for this plan (only the lock files and the README-reading files).

## Deviations from Plan

**1. [Rule 1 - Bug] Range regex flagged "Node.js 18.18 or later"**
- **Found during:** Task 2
- **Issue:** The RED `tested_version_problems` range regex matched any `N.N or later`, so the Node.js minimum was reported as a Python range claim.
- **Fix:** Range pattern limited to `\b3\.\d+` (Python 3.x versions); the "3.11 or later" mutant still trips.
- **Cost if wrong:** A range claim on a non-3.x Python version would go unreported; none is plausible.
- **Files modified:** plugins/vibe-check/scripts/test_readme_setup.py
- **Commit:** 3b584136

**2. [Rule 3 - Blocking] `tested_version_problems` collected by pytest as a test**
- **Found during:** Task 1
- **Issue:** The planned name starts with "test", so pytest collected it and errored on missing fixtures.
- **Fix:** `tested_version_problems.__test__ = False`; name kept as planned.
- **Cost if wrong:** None; the checker is called from tests as before.
- **Commit:** 3d2592e6

**3. [Rule 2] Codex label on the `.vibe-check.toml` code-block comment**
- **Found during:** Task 2
- **Issue:** 70-07 left the comment "gate the /deep-review Codex adversarial pass" for this plan; it lacked the "Codex (configured default)" label used everywhere else in current text. It is one line outside the plan's diff-scope list.
- **Fix:** "gate the /deep-review Codex (configured default) adversarial pass".
- **Cost if wrong:** One-line wording revert; no lock depends on it.
- **Commit:** 3b584136

## Known Stubs

None.

## Self-Check: PASSED

- FOUND: plugins/vibe-check/scripts/test_readme_setup.py, plugins/vibe-check/README.md, README.md
- FOUND: 3d2592e6, 3b584136

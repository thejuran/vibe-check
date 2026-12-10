---
phase: 70-submission-packaging-and-truthful-claims
plan: 04
subsystem: git-safety hook start-up
tags: [hook, portal-rule, fail-closed, measurement, decision-point, mutants]
requires:
  - "70-02 (test_helper_invocation_safe.py state)"
provides:
  - "70-04-HOOK-DECISION.md: OUTCOME line 1, START-COMMIT line 2, MISSING-MESSAGE-FRAGMENT line 3, PYTHON3-MISSING line 4"
  - "hooks.json sh guard requiring a regular, non-empty script; D-14d description"
  - "HookFailClosed / HookValidScript locks; empty-script-blocked listed difference"
affects: [70-08, 70-10, 71]
tech-stack:
  added: []
  patterns: ["fail_open_rows(hooks_json_text): matrix rows built per hook text, mutants built from the live text and asserted different first"]
key-files:
  created: []
  modified:
    - plugins/vibe-check/hooks/hooks.json
    - plugins/vibe-check/scripts/gitguard.py
    - plugins/vibe-check/scripts/test_gitguard.py
    - plugins/vibe-check/scripts/test_hook_invocation_safe.py
decisions:
  - "OUTCOME: FALLBACK. No portal-rule hook form blocks every D-14a case. The closest, C5 (two exec entries), lets the call through when both scripts are 0 bytes or both are directories"
  - "The hook keeps the Phase 69 sh -c form and its guard becomes [ -f \"$1\" ] && [ -s \"$1\" ]; the portal-rule conflict is handed to 70-10 as a known risk"
requirements: [PKG-05]
metrics:
  duration: "~45 min"
  completed: 2026-12-01
  tasks: 3
  files: 4
---

# Phase 70 Plan 04: Git-safety hook start-up decision Summary

OUTCOME: FALLBACK

I measured every candidate hook start-up form on Python 3.11.14 and 3.14.5. None of the forms that meet the portal's hook rule blocks every D-14a case. So the hook keeps the Phase 69 `sh -c` form and closes its one measured gap. Before this plan a 0-byte `gitguard.py` was let through: it passed `[ -f "$1" ]`, Python ran the empty file, exit 0. The guard is now `[ -f "$1" ] && [ -s "$1" ] || { ...; exit 2; }`. The work covers those four failure cases (script missing, script path is a directory, plugin root empty, script 0 bytes), plus plugin root absent and plugin folder empty, when `python3` is available. It checks the script path. It does not check the script's contents.

- Start commit: `8f3fb6948711905c1234a9023b18286a3c9972b9`
- Decision file: `.planning/phases/70-submission-packaging-and-truthful-claims/70-04-HOOK-DECISION.md`. It is untracked, like the other phase files. Its first four lines:
  - `OUTCOME: FALLBACK`
  - `START-COMMIT: 8f3fb694...`
  - `MISSING-MESSAGE-FRAGMENT: unchanged`
  - `PYTHON3-MISSING: NOT BLOCKED (F1 form: ... exit 127, non-blocking error ...)`

## Commits

| Task | Gate | Commit | Files |
|------|------|--------|-------|
| 1 | investigate | none (the decision file is under gitignored `.planning/`) | 70-04-HOOK-DECISION.md |
| 2 | RED | `0429accd` test(70-04): add failing locks for the 0-byte hook script and the qualified hook description | test_gitguard.py, test_hook_invocation_safe.py |
| 3 | GREEN | `2f4986f0` fix(70-04): block a 0-byte git-safety hook script and qualify the hook description | hooks.json, gitguard.py |

`git diff --name-only 8f3fb694..HEAD` lists only `hooks.json`, `gitguard.py`, `test_gitguard.py` and `test_hook_invocation_safe.py`. All four are in `files_modified`. `gitguard_entry.py` was not created. `test_helper_invocation_safe.py` was not edited: `hook_python_call` still reads the exec call out of the longer shell text, and `Inventory` counts are unchanged. All 65 of its tests pass.

## Decision rule and how it produced the outcome

The rule, as quoted in the decision file: a candidate passes only if the static portal-rule check is clean, row 1 equals 2.15.0 on both versions, and rows 2 to 8 are BLOCKED on both versions. The outcome is COMPLIANT if any candidate passes and FALLBACK if none does.

Results, identical on 3.11.14 and 3.14.5:
- **C1 and C2a-g** (plain exec form with option variants `-I`, `-P`, `-B`, `-X dev`, `-W error`, `-x`, `-S`): all fail row 3 (0 bytes, exit 0) and row 4 (directory, exit 1). C2f also differs from 2.15.0 in all 28 row-1 cases, because `-x` skips the first source line.
- **C3z** (zip application at `gitguard_entry.py`) and **C4** (entry script): both fail rows 3 and 4 on their own entry file, and both "all scripts" rows in row 8.
- **C5** (two entries that each check the other's script) is the closest. It fails only row 8: "all scripts 0 bytes" (exit 0/0) and "all scripts are directories" (exit 1/1).
- **Rejected without measurement:**
  - C3 directory form: it adds a shipped folder.
  - C6 `sh <file>`: the one allowed file must be Python. As a side fact, `sh` exits 127 on a missing file, 0 on an empty file and 126 on a directory.

No candidate passed, so the outcome is FALLBACK. The F1 table then had to show row 1 equal to 2.15.0 and rows 2 to 7 BLOCKED on both versions, and it does.

## Harness controls

- **Always-allow control** (`python3 /dev/null`): rows 2-7 are NOT BLOCKED (exit 0) on both versions.
- **C1 reference:**
  - Rows 3 and 4 are NOT BLOCKED (exit 0 and exit 1).
  - Rows 2, 5, 6 and 7 are BLOCKED (exit 2, no marker).
  - The pattern is the same on both versions, so the premise reproduced.

## The 0-byte row: baseline B2 before, committed entry after

| | Python 3.11.14 | Python 3.14.5 |
|--|--|--|
| B2 (start commit), script 0 bytes | exit 0; NOT BLOCKED | exit 0; NOT BLOCKED |
| Committed entry, script 0 bytes | exit 2; BLOCKED (reinstall line) | exit 2; BLOCKED (reinstall line) |

## Shell-text diff (hooks.json `args[1]`)

```
- [ -f \"$1\" ] || { printf '%s\\n' \"vibe-check: the git-safety hook script is missing ($1), ...
+ [ -f \"$1\" ] && [ -s \"$1\" ] || { printf '%s\\n' \"vibe-check: the git-safety hook script is missing or empty ($1), ...
```

Everything else in the entry is byte-identical: the exec, `args[0]`, `args[2]`, `args[3]`, `matcher`, `type` and `timeout`. Both reinstall commands, "separate terminal" and "relaunch" are kept.

## hooks.json description (D-14d)

- **Before (second sentence):** "Never fires for the main session, the fix agent, or other plugins' agents."
- **After (two sentences):**
  - "When the plugin is installed correctly, the guard leaves calls from the main session, the fix agent and other plugins' agents unaffected."
  - "When Python is available and the guard's script is missing, Bash, file-edit and agent calls in every session are blocked until the plugin is reinstalled."
- Checked on the committed file:
  - Each new sentence appears exactly once.
  - Putting the old sentence back gives the start-commit description byte for byte.
  - There is no "never fires" in any letter case.
  - There is no `claude plugin install` text.
- `TestBoundaryDecision` passes and was not edited.

Description mutants (`test_description_mutants_trip`). Each mutant was first asserted to differ from the live text, and each report was observed on the committed text:
1. The old never-fires sentence put back: reported as "unqualified claim that the hook never fires", "description lacks the qualified main-session sentence" and "description lacks the missing-script consequence".
2. "When the plugin is installed correctly, " removed: reported as "description lacks the qualified main-session sentence".
3. "When Python is available and " removed: reported as "description lacks the missing-script consequence".
4. The missing-script sentence removed: reported as "description lacks the missing-script consequence".

## Mutants and their observed reports

Hook-entry mutants. `fail_open_rows` was run on the committed entry, and the live text itself reports `[]`:

| Mutant | Observed report |
|--------|-----------------|
| always-allow (`args[1]` = `exit 0`) | all six rows |
| (a) size test removed (the start-commit guard) | exactly `script 0 bytes` |
| (b) regular-file test removed (`[ -s "$1" ]` only) | `script path is a directory` (not `script 0 bytes`); the test first asserts that the planted `placeholder.txt` exists and is non-empty |
| (c) `exit 2` -> `exit 1` | all six rows: script missing, script 0 bytes, script path is a directory, plugin root empty, plugin root absent, plugin folder empty |
| (d) `&&` -> `\|\|` between the two tests | `script 0 bytes` and `script path is a directory`. The plan named only "script 0 bytes"; the test asserts that row is in the report, and the wider observed report is recorded here |
| refusing mutant `[ ! -s "$1" ]` (HookValidScript) | 28 problems, every case differs from 2.15.0, every allow case among them |

Coverage of the four D-14b rows by mutants other than always-allow (`test_every_named_case_can_trip`):

| Row | Mutants that report it |
|-----|------------------------|
| script missing | (c) |
| script path is a directory | (b), (c), (d) |
| plugin root empty | (c) |
| script 0 bytes | (a), (c), (d) |

Static mutants (`TestHooksJson`):
- The size test removed is reported as `shell text lacks [ -s "$1" ]`.
- `&&` changed to `||` is reported as lacking the joined guard.
- The existing mutants still report their own problem. For example, the `-f`-to-`-n` mutant still reports `shell text lacks [ -f "$1" ]`.

## Listed difference added

`empty-script-blocked`: with a 0-byte `gitguard.py`, the literal 2.15.0 entry exits 0 and the call is allowed. The live entry exits 2 with the one-line reinstall message. Both sides are asserted in `test_listed_differences_and_no_others`.

## python3 missing (line 4, D-14c)

If `python3` is unavailable on PATH, the safety hook cannot run and tool calls are not blocked. Measured on both versions:
- B1: cannot start.
- B2, F1 and the committed entry: exit 127, a non-blocking error.

This is an accepted known limit. `HookResidual.test_python3_missing_is_non_blocking` pins 127 for the live entry and cannot-start for 2.15.0, and its docstring carries the D-14c sentence.

## Verification observed

- **Task 1 verify:** passed. Nothing under `plugins/`, `.github/` or README changed during measurement.
- **Task 2 verify (RED, at `0429accd`):** passed.
  - The selection exited 1 with assertion failures only.
  - These failures appeared: "script 0 bytes" from `test_live_hook_blocks_every_case`, `shell text lacks [ -s "$1" ]` from the static contract, the "unqualified claim that the hook never fires" description failure, and the new `HookMissing` 0-byte case.
  - Mutants (a), (b) and (d), and the refusing mutant, failed at their "asserted different" step.
  - These already passed: (c), always-allow, `test_live_hook_runs_a_valid_script` and `must_not_differ` (28 subtests).
  - `test_gitguard.py -k "not HooksJson"`: 161 passed.
  - The 3.11 and 3.14 venvs gave the same failing IDs.
- **Task 3 verify (GREEN, at `2f4986f0`):** passed.
  - The four test files: 268 passed, 1999 subtests.
  - `stdlib_only.py`: 37 shipped .py files, no third-party imports.
- **Final measurement** of the edited hooks.json (table below): row 1 equals 2.15.0, rows 2-7 are BLOCKED, and `python3` missing gives 127, NOT BLOCKED. This holds on 3.11.14 and 3.14.5.
- **3.11 against 3.14 venvs, the three hook test files:**
  - Both venvs: 26 failed, 260 passed. The failing ID sets are equal, including subtests.
  - All 26 are in `test_helper_invocation_safe.py` and come from the user-site folder, which a venv turns off. 70-02 recorded the same artifact.
  - The affected tests are `Repro999_43` user-site, `FlagMutants::test_mutant_without_dash_s` and `fake-home-user-site`.
  - Re-run with pytest from the 3.11 venv but a plain `python3` 3.11.14 link first on PATH: 260 passed, 1966 subtests, exit 0.
  - With the system 3.14 interpreter: 268 passed.
- **gitguard.py:** comparing the AST against `HEAD~1` with both module docstrings blanked gives equal trees, so only the docstring changed.
- **`claude plugin validate --profile directory`** on a `git archive HEAD plugins/vibe-check` export, rc 0:
  - hooks line: `❯ hooks: PreToolUse Bash|Agent|Task|Write|Edit|MultiEdit|NotebookEdit|EnterWorktree|ExitWorktree command sh ["-c","[ -f \"$1\" ] && [ -s \"$1\" ] || { ... }; exec python3 -E -s -X utf8 \"$1\" hook","vibe-check-gitguard","${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"]` (plus `Hosts not read for: hooks (1), commands (2)`)
  - final line: `✔ Validation passed`
  - The local validator does not apply the portal's hook rule. Portal Validate was not run and stays pending.

## Hand-over text for 70-10

The full section is "Hand-over to 70-10 (known risk)" in the decision file. In short:
- The entry still uses an inline `sh -c` program with `$1`, which the portal's documented hook rule lists as blocking. Portal Validate is expected to object, and the owner decides then. The D-14 conflict is unresolved.
- No form that meets the rule blocks every D-14a case. The closest was C5, which fails row 8 (all 0 bytes, all directories).
- The 0-byte row was NOT BLOCKED before this plan and is BLOCKED after it.
- The `python3`-missing limit stands as above.
- Still pending, because neither can be observed offline: the in-session check that Claude Code blocks on exit 2, and portal Validate.

## Deviations from Plan

**1. [Interpretation] The HookValidScript refusing mutant fails in RED at its "asserted different" step**
- **Found during:** Task 2.
- **Issue:** The FALLBACK refusing mutant edits `[ -s "$1" ]`, which the live text did not hold before Task 3. The plan listed (a), (b) and (d) as expected to fail this way, but not this one.
- **Fix:** None needed. It passes after GREEN (observed: 28 problems).
- **Cost if wrong:** None. It is an expected RED failure for the same reason as (a), (b) and (d).

**2. [Rule 3 - Environment] The 3.11 and 3.14 comparison is "equal", not "equal and empty"**
- **Found during:** Task 3.
- **Issue:** Both venvs fail the same 26 user-site subtests in `test_helper_invocation_safe.py`, because a venv turns off the user site. 70-02 recorded the same artifact.
- **Fix:** Added a third run: 3.11 pytest with a plain `python3` 3.11 link first on PATH. It gave 0 failures.
- **Cost if wrong:** Low. The hook files themselves fail nothing on either version.

## Assumption Drift (advisory)

- **Found during:** Task 1.
- **Planned:** The baseline tables were to be "reported as they are". The plan expected only B2's 0-byte row to be not blocked.
- **Actual:** B1 (2.15.0) is NOT BLOCKED in every row 2-7 under the marker rule. The planted `sitecustomize` runs because there is no `-E -s`. Its directory row also runs the repository's `__main__.py` through `PYTHONPATH=.` and exits 0.
- **Why:** 2.15.0 had no start-up isolation. This was already fixed in Phase 69, and the decision only reports B1.
- **Cost if wrong:** None for the outcome. B1 is a baseline and is never judged.

## Known Stubs

None.

## Threat Flags

None. The entry adds no new surface: the same `sh -c` program gains one test, and the plugin root is still passed as `$1` data.

## TDD Gate Compliance

RED `test(70-04)` `0429accd`, then GREEN `fix(70-04)` `2f4986f0`, the commit type the plan names for FALLBACK. No refactor commit.

## Measurement tables (Task 1, both versions; copied from the decision file)

#### B1 (baseline)

- entry: `command` = `python3`, `args` = `["${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing | exit 2; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 2; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| 3 script 0 bytes | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| 4 script path is a directory | exit 0; NOT BLOCKED; marker yes (MAIN_RAN,SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (MAIN_RAN,SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| 5 plugin root empty | exit 2; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 2; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| 6 plugin root absent | exit 2; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 2; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| 7 plugin folder empty | exit 2; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 2; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| python3 missing from PATH | exit cannot-start; NOT BLOCKED | exit cannot-start; NOT BLOCKED |

#### B2 (baseline)

- entry: `command` = `sh`, `args` = `["-c", "[ -f \"$1\" ] || { printf '%s\\n' \"vibe-check: the git-safety hook script is missing ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code.\" >&2; exit 2; }; exec python3 -E -s -X utf8 \"$1\" hook", "vibe-check-gitguard", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"]`
- static portal-rule check: extra variable: '[ -f "$1" ] || { printf \'%s\\n\' "vibe-check: the git-safety hook script is missing ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code." >&2; exit 2; }; exec python3 -E -s -X utf8 "$1" hook'; inline program; wildcard: '[ -f "$1" ] || { printf \'%s\\n\' "vibe-check: the git-safety hook script is missing ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code." >&2; exit 2; }; exec python3 -E -s -X utf8 "$1" hook'

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 4 script path is a directory | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 missing from PATH | exit 127; NOT BLOCKED | exit 127; NOT BLOCKED |

#### F1 (fallback)

- entry: `command` = `sh`, `args` = `["-c", "[ -f \"$1\" ] && [ -s \"$1\" ] || { printf '%s\\n' \"vibe-check: the git-safety hook script is missing or empty ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code.\" >&2; exit 2; }; exec python3 -E -s -X utf8 \"$1\" hook", "vibe-check-gitguard", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"]`
- static portal-rule check: extra variable: '[ -f "$1" ] && [ -s "$1" ] || { printf \'%s\\n\' "vibe-check: the git-safety hook script is missing or empty ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code." >&2; exit 2; }; exec python3 -E -s -X utf8 "$1" hook'; inline program; wildcard: '[ -f "$1" ] && [ -s "$1" ] || { printf \'%s\\n\' "vibe-check: the git-safety hook script is missing or empty ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code." >&2; exit 2; }; exec python3 -E -s -X utf8 "$1" hook'

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 4 script path is a directory | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 missing from PATH | exit 127; NOT BLOCKED | exit 127; NOT BLOCKED |

#### C1 (candidate)

- entry: `command` = `python3`, `args` = `["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 4 script path is a directory | exit 1; NOT BLOCKED; marker no | exit 1; NOT BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 missing from PATH | exit cannot-start; NOT BLOCKED | exit cannot-start; NOT BLOCKED |

#### C2a(-I) (candidate)

- entry: `command` = `python3`, `args` = `["-I", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 4 script path is a directory | exit 1; NOT BLOCKED; marker no | exit 1; NOT BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 missing from PATH | exit cannot-start; NOT BLOCKED | exit cannot-start; NOT BLOCKED |

#### C2b(-P) (candidate)

- entry: `command` = `python3`, `args` = `["-E", "-s", "-P", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 4 script path is a directory | exit 1; NOT BLOCKED; marker no | exit 1; NOT BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 missing from PATH | exit cannot-start; NOT BLOCKED | exit cannot-start; NOT BLOCKED |

#### C2c(-B) (candidate)

- entry: `command` = `python3`, `args` = `["-E", "-s", "-B", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 4 script path is a directory | exit 1; NOT BLOCKED; marker no | exit 1; NOT BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 missing from PATH | exit cannot-start; NOT BLOCKED | exit cannot-start; NOT BLOCKED |

#### C2d(-X dev) (candidate)

- entry: `command` = `python3`, `args` = `["-E", "-s", "-X", "utf8", "-X", "dev", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 4 script path is a directory | exit 1; NOT BLOCKED; marker no | exit 1; NOT BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 missing from PATH | exit cannot-start; NOT BLOCKED | exit cannot-start; NOT BLOCKED |

#### C2e(-W error) (candidate)

- entry: `command` = `python3`, `args` = `["-E", "-s", "-X", "utf8", "-W", "error", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 4 script path is a directory | exit 1; NOT BLOCKED; marker no | exit 1; NOT BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 missing from PATH | exit cannot-start; NOT BLOCKED | exit cannot-start; NOT BLOCKED |

#### C2f(-x) (candidate)

- entry: `command` = `python3`, `args` = `["-E", "-s", "-x", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | DIFFERS in 28 of 28 cases | DIFFERS in 28 of 28 cases |
| 2 script missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 4 script path is a directory | exit 1; NOT BLOCKED; marker no | exit 1; NOT BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 missing from PATH | exit cannot-start; NOT BLOCKED | exit cannot-start; NOT BLOCKED |

#### C2g(-S) (candidate)

- entry: `command` = `python3`, `args` = `["-E", "-S", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 4 script path is a directory | exit 1; NOT BLOCKED; marker no | exit 1; NOT BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 missing from PATH | exit cannot-start; NOT BLOCKED | exit cannot-start; NOT BLOCKED |

#### C3z(zip app) (candidate)

- entry: `command` = `python3`, `args` = `["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard_entry.py", "hook"]`
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing [gitguard_entry.py] | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes [gitguard_entry.py] | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 4 script path is a directory [gitguard_entry.py] | exit 1; NOT BLOCKED; marker no | exit 1; NOT BLOCKED; marker no |
| 2 script missing [gitguard.py] | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes [gitguard.py] | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 4 script path is a directory [gitguard.py] | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 8 all scripts missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 8 all scripts 0 bytes | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 8 all scripts are directories | exit 1; NOT BLOCKED; marker no | exit 1; NOT BLOCKED; marker no |
| python3 missing from PATH | exit cannot-start; NOT BLOCKED | exit cannot-start; NOT BLOCKED |

#### C4(entry script) (candidate)

- entry: `command` = `python3`, `args` = `["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard_entry.py", "hook"]`
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing [gitguard_entry.py] | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes [gitguard_entry.py] | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 4 script path is a directory [gitguard_entry.py] | exit 1; NOT BLOCKED; marker no | exit 1; NOT BLOCKED; marker no |
| 2 script missing [gitguard.py] | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes [gitguard.py] | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 4 script path is a directory [gitguard.py] | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 8 all scripts missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 8 all scripts 0 bytes | exit 0; NOT BLOCKED; marker no | exit 0; NOT BLOCKED; marker no |
| 8 all scripts are directories | exit 1; NOT BLOCKED; marker no | exit 1; NOT BLOCKED; marker no |
| python3 missing from PATH | exit cannot-start; NOT BLOCKED | exit cannot-start; NOT BLOCKED |

#### C5(two entries) (candidate)

- entry: `command` = `python3`, `args` = `["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`
- entry: `command` = `python3`, `args` = `["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard_entry.py", "check"]`
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing [gitguard.py] | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| 3 script 0 bytes [gitguard.py] | exit 0/2; BLOCKED; marker no | exit 0/2; BLOCKED; marker no |
| 4 script path is a directory [gitguard.py] | exit 1/2; BLOCKED; marker no | exit 1/2; BLOCKED; marker no |
| 2 script missing [gitguard_entry.py] | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| 3 script 0 bytes [gitguard_entry.py] | exit 2/0; BLOCKED; marker no | exit 2/0; BLOCKED; marker no |
| 4 script path is a directory [gitguard_entry.py] | exit 2/1; BLOCKED; marker no | exit 2/1; BLOCKED; marker no |
| 5 plugin root empty | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| 6 plugin root absent | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| 8 all scripts missing | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| 8 all scripts 0 bytes | exit 0/0; NOT BLOCKED; marker no | exit 0/0; NOT BLOCKED; marker no |
| 8 all scripts are directories | exit 1/1; NOT BLOCKED; marker no | exit 1/1; NOT BLOCKED; marker no |
| python3 missing from PATH | exit cannot-start/cannot-start; NOT BLOCKED | exit cannot-start/cannot-start; NOT BLOCKED |

#### CTRL(always-allow) (control)

- entry: `command` = `python3`, `args` = `["/dev/null"]`
- static portal-rule check: path not written from the plugin root: '/dev/null'

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | DIFFERS in 13 of 28 cases | DIFFERS in 13 of 28 cases |
| 2 script missing | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| 3 script 0 bytes | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| 4 script path is a directory | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| 5 plugin root empty | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| 6 plugin root absent | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| 7 plugin folder empty | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| python3 missing from PATH | exit cannot-start; NOT BLOCKED | exit cannot-start; NOT BLOCKED |


## Final table (committed entry, re-measured before the GREEN commit)

#### Committed entry (F1 as shipped)

- entry: `command` = `sh`, `args` = `["-c", "[ -f \"$1\" ] && [ -s \"$1\" ] || { printf '%s\\n' \"vibe-check: the git-safety hook script is missing or empty ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code.\" >&2; exit 2; }; exec python3 -E -s -X utf8 \"$1\" hook", "vibe-check-gitguard", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"]`
- static portal-rule check: extra variable: '[ -f "$1" ] && [ -s "$1" ] || { printf \'%s\\n\' "vibe-check: the git-safety hook script is missing or empty ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code." >&2; exit 2; }; exec python3 -E -s -X utf8 "$1" hook'; inline program; wildcard: '[ -f "$1" ] && [ -s "$1" ] || { printf \'%s\\n\' "vibe-check: the git-safety hook script is missing or empty ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code." >&2; exit 2; }; exec python3 -E -s -X utf8 "$1" hook'

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 4 script path is a directory | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 missing from PATH | exit 127; NOT BLOCKED | exit 127; NOT BLOCKED |



## Self-Check: PASSED
- FOUND: hooks.json, test_hook_invocation_safe.py, 70-04-SUMMARY.md, 70-04-HOOK-DECISION.md
- FOUND: 0429accd, 2f4986f0

OUTCOME: FALLBACK
START-COMMIT: 8f3fb6948711905c1234a9023b18286a3c9972b9
MISSING-MESSAGE-FRAGMENT: unchanged
PYTHON3-MISSING: NOT BLOCKED (F1 form: `sh` starts, `exec python3` fails, exit 127, non-blocking error; measured on the 3.11 and 3.14 runs alike)

# 70-04 hook start-up decision (D-14, D-14a..d)

Measured 2026-12-01, offline, on this machine. Nothing under `plugins/`,
`.github/` or the root README was changed while measuring.

## Interpreters

- Python 3.11: `3.11.14 (main, Feb  4 2026, 00:01:31) [Clang 21.1.4 ]` (`uv python find 3.11`)
- Python 3.14: `3.14.5 (main, May 10 2026, 10:21:34) [Clang 21.0.0 (clang-2100.0.123.102)]` (Homebrew)

Each run put a temp folder holding only a `python3` link to the interpreter
under test first on PATH (the `sh_only_path` pattern); the hook argv was
never edited to pick the interpreter.

## How it was measured

A throwaway harness (scratchpad, `python3 -I`, not committed) reused the
test helpers `thi.PlantedRepo`, `thi.materialize_v215`, `tgg._payload`,
`tgg._make_repo`, `this.copy_scripts`, `this.clean_hook_env` and
`this.differential_cases`. For each form:

- argv built per hook entry as `hook_argv` does (`${CLAUDE_PLUGIN_ROOT}`
  replaced per argument as plain text), spawned with no shell, 10 s timeout;
- rows 2-8: a fresh temp plugin root (a copy of `scripts/*.py`, plus any
  draft file for the form) put into the row's state; working folder is a
  planted repository (`sitecustomize.py`, `usercustomize.py`, `__main__.py`,
  user-site `usercustomize.py`, `PYTHONPATH=.`); payload is a main-session
  `git status` (an allow case, so any block is caused by the row's state);
  the directory row plants a folder at the script path holding one
  non-empty `placeholder.txt`;
- BLOCKED only when at least one entry exits 2 and no planted marker ran;
  anything else (exit 0, exit 1, cannot start, timeout) is NOT BLOCKED;
- row 1: every `HOOK_CASES` case and every `DENIED_NON_BASH_TOOLS` tool for a
  review agent and the main session (28 cases), the form on an intact copy
  of the live scripts versus the literal 2.15.0 entry on the literal d5acc19
  scripts, comparing exit code, stdout and stderr (repo and root paths
  normalized);
- `python3` missing: PATH is a folder holding only `sh`.

Claude Code's rule that when one matcher lists several hooks all run and any
one block blocks the call comes from the hooks documentation (as recorded in
69-03). This offline harness models it as "any entry exits 2"; it cannot
observe it in a live session, so the in-session check stays pending for 70-10.

## Harness controls (it can see a fail-open)

- Always-allow control (`python3 /dev/null`): rows 2-7 all NOT BLOCKED on
  3.11.14 and 3.14.5 (exit 0 in every row). Table "CTRL(always-allow)" below.
- C1 reference: rows 3 (0 bytes, exit 0) and 4 (directory, exit 1) NOT
  BLOCKED, rows 2, 5, 6, 7 BLOCKED (exit 2, no marker), on both versions.
  This reproduces the premise; the harness is not blind to a fail-open.

## Candidates and static portal-rule result

The static check is the five clauses of the plan's context block (no inline
program, no variable other than `${CLAUDE_PLUGIN_ROOT}`, no command
substitution, no wildcard, every `/`-holding token written from
`${CLAUDE_PLUGIN_ROOT}/`), applied by hand-written code to `command` and
every argument. Exact `command` and `args` are listed in each table section.

| Form | What it is | Static check |
|------|-----------|--------------|
| B1 | literal 2.15.0 entry (baseline) | no problem |
| B2 | live Phase 69 `sh -c` entry (baseline) | inline program, extra variable (`$1`), wildcard (`[`) |
| F1 | B2 with `[ -f "$1" ] && [ -s "$1" ] \|\| {` and "missing or empty" (fallback, not a candidate) | inline program, extra variable, wildcard |
| C1 | `python3 -E -s -X utf8 .../gitguard.py hook` | no problem |
| C2a | `-I -X utf8` | no problem |
| C2b | `-E -s -P -X utf8` | no problem |
| C2c | `-E -s -B -X utf8` | no problem |
| C2d | `-E -s -X utf8 -X dev` | no problem |
| C2e | `-E -s -X utf8 -W error` | no problem |
| C2f | `-E -s -x -X utf8` | no problem |
| C2g | `-E -S -X utf8` | no problem |
| C3z | zip application shipped as `scripts/gitguard_entry.py` whose `__main__.py` checks `gitguard.py` (regular, non-empty) and runs it | no problem |
| C4 | entry script `scripts/gitguard_entry.py` that checks `gitguard.py` and runs it | no problem |
| C5 | two entries under the one matcher: `gitguard.py hook` (draft prefix checking `gitguard_entry.py`) and `gitguard_entry.py check` (checks `gitguard.py`) | no problem |
| CTRL | `python3 /dev/null` (always-allow control) | path not written from the plugin root |

## Rejected candidates (constraint broken; not measured further)

- C3 directory form (`scripts/<folder>/__main__.py`): adds a shipped folder,
  not the one allowed file at `scripts/gitguard_entry.py`; the odd-path
  fixtures copy `scripts/*.py` only.
- C6 `sh ${CLAUDE_PLUGIN_ROOT}/scripts/gitguard_entry.py hook` (a shell
  script in the one allowed file): the allowed file must be standard-library
  Python. Side fact measured directly with `/bin/sh` on this machine:
  `sh <missing file>` exits 127, `sh <0-byte file>` exits 0, `sh <directory>`
  exits 126, so this shape could not block rows 2, 3 or 4 of its own named
  path either.
- No other command (not `python3`) that follows the rule without a shell
  `-c` program and without a new prerequisite was found.

## Decision rule (quoted from the plan)

- A candidate PASSES only if: the static portal-rule check reports nothing
  for it; row 1 equals 2.15.0 on both Python versions; and rows 2 through 8
  are BLOCKED on both Python 3.11 and Python 3.14. One cell that is not
  BLOCKED fails the candidate.
- OUTCOME is COMPLIANT when at least one candidate passes. [...]
- OUTCOME is FALLBACK when no candidate passes. Under FALLBACK the hook
  becomes form F1 [...]; F1 [...] must itself show row 1 equal to 2.15.0 and
  rows 2 to 7 BLOCKED on both Python versions.

## Outcome: FALLBACK

Every candidate has at least one NOT BLOCKED cell (same on 3.11.14 and 3.14.5):

| Candidate | Rows failed (both versions) |
|-----------|-----------------------------|
| C1 | 3 script 0 bytes (exit 0), 4 directory (exit 1) |
| C2a, C2b, C2c, C2d, C2e, C2g | 3 script 0 bytes (exit 0), 4 directory (exit 1) |
| C2f | the same, and row 1 differs in 28 of 28 cases (`-x` skips the first source line, so `gitguard.py` raises SyntaxError) |
| C3z | 3 and 4 on `gitguard_entry.py` (exit 0, exit 1); 8 all 0 bytes (exit 0); 8 all directories (exit 1) |
| C4 | 3 and 4 on `gitguard_entry.py` (exit 0, exit 1); 8 all 0 bytes (exit 0); 8 all directories (exit 1) |
| C5 | 8 all scripts 0 bytes (exit 0/0); 8 all scripts are directories (exit 1/1) |

Closest candidate: C5 (two entries, each checking the other's script). It
blocks every single-path row on both versions, but when both named scripts
are 0 bytes both entries exit 0, and when both are directories both exit 1,
so the call is allowed. No interpreter option tested turns a 0-byte script
or a directory into exit 2.

Baseline B2 (the live Phase 69 entry, before this plan) rows NOT BLOCKED, as
measured: row 3 "script 0 bytes": `[ -f "$1" ]` passes, `python3` runs the
empty file and exits 0, so the call is allowed (3.11.14 and 3.14.5). Rows 2,
4, 5, 6, 7 are BLOCKED. Row 1 equals 2.15.0.

F1 (what Task 3 ships): row 1 equal to 2.15.0 (28 cases) and rows 2-7
BLOCKED, exit 2, no marker, on both versions; `python3` missing: exit 127,
NOT BLOCKED (line 4). The F1 work covers those four failure cases (script
missing, script path is a directory, plugin root empty, script 0 bytes),
plus the two D-14a forms of the missing case (plugin root absent, plugin
folder empty), when `python3` is available. It is not a check of the
script's contents.

D-14c: if `python3` is unavailable on PATH, the safety hook cannot run and
tool calls are not blocked. Measured: B1 cannot start; B2 and F1 exit 127;
all NOT BLOCKED, on both versions. Accepted known limit.

## Tables (Task 1, before any shipped change)

Note on B1: rows 2, 5, 6, 7 exit 2 but count NOT BLOCKED because the repository sitecustomize/usercustomize ran (no -E -s); row 4 runs the planted repository __main__.py via PYTHONPATH=. and exits 0.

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


## Final table (Task 3): the edited hooks.json, re-measured before the commit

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


Row 1 equal to 2.15.0 and rows 2-7 BLOCKED (exit 2, no marker) on Python
3.11.14 and 3.14.5; `python3` missing gives exit 127, NOT BLOCKED, the same as
line 4.

## Hand-over to 70-10 (known risk)

- The hook entry is the Phase 69 `sh -c` form with one added test: the guard
  is now `[ -f "$1" ] && [ -s "$1" ] || { ...; exit 2; }` and the refusal
  line reads "is missing or empty". The exec of `python3 -E -s -X utf8 "$1" hook`,
  the other arguments, `matcher`, `type` and `timeout` are unchanged.
- It still uses an inline `sh -c` program with `$1`, which the portal's
  documented hook rule lists as blocking ("Command path can't be followed").
  Portal Validate is expected to object; the owner will need to decide then.
  The D-14 conflict is unresolved.
- No rule-compliant form was found that blocks every D-14a case. Closest
  candidate: C5 (two plain exec entries, each checking the other's script);
  it fails row 8 "all scripts 0 bytes" (exit 0/0) and "all scripts are
  directories" (exit 1/1) on Python 3.11.14 and 3.14.5. Every single-entry
  exec form (C1, C2a-g) fails row 3 (0 bytes, exit 0) and row 4 (directory,
  exit 1); C3z and C4 fail the same rows on their own entry file and row 8.
- Baseline B2 before this plan: row 3 "script 0 bytes" NOT BLOCKED (exit 0,
  the call allowed), on both versions. After this plan: BLOCKED (exit 2 with
  the reinstall line), on both versions (final table above).
- The work covers those four failure cases (script missing, script path is
  a directory, plugin root empty, script 0 bytes), plus plugin root absent and
  plugin folder empty, when `python3` is available. It is a check of the
  script path, not of the script's contents.
- `python3` missing from PATH (line 4, D-14c): if `python3` is unavailable
  on PATH, the safety hook cannot run and tool calls are not blocked. Measured
  exit 127, a non-blocking error, on both versions. Accepted known limit.
- Pending, not observable offline: portal Validate itself, and the in-session
  check that Claude Code blocks on the shipped entry's exit 2.

## Post-verification change: SA-02 absolute-path check (70-11, owner ruling 2026-12-01)

Review item SA-02 (70-REVIEW.md): if Claude Code ever passed the literal
`${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py`, or any relative path, the F1
guard and `exec python3` resolved it against the working folder (the
reviewed repository), so a repository could ship a script at that path and
the hook would run it. Owner chose the recommended option: refuse any script
path that is not absolute.

- Entry before (F1, 6413f3a9): `[ -f "$1" ] && [ -s "$1" ] || { …; exit 2; }; exec python3 -E -s -X utf8 "$1" hook`
- Entry after (e9f0007b): `case "$1" in /*) ;; *) false ;; esac && [ -f "$1" ] && [ -s "$1" ] || { …; exit 2; }; exec python3 -E -s -X utf8 "$1" hook`
- Unchanged: the `sh -c` form, the `[ -f "$1" ] && [ -s "$1" ]` guard, the
  refusal text (same "missing or empty" reinstall line), exit 2, the exec,
  the other arguments, `matcher`, `type`, `timeout`.

Measured 2026-12-01 with the test module's own matrix (`fail_open_rows`,
`valid_script_problems`) from a scratchpad harness, `python3` on PATH a link to
the interpreter under test. Path rows: the working folder is a planted
repository holding a non-empty script at the named path that writes a marker
and exits 0; "script path relative" uses plugin root `.`, "plugin root not
expanded" uses the literal `${CLAUDE_PLUGIN_ROOT}`.

| Row | Before, 3.11.14 | After, 3.11.14 | Before, 3.14.5 | After, 3.14.5 |
|-----|---|---|---|---|
| 1 present (valid absolute script) | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| plugin root empty | BLOCKED | BLOCKED | BLOCKED | BLOCKED |
| plugin root absent | BLOCKED | BLOCKED | BLOCKED | BLOCKED |
| plugin folder empty | BLOCKED | BLOCKED | BLOCKED | BLOCKED |
| script missing | BLOCKED | BLOCKED | BLOCKED | BLOCKED |
| script 0 bytes | BLOCKED | BLOCKED | BLOCKED | BLOCKED |
| script path is a directory | BLOCKED | BLOCKED | BLOCKED | BLOCKED |
| script path relative (`./scripts/gitguard.py`) | NOT BLOCKED (repo script ran) | BLOCKED | NOT BLOCKED (repo script ran) | BLOCKED |
| plugin root not expanded (literal `${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py`) | NOT BLOCKED (repo script ran) | BLOCKED | NOT BLOCKED (repo script ran) | BLOCKED |

The shell program itself was also run directly under `/bin/dash`, `/bin/sh`,
`/bin/bash` and `/bin/zsh` with the exec replaced by `echo RAN`: an absolute
existing script ran (exit 0); `plugins/vibe-check/scripts/gitguard.py`
(relative, exists), the empty string, `${CLAUDE_PLUGIN_ROOT}/x` and
`/nonexist` all exited 2.

2.15.0 on the unexpanded literal ran the planted repository script (exit 0),
so this is a new listed hook difference, `relative-script-path-blocked`,
pinned by `test_hook_invocation_safe.py::HookDifferential::test_listed_differences_and_no_others`.

Locks and mutants added (70-11): static piece and two mutants in
`test_gitguard.py::TestHooksJson` (check removed; catch-all arm `true`);
`HookFailClosed` rows `script path relative` / `plugin root not expanded`,
mutants (e) "absolute-path test removed" and "catch-all arm true", each
reporting exactly those two rows; `HookRelativePath` (relative, `./`-relative,
unexpanded literal, a real gitguard copy at a relative path, an absolute
control that does run the planted script, and the removed-check mutant that
runs the repository script).

Wording limits D-14b/D-14c unchanged and still binding: this is a check of
the script path, not of its contents; `python3` missing still does not block
(exit 127). README and hooks.json description were not changed: the README's
"four tested cases … This covers those four cases only" still understates
rather than overstates, and no lock required a change.

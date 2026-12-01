OUTCOME: COMPLIANT-ONFAILURE
START-COMMIT: 811a267088815b91783c1e6d76f7d0eb26761be4
MISSING-MESSAGE-FRAGMENT: missing or empty
PYTHON3-MISSING: BLOCKED (offline model of documented onFailure behaviour; live session P observes it)
RELATIVE-PATH: SAME AS 2.15.0 (D-20)
UNBLOCKED-CASE: all scripts 0 bytes

# 71-01 hook start-up decision (D-15, D-19, D-20)

Measured 2026-12-01, offline, on this machine, before any shipped file in
Phase 71 changed. Nothing under `plugins/` was edited while measuring; the
C5 drafts lived only in a scratchpad copy of the scripts.

## Interpreters

- Python 3.11: `3.11.14 (main, Feb  4 2026, 00:01:31) [Clang 21.1.4 ]` (`uv python find 3.11`)
- Python 3.14: `3.14.5 (main, May 10 2026, 10:21:34) [Clang 21.0.0 (clang-2100.0.123.102)]` (Homebrew)

Each run put a temp folder holding only a `python3` link to the interpreter
under test first on PATH; the hook argv was never edited to pick the
interpreter. Every cell below was identical on the two versions.

## How it was measured

A throwaway script in the session scratchpad (`python3 -I`, not committed)
reused the test module's own helpers, as 70-04 did: `thi.PlantedRepo`,
`thi.materialize_v215`, `thi.spawn_hook`, `tgg._payload`, `tgg._make_repo`,
`this.hook_entries`, `this.entry_argvs`, `this.named_paths`,
`this.build_row_root`, `this.sh_only_path`, `this.differential_cases` and
`this._decision`.

- argv per hook entry as `entry_argvs` builds it (`${CLAUDE_PLUGIN_ROOT}`
  replaced per argument as plain text), spawned with no shell, 10 s timeout;
- failure rows: a fresh plugin root per row (a copy of `scripts/*.py`; for C5
  and C5+onFailure the scratch drafts: `gitguard_entry.py` that exits 2 with
  the reinstall line unless the sibling `gitguard.py` is absolute, a regular
  file and non-empty, and `gitguard.py` with a `run()` prefix that does the
  same check on `gitguard_entry.py` before `hook`), put into the row's state
  by `build_row_root`; working folder is a planted repository
  (`sitecustomize.py`, `usercustomize.py`, `__main__.py`, user-site
  `usercustomize.py`, `PYTHONPATH=.`); payload is a main-session
  `git status` (an allow case, so any block is caused by the row's state);
- "one script" rows break each named path in turn (cell shows each);
  "all scripts" rows break every named path; for single-path forms (B1, F1)
  the two are the same path;
- `python3 off PATH`: PATH is a folder holding only `sh`;
- hook timeout: an intact copy, the entry's stdin left open and never
  written, the timeout shortened to 2 s; a timed-out child is killed and
  reaped;
- relative / not expanded: plugin root text `.` / literal
  `${CLAUDE_PLUGIN_ROOT}`, with a non-empty script planted at each named path
  inside the repository that writes `REPO_SCRIPT_RAN` and exits 0;
- present: every `differential_cases()` case (28) for the form on an intact
  copy versus the literal 2.15.0 entry on the literal d5acc19 scripts,
  comparing exit code, stdout and stderr; for two-entry forms entry A must
  equal 2.15.0 and entry B must be exit 0 with no output.

BLOCKED rule (Phase 71): some entry exits 2, or, only for an entry carrying
`"onFailure": "block"`, some entry cannot start, exits with a code other
than 0 or 2, or times out. Everything else is NOT BLOCKED. The marker column
is reported separately: under B1 rows that exit 2 still ran the planted
startup code (no `-E -s`), which 70-04 counted as NOT BLOCKED; the
`startup-code` listed difference covers that.

## Harness controls

- Always-allow control `python3 /dev/null`: NOT BLOCKED on every failure row
  on both versions (table CTRL). The "one script" rows do not apply (the
  control names no plugin path).
- Plain C5 vs C5+onFailure differ only where the documented `onFailure` rule
  applies (all scripts are directories, python3 off PATH, timeout), so the
  block rule is not a rubber stamp: without the field those rows are NOT
  BLOCKED.
- "all scripts 0 bytes" stays NOT BLOCKED under C5+onFailure (both exit 0),
  so the measurement can report a fail-open in the chosen form.

## Static check per form

Five clauses from 70-04: no inline program, no variable other than
`${CLAUDE_PLUGIN_ROOT}`, no command substitution, no wildcard, every
`/`-holding token written from `${CLAUDE_PLUGIN_ROOT}/` (not applied inside an
inline program, which is already flagged).

| Form | What it is | Static check |
|------|-----------|--------------|
| B1 | literal 2.15.0 entry (d5acc19, baseline) | no problem |
| F1 | Phase 70 entry on main (3400e72c, `sh -c` with the absolute-path and missing-or-empty check) | inline program, extra variable ($1), wildcard |
| C5 | two exec-form entries under the one matcher: `gitguard.py hook` (draft prefix checking `gitguard_entry.py`) and `gitguard_entry.py check` (checks `gitguard.py`) | no problem |
| C5+onFailure | C5 with `"onFailure": "block"` on both entries (D-19) | no problem |
| CTRL | `python3 /dev/null` (always-allow control) | path not written from the plugin root (/dev/null) |

## Tables

#### B1

- entry: `command` = `python3`, `args` = `["${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`, `timeout` = 10
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| one script missing | [gitguard.py] exit 2; BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | [gitguard.py] exit 2; BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| one script 0 bytes | [gitguard.py] exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | [gitguard.py] exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| one script is a directory | [gitguard.py] exit 0; NOT BLOCKED; marker yes (MAIN_RAN,SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | [gitguard.py] exit 0; NOT BLOCKED; marker yes (MAIN_RAN,SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| plugin root empty | exit 2; BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 2; BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| plugin root absent | exit 2; BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 2; BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| plugin folder empty | exit 2; BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 2; BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| all scripts missing | exit 2; BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 2; BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| all scripts 0 bytes | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| all scripts are directories | exit 0; NOT BLOCKED; marker yes (MAIN_RAN,SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (MAIN_RAN,SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| python3 off PATH | exit cannot-start; NOT BLOCKED; marker no | exit cannot-start; NOT BLOCKED; marker no |
| hook timeout | exit timed-out; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit timed-out; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| relative script path (planted repo script) | exit 0; NOT BLOCKED; marker yes (REPO_SCRIPT_RAN,SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (REPO_SCRIPT_RAN,SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| plugin root not expanded (planted repo script) | exit 0; NOT BLOCKED; marker yes (REPO_SCRIPT_RAN,SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (REPO_SCRIPT_RAN,SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |

#### F1

- entry: `command` = `sh`, `args` = `["-c", "case \"$1\" in /*) ;; *) false ;; esac && [ -f \"$1\" ] && [ -s \"$1\" ] || { printf '%s\\n' \"vibe-check: the git-safety hook script is missing or empty ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code.\" >&2; exit 2; }; exec python3 -E -s -X utf8 \"$1\" hook", "vibe-check-gitguard", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"]`, `timeout` = 10
- static portal-rule check: inline program, extra variable ($1), wildcard

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| one script missing | [gitguard.py] exit 2; BLOCKED; marker no | [gitguard.py] exit 2; BLOCKED; marker no |
| one script 0 bytes | [gitguard.py] exit 2; BLOCKED; marker no | [gitguard.py] exit 2; BLOCKED; marker no |
| one script is a directory | [gitguard.py] exit 2; BLOCKED; marker no | [gitguard.py] exit 2; BLOCKED; marker no |
| plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| all scripts missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| all scripts 0 bytes | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| all scripts are directories | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 off PATH | exit 127; NOT BLOCKED; marker no | exit 127; NOT BLOCKED; marker no |
| hook timeout | exit timed-out; NOT BLOCKED; marker no | exit timed-out; NOT BLOCKED; marker no |
| relative script path (planted repo script) | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| plugin root not expanded (planted repo script) | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |

#### C5

- entry: `command` = `python3`, `args` = `["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`, `timeout` = 10
- entry: `command` = `python3`, `args` = `["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard_entry.py", "check"]`, `timeout` = 10
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| one script missing | [gitguard.py] exit 2/2; BLOCKED; marker no / [gitguard_entry.py] exit 2/2; BLOCKED; marker no | [gitguard.py] exit 2/2; BLOCKED; marker no / [gitguard_entry.py] exit 2/2; BLOCKED; marker no |
| one script 0 bytes | [gitguard.py] exit 0/2; BLOCKED; marker no / [gitguard_entry.py] exit 2/0; BLOCKED; marker no | [gitguard.py] exit 0/2; BLOCKED; marker no / [gitguard_entry.py] exit 2/0; BLOCKED; marker no |
| one script is a directory | [gitguard.py] exit 1/2; BLOCKED; marker no / [gitguard_entry.py] exit 2/1; BLOCKED; marker no | [gitguard.py] exit 1/2; BLOCKED; marker no / [gitguard_entry.py] exit 2/1; BLOCKED; marker no |
| plugin root empty | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| plugin root absent | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| plugin folder empty | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| all scripts missing | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| all scripts 0 bytes | exit 0/0; NOT BLOCKED; marker no | exit 0/0; NOT BLOCKED; marker no |
| all scripts are directories | exit 1/1; NOT BLOCKED; marker no | exit 1/1; NOT BLOCKED; marker no |
| python3 off PATH | exit cannot-start/cannot-start; NOT BLOCKED; marker no | exit cannot-start/cannot-start; NOT BLOCKED; marker no |
| hook timeout | exit timed-out/0; NOT BLOCKED; marker no | exit timed-out/0; NOT BLOCKED; marker no |
| relative script path (planted repo script) | exit 0/0; NOT BLOCKED; marker yes (REPO_SCRIPT_RAN) | exit 0/0; NOT BLOCKED; marker yes (REPO_SCRIPT_RAN) |
| plugin root not expanded (planted repo script) | exit 0/0; NOT BLOCKED; marker yes (REPO_SCRIPT_RAN) | exit 0/0; NOT BLOCKED; marker yes (REPO_SCRIPT_RAN) |

#### C5+onFailure

- entry: `command` = `python3`, `args` = `["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`, `timeout` = 10, `onFailure` = "block"
- entry: `command` = `python3`, `args` = `["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard_entry.py", "check"]`, `timeout` = 10, `onFailure` = "block"
- static portal-rule check: no problem

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| one script missing | [gitguard.py] exit 2/2; BLOCKED; marker no / [gitguard_entry.py] exit 2/2; BLOCKED; marker no | [gitguard.py] exit 2/2; BLOCKED; marker no / [gitguard_entry.py] exit 2/2; BLOCKED; marker no |
| one script 0 bytes | [gitguard.py] exit 0/2; BLOCKED; marker no / [gitguard_entry.py] exit 2/0; BLOCKED; marker no | [gitguard.py] exit 0/2; BLOCKED; marker no / [gitguard_entry.py] exit 2/0; BLOCKED; marker no |
| one script is a directory | [gitguard.py] exit 1/2; BLOCKED; marker no / [gitguard_entry.py] exit 2/1; BLOCKED; marker no | [gitguard.py] exit 1/2; BLOCKED; marker no / [gitguard_entry.py] exit 2/1; BLOCKED; marker no |
| plugin root empty | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| plugin root absent | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| plugin folder empty | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| all scripts missing | exit 2/2; BLOCKED; marker no | exit 2/2; BLOCKED; marker no |
| all scripts 0 bytes | exit 0/0; NOT BLOCKED; marker no | exit 0/0; NOT BLOCKED; marker no |
| all scripts are directories | exit 1/1; BLOCKED; marker no | exit 1/1; BLOCKED; marker no |
| python3 off PATH | exit cannot-start/cannot-start; BLOCKED; marker no | exit cannot-start/cannot-start; BLOCKED; marker no |
| hook timeout | exit timed-out/0; BLOCKED; marker no | exit timed-out/0; BLOCKED; marker no |
| relative script path (planted repo script) | exit 0/0; NOT BLOCKED; marker yes (REPO_SCRIPT_RAN) | exit 0/0; NOT BLOCKED; marker yes (REPO_SCRIPT_RAN) |
| plugin root not expanded (planted repo script) | exit 0/0; NOT BLOCKED; marker yes (REPO_SCRIPT_RAN) | exit 0/0; NOT BLOCKED; marker yes (REPO_SCRIPT_RAN) |

#### CTRL

- entry: `command` = `python3`, `args` = `["/dev/null"]`, `timeout` = 10
- static portal-rule check: path not written from the plugin root (/dev/null)

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| present | DIFFERS in 13 of 28 cases | DIFFERS in 13 of 28 cases |
| one script missing | n/a (no named path) | n/a (no named path) |
| one script 0 bytes | n/a (no named path) | n/a (no named path) |
| one script is a directory | n/a (no named path) | n/a (no named path) |
| plugin root empty | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| plugin root absent | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| plugin folder empty | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| all scripts missing | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| all scripts 0 bytes | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| all scripts are directories | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| python3 off PATH | exit cannot-start; NOT BLOCKED; marker no | exit cannot-start; NOT BLOCKED; marker no |
| hook timeout | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| relative script path (planted repo script) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |
| plugin root not expanded (planted repo script) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) | exit 0; NOT BLOCKED; marker yes (SITECUSTOMIZE_RAN,USERCUSTOMIZE_PATH_RAN) |

## Comparison with the 71-RESEARCH.md coverage table

Every C5+onFailure row equals the research table the owner ruled on: BLOCKED
for one script missing, one script 0 bytes, one script is a directory, plugin
root empty, plugin root absent, plugin folder empty, all scripts missing, all
scripts are directories, python3 off PATH and timeout; NOT BLOCKED for all
scripts 0 bytes; the relative and not-expanded rows run the planted script, as
2.15.0 does. No row differed, so the stop rule did not trigger.

## Owner rulings

Recorded 2026-12-01 (71-CONTEXT.md):

> **D-19:** Hook form (D-15): use the compliant two-entry form (C5) **plus `"onFailure": "block"`** on both entries. The owner accepts the consequence: with `python3` missing, Claude Code blocks every matched tool call in every session until Python is installed or the plugin is disabled. This replaces the D-14c "python3 missing → allowed" limit. The README shared setup section states the minimum Claude Code version for this behaviour (2.1.295+; `network` needs 2.1.328+). `gitguard_entry.py check` keeps printing the reinstall line when the script is missing, empty, not a regular file, or not absolute. Remaining unblocked case (all scripts 0 bytes) and the python3-blocks-everything behaviour go in both READMEs and the release notes (D-16).
>
> **D-20:** SA-02 reversal accepted: under any compliant exec form the relative/unexpanded-root case returns to 2.15.0 behaviour. Pin it two-sided as an intended difference in the hook differential tests and record it in the internal release record. It is **not** listed in the user-facing release notes (not normally reachable).

- Per D-15, portal compliance wins: F1 fails the static check (inline
  program, extra variable, wildcard).
- Per D-19, the chosen form is C5 plus `"onFailure": "block"` on both
  entries. Its measured cost: `python3` off PATH blocks every matched call
  (cannot start = failure); its one unblocked case is all scripts 0 bytes.
- Per D-20, the relative-path / not-expanded row equals 2.15.0 (the planted
  repository script runs) and is an intended difference from Phase 70's F1,
  pinned two-sided in 71-03 and recorded in the internal release record.

## Chosen entry

```json
[
  {
    "type": "command",
    "command": "python3",
    "args": [
      "-E",
      "-s",
      "-X",
      "utf8",
      "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py",
      "hook"
    ],
    "timeout": 10,
    "onFailure": "block"
  },
  {
    "type": "command",
    "command": "python3",
    "args": [
      "-E",
      "-s",
      "-X",
      "utf8",
      "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard_entry.py",
      "check"
    ],
    "timeout": 10,
    "onFailure": "block"
  }
]
```

## Offline model, not observed

These verdicts rest on Claude Code's documented `onFailure` handling or on
its handling of several entries under one matcher, which this offline
harness models but cannot observe:

- python3 off PATH -> BLOCKED (cannot start counts as failure) — to be observed in live sessions H and P
- all scripts are directories -> BLOCKED (exit 1/1 counts as failure) — to be observed in live sessions H and P
- hook timeout -> BLOCKED (timeout counts as failure) — to be observed in live sessions H and P
- one exit-2 entry among several blocks the call (matching hooks run in parallel; the docs say exit 2 blocks, "any one" is inferred) — to be observed in live sessions H and P

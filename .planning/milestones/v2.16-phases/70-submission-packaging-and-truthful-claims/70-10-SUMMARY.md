---
phase: 70-submission-packaging-and-truthful-claims
plan: 10
subsystem: phase gate / candidate record
tags: [gate, candidate-record, replay, portal-checks, evidence]
requires:
  - "70-09 (CI green on 3.11 + 3.14 at 0352eb53)"
  - "70-04 decision file (OUTCOME: FALLBACK)"
provides:
  - "70-REPLAY.md: offline gate record for candidate 6c62ced5 / tree 0177b934"
  - "70-CANDIDATE-CHECKS.md: 12 performed offline rows + 9 pending items"
  - "70-VALIDATION.md closed (nyquist_compliant: true, approval left to owner)"
affects: [phase 70 verification, 71]
tech-stack:
  added: []
  patterns: []
key-files:
  created:
    - .planning/phases/70-submission-packaging-and-truthful-claims/70-REPLAY.md
    - .planning/phases/70-submission-packaging-and-truthful-claims/70-CANDIDATE-CHECKS.md
  modified:
    - .planning/phases/70-submission-packaging-and-truthful-claims/70-VALIDATION.md
decisions:
  - "70-10: candidate is 6c62ced5 (plugins tree 0177b934 = 0352eb53's tree; the one commit between them is .planning-only), so CI run 46581958134 applies to it"
requirements: [PKG-01, PKG-05]
metrics:
  duration: "~45 min (05:50Z to 06:35Z, including a 27 min suite run)"
  completed: 2026-12-01
  tasks: 2
  files: 3
---

# Phase 70 Plan 10: Offline phase gate and candidate check record Summary

The exact candidate passed the offline gate. The full suite had 0 failures, the stdlib gate passed, the replay against 2.15.0 found 170 runs with 0 differing, all four earlier-phase differentials are unchanged, and CI is green on Python 3.11 and 3.14. Every difference from 2.15.0 is named, each with a pinning test. The candidate record lists 12 offline checks with their real output and 9 portal and live items as pending. The hook's conflict with the portal's documented rule is recorded as a KNOWN RISK (FALLBACK, D-14 unresolved).

## Candidate

- Commit `6c62ced54856c62a6cda54182ea1c121b12a3794`, plugins/vibe-check tree `0177b934ae849165a5069855663cfa59bfca8b0e`.
- `git rev-parse 0352eb53:plugins/vibe-check` gives the same tree id, and `git diff --stat 0352eb53 6c62ced5 -- plugins .github README.md` is empty. CI ran on 0352eb53 and applies to the candidate.
- I re-checked HEAD and the tree at the end, and neither moved. `git status` shows only the pre-existing `.planning/HANDOFF.json` change.

## Gate numbers (70-REPLAY.md)

- **Full suite (local; pytest on Python 3.12.12, subprocess `python3` 3.14.5):** `5565 passed, 3 skipped, 2 warnings, 10297 subtests passed in 1646.35s`, exit 0. The skipped set is the baseline's three macOS non-UTF-8 folder skips, the same as 70-01's.
- **Stdlib gate:** `37 shipped .py files; third-party imports: none`.
- **Replay vs d5acc19:** 170 compared, 0 differing. score.py sha256 unchanged (`c6488729…`).
- **CI (run 46581958134, 0352eb53):**
  - 3.11.18: `5561 passed, 2 skipped, 5 deselected …`
  - 3.14.10: the same.
  - The skip guard matched on both.
- **Earlier differentials:** P66 3 passed / 397 subtests. P67 2 / 3. P68 7. P69 `-k differ` 12 passed / 241 subtests: the same 12 tests, with the two new listed ids adding subtests.
- **Phase 70 locks run:** 456 passed, 409 subtests. HooksJson: 14 passed. Mutant selection: 115 passed, 229 subtests.

## Candidate check record (70-CANDIDATE-CHECKS.md)

- **Performed (offline):** 12 rows.
  - Validator: exit 0, `✔ Validation passed`, with ICON_MISSING and the `network.hosts` advice left open.
  - Word count: **585**.
  - Links: 3/3 absolute https, all **200** at 05:55:55-57Z. No link returned anything other than 200.
  - Other rows: MIT license; no file over 256 KiB; 193 tracked files; no OS metadata, symlinks, submodules or `.gitattributes`. The untracked `.DS_Store` on disk is not in the commit. Name format OK; front matter parses.
  - Codex companion 1.0.4: static check plus 148 passing fixture tests, marked "not authenticated, not launched".
  - Gate summary row; row 8 (KNOWN RISK); row 12 (accepted limit).
- **Pending (not performed):** 9 items, each "Pending — Phase 71 / owner authorization".

### Row 8 (70-04 outcome as recorded)

`OUTCOME: FALLBACK`, headed KNOWN RISK.

- The entry is the Phase 69 `sh -c` form with one added test: the script must be a regular, non-empty file (D-14b).
- It still uses an inline `sh -c` program with `$1`, which the portal's documented hook rule lists as blocking.
- No rule-compliant form blocks every D-14a case. The closest, C5, fails "all scripts 0 bytes" and "all scripts are directories".
- The owner chose in D-14a to keep the Phase 69 form. The D-14 conflict is unresolved, and portal Validate is expected to object.
- 0-byte row: before (Phase 69 entry) exit 0, NOT BLOCKED; after, exit 2, BLOCKED, on 3.11.14 and 3.14.5.
- When Python is available, the hook blocks in the four tested cases. The locks cover those four failure cases and do not check the script's contents.
- HookFailClosed (7) and HookValidScript (2) pass lines are quoted in the record.

### Row 12 (accepted known limit, D-14c)

"If `python3` is unavailable on PATH, the safety hook cannot run and tool calls are not blocked."

- Line 4 of the decision file is quoted: `PYTHON3-MISSING: NOT BLOCKED (… exit 127 …)`.
- The record carries the `HookResidual::test_python3_missing_is_non_blocking` pass line and the README locations (both setup sections and the root `Checking your Python version` paragraph). The 13 README wording-lock pass lines are quoted.
- The owner accepted the limit (Python is a documented prerequisite; replacing the launcher is out of scope). The record words it as a limit, not a pass.

## Handed to Phase 71

- Portal Validate (expected objection to the `sh -c` hook entry; owner decision then)
- Portal name availability
- Portal security scan and policy review
- Marketplace install of the exact candidate and a relaunch
- Icon decision before the first portal save
- Live `/review` and `/deep-review` runs (Codex lines, the `--all` estimate)
- In-session hook checks (missing, 0 bytes, directory, root empty, folder removed, main session unaffected)
- In-session `python3`-off-PATH observation
- A real Codex launch after sign-in
- Plugin version bump (`plugin.json` still says 2.15.0)
- `main` stays red (since 90019f7b) until Phase 70 merges

## Commits

None. The plan edits only three gitignored `.planning/` files (70-REPLAY.md, 70-CANDIDATE-CHECKS.md, 70-VALIDATION.md), which stay untracked by project rule. No file under `plugins/`, `.github/` or the root README changed: `git diff --quiet HEAD -- plugins .github README.md` exited 0 in both verify runs.

## Verification (observed)

- Task 1 verify command: exit 0.
- Task 2 verify command: exit 0. It ran `199 passed, 50 subtests` and `10 passed, 11 subtests`.
- Wording checks: no "corrupted" or "invalid script" in either record, and the pending section of 70-CANDIDATE-CHECKS.md has 0 hits for passed/verified/confirmed.
- `test_config.py -k tomllib`: 1 passed. `70-nodeid-compare.py selftest`: OK. Both were needed to fill the validation map rows.

## Deviations from Plan

None that change scope.

**1. [Process] Gate runs overlapped**
- The targeted gate runs ran at the same time as the full suite, so suite wall time (27 min) is inflated. Both reported 0 failures.
- **Cost if wrong:** none for results; only timing is affected.

## Assumption Drift (advisory)

- **Found during:** Task 1.
- **Planned:** "the full offline suite locally on Python 3.14".
- **Actual:** bare `pytest` runs under Python 3.12.12 (its pipx venv). The test subprocesses use the PATH `python3`, which is 3.14.5. The 70-01 baseline used the same setup, and 70-09's summary recorded its full run as "on the PATH python3 (3.14.5)".
- **Why:** this is how the house command resolves on this machine. The record states both interpreters. The 3.11 and 3.14 results that count are the CI jobs.
- **Cost if wrong:** low. A pure 3.14 runner ran the whole suite in CI (green), and 70-09 ran a full 3.14.5 venv locally.

## Known Stubs

None.

## Self-Check: PASSED

- FOUND: 70-REPLAY.md, 70-CANDIDATE-CHECKS.md, 70-VALIDATION.md (nyquist_compliant: true), 70-10-SUMMARY.md
- HEAD 6c62ced5 and tree 0177b934 are unchanged since the start

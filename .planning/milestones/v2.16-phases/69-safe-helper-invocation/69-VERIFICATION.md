---
phase: 69-safe-helper-invocation
verified: 2026-11-30T22:27:00Z
status: passed
score: 14/14 must-haves verified (offline)
has_blocking_gaps: false
overrides_applied: 0
deferred:
  - truth: "Hook block message as shown in a real Claude Code session when the hook script is missing (69-REPLAY.md section 12, item a)"
    addressed_in: "Phase 71"
    evidence: "Phase 71 SC 3: 'Offline and live evidence are recorded in separate sections; live checks run only under an owner-approved bounded proposal, otherwise they are listed as pending or explicitly waived, never as passed'"
    phase71: "→ Phase 71 live batch: PASS, see 71-LIVE.md L69-1"
  - truth: "Config notice line reaches the user's screen and no config-health warning follows it (item b)"
    addressed_in: "Phase 71"
    evidence: "Phase 71 SC 3 (same text); GATE-08"
    phase71: "→ Phase 71 live batch: PASS, see 71-LIVE.md L69-2"
  - truth: "The model runs the new one-line guard commands and the scorer stop as written (item c)"
    addressed_in: "Phase 71"
    evidence: "Phase 71 SC 3 (same text); GATE-08"
    phase71: "→ Phase 71 live batch: PASS, see 71-LIVE.md L69-3 guard-commands; PASS, see 71-LIVE.md L69-3 scorer-stop"
  - truth: "The model obeys the 69-05 silent-fence sentences: no hand-written 'No new changes' line, no filled-in collect values (item d)"
    addressed_in: "Phase 71"
    evidence: "Phase 71 SC 3 (same text); GATE-08"
    phase71: "→ Phase 71 live batch: PASS, see 71-LIVE.md L69-4 collect; PASS, see 71-LIVE.md L69-4 scope-record; PASS, see 71-LIVE.md L69-4 stop-line"
  - truth: "The rewritten hook wrapper with the script present, in a live session: main session allowed, review agent's git stash pop blocked, its git status allowed (item e, 69-REVIEW WR-03)"
    addressed_in: "Phase 71"
    evidence: "Phase 71 SC 3 (same text); GATE-08"
    phase71: "→ Phase 71 live batch: PASS, see 71-LIVE.md L69-5"
human_verification:
  - test: "Push the branch / open the PR and read the Linux CI run (offline-suite workflow) on the pushed commit."
    expected: "Suite green; the four hook locale tests RUN (not skipped); `left_out_guard.py check-skips` passes with the recorded skip set unchanged."
    why_human: "The branch has no upstream and CI has never run on it. Commit 25c3d7de (the workflow change) is untested on the real runner. 69-VALIDATION.md names 'Linux CI green on the pushed commit' as a pre-verify condition. A local Ubuntu 24.04 container probe of the same step passed (see Behavioral Spot-Checks), but that is not the runner."
  - test: "Owner ruling on residual 9 (69-REVIEW WR-02): with an empty `$VC_ROOT`, the 79 `$VC_ROOT/scripts/<name>.py` calls resolve to the absolute path `/scripts/<name>.py`. On a machine where that file exists it runs."
    expected: "Owner accepts it as a known limit (same as 2.15.0), or asks for a same-call `[ -n \"$VC_ROOT\" ]` check as follow-up work."
    why_human: "The ruling on record is the orchestrator's, not the owner's. Assessment against the criteria is given under 'Residuals checked against the success criteria' below: it does not fail SC 1-3 or the milestone finish line as written."
---

# Phase 69: Safe helper invocation — Verification Report

**Phase Goal:** Repository Python startup code cannot run through the plugin's helper or hook invocations, and an empty or missing helper path refuses in the same call.
**Verified:** 2026-11-30T22:27:00Z
**Checked at:** HEAD `25c3d7de` (branch feat/v2.16-phase-69, tree clean outside `.planning/`)
**Status:** human_needed
**Re-verification:** No — initial verification

## Verdict in plain terms

The phase goal is met offline. I did not rely on the SUMMARY files: I ran my own planted-repository probes against the live hook and the live fences, did an independent search for unprotected Python calls, and re-ran the phase's test files at HEAD.

Two items need a person before this is closed:

1. Linux CI has not run on this branch. It runs when the branch is pushed.
2. One recorded residual (WR-02) was accepted by the orchestrator, not by the owner.

Five live-session checks are carried to Phase 71, as the milestone requires. They are listed, not counted as passed.

## Goal Achievement

### Observable Truths

Evidence labels: **probe** = my own script, independent of the test suite; **test** = phase test, re-run by me at HEAD; **record** = taken from 69-REPLAY.md, not re-run.

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | SC 1a: the helper and hook invocations are inventoried | VERIFIED | Independent grep over `plugins/vibe-check` (.md/.json/.sh/.toml/.yml): 91 `python3 -E -s` calls in instruction files plus 1 in hooks.json = 92, equal to the pinned `EXPECTED_COUNTS` total. No bare `python3 <script>` call remains in phases/, agents/, commands/, templates/ or hooks/. `Inventory` tests pass. |
| 2 | SC 1b: the 999.43 reproductions fail on literal 2.15.0 across the real command forms | VERIFIED | test: `Repro999_43` and `InterpreterFacts` pass (old side materialized from d5acc19 with blob-identity check). probe: the 2.15.0 call form `python3 <script>` with `PYTHONPATH=.` ran both the repository `sitecustomize.py` and the user-site `usercustomize.py`; `python3 -E -s ""` ran the repository `__main__.py` (rc 0). |
| 3 | SC 2a: benign markers never execute through any inventoried helper or hook form | VERIFIED | probe: live hooks.json argv with `PYTHONPATH=.`, `PYTHONSTARTUP` and a planted user site: no marker for main session, review-agent `git stash pop`, review-agent `git status`. `python3 -E -s statepath.py`: no marker. test: `Planted`, `HookPlanted`, `FlagMutants`, `EveryCallCarriesFlags` pass. |
| 4 | SC 2b: trusted sibling imports keep working | VERIFIED | test: `Sibling` (bash and zsh) and `Planted` (asserts no ImportError across every script with a call site) pass. probe: scorer, config and guard each returned normal output through their real fences under `-E -s`. |
| 5 | SC 2c: the offline suite passes | VERIFIED (record + partial re-run) | record: 5419 passed / 3 skipped on 1fa057e5. HEAD differs from 1fa057e5 by `.github/workflows/offline-suite.yml` only. Re-run at HEAD: the five phase test files plus `.github/scripts` (which holds `test_workflow_shape.py`, the only test that reads that workflow file): 392 passed, 0 skipped, 2339 subtests. Full suite not re-run; I found no reason to doubt the record. |
| 6 | SC 3a: an empty or missing helper path refuses in the same call with one line and runs nothing | VERIFIED | probe, bash and zsh, states empty / unset / missing / directory, real fence text: scorer exits 1 with the HALTED line; config prints the one notice line and sets defaults; prose guard prints one refusal line and returns 1; scope guard fence exits 1 with its refusal. No marker in any of 32 cells. `$VC_ROOT` empty or stale: rc 2, exactly one stderr line (Python's `can't open file`), empty stdout, no marker. See the WR-02 caveat below. |
| 7 | SC 3b: normal helper and hook calls behave as on 2.15.0 | VERIFIED | test: `CleanEnvDifferential` (37 fences), `BoundVarDifferential` (11 sites), `HookDifferential` (28 must-not-differ cases) pass, each two-sided. probe: usable-path scorer, config, guard and scope fences produced normal output under both shells. `score.py` is byte-identical to d5acc19 (`git diff --quiet` rc 0), so the 170-run replay cannot differ. |
| 8 | SC 3c: trusted interpreter, git/node configuration and OS permissions are documented prerequisites | VERIFIED | The owner's D-10 note is present word for word in `plugins/vibe-check/README.md` and `README.md` line 52. `Readme` lock (7 tests, drop and reword mutants per copy) passes. |
| 9 | Hook starts as `python3 -E -s` (now `-E -s -X utf8`), path passed only as `$1` | VERIFIED | hooks.json read directly. probe: a plugin path containing a space and `$(touch …)` ran nothing and blocked with rc 2. `HookPathSafety`, `HookFlags` pass. |
| 10 | Hook with an empty, missing or directory script path blocks (rc 2) with one recovery line; no Python runs | VERIFIED | probe: all three states gave rc 2 and the single line naming `claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran` in a separate terminal, then relaunch. No marker. |
| 11 | CR-01 fix: under a non-UTF-8 locale a review agent's non-ASCII mutating command is blocked | VERIFIED | test: `HookLocale` x3 and `test_listed_difference_non_utf8_locale` ran (not skipped) on macOS and passed; they also ran and passed in an Ubuntu 24.04 container after the workflow's `localedef` step. |
| 12 | No switch turns the protection off; the TRUST-01 resolver is byte-unchanged (D-01, D-02) | VERIFIED | Flags are literal text at all 92 sites. `git diff --quiet 7a7bb828 HEAD -- phases/shared/01-bootstrap.md` rc 0. Only non-test script changed is gitguard.py, docstring only (diff read). |
| 13 | D-06: a helper that cannot run is never reported as a completed step | VERIFIED | test: `D06Classes`, `D06Branching` (58 fences, both shells, two-sided: a stand-in helper is reported done), `D06NoBranch`, `D06Safety` pass. Test bodies read: they assert no marker, the refusal text, not-reported-done and an unchanged tree. The three added sentences are present in 05-state.md:170, 30-collect-score.md:108, 45-persist.md:84; the 05-state wording is the WR-01 corrected form. |
| 14 | Records: intended-difference list, residuals, offline and live evidence kept separate | VERIFIED | 69-REPLAY.md sections 7, 9 and 12 exist and match what I observed. ROADMAP 999.43 carries the dated "Repaired in Phase 69 (offline evidence; live checks pending Phase 71)" note. Live items are marked PENDING, none as passed. |

**Score:** 14/14 truths verified offline.

### Residuals checked against the success criteria

Stated up front, per the owner's rule that a known limit must be measured against the phase criteria before it is offered.

| Residual | Fails SC 1-3? | Fails the milestone finish line? | Assessment |
|----------|---------------|----------------------------------|------------|
| WR-02: empty `$VC_ROOT` resolves to `/scripts/<name>.py`; where that file exists on the machine, it runs | No, as written | No | The code that would run is a file at the machine's filesystem root, not code from the reviewed repository, so HELP-01 holds. The path in that case is neither empty nor missing, so HELP-02's wording holds. The exception is a repository checked out at `/` itself. Behavior is the same as 2.15.0. The plan truth "refuses … at every one of the `$VC_ROOT` sites" is true on this machine and conditional on `/scripts/<name>.py` not existing. 69-REPLAY.md residual 9 states this honestly. Needs the owner's acceptance, since the current ruling is the orchestrator's. |
| fix.md sibling fence reads variables bound in another call | No | No | Fails closed (a late-found sibling is recorded `errored`). Pre-existing on 2.15.0. Not a HELP-01/02 defect. Candidate backlog item. |
| SA-01: 06-config.md fence never prints `CONFIG_JSON` / `CONFIG_EXIT` | No | Not by itself | Pre-existing on 2.15.0, outside HELP-01/02. If the model cannot see those values, a user's `.vibe-check.toml` settings could be silently ignored. Still awaiting the owner's ruling: live check in Phase 71, or a backlog item. |

### Deferred Items

Live-session checks, carried to Phase 71 under GATE-08. None is required by Phase 69's own success criteria, which are all offline-checkable.

| # | Item | Addressed In | Evidence |
|---|------|--------------|----------|
| 1 | Hook block message rendering with the script missing | Phase 71 | SC 3: live checks listed as pending, never as passed → Phase 71 live batch: PASS, see 71-LIVE.md L69-1 |
| 2 | Config notice shown to the user | Phase 71 | same → Phase 71 live batch: PASS, see 71-LIVE.md L69-2 |
| 3 | Model runs the new guard commands and the scorer stop as written | Phase 71 | same → Phase 71 live batch: PASS, see 71-LIVE.md L69-3 guard-commands; PASS, see 71-LIVE.md L69-3 scorer-stop |
| 4 | Model obeys the 69-05 silent-fence sentences | Phase 71 | same → Phase 71 live batch: PASS, see 71-LIVE.md L69-4 collect; PASS, see 71-LIVE.md L69-4 scope-record; PASS, see 71-LIVE.md L69-4 stop-line |
| 5 | Hook wrapper with the script present in a live session (WR-03) | Phase 71 | same → Phase 71 live batch: PASS, see 71-LIVE.md L69-5 |

Item 5 carries the most risk of the five. If Claude Code joins or substitutes the hook's `args` differently from its documented behavior, either every matched tool call is blocked or the guard stops working. The offline harness models that behavior; it does not observe it.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `plugins/vibe-check/hooks/hooks.json` | `sh` wrapper, path check, `exec python3 -E -s` | VERIFIED | Contains `exec python3 -E -s -X utf8 "$1" hook`; exercised by probe |
| `plugins/vibe-check/scripts/test_helper_invocation_safe.py` | Repro, inventory, flags, Tier A, bound-variable, README locks | VERIFIED | 2642 lines; 16 classes including `Repro999_43`, `TierA`, `BoundVarBehavior`; passes |
| `plugins/vibe-check/scripts/test_hook_invocation_safe.py` | Hook flags, planted, missing, differential, path safety | VERIFIED | 430 lines; `HookDifferential` present; 11 tests pass on macOS and Ubuntu |
| `plugins/vibe-check/scripts/test_helper_consumers.py` | D-06 classifier, branching table, safety fixtures | VERIFIED | 1336 lines; `D06*` classes present; passes |
| `plugins/vibe-check/scripts/test_gitguard.py` | Static contract for the wrapper | VERIFIED | `TestHooksJson` passes |
| `plugins/vibe-check/scripts/gitguard.py` | Docstring only | VERIFIED | Diff read: comment lines only |
| `phases/review/30-collect-score.md` | `[ -f "$SCORE_PY" ]` inside the invocation fence | VERIFIED | Line 135-136; halts before `SCORED` is assigned (probe) |
| `phases/review/06-config.md` | `[ -f "$CONFIG_PY" ]` with the notice arm | VERIFIED | Lines 43-50; description text matches the fence (IN-01) |
| `phases/shared/90-finalize.md` and four other prose guard sites | Same-call guard command | VERIFIED | Five identical `if [ -f "$GUARD_PY" ]; then …; else …; false; fi` commands found |
| `plugins/vibe-check/README.md`, `README.md` | D-10 note | VERIFIED | Word for word in both |
| `.planning/phases/69-safe-helper-invocation/69-REPLAY.md` | Gate record | VERIFIED | Present; consistent with observed behavior |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|----|--------|---------|
| hooks.json `args` | `scripts/gitguard.py hook` | `exec python3 -E -s -X utf8 "$1" hook` | WIRED | Probe: review-agent `git stash pop` returned rc 2 with gitguard's own message; `git status` rc 0 |
| Each `$GUARD_PY` / `$CONFIG_PY` / `$SCORE_PY` call | `[ -f "$VAR" ]` in the same call | `&&`, `; then`, or `\|\| { … exit …; }` | WIRED | All 12 sites read; the check gates the call, it does not merely precede it (IN-02 lock) |
| Instruction-file calls | sibling imports in `scripts/` | script folder stays first on the import path under `-E -s` | WIRED | `Sibling`, `Planted` |
| 06-config.md notice arm | the user's screen | prose instruction to print the line | WIRED offline; live PENDING | Deferred item 2 |
| `HELPER_SAFETY_NOTE` constant | both READMEs | `Readme` lock | WIRED | Passes, with mutants |
| Inventoried helpers | child processes | `subprocess` | CHECKED | Every child spawned by an inventoried helper is `git` or the repository's own check commands (recorded residual 2, by design). The two scripts that spawn a child Python (`score43.py`, `batchsnap.py`) are development tools with no call site in any instruction file. |

### Data-Flow Trace (Level 4)

Not applicable: the phase ships no component that renders dynamic data.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Hook ignores planted startup code; decisions intact | own probe, live hooks.json argv, three payloads | rc 0 / 2 / 0, no marker | PASS |
| Hook fails closed on a missing, empty, directory or hostile path | own probe, four paths | rc 2, one recovery line, nothing ran | PASS |
| Bound-variable fences refuse in the same call | own probe, 4 fences x 4 bad states x bash and zsh | 32 of 32 refused, no marker | PASS |
| Usable paths still work | same probe, usable state | scorer JSON, config JSON, `contained` | PASS |
| `$VC_ROOT` empty or stale | own probe, bash and zsh | rc 2, one stderr line, no marker | PASS |
| Phase test files and CI-script tests at HEAD | `pytest -q -p no:cacheprovider -rs` over the five phase files and `.github/scripts` | 392 passed, 0 skipped, 2339 subtests, 146 s | PASS |
| CI locale step works on Ubuntu 24.04 | `docker run ubuntu:24.04`: `localedef -i ja_JP -f EUC-JP ja_JP.eucJP`, then `test_hook_invocation_safe.py` | codec `utf-8` before, `EUC-JP` after; 11 passed, 0 skipped (Python 3.12.3) | PASS (local stand-in for the runner) |
| Stdlib gate | `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` | 37 shipped files, no third-party imports | PASS |
| Full offline suite | not re-run | 5419 passed / 3 skipped on 1fa057e5 (record) | SKIP (record accepted; HEAD adds one workflow file) |
| Scorer replay vs 2.15.0 | not re-run | 170 compared / 0 differing (record); `score.py` byte-identical to d5acc19 confirmed | SKIP (cannot differ) |

### Probe Execution

No `scripts/*/tests/probe-*.sh` probes are declared or present for this phase. Step 7c: not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| HELP-01 | 69-01, 69-02, 69-03, 69-06 | Ambient `PYTHONPATH` / startup imports and empty-path execution cannot run repository code across the real helper and hook invocations; sibling imports keep working | SATISFIED (offline) | Truths 1-4, 9, 11, 12 |
| HELP-02 | 69-01 to 69-06 | An empty or missing helper path refuses in the same call; normal helper and hook calls still work | SATISFIED (offline) | Truths 6, 7, 10, 13; WR-02 caveat recorded |

No orphaned requirements: REQUIREMENTS.md maps only HELP-01 and HELP-02 to Phase 69, and both are claimed by plans. REQUIREMENTS.md still shows both as "Pending"; updating that is the orchestrator's bookkeeping.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | No `TBD`, `FIXME`, `XXX`, `TODO`, `HACK` or `PLACEHOLDER` added by the phase diff (43 files) | - | - |
| `test_hook_invocation_safe.py` | 2 sites | `skipUnless(non_utf8_locale_available())` | Info | The only skip markers the phase adds. They did not skip on macOS or in the Ubuntu probe. If the locale step ever breaks on the runner, the skip guard stops the CI run, which is the intended behavior. |

### Human Verification Required

#### 1. Linux CI on the pushed commit

**Test:** Push the branch or open the PR, then read the offline-suite workflow run.
**Expected:** Suite green; the four hook locale tests run and pass; the skip guard passes with the recorded skip set unchanged.
**Why human:** The branch has no upstream, so CI has never run on it, and commit 25c3d7de has only been exercised in a local container. 69-VALIDATION.md lists this as a condition before verification is complete.

#### 2. Owner ruling on residual WR-02

**Test:** Decide whether "an empty plugin root resolves to `/scripts/<name>.py`, which runs if that file exists on the machine" is an accepted known limit.
**Expected:** Accept (same as 2.15.0; does not fail the phase criteria as written), or request a same-call `[ -n "$VC_ROOT" ]` check as follow-up.
**Why human:** Product decision. The ruling on record is the orchestrator's.

Also awaiting the owner, but not gating this phase: SA-01 (config fence output; live check in Phase 71 or backlog item).

### Gaps Summary

No gaps. Every roadmap success criterion and every plan must-have is met by code that I exercised directly or by tests I re-ran at HEAD. The code-review findings CR-01, WR-01, IN-01 and IN-02 are present in the tree as fixed.

What remains is not missing implementation:

- one automated check that can only happen after a push (Linux CI),
- one owner decision on a recorded residual,
- five live-session checks that belong to Phase 71 and are recorded as pending.

---

_Verified: 2026-11-30T22:27:00Z_
_Verifier: Claude (bm-verifier)_


## Human verification outcome (2026-11-30)

- Linux CI run 46527664662 at 25c3d7de: success; 5415 passed, 2 skipped (recorded set), skip guard matched; hook locale tests ran on the runner.
- WR-02: owner accepted as known limit (ROADMAP 999.51).
- SA-01: owner routed to the Phase 71 live list (ROADMAP 999.51).

Status moved human_needed -> passed. Live checks (a)-(e) remain pending for Phase 71.

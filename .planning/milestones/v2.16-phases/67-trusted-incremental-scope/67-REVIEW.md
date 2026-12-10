---
phase: 67-trusted-incremental-scope
reviewed: 2026-11-20T00:00:00Z
depth: standard
files_reviewed: 18
files_reviewed_list:
  - .github/scripts/test_stdlib_only.py
  - README.md
  - plugins/vibe-check/commands/deep-review.md
  - plugins/vibe-check/commands/review.md
  - plugins/vibe-check/phases/review/05-state.md
  - plugins/vibe-check/phases/review/30-collect-score.md
  - plugins/vibe-check/phases/review/40-render.md
  - plugins/vibe-check/phases/review/45-persist.md
  - plugins/vibe-check/phases/shared/00-contract.md
  - plugins/vibe-check/scripts/scope_trust.py
  - plugins/vibe-check/scripts/test_cross_call_vars.py
  - plugins/vibe-check/scripts/test_diff_ranges.py
  - plugins/vibe-check/scripts/test_pasted_name_guard.py
  - plugins/vibe-check/scripts/test_scope_args.py
  - plugins/vibe-check/scripts/test_scope_trust.py
  - plugins/vibe-check/scripts/test_scope_trust_prose.py
  - plugins/vibe-check/scripts/test_worktree_snap.py
  - plugins/vibe-check/templates/output-format.md
findings:
  critical: 1
  warning: 2
  info: 4
  total: 7
status: issues_found
---

# Phase 67: Code Review Report

**Reviewed:** 2026-11-20T00:00:00Z
**Depth:** standard
**Files Reviewed:** 18
**Status:** issues_found

## Summary

Reviewed the phase diff `a2f86b71..HEAD`. The focus was `scope_trust.py` and the prose fences in 05-state.md, 40-render.md and 45-persist.md. The helper itself is careful. Every git call uses an argv list with a timeout. The state refusals match `carry_state`. The trust test is plain string equality with a private copy stored under `git rev-parse --git-path`. Range text is never echoed, and option-looking range ends are blocked with a leading-`-` guard plus `--end-of-options`. The bind fence, the wider fence and the confirm fence quote every substituted literal, and each value is either validated hex or a fixed word before it reaches git.

The main defect is in where the private copy gets written. Phase 4.5 runs `record` "on every route". PR and range passes share the default route's state file, and they persist `head_sha = <current HEAD>`. So after a PR or range review, the next default review trusts HEAD and says "since your last review", even though the commits before HEAD were never reviewed. This is the same harm class as 999.27: committed changes are silently skipped. This time the cause is the tool's own record, not a planted file.

A second gap: `record` vouches for whatever `head_sha` the state file holds when it runs. It does not check that this pass actually wrote that value. Separately, the range line misstates the effective range for `a...b`.

The convention check (`gsd-tools verify conventions --check`) returned no findings.

## Critical Issues

### CR-01: A PR or range pass records HEAD as reviewed, so the next default pass silently skips unreviewed commits

**File:** `plugins/vibe-check/phases/review/45-persist.md:69-74` (the record fence and the "Run it on every route" rule). Related lines: `plugins/vibe-check/phases/review/05-state.md:20-28` (PR and range share `<repo>-<branch-slug>.json` with the default route) and `45-persist.md:13` (`"head_sha": "<current HEAD>"` on every route).

**Issue:** The default, PR and range routes all use the same state file. Every pass persists `head_sha` as the current local HEAD, and the new record fence then copies that value into the private store, which marks it as "this machine reviewed up to here". On a PR or range route that claim is false:
- `/vibe-check:review HEAD~1..HEAD` on a branch with 10 unreviewed commits records HEAD.
- `/vibe-check:review 42`, a PR whose head may not even be the local branch, also records the local HEAD.

The next plain `/vibe-check:review` then passes `check` as `SCOPE_BASIS=trusted`. It narrows to `HEAD..worktree` with no prompt and renders `Reviewed: <h>..<h> + uncommitted changes (pass N, since your last review)`. The other 9 commits (or the whole branch, in the PR case) are never reviewed, and the report says the opposite.

The narrowing itself predates this phase, because 2.15.0 used `head_sha` unconditionally. This phase is what turns the value into a "trusted" record and promises that trust means this machine reviewed up to that commit. No test covers `record` on a PR or range route: `test_scope_trust_prose.PersistRecordFence` only exercises the default chain.

**Fix:** Record only when the pass actually reviewed up to HEAD, which means the default and GSD routes. For example, gate the record fence in 45-persist.md:

```
Run it on the default and GSD routes only (never after a PR or range pass:
those review a fixed range, not "everything up to HEAD"), after the state
write and never before it.
```

Make the gate mechanical as well, so prose drift cannot undo it. Add `--mode default|gsd` to `record` and have it refuse any other mode (`SCOPE_RECORD=not-written`). Add a prose test that a range pass followed by a default pass reports `SCOPE_STATUS=no-record`, or `mismatch` if an earlier record exists. That pairs with WR-01 below. A cleaner long-term fix is separate state keys for PR and range, but that changes the state schema.

## Warnings

### WR-01: `record` trusts whatever `head_sha` the state holds, not the value this pass wrote

**File:** `plugins/vibe-check/scripts/scope_trust.py:269-281`, `plugins/vibe-check/phases/review/45-persist.md:69-74`

**Issue:** `record()` reads the state file's last `head_sha` and writes it to the private copy without checking that this pass produced it. The state write in Phase 4.5 is model-performed with no fence and no exit check, while the record fence runs as its own Bash call. If the write fails, is skipped, or lands at a different path, `record` still runs and vouches for the earlier `head_sha`. That earlier value may be a planted or unconfirmed one, for example on a run where the owner chose "wider", which deliberately writes nothing at confirm time.

The next pass then trusts a commit nobody confirmed, which reopens 999.27. The docstring ("the value the next check reads, never a fresh HEAD") makes this deliberate, but there is nothing tying the recorded value to the pass that just ran.

**Fix:** Pass the commit this pass reviewed and refuse on disagreement:

```python
def record(root, state_path, expect):
    state, reason = read_state(state_path)
    sha = carry_state.last_head_sha(state) if reason is None else None
    if sha is None or sha != expect or sha != _head(root):
        return EXIT_OK, "SCOPE_RECORD=not-written\n", NOTE_NOT_WRITTEN
    ...
```

In the fence, use `--expect "<head-sha>"`, the literal HEAD that the pass entry's `head_sha` holds. At minimum, require `sha == _head(root)`, so the record is never older than the tree the pass ran on.

### WR-02: The range line misstates the effective range for `a...b` (symmetric) ranges

**File:** `plugins/vibe-check/scripts/scope_trust.py:480-487, 522-528`

**Issue:** Range mode accepts `a...b`. Its `<ref>..<ref>` match also matches three dots, and Phase 3 runs `git diff a...b`, which diffs `merge-base(a,b)..b`. `_range_ends` splits on `...` and prints `a7..b7 (pass N, the range you gave)`, giving `a` as the start. When `a` is not an ancestor of `b` (for example `main...feature` after main has moved on), the report names a range that was not the one reviewed. That breaks the phase's "every report states the effective range" promise.

`test_range_line_range_mode_resolves_ends` cannot catch this. Its `feat/x~2...feat/x` fixture is linear, so `merge-base == a` and both forms give the same output.

**Fix:** For `...`, resolve the start as `git merge-base --end-of-options <a> <b>`. Alternatively, print `merge-base(a7,b7)..b7` or a distinct wording such as `Reviewed: changes on b7 since it split from a7`. Then add a test fixture where `a` has diverged from `b`.

## Info

### IN-01: The bind-fence halt message blames `head_sha` for every refusal

**File:** `plugins/vibe-check/phases/review/05-state.md:67-73`

**Issue:** The `*)` arm prints "the state file's last-pass head_sha is not a commit sha" for every non-0/3 exit. That includes "state is not valid JSON", malformed-state reasons, and `refused: scope_trust arguments`, which happens for example when `$(git rev-parse --show-toplevel)` is empty outside a repo. The helper's own stderr line appears just above it, but the halt sentence then contradicts it.

**Fix:** Word the halt as "the saved review state could not be read (the line above says why)" and keep the existing recovery advice.

### IN-02: The stop-line fence has no failure handling

**File:** `plugins/vibe-check/phases/review/05-state.md:144-148`

**Issue:** Step 4 tells the model to print the literal after `STOP_LINE=`, but it does not say what to do if the fence exits 2 or prints nothing. The render fence has a fallback ("render `Reviewed: range could not be read`"); this one does not, so the model is left to improvise.

**Fix:** Add: "If the fence exits non-zero, print `No new changes since pass {{$PASS_NUMBER - 1}}.` and stop."

### IN-03: The `{{range_line}}` template has no blank line after the Summary

**File:** `plugins/vibe-check/templates/output-format.md:15, 190`

**Issue:** In Markdown, `{{range_line}}` on the line directly after `**Summary:** ...` joins the Summary paragraph, so it renders on one line. 40-render.md puts a blank line between them, so the two templates disagree.

**Fix:** Add a blank line before `{{range_line}}` in both template blocks, matching 40-render.md.

### IN-04: The step-4 stop-message lock got weaker

**File:** `plugins/vibe-check/scripts/test_scope_args.py:337-342`

**Issue:** The lock used to assert the exact stop sentence. It now only checks that the substrings `STOP_LINE=` and `and stop` appear somewhere in the line. A rewording that drops "No new changes since pass" or the compared range still passes.

**Fix:** Also assert the `No new changes since pass {{$PASS_NUMBER - 1}} (compared` fragment.

## Set aside (needs ruling)

### SA-01: Range text reaches a shell inside double quotes

**Where:** `plugins/vibe-check/phases/review/40-render.md:186` (`--range "<range>"`). The sites that already existed are `phases/review/00-scope.md:70,74` (`--range "<range>"` and the unquoted `git diff <range>`).

**Why excluded:** This phase adds one more site, but it uses the same unvalidated `<range>` literal that 00-scope.md already puts into Bash. Inside double quotes, a `$(...)` in user-typed range text still expands. The root cause is in 00-scope's range detection, which has no character allowlist; that file is not part of this phase.

**Effect if left as is:** A range argument containing `$(...)` or backticks runs as a command. That happens already at Phase 0, so the new site adds no new exposure, but every additional site is one more place where the absolute rule "no user input into a shell without an allowlist" is broken.

**Needs:** A decision on whether to add a range-text allowlist (for example `^[A-Za-z0-9._/~^@{}-]+\.\.\.?[A-Za-z0-9._/~^@{}-]*$`) to 00-scope.md now or defer it.

### SA-02: Repository-controlled state still drives the other carried fields

**Where:** `plugins/vibe-check/phases/review/05-state.md` step 2 (`$CARRYFORWARD`, `$FIX_VERDICTS_PREV`, decided and deferred hashes, `medium_acknowledgments`)

**Why excluded:** 999.27 is about the incremental base only. The other carried fields in the same committed state file are still taken without question.

**Effect if left as is:** A committed or planted state file can still pre-acknowledge findings, mark them deferred or decided, or seed fix verdicts. That changes what the report shows, even though the reviewed range is now protected.

**Needs:** A ruling: in scope for a follow-up backlog item, or accepted.

---

_Reviewed: 2026-11-20T00:00:00Z_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: standard_

## Fix status

_Updated: 2026-11-20 (bm-code-fixer). Scope: CR-01, WR-01 and IN-03 only. WR-02, IN-01, IN-02, IN-04, SA-01 and SA-02 are untouched and still open._

Tests first: `263a42ab test(67-review): record only on default/GSD routes and only the reviewed HEAD (RED)`.

| Finding | Status | Commit | What changed |
|---|---|---|---|
| CR-01 | fixed | `3feb59e4` | 45-persist.md runs the record fence on a default or GSD pass only, with a fixed route word (`--mode "<default|gsd>"`), and never after a PR, range or `--all` pass. `scope_trust.py record` also takes `--mode` and refuses any other route itself: one note line, nothing written, exit 0. Prose chain test: a range or PR pass followed by a default pass reports `no-record`, or `mismatch` when an earlier record exists. It is never trusted. |
| WR-01 | fixed | `531a6b49` | `record` takes `--expect` (the head_sha this pass wrote). It writes only when the state's last head_sha equals `--expect` and is still HEAD; otherwise one note line, nothing written, exit 0. The fence passes `--expect "<head-sha>"`: the pass entry's head_sha, which is the head end of the printed `DIFF_RANGE=`. |
| IN-03 | fixed | `5b875d22` | output-format.md has a blank line between the Summary line and `{{range_line}}` in both blocks, matching 40-render.md. The render lock now requires it. |

Mutation evidence: removing each new guard (the route check, the expect check, the HEAD check, the prose route rule or fence placeholder, and the template blank line) makes its new tests fail. The files were restored afterwards (`git diff` empty). In-suite mutants `test_mutant_r1`..`r3` keep the helper guards locked.


## Owner rulings (2026-11-29)

- SA-01 → backlog 999.48, folded into Phase 68.
- WR-02, SA-02, IN-01, IN-02, IN-04 → carried as backlog 999.49 (not scheduled).

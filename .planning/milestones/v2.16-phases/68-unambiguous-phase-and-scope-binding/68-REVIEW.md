---
phase: 68-unambiguous-phase-and-scope-binding
reviewed: 2026-11-29T00:00:00Z
depth: standard
files_reviewed: 30
files_reviewed_list:
  - plugins/vibe-check/scripts/scope_bind.py
  - plugins/vibe-check/scripts/review_archive.py
  - plugins/vibe-check/scripts/fixtures/future-schema.json
  - plugins/vibe-check/phases/review/00-scope.md
  - plugins/vibe-check/phases/review/00-scope-all.md
  - plugins/vibe-check/phases/review/03-estimate-gate.md
  - plugins/vibe-check/phases/review/05-state.md
  - plugins/vibe-check/phases/review/05-state-all.md
  - plugins/vibe-check/phases/review/06-config.md
  - plugins/vibe-check/phases/review/10-triage.md
  - plugins/vibe-check/phases/review/30-collect-score.md
  - plugins/vibe-check/phases/review/40-render.md
  - plugins/vibe-check/phases/review/45-persist.md
  - plugins/vibe-check/phases/shared/90-finalize.md
  - plugins/vibe-check/phases/deep-review/2c-codex-kickoff.md
  - plugins/vibe-check/commands/review.md
  - plugins/vibe-check/commands/deep-review.md
  - README.md
  - plugins/vibe-check/scripts/test_scope_bind.py
  - plugins/vibe-check/scripts/test_scope_bind_prose.py
  - plugins/vibe-check/scripts/test_review_archive.py
  - plugins/vibe-check/scripts/test_state_shape.py
  - plugins/vibe-check/scripts/test_carry_state.py
  - plugins/vibe-check/scripts/test_scope_args.py
  - plugins/vibe-check/scripts/test_cross_call_vars.py
  - plugins/vibe-check/scripts/test_pasted_name_guard.py
  - plugins/vibe-check/scripts/test_scope_trust_prose.py
  - plugins/vibe-check/scripts/test_diff_ranges.py
  - plugins/vibe-check/scripts/test_worktree_snap.py
  - .github/scripts/test_stdlib_only.py
findings:
  critical: 0
  warning: 4
  info: 7
  total: 11
status: issues_found
---

# Phase 68: Code Review Report

**Reviewed:** 2026-11-29
**Depth:** standard
**Files Reviewed:** 30
**Status:** issues_found

## Summary

I reviewed the phase-68 diff (`fb0d9dc7..HEAD`, `.planning/` excluded) against the owner-locked decisions D-01..D-12 and the intended-differences list in 68-REPLAY.md. Behavior those documents name as intended is not reported as a bug.

What holds up:
- `scope_bind.py` never runs a program and never echoes untrusted text. Its argument parser fails closed, and its range, PR and phase allowlists match D-10.
- Typed text now enters the shell only as the body of a quoted here-document, at every site I checked. I found no remaining unquoted `<range>`, `<ref>`, `<pr-ref>` or `<narrow>` placeholder in a fence. I ran the here-document read under both bash and zsh, and `$(...)` and backticks stay literal text in both.
- The archive (set-aside) step reuses the no-clobber `review_archive.archive`. The `.superseded-` name cannot be mistaken for the `.archived-` name that marks a closed key.
- `carry_state` copies the whole state before it adds anything, so it keeps the new `target` key.
- `test_scope_bind.py` passes (127 tests, 599 subtests).

No blocker was found. The four warnings are:
1. A workflow regression in the fix loop's own re-entries. The new "exactly as the user typed" wording conflicts with how Close out and the Rerun pass `$ARGUMENTS`.
2. A README sentence that contradicts D-05/D-07.
3. A whole-tree `--all` key collision. The new owner check turns it into repeated archiving, and two documents wrongly say it cannot happen.
4. A way around the phase-path line-break guard (reproduced).

## Warnings

### WR-01: Fix-loop re-entries no longer have a defined way into the normalizer, so Close out and the carried close-out can be lost

**File:** `plugins/vibe-check/phases/review/00-scope.md:12-17`, `plugins/vibe-check/phases/review/06-config.md:31-35` (interacts with `plugins/vibe-check/phases/review/50-fix-loop.md:221,225`)
**Issue:** Phase 68 changed how the arguments reach the normalizer. The value no longer comes from `$ARGUMENTS` in the environment: `test_scope_args.py::test_environment_arguments_no_longer_reach_the_fence` now pins that the environment value never reaches the fence. Instead, the model fills one here-document line with "the arguments exactly as the user typed them, character for character, adding nothing".

The fix loop re-enters Phase 0 with values it builds itself:
- Close out re-enters with `$ARGUMENTS = "${original_args} --finalize"`.
- The D-17 Rerun re-enters with `$ARGUMENTS = "${original_args} --close-out-after-rerun"`. `00-scope.md:10` says only the Rerun ever writes that token.

Neither token was typed by the user. Read literally, the new instruction makes the model put back the user's original text (for example `13`):
- Close out then prints `FINALIZE_MODE=0` and runs one more review pass. On a default review with every fix committed, it stops with "No changes to review." instead of closing out.
- The carried close-out marker is never seen, so the card is shown again after the owner said "close out".

No sentence in `00-scope.md` or `06-config.md` says what to fill in on a re-entry. The offline tests fill the line from a table, so they cannot catch this. Close out from the fix loop is a required workflow.
**Fix:** In both fences, define what fills the line: "the current `$ARGUMENTS`: the user's typed arguments on a fresh invocation, or, on a fix-loop re-entry (Close out or the Rerun), exactly the `$ARGUMENTS` value that re-entry sets (`${original_args} --finalize` / `${original_args} --close-out-after-rerun`)". Add a prose lock that fails if the re-entry sentence is removed. Add the Close out and Rerun re-entries to the Phase 71 live list.

### WR-02: README says `feat/a` and `feat-a` "keep separate saved progress"; the design archives instead

**File:** `README.md:46`
**Issue:** The README says: "Branches named `feat/a` and `feat-a` now keep separate saved progress." D-05 keeps the shared sanitized filename ("No filename/key change"), and D-07 archives the other branch's progress and starts at pass 1. 68-CONTEXT.md even lists "Separate saved progress per PR/range/branch (switching back resumes)" as rejected. A user who believes the README and switches between the two branches will find their progress archived with a pass-1 restart, the opposite of what they were told. The open findings are also not carried forward (the README's own last bullet says so).
**Fix:** Reword to match the behavior, for example: "Branches named `feat/a` and `feat-a` are no longer mixed up. They still share one saved-progress file, so reviewing one archives the other's progress (kept as `.superseded-<date>`) and starts at pass 1." Add a README lock row that rejects "keep separate saved progress" for branch names.

### WR-03: `--all whole-tree` and `--all` share one state file; the owner check archives each in turn, and two documents say this cannot happen

**File:** `plugins/vibe-check/phases/review/05-state-all.md:11-31` (key rule in the unchanged `statepath.py`); claims in `README.md:47` and `68-REPLAY.md` "Gate note carried from 68-09"
**Issue:** The `--all` key hashes `<repo>:<branch>:<SCOPE_TOKEN>`, where `SCOPE_TOKEN` is the literal `whole-tree` when the narrow is empty. So a narrow typed as `whole-tree` (a real folder name) hashes to the same key as the whole tree. I confirmed it: `{"narrow": ""}` and `{"narrow": "whole-tree"}` both resolve to `.turingmind/state/format-53/by-mode/all/5a34f41c4909.json`.

Before phase 68 the two runs silently shared progress. Now their owner values (`""` and `"whole-tree"`) differ, so each run archives the other's progress and restarts at pass 1. On Close out, each refuses the other. The named commands do clear it, so there is no refusal loop.

Two claims are false as a result:
- The README says "Each narrowed `--all` path keeps its own saved progress, separate from the whole tree".
- The REPLAY gate note says "A mismatch at an `--all` key arises only when a state file is copied there by hand".
**Fix:** The smallest safe fix that changes no key: name the collision in the README and the REPLAY gate note as a known residual. A real fix needs an empty-narrow token that no allowed narrow can equal, for example one holding a character outside `[A-Za-z0-9._*/-]` such as `:whole-tree`. That changes the whole-tree key, so it is a state-format decision for the owner; either way, add a test that pins the collision as recorded.

### WR-04: A phase folder whose name ends in a line break gets past the path guard and binds a folder that does not exist

**File:** `plugins/vibe-check/phases/review/00-scope.md:115-117`; `plugins/vibe-check/scripts/scope_bind.py:293-300`
**Issue:** `scope_bind.py phase` prints the resolved path raw. It masks control characters only in refusal lists. The fence captures that output with `$(...)`, which removes every trailing newline before the `case` line checks for `$'\n\r'`. So a folder named `01-x<LF>` (planted by a hostile commit or archive) resolves through the unique-prefix rule from `/review 01-x`'s short form, and the guard is skipped.

I reproduced it in a scratch repo: with only `.planning/phases/01-x\n` present, the fence printed `PHASE_DIR=[.planning/phases/01-x]`, and `ls` on that path fails. The review then binds state key `01-x.json`, reads intent docs from a missing folder, and its phase range comes out empty, without the "Review halted — … line break" stop that the guard promises. Nothing runs that should not, but the review silently binds the wrong target, which is the failure class this phase is meant to close.
**Fix:** Refuse in the helper. Never return a candidate whose name `_unprintable()` flags:
```python
if len(exact) == 1:
    if _unprintable(exact[0][1]):
        return (EXIT_HALT, "", HALT_UNPRINTABLE)  # new fixed message
    return (EXIT_OK, exact[0][0] + "\n", "")
# same check on the single prefixed match
```
Alternatively, print a sentinel after the path (`printf '%s\n.'`) and strip it in the fence, so trailing newlines survive the capture. Add a test with a folder named `01-x\n`.

## Info

### IN-01: The default review's owner value is read from git separately in each fence instead of being bound once

**File:** `plugins/vibe-check/phases/review/05-state.md:54`, `plugins/vibe-check/phases/review/45-persist.md:72`
**Issue:** The key fence, the owner check and the Phase 4.5 stamp each run `git branch --show-current` on their own. Every other kind uses a value printed once. If the branch changes during a long review (agents running, the user switches branches), the stamp records a branch that is not the one the key and the owner check used. The next review then archives that progress.
**Fix:** Print `TARGET_VALUE=<branch>` once in the 05-state key fence and substitute that literal in the owner-check and stamp fences, as is already done for `PR_TARGET=` and `RANGE=`.

### IN-02: `--repo "$(… | xargs basename)"` breaks on a repo folder whose name holds a quote

**File:** `plugins/vibe-check/phases/review/05-state.md:55`
**Issue:** `xargs` treats quotes and spaces specially. For a folder like `bob's-repo` it fails and `--repo` comes out empty, so `legacy_gsd` is false. Progress saved by 2.15 for a GSD phase is then archived on review and refused on Close out instead of being adopted. `05-state-all.md` uses the safer `basename "$(git rev-parse --show-toplevel)"`. The default key fence has the same `xargs` form (that part predates this phase), so the two agree, but the adopt rule inherits the fragility.
**Fix:** Use `basename "$(git rev-parse --show-toplevel)"` here, or record that this case falls on the archive side.

### IN-03: The README's upgrade note says GSD reviews "resume as before"; some do not

**File:** `README.md:48`
**Issue:** A 2.15 GSD state file is adopted only when the phase name does not start with `<repo>-`, and only when the phase name resolves to exactly one folder. Otherwise it is archived on review and refused on Close out.
**Fix:** Add: "unless the phase folder name begins with the repository folder name followed by `-`".

### IN-04: The refusal-list mask misses terminal-control characters outside ASCII

**File:** `plugins/vibe-check/scripts/scope_bind.py:259-263`
**Issue:** `_unprintable` masks C0 control characters, DEL, surrogate escapes and `$`, backtick, `"`, `\`. It does not mask C1 controls (U+0080 to U+009F, including the CSI introducer U+009B) or bidirectional-override and zero-width characters. A hostile folder name shown in a duplicate or prefix list could therefore make the listed path look different on screen.
**Fix:** Also mask `0x80 <= ord(c) <= 0x9F` and `unicodedata.category(c) in ("Cf",)`. `unicodedata` is in the standard library.

### IN-05: The Close out refusal tells a detached-HEAD user to "Check out that commit"

**File:** `plugins/vibe-check/scripts/scope_bind.py:514-515`
**Issue:** A detached-HEAD owner records the value `""`, so every detached HEAD matches it (68-REPLAY.md, residual 1). The refusal then says "Check out that commit and run /review --finalize", but no commit was recorded, and the user may already be on a detached HEAD.
**Fix:** "Run /review --finalize from a detached HEAD (any commit)".

### IN-06: A PR address on another repository is always suggested with `https://`

**File:** `plugins/vibe-check/scripts/scope_bind.py:503-505`
**Issue:** The stored PR identity does not keep the scheme. For an `http://` GitHub Enterprise address, the suggested command `/review https://host/...` names a different URL, which may not resolve.
**Fix:** Accept this (the identity has no scheme), or say "the pull request's web address" without building one.

### IN-07: A comment in the containment-check prose still describes the removed `find` lookup

**File:** `plugins/vibe-check/phases/review/00-scope.md:128`
**Issue:** It says the path "is CWD-relative (`find` output)". The path now comes from `scope_bind.py phase --planning .planning`.
**Fix:** "It is CWD-relative (`scope_bind.py phase` prints `.planning/...`)".

## Set aside (needs ruling)

### SA-01: A digits-only argument still routes to PR mode, so `/review 12` in a GSD project reviews PR #12, not phase `12-…`

**Where:** `plugins/vibe-check/phases/review/00-scope.md:58,103`
**Why excluded:** 2.15.0 behaves the same way. 68-REPLAY.md section 7 item 6 carries it to Phase 71 as a live check, and D-01..D-03 do not cover mode routing.
**Effect if left as is:** A GSD user who types the short phase number gets a PR review of a different target, or a PR refusal for `01`. The `02` → `02-code-review` example in the mode-4 prose can never be reached. This is the "wrong target" class phase 68 exists to close.
**Needs:** A ruling from the owner. Options: in scope (for example, route a digits-only argument to the GSD lookup when `.planning/` exists, or refuse when it is ambiguous), defer to Phase 71's live list, or accept.

### SA-02: Adopting a 2.15 GSD state after a duplicate-name rename can adopt the other folder's progress

**Where:** `plugins/vibe-check/scripts/scope_bind.py:576-580`
**Why excluded:** D-09 asks only that the phase name now resolve to exactly one folder. Under 2.15.0, two same-named folders shared one `<PHASE_ID>.json`, filled by whichever folder `find` listed first.
**Effect if left as is:** After the user follows the duplicate refusal's advice and renames one folder, the remaining folder adopts and resumes progress that may have belonged to the renamed one.
**Needs:** A ruling from the owner: accept (it is within D-09), or archive 2.15 GSD state whenever a `*-phases` archive holds a folder with the same name before the rename.

### SA-03: `$SCOPE_ARGS` is never printed, so the model removes the flags itself before filling the range, PR and phase lines

**Where:** `plugins/vibe-check/phases/review/00-scope.md:26-35,60,85,109`
**Why excluded:** 2.15.0 works the same way. A mistake fails closed: a leftover ` --codex off` is refused by the allowlists.
**Effect if left as is:** A flag left in by mistake gives a confusing "range is not in an accepted form" refusal instead of a review. Range identity (D-06) depends on the model removing the flags exactly the same way on every run.
**Needs:** A ruling: print `SCOPE_ARGS=` (output only; the next fence would still take it through a here-document), or accept.

---

_Reviewed: 2026-11-29_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: standard_

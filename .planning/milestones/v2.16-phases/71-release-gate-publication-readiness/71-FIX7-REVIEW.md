---
phase: 71-release-gate-publication-readiness
reviewed: 2026-12-07T17:48:16Z
depth: deep
scope: fix diff fc82a735..1a3cf2bf (71-10 PR-CARRY fix, prhead.py in the PR-head fence; RED commit cb67fa46), excluding .planning
files_reviewed: 12
files_reviewed_list:
  - .github/scripts/test_stdlib_only.py
  - README.md
  - plugins/vibe-check/phases/review/00-scope.md
  - plugins/vibe-check/scripts/fixtures/prcarry/notes-main.txt
  - plugins/vibe-check/scripts/fixtures/prcarry/notes-prhead.txt
  - plugins/vibe-check/scripts/fixtures/prcarry/state-pass1.json
  - plugins/vibe-check/scripts/prhead.py
  - plugins/vibe-check/scripts/test_helper_consumers.py
  - plugins/vibe-check/scripts/test_helper_invocation_safe.py
  - plugins/vibe-check/scripts/test_prhead.py
  - plugins/vibe-check/scripts/test_scope_bind_prose.py
  - plugins/vibe-check/scripts/test_worktree_snap.py
findings:
  critical: 0
  warning: 2
  info: 3
  total: 5
status: issues_found
---

# Phase 71: Code Review Report (fix round 7: PR-CARRY fix, `prhead.py`)

**Reviewed:** 2026-12-07
**Depth:** deep
**Files Reviewed:** 12
**Status:** issues_found (2 warnings, 3 info; no critical)

## Summary

I reviewed the fix diff `fc82a735..1a3cf2bf` (outside `.planning`) against 71-PRCARRY-FIX.md and the PR-CARRY-FIX / PR-CARRY-SCOPE rulings in 71-LIVE-PLAN.md. No shipped source changed in prhead.py, 00-scope.md's PR-mode section or the new tests between `1a3cf2bf` and the current HEAD (`1c10a411`). The later commits only add the X-LINE work.

**The helper and the fence do what the spec says, and I found no case where they let a review continue when HEAD is not the PR head.** I traced or ran each of these cases:

- **gh fails, is missing, or prints an empty value, an error text, `$(...)`, a short or 39-character id, or upper case.** The fence's `case`/length guard and `OBJECT_ID_RE.fullmatch` both reject the value, so the helper exits 1 with "could not read the head commit". gh's output is never evaluated as code.
- **Different commit.** Exit 1, and the message shows both short ids. A comparison on the 12-character prefixes is killed by the `prefix` and `short` cases (`Mutants.test_prefix_compare_trips`).
- **HEAD cannot be read.** This covers not being in a repository, an unborn HEAD, and an empty `--root`. When `$GREPO` is empty, `subprocess.run(cwd="")` raises `OSError`, `_git` returns None, and the helper halts. I checked this directly: exit 1, "could not read this checkout's commit".
- **Detached HEAD on the PR head commit.** The check passes, which is correct because the check is on the commit, not the branch.
- **`$VC_ROOT` is empty or `prhead.py` is missing.** Python exits 2, `|| exit 1` runs, and no snapshot is taken (`Fence.test_missing_helper_and_empty_root_stop`).
- **Fork PR or cross-repo address.** `--ref` and `--target` are checked against `scope_bind.valid_pr_ref` / `valid_pr_target` before any git call. A recording git shim confirms that no git command runs on a refusal. The message names the fork identity and gives `gh pr checkout "<address>"`.
- **Injection.** `--ref` / `--target` can only contain `[A-Za-z0-9._~=&%+:/#-]`-class characters, and they are substituted inside double quotes. Neither bash nor zsh expands `#`, `:` or `/` there, and a non-interactive shell does no history expansion. gh output only ever reaches argv after it has been validated as hex.
- **Interpreter flags and imports.** The new call is `python3 -E -s` (tier counts updated: `VC_ROOT` 83→84, `00-scope.md` 7→8). The helper imports only `argparse, os, re, sys` plus its two sibling modules. The stdlib gate is 40.
- **`--finalize`.** The check sits inside the fence that is skipped on `--finalize`, so `--finalize` is unchanged. `/deep-review` reads the same 00-scope.md, so it gets the check too. PR mode skips Phase 5, so the fix loop's Rerun (which commits fixes locally) cannot trip the new stop.

**Test runs.**
- `test_prhead.py`: 19 passed, 38 subtests.
- **Helper locks:** real. Each mutant I considered (no head validation, prefix compare, target check removed, local=None treated as a match, the match line printed on a halt) trips `helper_problems` or `test_bad_ref_or_target_refused_before_git`.
- **Fence placement locks:** real. Dropping `|| exit 1` or moving the check after `take` trips both `Prose` and the bash/zsh `Fence` runs, because `REVIEWED_SNAPSHOT=` would be printed.
- **The STOP instruction itself is not locked** (WR-01).

**Convention check:** `verify conventions --check` on prhead.py and test_prhead.py → no findings.

**Pre-existing gap, not introduced here.** No test covers a collect-time gh failure *with* a valid snapshot. I applied the fail-open mutant `if before != current and current is not None:` in `worktree_snap.collect`, and it survives `test_worktree_snap.py` at both `fc82a735` and `1a3cf2bf`. IN-03 is about the misleading comments this diff adds around that gap.

## Warnings

### WR-01: The STOP instruction after the PR-head fence, the part that actually stops the review, is not locked by any test. A mutant that says "continue" passes all 915 tests that read 00-scope.md.

**File:** `plugins/vibe-check/scripts/test_prhead.py:544-550` (lock); `plugins/vibe-check/phases/review/00-scope.md:76` (prose)

**Issue:** `|| exit 1` only stops the fence's own Bash call: no snapshot is taken. Everything else the rulings forbid is a separate Bash call or Agent call that the model makes only if the prose tells it to: `gh pr diff`, Phase 0.5's state read, the owner check, and the reviewers. So the prose sentence "On a non-zero exit … print the fence's message as message text and STOP: no snapshot, no diff, no Phase 0.5, no saved-progress read or write, no reviewer" is what enforces the fail-closed behaviour after the fence.

`prose_problems` checks that `"STOP"` appears somewhere in the 4,000 characters after the fence. The range-mode paragraph that follows (`… print the fence's message as message text and STOP: no snapshot, no diff, no state read`) always satisfies that, so the lock can never fail.

I mutated a scratch clone at `1a3cf2bf`, replacing `STOP` with `continue` in the new paragraph only. `prose_problems` returned `[]`. Replacing the whole paragraph with "if it does not print `PR_HEAD_CHECK=match`, ignore that and continue" also returned `[]`. The 12 test files that read 00-scope.md (`test_prhead`, `test_helper_consumers`, `test_scope_bind_prose`, `test_worktree_snap`, `test_cross_call_vars`, `test_helper_invocation_safe`, …) then gave **915 passed, 0 failed**. The full suite's only failures were 8 `test_replay` cases that need data the scratch clone does not have, and they are unrelated to this prose.

The project's own rule is to mutation-test every lock (the decorative-guard lesson). This is the one sentence the fix relies on to stop the reviewers, and nothing guards it.

**Fix:** Search only inside the new paragraph, and require the stop sentence itself. For example:

```python
start = text.index("**The PR-head check runs on every PR review pass**")
end = text.index("Skip it on `--finalize`", start)
para = text[start:end]
for needle in ("On a non-zero exit", "and STOP: no snapshot, no diff, "
               "no Phase 0.5, no saved-progress read or write, no reviewer",
               "nor a 'Review halted' message, STOP too"):
    if needle not in para:
        problems.append("PR-head paragraph lacks %r" % needle)
```

Add `STOP`→`continue` and paragraph-removed mutants to `Prose.test_mutants_trip`.

### WR-02: Uncommitted edits on the PR-head checkout pass the check, and the carried-line read in Phase 3 step 0 then reads the edited file, which can still report a real finding as fixed.

**File:** `plugins/vibe-check/scripts/prhead.py:67-75` (compares `HEAD^{commit}` only); `plugins/vibe-check/phases/review/30-collect-score.md:32,53` (step 0's read)

**Issue:** The check proves the checkout's HEAD commit equals the PR head commit. It says nothing about the working tree. I checked this directly: with a staged change on top of the PR head, the helper prints `PR_HEAD_CHECK=match` and exits 0.

PR mode's reviewers read `gh pr diff`, which is the pushed code. Step 0 builds each carried finding's `canonical_line_content` / `canonical_window` from "the HEAD read … IN THE SAME HEAD read (do NOT add a second read tool)". In practice that is the model's file Read, which returns the working tree. Only `headblob.py` reads blobs and nulls paths that are not clean, and step 0's line content does not go through it.

**Concrete scenario:** the PR author has `gh pr checkout 1`, edits `notes.py` line 13 locally without committing (trying a fix), and runs `/review 1` for pass 2. The check passes. The reviewers see the unchanged pushed diff and do not re-report the finding, which is the same condition as the original PR-CARRY case. Step 0 then reads the locally edited line, `score.py` returns `fixed-since-last`, and the finding leaves the open list even though the pull request still contains the defect. This is the same silent finding loss PR-CARRY reproduced, just reached through the working tree instead of through a different commit.

The owner's PR-CARRY-SCOPE wording ("requiring the PR-head commit") scoped the check to the commit. So this needs a ruling: treat it as in scope for this candidate, or record it next to the backlogged "read directly from the PR head" item.

**Fix (smallest, same fail-closed posture):**
- In PR mode, also require a clean tree for tracked files before passing. One way: `git status --porcelain --untracked-files=no` must print nothing (argv list, timeout), and otherwise halt with "commit or stash your local changes, then run the same review command again; saved progress is unchanged".
- Add a test: on the PR head with a modified tracked file, the fence halts and prints no `REVIEWED_SNAPSHOT=`.
- Alternatively, have step 0 read the carried lines from `git show <PR_HEAD>:<file>` (the backlogged improvement).

## Info

### IN-01: When the checkout is ahead of the PR head (local commits not pushed yet), the stop message gives advice that does not help.

**File:** `plugins/vibe-check/scripts/prhead.py:56-62` (`_way_forward`)

**Issue:** An author with local commits on the PR branch that are not pushed yet runs `/review 13` and gets: check out the head commit, for example `gh pr checkout "13"`, "(if that branch is already checked out, pull it first)". I am relying on gh's documented behaviour here, which I did not run: `gh pr checkout` updates an existing local branch with a fast-forward-only merge, and so does a pull. Both are no-ops when the local branch is ahead, so the rerun halts again with the same message. The way forward that works, pushing the commits, is never mentioned. The stop itself is correct (fail closed); only the guidance is wrong for this case.

**Fix:** Add one clause: "if this checkout has commits the pull request does not have yet, push them first (or check out the pull request's head commit)". Optionally, detect the case with `git merge-base --is-ancestor <pr_head> HEAD` and print only that line.

### IN-02: 00-scope.md still says `PR_TARGET` is used only by Phase 0.5 and Phase 4.5, but the PR-head fence now uses it too.

**File:** `plugins/vibe-check/phases/review/00-scope.md:60`

**Issue:** "that literal is the review target for saved progress, used only by Phase 0.5's owner check and Phase 4.5's owner record, never in a `gh` command" is now false: the fence at line 73 passes `--target "<pr-target>"`. If a model reads this as "do not substitute `PR_TARGET` here" and leaves `<pr-target>` as typed, `valid_pr_target` refuses it (exit 2). That is a wrong stop on a correct checkout, not a fail-open.

**Fix:** "… used only by Phase 0.5's owner check, Phase 4.5's owner record and the PR-head check below (where it only names the pull request in a stop message), never in a `gh` command."

### IN-03: The rewritten PR-route tests say a collect-time gh failure still "records nothing and re-asks, as before", but their collect half runs with no snapshot, so it cannot test that.

**File:** `plugins/vibe-check/scripts/test_worktree_snap.py:1173-1200`

**Issue:** `test_gh_failure_records_nothing_and_reasks` and `test_crafted_pr_head_never_reaches_git` now call `collect(..., skip_take=True)`. With no snapshot, `--before ''`, so `worktree_snap.collect` returns empty values whatever gh prints (`before is None` → "no snapshot taken for this pass"). The assertions `(tree, nearby) == ("", "")` therefore hold whether or not gh failed. The fail-open mutant in the Summary survives.

This was equally true before this diff, because Phase 0's take also failed with gh down, so no coverage was lost. But the new comments ("a gh failure at collect time records nothing and re-asks, as before"; "Collect-time re-read (gh changed after a passing Phase 0)") describe a scenario the tests do not build.

**Fix:** Run a passing Phase 0 (take with the real head), then make the fake gh fail or print garbage before collect, and assert `REVIEWED_TREE=` is empty. Or correct the comments to say these lines only check that the Phase 0 stop happens and that nothing at collect evaluates gh output.

## Set aside (needs ruling)

### SA-01: A pull request from an unrelated repository (a web address that is neither this repository's nor a fork relationship) can now be reviewed only after checking out its commit into this repository.

**Where:** `plugins/vibe-check/phases/review/00-scope.md:73`; README.md line 43 ("A web address for a pull request in a different repository is a separate review")

**Why excluded:** This follows from the PR-CARRY-SCOPE ruling (the check runs on every PR pass), not from a defect in the diff.

**Effect if left as is:** Before 2.16, `/review https://github.com/other/repo/pull/5` from any checkout reviewed that PR's diff. Now it always halts unless the user runs `gh pr checkout <address>` in the current repository. That fetches the other repository's commits into this one and switches the checkout to them. The README still presents cross-repository addresses as a supported separate review, and only the new line 44 mentions the checkout requirement.

**Needs:** a ruling from the owner: accept as is (optionally adding one README sentence that cross-repository reviews need that checkout), or defer.

### SA-02: Between Phase 0's check and Phase 0.5's `gitsnap.py take`, nothing re-confirms HEAD.

**Where:** `phases/review/00-scope.md:73` → `phases/review/05-state.md:193`

**Why excluded:** It needs the user to switch commits in another terminal during the few seconds between Phase 0 and Phase 0.5. The PR route's `worktree_snap` snapshot records only the PR head, not local HEAD. From `gitsnap take` onward, Phase 3's compare halts on any HEAD move.

**Effect if left as is:** If HEAD is moved in that window, carried lines are read from a commit that was never checked, which is the PR-CARRY hazard.

**Needs:** a ruling: accept (the window is small and needs user action), or re-run `prhead.py` next to `gitsnap take`.

---

_Reviewed: 2026-12-07T17:48:16Z_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: deep_

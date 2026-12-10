---
phase: 68-unambiguous-phase-and-scope-binding
fixed_at: 2026-11-29T00:00:00Z
review_path: .planning/phases/68-unambiguous-phase-and-scope-binding/68-REVIEW.md
iteration: 1
findings_in_scope: 14
fixed: 6
skipped: 8
rejected: 0
status: partial
---

# Phase 68: Code Review Fix Report

**Fixed at:** 2026-11-29
**Source review:** .planning/phases/68-unambiguous-phase-and-scope-binding/68-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 14 (4 warnings, 7 info, 3 set aside), selected by the orchestrator
- Fixed: 6 (WR-01, WR-02, WR-03, WR-04, IN-03, IN-07)
- Skipped: 8 (IN-01, IN-02, IN-04, IN-05, IN-06, SA-01 carried to backlog; SA-02, SA-03 accepted as known limits)
- Rejected: 0

All commits are on `feat/v2.16-phase-68`, made in an isolated worktree and fast-forwarded. Nothing was pushed or tagged. The fix commits do not touch `statepath.py`, `state_shape.py`, `guard.py` or `score.py` (`git diff --quiet bfcdac95 HEAD` exit 0). The stdlib gate prints `37 shipped .py files; third-party imports: none`.

## Fixed Issues

### WR-01: Fix-loop re-entries had no defined way into the normalizer

**Files modified:** `plugins/vibe-check/phases/review/00-scope.md`, `plugins/vibe-check/phases/review/06-config.md`, `plugins/vibe-check/scripts/test_scope_bind_prose.py`
**Commit:** fb9e5664
**Applied fix:** Both typed-argument fences now say what fills the `<typed arguments>` line: the current `$ARGUMENTS`. On a fresh invocation that is the user's typed arguments. On a re-entry the orchestrator makes itself, it is exactly the value that re-entry sets: `${original_args} --finalize` for Close out, `${original_args} --close-out-after-rerun` for a Rerun carrying close out, or `${original_args}` for a plain Rerun. The wording matches `50-fix-loop.md:221,225`. It also covers the spines' no-findings close-out (`commands/review.md:138`, `deep-review.md:178`), which uses the same `${original_args} --finalize`.
**Tests:** `TypedArgumentsReentry` was written first and failed (RED) before the prose change. Its lock requires, at each site, one sentence holding "fresh invocation", "re-entry" and both values, and it checks that `50-fix-loop.md` still sets both values. A behavior row shows that the re-entry value turns on `FINALIZE_MODE` / `CLOSE_OUT_AFTER_RERUN` under bash and zsh, while the original text alone does not. Mutants: sentence removed (each site), one value dropped (each site, each value), fix-loop value changed. Each mutant trips.
**Phase 71:** added to the 68-REPLAY.md pending live list (item 8).

### WR-02: README said `feat/a` and `feat-a` keep separate saved progress

**Files modified:** `README.md`, `plugins/vibe-check/scripts/test_scope_bind_prose.py`
**Commit:** 0aac5d32
**Applied fix:** The README now says the two branches are no longer mixed up, but still share one saved-progress file. Reviewing one archives the other's progress (`.superseded-<date>`) and starts at pass 1. This matches D-05/D-07. `readme_problems` now rejects "keep separate saved progress" and requires "still share one saved-progress file". The lock failed (RED) on the old README. Mutant: restoring the old sentence trips both checks.

### WR-03: Whole-tree `--all` and `--all whole-tree` shared one state file

**Files modified:** `plugins/vibe-check/phases/review/05-state-all.md`, `README.md`, `plugins/vibe-check/scripts/test_scope_bind_prose.py`, `plugins/vibe-check/scripts/test_cross_call_vars.py`
**Commit:** 6be19943
**Applied fix (owner ruling 2026-11-29: fix the key now):**
- The `05-state-all.md` key fence binds `SCOPE_TOKEN="<narrow>"` and replaces an empty value with `:whole-tree`. It passes that token to `statepath.py`. The narrow allowlist `^[A-Za-z0-9._*/-]+$` (00-scope-all.md stage (ii)) refuses `:`, so no narrow can equal the token.
- **Where the token lives.** `statepath.py` is not byte-pinned by a test. Its whole-tree hash is pinned by three `test_statepath.py` tests, and its `resolve()` is documented as the shipped rule. So I changed the token at the caller, and `statepath.py` is untouched. `statepath.py` still maps an empty narrow to `whole-tree`; the fence just no longer passes an empty narrow. The tradeoff is that the key rule now sits in two places: `statepath.py` does the hashing, and the fence chooses the whole-tree token. The owner-check value for the whole tree is still `""`.
- **2.15.0 files.** A 2.15.0 whole-tree file stays at the old key. The whole tree never resumes it, and it is never deleted. Only `/review --all whole-tree` reaches it: that review archives it with the earlier-version notice, and that Close out refuses it with `REFUSE_LEGACY`. The whole tree's own Close out finds no file at its new key.
- README: the narrow bullet now says "even a folder named `whole-tree`". The upgrade note says 2.15.0 `--all` progress is not picked up, `--finalize` answers that there is nothing to close, re-running starts at pass 1, and the old file is kept.

**Tests:**
- RED first. `WholeTreeKey` has four tests: different keys through the live fence, plus a check that the guard refuses `:whole-tree` as a typed narrow; each scope keeps and closes out its own file; a 2.15.0 whole-tree file at the old key, computed by the literal d5acc19 fence, goes through a whole-tree review and Close out (`TARGET=new`, old file untouched), then a `--all whole-tree` Close out (refused, untouched) and review (archived, bytes kept, notice); and a mutant that removes the token line brings the collision back.
- 78-case differential. `"all whole tree"` moved from MUST NOT DIFFER to LISTED. The check confirms that 2.15.0 used the `whole-tree` token key, which equals the narrow-`whole-tree` key now, and that the candidate uses the `:whole-tree` key. New mutant: removing the token line gives exactly 12 "listed difference absent".
- README lock: two phrases, with mutants.

**Existing-test needle changes (no assertion loosened):**
- `test_cross_call_vars.py` `all_state_path`: narrow `""` became `":whole-tree"`, the token the fence passes. Without it, the two `test_c1_all_mode_*` tests planted state at the old key.
- `test_scope_bind_prose.py`: new helper `candidate_all_key`. Candidate-side `all_key(statepath, narrow)` calls in `test_all_narrow_candidate_three_distinct_keys`, `..._selection_is_narrowed`, `..._reentry_uses_the_latest_literal` and `AllNarrowCloseOut::test_all_narrow_close_out_binds_its_own_state` now use it.
- `test_all_narrow_whole_tree_key_unchanged_from_2_15_0` became `test_all_narrow_whole_tree_key_differs_from_2_15_0_as_listed`, now an intended difference with exact keys pinned.
- `OnlyIntendedStateBinding` `len(LISTED_STATE)`: 1 became 2.

**68-REPLAY.md (on disk, not committed):**
- Section 3.2: grid and mutants.
- Section 6: new item 7a; items 7, 8, 10 and 11 amended.
- The gate note's false sentence ("A mismatch at an `--all` key arises only when a state file is copied there by hand") is quoted as false and replaced by the three real sources of a mismatch.

### WR-04: A phase folder ending in a line break bypassed the path guard

**Files modified:** `plugins/vibe-check/scripts/scope_bind.py`, `plugins/vibe-check/phases/review/00-scope.md`, `plugins/vibe-check/scripts/test_scope_bind.py`, `plugins/vibe-check/scripts/test_scope_bind_prose.py`, `plugins/vibe-check/scripts/test_pasted_name_guard.py`
**Commit:** 9f45e615
**Applied fix:** New `_resolved(candidate)` covers both the exact single match and the prefix single match. It returns `HALT_UNPRINTABLE_PATH` (new, fixed, never echoes the name) when `_unprintable()` flags the path. I checked the whole path rather than only the name, so that an unprintable milestone folder such as `v$1-phases` is refused on an exact match too. The 00-scope.md stop list gained one bullet. The docstring now lists the new halt.
**Tests:**
- RED first. `test_scope_bind.py::PhaseUnprintable` has new rows: every unprintable character, a trailing LF, a trailing CR and a tab by prefix; three unprintable milestone folders by exact match; a message-shape check; and a printable-names-still-resolve check.
- Helper mutant `MUTANT_UNPRINTABLE_PATH` with scenario `scenario_unprintable_match_refused`, added to SCENARIOS.
- Through the real fence: `LookupFence::test_trailing_line_break_folder_refused_through_the_fence` (folder `01-x\n`, bash and zsh). Fence mutant `LookupFenceMutants::test_mutant_unprintable_match_returned_trips`: with the helper refusal removed, the fence prints `PHASE_DIR=.planning/phases/01-x`, rc 0, a folder that does not exist. That is the reviewer's reproduction.

**Existing-test changes:**
- `test_scope_bind.py::test_phase_unprintable_unique_match_printed_raw` pinned the old raw print. It is now `test_phase_unprintable_unique_match_refused`, which pins the new refusal (a stricter behavior).
- `test_pasted_name_guard.py`. The helper now refuses these folders before the fence's own guard runs. So the PHASE_DIR-site guard tests (`TestPhaseDirGuard::test_without_the_guard_the_cases_fail` and the `TestEachCharacterAtEachSite` PHASE_DIR site) run under a stand-in `VC_ROOT` whose helper has only the WR-04 refusal removed, through the new `vc_root_without_match_refusal`. Each mutant still removes the fence's own guard, the last remaining layer. Without this change those 12 subtests would fail, because the guard they test can no longer be reached with the real helper. The fence guard stays as a second layer.
- Added `TestPhaseDirGuard::test_bad_names_are_refused_by_the_guard_alone`. `test_bad_names_are_refused_and_nothing_runs` still runs the real helper and passes on the new "Review halted" message.

### IN-03: README said GSD reviews "resume as before" unconditionally

**Files modified:** `README.md`, `plugins/vibe-check/scripts/test_scope_bind_prose.py`
**Commit:** 8d2d14d7
**Applied fix:** The upgrade note now says a 2.15.0 GSD review resumes when its phase name matches exactly one phase folder and does not begin with the repository folder's name followed by `-` (with an example). A name that begins that way is archived like the other reviews. The README lock requires both conditions and rejects the old unconditional clause. The lock failed (RED) on the old README. Mutants: each condition dropped, and the unconditional clause restored.

### IN-07: Stale "`find` output" comment

**Files modified:** `plugins/vibe-check/phases/review/00-scope.md`
**Commit:** 9ee54fc8
**Applied fix:** The comment now reads "(`scope_bind.py phase` prints `.planning/...`)". This is a comment only, with no new lock.

## Skipped Issues

### IN-01: Default owner value read from git separately in each fence
**File:** `plugins/vibe-check/phases/review/05-state.md:54`
**Reason:** Owner ruling: carried to backlog by the orchestrator.
**Original issue:** The key fence, the owner check and the Phase 4.5 stamp each run `git branch --show-current`. A branch switch mid-review stamps a different branch.

### IN-02: `xargs basename` breaks on a repo folder holding a quote
**File:** `plugins/vibe-check/phases/review/05-state.md:55`
**Reason:** Owner ruling: carried to backlog by the orchestrator.
**Original issue:** `--repo` comes out empty for `bob's-repo`, so a 2.15 GSD state is archived instead of adopted.

### IN-04: Refusal-list mask misses C1 and format characters
**File:** `plugins/vibe-check/scripts/scope_bind.py:259-263`
**Reason:** Owner ruling: carried to backlog by the orchestrator. Note for the backlog item: since WR-04, `_unprintable()` also decides which unique match is refused. Widening it to C1 and `Cf` characters would also refuse folders holding those characters (intended, but worth noting).
**Original issue:** U+0080..U+009F, bidi overrides and zero-width characters are not masked.

### IN-05: Detached-HEAD Close out refusal says "Check out that commit"
**File:** `plugins/vibe-check/scripts/scope_bind.py:514-515`
**Reason:** Owner ruling: carried to backlog by the orchestrator.
**Original issue:** No commit was recorded, so the advice points at nothing.

### IN-06: Another repository's PR address always suggested with `https://`
**File:** `plugins/vibe-check/scripts/scope_bind.py:503-505`
**Reason:** Owner ruling: carried to backlog by the orchestrator.
**Original issue:** For an `http://` GitHub Enterprise address, the suggested command names a different URL.

### SA-01: A digits-only argument routes to PR mode
**File:** `plugins/vibe-check/phases/review/00-scope.md:58,103`
**Reason:** Owner ruling: carried to backlog (Phase 71 live check; already 68-REPLAY.md section 7 item 6).
**Original issue:** `/review 12` in a GSD project reviews PR #12, not phase `12-…`.

### SA-02: Adopting a 2.15 GSD state after a duplicate-name rename
**File:** `plugins/vibe-check/scripts/scope_bind.py:576-580`
**Reason:** Owner ruling: accepted as a known limit. Recorded in plain English in 68-REPLAY.md section 8, residual 3.
**Original issue:** After renaming one of two same-named folders, the remaining one may adopt the renamed one's 2.15.0 progress.

### SA-03: `$SCOPE_ARGS` is never printed
**File:** `plugins/vibe-check/phases/review/00-scope.md:26-35,60,85,109`
**Reason:** Owner ruling: accepted as a known limit. Recorded in plain English in 68-REPLAY.md section 8, residual 4.
**Original issue:** The model removes the flags itself before it fills the range, PR and phase lines. A leftover flag gives a confusing refusal, and range identity depends on the model removing them the same way each run.

## Verification

- Every fix that changed behavior had its tests written first and failing (RED) before the change. Each new lock has a mutant that trips it, and each mutant test first checks that the live text passes.
- Targeted runs after each fix: every test module that reads the edited prose or helper passed. These include `test_scope_bind_prose.py` (all), `test_scope_bind.py`, `test_pasted_name_guard.py`, `test_cross_call_vars.py`, `test_scope_args.py`, `test_statepath.py`, `test_review_archive.py`, `test_footprint.py`, `.github/scripts/test_stdlib_only.py`, and the README readers.
- **Full suite, main checkout, at 9ee54fc8:** `pytest -q -p no:cacheprovider -rs -rf plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` gave **5317 passed, 3 skipped, 2 warnings, 8625 subtests passed in 886.14 s, exit 0**. That is 21 more than the 5296 recorded on dd4428f7, all from the new tests. The skip count equals the known 3; the `-rf` flag replaced `-rs`, so the skip reasons were not printed in this run. The 2 warnings are the existing finalize parity-grid summaries.
- **Earlier run in the linked worktree at 9ee54fc8:** 5315 passed, 5 failed, 4 skipped. The skip reasons were the 3 known macOS non-UTF-8 folder skips, plus `test_replay.py:281` ("a linked worktree has none to recover from"). Only the summary tail was kept, so the 5 failed tests are not named. The main-checkout run of the same commit passed with no failures, so I treat them as dependent on the worktree environment (local gitignored data that a linked worktree lacks), not as defects. I did not prove this test by test.

---

_Fixed: 2026-11-29_
_Fixer: Claude (bm-code-fixer)_
_Iteration: 1_

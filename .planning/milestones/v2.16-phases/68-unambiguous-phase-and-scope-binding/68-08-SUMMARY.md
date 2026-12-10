---
phase: 68-unambiguous-phase-and-scope-binding
plan: 08
subsystem: review-state
tags: [target-identity, saved-progress, close-out, prose-fence, 999.45, BIND-03]
requires: ["68-05", "68-06", "68-07"]
provides:
  - "Phase 0.5 owner check (05-state.md after the forward migration, before step 1; 05-state-all.md after the --all key fence), on review and --finalize runs"
  - "Phase 4.5 owner stamp (45-persist.md, after the state write, before the scope_trust record fence, every route)"
  - "Close out stops before 90-finalize.md on an owner stop (both spines + 90-finalize.md)"
  - "test harness: Journey (live key / migrate / check / persist / stamp fences), check_order_problems, repo_derivation_problems, persist_prose_problems, spine_stop_problems"
affects: [68-09, 68-10]
tech-stack:
  added: []
  patterns:
    - "owner value is a fixed word or printed literal; default reads the exact branch from git inside the fence"
    - "mutant scenarios run a non-strict Journey: a fence the prose lacks is not run, as a model following that prose would not run it"
key-files:
  created: []
  modified:
    - plugins/vibe-check/phases/review/05-state.md
    - plugins/vibe-check/phases/review/05-state-all.md
    - plugins/vibe-check/phases/review/45-persist.md
    - plugins/vibe-check/phases/shared/90-finalize.md
    - plugins/vibe-check/commands/review.md
    - plugins/vibe-check/commands/deep-review.md
    - plugins/vibe-check/scripts/test_scope_bind_prose.py
decisions:
  - "The GSD owner value is described as 'the same phase id substituted for ${PHASE_ID} in the key fence above', not 'the literal printed after `PHASE_ID=`', so the existing cross-file lock on 05-state.md's PHASE_ID sentence keeps tripping when that sentence is removed"
  - "The spine sentence is placed after the whole Phase 0.5/0.6 sentence, not inside it"
metrics:
  duration: "~31 min (incl. 12 min full suite)"
  completed: 2026-11-30
  tasks: 3
  files: 7
---

# Phase 68 Plan 08: Saved-progress owner wired into the review flow Summary

Phase 0.5 now runs `scope_bind.py target-check` on every route, on review and Close out runs alike. It runs after the forward migration and before the state is parsed. Phase 4.5 runs `scope_bind.py target-stamp` after every state write. Both command spines and 90-finalize.md stop a Close out before Finalize when the owner check stops the run. So `feat/a` vs `feat-a`, PR 12 vs PR 13, default vs range and repo-branch vs GSD-phase each have a different owner of the one shared state file. On a review the other owner's progress is archived as `.superseded-<date>` and the run starts at pass 1. On Close out the run is refused, nothing is touched, and both commands are named. A PR number and the same repository's web address are one owner.

## Commits

| Task | Commit | Subject |
|------|--------|---------|
| 1 (RED) | fa9b6163 | test(68-08): shared saved progress on 2.15.0 reproduced; owner journeys RED |
| 2 | 2d558d93 | feat(68-08): Phase 0.5 checks who owns the saved progress before reading it |
| 3 | 2d969960 | feat(68-08): Phase 4.5 records the owner; Close out stops before Finalize when the owner differs |

## Journey table (old vs candidate)

| Shape | 2.15.0 (d5acc19, literal fences/helper) | Candidate |
|-------|------------------------------------------|-----------|
| `feat/a` then `feat-a` | one STATE_FILE `repo-feat-a.json` | review: set-aside, feat/a bytes in `.superseded-`, pass 1, owner {default, feat-a}; Close out: refused, D-08 sentence, state untouched, no report |
| same branch twice | (one key) | TARGET=match, bytes unchanged |
| default / PR 12 / PR 13 / range on one branch | one "other modes" fence, no placeholder, one key | PR 12→13 archived; Close out of 13 refused naming `/review 12 --finalize` and `/review 13`; default→range and PR→range archived / refused |
| PR `13` vs `https://github.com/owner/repo/pull/13[/files]`, `owner/Repo` | (one key) | TARGET=match both orders; Close out across forms TARGET=match, rc 0 |
| other repo `https://github.com/other/repo/pull/13` | (one key) | archived; Close out refused naming `/review 13 --finalize` and `/review https://github.com/other/repo/pull/13` |
| address in a repo with no `origin` | (one key) | never matches number 13: archived / refused |
| repo `02` on `code-review` vs phase `02-code-review` | same STATE_FILE | stamped default file archived on GSD review; unstamped (legacy) file not adopted (archived, earlier-version notice); Close out refused (owner or legacy wording) |
| previous-format file at the old location | (migrated and resumed) | migrated, THEN checked: archived, never resumed |
| Close out from another review's state | d5acc19 finalize_inputs.py: rc 0, `action: write`, `next: write-review-md`, same answer as the owner's own context | refused before 90-finalize.md |
| `--all src/web` | (n/a) | stamped and resumed; another scope's file at its key archived; Close out refused |

## Mutant table

| Mutant test | Mutation | Observed break |
|-------------|----------|----------------|
| test_mutant_target_check_fence_removed_trips | 05-state.md check fence removed | collision review: "not archived" |
| test_mutant_finalize_word_hardwired_trips | 05-state.md `"<finalize-mode>"` → `"0"` | Close out: "state was moved" |
| test_mutant_target_check_fence_removed_all_mode_trips | 05-state-all.md check fence removed | `--all src/web` vs src/api owner: "not archived" |
| test_mutant_finalize_word_hardwired_all_mode_trips | 05-state-all.md word hardwired | "state was moved" |
| test_mutant_target_check_before_migration_trips (T-68-34) | owner section moved above the migrate fence | check_order_problems: "owner check runs before the forward migration" (live text: []) |
| test_mutant_pr_owner_value_from_pr_ref_trips | owner value from PR_REF | 2 problems: the helper refuses the address as a pr value; address-first then number gives set-aside |
| test_mutant_owner_check_repo_derivation_changed_trips | 05-state.md `--repo` swapped to the --all form | one 05-state.md problem |
| test_mutant_stamp_fence_removed_trips | 45-persist.md stamp fence removed | same-branch rerun not resumed (legacy set-aside) |
| test_mutant_persist_single_writer_phrase_removed_trips | single-writer phrase removed | phrase problem only |
| test_mutant_stamp_after_record_order_trips | stamp section moved after the record fence | order problem only |
| test_mutant_spine_owner_stop_sentence_removed_trips | sentence removed per spine (subTest) | that spine reported |

Every mutant first asserts the live text passes the same check.

## Needle and pin changes in existing tests

None. No size pin in test_footprint.py and no spine-parity lock failed. No existing test was edited.

## Verification run

- Task 1: repro selection gave 4 passed. The candidate selection exited 1 with 22 failures: 21 were "0 Bash fences hold 'scope_bind.py\" target-check'" and 1 was the vacuous order lock. All were AssertionError, with no import, name or syntax errors. The skip-marker count is 0, and no phases/ or commands/ file was in that commit.
- Task 2: the verify selection gave 32 passed and 27 subtests. The neighbour modules (cross_call_vars, pasted_name_guard, scope_trust_prose, diff_ranges, scope_args, footprint) gave 340 passed. The other readers of 05-state.md gave 1608 passed and 1 skipped (the known non-UTF-8 skip). The grep counts are check fence 1 in each file; the order is migrate line 36 < check line 55 < step 1 line 72; `--finalize "<finalize-mode>"` 1; `--repo "$(git rev-parse --show-toplevel | xargs basename)"` 1 (with grep -F; BSD grep's BRE reads `$` as an anchor); `PR_TARGET=` 1. `-k mutant_target_check_before_migration` selected 1 test and `-k all_mode_trips` selected 2. `only_intended` passed. scope_bind.py and review_archive.py are unchanged.
- Task 3: the verify gave 464 passed and 1366 subtests; closeout_fresh `only_intended` gave 3 passed. `-k "branch_collision or target_kinds"` gave 21 passed (the bar is 16). `-k mutant` gave 43 passed, and the four named mutants selected 4. The stamp line comes before the record line (73 < 81), and the `do not read \`90-finalize.md\`` sentence counts 1 in each spine. The d5acc19 diff of 45-persist.md removes no record line (count 0). The other modules that lock 45-persist.md and the spines gave 1819 passed.
- Full suite on 2d969960 (`pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`): 5268 passed, 3 skipped (the known non-UTF-8 folder skips), 8464 subtests, in 731 s, exit 0. No new skip.

## Deviations from Plan

**1. [Rule 3 - Blocking] GSD owner-value wording**
- **Found during:** Task 2
- **Issue:** The plan wording "the literal printed after `PHASE_ID=`" put a second `PHASE_ID=` mention in 05-state.md. With it, `test_cross_call_vars.TestCrossFile.test_mutant_phase_id_sentence_removed_trips` could no longer trip: removing its sentence left the other mention in place.
- **Fix:** The prose now reads "the same phase id substituted for `${PHASE_ID}` in the key fence above (the full resolved folder name)". The meaning is the same and the existing lock was not touched.
- **Cost if wrong:** One sentence of prose, if a reader finds the reference less direct.
- **Commit:** 2d558d93

**2. [Rule 2 - Correctness] Extra coverage**
- I added `test_target_kinds_all_scope_resumes_and_other_scope_is_archived`, which covers the `--all` stamp, resume and archive, and `test_stamp_refuses_a_different_owner`, which runs the stamp fence against another owner. The GSD journeys also cover an unstamped (legacy) file next to the stamped one.
- **Cost if wrong:** None. These only add tests.

**3. Placement details**
- 05-state.md's owner-check section says `--all` runs its own check in 05-state-all.md.
- The spine sentence follows the full "Run Phase 0, then Phase 0.5 … then the unconditional Phase 0.6." sentence rather than splitting it. The text is identical in both spines.
- **Cost if wrong:** Prose placement only.

## Requirement status

BIND-03 is not marked complete; 68-09 and 68-10 still carry it.

## Threat Flags

None beyond the register (T-68-32..36b each covered above). Nothing was run live; live behavior is carried to Phase 71.

## Self-Check: PASSED

All 7 modified files exist. Commits fa9b6163, 2d558d93 and 2d969960 are in history.

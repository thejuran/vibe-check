---
phase: 68-unambiguous-phase-and-scope-binding
plan: 09
subsystem: review-state
tags: [journeys, close-out, legacy-state, differential, refusal-clearable, 999.45, BIND-03]
requires: ["68-05", "68-07", "68-08"]
provides:
  - "RangeIdentity, AllNarrowCloseOut, LegacyState journeys (resume + Close out through the live fences)"
  - "RefusalClears: every Close out refusal replayed through the commands it names"
  - "OnlyIntendedStateBinding: two-sided state-key differential against the literal d5acc19 fences, with two mutants"
  - "test harness: QuietJourney, replay(), parse_step(), named_command_problems(), finalize_entry(), state_binding_differences()"
affects: [68-10]
tech-stack:
  added: []
  patterns:
    - "a named command is replayed by routing its scope text through the live Phase 0 fence that owns it (PR check, range check, phase lookup, narrow guard), never by passing the expected value directly"
key-files:
  created: []
  modified:
    - plugins/vibe-check/scripts/test_scope_bind_prose.py
decisions:
  - "For an --all owner, the owner step is proven to close out the owner's own saved progress at its own key; the copy at this scope's key is cleared only by start-this (the key is a function of the narrow, so no other way exists)"
metrics:
  duration: "~45 min (incl. full suite)"
  completed: 2026-11-29
  tasks: 2
  files: 1
---

# Phase 68 Plan 09: BIND-03 evidence through resume and Close out Summary

This plan adds tests only, all in `test_scope_bind_prose.py` (+952 lines, now 4380). Each journey runs the real working-tree fences in fresh shells. The tests cover range identity, narrowed `--all`, saved progress from before owners were recorded, the proof that every Close out refusal can be cleared, and the check that state keys did not change from 2.15.0. Every journey passed when first written. No product defect turned up, so there is no `fix(68-09)` commit, and `scope_bind.py` and `phases/` are unchanged.

## Commits

| Task | Commit | Subject |
|------|--------|---------|
| 1 | 5be02049 | test(68-09): range-identity, narrowed --all and legacy saved-progress journeys |
| 2 | eb80612c | test(68-09): every Close out refusal clears by its named commands; state keys unchanged from 2.15.0 |

## SC 3 outcome table

| Shape | Reproduced on 2.15.0 (test) | Repaired outcome (test) |
|-------|-----------------------------|-------------------------|
| Narrowed `--all` in a fresh shell | `ReproAllNarrow.test_repro_all_narrow_old_fresh_shell_one_key` (68-07): all scopes get one key | `AllNarrowCloseOut.test_all_narrow_close_out_binds_its_own_state`: after `src/api`, `src/web` and whole-tree runs, each Close out binds its own file with `TARGET=match`, the file's owner is that scope, and its timestamp marker matches; `..._rerun_same_scope_matches_and_appends`; `..._legacy_whole_tree_file_is_archived` (narrowed runs never touch it; whole tree: refused on Close out, archived on review) |
| `feat/a` vs `feat-a` / PR / range / GSD sharing one file | `ReproSharedState.*` (68-08) | 68-08 journeys plus `RefusalClears` (below) |
| Range identity (D-06) | (n/a: 2.15.0 recorded no owner) | `RangeIdentity`: the same text resumes after both ends moved, and the resumed `git diff "<range>"` holds the new feat line; `..` vs `...` (both orders) and 3 other endpoint pairs are archived on review and refused on Close out; a lock and a mutant on "Steps 3-5 apply to default and GSD modes only" |
| Saved progress with no owner (D-09) | (2.15.0 wrote no owner) | `LegacyState`: a proven GSD file is adopted on review and Close out, then stamped, then `match`; the unproven id `repo-feat` in folder `repo` is refused or archived, with a control where the same id in folder `other` is adopted; default, PR and range files are archived with bytes kept and the earlier-version notice, or refused with the earlier-version wording and left untouched; a previous-format file is migrated (the `.migrated-format-53` archive has the original bytes) and then archived under `.superseded-`; planted `.archived-2026-01-01` and `.migrated-format-53` files stay byte-identical across 4 journeys |

## Refusal grid (D-08; Phase 66 D-16)

Owner step: `test_refusal_clears_owner_step`, with each row also run with `/deep-review`. The named step is parsed. A "Switch to branch X" step is a checkout, and the command is replayed through the live fences. The result has to be the owner's (kind, value), `TARGET=match`, and `finalize_inputs.py` returning rc 0 with `action: write`.

| Owner | This | Owner step replayed | Result |
|-------|------|--------------------|--------|
| branch feat/a | branch feat-a | checkout feat/a; `/review --finalize` | match on the same file |
| PR #12 | PR #13 | `/review 12 --finalize` | match on the same file |
| PR github.com/other/repo#12 | PR #12 | `/review https://github.com/other/repo/pull/12 --finalize` through the PR-check fence, which prints `PR_TARGET=github.com/other/repo#12` again | match on the same file |
| range main..feat/a | range main...feat/a | `/review main..feat/a --finalize` | match on the same file |
| phase repo-x | branch x | `/review repo-x --finalize` through the phase lookup | match on the same file |
| --all src/api | --all src/web | `/review --all src/api --finalize` through the narrow guard | match on the owner's own key; this scope's copy untouched (see the drift note) |
| --all (whole tree) | --all src | `/review --all --finalize` | same as the row above |

Start-this step: `test_refusal_clears_start_this_step` covers the 7 rows above, the 11 rows of the 68-05 grid (`tsb.MISMATCH_ROWS`), and 8 rows with no owner or an invalid one. The no-owner rows are legacy default, PR, range, `--all` and unproven GSD. The invalid-owner rows are a PR web address, an unknown kind and a non-object. Each case goes set-aside (bytes kept), then persist and stamp `written`, then a Close out with `TARGET=match`, and Finalize is reached. `test_refusal_names_commands_that_exist_in_the_message` checks every command each case replays against the refusal text, verbatim. Its mutant, `test_mutant_refusal_names_missing_command_trips`, proves that check reports a missing or unnamed command. `test_refusal_deep_review_command_word` runs all of this with `/deep-review`; no bare `/review` remains. `test_refusal_never_fires_across_pr_forms` takes an owner typed as `13` or as the address. Close out from `13`, the address, `/files` and a trailing `/` matches every time (8 subtests).

## State-binding differential (D-05, BIND-03)

`OnlyIntendedStateBinding` has 78 grid cases:
- default, PR and range: 3 repo folders (`r`, `02`, `my.repo`) × 4 branches (`main`, `feat/a`, `feat-a`, `release/1.2`)
- GSD: `02-code-review` and a 60-character id
- `--all`: narrows `""`, `src/api`, `src/*.py`

Each case runs the literal d5acc19 fence and the live fence in fresh processes. `MUST_NOT_DIFFER` covers default, PR, range, GSD and the whole-tree `--all` key. `LISTED` has exactly one kind: the narrowed `--all` key in a fresh shell. There 2.15.0 binds the whole-tree key and the candidate binds the narrow's own key, which the live `statepath.py` is used to confirm. The check runs in both directions. The exhaustive test confirms every case belongs to exactly one list and that neither list has an unused entry. Two mutants:
- Removing `| tr '/' '-'` gives 18 unlisted differences.
- Hardwiring `"<narrow>"` to `""` gives 24 "listed difference absent".

## Verification run

- Task 1 verify (`-k "range_identity or all_narrow or legacy"`): 28 passed, 43 subtests, 0 skipped. Selection counts: `range_identity` 5, `legacy` 7, `all_narrow` 17. Skip-marker grep: 0.
- Task 2 verify (prose + test_scope_bind.py): 282 passed, 987 subtests. `-k "refusal_clears or refusal_names or only_intended_state"` selected 8. `-k mutant` across both files: 77 passed. File length: 4380 lines.
- `test_closeout_fresh.py -k only_intended`: 3 passed (397 subtests).
- Full suite (`pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`): 5292 passed, 3 skipped (the known non-UTF-8 folder skips), 8581 subtests, 780 s, exit 0 (+24 over 68-08's 5268; no new skip)

## Deviations from Plan

**1. [Rule 3 - Blocking] Fixture branch names for the GSD owner row**
- **Found during:** Task 2
- **Issue:** git cannot hold both `feat` and `feat/a` in one repository, and the owner-step repo needs `feat/a`.
- **Fix:** The GSD owner row uses phase `repo-x` with branch `x`. The key is the same `format-53/repo-x.json` collision. The start-this repo uses branches `feat` and `feat-a`.
- **Cost if wrong:** None. This is fixture naming only.

**2. [Rule 2 - Correctness] Finalize entry on a state with no open finding**
- **Found during:** Task 2
- **Issue:** `Journey.persist` appends a real scored pass, but it drops the root `decisions`, so the finding is still open and `finalize_inputs.py` answers `outstanding-to-phase-5`.
- **Fix:** I added `QuietJourney`, whose persisted pass found nothing. On it the helper answers `write` / `write-review-md`, which is the "no open finding" case the plan names. `Journey` itself is unchanged.
- **Cost if wrong:** The Finalize assertion would be weaker than intended. It still checks rc 0, and it checks the action too.

**3. `--all` rerun pass number**
- I persist the second `--all` pass as pass 1 (`[1, 1]`), as 05-state-all.md (ii) prescribes (`$PASS_NUMBER = 1`). This does not use the Journey default of len+1.
- **Cost if wrong:** One assertion's expected list.

## Assumption Drift (advisory)

- **Found during:** Task 2, the `--all` rows of the owner step
- **Planned:** For every owner kind, the owner step ends in `TARGET=match` on the same file F (interfaces block, "Clears").
- **Actual:** For an `--all` owner this cannot happen. Since 68-07, the `--all` key is a hash of repo, branch and narrow, so `--all src/api` can never bind `--all src/web`'s file. The only way another scope's progress reaches F is a copy made by hand. The test models that copy. It proves the named owner command closes out the owner's own progress at the owner's own key, with `TARGET=match` and Finalize reached, and that F is untouched. It also proves the start-this command clears F.
- **Why:** This is a consequence of the D-05/68-07 key repair. The message is accurate: the named command does close out `--all src/api`. There is no refusal loop.
- **Cost if wrong:** Suppose some reachable path does put one `--all` scope's stamped progress at another scope's key. A user who follows the owner step would close out the owner and still be refused for this scope, and would then need the second named command. The refusal would still be clearable. This is a finding for 68-10's gate, not a defect fixed here.

## Requirement status

BIND-03 is not marked complete. 68-10, the phase gate, still carries it.

## Threat Flags

None. These are tests only. T-68-37..40 are covered as described above. Nothing was run live; live behavior is carried to Phase 71.

## Self-Check: PASSED

The modified file exists. Commits 5be02049 and eb80612c are in history.

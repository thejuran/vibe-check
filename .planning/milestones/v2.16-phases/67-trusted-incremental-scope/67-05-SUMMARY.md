---
phase: 67-trusted-incremental-scope
plan: 05
subsystem: review Phase 0.5 (resume base) / prose fences
tags: [scope-trust, bind-fence, owner-prompt, noninteractive, pr-range]
requires: [67-02 check/record/confirm saved, 67-03 wider/range-line/confirm wider, 67-04 persist record + bind() seam]
provides:
  - "05-state.md step 2 binds through scope_trust.py check (trusted -> bound; unconfirmed -> nothing bound)"
  - "unconfirmed section: wider fence, non-interactive stop, one owner question, confirm fence"
  - "PR / range paragraph: steps 3-5 default and GSD only"
  - "step-4 stop line from range-line --form stop"
  - "test_scope_trust_prose.py: fence-level 999.27 repro, two-sided differential vs d5acc19, prose locks with mutants"
affects: [67-06 (render range line reads SCOPE_BASIS / WIDER_LABEL as carried), 67-07 (replay record: intended-differences table below)]
tech-stack:
  added: []
  patterns: ["prose fence read from file, placeholders substituted, fresh bash -s", "lock returns problems + one mutant per lock", "two-sided differential with the allowed differences as data"]
key-files:
  created: []
  modified:
    - plugins/vibe-check/phases/review/05-state.md
    - plugins/vibe-check/phases/review/30-collect-score.md
    - plugins/vibe-check/scripts/test_scope_trust_prose.py
    - plugins/vibe-check/scripts/test_diff_ranges.py
    - plugins/vibe-check/scripts/test_cross_call_vars.py
    - plugins/vibe-check/scripts/test_pasted_name_guard.py
    - plugins/vibe-check/scripts/test_scope_args.py
decisions:
  - "The bind fence branches on the helper's exit code: 0 and 3 continue, any other code prints the unchanged 2.15.0 halt and exits 1"
  - "The unconfirmed section is a sub-bullet of step 2 (no new numbered step); the PR/range rule is an indented paragraph that closes step 2"
  - "Product prose carries no decision ids or backlog numbers (the leftover snapshot temp dir on Stop is described, not numbered)"
metrics:
  duration: "~25 min of work plus an 11 min full-suite run"
  completed: 2026-11-20
  tasks: 4
  files: 7
---

# Phase 67 Plan 05: Bind through the trust check, ask when unconfirmed Summary

Phase 0.5 now binds the pass >= 2 base only through `scope_trust.py check`. A saved commit this machine recorded is bound with no prompt. Anything else (a planted or committed state, a fresh clone, an edited head_sha, a review that started before the upgrade) binds nothing. Such a review either asks the owner once (wider start / use the saved commit anyway / stop), or, when non-interactive, stops before any reviewer starts. PR and range reviews no longer depend on saved state in steps 3-5. 999.27 is closed end to end through the real prose fences.

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (RED) | bb8e620b | test(67-05): bind through the trust check, prompt and PR/range rule (RED) |
| 2a | 1f14fe4d | feat(67-05): bind the resume base through the trust check |
| 2b | 83323cf8 | feat(67-05): ask when the saved starting point is unconfirmed; PR and range never narrowed |
| 3 | 6354421e | test(67-05): existing bind tests follow the trust check |

## What changed

- **05-state.md step 2, bind fence.** The `FINALIZE_MODE=1` arm and its `:` comment line are unchanged. The `elif carry_state.py last-head-sha` arm became `else`: it runs `scope_trust.py check --root "$(git rev-parse --show-toplevel)" --state "$STATE_FILE"`, then `case $?`: `0|3` continue, anything else echoes the 2.15.0 halt sentence byte for byte and `exit 1`. The fence prints nothing of its own besides that halt line.
- **Step-2 paragraph.** It keeps the four locked sentences. It now explains CR-01 first, then the private-copy comparison, and the two answers (`LAST_REVIEWED_SHA=` + `SCOPE_BASIS=trusted` = bound; `SAVED_SHA=` + `SCOPE_STATUS=` = unconfirmed, nothing bound). It notes that an edited head_sha is now unconfirmed and leads to the question, and that the printed `SCOPE_BASIS=` / `WIDER_LABEL=` are carried to Phase 4.
- **Unconfirmed sub-bullet** ("Saved starting point unconfirmed (default and GSD modes; never on a `FINALIZE_MODE=1` run)"):
  - the wider fence, with each placeholder defined and the empty-PHASE_START rule (never the current commit);
  - the non-interactive stop, evaluated before any `AskUserQuestion`;
  - the one question, with lead sentences by `SCOPE_STATUS`, facts from the wider fence, the three options in order, the saved option dropped when `SAVED_PRESENT=0`, and the `WIDER_LABEL=none` case ("No wider start exists: ...", offers only saved / stop);
  - "Any other outcome ... is treated as Stop: nothing is bound, no fence runs and no paid reviewer starts.";
  - the stop text, plus a note that the snapshot temp dir is a known leftover;
  - the confirm fence with its "could not be bound" halt and a paragraph on remembering and on carrying `SCOPE_BASIS=` as printed (never writing "widened" by hand).
- **PR / range paragraph**, which closes step 2 before "3. Narrow diff": "**Steps 3-5 apply to default and GSD modes only.** PR and range modes never use the saved commit ...".
- **Step 4** is still one line. It now says "Default and GSD modes only", runs the stop-line fence and prints the `STOP_LINE=` literal, and keeps the `FINALIZE_MODE=1` sentence. Directly under it are the `range-line ... --form stop` fence and one sentence on its placeholders and `--wider-label`.
- **30-collect-score.md:** one parenthetical changed to "(`scope_trust.py check` or `confirm`, which print only a validated commit id)".
- Numbered steps in 05-state.md: still 5 (same as a2f86b71).

## Tests (observed)

- RED (Task 1): `test_scope_trust_prose.py` -> 33 failed, 15 passed. `-k "persist_record or contract"` -> 12 passed. The second verify command (`-k "repro_999_27_candidate or only_intended or noninteractive_stop or pr_range_not_narrowed"`) failed, as the plan requires.
- Task 2a verify: `test_diff_ranges.py test_scope_trust.py` -> 226 passed, 1 skipped (the macOS non-UTF-8 folder skip from 67-02). `test_scope_trust_prose.py -k "only_intended or legit_resume or rerun_silent or persist_record or contract"` -> 16 passed. `test_diff_ranges.py -k "HeadSha or head_sha or incremental"` -> 17 passed. `-k head_sha_mutants_trip` -> 1 passed.
- Task 2b verify: `test_scope_trust_prose.py test_scope_trust.py test_diff_ranges.py` -> 269 passed, 1 skipped. `-k not_answered` -> 1 passed.
- Before the Task 3 fixes, the Task 3 module list (plus test_closeout_fresh.py) gave 30 failed / 670 passed. Every failure was one of three things: `fence_holding(STATE_REL, "last-head-sha")` no longer finding the fence (all TestStateFileGuard subtests in test_pasted_name_guard.py, and test_x3_state_file), the x3 / good-names expectations of a bare `LAST_REVIEWED_SHA=` line, or the step-4 literal message in test_scope_args.py. All three trace to the bind change. test_worktree_snap.py and test_closeout_fresh.py passed unchanged, because 67-04's `_Chain` already persists through the record fence.
- After the Task 3 fixes: `test_cross_call_vars.py test_pasted_name_guard.py test_scope_args.py` -> 129 passed, 518 subtests.
- **Full offline suite:** `pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` -> **4963 passed, 3 skipped, 7530 subtests, EXIT=0** (678 s). That is 4933 before plus 30 new tests, with the same 3 skips as 67-04 (no new skip).
- stdlib gate: `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` -> "36 shipped .py files; third-party imports: none", rc 0.
- Acceptance greps (05-state.md):
  - `carry_state.py" last-head-sha` 0; `scope_trust.py" check --root` 1; the halt remedy sentence 1;
  - "No new changes since pass" 1 (that line holds `STOP_LINE=`); "Steps 3-5 apply..." 1; upgrade wording 1; "No wider start exists" 2; not-answered sentence 1;
  - retired texts 0 / 0;
  - wider 1, confirm 1, `--form stop` 1.
- Other acceptance checks:
  - `"last-head-sha"` in test_cross_call_vars.py / test_pasted_name_guard.py: 0 / 0;
  - `HEAD_SHA_NEEDLES + (HEAD_SHA_PRINT,)`: 0;
  - 30-collect-score.md vs a2f86b71: 1 line changed;
  - carry_state / score / finalize_inputs / worktree_snap / closeout_fresh vs a2f86b71: no diff;
  - `git diff a2f86b71 -- test_diff_ranges.py`: no change inside test_injection_payload_halts_without_executing, test_other_non_sha_values_halt or test_missing_state_file_halts;
  - test_scope_trust_prose.py has 929 lines and 0 `skipTest` / `expectedFailure`.

## Mutation checks

| Guard | Mutant | Result |
|-------|--------|--------|
| differential (in-file) | helper copy collapsing every state refusal to the head_sha reason | `bind_differences` names all three raw cases (test passes) |
| differential | bind fence `0\|3)` -> `0\|2\|3)` (throwaway prose edit) | test_only_intended_differences_from_2_15_0 FAILED |
| no_wider fence test | confirm halt `exit 1` -> `exit 0` (throwaway) | test_no_wider_default_on_main FAILED |
| step_fence placeholder check | wider fence loses `<phase-start-sha>` (throwaway) | no_wider test FAILED |
| differential + finalize lock | Finalize arm also runs `scope_trust.py check` (throwaway) | only_intended + finalize_no_prompt_holds FAILED |
| noninteractive_stop_holds | "no one can be asked" removed | lock reports (in-file mutant) |
| pr_range_not_narrowed_holds | "Steps 3-5 apply..." removed | lock reports |
| prompt_holds | upgrade wording / each option label / "No wider start exists" / not-answered sentence removed; retired "no earlier branch point to widen to" inserted | lock reports (5 in-file mutant tests) |
| finalize_no_prompt_holds | exemption phrase removed; bare `:` arm line removed | lock reports (2 tests) |
| stop_line_holds | `STOP_LINE=` removed; `--form stop` fence removed | lock reports (2 tests) |
| head_sha_binding_holds (test_diff_ranges) | each HEAD_SHA_NEEDLE removed, hand-read reinserted, FINALIZE ref removed, bare halt | existing test_head_sha_mutants_trip passes on the new fence |

Each throwaway prose edit was restored from a backup, and `cmp` confirmed the file matched before the commit.

## Intended differences in existing tests (input for 67-07)

| File | Test | Old expectation | New expectation | Reason |
|------|------|-----------------|-----------------|--------|
| test_diff_ranges.py | `TestStateHeadShaFence::test_prints_the_validated_sha` -> renamed `test_unrecorded_head_is_unconfirmed` | head_sha = HEAD, no record -> `LAST_REVIEWED_SHA=<HEAD>` | rc 0, no `LAST_REVIEWED_SHA=` line, stdout `SAVED_SHA=<HEAD>\nSCOPE_STATUS=no-record\n`, stderr empty | This is the 999.27 shape. Not made green by seeding (Pitfall 3) |
| test_diff_ranges.py | `test_prints_the_validated_sha_when_recorded` (new) | — | record seeded -> `LAST_REVIEWED_SHA=<sha>\nSCOPE_BASIS=trusted\n` | The trusted path is now the one that prints the base |
| test_diff_ranges.py | `test_finalize_mode_still_prints_a_valid_sha_in_review_mode_only` | mode 0: `["LAST_REVIEWED_SHA=<sha>"]`; mode 1: nothing | mode 0: record seeded first, lines `["LAST_REVIEWED_SHA=<sha>", "SCOPE_BASIS=trusted"]`; mode 1 half byte-identical (rc 0, nothing printed) | The mode 0 half was the 999.27 shape (intended difference 8 in 67-07) |
| test_diff_ranges.py | `TestProseRangeFence::test_incremental_route_uses_the_printed_last_reviewed_sha` | bind prints sha0 with no record | record seeded before the bind; same printed sha0 and ranges | The subject is the printed literal reaching the range row, not trust |
| test_diff_ranges.py | `head_sha_binding_holds` / `test_head_sha_mutants_trip` | HEAD_SHA_CALL = `carry_state.py" last-head-sha < "$STATE_FILE"`; fence must hold the `printf 'LAST_REVIEWED_SHA=%s\n'` line; mutant loop included HEAD_SHA_PRINT | HEAD_SHA_CALL = `scope_trust.py" check --root`; printf requirement and HEAD_SHA_PRINT constant removed; new problem when the fence still runs `carry_state.py" last-head-sha`; mutant loop over HEAD_SHA_NEEDLES only | The helper prints the line now. The halt, `exit 1` and FINALIZE checks are kept |
| test_scope_trust_prose.py | `LegitResumeChain` (`legit_resume`, `rerun_silent`) via `bind()` | `bind()` called `scope_trust.py check` directly | `bind()` runs the real 05-state.md bind fence (FINALIZE substituted "0"); expectations unchanged | The 67-04 hand-off seam |
| test_cross_call_vars.py | `TestRepro63::test_x3_state_file` | fence needle `"last-head-sha"`; fresh bind `LAST_REVIEWED_SHA=<sha>\n`; control holds `LAST_REVIEWED_SHA=<sha>\n[]\n[]\n` | needle `scope_trust.py" check`; `build_state` seeds the private copy keyed on `.turingmind/state/format-53/<key>.json` (the exact STATE_FILE literal); fresh bind `LAST_REVIEWED_SHA=<sha>\nSCOPE_BASIS=trusted\n`; control holds the same plus `[]\n[]\n`; the `--finalize` subtest still has no `LAST_REVIEWED_SHA=` | The subject is the STATE_FILE literal surviving into later calls, not trust |
| test_cross_call_vars.py | `test_x2_legacy_state_file` (no edit) | — | its shared `build_state` now also seeds the record (under `.git`, outside the compared tree); expectations unchanged | Side effect of the shared builder |
| test_pasted_name_guard.py | `TestStateFileGuard.readers` (all three tests that use it) | needle `"last-head-sha"` | needle `scope_trust.py" check` | The fence is found by its new call. The bad-name / mutant expectations are unchanged |
| test_pasted_name_guard.py | `test_good_names_print_and_round_trip` | `rest[1][1] == "LAST_REVIEWED_SHA=<sha>\n"` | `seed_state` seeds the private copy for the format-53 literal; `"LAST_REVIEWED_SHA=<sha>\nSCOPE_BASIS=trusted\n"` | Same reason as x3 |
| test_scope_args.py | `TestEmptyDiffCarveOut::test_state_step4_stop_is_conditioned` | line holds `print "No new changes since pass {{$PASS_NUMBER - 1}}." and stop` | `stop_is_conditioned` and the `FINALIZE_MODE=1` assertion kept; the literal message assertion replaced by "line holds `STOP_LINE=`" and "`and stop`"; the 2.11.0 constants untouched | The stop message now names the compared range |

**Test files edited outside this plan's files_modified list:** none. test_worktree_snap.py is in the list but needed no change, because 67-04's `_Chain` already persists through the record fence. test_closeout_fresh.py passed unchanged.

## Deviations from Plan

### Auto-fixed / adjusted

**1. [Rule 3 - test isolation] The fence runner uses the clean git env instead of `tdr.run_bind_fence`**
- **Found during:** Task 1
- **Issue:** the plan says to run `bind` through `tdr.run_bind_fence`, which inherits every `GIT_*` variable from the caller. 67-04's `run_fence` already strips them (`tst.clean_env`) and sets `GIT_CEILING_DIRECTORIES`.
- **Fix:** `bind`, `run_step_fence` and both sides of the differential go through `run_fence`. It now also takes `vc_root` / `env_extra` and drops an inherited `FINALIZE_MODE` / `TURINGMIND_NONINTERACTIVE`. Substitution is the same as the plan's (`"$FINALIZE_MODE"` -> `"0"`, or `"1"` for the Finalize cases).
- **Cost if wrong:** none; both sides of every comparison run in the same env.
- **Commit:** bb8e620b

**2. [Rule 2 - cleaner seed] The private copy is seeded from a mirror of the state path, not inside the repo**
- **Found during:** Task 3
- **Issue:** in x3 and the pasted-name tests the state file sits at the old (pre-migration) path when the repo is built, but the bind receives the format-53 literal. `record` reads the state at `--state`.
- **Fix:** `seed_scope_record(repo, state_rel, sha)` (in test_cross_call_vars.py, imported by test_pasted_name_guard.py) writes the state under a temp dir at the same relative path and runs `scope_trust.py record --root <repo> --state <state_rel>` with that temp dir as cwd. The key (sha256 of the `--state` string) is identical, and the repo's working tree is untouched, so the migration and file-set comparisons see exactly what they saw before.
- **Cost if wrong:** if the key ever came to depend on the cwd instead of the `--state` string, the seed would miss and the bind would print `SAVED_SHA=`. The tests would fail loudly, never pass silently.
- **Commit:** 6354421e

**3. Extra locks and mutants beyond the plan's minimum**
- Option-label mutants (three subtests). A second Finalize mutant (the bare `:` arm line removed). A second stop-line mutant (the `--form stop` fence removed). A git-directory snapshot (paths, HEAD, config, refs, status) in the stop test, in addition to the state bytes and the absent store.

**4. Prose wording choices within the plan's latitude**
- Halt sentence for a failing wider fence: "Review halted — the wider starting point could not be worked out (the line above says why); nothing was scored."
- The snapshot leftover on Stop is described without its backlog number (no GSD metadata in product prose).

## Assumption Drift (advisory)

None material.

## Known Stubs

None. The `SCOPE_BASIS=` / `WIDER_LABEL=` literals are carried to Phase 4, but nothing in render prints the range line yet; that is 67-06 by design.

## Threat Flags

None beyond the plan's register.
- T-67-01, -02, -04, -06, -07, -12, -17 and -18 are mitigated as planned and covered by the tests and mutants above.
- The fence placeholders are filled only with helper-printed hex ids, closed slugs or a pass number, and `confirm` recomputes the wider start itself.

## TDD Gate Compliance

RED `bb8e620b` (`test(67-05)`) precedes GREEN `1f14fe4d` and `83323cf8` (`feat(67-05)`). Task 3 (`6354421e`) updates the pre-existing tests.

## Self-Check: PASSED

- Files: all seven modified files exist, and 67-05-SUMMARY.md is on disk.
- Commits bb8e620b, 1f14fe4d, 83323cf8 and 6354421e are present in `git log`.

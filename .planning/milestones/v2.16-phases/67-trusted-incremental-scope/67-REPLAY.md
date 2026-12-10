# Phase 67: Replay and differential vs 2.15.0

- **Candidate commit:** `16fc0472073530c11253ac2e2e478ff3d144c493` (16fc0472, branch feat/v2.16-phase-67; HEAD after `feat(67-06): persist the effective range; README resume note`)
- **Base:** `d5acc19` (2.15.0, tag v2.15)
- **Branch base:** `a2f86b71` (main when the phase started); plans commit `903e2f32`
- **Date:** 2026-11-20
- **Evidence class: OFFLINE.** No live reviewer run (GATE-08). Every number below comes from a local run on the main checkout at the candidate commit. The tree was clean outside `.planning/`: `git status --porcelain` listed only `.planning/HANDOFF.json`, `.planning/ROADMAP.md` and `.planning/STATE.md`. One extra check ran in a throwaway Linux container (section 6.3). It is offline too, and it is not CI.

## 1. Scorer replay

Command: `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/replay-67.md`, with `<scratch>` a `mktemp -d` folder outside the repo (exit 0).

- base sha256 = candidate sha256 = `c648872979e9bf3fd5e5f56f64f229de783c8e47258e45651cb5a06742f5e725` (score.py unchanged since 2.15.0; `git diff --quiet d5acc19 HEAD -- plugins/vibe-check/scripts/score.py` exit 0)
- roots: all (7 roots); allowances: none
- runs compared: **170**
- runs differing: **0** (allowed 0, unallowed 0); allowances unused: 0
- head recorded by the tool: 16fc0472073530c11253ac2e2e478ff3d144c493 (generated 2026-11-20T07:03:06Z)

### Differences

- none

### Untouched helpers

`git diff --quiet a2f86b71 HEAD -- plugins/vibe-check/scripts/score.py plugins/vibe-check/scripts/carry_state.py plugins/vibe-check/scripts/finalize_inputs.py plugins/vibe-check/scripts/worktree_snap.py plugins/vibe-check/scripts/closeout_fresh.py plugins/vibe-check/scripts/fixtures/future-schema.json` exited 0: all six files are byte-identical to the branch base.

## 2. Finalize differential (`TestOnlyIntendedDifferences`, unchanged)

Command: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_closeout_fresh.py -k only_intended` returned **3 passed, 89 deselected, 397 subtests passed** (58.85 s).

- Tests: `test_only_intended_differences`, `test_only_intended_list_is_exhaustive`, `test_only_intended_scorer_byte_identical_to_d5acc19_or_listed`.
- `test_closeout_fresh.py` is unchanged by this phase (it is not in the changed-file list, section 6.4), so its named lists are the Phase 66 ones. Phase 67 added no Finalize difference.
- The subtest count is 397. Phase 66 recorded 390 on Mac before its Linux CI fix (07df668d) added the 7 non-UTF-8 grid rows to `FRESHNESS_REFUSALS`. The count is not a Phase 67 change.

## 3. Bind differential (`TestOnlyIntendedDifferences67`)

Command: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_trust_prose.py -k only_intended` returned **2 passed, 55 deselected** (5.70 s).

- `test_only_intended_differences_from_2_15_0` runs the literal 2.15.0 step-2 bind fence (05-state.md, 30-collect-score.md, carry_state.py and diff_ranges.py materialized from `d5acc19`) and the candidate fence on the same repo, state and environment. It compares the full (exit code, stdout, stderr) triple.
- **Both directions rule:** every listed case must differ in the named way, and no unlisted case may differ. A listed case that stops differing fails the test, and so does an unlisted case that starts differing.
- **MUST NOT DIFFER (byte-identical):**
  - every CR-01 bad `head_sha` value, including the injection payload (the payload must not run);
  - the three raw state texts: invalid JSON (`refused: state is not valid JSON`), `{}` and `{"passes": []}` (`refused: malformed state: passes`);
  - three `FINALIZE_MODE=1` binds (valid sha, `HEAD`, injection payload). Each must print nothing, exit 0, create no store and run nothing.
- **LISTED (must differ, exactly as named):**
  1. *No private copy:* 2.15.0 prints `LAST_REVIEWED_SHA=<saved>`; the candidate prints `SAVED_SHA=<saved>` / `SCOPE_STATUS=no-record` (exit 0 from the fence).
  2. *Missing state file:* same exit (1), same stdout and the same final halt line. Only the earlier stderr line differs.
  3. *Trusted resume:* the candidate output is the 2.15.0 output plus one `SCOPE_BASIS=trusted` line. The bound sha and the resulting incremental ranges are equal.
- `test_only_intended_mutant_collapsed_reasons_are_reported` feeds a helper copy that collapses every state refusal into the head_sha reason (mutant R at fence level). `bind_differences` names all three raw cases.

## 4. Reproduction on literal 2.15.0 and mutation evidence

### 4.1 Reproduction (SC-1, SC-2)

Command: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_trust.py plugins/vibe-check/scripts/test_scope_trust_prose.py -k "repro_999_27 or ancestor"` returned **16 passed, 146 deselected** (10.53 s).

| Test | Side | What it shows |
|------|------|---------------|
| `test_scope_trust.py::Repro999_27::test_repro_999_27_old_head` | literal d5acc19 | With saved `head_sha` = HEAD, the old bind fence prints `LAST_REVIEWED_SHA=<HEAD>`, and the pass >= 2 range source built from it drops the committed line-3 change. The hole is reproduced. |
| `...::test_repro_999_27_old_committed_state` | literal d5acc19 | The same happens when the crafted value arrives in a committed state file. |
| `...::test_repro_999_27_candidate_head` / `_candidate_committed_state` | candidate helper | Same state: exit 3, `SAVED_SHA=` + `SCOPE_STATUS=`, no `LAST_REVIEWED_SHA=`. Nothing is bound. |
| `...::test_ancestor_check_accepts_the_crafted_value` | real git | HEAD passes `merge-base --is-ancestor`, so ancestry alone cannot be the repair (SC-2). |
| `test_scope_trust_prose.py::Repro999_27Fences::test_repro_999_27_candidate_{head,committed_state}_{default,gsd_phase_start,gsd_empty_phase_start}` (6) | candidate prose fences | Through the real 05-state.md fences: unconfirmed, then the wider start, then a range that includes the committed change. This holds in default mode, in GSD mode with a phase start, and in GSD mode without one (branch point, D-13). |
| `...::test_repro_999_27_candidate_confirm_once` | candidate fences | "Use the saved commit anyway" writes the record; the next pass is silent. |
| `...::test_repro_999_27_candidate_stop_writes_nothing` | candidate fences | Stop writes nothing (state bytes, git dir snapshot, no store). |
| `test_scope_trust.py::Mutants::test_mutant_3_ancestor_compare_binds_candidate` | mutant | An ancestor-only compare binds the crafted sha. |
| `test_scope_trust.py::WiderLocks::test_wider_ancestor_use_is_display_only` / `test_wider_ancestor_lock_trips` | AST lock | `is-ancestor` is used only for the display facts. The lock trips on two planted snippets. |

The CR-01 control also passed: `pytest ... test_scope_trust.py -k "cr01_control and refusal_reason"` gave 1 passed (four refusal-reason rows inside), and `-k cr01_control` gave 4 passed, 5 subtests.

### 4.2 Mutants

`pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_trust.py -k mutant` gave **11 passed**, and `... test_scope_trust_prose.py -k mutant` gave **28 passed**. Each mutant test passes only when its mutant makes the named check fail.

Helper mutants (`test_scope_trust.py`, each run on a mutated helper copy):

| Mutant | Test it fails |
|--------|---------------|
| 1: record writes nothing | `Mutants::test_mutant_1_record_writes_nothing_breaks_legit_resume` |
| 2: compare always true | `Mutants::test_mutant_2_compare_always_true_binds_candidate` |
| 3: compare by ancestry | `Mutants::test_mutant_3_ancestor_compare_binds_candidate` |
| 4: raw `head_sha` (CR-01 skipped) | `Mutants::test_mutant_4_raw_head_sha_breaks_cr01_control` |
| 5: key ignores the state path | `Mutants::test_mutant_5_key_ignores_state_path_breaks_two_keys` |
| 6: confirm does not write | `Mutants::test_mutant_6_confirm_does_not_write_asks_twice` |
| R: every state refusal collapsed to the head_sha reason | `Mutants::test_mutant_r_refusal_reason_collapse` (compared with literal d5acc19) |
| 7: confirm wider binds the saved commit | `WiderMutants::test_mutant_7_confirm_wider_binds_saved` |
| 8: no main ref falls back to HEAD | `WiderMutants::test_mutant_8_no_main_ref_falls_back_to_head` |
| 9: GSD with empty phase start falls back to HEAD | `WiderMutants::test_mutant_9_gsd_empty_phase_start_falls_back_to_head` |
| 10: always "widened" | `WiderMutants::test_mutant_10_always_widened` |

Prose-lock mutants (`test_scope_trust_prose.py`, 28 tests):

| Lock | Mutant tests |
|------|--------------|
| Persist record fence | `PersistRecordFence::test_persist_record_mutant_{fence_deleted,fence_moved_above_state_write,rule_paragraph_dropped,extra_command_in_fence}` |
| Write contract | `WriteContract::test_contract_mutant_{bullet_removed,each_needle_dropped,spine_loses_a_needle,spines_differ}` |
| Bind differential (mutant R at fence level) | `TestOnlyIntendedDifferences67::test_only_intended_mutant_collapsed_reasons_are_reported` |
| Finalize exempt | `StateProseLocks::test_finalize_no_prompt_mutant`, `test_finalize_no_prompt_mutant_arm_runs_the_check` |
| Non-interactive stop | `StateProseLocks::test_noninteractive_stop_mutant` |
| PR / range never narrowed | `StateProseLocks::test_pr_range_not_narrowed_mutant` |
| Prompt | `StateProseLocks::test_prompt_mutant_no_record_wording`, `test_prompt_mutant_options`, `test_prompt_no_wider_mutant_retired_text_inserted`, `test_prompt_no_wider_mutant_sentence_removed`, `test_prompt_not_answered_mutant` |
| Step-4 stop line | `StateProseLocks::test_range_line_stop_mutant`, `test_range_line_stop_mutant_fence_removed` |
| Render range line | `RenderRangeLine::test_render_lock_mutant_{fence_deleted,header_token_deleted,needles,template_token_deleted,zero_findings_token_deleted}` |
| Persisted `diff_range` | `PersistDiffRange::test_diff_range_mutant_{needles,new_pass_key,row_deleted}` |

AST lock trips: `-k lock_trips` gave 5 passed, 2 subtests. These cover `shell=True` and string argv without a timeout, an extra import, a write outside `write_record`, and the ancestor-use lock. The 67-01..67-06 SUMMARYs also record throwaway prose and helper mutants. Each one was restored and byte-compared before its commit. They are not re-run here.

Known gap from 67-02: decoding `--git-path` with utf-8 "replace" is caught only by the non-UTF-8 folder test, which skips on macOS. That test ran and passed on Linux (section 6.3).

## 5. Intended differences from 2.15.0 (closed list)

Each entry names the test or lock that pins it. Nothing outside this list differs (section 8).

1. **Step-2 bind with no matching private copy.** 2.15.0 prints `LAST_REVIEWED_SHA=<saved>`. The candidate prints `SAVED_SHA=` / `SCOPE_STATUS=`. In default and GSD modes it asks the owner, and a non-interactive run stops. The wider start offered is the branch point with the main branch (default mode, or GSD with no phase start commit, D-13), or the phase start. When no wider start exists, only "use the saved commit anyway" and "stop" are offered.
   *Pinned by:* `TestOnlyIntendedDifferences67` ("no private copy"); `Repro999_27::test_repro_999_27_candidate_*`; `Repro999_27Fences::*`; `StateProseLocks` prompt / no_wider / not_answered / noninteractive_stop locks; `test_scope_trust_prose.py -k no_wider`; mutants 2, 3, 7-10.
2. **Step-2 bind on a trusted resume.** One extra stdout line, `SCOPE_BASIS=trusted`. The bound sha and the resulting ranges are identical.
   *Pinned by:* `TestOnlyIntendedDifferences67` ("trusted resume", ranges compared against the literal 2.15.0 range source); `-k legit_resume`; `-k rerun_silent`; mutant 1.
3. **Missing state file at the bind.** Same exit code and same final halt sentence. The first stderr line is the helper's fixed reason instead of the shell's redirect error.
   *Pinned by:* `TestOnlyIntendedDifferences67` ("missing state file"); `test_diff_ranges.py::...test_missing_state_file_halts` (unchanged since a2f86b71, per 67-05).
4. **PR and range modes, pass >= 2.** Steps 3-5 no longer apply: no narrowing, no "No new changes" stop, and no dispatch skip from saved state.
   *Pinned by:* `StateProseLocks::pr_range_not_narrowed` lock and `test_pr_range_not_narrowed_mutant`; range-line stop form refused for PR / range (`test_scope_trust.py` bad-argument rows, 67-03 deviation 2).
5. **Every report gains one `Reviewed: ...` line under Summary**, pass 1 included. The step-4 stop message names the compared range.
   *Pinned by:* `RenderRangeLine` (render_lock and per-route fence runs) and its 5 mutant tests; `test_scope_trust.py -k range_line`; `StateProseLocks::range_line_stop` and its 2 mutants; `test_scope_args.py::TestEmptyDiffCarveOut::test_state_step4_stop_is_conditioned`.
6. **Phase 4.5 runs `scope_trust.py record`**, which writes `<git dir>/vibe-check/scope-trust/<sha256>.json`. The contract and both spines name that path.
   *Pinned by:* `PersistRecordFence` (4 mutants); `WriteContract` (4 mutants); `test_scope_trust.py -k contract` (writes only the store); write-site AST lock; the real-chain harness `_record` in `test_worktree_snap.py`.
7. **The `diff_range` value is the canonical effective range.** Nothing reads it back, and the schema is unchanged.
   *Pinned by:* `PersistDiffRange` (row, needles, pass-entry JSON byte-identical to a2f86b71, new-key mutant); `future-schema.json` / `state_shape.py` unchanged since a2f86b71.
8. **Existing tests whose expectation changed** (table copied from 67-05-SUMMARY.md):

| File | Test | Old expectation | New expectation | Reason |
|------|------|-----------------|-----------------|--------|
| test_diff_ranges.py | `TestStateHeadShaFence::test_prints_the_validated_sha` -> renamed `test_unrecorded_head_is_unconfirmed` | head_sha = HEAD, no record -> `LAST_REVIEWED_SHA=<HEAD>` | rc 0, no `LAST_REVIEWED_SHA=` line, stdout `SAVED_SHA=<HEAD>\nSCOPE_STATUS=no-record\n`, stderr empty | This is the 999.27 shape. Not made green by seeding (Pitfall 3) |
| test_diff_ranges.py | `test_prints_the_validated_sha_when_recorded` (new) | — | record seeded -> `LAST_REVIEWED_SHA=<sha>\nSCOPE_BASIS=trusted\n` | The trusted path is now the one that prints the base |
| test_diff_ranges.py | `test_finalize_mode_still_prints_a_valid_sha_in_review_mode_only` | mode 0: `["LAST_REVIEWED_SHA=<sha>"]`; mode 1: nothing | mode 0: record seeded first, lines `["LAST_REVIEWED_SHA=<sha>", "SCOPE_BASIS=trusted"]`; mode 1 half byte-identical (rc 0, nothing printed) | The mode 0 half was the 999.27 shape |
| test_diff_ranges.py | `TestProseRangeFence::test_incremental_route_uses_the_printed_last_reviewed_sha` | bind prints sha0 with no record | record seeded before the bind; same printed sha0 and ranges | The subject is the printed literal reaching the range row, not trust |
| test_diff_ranges.py | `head_sha_binding_holds` / `test_head_sha_mutants_trip` | HEAD_SHA_CALL = `carry_state.py" last-head-sha < "$STATE_FILE"`; fence must hold the `printf 'LAST_REVIEWED_SHA=%s\n'` line; mutant loop included HEAD_SHA_PRINT | HEAD_SHA_CALL = `scope_trust.py" check --root`; printf requirement and HEAD_SHA_PRINT constant removed; new problem when the fence still runs `carry_state.py" last-head-sha`; mutant loop over HEAD_SHA_NEEDLES only | The helper prints the line now. The halt, `exit 1` and FINALIZE checks are kept |
| test_scope_trust_prose.py | `LegitResumeChain` (`legit_resume`, `rerun_silent`) via `bind()` | `bind()` called `scope_trust.py check` directly | `bind()` runs the real 05-state.md bind fence (FINALIZE substituted "0"); expectations unchanged | The 67-04 hand-off seam |
| test_cross_call_vars.py | `TestRepro63::test_x3_state_file` | fence needle `"last-head-sha"`; fresh bind `LAST_REVIEWED_SHA=<sha>\n`; control holds `LAST_REVIEWED_SHA=<sha>\n[]\n[]\n` | needle `scope_trust.py" check`; `build_state` seeds the private copy keyed on `.turingmind/state/format-53/<key>.json`; fresh bind `LAST_REVIEWED_SHA=<sha>\nSCOPE_BASIS=trusted\n`; control holds the same plus `[]\n[]\n`; the `--finalize` subtest still has no `LAST_REVIEWED_SHA=` | The subject is the STATE_FILE literal surviving into later calls, not trust |
| test_cross_call_vars.py | `test_x2_legacy_state_file` (no edit) | — | its shared `build_state` now also seeds the record (under `.git`, outside the compared tree); expectations unchanged | Side effect of the shared builder |
| test_pasted_name_guard.py | `TestStateFileGuard.readers` (all three tests that use it) | needle `"last-head-sha"` | needle `scope_trust.py" check` | The fence is found by its new call. The bad-name / mutant expectations are unchanged |
| test_pasted_name_guard.py | `test_good_names_print_and_round_trip` | `rest[1][1] == "LAST_REVIEWED_SHA=<sha>\n"` | `seed_state` seeds the private copy for the format-53 literal; `"LAST_REVIEWED_SHA=<sha>\nSCOPE_BASIS=trusted\n"` | Same reason as x3 |
| test_scope_args.py | `TestEmptyDiffCarveOut::test_state_step4_stop_is_conditioned` | line holds `print "No new changes since pass {{$PASS_NUMBER - 1}}." and stop` | `stop_is_conditioned` and the `FINALIZE_MODE=1` assertion kept; the literal message assertion replaced by "line holds `STOP_LINE=`" and "`and stop`"; the 2.11.0 constants untouched | The stop message now names the compared range |

   Other existing-test edits in the phase: `test_worktree_snap.py` (67-04: the chain harness persists through the record fence, `_record`; expectations unchanged, 127 passed / 0 skipped before and after) and `.github/scripts/test_stdlib_only.py` (67-01: both shipped-file pins 35 -> 36, plus `scope_trust.py` is listed). One more test was removed: the 67-02 row "choice wider (not yet)" in `test_confirm_bad_arguments_refuse`. It was a phase-internal stub row and never a 2.15.0 behaviour (67-03 deviation 1).

9. **Unchanged.**
   - score.py, carry_state.py, finalize_inputs.py, worktree_snap.py and closeout_fresh.py (plus fixtures/future-schema.json) are byte-identical to a2f86b71 (section 1).
   - The scorer replay found 0 differing runs (section 1), and the Finalize differential is unchanged (section 2).
   - Every CR-01 refusal and every `FINALIZE_MODE=1` bind is byte-identical (section 3).
   - The refusal reason line for each input class is the one 2.15.0 prints. Invalid JSON gives "refused: state is not valid JSON". A malformed state (`{}`, `{"passes": []}`) gives "refused: malformed state: passes". Only a well-formed state with a non-sha head_sha gives "refused: last pass head_sha is not a commit sha".
   - *Pinned by:* `test_scope_trust.py -k "cr01_control and refusal_reason"` (1 passed); the MUST-NOT-DIFFER cases of `TestOnlyIntendedDifferences67`; mutant R (helper and fence level).

## 6. Full suite, stdlib gate, skip set, changed files

### 6.1 Full offline suite

Command: `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` (the plan's command plus `-rs`, which lists the skip reasons) on 16fc0472, local Mac.

- Result: **4977 passed, 3 skipped, 2 warnings, 7566 subtests passed in 1100.54 s, exit 0**. These are the same counts 67-06 recorded on the same commit.
- 2 warnings: the existing finalize parity-grid summaries (`GridSummary`), not failures:
  - name-form grid: 549 scenarios, 508 agree, 35 D-19, 6 D-19 second direction, 0 unexpected;
  - parity grid: 284 scenarios, 198 agree, 12 D-19, 56 D-09 refusals, 0 known differences, 0 unexpected, 18 not creatable here.
- Wall time was inflated: the targeted runs in sections 2-4, the per-task row commands and the Linux container check ran at the same time.
- **Quick command** (67-VALIDATION.md), run alone after the suite: 176 passed, 1 skipped, 107 deselected, 162 subtests in **51.92 s**, under the 60 s target. An earlier run of 92 s overlapped the full suite and is not the figure on record.

### 6.2 Stdlib gate

`python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` printed **36 shipped .py files; third-party imports: none**, exit 0. The count is 35 at 2.15.0; the extra file is `scope_trust.py`.

### 6.3 Skip set

macOS run (this candidate), 3 skips, all "this filesystem refuses a non-UTF-8 folder name (OSError)":
- `test_closeout_fresh.py:1630` and `:1638`. These are the Phase 66 Linux-only tests from the CI fix (07df668d). Phase 66 recorded "2 skipped (the new Linux-only tests)" on Mac.
- `test_scope_trust.py:1080` (`NonUtf8...test_non_utf8_folder_record_then_trusted`). This is the one new skip the plan allows on macOS.

Linux:
- **Static check.** `git diff a2f86b71 HEAD -- '*.py'` adds exactly one `skipTest`/`skipIf`/`xfail`/`expectedFailure` call: the non-UTF-8 probe above. `test_scope_trust_prose.py` has none.
- **Container run.** A throwaway `python:3.14` container ran a clone checked out at 16fc0472, as a non-root user: `test_scope_trust.py` + `test_scope_trust_prose.py` gave **162 passed, 0 skipped, 154 subtests**. The probe runs and passes on Linux.
- **Expected CI result.** The Linux skip set should therefore stay `RECORDED_SKIPS` in `.github/scripts/left_out_guard.py`: the `test_lanearchive.py` sandbox root and the `test_replay.py` transcript recovery.
- **Not yet confirmed.** The full suite was not run on Linux here. The CI run on the pushed branch (left-out guard `check-skips`) is the real confirmation, and it has not happened (no push from this plan).

### 6.4 Changed files (`git diff --name-only a2f86b71 HEAD`)

Code and docs (18), matching the expected set exactly:

- `.github/scripts/test_stdlib_only.py`
- `README.md`
- `plugins/vibe-check/commands/deep-review.md`, `plugins/vibe-check/commands/review.md`
- `plugins/vibe-check/phases/review/05-state.md`, `30-collect-score.md`, `40-render.md`, `45-persist.md`
- `plugins/vibe-check/phases/shared/00-contract.md`
- `plugins/vibe-check/scripts/scope_trust.py`
- `plugins/vibe-check/scripts/test_cross_call_vars.py`, `test_diff_ranges.py`, `test_pasted_name_guard.py`, `test_scope_args.py`, `test_scope_trust.py`, `test_scope_trust_prose.py`, `test_worktree_snap.py`
- `plugins/vibe-check/templates/output-format.md`

Planning (2): `.planning/ROADMAP.md` and `.planning/STATE.md`, touched only by the plans commit `903e2f32` (`git log a2f86b71..HEAD -- .planning/ROADMAP.md .planning/STATE.md`). They are planning records and do not ship.

No extra file. No named-growth pin moved (67-06: test_footprint passed unchanged), and no module was fixed under 67-05 Task 3's rule.

## 7. Live evidence

Live evidence: PENDING. The live prompt check in 67-VALIDATION.md (Manual-Only Verifications) was not run; it needs an owner-approved bounded proposal and belongs to the Phase 71 release gate. It is not reported as passed.

Not covered offline:
- whether the model asks the AskUserQuestion prompt as written;
- the non-interactive stop in a real session;
- whether the `Reviewed:` line appears in a rendered report (67-06 lists this under "Issues for the phase gate").

## 8. Unexplained differences

Unexplained differences: none.

- The scorer replay differs in 0 of 170 runs.
- The Finalize differential is unchanged.
- The bind differential differs only in its three listed cases, checked in both directions.
- The six untouched files are byte-identical to a2f86b71.
- The changed-file list equals the expected set.
- Every changed existing-test expectation is in the section 5 table or named with its reason.

## Addendum 2026-11-20 — post-review candidate 5b875d22

Code review (67-REVIEW.md) fixes landed after the 16fc0472 gate: 263a42ab (RED), 3feb59e4 (CR-01), 531a6b49 (WR-01), 5b875d22 (IN-03).

- Full offline suite on 5b875d22, same command as above (`pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`): **4993 passed, 3 skipped, 7584 subtests passed, exit 0** (894 s). +16 vs 16fc0472 = the new review-fix tests; same 3 skips (non-UTF-8 folder, macOS).
- Scorer and the five untouched helpers are not in the fix diff, so the replay result (170/0) stands.
- Additional intended difference (10): `scope_trust.py record` now takes `--mode <default|gsd>` and `--expect <head-sha>`. It writes the private copy only after a default or GSD pass, and only when the state's last `head_sha` equals `--expect` and is still HEAD; otherwise one note line, nothing written, exit 0. Consequence: a PR, range or `--all` pass never marks a commit trusted (CR-01), and a state write that did not land is never recorded (WR-01).

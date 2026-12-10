# Phase 68: Replay and differential vs 2.15.0

- **Candidate commit:** `dd4428f78b44f67265b3c67ed2aa84eeb13f00d7` (dd4428f7, branch feat/v2.16-phase-68; HEAD after `docs(68-10): README — phase binding, range and PR forms, saved-progress owner, upgrade note`)
- **Base:** `d5acc19` (2.15.0, tag v2.15)
- **Branch base:** `fb0d9dc7` (main when the phase started, PR #14 squash)
- **Date:** 2026-11-29
- **Amended after the code review (68-REVIEW-FIX.md).** Fix commits fb9e5664..9ee54fc8 (WR-01, WR-02, WR-03, WR-04, IN-03, IN-07). The numbers in sections 1-5 and the section 6 full-suite line were recorded on dd4428f7 and were not re-run here, except the full suite, whose result on 9ee54fc8 is in 68-REVIEW-FIX.md. Sections 3.2, 6, 7 and 8 are updated for the fixes.
- **Evidence class: OFFLINE.** No live reviewer run (GATE-08). Every number below was copied from a local run on the main checkout at the candidate commit. Before the runs, `git status --porcelain` listed only `.planning/HANDOFF.json` (a pre-existing planning file); nothing outside `.planning/` was modified.

## 1. Scorer replay

Command: `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/replay-68.md`, with `<scratch>` a `mktemp -d` folder outside the repo (exit 0).

- runs compared: **170**
- runs differing: **0** (runs differing (allowed): 0)
- score.py sha256 at d5acc19 = at HEAD = `c648872979e9bf3fd5e5f56f64f229de783c8e47258e45651cb5a06742f5e725`

### Differences

- none

### Untouched helpers

`git diff --quiet fb0d9dc7 HEAD -- plugins/vibe-check/scripts/score.py plugins/vibe-check/scripts/carry_state.py plugins/vibe-check/scripts/finalize_inputs.py plugins/vibe-check/scripts/worktree_snap.py plugins/vibe-check/scripts/closeout_fresh.py plugins/vibe-check/scripts/scope_trust.py plugins/vibe-check/scripts/statepath.py plugins/vibe-check/scripts/state_shape.py plugins/vibe-check/scripts/guard.py plugins/vibe-check/scripts/select_files.py plugins/vibe-check/scripts/fixtures/archive-compat-schema.json` exited **0**: all eleven files are byte-identical to the branch base.

## 2. Finalize and Phase 67 bind differentials (unchanged)

- Finalize differential: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_closeout_fresh.py -k only_intended` returned **3 passed, 89 deselected, 397 subtests passed** (exit 0). `test_closeout_fresh.py` is not in the phase's changed-file list (section 6), so its named lists are the Phase 66 ones; the subtest count equals the Phase 67 record (397).
- Phase 67 bind differential: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_trust_prose.py -k only_intended` returned **2 passed, 63 deselected, 3 subtests passed** (exit 0). `test_scope_trust_prose.py` changed in this phase only by the needle and schema-pin edits listed in section 6, item 10 (68-05 deviation 4, 68-06 needle table); `TestOnlyIntendedDifferences67` itself is unchanged.

## 3. Phase 68 differentials

Command: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k only_intended` returned **6 passed, 153 deselected** (exit 0).

Tests: `OnlyIntendedLookup::test_only_intended_lookup_differences_from_2_15_0`, `::test_only_intended_lookup_list_is_exhaustive`, `OnlyIntendedStateBinding::test_only_intended_state_binding_differences_from_2_15_0`, `::test_only_intended_state_binding_list_is_exhaustive`, `::test_only_intended_state_binding_mutant_slug_changed_trips`, `::test_only_intended_state_binding_mutant_narrow_ignored_trips`.

**Both directions rule:** every listed case must differ in the named way, and no unlisted case may differ. A listed case that stops differing fails the test, and so does an unlisted case that starts differing. Each `_list_is_exhaustive` test asserts that every grid case is in exactly one list and that neither list has an unused entry.

### 3.1 Lookup (`OnlyIntendedLookup`, 19 cases; literal d5acc19 lookup fence vs live fence, same repo; compares rc, PHASE_DIR and PHASE_ID values)

- **MUST NOT DIFFER (8), each resolves:** flat `01-setup`, flat `01`, flat `02`, nested `01-setup`, nested `01`, nested `02-db`, space `02` (`phases/02-my phase`), punctuation `02` (`milestones/v1.2_(a)-phases/02-x+y,z`).
- **LISTED (11), candidate gives rc 1 and prints no `PHASE_DIR=` / `PHASE_ID=`; 2.15.0 must:** duplicate `01-setup` (rc 0, one value), two-archives `01` (rc 0, empty), flat `phases` (resolves `.planning/phases`), nested `milestones` (resolves), nested `v1-phases` (resolves), nested `v1` (prefix reaching a container, resolves `.planning/milestones/v1-phases`), ambiguous prefix `01` (rc 0, empty), flat `99` (rc 0, empty), subfolder `research` (resolves `.planning/phases/01-setup/research`), odd milestone `03-x` (resolves `.planning/milestones/v2.0/03-x`), invalid `a/b` (rc 0, empty).

### 3.2 State binding (`OnlyIntendedStateBinding`, 78 cases; literal d5acc19 key fences vs live fences in fresh processes)

- Grid: default, PR and range on 3 repo folders (`r`, `02`, `my.repo`) x 4 branches (`main`, `feat/a`, `feat-a`, `release/1.2`); GSD `02-code-review` and a 60-character id; `--all` narrows `""`, `src/api`, `src/*.py`.
- **MUST NOT DIFFER:** the state file for every default, PR, range and GSD case.
- **LISTED (two kinds):** (a) the narrowed `--all` key in a fresh shell: 2.15.0 binds the whole-tree key; the candidate binds the narrow's own key (checked against the live `statepath.py`). (b) **Amended by the code-review fix WR-03:** the whole-tree `--all` key. 2.15.0 hashes the scope token `whole-tree`, which is also a legal narrow; the candidate hashes `:whole-tree`, which no allowed narrow can equal. The test also checks that the 2.15.0 whole-tree key equals the key a narrow named `whole-tree` binds now.
- Mutants: removing `| tr '/' '-'` gives 18 unlisted differences; hardwiring `"<narrow>"` to `""` gives 24 "listed difference absent"; removing the `:whole-tree` token line gives 12 "listed difference absent" (`test_only_intended_state_binding_mutant_whole_tree_token_removed_trips`).

## 4. Reproduction on literal 2.15.0 and the candidate outcome (SC 1, SC 2, SC 3)

Command: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k repro_` returned **17 passed, 142 deselected, 25 subtests passed** (exit 0). Every old-side test runs files materialized from `d5acc19` (`test_materializer_is_literal_d5acc19`: blob ids equal).

| Repair | Old-side test (literal d5acc19) | What it shows on 2.15.0 | Candidate test | Candidate outcome |
|--------|-------------------------------|-------------------------|----------------|-------------------|
| 999.39 R1 duplicate name | `Repro999_39::test_repro_sa01_duplicate_exact_old_picks_one` | two `01-setup` folders: rc 0, one `PHASE_DIR=` picked silently | `LookupFence` duplicate journeys (`-k "fence_refuses or fence_lists"`); `OnlyIntendedLookup` duplicate row | repaired: stops, lists both paths, no path printed |
| 999.39 R2 container ids | `test_repro_sa01_container_ids_old_accepts` | `phases`, `milestones`, `v1-phases` accepted as phases | `test_scope_bind.py -k container`; `OnlyIntendedLookup` container rows | repaired: refused before any listing |
| 999.39 R2c container prefix | `test_repro_sa01_container_prefix_old_resolves` | `v1` resolves `.planning/milestones/v1-phases` | `OnlyIntendedLookup` nested `v1` row | repaired: not found, stop |
| 999.39 R3 ambiguous prefix | `test_repro_sa01_ambiguous_prefix_old_prints_no_list` | empty `PHASE_DIR=`, empty stderr; later "phase id is empty" | `test_scope_bind.py -k prefix`; `LookupFence` prefix journeys | repaired: stops, lists candidates with location |
| 999.39 typed phase id | `test_repro_sa01_typed_id_payload_old_runs_it` | `x$(touch PWNED)` and a backtick payload create the marker | `LookupFence::test_typed_id_payload_runs_nothing` (`-k typed_id`) | repaired: runs nothing |
| 999.48 range text | `Repro999_48::test_repro_999_48_old_range_fence_runs_payload`, `::test_repro_999_48_old_collect_row_runs_payload` | `main..$(touch PWNED)`, backtick and `;` payloads run at the range diff, snapshot, triage stat and collect row | `-k "range_allowlist_fence or range_accepted or range_sites"`; `test_scope_bind.py -k range_allowlist` | repaired: refused before any command; accepted range diff unchanged |
| Typed arguments (OQ-1) | `TypedArguments::test_repro_typed_args_old_normalizer_runs_payload`, `::test_repro_typed_args_old_config_fence_runs_payload` | payload runs at the Phase 0 normalizer and Phase 0.6 | `-k typed_args` (candidate, line-break, parity rows) | repaired: runs nothing; 61 parity rows equal under bash and zsh |
| PR reference (OQ-2) | `Repro999_48::test_repro_pr_ref_old_fences_run_payload` | `1; touch PWNED; :` and an address payload run at `gh pr view` / `gh pr diff` (stub `gh`) | `-k "pr_ref_fence or pr_ref_sites"`; `test_scope_bind.py -k pr_ref` | repaired: refused before any command; number and same-repository address one identity |
| 999.45 shape 1: narrowed `--all` key and selection (R6, OQ-4) | `ReproAllNarrow::test_repro_all_narrow_old_fresh_shell_one_key`, `::test_repro_all_narrow_old_selection_selects_whole_tree` (control `::test_repro_all_narrow_old_same_shell_control_three_keys`) | every narrow binds the whole-tree key; selection is the whole tree | `-k all_narrow` (incl. `AllNarrowCloseOut`) | repaired: own state file per narrow, narrowed selection, each Close out binds its own file |
| 999.45 shape 2: colliding branches (R5) | `ReproSharedState::test_repro_branch_collision_old_one_state_file` | `feat/a` and `feat-a` share `repo-feat-a.json` | `-k branch_collision` | repaired: review archives (`.superseded-`), Close out refuses naming both commands, same branch resumes |
| 999.45 shape 3: PR / range / default identities (R7, R8) | `ReproSharedState::test_repro_target_kinds_old_one_state_file` | default, PR 12, PR 13 and range on one branch share one key | `-k target_kinds` | repaired: archived on review, refused on Close out; PR number and same-repo address resume and close out across forms |
| Repo-branch key equal to a phase key (R9) | `ReproSharedState::test_repro_target_kinds_old_repo_branch_equals_phase_key` | repo `02` on `code-review` and phase `02-code-review` share a file | `-k target_kinds` (GSD rows), `-k legacy` | repaired: stamped default file archived on GSD review; unstamped file not adopted; Close out refused |
| Wrong Close out | `ReproSharedState::test_repro_target_kinds_old_close_out_writes_from_another_reviews_state` | d5acc19 `finalize_inputs.py`: rc 0, `action: write` from another review's state | `-k "refusal_clears or refusal_names or refusal_never"` | repaired: refused before 90-finalize.md; each refusal clears by its named commands |

## 5. Mutants

Command: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind.py plugins/vibe-check/scripts/test_scope_bind_prose.py -k mutant` returned **80 passed, 206 deselected, 48 subtests passed** (exit 0).

| File | Tests selected by `-k mutant` at HEAD | `def test_*mutant*` at fb0d9dc7 | at HEAD |
|------|--------------------------------------|---------------------------------|---------|
| test_scope_bind.py | 30 | 0 (file new) | 29 |
| test_scope_bind_prose.py | 50 | 0 (file new) | 48 |

The `-k` selection also picks tests whose class name holds "mutant" (for example `LookupFenceMutants`, `TypedArgumentsMutants`) and the scenario baselines (`test_mutant_*_scenarios_hold_on_the_real_helper`), which is why the collected count is above the `def` count. Other changed test files carry no new mutant definition (def counts equal at fb0d9dc7 and HEAD: test_carry_state 27, test_cross_call_vars 9, test_diff_ranges 4, test_pasted_name_guard 2, test_review_archive 8, test_scope_args 2, test_scope_trust_prose 30, test_worktree_snap 12).

Per-plan mutant tables (anchor, replacement, observed break) are in the SUMMARYs: 68-01 (7 helper mutants + baseline), 68-02 (6), 68-03 (10), 68-04 (4 groups + environment test), 68-05 (8), 68-06 (12), 68-07 (8 + byte-identity lock), 68-08 (11), 68-09 (state-binding 2 + refusal-names 1), 68-10 (README lock 3). Each mutant test first asserts that the live text passes the same check.

## 6. Intended differences from 2.15.0 (closed list)

Each entry names the test or lock that pins it.

1. **GSD lookup.** Two or more folders with the same name stop with the paths listed (2.15.0 picked one silently); an ambiguous short id stops with the candidates and their locations (2.15.0 printed an empty value and stopped later with "phase id is empty"); `phases`, `milestones` and names ending in `-phases` are refused; "not found" is a stop in the lookup fence; a folder inside a phase and a folder under a milestone directory that does not end in `-phases` no longer resolve.
   *Pinned by:* `OnlyIntendedLookup` (11 LISTED, 8 MUST NOT DIFFER); `test_scope_bind.py -k "duplicate or prefix or container or not_found"`; `Repro999_39::*`; 68-01 mutants (duplicate count, container rule, prefix ambiguity, symlink, mask, structural rule, id rule).
2. **Typed text enters a Bash call only through a quoted here-document.** The typed phase id, the typed arguments (Phase 0 normalizer and Phase 0.6), the typed range, the typed PR reference and the typed `--all` narrow are the body of a quoted here-document whose body line and terminator start at column 0; arguments holding a line break stop the review; a check fence that prints nothing is a STOP, and a silent narrow guard never means the whole tree.
   *Pinned by:* tree-wide lock `heredoc_column_problems` (`-k heredoc_fence_lines`) and its terminator-indented mutants; `silent_fence_problems` (`-k silent_fence`) and per-site STOP-sentence mutants; `-k typed_id`, `-k typed_args`, `-k "line_break"`, `test_mutant_*_heredoc_unquoted_trips`; `test_mutant_silent_guard_stop_sentence_removed_trips`.
3. **Range mode.** The range is checked before any command; one-sided ranges (`main..`, `..feat`), reflog forms and any character outside the allowlist are refused with examples (2.15.0 passed them to git, a one-sided range meaning HEAD).
   *Pinned by:* `test_scope_bind.py -k range_allowlist` (ACCEPT 10 + REFUSE 29 rows); `-k "range_allowlist_fence or range_accepted"`; `range_site_problems` (`-k range_sites`); `Repro999_48::*range*`; 68-03 and 68-06 range mutants.
4. **PR mode.** The reference must be a number or a pull-request web address (a tab address, trailing `/`, `?query` or `#fragment` is cut back to `.../pull/<n>`); anything else is refused, including a payload in the path, query or fragment. A number and a web address for the same repository's PR are one review target (decided locally from the `origin` remote, host, owner and repository name compared ignoring case; no network call); another repository's address, or any address when the remote cannot be parsed, is a distinct target.
   *Pinned by:* `test_scope_bind.py -k pr_ref` (remote-form table, tab rows, 31 REFUSE rows x 3 remotes); `-k "pr_ref_fence or pr_ref_sites"`; `one_review_problems` and `test_mutant_pr_prose_one_form_advice_restored_trips`; 68-03 PR case / port / same-repo mutants; `test_mutant_pr_remote_argument_emptied_trips`; `test_refusal_never_fires_across_pr_forms`.
5. **Saved progress carries its owner** (`target` at the state root, written by `scope_bind.py target-stamp` after each persisted pass). A review that finds another target's progress archives it under `.superseded-<date>` and starts at pass 1, with a notice that also says open findings in the archived progress are not carried forward and how to re-review committed work; Close out refuses and names both commands (2.15.0 resumed or closed it).
   *Pinned by:* `test_scope_bind.py -k "test_target_ or write_site"`; `test_review_archive.py -k supersede`; `-k "branch_collision or target_kinds"`; `RefusalClears` (`-k "refusal_clears or refusal_names"`); 68-05 and 68-08 mutants.
6. **Saved progress with no recorded owner.** A GSD phase file with a proven identity resumes; default, PR, range and `--all` files are archived on review and refused on Close out.
   *Pinned by:* `-k legacy` (`LegacyState`, `AllNarrowCloseOut::*legacy_whole_tree*`); 68-05 legacy grid; `test_mutant_legacy_default_adopted_trips`, `test_mutant_legacy_gsd_repo_prefix_rule_dropped_trips`.
7. **Narrowed `--all`.** Each narrow has its own state file and its selection is narrowed in every Bash call (2.15.0: the whole-tree key and the whole tree in a fresh shell).
   *Pinned by:* `OnlyIntendedStateBinding` (LISTED kind "all narrowed"); `-k all_narrow`; 68-07 mutants (env default restored, print removed, selection bind removed, containment bind removed).
7a. **Whole-tree `--all` key (code-review fix WR-03, owner ruling 2026-11-29).** The `05-state-all.md` key fence passes the scope token `:whole-tree` for the whole tree. The narrow allowlist refuses `:`, so no narrow can share the whole tree's key. Before the fix, a folder named `whole-tree` and the whole tree shared one file and archived each other's progress. `statepath.py` is unchanged: the fence chooses the token, and `statepath.py` hashes it. A 2.15.0 whole-tree file stays at the old key. Only `/review --all whole-tree` reaches that key: it archives the file on review and refuses it on Close out. The file is never deleted, and the whole tree never resumes it. The whole tree's Close out answers that there is nothing to close.
   *Pinned by:* `OnlyIntendedStateBinding` (LISTED kind "all whole tree", and its token-line mutant); `WholeTreeKey` (`-k WholeTreeKey`: different keys, each keeps its own, a 2.15.0 file at the old key, token-line mutant); `AllNarrow::test_all_narrow_whole_tree_key_differs_from_2_15_0_as_listed`.
7b. **Phase lookup refuses an unprintable unique match (code-review fix WR-04).** `scope_bind.py phase` no longer prints a unique match, exact or by prefix, when the path holds text that `_unprintable()` flags. That covers a line break (a trailing one included), another control character, `$`, a backtick, `"`, `\` and non-UTF-8 text. It stops with the fixed `HALT_UNPRINTABLE_PATH` and never echoes the name. Before the fix, a folder named `01-x<LF>` got past the fence's own check, because `$(...)` drops trailing newlines. The review then bound `.planning/phases/01-x`, a folder that does not exist.
   *Pinned by:* `test_scope_bind.py::PhaseUnprintable` (`-k unprintable`) and `Mutants::test_mutant_unprintable_match_returned_trips`; `LookupFence::test_trailing_line_break_folder_refused_through_the_fence` (bash and zsh) and `LookupFenceMutants::test_mutant_unprintable_match_returned_trips` (helper refusal removed: `PHASE_DIR=.planning/phases/01-x`, rc 0).
8. **Wording.** The `05-state.md` isolation sentence ("refused at lookup") and the removed README parenthetical about a pre-release 2.15 build. Code-review fixes added three more. WR-01: both typed-argument fences now say what fills the typed line. On a fresh invocation it is the user's typed text. On a fix-loop re-entry it is exactly the `$ARGUMENTS` that the re-entry sets: `${original_args} --finalize` or `${original_args} --close-out-after-rerun`. WR-02: the README now says `feat/a` and `feat-a` share one file, and reviewing one archives the other's progress. IN-03: the README upgrade note now names when GSD reviews resume. IN-07: the containment comment now names `scope_bind.py phase`.
   *Pinned by:* `Wr01Lock` and `test_mutant_wr01_old_sentence_restored_trips` (`-k wr01`); `TypedArgumentsReentry` (`-k Reentry`, incl. 3 mutants); `ReadmeChangesBlock` (`-k Readme`, incl. the separate-progress, whole-tree and GSD-resume mutants).
9. **Schema.** `future-schema.json` accepts the optional root key `target`; `archive-compat-schema.json` unchanged.
   *Pinned by:* `test_state_shape.py` / `test_carry_state.py -k "target or phase68"`; `test_scope_trust_prose.py::PersistDiffRange::test_diff_range_schema_unchanged` and its trip test (68-05 deviation 4); section 1 byte identity of `archive-compat-schema.json`.
10. **Existing tests whose needle, runner or named pin changed** (before/after tables in the SUMMARYs; no assertion weakened, no test deleted except the phase-internal stub test):
    - 68-02: `test_pasted_name_guard.py` (`TestPhaseDirGuard.setter`, `TestPhaseIdPrinted`, `TestEachCharacterAtEachSite.site_case`: needle `PHASE_DIR=$(find` -> `LOOKUP_NEEDLE`; newline case carried by a real folder, `FAKE_HEAD` removed); `test_cross_call_vars.py::test_x1_phase_dir` (same needle).
    - 68-04: `test_scope_args.py` runners `scope_args`, `finalize_mode`, `carrier_flag` (typed line filled, `ARGUMENTS` dropped from env; tables unchanged; new `test_environment_arguments_no_longer_reach_the_fence`); `test_cross_call_vars.py` `TestRepro63.config_pair` and the `test_x4_x6_settings_reads_split_back_out_trip` anchor; 68-02 silent-fence mutant evaluates all sites.
    - 68-05: `test_scope_trust_prose.py::PersistDiffRange::test_diff_range_schema_unchanged` (removes exactly the recorded Phase 68 schema addition, plus a trip test); `test_scope_bind.py` stub test replaced by bad-argument rows.
    - 68-06: `test_diff_ranges.py::TestProseRangeFence::test_fence_shape` (`"<range>"`, `"<pr-ref>"` needles); `test_worktree_snap.py::test_snapshot_is_taken_before_each_reviewed_diff` and PR route `fill`; `test_scope_trust_prose.py` `DIFF_RANGE_NEEDLES`.
    - 68-07: `test_cross_call_vars.py` `saved_all_review_run` pastes the whole-tree narrow literal `""`.
    - 68-08, 68-09, 68-10: no existing-test edit. No `test_footprint.py` size pin moved in any plan.
    - Code-review fixes (see 68-REVIEW-FIX.md). WR-03: `test_cross_call_vars.py` `all_state_path` changed narrow `""` to `":whole-tree"`. In `test_scope_bind_prose.py`, the candidate-side `all_key(...)` calls became `candidate_all_key(...)`. `test_all_narrow_whole_tree_key_unchanged_from_2_15_0` was replaced by `..._differs_from_2_15_0_as_listed`. In `OnlyIntendedStateBinding`, `"all whole tree"` moved from MUST NOT DIFFER to LISTED, and the `len(LISTED_STATE)` check went from 1 to 2. WR-04: `test_scope_bind.py::test_phase_unprintable_unique_match_printed_raw` became `..._unique_match_refused`. `test_pasted_name_guard.py` PHASE_DIR-site fence-guard runs now use a helper copy with only the WR-04 refusal removed, so the fence's own guard is still what each mutant removes. `.github/scripts/test_stdlib_only.py`: shipped-file pins 36 -> 37 with `scope_bind.py` listed (68-01).
11. **Unchanged.** Scorer replay 0 differing (section 1); the Finalize differential and the Phase 67 bind differential (section 2); the state filename and key for every default, PR, range and GSD case (`OnlyIntendedStateBinding` MUST NOT DIFFER; the whole-tree `--all` key moved to item 7a with the WR-03 fix); every unique-match lookup (`OnlyIntendedLookup` MUST NOT DIFFER); `SCOPE_ARGS` / `FINALIZE_MODE` / `CLOSE_OUT_AFTER_RERUN` for every row of the existing tables under bash and zsh (`test_typed_args_parity_with_2_15_0`, 61 rows x 2 shells); an accepted range's diff output (`-k range_accepted`); the eleven helper files of section 1.

### Changed files

Command: `git diff --name-only fb0d9dc7 HEAD -- . ':!.planning'` (the pathspec leaves out `.planning/`; ROADMAP.md and STATE.md are tracked planning records that change every phase). 30 files:

- `.github/scripts/test_stdlib_only.py`, `README.md`
- `plugins/vibe-check/commands/deep-review.md`, `plugins/vibe-check/commands/review.md`
- `plugins/vibe-check/phases/deep-review/2c-codex-kickoff.md`
- `plugins/vibe-check/phases/review/00-scope-all.md`, `00-scope.md`, `03-estimate-gate.md`, `05-state-all.md`, `05-state.md`, `06-config.md`, `10-triage.md`, `30-collect-score.md`, `40-render.md`, `45-persist.md`
- `plugins/vibe-check/phases/shared/90-finalize.md`
- `plugins/vibe-check/scripts/fixtures/future-schema.json`, `review_archive.py`, `scope_bind.py`
- `plugins/vibe-check/scripts/test_carry_state.py`, `test_cross_call_vars.py`, `test_diff_ranges.py`, `test_pasted_name_guard.py`, `test_review_archive.py`, `test_scope_args.py`, `test_scope_bind.py`, `test_scope_bind_prose.py`, `test_scope_trust_prose.py`, `test_state_shape.py`, `test_worktree_snap.py`

Compared with the expected set: three files are outside the plan's list, each named with its reason in a SUMMARY: `test_diff_ranges.py` and `test_worktree_snap.py` (68-06 needle table: quoted `"<range>"` / `"<pr-ref>"` sites) and `test_scope_trust_prose.py` (68-05 deviation 4 schema pin; 68-06 `DIFF_RANGE_NEEDLES`). Every file of the expected set is present. No unexplained file.

**No other difference from 2.15.0 was found.**

### Full suite, stdlib gate, skip set

- **Full offline suite** on dd4428f7: `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` (the plan's command plus `-rs`): **5296 passed, 3 skipped, 2 warnings, 8581 subtests passed in 923.89 s, exit 0**. That is 68-09's 5292 plus the 4 README-lock tests of 68-10 Task 1. The 2 warnings are the existing finalize parity-grid summaries (name-form grid: 549 scenarios, 508 agree, 35 D-19, 6 D-19 second direction, 0 unexpected; parity grid: 284 scenarios, 198 agree, 12 D-19, 56 D-09 refusals, 0 known differences, 0 unexpected, 18 not creatable here). Wall time was inflated: the targeted runs of sections 2-5 and the per-row validation commands ran at the same time.
- **Stdlib gate:** `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` printed **37 shipped .py files; third-party imports: none**, exit 0 (36 after Phase 67; the extra file is `scope_bind.py`).
- **Skip set.** macOS: 3 skips, all "this filesystem refuses a non-UTF-8 folder name (OSError)": `test_closeout_fresh.py:1630`, `test_closeout_fresh.py:1638`, `test_scope_trust.py:1204`. This is the same set as the Phase 67 record and every 68 wave-end run; nothing new skips. Linux: `git diff fb0d9dc7 HEAD -- '*.py'` adds **0** `skipTest` / `skipIf` / `skipUnless` / `xfail` / `expectedFailure` / `unittest.skip` lines, and `.github/scripts/left_out_guard.py` (RECORDED_SKIPS: the `test_lanearchive.py` sandbox root and the `test_replay.py` transcript recovery) is unchanged, so the Linux skip set is expected unchanged. The Linux CI run on the pushed branch (`check-skips`) is the real confirmation; it has not happened (no push from this plan).

## 7. Live evidence: PENDING

Nothing in this phase was run live. These items are carried to Phase 71 and are **not** passed:

1. The model fills each here-document line with the typed text as written and nowhere else, keeps that line and the terminator at the start of the line when it copies an indented fence, and stops when a check fence prints nothing (for a typed `--all` narrow in particular, never continuing as a whole-tree review).
2. The model substitutes the printed `RANGE=`, `PR_REF=`, `NARROW=`, `PHASE_ID=` literals at later sites, and uses the `PR_TARGET=` literal (not `PR_REF=`) as the owner value.
3. The model runs the owner-check and stamp fences on every route.
4. The archive notice, including its not-carried-forward sentence, and the Close out refusal read correctly in a real session.
5. For a narrowed `--all` typed with shell quotes (`--all 'src/**/*.ts'`), the model puts the `$NARROW` token on the here-document line WITHOUT the surrounding quotes, and a line pasted with quotes is refused rather than bound.
6. `/review 01` routing: a digits-only argument goes to PR mode, where the leading zero is refused by the PR check; confirm what the user sees and that the full folder name (`/review 01-setup`) reaches the GSD lookup.
7. A PR reviewed as a number and then as this repository's web address resumes and closes out in a real session, and the same pair in a fork clone (see the residual in section 8).
8. Fix-loop re-entries (code-review fix WR-01). On Close out from the fix-loop card, the model fills the typed-arguments line with `${original_args} --finalize`, written out, and not the user's original text. Phase 0 then prints `FINALIZE_MODE=1`, and Finalize runs instead of one more review pass. Two more re-entries need the same check. On a Rerun that carries close out (D-17), the line is `${original_args} --close-out-after-rerun`; Phase 0 prints `CLOSE_OUT_AFTER_RERUN=1`, and the next pass goes to Close out without showing the card again. On the spine's no-findings close-out, the line is `${original_args} --finalize`. Check this on a default review with every fix committed (where the misreading stops with "No changes to review.") and on a GSD phase review. Check it in Phase 0 and in Phase 0.6.

## 8. Known residuals (recorded, no new work)

1. **Detached HEAD shares one owner (research Pitfall 8, Assumption A3).** On a detached HEAD the default owner value is the empty string, so two different detached-HEAD reviews in one repository share one owner and one saved-progress file; the owner is shown as "a detached HEAD". This is the 2.15.0 behavior, unchanged (the default key is the same as 2.15.0 per `OnlyIntendedStateBinding`). Carried: none.
2. **Fork-clone PR identity (T-68-12d).** "Same repository" is the local `origin` remote, by owner decision, with no `gh` call. In a clone whose `origin` is a fork while `gh` resolves a bare number against the parent repository, `/review 13` and `/review <fork address>/pull/13` share one identity although they can be different pull requests. Carried: Phase 71 live list (section 7, item 7).

3. **Renaming a duplicate phase folder can resume the other folder's 2.15.0 progress (code review SA-02; owner ruling 2026-11-29: accepted as a known limit).** Under 2.15.0, two phase folders with the same name, such as an archived and an active `01-setup`, shared one saved-progress file. Whichever folder the lookup happened to list first filled it. Phase 68 now stops the review when a name matches two folders, and suggests renaming one. After the rename, the remaining folder's name resolves to exactly one folder. A 2.15.0 file under that name, with no recorded owner, then resumes, so it may hold progress made for the folder that was renamed. That is all D-09 asks: the name now resolves uniquely. Telling the two apart would need history 2.15.0 never saved. Carried: none.
4. **Mode flags are removed from the arguments by the model, not printed by a fence (code review SA-03; owner ruling 2026-11-29: accepted as a known limit).** The normalizer fence decides `FINALIZE_MODE` and `CLOSE_OUT_AFTER_RERUN` and prints them. It never prints the argument text with `--codex`, `--min-confidence`, `--finalize` and `--close-out-after-rerun` removed (`$SCOPE_ARGS`). The model removes those flags itself before it fills the range, PR and phase lines. 2.15.0 worked the same way. A mistake fails closed: a leftover ` --codex off` is refused by the range, PR and phase allowlists. The user then sees a confusing "not in an accepted form" message instead of a review. A range review resumes only when the model removes the flags the same way on every run. Carried: none.

Repository-name case is not a residual: host, owner and repository name are all compared ignoring case (68-03 `test_mutant_pr_repo_compared_case_sensitively_trips`).

### Gate note carried from 68-09 (not a residual, no defect)

For `--all`, the owner step of a Close out refusal ("close out the owner") cannot reach the same state file: since 68-07 each narrow has its own file (the key hashes repo, branch and narrow), so `--all src/api` never binds `--all src/web`'s file. **Corrected by the code-review fix WR-03.** The gate note first said "A mismatch at an `--all` key arises only when a state file is copied there by hand." That was false. Before the fix, the whole tree and a narrow named `whole-tree` hashed the same scope token and shared one file, so each archived the other's progress. Since the fix, the whole-tree token `:whole-tree` cannot be a narrow. A mismatch at an `--all` key now comes from three sources: a file copied there by hand; a 2.15.0 file with no recorded owner (the 2.15.0 whole-tree file sits at the key `--all whole-tree` binds now); or progress saved by the unreleased candidate before the fix, under the old whole-tree key. When the file names another owner (a copy, or candidate progress saved before the fix), the named owner command closes the owner's own progress at the owner's own key (`TARGET=match`, Finalize reached). The other named command ("review this scope") archives the file and starts at pass 1. Both named commands work, and there is no refusal loop (`RefusalClears::test_refusal_clears_owner_step` `--all` rows and `::test_refusal_clears_start_this_step`). A file with no recorded owner gets the earlier-version refusal, which names one command: review this scope, which archives the file. `WholeTreeKey::test_old_whole_tree_file_at_the_old_key_is_never_resumed` covers that case. The refusal text is accurate. No new work.

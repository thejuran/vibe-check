# Phase 69: Replay and differential vs 2.15.0

- **Candidate commit:** `1fa057e5ca6e958f7d9de48d69d88d58d336818a` (1fa057e5, branch feat/v2.16-phase-69; HEAD after the four code-review fix commits `adcc1b90` CR-01, `2a848880` WR-01, `c2fbff6b` IN-01, `1fa057e5` IN-02 on top of `d697a9df`). The first gate ran on `bd6b532c` (69-06); sections 1, 3, 5, 6, 7, 8, 9, 12 and 13 were re-run or amended on 1fa057e5 for the code-review fixes (69-REVIEW-FIX.md). Sections 2, 4, 10 (per-plan tables) and 11 keep their bd6b532c records except where an amendment line says otherwise.
- **Base:** `d5acc19` (2.15.0, tag v2.15)
- **Branch base:** `7a7bb828` (the research base; 69-01's baseline was taken at `a6e848a4`, the plan-record commit on top of it, docs only)
- **Date:** 2026-11-30
- **Evidence class: OFFLINE.** No live reviewer run, no paid run, no network (GATE-08). Every number below was copied from a local run on the main checkout (`/Users/julianamacbook/turingmind-code-review`, not a linked worktree) at the candidate commit. Before the runs, `git status --porcelain` listed only `.planning/HANDOFF.json` (a pre-existing planning file); nothing outside `.planning/` was modified.

## 1. Scorer replay

Re-run on 1fa057e5 (same command): **170 compared, 0 differing**, score.py sha256 unchanged (`c6488729…`). `git diff --name-only 7a7bb828 HEAD -- plugins/vibe-check/scripts ':!plugins/vibe-check/scripts/test_*.py'` still lists only gitguard.py, and `git diff --quiet bd6b532c HEAD -- plugins/vibe-check/scripts/gitguard.py` exited 0 (the CR-01 fix changed hooks.json only, not gitguard.py).

Command: `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/replay-69.md`, with `<scratch>` a `mktemp -d` folder outside the repo (exit 0).

- runs compared: **170**
- runs differing: **0** (runs differing (allowed): 0)
- score.py sha256 at d5acc19 = at HEAD = `c648872979e9bf3fd5e5f56f64f229de783c8e47258e45651cb5a06742f5e725`

### Untouched helper logic

- `git diff --name-only 7a7bb828 HEAD -- plugins/vibe-check/scripts ':!plugins/vibe-check/scripts/test_*.py'` lists **only** `plugins/vibe-check/scripts/gitguard.py`.
- gitguard.py: raw text differs from 7a7bb828; an AST comparison with every module, class and function docstring blanked is **identical** (the 69-03 change is docstring-only). No helper logic changed in this phase.
- `git diff --quiet 7a7bb828 HEAD -- plugins/vibe-check/phases/shared/01-bootstrap.md` exited **0**: the TRUST-01 resolver is byte-identical (D-02).

## 2. Earlier differentials (Phases 66, 67, 68) unchanged

- Phase 66 Finalize differential: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_closeout_fresh.py -k only_intended` returned **3 passed, 89 deselected, 397 subtests passed** (exit 0). Same as 68-REPLAY.md section 2.
- Phase 67 bind differential: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_trust_prose.py -k only_intended` returned **2 passed, 63 deselected, 3 subtests passed** (exit 0). Same as 68-REPLAY.md section 2.
- Phase 68 differentials: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k only_intended` returned **7 passed, 167 deselected** (exit 0). 68-REPLAY.md section 3 records 6 on dd4428f7; its section 3.2 amendment (code-review fix WR-03) added the seventh, `test_only_intended_state_binding_mutant_whole_tree_token_removed_trips`, which is in the merged Phase 68 (ff91927d). Phase 69 changed test_scope_bind_prose.py only at `HELPER_LINE_NEEDLE` (69-02 needle table, one line); no `only_intended` test changed.

## 3. Phase 69 differentials

Command: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_helper_invocation_safe.py plugins/vibe-check/scripts/test_hook_invocation_safe.py -k "differ"` returned **11 passed, 58 deselected** (96.22 s, no failure) on bd6b532c. Selected (pytest `-k` is case-insensitive, so the class names match): `CleanEnvDifferential` (5 tests), `BoundVarDifferential` (4), `HookDifferential` (2). Re-run on 1fa057e5: **12 passed, 64 deselected, 238 subtests passed** (70.68 s); the twelfth is `HookDifferential::test_listed_difference_non_utf8_locale` (CR-01).

**Both directions rule:** every listed case must differ in the named way, and no unlisted case may differ. A listed case that stops differing fails the test, and so does an unlisted case that starts differing. Each `test_listed_differences_and_no_others` asserts that every listed id is exercised, and every cell without a listed id must be equal (exit code, stdout, stderr and markers after replacing the plugin root, repo path and `mktemp` names with one token each; nothing else is normalized).

### 3.1 Helpers (`CleanEnvDifferential`, 69-02; 37 pinned `$VC_ROOT` fences vs their literal d5acc19 text, bash and zsh)

Selection is by helper identity between the frozen commits d5acc19 and 7a7bb828 only (`test_selection_uses_frozen_commits_only`); each pair has a pinned exit code; 8 distinct scripts reach their success arm (at least 4 required); `test_must_not_differ_catches_two_equal_failures` shows two sides that fail alike are reported.

| Id (`LISTED_DIFFERENCES`) | 2.15.0 | Candidate |
|---------------------------|--------|-----------|
| planted-pythonpath-sitecustomize | repo `sitecustomize.py` runs before the helper | no marker |
| fake-home-user-site | user-site `usercustomize.py` runs | no marker |
| empty-root-sitecustomize-before-refusal (`VC_ROOT=""`) | repo startup code, then Python's refusal | Python's refusal only |

### 3.2 Bound variables (`BoundVarDifferential`, 69-04; 11 sites x 4 states x bash and zsh, clean env)

`test_must_not_differ_from_2_15_0` covers usable paths at all 11 runnable sites (guard sites with an inside path and `../outside`).

| Id (`BOUND_LISTED_DIFFERENCES`) | Sites | 2.15.0 | Candidate |
|-------------------------------|-------|--------|-----------|
| guard-prose-empty | 5 prose guard commands | rc 0, `__main__.py` ran (read as "contained") | rc 1, one refusal line, no marker |
| guard-prose-missing | same | rc 2, Python's `can't open file` | rc 1, one refusal line |
| guard-prose-directory | same | rc 0, `__main__.py` ran | rc 1, one refusal line |
| guard-fence-missing | 00-scope, 00-scope-all, fix.md sibling | refusal arm plus Python's line | refusal arm only, same rc |
| guard-fence-directory | same three | runs `__main__.py`, no refusal | refusal arm, no marker |
| score-empty | scorer | rc 0, empty `SCORED`, `__main__.py` ran | exit 1, one halt line, `SCORED` never assigned |
| score-missing | scorer | rc 0, `SCORE_EXIT=2`, Python's line | exit 1, halt line |
| score-directory | scorer | rc 0, `__main__.py` ran | exit 1, halt line |
| config-empty-notice | config | silent, defaults | one notice line, defaults |
| config-missing | config | Python's line, `CONFIG_EXIT=2` | notice, `CONFIG_EXIT=0` |
| config-directory | config | `__main__.py` ran, `CONFIG_EXIT=0` | notice, no marker |

Cells that must not differ include the guard fences with an empty or unset path (2.15.0's `-n` already refused) and the agents/fix.md step-0 fence in every state (it rebinds `GUARD_PY` with its own `[ -f ]`).

### 3.3 Hook (`HookDifferential`, 69-03; 28 cases = 12 `HOOK_CASES` rows + 8 non-Bash guarded tools x (review agent, main session))

`test_must_not_differ_from_2_15_0`: with the script present, rc, stdout, stderr and block records are equal to the literal d5acc19 hooks.json argv after path-token replacement (D-09).

| Id (`LISTED_DIFFERENCES`) | 2.15.0 | Candidate |
|---------------------------|--------|-----------|
| startup-code | repo `sitecustomize.py` runs | no marker |
| missing-script-message | rc 2, Python's `can't open file` | rc 2, the vibe-check recovery line |
| python3-missing-notice | cannot start (`python3` not found) | `sh` exits 127; neither is 2 (non-blocking either way) |
| non-utf8-locale (CR-01, `test_listed_difference_non_utf8_locale`; skipped only when `ja_JP.eucJP` is not installed) | under `LC_ALL=ja_JP.eucJP` with no `PYTHONUTF8`, a review agent's `git stash pop # é…` fails to decode and is allowed (rc 0) | blocked (rc 2): the hook runs `python3 -E -s -X utf8` |

## 4. Reproduction on literal 2.15.0 and the candidate outcome (SC 1, SC 2, SC 3)

Command: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_helper_invocation_safe.py -k "Repro999_43 or InterpreterFacts"` returned **15 passed, 47 deselected, 78 subtests passed** (exit 0, 17.94 s). Every old-side test runs files materialized from d5acc19 (`Repro999_43::test_materializer_is_literal_d5acc19`: 47 blob ids equal).

| Repair | Old-side test (literal d5acc19) | What it shows on 2.15.0 | Candidate test | Candidate outcome |
|--------|-------------------------------|-------------------------|----------------|-------------------|
| R1 `PYTHONPATH` startup code at a helper | `Repro999_43::test_repro_r1_statepath_fence_runs_sitecustomize` | 05-state-all.md statepath fence prints its value and the repo's `sitecustomize.py` runs (bash, zsh) | `Planted::test_no_marker_through_any_script_with_a_call_site`; `EveryCallCarriesFlags::test_every_instruction_call_carries_the_flags`; control `test_control_c1_statepath_fence_with_flags_runs_nothing` | no marker through any of 24 scripts; all 91 instruction calls start `python3 -E -s` |
| User-site startup code | `Repro999_43::test_user_site_marker_is_reachable_on_this_interpreter` | user-site `usercustomize.py` runs under `-E` without `-s` | `FlagMutants::test_mutant_without_dash_s` (and `Planted`) | no marker; removing `-s` lets it run at all 24 rows |
| R2 empty `$SCORE_PY` | `test_repro_r2_empty_score_path_runs_main` | repo `__main__.py` runs, `SCORE_EXIT=0`, empty `SCORED` | `BoundVarBehavior` (score rows); `BoundVarDifferential` score-* ids | halts in the invocation call, nothing runs |
| R3 empty `$GUARD_PY` at the five prose guard commands | `test_repro_r3_empty_guard_path_approves` | `__main__.py` runs, rc 0 (read as "contained") | `BoundVarBehavior` (guard-prose rows); guard-prose-* ids | rc 1, one refusal line, nothing runs |
| R3b directory `$GUARD_PY` at three guard fences | `test_repro_r3b_directory_guard_path_passes_the_dash_n_check` | passes `[ -n ]`, `__main__.py` runs, no refusal | guard-fence-directory id; `BoundVarMutants::test_dash_n_mutant_lets_a_directory_run` | refusal arm, no marker |
| fix.md step 0 (not a defect) | `test_fix_step0_fence_rebinds_guard_with_dash_f` | already refuses through its own `[ -f ]` rebind | must-not-differ cells for `guard-fence-rebind` | unchanged |
| R4 hook startup code | `test_repro_r4_hook_argv_runs_sitecustomize` | hooks.json argv runs the repo's `sitecustomize.py` | `HookPlanted::test_no_startup_code_through_the_hook`; control `test_control_c1_hook_argv_with_flags_runs_nothing` | no marker |
| R5 hook with a missing script | `test_repro_r5_hook_missing_script_message_is_pythons` | rc 2, only Python's `can't open file`, no recovery steps | `HookMissing::test_missing_script_blocks_with_recovery` | rc 2, one line naming the reinstall commands to run in a separate terminal |
| Config silent arm | `test_old_config_empty_arm_prints_nothing` | empty `CONFIG_PY`: nothing printed | `BoundVarBehavior` (config rows); `ConfigProse` | one notice line, defaults (D-05) |
| C2: no flag stops an empty operand | `InterpreterFacts::test_control_c2_flags_do_not_stop_an_empty_operand` | `python3 -E -s ""`, `-I ""`, `-P ""` each run `__main__.py` | the same-call `[ -f ]` checks (`BoundVar`) and Tier A's absolute `$VC_ROOT/scripts/<name>.py` operands (`TierA`) | an empty path never reaches `python3` as an empty operand |
| Encoding override | `InterpreterFacts::test_control_env_encoding_override_is_ignored_under_the_flags` | `PYTHONIOENCODING=latin-1` is honored without flags | same test | ignored under `-E -s` (intended difference 1) |

## 5. Mutants per lock

Command: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_helper_invocation_safe.py plugins/vibe-check/scripts/test_hook_invocation_safe.py plugins/vibe-check/scripts/test_helper_consumers.py plugins/vibe-check/scripts/test_gitguard.py -k "mutant or Mutants"` returned **60 passed, 197 deselected, 160 subtests passed** (exit 0, 8.61 s) on bd6b532c; re-run on 1fa057e5: **63 passed, 203 deselected, 166 subtests passed** (5.98 s). The three new mutant tests: `TestHooksJson::test_static_mutant_without_utf8_mode` (CR-01), `HookLocale::test_mutant_without_utf8_mode_allows` (CR-01, behavioural), `ConfigProse::test_description_mutants_trip` (IN-01). Mutants added inside existing tests: `BoundVar::test_static_mutants` gains `semicolon`, `or true`, `if-semicolon` (IN-02) plus an accepted scorer-halt shape; `Inventory::test_hook_reader_handles_both_shapes` and `::test_live_hook_carries_the_hook_options` drop `-X utf8` (CR-01); `D06NoBranch::test_stop_line_sentence_triggers_on_the_result_line_only` substitutes the 69-05 wording, a refusal as a second condition, and a dropped STOP (WR-01). Hand mutation for CR-01: with `-X utf8` removed from hooks.json, 8 tests failed (HookFlags, HookLocale x2, the non-utf8 differential, TestHooksJson x3, the live-hook inventory test); restored, all pass.

| File | Tests selected | Of which Phase 69 | Locks |
|------|---------------:|------------------:|-------|
| test_helper_invocation_safe.py | 10 | 10 | `FlagMutants` x4 (`-E` removed: 24 rows; `-s` removed: 24 rows; `-I` in place of `-E -s`: 2 sibling importers fail; static one-site drops on 50-fix-loop.md); `BoundVar::test_static_mutants` (4 synthetic mutants: `-f`->`-n`, check removed, other variable, check after the call); `ConfigProse::test_mutants_trip` (3); `BoundVarMutants` x2 (`-n` with a directory: 10 sites show `__main__.py`, step-0 via the static lock; check removed with an empty path: 11 sites); `Readme` x2 (drop and reword, one per copy) |
| test_helper_consumers.py | 2 | 2 | `D06Classes::test_classifier_mutants`; `D06NoBranch::test_mutant_removing_each_sentence_trips` (10 fragments in 9 rulings) |
| test_gitguard.py | 48 | 7 | `TestHooksJson`: `-E` removed, `-s` removed, `exit 2`->`exit 1`, `[ -f ]`->`[ -n ]`, `exec` removed, path spliced into the shell text, recovery command removed (`matcher_without_agent` predates the phase) |
| test_hook_invocation_safe.py | 0 | 0 | hook mutants live in test_gitguard.py `TestHooksJson` |

Hand-run mutants recorded in the SUMMARYs (each restored and re-run): 69-01 C1 (`with_flags` made the identity: 2 failures; hook flags stripped: 1) and the pin-can-trip line deletion (count 20 -> 19); 69-05 stand-in `-c` pass-through removed (4 failures). Each mutant test first asserts that the live text passes the same check.

## 6. Full suite, stdlib gate, skip set

**Re-run on 1fa057e5 (code-review fixes), main checkout, same command and collection:** `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` returned **5419 passed, 3 skipped, 2 warnings, 10163 subtests passed in 1180.29s (0:19:40)**, exit 0, 0 failed. Before the run `git status --porcelain` listed only `.planning/HANDOFF.json` and `.planning/ROADMAP.md` (planning files; ROADMAP carries 69-06's uncommitted notes). Arithmetic: 5410 + 4 (test_hook_invocation_safe.py: `HookLocale` x3, `HookDifferential::test_listed_difference_non_utf8_locale`) + 1 (test_gitguard.py `test_static_mutant_without_utf8_mode`) + 3 (test_helper_invocation_safe.py: `Inventory::test_live_hook_carries_the_hook_options`, `ConfigProse::test_descriptions_match_the_fence`, `ConfigProse::test_description_mutants_trip`) + 1 (test_helper_consumers.py `D06NoBranch::test_stop_line_sentence_triggers_on_the_result_line_only`) = **5419**. Same three skips (below). The four `HookLocale`/non-utf8 tests carry a `skipUnless` (locale installed): they ran here; on Linux CI without `ja_JP.eucJP` they will skip, which adds up to 4 skips there (a deliberate addition, unlike the bd6b532c note below that the phase added 0 skip lines). **CI consequence (open, owner decision):** `.github/scripts/left_out_guard.py check-skips` requires the runner's skip set to equal `RECORDED_SKIPS` (two entries, "pinned once: a later difference is a stop, never an edit to this list"), so if ubuntu-24.04 lacks `ja_JP.eucJP` these four skips will stop the Linux CI run. Not edited here; the options are recording them (owner ruling), installing the locale on the runner (workflow change), or accepting the stop. Stdlib gate on 1fa057e5: **37 shipped .py files; third-party imports: none**, exit 0.

The bd6b532c record:

- **Full offline suite** on bd6b532c (main checkout, scripts collection): `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` returned **5410 passed, 3 skipped, 2 warnings, 10149 subtests passed in 1233.61s (0:20:33)**, exit 0, 0 failed. (Collection: the plan's three roots, the same as the 69-01 baseline and the 69-02/69-04/69-05 wave-end runs; not the repo-root collection.) Wall time was inflated: the targeted runs of sections 1-5 and 8 ran at the same time.
- **Baseline beside it** (69-01, at a6e848a4, same command): `5317 passed, 3 skipped, 2 warnings, 8625 subtests passed in 881.47s`, exit 0.
- **Arithmetic:** 5317 + 62 (test_helper_invocation_safe.py: 30 from 69-01, 8 from 69-02, 17 from 69-04, 7 from 69-06) + 7 (test_hook_invocation_safe.py, 69-03) + 7 (new `def test_` in test_gitguard.py, 164 at 7a7bb828 -> 171, 69-03) + 17 (test_helper_consumers.py, 69-05) = **5410**. Wave-end checkpoints: 5355 (69-02), 5386 (69-04), 5403 (69-05), 5410 (here).
- **Stdlib gate:** `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` printed **37 shipped .py files; third-party imports: none**, exit 0 (unchanged; this phase added only `test_*.py` files).
- **Skip set.** macOS: 3 skips, all "this filesystem refuses a non-UTF-8 folder name (OSError)": `test_closeout_fresh.py:1638`, `test_closeout_fresh.py:1630`, `test_scope_trust.py:1204`. Identical to the 69-01 baseline list; nothing new skips. Linux: `git diff 7a7bb828 HEAD -- '*.py'` adds **0** `skipTest` / `skipIf` / `skipUnless` / `xfail` / `expectedFailure` / `unittest.skip` lines, and `.github/scripts/left_out_guard.py` and `.github/workflows` are unchanged (`git diff --quiet` exit 0), so the Linux skip set is expected unchanged. The Linux CI run on the pushed branch (`check-skips`) is the real confirmation; it has not happened (no push from this plan) and is not claimed.

## 7. Intended differences from 2.15.0 (closed list)

Each entry names the test that pins it. Reconciliation with the plan: the plan expected nine entries. The 69-04 differential found 11 bound-variable ids, four more than its plan's seven (guard-prose-missing, guard-prose-directory, guard-fence-missing, score-missing). Each of the four is the intended refuse-and-run-nothing behavior (HELP-02, D-04) and falls inside one of the nine entries below (entries 3, 4 and 5), so the list keeps **nine entries** and now names **17 test-checked ids** plus the 69-05 sentences: 3 helper ids (3.1), 11 bound-variable ids (3.2), 3 hook ids (3.3). **Code-review amendment (1fa057e5):** entry 10 added for CR-01 (hook UTF-8 mode, id non-utf8-locale), so the list has **ten entries** and **18 test-checked ids** (4 hook ids).

1. **Helpers and the hook ignore every `PYTHON*` startup variable and the user site folder (D-01).** This includes `PYTHONPATH`, `PYTHONSTARTUP`, a user-set `PYTHONUTF8` / `PYTHONIOENCODING` override and an ambient `PYTHONSAFEPATH`.
   *Pinned by:* `EveryCallCarriesFlags::test_every_instruction_call_carries_the_flags`; `Planted::test_no_marker_through_any_script_with_a_call_site`; `FlagMutants` (x4); `CleanEnvDifferential::test_listed_differences_and_no_others` (ids planted-pythonpath-sitecustomize, fake-home-user-site); `HookPlanted::test_no_startup_code_through_the_hook` and `HookDifferential::test_listed_differences_and_no_others` (id startup-code); `InterpreterFacts::test_control_env_encoding_override_is_ignored_under_the_flags` (encoding override). `PYTHONSAFEPATH` has no dedicated fixture; it is one of the `PYTHON*` variables `-E` ignores, and a hand run on this candidate (Python 3.14.5) showed `PYTHONSAFEPATH=1 python3 codex_translate.py` fail with `ModuleNotFoundError: No module named 'guard'` while `PYTHONSAFEPATH=1 python3 -E -s codex_translate.py` got past its sibling imports (so ambient `PYTHONSAFEPATH` no longer breaks sibling imports).
2. **A `$VC_ROOT` call with an empty or stale root** prints Python's one-line refusal with no repository startup code before it.
   *Pinned by:* `TierA::test_empty_root_refuses_in_the_same_call`, `TierA::test_stale_root_refuses_in_the_same_call`, `TierA::test_selector_is_the_table` (79 calls); `CleanEnvDifferential::test_listed_differences_and_no_others` (id empty-root-sitecustomize-before-refusal).
3. **The five prose guard commands with an unusable `$GUARD_PY`** (empty, unset, missing or a directory): one refusal line `vibe-check: guard.py path is empty or missing — path refused` and exit 1, where 2.15.0 ran the repository's `__main__.py` and exited 0 (empty, directory) or printed Python's line with exit 2 (missing).
   *Pinned by:* `BoundVarDifferential::test_listed_differences_and_no_others` (ids guard-prose-empty, guard-prose-missing, guard-prose-directory); `BoundVarBehavior`; `BoundVarMutants`.
4. **The guard fences with a directory-valued or missing `$GUARD_PY`:** a directory is refused (2.15.0's `[ -n ]` let it run `__main__.py`); a missing path gives the fence's own refusal without Python's extra line. The planned wording said "four guard fences": three of the four differ (00-scope.md, 00-scope-all.md, the agents/fix.md sibling fence); the agents/fix.md step-0 fence already refused through its own `[ -f ]` rebind on 2.15.0 and is a must-not-differ cell.
   *Pinned by:* `BoundVarDifferential::test_listed_differences_and_no_others` (ids guard-fence-directory, guard-fence-missing); `BoundVarMutants::test_dash_n_mutant_lets_a_directory_run`; `Repro999_43::test_fix_step0_fence_rebinds_guard_with_dash_f`.
5. **The scorer with an unusable `$SCORE_PY`** (empty, missing or a directory) halts inside the invocation call with the existing halt line.
   *Pinned by:* `BoundVarDifferential::test_listed_differences_and_no_others` (ids score-empty, score-missing, score-directory); `BoundVarBehavior`.
6. **Config with an unusable `$CONFIG_PY`:** an empty path gives one visible notice `vibe-check: config.py path is empty or missing — using default settings` where 2.15.0 was silent (D-05, named by the owner decision); a missing path gives the notice in place of Python's error line and the config-health warning; a directory gives the notice where 2.15.0 ran `__main__.py`. Defaults are used in every case.
   *Pinned by:* `BoundVarDifferential::test_listed_differences_and_no_others` (ids config-empty-notice, config-missing, config-directory); `ConfigProse` (sentence lock and 3 mutants).
7. **Hook with a missing script:** the vibe-check recovery line in place of Python's line (exit 2 on both).
   *Pinned by:* `HookDifferential::test_listed_differences_and_no_others` (id missing-script-message); `HookMissing::test_missing_script_blocks_with_recovery`; `TestHooksJson` static mutants.
8. **Hook with `python3` missing:** `sh` exits 127; it is still a non-blocking error, only the notice differs.
   *Pinned by:* `HookDifferential::test_listed_differences_and_no_others` (id python3-missing-notice); `HookResidual::test_python3_missing_is_non_blocking`.
9. **The sentences added by 69-05 for fences that print nothing** (text only, 478 bytes in 05-state.md, 30-collect-score.md and 45-persist.md; the 05-state.md stop-line sentence reworded by WR-01, +51 bytes, so its STOP fires on "no `STOP_LINE=` line" alone, a refusal or Python's `can't open file` included).
   *Pinned by:* `D06NoBranch::test_every_silent_fence_has_its_stated_outcome`, `D06NoBranch::test_mutant_removing_each_sentence_trips`, `D06NoBranch::test_stop_line_sentence_triggers_on_the_result_line_only` (WR-01); the degrade rulings by `D06Safety` (5 tests).
10. **The git-safety hook runs in Python UTF-8 mode (`-X utf8`, CR-01).** `-E` (entry 1) makes Python ignore `PYTHONUTF8`, and gitguard decodes the hook's stdin with the locale codec; under a named non-UTF-8 locale (`ja_JP.eucJP`, also `ja_JP.SJIS` per the review) a review agent's mutating command holding non-ASCII text failed to decode and the hook allowed it. 2.15.0 allowed it too for users who had not set `PYTHONUTF8=1`; the candidate blocks it for everyone. In UTF-8 locales nothing changes (the 28-case must-not-differ cell set is unchanged and passes).
   *Pinned by:* `HookDifferential::test_listed_difference_non_utf8_locale` (id non-utf8-locale: old rc 0, new rc 2); `HookLocale::test_review_agent_non_ascii_mutation_is_blocked`, `HookLocale::test_controls` (ASCII mutation blocked, non-ASCII read-only allowed, main session allowed), `HookLocale::test_mutant_without_utf8_mode_allows`; `HookFlags::test_hook_call_carries_the_flags` (options exactly `-E -s -X utf8`); `TestHooksJson::test_static_mutant_without_utf8_mode`; `Inventory::test_live_hook_carries_the_hook_options`. The locale tests skip only when `ja_JP.eucJP` is not installed (likely on Linux CI); they ran and passed on this macOS checkout.

Also changed, and not a behavior difference: the two READMEs (69-06, `Readme` lock), gitguard.py's docstring (section 1), the existing-test needle and digest moves listed in the 69-02 and 69-04 SUMMARYs (no assertion weakened, no test deleted), and the code-review fixes IN-01 (06-config.md prose now describes the config call with the fence's `else` notice arm and "empty or not a file"; fence unchanged; `ConfigProse::test_descriptions_match_the_fence`) and IN-02 (the static bound-variable lock now requires the `[ -f ]` check to be joined to the call by `&&`, `; then` or `|| { … exit …; }`; `BoundVar::test_static_mutants`). No whole-file fingerprint hash moved.

**No other difference from 2.15.0 was found.**

## 8. D-06 walk table and owner rulings (from 69-05-SUMMARY.md)

D-06 proof command: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_helper_consumers.py -k D06` returned **17 passed, 284 subtests passed** (exit 0, 21.54 s) on bd6b532c; **18 passed, 287 subtests passed** (15.86 s) on 1fa057e5 (WR-01 added one test). Classes pinned in `EXPECTED_CLASSES`: if 51, case-rc 13, bound 12, prose 3, none 12 (11 fences); total 91. 58 branching fences, none reported done with `VC_ROOT=""` (bash and zsh), each reported done with the stand-in `python3`. The two `fixcheck.py after` fences are classed case-rc (branching), so the unbranched set is 11 fences, not 13 (69-05 deviation 1, accepted by the orchestrator).

### Walk table (11 fences, 3 prose sites)

| # | Fence | What it printed (`VC_ROOT=""`) | Sentence the text relies on | CITE/ADD | Pinning test |
|---|-------|-----------------|-----------------------------|----------|--------------|
| 1-4 | 00-scope.md take (default, PR, range), 00-scope-all.md take | no `REVIEWED_SNAPSHOT=`; Python's line; disk unchanged | 30-collect-score.md: "Substitute for `<REVIEWED_SNAPSHOT>` the literal Phase 0 printed after `REVIEWED_SNAPSHOT=` (empty if it printed none)" | CITE | `snapshot-take` lock + `test_take_then_collect_degrades_to_nothing_recorded` |
| 5-7 | 30-collect-score.md collect (default/GSD/--all, range, PR) | none of the three lines; disk unchanged | new collect sentence | ADD | `snapshot-collect` lock + `test_empty_collect_values_cannot_keep_a_decision`, `test_empty_collect_values_cannot_close_out` |
| 8 | 05-state.md stop-line (`--form stop`) | no `STOP_LINE=`; disk unchanged | new STOP sentence, triggered by "If the fence prints no `STOP_LINE=` line" (WR-01 rewording) | ADD | `stop-line` lock + `result_line_stop_holds` (replaces the house-form `tsbp.silent_fence_problems` check for this row) |
| 9 | 40-render.md range line | no `RANGE_LINE=`/`DIFF_RANGE=`; exit 2 | 40-render.md "render `Reviewed: range could not be read`"; 45-persist.md `diff_range` "copy it, never compute or edit it" | CITE | `range-line` lock (2 fragments) + `test_missing_range_line_cannot_vouch_for_a_range` |
| 10 | 45-persist.md scope record | no `SCOPE_RECORD=`; disk unchanged | new sentence | ADD | `scope-record` lock + `test_missing_scope_record_cannot_start_the_next_pass_from_it` |
| 11 | 30-collect-score.md git-safety (`gitsnap.py compare`, then `gitguard.py notices`) | `GIT STATE CHANGED DURING THE REVIEW — pass halted (rc=2)` | "`gitsnap.py compare` exited 2, or any other non-zero code" (STOP the pass) | CITE | `git-safety` lock + its BRANCH_ROWS row |
| P1 | 90-finalize.md `finalize_gate.py review-closed` (prose) | informational | "(exit 0 = a Phase-53 close)" | CITE | `finalize-gate-prose` lock + Tier A membership |
| P2 | 2c-codex-kickoff.md `codex_gate.py` (prose) | informational | "Never launch on a gate failure" | CITE | `codex-gate-prose` lock + Tier A membership |
| P3 | 40-render-all.md `chunks.py --budgets` (prose) | informational | "never re-type them" | CITE | `chunk-budgets-prose` lock + Tier A membership |

### Owner rulings: what you see when each helper cannot run

| Step | What you see | Continue or stop | Differs from 2.15.0? | Proof |
|------|--------------|------------------|----------------------|-------|
| Any step whose fence branches on the helper (58 fences) | that fence's own stop or "could not" line plus Python's `can't open file` line; nothing is written | stops (or the step's existing documented skip) | No | `D06Branching::test_a_helper_that_cannot_run_is_never_reported_done` (both shells, two-sided) |
| Snapshot at the start of a pass (`worktree_snap.py take`) | no snapshot line; the pass continues | continues; nothing is recorded as reviewed, so the next pass re-asks decisions near changed code | No | `test_take_then_collect_degrades_to_nothing_recorded` |
| Snapshot collection before scoring (`worktree_snap.py collect`) | none of its three lines; the pass continues | continues with all three values empty: decisions are re-asked, Close out refuses until a later pass records what it reviewed | **Wording added**; behavior is the 2.15.0 empty-values fallback | `test_empty_collect_values_cannot_keep_a_decision`, `test_empty_collect_values_cannot_close_out` |
| "No new changes since pass N" stop line (`scope_trust.py range-line --form stop`) | nothing from the fence | **STOP**: the model may not write the line itself | **Wording added**; already a stop point | sentence lock + house STOP check |
| `Reviewed:` line in the report | `Reviewed: range could not be read`; the report renders | continues; nothing later trusts a range | No | `test_missing_range_line_cannot_vouch_for_a_range` |
| Recording how far this machine reviewed (`scope_trust.py record`) | no record line | continues; the next pass asks where to start | **Wording added** | `test_missing_scope_record_cannot_start_the_next_pass_from_it` |
| Git-safety check after the agents | "GIT STATE CHANGED DURING THE REVIEW — pass halted (rc=2)" | stops | No (the wording names the wrong cause; allowed by D-05) | BRANCH_ROWS row + `git-safety` lock |
| Three helper commands the prose names | Python's one refusal line | informational | No | Tier A (69-02) + lock |

No row moved from its planned ruling.

**Tier A wording:** at the 79 `$VC_ROOT` sites the refusal line is Python's own `can't open file '<root>/scripts/<name>.py'` text (exit 2, one stderr line, nothing on stdout); there is no per-site vibe-check text. This was the planner's default and was surfaced to the owner at plan review.

## 9. Known residuals (recorded, no new work)

1. **Windows outside Git Bash:** the `sh` wrapper cannot start, so the hook fails open (the 2.15.0 `python3` command had the same kind of risk).
2. **Child processes of the fix flow** (the repository's own tests, git hooks) still inherit `PYTHONPATH` by design; only vibe-check's helper and hook interpreters ignore it.
3. **Interpreter selection:** a version manager or an active virtual environment still chooses which `python3` runs (trusted prerequisite, README note).
4. **Git and Node configuration** are trusted, not sandboxed (README note).
5. **Named non-UTF-8 locale with `PYTHONUTF8=1`:** a user who set `PYTHONUTF8=1` to work around such a locale loses that override inside helpers (intended difference 1). The Phase 66 non-UTF-8 fix is `os.fsdecode` on git output and does not depend on the variable; under C/POSIX locales Python enables UTF-8 mode itself with or without `-E` (69-RESEARCH.md, Phase 66 row, docker probe on 3.11 and 3.14). Amended for CR-01: this residual missed the hook, where the loss was a fail-open (a review agent's non-ASCII mutating command allowed); the hook now runs with `-X utf8` (intended difference 10). The residual now covers helper stdio only.
6. **Two stop arms name the wrong cause when a helper is missing** (still stops, D-05 allows): the 90-finalize.md finalize-inputs `*` arm says "carry_state.py failed", and the git-safety `*` arm says "GIT STATE CHANGED".
7. **999.38 R2-WR-03** stays carried for inline commands; script calls are now covered by the invocation inventory lock (`Inventory`, `EXPECTED_COUNTS`).
8. **agents/fix.md sibling fence (deferred-items.md, out of scope, carried):** the "Siblings discovered later" fence reads `$GUARD_PY` and `$GREPO` bound in the step-0 fence, so in a fresh Bash call it refuses (fail closed) and a sibling found after step 0 is recorded `errored`. Pre-existing on 2.15.0; not a HELP-02 defect; not fixed here.
9. **Empty `$VC_ROOT` with an existing top-level `/scripts/<name>.py` (69-REVIEW WR-02, recorded, not fixed):** a Tier A fence whose `$VC_ROOT` is empty resolves its operand to the absolute path `/scripts/<name>.py`. On a machine where that file exists (a top-level `/scripts` folder is common in container and devcontainer images) it runs, with the reviewed repo as the working directory; no `-E`/`-s`/`-I` flag prevents it. Same as 2.15.0. `TierA::test_empty_root_refuses_in_the_same_call` passes only because this machine has no `/scripts`; intended difference 2's "refusal" claim holds only where that path does not exist.

## 10. Byte deltas (instruction files)

Per plan (from the 69-02, 69-04 and 69-05 tables): 69-02 +546 over 19 files (91 x 6); 69-04 +1413 over 10 files; 69-05 +478 over 3 files. Phase total **+2437 bytes** in instruction files (hooks.json from 69-03 not included in these tables).

Code-review fixes (1fa057e5): 05-state.md +51 (WR-01 sentence, 69-05's sentences now +529 in total, under the 900-byte budget), 06-config.md +81 (IN-01 wording), hooks.json +8 (`-X utf8 `). Instruction-file phase total **+2569 bytes**. The tables below are the bd6b532c record.

Per file, 7a7bb828 -> bd6b532c (sum of the three tables):

| File | 69-02 | 69-04 | 69-05 | Total |
|------|------:|------:|------:|------:|
| agents/codex-adversarial.md | +6 | +119 | | +125 |
| agents/fix.md | +54 | +11 | | +65 |
| phases/deep-review/01d-coverage.md | +12 | +119 | | +131 |
| phases/deep-review/2c-codex-kickoff.md | +12 | | | +12 |
| phases/deep-review/30-codex-collect.md | +6 | | | +6 |
| phases/review/00-scope-all.md | +18 | +11 | | +29 |
| phases/review/00-scope.md | +42 | +11 | | +53 |
| phases/review/02-chunk-plan.md | +6 | | | +6 |
| phases/review/03-estimate-gate.md | +6 | | | +6 |
| phases/review/05-state-all.md | +12 | | | +12 |
| phases/review/05-state.md | +66 | +119 | +141 | +326 |
| phases/review/06-config.md | +12 | +502 | | +514 |
| phases/review/10-triage.md | +12 | | | +12 |
| phases/review/30-collect-score.md | +48 | +283 | +215 | +546 |
| phases/review/40-render-all.md | +18 | | | +18 |
| phases/review/40-render.md | +6 | | 0 | +6 |
| phases/review/45-persist.md | +12 | | +122 | +134 |
| phases/review/50-fix-loop.md | +120 | +119 | | +239 |
| phases/shared/90-finalize.md | +78 | +119 | | +197 |
| **Total** | **+546** | **+1413** | **+478** | **+2437** |

Per review path (`footprint.py` `MODE_PATHS`, `path_stats` at 7a7bb828 and HEAD, run on the candidate):

| Path | 7a7bb828 | HEAD | Delta |
|------|---------:|-----:|------:|
| review-plain | 224,637 | 226,228 | +1,591 (+0.71%) |
| review-all | 322,956 | 324,618 | +1,662 (+0.51%) |
| deep-plain | 301,928 | 303,668 | +1,740 (+0.58%) |
| deep-all | 400,247 | 402,058 | +1,811 (+0.45%) |
| finalize | 154,745 | 155,835 | +1,090 (+0.70%) |
| fix-loop | 287,814 | 289,644 | +1,830 (+0.64%) |

Check: review-plain = 69-02's +198 + 69-04's in-path files (00-scope +11, 05-state +119, 06-config +502, 30-collect-score +283 = +915) + 69-05's +478 = +1,591.

## 11. Changed files (phase)

Command: `git diff --name-only 7a7bb828 HEAD -- . ':!.planning'`. 42 files:

- `README.md`, `plugins/vibe-check/README.md` (new)
- `plugins/vibe-check/agents/codex-adversarial.md`, `agents/fix.md`
- `plugins/vibe-check/hooks/hooks.json`
- `plugins/vibe-check/phases/deep-review/01d-coverage.md`, `2c-codex-kickoff.md`, `30-codex-collect.md`
- `plugins/vibe-check/phases/review/00-scope-all.md`, `00-scope.md`, `02-chunk-plan.md`, `03-estimate-gate.md`, `05-state-all.md`, `05-state.md`, `06-config.md`, `10-triage.md`, `30-collect-score.md`, `40-render-all.md`, `40-render.md`, `45-persist.md`, `50-fix-loop.md`
- `plugins/vibe-check/phases/shared/90-finalize.md`
- `plugins/vibe-check/scripts/gitguard.py` (docstring only)
- New tests: `test_helper_invocation_safe.py`, `test_hook_invocation_safe.py`, `test_helper_consumers.py`
- Existing tests (needle, digest or new-row edits, each in a SUMMARY table): `test_carry_writers.py`, `test_cross_call_vars.py`, `test_diff_ranges.py`, `test_finalize_archive_prose.py`, `test_finalize_card.py`, `test_fix_loop_card.py`, `test_fixcommit.py`, `test_git_safety_prose.py`, `test_gitguard.py`, `test_inline_python_isolated.py`, `test_lane_gating.py`, `test_pasted_name_guard.py`, `test_resolver.py`, `test_scope_bind_prose.py`, `test_scope_trust_prose.py`, `test_statepath.py`

Every file is in some plan's `files_modified` or its SUMMARY's needle table. No unexplained file.

## 12. Live evidence: PENDING

Nothing in this phase was run live. These items are carried to Phase 71 and are **not** recorded as passing:

- (a) The git-safety hook's block message as seen in a real Claude Code session with the script missing (how Claude Code shows the exit-2 stderr to the model and the user, and that the recovery steps are usable from a separate terminal). PENDING.
- (b) The config notice reaching the user's screen: the model repeats `vibe-check: config.py path is empty or missing — using default settings` as message text and emits no config-health warning for it. PENDING.
- (c) The model running the new one-line prose guard commands (`if [ -f "$GUARD_PY" ]; then …; else …; false; fi`) and the scorer stop as written. PENDING.
- (d) The model following the 69-05 silent-fence sentences: no hand-written "No new changes" line, no filled-in collect values, no `SCOPE_RECORD=` line read as `not-written`. PENDING.
- (e) The rewritten hook wrapper with the script present, in a live session (69-REVIEW WR-03): a main-session Bash call is allowed; a `vibe-check:*` review agent's `git stash pop` is blocked with gitguard's own message; a read-only `git status` from that agent is allowed. The offline harness models Claude Code's documented exec-form behaviour; it does not observe it, so a different joining or substitution of `args` would either block every matched call or turn the guard off. PENDING.

Linux CI on the pushed commit: not run (no push from this plan); it is the next step before `/bm:verify-work`, and its result is added to section 6 when it exists.

## 13. Plugin validate

As 69-03 recorded it (GREEN tree 771d8529): `claude plugin validate plugins/vibe-check` — hooks line shows `command sh ["-c", ... "vibe-check-gitguard","${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"]`, ends `✔ Validation passed`, rc 0.

Re-run on bd6b532c: same hooks line, `✔ Validation passed`, rc 0. Re-run on 1fa057e5 (hooks.json now `exec python3 -E -s -X utf8 "$1" hook`): `✔ Validation passed`, same README advisory. New advisory line (does not change the verdict): the new `plugins/vibe-check/README.md` "has no line that installs vibe-check from a marketplace". Phase 70 expands that README; carried there. The three plugin-directory warnings (no icon; `.DS_Store` and `docs/.DS_Store`, both untracked per `git ls-files`) predate the phase and are not part of a git submission.

## 14. D-03: compatibility need for Python startup settings

No concrete compatibility need for Python startup settings appeared during the phase (no fixture, test or run needed `PYTHONPATH`, `PYTHONSTARTUP`, the user site or any other `PYTHON*` setting to reach a helper or the hook). No compatibility exception was requested, so no backlog item was filed, and unrestricted startup behavior was not restored anywhere. The one user-visible loss (residual 5, `PYTHONUTF8=1`) is recorded as a residual, not as a need.

# Phase 70: Replay and differential vs 2.15.0

- **Candidate commit:** `6c62ced54856c62a6cda54182ea1c121b12a3794` (6c62ced5, branch `feat/v2.16-phase-70`, local HEAD)
- **plugins/vibe-check tree:** `0177b934ae849165a5069855663cfa59bfca8b0e`
- **Re-recorded 2026-12-01 at the final candidate (after owner rulings SA-01/SA-02, plan 70-11):** commit `e9f0007b8f927186b4805ab7210d715654891c6c` (e9f0007b), plugins/vibe-check tree `c3f560640813d853874ceeaee393580caa6763f1`. 70-11 commits: 8b5b983a test(70-11) RED locks, 7f39e843 fix(70-11) SA-01 (printed `✗ Codex failed: <what happened>` without the `(code: timeout)` suffix; saved entry unchanged), e9f0007b fix(70-11) SA-02 (hook refuses a script path that is not absolute). CI run https://github.com/thejuran/vibe-check/actions/runs/46672710147: success on Python 3.11 and 3.14 (each 5572 passed, 2 skipped, 5 deselected, 10327 subtests; skip guard: skipped set matches the recorded 2 on both). Re-run on e9f0007b locally: full suite `pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` 5576 passed, 3 skipped, 10308 subtests, exit 0; replay 170 compared, 0 differing, score.py sha256 unchanged (c6488729...); stdlib gate 37 shipped .py files, no third-party imports; directory validator on a `git archive HEAD plugins/vibe-check` export exit 0, `Validation passed` with the same one icon warning; no tracked file over 262,144 bytes (largest 217071 test_scope_bind_prose.py), 193 tracked files; Phase 66-69 differentials unchanged (only_intended 3/2/7 passed; helper+hook `-k differ` 12 passed, 242 subtests, +1 subtest from the new `relative-script-path-blocked` entry). Two new intended differences (SA-01, SA-02) are listed in 70-REPLAY.md section 4 rows 11 and 12. **The `Re-recorded ... 6413f3a9` line below and every earlier candidate id are history.**
- **(History) Re-recorded 2026-12-01 at the then-final candidate:** commit `6413f3a9adaf11ae33aacc069c78e61e9cff2226`, plugins/vibe-check tree `14ebdd7adabbaf8128187a9654292f980850d1f5`. After 70-10, review fix WR-01 (6413f3a9) changed one README.md sentence and two test files under plugins/vibe-check/scripts (test_codex_fence_python.py docstring, test_readme_setup.py lock assertion), so the tree differs from 0177b934. On 6413f3a9 (per 70-VERIFICATION.md): CI run https://github.com/thejuran/vibe-check/actions/runs/46635865496 success on Python 3.11 and 3.14 (each 5561 passed, 2 skipped, 5 deselected, skip guard matched); local bare `pytest` from the repo root 7493 passed, 3 skipped (same 3 macOS non-UTF-8 folder skips); replay 170 compared, 0 differing; stdlib gate 37 files, no third-party imports; directory validator on a clean `git archive 6413f3a9` export exit 0 with the one icon warning; hook entry run directly: valid script exit 0, missing / 0-byte / directory / empty root / plugin folder removed exit 2. The rows below that name 6c62ced5 / 0177b934 / run 46581958134 are the pre-WR-01 evidence and are kept as history; the IDs above are the candidate.
- **Commit with green CI:** `0352eb53b83245466c79c9dbde54dcc08363f828`. `git rev-parse 0352eb53:plugins/vibe-check` = `0177b934ae849165a5069855663cfa59bfca8b0e`, the same tree id as the candidate's. `git diff --stat 0352eb53 6c62ced5 -- plugins .github README.md` prints nothing. The one commit between them, `6c62ced5` (docs(70-09)), touches `.planning/` only and was not pushed. So the CI result for 0352eb53 applies to the candidate's shipped files: the plugin tree, the workflow and both READMEs are byte-identical.
- **Base:** `d5acc19` (2.15.0, tag v2.15)
- **Branch base:** `db5bbb28206e07cebc944d51fd27370d49a4b0d9`
- **Date:** 2026-12-01
- **Evidence class: OFFLINE.** No model run, no Codex launch or sign-in, no marketplace install and no portal action. Every number below comes from a local run in the main checkout (`/Users/julianamacbook/turingmind-code-review`) at the candidate commit, or from GitHub's offline CI run on 0352eb53 (same tree). Before the runs, `git status --short` listed only ` M .planning/HANDOFF.json`, a pre-existing planning file.
- **Interpreters:** bare `pytest` is pytest 9.0.3 running on Python 3.12.12 (pipx venv). Test subprocesses use the `python3` on PATH, which is Homebrew Python 3.14.5. The phase-start baseline in 70-01 used the same setup.

## 1. Scorer replay

Command: `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/replay-70.md`. `<scratch>` was a `mktemp -d` folder outside the repository. Exit 0.

- runs compared: **170**
- runs differing: **0** (runs differing (allowed): 0)
- score.py sha256 is the same at d5acc19 and at the candidate: `c648872979e9bf3fd5e5f56f64f229de783c8e47258e45651cb5a06742f5e725`

### Untouched helper logic

- `git diff --name-only db5bbb28 HEAD -- plugins/vibe-check/scripts ':!plugins/vibe-check/scripts/test_*.py'` lists only `plugins/vibe-check/scripts/gitguard.py`.
- The gitguard.py change is docstring-only. An AST comparison against db5bbb28, with every module, class and function docstring blanked, printed `gitguard AST equal (docstrings blanked): True`.

## 2. Offline suite, stdlib gate and CI

### Local full suite (candidate 6c62ced5)

Command: `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`. It ran in the background, starting 2026-12-01T05:54:53Z.

- Result: **`5565 passed, 3 skipped, 2 warnings, 10297 subtests passed in 1646.35s (0:27:26)`**, exit 0, with 0 failed and 0 errors.
- Skipped IDs (all with the reason "this filesystem refuses a non-UTF-8 folder name (OSError)"): `test_closeout_fresh.py:1638`, `test_closeout_fresh.py:1630`, `test_scope_trust.py:1204`.
- **Against the phase-start baseline** (70-01, same command, same interpreters: `5425 passed, 3 skipped`): the skipped set is identical, the same three macOS filesystem skips. No test added or renamed in this phase skips. The pass count rose by 140. That is the tests this phase added in 70-02 to 70-09 (fence, Codex outcome and label, hook and description, claims, README setup and per-version skip-guard locks). 70-09's pre-push run at 2b3737d5 gave 5557 passed, and the 70-09 pin commits added 8.
- Wall time was inflated: the targeted runs in sections 1, 3 and 5 ran at the same time.

### Stdlib gate

`python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` printed `37 shipped .py files; third-party imports: none`, exit 0.

### CI on Python 3.11 and 3.14 (from 70-09, commit 0352eb53, same plugins tree)

Run: https://github.com/thejuran/vibe-check/actions/runs/46581958134. Conclusion: success.

| Job | Python | Duration | Offline suite | Skip guard |
|---|---|---|---|---|
| offline (3.11) | 3.11.18 | 7m22s | `5561 passed, 2 skipped, 5 deselected, 2 warnings, 10316 subtests passed in 400.84s (0:06:40)` | `skipped set matches the recorded 2 for Python 3.11` |
| offline (3.14) | 3.14.10 | 10m08s | `5561 passed, 2 skipped, 5 deselected, 2 warnings, 10316 subtests passed in 579.01s (0:09:39)` | `skipped set matches the recorded 2 for Python 3.14` |

Both CI jobs skip the same two tests, each with an approved reason: `test_lanearchive.py::TestSandboxTempRoot::test_real_sandbox_root_tmp_and_private_tmp_forms` and `test_replay.py::TestReconstruction::test_transcript_recovery_covers_survivor_agents`.

**Local comparison, not the CI result:** 70-09's pre-push gate ran the full suite in a 3.11.14 venv and a 3.14.5 venv. Both gave `26 failed, 5557 passed, 3 skipped, 10264 subtests passed`, with identical failing-ID sets and identical skip sets. All 26 failures are the known venv user-site tests in `test_helper_invocation_safe.py` (`CleanEnvDifferential::test_listed_differences_and_no_others`, `FlagMutants::test_mutant_without_dash_s`, `Repro999_43::test_user_site_marker_is_reachable_on_this_interpreter`). They fail because a venv turns off the user site folder, and they pass on a plain `python3`. The Python 3.11 result for this phase is the CI job above. This local venv run is not presented as one.

### Carried from 70-09: unreachable FROZEN_BASE

Phase 69 left `FROZEN_BASE = "7a7bb828"` in `test_helper_invocation_safe.py`. That commit is unreachable on GitHub, so six differential tests failed in every CI run. `main` has been red since the Phase 69 merge `90019f7b` (run 46531815380). Commit `a9044a3e` fixed this by pinning `FROZEN_BASE = "ff91927d"` (the Phase 68 merge on `main`). `git diff --stat ff91927d 7a7bb828 -- plugins/` is empty, so the baseline tree is identical. `main` stays red until Phase 70 merges.

## 3. Earlier differentials unchanged (Phases 66 to 69)

| Phase | Command | Result on the candidate | Earlier record |
|---|---|---|---|
| 66 Finalize | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_closeout_fresh.py -k only_intended` | `3 passed, 89 deselected, 397 subtests passed` | same (69-REPLAY §2) |
| 67 bind | `… test_scope_trust_prose.py -k only_intended` | `2 passed, 63 deselected, 3 subtests passed` | same |
| 68 | `… test_scope_bind_prose.py -k only_intended` | `7 passed, 167 deselected` | same |
| 69 helpers + hook | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_helper_invocation_safe.py plugins/vibe-check/scripts/test_hook_invocation_safe.py -k differ` | `12 passed, 73 deselected, 241 subtests passed` | 12 passed, 64 deselected, 238 subtests (1fa057e5) |

The Phase 69 row has the same 12 differential tests. The deselected count rose because this phase added non-differential tests to the two files (70-02, 70-04). The three extra subtests come from the two listed differences this phase added: `codex-fence-indent-below-3.14` in `CleanEnvDifferential`, exercised in bash and zsh, and `empty-script-blocked` in `HookDifferential`.

**Phase 69 hook differential, 70-04 outcome `OUTCOME: FALLBACK`:** the hook's `LISTED_DIFFERENCES` gained exactly one entry, `empty-script-blocked` (D-14b). It now reads `startup-code`, `missing-script-message`, `python3-missing-notice`, `non-utf8-locale` and `empty-script-blocked`. The four Phase 69 entries are unchanged. `test_listed_differences_and_no_others` passed in both files (3 tests selected by `-k listed_differences`, 3 passed).

## 4. Phase 70 intended differences from 2.15.0

| # | Difference | Plan | Pinning test |
|---|---|---|---|
| 1 | `codex-fence-indent-below-3.14`: below Python 3.14, the 2.15.0 Codex collect fence prints `__CODEX_UNTRANSLATABLE__` for a valid payload. The candidate translates it. On 3.14 the two are identical. In the real 2.15.0 flow the kickoff programs crash first below 3.14, so Codex was skipped before it started (misleading reason) and the collect fence was never reached; README wording corrected in 6413f3a9 (review WR-01). | 70-02 | `test_helper_invocation_safe.py::CleanEnvDifferential::test_listed_differences_and_no_others` (id `codex-fence-indent-below-3.14`), `::test_must_not_differ_from_2_15_0` (version-aware); `test_codex_fence_python.py::FencePrograms::test_every_program_compiles_in_both_copy_forms`, `FenceRuns::test_collect_fence_translates_on_the_path_interpreter` |
| 2 | Codex label "Codex (configured default)" in the disclosure line and the contract; vibe-check passes no `--model` | 70-03 | `test_agent_prompts.py::…::test_label_is_configured_default`, `test_label_regressions_trip`, `test_no_model_override`, `test_model_override_regressions_trip` |
| 3 | A launched-but-unusable Codex pass prints `✗ Codex failed: <what happened> (code: timeout)`. `⊘ Codex skipped` is kept for passes that were never launched. The collect fence prints an extra `CODEX_FAIL` value (cap / exit / no-result / none). Saved state is unchanged. | 70-03 | `test_codex_collect.py::TestCodexCollectExecutable::test_abnormal_exit_is_a_failed_pass` (renamed from `test_abnormal_exit_is_a_timeout_skip`), `test_unreadable_output_joins_then_fails_to_translate`, `test_translate_control_joins_a_clean_payload`; `test_agent_prompts.py::…::test_outcome_forms_hold`, `test_outcome_regressions_trip`, `test_collect_failure_prose_is_not_a_skip`, `test_collect_wait_regressions_trip` |
| 4 | `empty-script-blocked` (FALLBACK, D-14b): when Python is available, a 0-byte `gitguard.py` is blocked with the reinstall line (exit 2). 2.15.0 and the Phase 69 entry let the call through (exit 0). The refusal line now reads "is missing or empty". The other Phase 69 hook differences are unchanged. | 70-04 | `test_hook_invocation_safe.py::HookDifferential::test_listed_differences_and_no_others` (id `empty-script-blocked`); `HookFailClosed::test_live_hook_blocks_every_case`; `test_gitguard.py::TestHooksJson` (14 passed) |
| 5 | hooks.json description qualified (D-14d): "When the plugin is installed correctly …" and "When Python is available and the guard's script is missing …" | 70-04 | `test_gitguard.py::TestHooksJson` description checks, `test_description_mutants_trip` |
| 6 | `--all` estimate output has no dollar bracket. It shows dispatch counts and a time band, and the gate question carries no cost. The cost notes and the architecture doc have no dollar figures or price anchors. | 70-06 | `test_public_claims.py::TestEstimateGate::test_live_gate` (+4 mutants), `TestCostNote::test_live_cost_note`, `TestShippedText::test_no_money_claims`, `TestMoneyMutants` |
| 7 | Root README claims (v2.11 both readings, size disclaimer, usage not measured, Codex label, model families) | 70-07 | `test_public_claims.py::TestReadmeClaims::test_live_readme_holds_every_claim` (+ one mutant per clause) |
| 8 | Standalone plugin README and the shared setup section in both READMEs; tested versions 3.11 and 3.14; D-14c sentence | 70-08 | `test_readme_setup.py` (54 tests: parity, boundary, required/optional, prerequisites, PythonMissing, tested-version, plugin README, FailClosed, hook-doc) |
| 9 | Test-file layout: `test_score.py` and `test_decision_continuity.py` split along whole classes, plus the size lock. No behavior change. | 70-01 | node-ID compare (5,422 IDs, 687 outcomes, OK) in `70-01-SUMMARY.md`; `test_package_limits.py` (6 tests) |
| 10 | CI matrix 3.11 + 3.14 with a skip set per version; 3.11 set pinned from recording run 46578455989 | 70-05, 70-09 | `.github/scripts/test_workflow_shape.py::TestWorkflowText::test_matrix`, `test_left_out_guard.py::TestPerVersionSkipList`, `TestPinnedSkipList311` |
| 11 | SA-01 (owner ruling 2026-12-01): the printed failed line drops the reason-code suffix: `✗ Codex failed: hit the 300 s limit` / `exited with an error` / `no result arrived` / `output unreadable`. Supersedes the printed form in row 3; the saved entry is still status `skipped`, reason `timeout`; `⊘ Codex skipped` lines unchanged; the text still comes only from the collect `case` arms. | 70-11 | `test_agent_prompts.py::TestCodexOutcomeAndLabel::test_outcome_forms_hold`, `test_outcome_regressions_trip` (suffix restored / text replaced, per line), `test_failed_line_has_no_code_suffix`, `test_failed_line_code_suffix_trips` (collect step and contract) |
| 12 | `relative-script-path-blocked` (SA-02, owner ruling 2026-12-01): the hook refuses a script path that does not start with `/` (exit 2, same reinstall line), so a relative path or an unexpanded `${CLAUDE_PLUGIN_ROOT}` never resolves inside the reviewed repository. 2.15.0 and the 70-04 entry ran a script planted at that path (exit 0). Valid absolute script: decisions equal to 2.15.0. | 70-11 | `test_hook_invocation_safe.py::HookDifferential::test_listed_differences_and_no_others` (id `relative-script-path-blocked`), `HookRelativePath` (5 tests), `HookFailClosed::test_mutant_without_absolute_path_test`, `test_mutant_absolute_path_test_accepts_all`, `test_live_hook_blocks_every_case`; `test_gitguard.py::TestHooksJson::test_static_contract`, `test_static_mutant_without_absolute_path_test`, `test_static_mutant_absolute_path_test_accepts_all` |

**Not a difference, recorded as an accepted known limit (D-14c):** if `python3` is missing from PATH, the hook does not block. This holds for 2.15.0 (cannot start), the Phase 69 entry (exit 127) and the candidate (exit 127). See section 6. Pinned by `HookResidual::test_python3_missing_is_non_blocking`.

**No other difference from 2.15.0 was found.** The replay shows 0 differing runs, the four earlier differentials pass unchanged, and both `test_listed_differences_and_no_others` tests fail on any unlisted difference.

## 5. Reproductions and mutants

Phase 70 locks as one run, on the candidate: `pytest -q -p no:cacheprovider -rs test_codex_fence_python.py test_codex_collect.py test_agent_prompts.py test_hook_invocation_safe.py test_public_claims.py test_readme_setup.py test_package_limits.py .github/scripts` gave **`456 passed, 409 subtests passed in 75.11s`**, exit 0. Separately, `test_gitguard.py -k HooksJson` gave `14 passed, 161 deselected, 4 subtests passed`.

Mutant selection across the hook, helper, fence, claims and README lock files (`-k "mutant or Mutants"`): **`115 passed, 257 deselected, 229 subtests passed`**, exit 0.

- **Fence defect, two-sided (70-02):** before the fix, 3.11 printed `IndentationError: unexpected indent` and `__CODEX_UNTRANSLATABLE__` from the real collect fence. After the fix it translates on 3.11, 3.12, 3.13 and 3.14. Mutants: `FencePrograms::test_mutant_without_the_guard_line`, `test_mutant_body_at_list_indent_only`, `test_checker_names_each_failing_form`, `test_program_counts`.
- **Stale label and outcome wording (70-03):** `test_label_regressions_trip` (GPT-5-codex restored, "(configured default)" deleted), `test_outcome_regressions_trip` (one mutant per clause), `test_collect_failure_prose_regressions_trip`, `test_model_override_regressions_trip` (`--model x` appended).
- **Dollar claims (70-06, 70-07):** `TestMoneyMutants::test_each_mutant_is_reported`, `TestEstimateGate::test_rough_cost_restored`, `TestReadmeClaims::test_dollar_range_restored_in_usage_paragraph`, `test_dollar_amount_added`.
- **Per-case hook locks (70-04, FALLBACK)**, run on the candidate with `-rA`:
  - `HookFailClosed::test_live_hook_blocks_every_case` PASSED
  - `HookFailClosed::test_always_allow_mutant` PASSED
  - `HookFailClosed::test_every_named_case_can_trip` PASSED
  - `HookFailClosed::test_mutant_without_size_test` PASSED (reports exactly `script 0 bytes`)
  - `HookFailClosed::test_mutant_without_regular_file_test` PASSED (reports `script path is a directory`)
  - `HookFailClosed::test_mutant_exit_1_on_refusal` PASSED
  - `HookFailClosed::test_mutant_tests_joined_by_or` PASSED
  - valid-script lock: `HookValidScript::test_live_hook_runs_a_valid_script` PASSED, `HookValidScript::test_refusing_mutant_is_reported` PASSED (28 problems on the refusing mutant)
  - Totals: `10 passed, 10 deselected` (including `HookResidual::test_python3_missing_is_non_blocking`).

There is no hook-shape lock for a COMPLIANT form: the outcome was FALLBACK.

## 6. Residuals and carried items (70-04 outcome: FALLBACK)

### Accepted known limit (D-14c)

If `python3` is unavailable on PATH, the safety hook cannot run and tool calls are not blocked.

Measured (70-04-HOOK-DECISION.md line 4): `PYTHON3-MISSING: NOT BLOCKED (F1 form: `sh` starts, `exec python3` fails, exit 127, non-blocking error; measured on the 3.11 and 3.14 runs alike)`. Pinned by `test_hook_invocation_safe.py::HookResidual::test_python3_missing_is_non_blocking` (PASSED on the candidate). The owner accepted it because Python is a documented prerequisite and replacing the launcher is out of scope. It is stated in the shared setup section of both READMEs and in the root README's `#### Checking your Python version` paragraph.

### Scope of the hook locks

When Python is available, the hook blocks in the four tested cases (script missing, script 0 bytes, script path is a directory, plugin root empty). It also blocks in the two related cases, plugin root absent and plugin folder empty. The locks cover those four failure cases. They check the script path, not the script's contents.

### Hook entry versus the portal's documented rule (known risk, D-14 unresolved)

The committed entry is still the Phase 69 `sh -c` form with `$1`, now with one added test: the script must be a regular, non-empty file (D-14b). The portal's documented hook rule lists an inline program as blocking, so portal Validate is expected to object. No form that follows the rule blocks every D-14a case. The closest, C5 (two entries), lets the call through when both scripts are 0 bytes or both are directories. The owner chose in D-14a to keep the Phase 69 form in that case. The D-14 conflict is unresolved, and the owner decides when the portal runs its check.

The 0-byte row, before and after (from 70-04-HOOK-DECISION.md):

| Entry | Python 3.11.14 | Python 3.14.5 |
|---|---|---|
| Phase 69 entry (B2, before this phase), script 0 bytes | exit 0; NOT BLOCKED | exit 0; NOT BLOCKED |
| Committed entry (final table), script 0 bytes | exit 2; BLOCKED | exit 2; BLOCKED |

### Other carried items

- The validator asks for `network.hosts`: "Hosts not read for: hooks (1), commands (2)" and "Hosts not declared: list what these parts reach under \"network.hosts\" in plugin.json". This is advice and is not resolved.
- No icon: the validator warns `ICON_MISSING`. The owner decides before the first portal save, because the icon may become the listing icon only once.
- `main` is red since `90019f7b` until Phase 70 merges (see section 2).
- The Phase 69 residuals stand unchanged: Windows outside Git Bash; `PYTHONPATH` inherited by fix-flow children by design; the interpreter is chosen by the version manager or virtual environment; git and node configuration are trusted; the non-UTF-8 locale `PYTHONUTF8` override; two stop arms name the wrong cause; 999.38 R2-WR-03.

## 7. Live evidence: none run

No live check was run in this phase. The following are pending for Phase 71 or owner authorization:

- portal Validate, including its hook-path check (expected to object to the `sh -c` entry), name availability and security scan
- a marketplace install of the exact candidate and a session relaunch
- live `/review` and `/deep-review` runs showing the new Codex lines (disclosure, `✗ Codex failed`, quiet or prominent rendering) and the `--all` estimate without a dollar bracket
- in-session check that the hook blocks, and what it prints, with the script missing, 0 bytes, a directory, the plugin root empty and the plugin folder removed; and that a correctly installed plugin still lets the main session work
- in-session observation with `python3` off PATH (offline measurement: not blocked)
- a real Codex launch after sign-in

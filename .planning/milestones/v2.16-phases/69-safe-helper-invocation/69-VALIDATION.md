---
phase: 69
slug: safe-helper-invocation
status: complete
nyquist_compliant: true
wave_0_complete: true
created: 2026-11-30
---

# Phase 69 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (CI pins 9.0.3) running unittest-style classes |
| **Config file** | none (CI flags in `.github/workflows/*.yml`) |
| **Quick run command** | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_helper_invocation_safe.py plugins/vibe-check/scripts/test_hook_invocation_safe.py plugins/vibe-check/scripts/test_helper_consumers.py plugins/vibe-check/scripts/test_inline_python_isolated.py plugins/vibe-check/scripts/test_gitguard.py` (a file that its plan has not created yet is left out of the command until then: the hook file arrives in 69-03, the consumers file in 69-05) |
| **Full suite command** | `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` |
| **Estimated runtime** | ~900 seconds (full); quick run well under 120 s |

Baseline: 5317 passed, 3 known macOS skips at `7a7bb828` — executor re-records on the phase branch before the first change.

---

## Sampling Rate

- **After every task commit:** Run quick run command plus any prose test files whose needles changed
- **After every plan wave:** Run full suite command
- **Before `/bm:verify-work`:** Full suite must be green on the main checkout; Linux CI green on the pushed commit
- **Max feedback latency:** ~120 seconds (quick run)

---

## Per-Task Verification Map

Filled by the planner (2026-11-30); the executor sets the final status in 69-06 Task 3. All commands take `-p no:cacheprovider`.

| Task | Wave | Requirement | Behavior | Test Type | Automated Command | Status |
|------|------|-------------|----------|-----------|-------------------|--------|
| 69-01 T1 | 1 | HELP-01, HELP-02 | Suite baseline recorded; R1-R5, config silent arm and C2 reproduce on literal d5acc19 (old side; bash + zsh) | integration | `pytest -q plugins/vibe-check/scripts/test_helper_invocation_safe.py -k "materializer or Repro999_43 or InterpreterFacts"` | ✅ green (15 passed, 78 subtests at bd6b532c, `Repro999_43`, `InterpreterFacts`; baseline 5317/3 skips at a6e848a4) |
| 69-01 T2 | 1 | HELP-01 | Inventory: one finder, pinned per-file and per-target counts, scan self-test; finder flags every 2.15.0 call; hook reader: `flag_problems` empty for the `sh` wrapper shape, non-empty for the 2.15.0 exec form | static lock | `pytest -q plugins/vibe-check/scripts/test_helper_invocation_safe.py -k Inventory` | ✅ green (`Inventory`; 92 calls pinned, 80/80 flagged at d5acc19) |
| 69-02 T1/T2 | 2 | HELP-01 | Every instruction-file call carries `-E -s`; planted PYTHONPATH / user-site markers never run; `-E`, `-s`, `-I` mutants | static + behavioral + mutants | `pytest -q plugins/vibe-check/scripts/test_helper_invocation_safe.py -k "EveryCallCarriesFlags or Planted or FlagMutants"` | ✅ green (`EveryCallCarriesFlags::test_every_instruction_call_carries_the_flags`, `Planted::test_no_marker_through_any_script_with_a_call_site`, `FlagMutants` x4) |
| 69-02 T1/T2 | 2 | HELP-01 | Sibling imports keep working through real fences | behavioral | `pytest -q plugins/vibe-check/scripts/test_helper_invocation_safe.py -k Sibling` | ✅ green (`Sibling`, bash and zsh) |
| 69-02 T1/T2 | 2 | HELP-02 | Tier A: every `$VC_ROOT` call with an empty or stale root refuses in one line, no marker; the table's rows come from the exported selector `tier_a_calls()` (fence and prose calls), which 69-05 imports | behavioral (table) | `pytest -q plugins/vibe-check/scripts/test_helper_invocation_safe.py -k TierA` | ✅ green (`TierA::test_empty_root_refuses_in_the_same_call`, `::test_stale_root_refuses_in_the_same_call`, `::test_selector_is_the_table`; 79 calls) |
| 69-02 T1/T2 | 2 | HELP-02 | Normal `$VC_ROOT` calls unchanged vs d5acc19 in a clean environment (bound-variable fences are compared in 69-04); sample selected by helper identity between the frozen commits d5acc19 and 7a7bb828, so 69-03's gitguard docstring edit cannot move the pin; each sampled pair has a pinned exit code and at least four distinct scripts reach their success arm, with a mutant showing two sides that fail alike are reported; three listed differences only | differential + mutant | `pytest -q plugins/vibe-check/scripts/test_helper_invocation_safe.py -k CleanEnvDifferential` | ✅ green (`CleanEnvDifferential` 5 tests; 37 fences; 3 listed ids) |
| 69-03 T1/T2 | 2 | HELP-01 | Hook argv with planted startup code shows no marker; hook call carries the flags | behavioral + static | `pytest -q plugins/vibe-check/scripts/test_hook_invocation_safe.py -k "HookFlags or HookPlanted"` | ✅ green (`HookFlags::test_hook_call_carries_the_flags`, `HookPlanted::test_no_startup_code_through_the_hook`) |
| 69-03 T1/T2 | 2 | HELP-02 / D-07, D-08 | Hook with empty / missing / stale / directory script: rc 2, one recovery line; unusual plugin paths run nothing | behavioral | `pytest -q plugins/vibe-check/scripts/test_hook_invocation_safe.py -k "HookMissing or HookPathSafety or HookResidual"` | ✅ green (`HookMissing::test_missing_script_blocks_with_recovery`, `HookPathSafety::test_unusual_plugin_paths`, `HookResidual::test_python3_missing_is_non_blocking`); in-session message: manual-only, carried to Phase 71 |
| 69-03 T1/T2 | 2 | HELP-02 / D-09 | Hook decisions identical to d5acc19 (rc, stdout, stderr, block records); three listed differences only | differential | `pytest -q plugins/vibe-check/scripts/test_hook_invocation_safe.py -k HookDifferential` | ✅ green (`HookDifferential::test_must_not_differ_from_2_15_0` 28 cases, `::test_listed_differences_and_no_others` 3 ids) |
| 69-03 T1/T2 | 2 | contract | hooks.json static contract for the wrapper form, one mutant per pin | static + mutants | `pytest -q plugins/vibe-check/scripts/test_gitguard.py -k HooksJson` | ✅ green (`TestHooksJson` static contract + 7 Phase 69 mutants) |
| 69-04 T1/T2 | 3 | HELP-02 | 12 bound-variable calls checked with `[ -f ]` in the same call; empty / unset / missing / directory run nothing; guard refuses, scorer halts, config notice + defaults; mutants | static + behavioral + mutants | `pytest -q plugins/vibe-check/scripts/test_helper_invocation_safe.py -k "BoundVar or ConfigProse"` | ✅ green (`BoundVar`, `BoundVarBehavior`, `ConfigProse`, `BoundVarMutants`) |
| 69-04 T1/T2 | 3 | HELP-02 | All 11 runnable bound-variable sites (guard, config, scorer) unchanged vs d5acc19 with a usable path; seven listed differences only; 69-02's sample holds none of these fences | differential | `pytest -q plugins/vibe-check/scripts/test_helper_invocation_safe.py -k BoundVarDifferential` | ✅ green (`BoundVarDifferential` 4 tests; 11 listed ids, not 7: four more cells really differ, all refuse-and-run-nothing, see 69-REPLAY.md section 7) |
| 69-05 T1 | 4 | HELP-02 / D-06 | Every consumer classified and pinned; branching fences stop without reporting done (and report done with a stand-in helper that passes inline `-c` programs through) | static + behavioral + mutants | `pytest -q plugins/vibe-check/scripts/test_helper_consumers.py -k "D06Classes or D06Branching"` | ✅ green (`D06Classes` x3, `D06Branching` x4; 58 branching fences) |
| 69-05 T2 | 4 | HELP-02 / D-06 | 11 no-branch fences print nothing and change nothing; each degrade ruling proven safe (no kept decision, no Close out write, no trusted made-up range, no start from an unrecorded commit) or turned into a stop; the three prose sites are `informational` rows, exempt from `SAFETY_TESTS`, pinned as exactly those three and each a member of 69-02's `tier_a_calls()` | behavioral + controls | `pytest -q plugins/vibe-check/scripts/test_helper_consumers.py -k "D06NoBranch or D06Safety"` | ✅ green (`D06NoBranch::test_silent_fence_prints_no_result_line`, `D06Safety` x6) |
| 69-05 T3 | 4 | HELP-02 / D-06 | Each silent fence has its stated outcome in the instruction text; one removal mutant per ruling row | static lock + mutants | `pytest -q plugins/vibe-check/scripts/test_helper_consumers.py -k "every_silent_fence_has_its_stated_outcome or removing_each_sentence"` | ✅ green (`D06NoBranch::test_every_silent_fence_has_its_stated_outcome`, `::test_mutant_removing_each_sentence_trips`) |
| 69-06 T1 | 5 | D-10 | README note verbatim in both copies; drop and reword mutants | static + mutants | `pytest -q plugins/vibe-check/scripts/test_helper_invocation_safe.py -k Readme` | ✅ green (`Readme` 7 tests incl. drop and reword mutants per copy) |
| 69-06 T2 | 5 | regression / GATE-07 | Full suite green with the baseline skip set; stdlib gate 37; replay 170/0 vs d5acc19; earlier differentials unchanged | full | `full suite command + replay (see 69-06-PLAN.md interfaces)` | ✅ green (bd6b532c: 5410 passed, 3 baseline skips; stdlib 37; replay 170 compared / 0 differing; Phase 66/67/68 differentials unchanged; see 69-REPLAY.md sections 1, 2, 6). Linux CI on the pushed commit: not yet run |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `plugins/vibe-check/scripts/test_helper_invocation_safe.py` — created by 69-01 (materializer, Repro999_43, inventory); extended by 69-02 (flags, Tier A, planted), 69-04 (bound variables), 69-06 (README lock)
- [x] `plugins/vibe-check/scripts/test_helper_consumers.py` — created by 69-05 (D-06 consumer classifier, branching-fence table, no-branch walk, degrade-safety fixtures, sentence lock); a separate file so the shared module stays readable
- [x] `plugins/vibe-check/scripts/test_hook_invocation_safe.py` — created by 69-03 (hook flags, missing script, path safety, differential); a separate file so the hook plan can run beside 69-02
- [x] Old-side d5acc19 materializer incl. scripts + `hooks/hooks.json`, with blob-identity test
- [x] No framework install needed

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Hook missing-script message seen in a real Claude Code session | HELP-02 / D-07/08 | Needs a live session; Phase 71 owns live checks | Carried to Phase 71 (69-REPLAY.md section 12, item a), with the config notice (b), the new guard commands and scorer stop (c) and the silent-fence sentences (d) |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [ ] Feedback latency < 120s — not met for the whole quick-run command: four of its modules together took 263 s on bd6b532c (Task 1 verify), because the differential classes run real fences under two shells; single-class `-k` runs stay well under 120 s (e.g. `-k Readme` 1.1 s, `-k "Repro999_43 or InterpreterFacts"` 18 s, `-k D06` 22 s). Recorded, not blocking.
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** offline evidence complete on candidate bd6b532c (69-REPLAY.md); every per-task row green; manual-only row carried to Phase 71; Linux CI on the pushed commit still to run before `/bm:verify-work`.

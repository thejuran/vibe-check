---
phase: 69-safe-helper-invocation
plan: 04
subsystem: instruction-files
tags: [same-call-guard, fail-closed, differential, mutants, config-notice]
requires:
  - phase: 69-02
    provides: "-E -s on every helper call; all_calls/Call.unit, PlantedRepo, run_in, materialize_v215, old_fence, old_prose_command, CleanEnvDifferential"
provides:
  - "[ -f \"$VAR\" ] in the same call at all 12 $GUARD_PY/$CONFIG_PY/$SCORE_PY calls"
  - "test_helper_invocation_safe.py: BoundVar, BoundVarBehavior, ConfigProse, BoundVarDifferential, BoundVarMutants; RUNNABLE_BOUND_SITES (11), BOUND_LISTED_DIFFERENCES (11)"
affects: [69-05, 69-06, 71]
tech-stack:
  added: []
  patterns: ["full site x state matrix against literal d5acc19: every cell either equal or a named listed difference"]
key-files:
  created: []
  modified:
    - plugins/vibe-check/scripts/test_helper_invocation_safe.py
    - plugins/vibe-check/phases/review/06-config.md
    - plugins/vibe-check/phases/review/30-collect-score.md
    - "(8 more instruction files, 3 test files; full list below)"
decisions:
  - "Listed differences from 2.15.0 are 11, not the plan's 7: the plan omitted guard-prose-missing, guard-prose-directory, guard-fence-missing and score-missing, which really differ; the test checks every site x state cell both ways"
  - "Prose guard command form: if [ -f \"$GUARD_PY\" ]; then <guard call>; else echo \"vibe-check: guard.py path is empty or missing — path refused\" >&2; false; fi"
  - "Config notice: vibe-check: config.py path is empty or missing — using default settings (stderr, once; the prose makes the model repeat it as message text, no config-health warning)"
metrics:
  duration: "~45 min"
  completed: 2026-11-30
  tasks: 2
  files: 14
---

# Phase 69 Plan 04: Same-call `[ -f ]` check at the bound-variable helper calls Summary

Each of the 12 calls through `$GUARD_PY`, `$CONFIG_PY` or `$SCORE_PY` now checks `[ -f "$VAR" ]` in the same call. An empty, unset, missing or directory path starts no Python, so a repository `__main__.py` never runs. Each consumer keeps its 2.15.0 fallback: the guard refuses, the scorer halts inside the invocation fence, and config uses its defaults and prints one visible notice line.

## Commits

| Gate | Commit | Content |
|------|--------|---------|
| RED | `029b360a` | test(69-04): static lock, behavior matrix, ConfigProse, differential, mutants (test file only) |
| GREEN | `b1262b95` | feat(69-04): 10 instruction files plus needle and digest moves in 3 test files |

RED (observed): `-k "BoundVar or ConfigProse"` gave rc 1 with 199 failed, 12 passed, 138 subtests passed. Every failure was an `AssertionError`, with no import, name or syntax errors. `-k "not BoundVar and not ConfigProse"` gave 38 passed and 799 subtests passed. `git diff --quiet HEAD -- phases agents` returned exit 0. `BoundVar.test_static_mutants`, `test_usable_path_still_works`, `test_covers_every_runnable_bound_site` and `test_clean_env_sample_holds_no_bound_variable_fence` passed on the RED commit.

## Final wording of the new lines

- Guard prose refusal (stderr, rc 1): `vibe-check: guard.py path is empty or missing — path refused` (63 bytes)
- Config notice (stderr, `CONFIG_EXIT=0`): `vibe-check: config.py path is empty or missing — using default settings` (74 bytes)
- Scorer stop in the invocation fence: the existing step-3 line, now `[ -f "$SCORE_PY" ] || { echo "score.py not found under the trusted plugin root (\$VC_ROOT='$VC_ROOT') — scoring cannot run, review HALTED." >&2; exit 1; }`
- Prose guard command (all five sites, each keeping its own `--root`/`--path`): `if [ -f "$GUARD_PY" ]; then python3 -E -s "$GUARD_PY" --root "…" --path "…"; else echo "vibe-check: guard.py path is empty or missing — path refused" >&2; false; fi`
- 06-config.md prose: the discriminant is now "whether the fence printed the notice line". In the notice arm the model must "Print that notice line as message text in the same turn … and emit no config-health warning for it". `NO warning is emitted` was removed. The text now says that an absent `.vibe-check.toml` with a working reader stays silent (zero-config silence, CONFIG-01). The second bullet now starts "The fence printed no notice line (a reader was found and invoked)". The rest of that bullet is unchanged.

## Sites (12)

There are 4 guard fences (`-n` changed to `-f`, with the adjacent comments now saying "or missing"), 5 prose guard commands, the config fence, the config shape description at 06-config.md:27 (covered by the static lock only), and the scorer invocation fence. The step-3 scorer fence also moved to `-f`. Greps: `[ -f "$GUARD_PY" ]` 9, `[ -f "$CONFIG_PY" ]` 2, `[ -f "$SCORE_PY" ]` 2, `[ -n "$(GUARD|CONFIG|SCORE)_PY" ]` 0. `01-bootstrap.md` is byte-identical to 7a7bb828. `ARGS_READ=1` count in 06-config.md is 2, unchanged.

## Listed differences from 2.15.0 (BoundVarDifferential, clean env: no PYTHONPATH and a HOME with no user site)

`test_listed_differences_and_no_others` runs the full matrix: 11 sites x 4 states (empty, unset, missing, directory) x bash and zsh. Each side runs its literal text in the same planted repo. A cell with no listed id must be equal (markers, rc, stdout, stderr after replacing the plugin root with one token). A listed cell must differ in the named way. Every id must be exercised. An unset variable shares the `empty` id. `test_must_not_differ_from_2_15_0` covers usable paths on all 11 sites. Guard sites run with both an inside path and `../outside`. Both tests pass.

| Id | Sites | 2.15.0 | Now |
|----|-------|--------|-----|
| guard-prose-empty | 5 prose | rc 0, MAIN_RAN (read as "contained") | rc 1, one refusal line, no marker |
| guard-prose-missing | 5 prose | rc 2, Python's `can't open file` | rc 1, one refusal line |
| guard-prose-directory | 5 prose | rc 0, MAIN_RAN | rc 1, one refusal line |
| guard-fence-missing | 00-scope, 00-scope-all, fix sibling | refusal arm plus Python's line | refusal arm only, same rc |
| guard-fence-directory | same three | runs `__main__.py`, no refusal | refusal arm, no marker |
| score-empty | scorer | rc 0, empty SCORED, MAIN_RAN | exit 1, one halt line, SCORED never assigned |
| score-missing | scorer | rc 0, SCORE_EXIT=2, Python's line | exit 1, halt line |
| score-directory | scorer | rc 0, MAIN_RAN | exit 1, halt line |
| config-empty-notice | config | silent, defaults | one notice line, defaults |
| config-missing | config | Python's line, CONFIG_EXIT=2 | notice, CONFIG_EXIT=0 |
| config-directory | config | MAIN_RAN, CONFIG_EXIT=0 | notice, no marker |

Cells that must not differ include the guard fences with an empty or unset path (2.15.0's `-n` already refused) and the agents/fix.md step-0 fence in every state, because it rebinds `GUARD_PY` with its own `[ -f ]`.

Fence text changed since 2.15.0 (`CHANGED_SINCE_V215`, per 68-REPLAY.md item 2): the config fence's `ARGS_READ=1` line is dropped from the comparison. Both sides get the same `ARGUMENTS`: the env on the old side, the here-document on the new side. The 00-scope-all.md `NARROW="<narrow>"` line gets the same value as the old side's `NARROW` env, and the full output is compared.

Coverage split with 69-02: `test_clean_env_sample_holds_no_bound_variable_fence` passes. `git diff f9a773f3 HEAD` of the test file removes no lines, so the `DIFF_ROWS` pin is unchanged.

## Mutants

- Static (synthetic units): `-f` turned into `-n`, the check removed, a check on another variable, and the check placed after the call each give exactly one problem.
- Behavioral, from each live unit: `-f` turned into `-n` with the directory state shows `MAIN_RAN` at 10 sites. At the fix.md step-0 fence, the in-fence rebind empties `GUARD_PY` first, so the test asserts no marker there and asserts that the static lock reports the mutant. Removing the check (`[ -f "$VAR" ]` replaced by `true`) with the empty state shows `MAIN_RAN` at all 11 sites.
- ConfigProse: dropping the sentence, re-adding "NO warning is emitted", and changing "no config-health warning" to "a config-health warning" each trip `config_prose_problems`.

## Needle edits (GREEN commit)

| Test file | Edit |
|-----------|------|
| test_cross_call_vars.py:786 | split needle `if [ -f "$CONFIG_PY" ]` |
| test_fix_loop_card.py | `FIX_MD_SHA256` re-pinned to `15d99548…`. With `-f` turned back into `-n` and "or missing" removed from the step-0 comment, the file hashes to the old pin `6693bdd4…` (checked). |
| test_finalize_card.py | `FILL_RULES_SHA256` re-pinned to `2d6677b0…`. With the `if [ -f ]…fi` wrapper removed, the fill-rules text hashes to the old pin `39e95617…` (checked). |

Deliberately unchanged: test_resolver.py (its `python3 -E -s "$GUARD_PY" --root "$GREPO"` count is still 2, and nothing pins `[ -n ]`). test_pasted_name_guard.py (its `python3 -E -s "$GUARD_PY" --root "$PWD/.planning"` needle still matches). test_scope_bind_prose.py (its config-fence runner with `CONFIG_PY=""` passes with the notice on stderr). test_config.py ("zero-config silence" refers to an absent `.vibe-check.toml`, which is unaffected). The frozen `OLD_*` constants were not touched.

## Byte counts (10 instruction files)

| File | Before | After | Delta |
|------|-------:|------:|------:|
| agents/codex-adversarial.md | 26799 | 26918 | +119 |
| agents/fix.md | 25788 | 25799 | +11 |
| phases/deep-review/01d-coverage.md | 26036 | 26155 | +119 |
| phases/review/00-scope-all.md | 21344 | 21355 | +11 |
| phases/review/00-scope.md | 27530 | 27541 | +11 |
| phases/review/05-state.md | 33089 | 33208 | +119 |
| phases/review/06-config.md | 16499 | 17001 | +502 |
| phases/review/30-collect-score.md | 50048 | 50331 | +283 |
| phases/review/50-fix-loop.md | 63297 | 63416 | +119 |
| phases/shared/90-finalize.md | 51983 | 52102 | +119 |
| **Total** | 342413 | 343826 | **+1413** |

## Verification (run, observed)

- Task 2 verify command: pytest on the six named files gave 456 passed and 2240 subtests passed (rc 0). The `[ -n ]` grep returned 0. `git diff --quiet 7a7bb828 -- 01-bootstrap.md` returned exit 0. All three checks passed (REST_RC=0).
- test_helper_invocation_safe.py alone: 55 passed, 1178 subtests passed.
- test_fix_loop_card.py + test_finalize_card.py: 257 passed.
- `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` printed `37 shipped .py files; third-party imports: none`.
- Full suite (main checkout, GREEN tree before commit, `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`): **5386 passed, 3 skipped, 2 warnings, 9849 subtests passed in 1102.60s**, rc 0, 0 failed. The skip set is the same three non-UTF-8 folder probes (test_closeout_fresh.py:1630, :1638; test_scope_trust.py:1204).
- Not checked here: whether the model shows the config notice and runs the new prose guard command in a live session. This is pending for Phase 71 (69-06).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The listed-difference set was incomplete**
- **Found during:** Task 1
- **Issue:** The plan's seven ids leave out four cells that really differ from 2.15.0. A missing path at the prose guard sites gives Python's rc 2 before and rc 1 with the vibe-check line now. A directory at the prose guard sites runs `__main__.py` before and refuses now. A missing path at the guard fences adds Python's line to the refusal before and not now. A missing path at the scorer gives SCORE_EXIT=2 before and halts now. A "no others" test with only seven ids would be false.
- **Fix:** `BOUND_LISTED_DIFFERENCES` holds 11 ids. Every site x state cell is checked: equal, or different in the named way.
- **Cost if wrong:** If the owner reads "exactly seven" as a requirement, the four extra ids need explicit sign-off. All four are the intended HELP-02 behavior (refuse in the same call, nothing run).
- **Files modified:** test_helper_invocation_safe.py
- **Commit:** 029b360a

**2. [Rule 3 - Blocking] Differential and usable-path fixtures**
- **Found during:** Task 1
- **Issue:** On the old side, the fake HOME's user-site `usercustomize.py` ran, which is not a site difference. The 00-scope.md guard's root `.planning` must exist. The fix.md sibling fence reads `$GREPO` from the step-0 fence.
- **Fix:** The clean differential uses a HOME with no user site. Runs create `<repo>/.planning`. The environment sets `GREPO`.
- **Cost if wrong:** None for the verdicts. The sibling-fence variable carry is logged as a deferred item.
- **Commit:** 029b360a

**3. [Rule 3 - Blocking] Two digest pins re-pinned**
- FIX_MD_SHA256 and FILL_RULES_SHA256, as the 69-02 note anticipated. Each new text, with this plan's change removed, hashes to the old pin. Commit b1262b95.

## Assumption Drift (advisory)

**1. The fix.md step-0 fence is driven through the plugin root**
- **Found during:** Task 1
- **Planned:** Four states of `$GUARD_PY` at every site. The `-n` mutant with the directory state was expected to show `MAIN_RAN` at every live unit.
- **Actual:** The step-0 fence rebinds `GUARD_PY` from `CLAUDE_PLUGIN_ROOT` with `[ -f ]`. Its states are set through the plugin root, and an inherited `GUARD_PY` names the planted directory. The directory `-n` mutant cannot run `__main__.py` there, so the static lock covers that one mutant. This matches 69-01 drift #1.
- **Cost if wrong:** Low. The removed-check mutant does trip at this site.

**2. Sibling-fence refusal line**
- **Planned:** "sites 3 and 4: the `step 0 refused` line".
- **Actual:** Site 4's own line is "sibling path refused"; each fence is checked against its own line.

## Deferred

The agents/fix.md sibling fence relies on `$GUARD_PY` and `$GREPO` bound in an earlier Bash call. It fails closed, so it is safe, but a sibling found after step 0 is always recorded errored. Logged in `deferred-items.md`.

## Known Stubs

None.

## Threat Flags

None. T-69-17..22 mitigations are implemented and tested as listed.

## TDD Gate Compliance

RED `test(69-04)` 029b360a precedes GREEN `feat(69-04)` b1262b95. No refactor commit.

## Self-Check: PASSED

- FOUND: plugins/vibe-check/scripts/test_helper_invocation_safe.py (55 tests)
- FOUND: commits 029b360a, b1262b95
- The GREEN commit touches 13 files, all in files_modified, with no deletions

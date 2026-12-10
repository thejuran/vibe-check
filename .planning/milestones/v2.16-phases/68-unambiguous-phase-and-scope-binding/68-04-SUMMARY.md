---
phase: 68-unambiguous-phase-and-scope-binding
plan: 04
subsystem: review-scope
tags: [typed-arguments, normalizer, command-injection, 999.48, OQ-1]
requires: ["68-02"]
provides:
  - "00-scope.md normalizer fence reads the typed arguments from a quoted here-document (VC_TYPED_ARGS_5e1b); a line break halts with one 'Review halted' line"
  - "06-config.md Phase 0.6 flag fence reads them the same way and prints ARGS_READ=1 so a silent fence is detectable"
  - "test_scope_bind_prose.py: paste_old/paste_new, run_typed, typed_workdir, parity_rows, TypedArguments, TypedArgumentsMutants; SILENT_FENCE_SITES gains FINALIZE_MODE= and ARGS_READ=1 rows"
  - "test_scope_args.py: with_typed_arguments, env_without_arguments (runners fill the placeholder line)"
affects: [68-06, 68-07, 68-10]
tech-stack:
  added: []
  patterns:
    - "typed text enters a fence only as the body of a quoted here-document read at statement level (never inside $( ... ), never inside quotes)"
key-files:
  created: []
  modified:
    - plugins/vibe-check/phases/review/00-scope.md
    - plugins/vibe-check/phases/review/06-config.md
    - plugins/vibe-check/scripts/test_scope_bind_prose.py
    - plugins/vibe-check/scripts/test_scope_args.py
    - plugins/vibe-check/scripts/test_cross_call_vars.py
decisions:
  - "Three here-document mutants renamed test_mutant_typed_args_* so the plan's `-k typed_args` acceptance selector reaches them"
  - "68-02's silent-fence mutant now evaluates the whole phases/ text set (the new 06-config row would otherwise report 'file not found')"
metrics:
  duration: "~30 min"
  completed: 2026-11-29
  tasks: 2
  files: 5
---

# Phase 68 Plan 04: Typed arguments through a quoted here-document Summary

The two fences that first see the typed arguments (the `$SCOPE_ARGS` normalizer in `00-scope.md` and the Phase 0.6 flag fence in `06-config.md`) now read them from a quoted here-document. On the literal 2.15.0 fences, `main..$(touch PWNED)`, a backtick payload and a quote-break payload each create the marker file. On the candidate they create nothing and arrive unchanged in `$ARGUMENTS`. A line break halts the fence, and every invocation in `test_scope_args.py`'s tables resolves exactly as on 2.15.0 under bash and zsh.

## Commits

| Task | Commit | Subject |
|------|--------|---------|
| 1 (RED) | fbe74e57 | test(68-04): typed arguments run a payload on the 2.15.0 fences; candidate RED |
| 2 (GREEN) | c6c8ac39 | feat(68-04): typed arguments reach Phase 0 and Phase 0.6 only through a quoted here-document |

## RED evidence (Task 1)

On fbe74e57:
- `-k repro_typed_args`: 2 passed, 6 subtests. Both old fences create the marker for all three payloads.
- `-k "typed_args_candidate or typed_args_line_break or typed_args_parity"`: exit 1, 142 subtest failures, 426 `AssertionError` lines, 0 import/name/syntax errors. The plan's verify chain printed `VERIFY=0`. Every failure came from `paste_new` finding no `<typed arguments>` line.
- No prose file and no test_scope_args.py change in that commit.

## Runner helpers changed (before -> after)

- **test_scope_args.py** `scope_args`, `finalize_mode` and `carrier_flag`:
  - Before: `env=dict(os.environ, ARGUMENTS=arguments)`.
  - After: the first statement is `block = with_typed_arguments(block, arguments)`, which replaces the one `<typed arguments>` line, and the env is `env=env_without_arguments()`.
  - Two module helpers were added: `with_typed_arguments` and `env_without_arguments`.
  - No table, needle, expected value, assertion or test body changed. The acceptance grep for removed `assert|_CASES|NEEDLE|EXPECTED` lines prints 0.
  - test_fix_loop_card.py imports these three runners, so it follows automatically with no edit.
- **test_cross_call_vars.py** `TestRepro63.config_pair` (x4/x5/x6):
  - Before: `b.replace('"$ARGUMENTS"', self.CONFIG_ARGS)`, then `assertTrue(any(CONFIG_ARGS in b ...) or needle.startswith("CONFIG_REPO_ROOT"))`.
  - After: `b.replace(self.TYPED_LINE, self.CONFIG_TYPED)`, which fills the placeholder line with `--min-confidence 45 --codex off`. Two asserts follow: the live fence holds the placeholder, and no filled fence still holds it.
  - The now-unused `CONFIG_ARGS` constant was removed. The x4/x5/x6 expected values are unchanged.
- **test_cross_call_vars.py** `test_x4_x6_settings_reads_split_back_out_trip`:
  - Before: anchor `head = "```bash\nCONFIG_REPO_ROOT="`.
  - After: `head = "\nCONFIG_REPO_ROOT=$(git rev-parse"`. The fence no longer starts with that line.
  - The split point and assertions are unchanged. The x4 (`CODEX_FLAG_VAL=$(printf`) and x6 (`MIN_CONFIDENCE_FLAG_VAL=$(printf`) anchors are byte-identical.
- No runner needed the `ARGS_READ=1` drop. No existing helper compares the 06-config fence's whole output; `config_values` filters on `CONFIG_JSON=`.
- test_fix_loop_card.py and test_pause_batching.py mention `$ARGUMENTS` in text only, so they needed no change.

## Parity with 2.15.0

`test_typed_args_parity_with_2_15_0` uses `parity_rows()`, which collects 61 distinct rows from these test_scope_args tables and inputs:
- FINALIZE_CASES, WHOLE_TOKEN_NEGATIVES, REGRESSION_CASES
- INVARIANCE_BASES with their `--finalize` suffix and prefix forms
- CARRIER_CASES, CARRIER_NEGATIVES
- R1_INPUT, CARRIER_SANDBOX_INPUT, MARKER

Each row ran on /bin/bash (61) and /bin/zsh (61). For every one, (rc, SCOPE_ARGS, FINALIZE_MODE, CLOSE_OUT_AFTER_RERUN) is identical between the d5acc19 fence (ARGUMENTS in the environment) and the candidate fence (the NEW paste model). Every old run exits 0.

## Mutant table

Each mutant first shows that the live fence passes the same check.

| Mutant test | Change | What trips |
|-------------|--------|------------|
| test_mutant_typed_args_heredoc_delimiter_unquoted_trips (normalizer, config) | `<<'VC_TYPED_ARGS_5e1b'` -> `<<VC_TYPED_ARGS_5e1b` | `main..$(touch PWNED)` creates the marker |
| test_mutant_typed_args_heredoc_lines_removed_trips (normalizer, config) | the five here-document lines removed, OLD paste model applied | the marker is created |
| test_mutant_typed_args_line_break_refusal_removed_trips (normalizer, config) | the `case` line removed | the two-line body exits 0 and prints one `FINALIZE_MODE=` / `ARGS_READ=` line (live: rc 1, no line, "Review halted") |
| test_mutant_typed_args_silent_fence_stop_sentence_removed_trips (per site) | that site's STOP sentence removed | silent_fence_problems reports exactly that site; the 68-02 `PHASE_DIR=` site is not reported |
| test_environment_arguments_no_longer_reach_the_fence (test_scope_args.py, new) | ARGUMENTS=--finalize in the environment, empty typed line | prints FINALIZE_MODE=0 (the 2.15.0 fence would print 1) |

## Verification run

- Task 2 verify step 1 (the plan's 7 modules): 353 passed, 988 subtests, exit 0.
- Task 2 verify step 2 ran under `bash -s` on every module the grep lists (9 modules: test_batchsnap, test_cross_call_vars, test_diff_ranges, test_fix_loop_card, test_footprint, test_pasted_name_guard, test_scope_args, test_tracecheck, test_scope_bind_prose). Result: 608 passed, 1029 subtests, no skip, exit 0.
- `-k typed_args`: 11 tests selected and passed, including the 4 mutant tests.
- `-k heredoc_fence_lines`: 1 passed. 68-02's tree-wide column lock now covers 3 openers.
- test_scope_args.py: 44 tests (43 before, plus 1).
- Acceptance greps:
  - `printf 'ARGS_READ=1` count in 06-config.md: 1
  - STOP sentences: 1 in 06-config.md and 1 in 00-scope.md
  - `^VC_TYPED_ARGS_5e1b$`: 1 per file
  - `VC_TYPED_ARGS_5e1b`: 2 per file
  - `git diff d5acc19` removed-normalizer-line count: 0
  - `git diff --stat HEAD~2` on scope_bind.py and review_archive.py: empty
- test_footprint.py passed with no pin change.
- I did not run the full suite in this plan. 68-05, in the same wave, runs after this plan, and the wave-end full-suite gate belongs there.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] 68-02 silent-fence mutant evaluated a one-file dict**
- **Found during:** Task 2
- **Issue:** `test_mutant_silent_fence_stop_sentence_removed_trips` called `silent_fence_problems({SCOPE_REL: text})` with the default sites. The new 06-config.md row would have reported "file not found", so the baseline would no longer be `[]`.
- **Fix:** The test now runs on `phases_texts()`, with only 00-scope.md mutated. Its assertions (baseline `[]`, exactly 1 problem) are unchanged.
- **Cost if wrong:** low. The lock is stricter, because it now checks every site.
- **Commit:** c6c8ac39

**2. [Rule 3 - Blocking] test_x4_x6 mutant anchor**
- The fence no longer begins with `CONFIG_REPO_ROOT=`, so `text.index` raised `ValueError`. The anchor moved to `\nCONFIG_REPO_ROOT=$(git rev-parse`; details are under "Runner helpers changed".
- **Cost if wrong:** none. The split point and assertions are the same.

**3. [Rule 1 - Test runner] config_pair used the OLD paste model**
- It still passed after GREEN, because `"$ARGUMENTS"` survives in the fence. But it tested the unsafe fill and left the placeholder literal in the body.
- It now fills the placeholder; see "Runner helpers changed".
- **Cost if wrong:** none. The x4/x5/x6 values are unchanged.

### Interpretations recorded
- **Runner name:** The plan's `run_shell(script, cwd, shell)` would have clashed with 68-02's existing `run_shell(shell, script, cwd)`, so I added `run_typed(script, cwd, shell, arguments=None)`. It sets CONFIG_PY to empty and passes ARGUMENTS only when the parity test's old side asks for it.
- **Mutant names:** The plan named three mutants `test_mutant_heredoc_*` / `test_mutant_line_break_*`, but its acceptance requires `-k typed_args` to select them. I named them `test_mutant_typed_args_*`, which keeps the plan's suffixes.
- **Extra line-break row:** The line-break test also covers a trailing `\r` body. It asserts empty stdout, which is stronger than "no FINALIZE_MODE= line", and covers both fences under both shells.

## Assumption Drift (advisory)

None material.

## Known Stubs

None in this plan. The range and PR helpers are still not wired into the prose; 68-06 does that.

## Threat Flags

None beyond the register:
- **T-68-14 and T-68-15:** mitigated and tested, including both mutants.
- **T-68-16** (a typed line equal to the delimiter): the multi-line refusal plus prose rule are in place. The residual case, where the model ignores the prose, is carried to the Phase 71 live check as planned.
- **T-68-17:** no here-document sits inside `$( ... )`.

## TDD Gate Compliance

RED `test(68-04)` fbe74e57 precedes GREEN `feat(68-04)` c6c8ac39.

## Self-Check: PASSED

The 5 modified files and 68-04-SUMMARY.md are present. Commits fbe74e57 and c6c8ac39 are present, and neither deletes a file.

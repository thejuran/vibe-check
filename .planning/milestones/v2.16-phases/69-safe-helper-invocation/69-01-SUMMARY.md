---
phase: 69-safe-helper-invocation
plan: 01
subsystem: testing
tags: [reproduce-first, inventory, differential, python-startup]
requires: []
provides:
  - "test_helper_invocation_safe.py: d5acc19 materializer with blob-identity proof, PlantedRepo fixture, bash/zsh runner, hook argv spawner"
  - "Repro999_43 (R1-R5, silent config arm, C1) and InterpreterFacts (C2) on literal 2.15.0 text"
  - "Invocation inventory: helper_calls / hook_python_call / all_calls / flag_problems with EXPECTED_COUNTS, EXPECTED_TARGETS, EXPECTED_PROSE_CALLS pins"
affects: [69-02, 69-03, 69-04, 69-05, 69-06]
tech-stack:
  added: []
  patterns: ["planted-marker repo with fake HOME user site", "one finder over fences, prose spans and hooks.json (exec and sh-wrapper shapes)"]
key-files:
  created:
    - plugins/vibe-check/scripts/test_helper_invocation_safe.py
  modified: []
decisions:
  - "Per-file pins count calls, not lines: four lines hold two calls each, so per-file numbers exceed the research's line-based table by one at 50-fix-loop.md, 05-state.md, agents/fix.md and 10-triage.md; the target totals (79/9/2/1 + hook) match exactly"
  - "agents/fix.md step-0 fence is not an R3b site: it rebinds GUARD_PY in the same fence with [ -f ], so a directory cannot reach python3 there; pinned as test_fix_step0_fence_rebinds_guard_with_dash_f instead"
  - "Calls inside non-Bash fences are kind prose (plan rule: fence only for Bash fences); none exist in the live tree today"
metrics:
  duration: "15 min"
  completed: 2026-11-30
  tasks: 2
  files: 1
---

# Phase 69 Plan 01: Reproduce 999.43 and inventory helper invocations Summary

One new test module reproduces both 999.43 leads on the literal d5acc19 command forms under bash and zsh, and pins every helper and hook invocation (92 calls) with a finder that flags all 80 calls of 2.15.0 as unsafe to start.

## Baseline (taken before the first file was created)

- Head: `a6e848a40a2545313e47feb203b3def41f428b8b` (feat/v2.16-phase-69; the plan-record commit on top of the research's 7a7bb828 base, docs only). `git status --porcelain` listed only `.planning/` files.
- Command: `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` from the main checkout.
- Last summary line: `5317 passed, 3 skipped, 2 warnings, 8625 subtests passed in 881.47s (0:14:41)`, exit 0. Matches the reference figure (5317 passed, 3 skipped).
- Skip list (the known non-UTF-8 folder probes that only run on Linux):
  - `test_closeout_fresh.py:1638` this filesystem refuses a non-UTF-8 folder name (OSError)
  - `test_closeout_fresh.py:1630` same
  - `test_scope_trust.py:1204` same

## What was built

`plugins/vibe-check/scripts/test_helper_invocation_safe.py` (1022 lines, 30 tests, 265 subtests; nothing shipped changed).

### Task 1: materializer, planted repo, reproductions (commit 59ada960)

- `materialize_v215` writes 47 files (13 instruction/hook files + 34 helpers from `git ls-tree --full-tree d5acc19`) as raw bytes; `test_materializer_is_literal_d5acc19` compares `git rev-parse d5acc19:<path>` with `git hash-object --no-filters` for each of the 47.
- `PlantedRepo`: repo at `<case tmp>/c/repo` with `sitecustomize.py`, `usercustomize.py`, `__main__.py`; fake HOME whose user site (`site.getusersitepackages()` under that HOME, on this machine `<home>/Library/Python/3.14/lib/python/site-packages`) holds a second `usercustomize.py`. Each module only creates an empty marker file in `marker_dir`.
- Observed (all under `/bin/bash` and `/bin/zsh -f` where a shell is involved):

| Case | Old form | Observed |
|------|----------|----------|
| R1 | 05-state-all.md statepath fence, `PYTHONPATH=.` | rc 0, `STATE_FILE=` printed, SITECUSTOMIZE_RAN |
| C1 (fence) | same fence, ` -E -s` after `python3` on the statepath line | rc 0, `STATE_FILE=` printed, no marker |
| R2 | 30-collect-score.md scorer fence, `SCORE_PY=""` | MAIN_RAN, `SCORE_EXIT=0`, `SCORED` empty; control with real score.py: no MAIN_RAN |
| R3 | five prose guard commands (90-finalize, 05-state, 50-fix-loop, 01d-coverage, codex-adversarial), `GUARD_PY=""` | MAIN_RAN, `GUARD_RC=0` (read as "contained"); control with real guard.py: rc 0, no MAIN_RAN |
| R3b | 00-scope.md, 00-scope-all.md, agents/fix.md sibling fence, `GUARD_PY=<repo dir>` | rc 0, MAIN_RAN, no refusal; control `GUARD_PY=""`: refusal printed, nothing ran |
| fix.md step 0 | `CLAUDE_PLUGIN_ROOT=<root whose scripts/guard.py is a directory>`, `GUARD_PY=<repo dir>` | `step 0 refused`, nothing ran (the in-fence `[ -f ]` rebind protects it) |
| R4 | hooks.json exec argv `python3 <old root>/scripts/gitguard.py hook`, cwd = repo | rc 0, SITECUSTOMIZE_RAN |
| C1 (hook) | same argv with `-E -s` | rc 0, no marker |
| R5 | hook argv with empty plugin root | rc 2, stderr `can't open file '/scripts/gitguard.py'`, no `vibe-check@thejuran`, no `separate terminal` |
| config | 06-config.md fence, `CONFIG_PY=""` | rc 0, no line naming config.py; control with a missing path: Python's line naming config.py appears |
| user site | `python3 -E statepath.py` vs `-E -s` | USERCUSTOMIZE_SITE_RAN only without `-s` (the `-s` mutant in 69-02 can see) |
| C2 | `python3 -E -s ""`, `-I ""`, `-P ""` (3.14 here) | MAIN_RAN each time |

### Task 2: inventory (commit 3052cd10)

`helper_calls` (command word with the inline-check prefix rule, options incl. `-X`/`-W` values and backslash-newlines, operand = `.py` word or a bound variable), `hook_python_call` (exec form and `sh -c` wrapper with `"$N"` -> `args[2+N]`), `all_calls` (over `tipi.instruction_files()` minus `RECORD_DIRS = ("docs",)`), `flag_problems` (one line per call: lacks E, lacks s, has I/P, relative operand, OTHER operand).

## Finder totals vs research

| Target | Research | Finder |
|--------|---------:|-------:|
| `$VC_ROOT/scripts/*.py` | 79 | 79 |
| `$GUARD_PY` | 9 | 9 |
| `$CONFIG_PY` | 2 | 2 |
| `$SCORE_PY` | 1 | 1 |
| hook | 1 | 1 |
| OTHER | — | 0 |
| **Total** | 91 + hook | 92 |

Prose calls: 9, the same nine sites the research lists (3 VC_ROOT, 5 GUARD_PY, 1 CONFIG_PY). Per-script counts match the research list exactly.

Per-file differences against the research's per-file table (which counted lines): the finder counts calls, and four lines hold two calls:
- `phases/review/50-fix-loop.md:354` fixstage.py && fixcheck.py -> 20 (research 19)
- `phases/review/05-state.md:178` gitsnap.py && gitguard.py -> 11 (research 10)
- `agents/fix.md:93` fixstage.py && fixcheck.py -> 9 (research 8)
- `phases/review/10-triage.md:10` gitsnap.py && gitguard.py -> 2 (research grouped it as "1 each", noting the line holds 2)
Every other file matches. Each site above was checked by eye against the file.

At d5acc19 the finder sees 80 calls (Phase 68 added the rest) and `flag_problems` returns 80 problems: every 2.15.0 call is flagged.

## Hand checks

- C1 mutants: with `with_flags` patched to the identity (` -E -s` removed from the fence control), `test_control_c1_statepath_fence_with_flags_runs_nothing` fails twice (bash and zsh). With `-E`/`-s` stripped from the hook argv, `test_control_c1_hook_argv_with_flags_runs_nothing` fails once.
- Pin can trip: deleting line 27 (the first call) from a scratch copy of 50-fix-loop.md's text drops the finder's count from 20 to 19 (pin 20).
- Hook contract for 69-03: `test_hook_reader_handles_both_shapes` shows `flag_problems` empty for the synthetic `sh -c 'exec python3 -E -s "$1" hook' vibe-check-gitguard ${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py` and exactly one problem for the 2.15.0 exec form; the three wrapper mutants (no `-E`, no `-s`, relative `scripts/gitguard.py`) give exactly one problem each.

## Verification (run, observed)

- Task 1 verify: `pytest ... -k "materializer or Repro999_43 or InterpreterFacts"` -> 14 passed, 78 subtests passed; no `expectedFailure`/`skipTest`/skip marker; `git diff --quiet HEAD -- phases agents hooks` exit 0.
- Task 2 verify: `pytest ... test_helper_invocation_safe.py test_inline_python_isolated.py` -> 30 passed, 265 subtests passed; stdlib gate prints `37 shipped .py files; third-party imports: none`.
- `git show --stat` of both commits names only `test_helper_invocation_safe.py`.

## Exported names (for 69-02..69-06)

`V215_FILES`, `V215_SCRIPTS`, `V215_INSTRUCTIONS`, `materialize_v215(case)`, `old_fence(root, rel, needle)`, `old_prose_command(root, rel, needle)`, `PlantedRepo` (`repo`, `home`, `marker_dir`, `tmpdir`, `user_site`; `seen()`, `reset()`, `env(extra=None)`), `SHELLS`, `run_in(shell, script, cwd, env)`, `HOOK_REL`, `hook_argv(hooks_json_path, root)`, `spawn_hook(argv, payload, cwd, env)`, `Call` (`rel`, `line`, `interpreter`, `options`, `operand`, `kind`, `unit`), `helper_calls(text, rel)`, `hook_python_call(text)`, `all_calls()`, `flag_problems(calls)`, `EXPECTED_COUNTS`, `EXPECTED_TARGETS`, `EXPECTED_PROSE_CALLS`. Also: `OLD_*` needles, `OLD_PROSE_GUARD_FILES`, marker names (`SITECUSTOMIZE_RAN`, `USERCUSTOMIZE_PATH_RAN`, `USERCUSTOMIZE_SITE_RAN`, `MAIN_RAN`), `with_flags`, `inline_spans`, `fence_lines`, `instruction_files`, `calls_in(texts)`, `v215_instruction_texts()`, `target_class`, `target_name`, `RECORD_DIRS`, `HOOK_OPERAND`, `wrapper_hooks_json`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `git ls-tree` listed nothing from the scripts folder**
- **Found during:** Task 1 (first run: 19 failures, scripts missing from the old root)
- **Issue:** `git ls-tree` path arguments are relative to the working directory (`scripts/`), so the listing was empty.
- **Fix:** added `--full-tree`; the pinned count of 34 now guards against an empty listing.
- **Cost if wrong:** none beyond this module; the blob-identity test would fail on any wrong listing.
- **Files modified:** test_helper_invocation_safe.py
- **Commit:** 59ada960

## Assumption Drift (advisory)

**1. R3b covers three fence sites, not four**
- **Found during:** Task 1
- **Planned:** R3b on 00-scope.md, 00-scope-all.md and agents/fix.md x2.
- **Actual:** agents/fix.md's step-0 fence binds `GUARD_PY` itself with `[ -f "$VC_ROOT/scripts/guard.py" ]` in the same fence, so neither an inherited `GUARD_PY` nor a plugin root whose `guard.py` is a directory reaches `python3`. R3b reproduces on the other three sites (bash and zsh); the step-0 fence is pinned by `test_fix_step0_fence_rebinds_guard_with_dash_f` (refusal, nothing ran, with a real-root control).
- **Why:** the plan's site list came from a regex scan; the fence's own resolver line was not in view.
- **Cost if wrong:** 69-02/69-04 might skip a same-call guard at fix.md step 0; the `[ -f ]` rebind already gives the missing/directory refusal there, so the risk is low, and the inventory still flags that call for missing `-E -s`.

**2. Per-file pins differ from the research table at four files**
- **Found during:** Task 2
- **Planned:** research per-file counts (line-based).
- **Actual:** call-based counts, +1 at four two-call lines (listed above). Target totals match exactly.
- **Why:** the plan said to pin what the finder finds; the research noted that line-level de-duplication differs by method.
- **Cost if wrong:** none; a moved or removed call still changes a pin.

## Known Stubs

None.

## Self-Check: PASSED

- FOUND: plugins/vibe-check/scripts/test_helper_invocation_safe.py
- FOUND: 59ada960, 3052cd10
- The sibling modules this file imports still pass: test_scope_bind_prose.py + test_gitguard.py -> 338 passed, 1110 subtests passed.

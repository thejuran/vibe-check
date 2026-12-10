---
phase: 68-unambiguous-phase-and-scope-binding
plan: 07
subsystem: review-scope
tags: [all-mode, narrow, state-key, printed-literal, 999.45, OQ-4, BIND-03]
requires: ["68-06"]
provides:
  - "00-scope-all.md step b: ONE guard fence (stages i+ii) reads the typed narrow from a quoted here-document VC_TYPED_NARROW_e2a7 (body and terminator at column 0), refuses a line break, runs the 2.15.0 case arms and allowlist line byte-identical, prints NARROW="
  - "containment (stage iii) and step-c selection fences bind NARROW=\"<narrow>\" as their first line; 05-state-all.md state-key argv takes \"<narrow>\" (empty for the whole tree)"
  - "prose: empty <narrow> ONLY when no narrow was typed; a silent guard STOPs (never the whole tree); a Phase 0.3 Narrow re-entry uses the most recent NARROW= line"
  - "test_scope_bind_prose.py: ReproAllNarrow, AllNarrow, AllNarrowProse, AllNarrowMutants; helpers narrow_literal_for (ScopeRefused/ScopeStop), all_repo, all_journey, bind_narrow, old_guard_refusal, old_guard_lines_problems, narrow_token_prose_problems"
affects: [68-09, 68-10]
tech-stack:
  added: []
  patterns:
    - "typed narrow enters a Bash call once (guard fence); every later --all fence takes the printed NARROW= literal"
    - "narrow_literal_for encodes the model's rule: no narrow typed -> \"\" without the guard; NARROW= -> value; non-zero -> refused; else STOP"
key-files:
  created: []
  modified:
    - plugins/vibe-check/phases/review/00-scope-all.md
    - plugins/vibe-check/phases/review/05-state-all.md
    - plugins/vibe-check/phases/review/03-estimate-gate.md
    - plugins/vibe-check/scripts/test_scope_bind_prose.py
    - plugins/vibe-check/scripts/test_cross_call_vars.py
decisions:
  - "The narrowed --all state key and selection bind the printed NARROW= literal (no refusal, no key change, no migration; D-05)"
  - "Stage (i) and stage (ii) share one guard fence; the 2.15.0 arms and allowlist line are kept byte-identical and locked by an in-order line test"
metrics:
  duration: "~25 min"
  completed: 2026-11-30
  tasks: 2
  files: 5
---

# Phase 68 Plan 07: Narrowed `--all` binds the printed narrow literal Summary

The `--all` narrow guard now reads the typed path or glob from a quoted here-document and prints `NARROW=<value>`; the containment, selection and state-key fences take that printed literal, so narrow `src/api`, narrow `src/web` and the whole tree get three different state files and correctly narrowed review sets (999.45, OQ-4), with the whole-tree key unchanged from 2.15.0.

## Reproductions on literal 2.15.0 (d5acc19)

Fixture repo `repo` on branch `feat/x` with `src/api/a.py`, `src/web/b.py`, `top.py`. Keys from the materialized d5acc19 `statepath.py` (never hand-computed).

| Narrow the model parsed | d5acc19 fence, fresh shell (as every Bash call runs) | d5acc19 fence, NARROW set in the shell (control) |
|---|---|---|
| `src/api` | `by-mode/all/94c357aea7b3.json` | `by-mode/all/c4cc284b4a96.json` |
| `src/web` | `by-mode/all/94c357aea7b3.json` | `by-mode/all/16d33c33f60d.json` |
| whole tree | `by-mode/all/94c357aea7b3.json` | `by-mode/all/94c357aea7b3.json` |

Every narrowed run shares the whole-tree state file in a fresh shell. The d5acc19 selection fence (`PATHSPEC=()`), fresh shell, narrow `src/api`: review_set = all three files (control: `src/api/a.py` only). `select_files.py` is asserted byte-identical to d5acc19 so the working-tree copy runs the old selection.

## Candidate key table

| Typed narrow | Printed literal | State file (fence) | = live `statepath.resolve_current` |
|---|---|---|---|
| `src/api` | `src/api` | `by-mode/all/c4cc284b4a96.json` | yes |
| `src/web` | `src/web` | `by-mode/all/16d33c33f60d.json` | yes |
| (none) | `""` (guard not run) | `by-mode/all/94c357aea7b3.json` | yes; equals the d5acc19 whole-tree key (D-05) |

Narrowed selection: `src/api` -> `["src/api/a.py"]`; whole tree -> all three.

## Refusal grid (guard fence)

`$(touch PWNED)`, a backtick payload, `a"b`, `"src/api"`, `'src/api'`, `../x`, `-x`, `/etc`, `:(top)*`, `a b`, a two-line body: rc 1, no `NARROW=` line, no marker. For every row 2.15.0 already refused with NARROW set in the shell, stdout equals the d5acc19 message. The two-line body (passed 2.15.0's line-by-line checks) and a carriage return are refused by the new line-break line with "Review halted" on stderr. A tracked symlink `out` to an outside directory: the guard accepts `out/x`, the containment fence with that literal refuses ("--all narrow scope escaped the repo root — refusing."); `src/api` passes.

Other journeys: re-entry (whole tree then `src/web`, and `src/api` then `src/web`) binds the `src/web` key; guard prints `NARROW=src/api` under /bin/bash and /bin/zsh as extracted; a silent guard (terminator indented 6 spaces, exits 0 printing nothing) raises ScopeStop, runs no later fence and leaves no `by-mode/all/` state.

## Mutant table

| Mutant | Test | Result |
|---|---|---|
| `"${NARROW:-}"` restored in the state-key fence | test_mutant_narrow_env_default_restored_trips | one key for three narrows |
| `NARROW=` print removed | test_mutant_narrow_print_removed_trips | ScopeStop |
| here-document delimiter unquoted | test_mutant_narrow_heredoc_unquoted_trips | marker created |
| selection bind line removed | test_mutant_selection_bind_removed_trips | whole tree selected for `src/api` |
| silent-guard STOP sentence removed | test_mutant_silent_guard_stop_sentence_removed_trips | lock reports 1 problem |
| line-break refusal removed | test_mutant_narrow_line_break_refusal_removed_trips | two-line body exits 0, prints `NARROW=src/api` |
| containment bind line removed | test_mutant_containment_bind_removed_trips | symlink escape exits 0 |
| "without surrounding quotes" removed | test_mutant_narrow_unquoted_token_phrase_removed_trips | lock reports 1 problem |
| one case arm changed (extra) | test_all_narrow_guard_checks_byte_identical_to_2_15_0 | lock reports 1 problem |

Each mutant test first shows the live text passes the same check.

## Cross-call lock

`test_cross_call_vars.py` reports no violation for `NARROW` (each later fence assigns it in its first line; the guard fence prints it). No entry added to EXCEPTIONS or CROSS_FILE_EXCEPTIONS.

## Verification (observed)

- Task 1 verify: `-k repro_all_narrow` 3 passed; `-k test_all_narrow_` exit 1, every failure an AssertionError (token/fence absent, prose lock).
- Task 2 verify (under `bash -s`): 5 named modules 379 passed; the 11 grep-listed modules 1246 passed; exit 0, no skips.
- Acceptance subsets: `heredoc_fence_lines or silent_guard or guard_prints_in_both_shells` 6 passed (7 with byte_identical); `line_break or containment or unquoted_token` 7 passed; `all_narrow or mutant_narrow or mutant_selection` 20 passed.
- Greps: "without surrounding quotes" 1; `^<narrow as typed>$` 1; `^VC_TYPED_NARROW_e2a7$` 1; line-break message 1; `NARROW:-` in 05-state-all.md 0; `"<narrow>"` in 05-state-all.md 2; `printf 'NARROW=%s` 1; `NARROW="<narrow>"` 2; statepath.py/select_files.py diff empty.
- Full suite (`pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`, on 26ec4402): 5231 passed, 3 skipped, exit 0 in 13:13. The 3 skips are the known non-UTF-8 folder skips (test_closeout_fresh.py x2, test_scope_trust.py x1); no new skip. 68-06 baseline was 5208 passed, 3 skipped.

## Deviations from Plan

**1. [Rule 1 - Bug in a test fixture] TestRepro63 `--all` setter now pastes the empty narrow literal**
- **Found during:** Task 2
- **Issue:** `test_c1_all_mode_close_out_state_file` and `test_c1_all_mode_fix_loop_state_file` ran the live 05-state-all.md fence as extracted; with the `"<narrow>"` placeholder unsubstituted the key hashed the text `<narrow>` and Finalize found no state.
- **Fix:** `saved_all_review_run` substitutes `"<narrow>"` -> `""` (the whole-tree literal the prose prescribes). Before: `setter = fence_holding(ALL_STATE_REL, ...)`; after: `setter = substitute(fence_holding(...), [('"<narrow>"', '""')])`. More than a needle change, but the only change is supplying the placeholder the model fills.
- **Cost if wrong:** those two tests would exercise a non-whole-tree key; the C1 close-out reproduction would need re-reading.
- **Files modified:** plugins/vibe-check/scripts/test_cross_call_vars.py
- **Commit:** 26ec4402

**2. [Rule 1 - Acceptance check cannot hold as written] `git diff d5acc19 ... | grep '^-' | grep -c "Invalid --all path/glob"` prints 1, not 0**
- **Found during:** Task 2
- **Issue:** the plan moves stage (ii)'s `grep` line into the stage (i) fence; a moved line always shows as a removed line in a line diff, so the literal check contradicts the plan's own instruction. The removed line is the allowlist line, byte-identical to its added copy; no case-arm line was removed.
- **Fix:** added `test_all_narrow_guard_checks_byte_identical_to_2_15_0`: every line of the d5acc19 stage (i) and stage (ii) fences appears byte for byte, in order, in the live guard fence, with a mutant (one arm changed) that trips it.
- **Cost if wrong:** none for behavior; a reader relying on the literal grep would see 1.
- **Files modified:** plugins/vibe-check/scripts/test_scope_bind_prose.py
- **Commit:** 26ec4402

**3. [Minor] Stage (i) intro line ends with a sentence pointing at the shared fence**
- The `(i)` paragraph's trailing colon became ". Stages (i) and (ii) run in ONE Bash call, the guard fence below." followed by the substitution paragraph, so the fence is introduced by the instruction. No test anchored on that line.
- **Cost if wrong:** wording only.

No footprint size pin failed; test_footprint.py passed unchanged.

## Known Stubs

None.

## Threat Flags

None: no new surface beyond the plan's threat register (T-68-28..31e all mitigated as listed).

## Self-Check: PASSED

PASSED: all 5 modified files and this SUMMARY exist; commits 3f361a1c and 26ec4402 are in history; neither commit deletes a tracked file.

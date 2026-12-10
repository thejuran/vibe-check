---
phase: 68-unambiguous-phase-and-scope-binding
plan: 01
subsystem: review-scope
tags: [phase-lookup, reproduction, contract, 999.39]
requires: []
provides:
  - "scope_bind.py CLI contract (phase implemented; range, pr, target-check, target-stamp answer 'not implemented' until 68-03 / 68-05)"
  - "test_scope_bind_prose.py: d5acc19 materializer (10 files, blob-checked), LAYOUTS, planning_layout, frozen old needles"
  - "test_scope_bind.py: layout/run_phase/run_cli helpers, mutated_helper, phase_path_problems and import_problems locks"
affects: [68-02, 68-03, 68-05]
tech-stack:
  added: []
  patterns:
    - "structural candidate rule: phases/<name> and milestones/<m>-phases/<name> only, os.scandir with is_dir(follow_symlinks=False)"
    - "AST lock over functions reachable from phase by name (no open/read, no .turingmind literal)"
key-files:
  created:
    - plugins/vibe-check/scripts/scope_bind.py
    - plugins/vibe-check/scripts/test_scope_bind.py
    - plugins/vibe-check/scripts/test_scope_bind_prose.py
  modified:
    - .github/scripts/test_stdlib_only.py
decisions:
  - "scope_bind phase: a masked refusal-list line always shows the bare location (active / archive), per the interface block, even when only the folder name (not the milestone) is unprintable"
  - "scope_bind phase: the id rule uses re.fullmatch, so an id with a trailing line break is refused (a ^...$ match would accept it)"
  - "scope_bind CLI writes stdout/stderr as UTF-8 with surrogateescape; a folder name that is not valid UTF-8 counts as unprintable"
metrics:
  duration: "~40 min (incl. 10 min full suite)"
  completed: 2026-11-29
  tasks: 3
  files: 4
---

# Phase 68 Plan 01: Phase lookup binding (scope_bind.py contract + 999.39 reproduction) Summary

`scope_bind.py phase` replaces the 2.15.0 `find | head -1` lookup with a directory-listing helper that refuses duplicate folder names, ambiguous short ids and container names with every candidate listed, resolves unique phases in both layouts, provably opens no file, and has seven single-anchor mutants; 999.39 SA-01 is reproduced on the byte-identical d5acc19 fence.

## Commits

| Task | Commit | Subject |
|------|--------|---------|
| 1 (RED) | f2391b51 | test(68-01): scope_bind contract and RED phase-lookup grid |
| 2 | 93055540 | test(68-01): 999.39 reproduction on the literal 2.15.0 lookup fence |
| 3 (GREEN) | 5bd9e1d6 | feat(68-01): phase lookup refuses duplicates, ambiguous prefixes and container names |

## RED evidence (Task 1)

`pytest -k test_phase_` on f2391b51: exit 1, 49 failed / 6 passed, every failure an `AssertionError` (tuple mismatch against the not-implemented skeleton), no import, collection or fixture error; the plan's RED verify printed success. Usage/not-implemented/stdlib tests passed (23 passed). Stdlib gate: `37 shipped .py files; third-party imports: none`.

RED test names: test_phase_unique_flat, test_phase_unique_nested, test_phase_unique_prefix_flat, test_phase_unique_prefix_nested, test_phase_unique_exact_wins_over_prefix, test_phase_unique_prefix_needs_the_dash, test_phase_unique_absolute_planning_dir, test_phase_duplicate_exact_lists_both, test_phase_duplicate_two_archives_by_prefix, test_phase_prefix_ambiguous_lists_with_location, test_phase_container_names_refused, test_phase_container_refused_before_listing, test_phase_not_found_lists_available, test_phase_not_found_container_prefix, test_phase_not_found_subfolder, test_phase_not_found_odd_milestone, test_phase_not_found_missing_roots, test_phase_not_found_available_is_capped, test_phase_bad_ids_refused, test_phase_bad_ids_refused_before_listing, test_phase_symlink_is_not_a_candidate, test_phase_symlinked_milestone_is_not_a_candidate, test_phase_unprintable_masked_in_prefix_list, test_phase_unprintable_masked_in_duplicate_list, test_phase_unprintable_milestone_location_masked, test_phase_unprintable_not_in_available, test_phase_unprintable_unique_match_printed_raw.

## 999.39 reproduction (Task 2, old side only, all pass)

test_materializer_is_literal_d5acc19 (10 files, blob ids equal), test_materializer_frozen_needles_are_old_text, test_repro_sa01_duplicate_exact_old_picks_one (rc 0, one PHASE_DIR= in the two-path set, no "halted"), test_repro_sa01_container_ids_old_accepts (phases / milestones / v1-phases), test_repro_sa01_container_prefix_old_resolves (v1 -> .planning/milestones/v1-phases), test_repro_sa01_ambiguous_prefix_old_prints_no_list (empty PHASE_DIR=, empty stderr), test_repro_sa01_typed_id_payload_old_runs_it (`x$(touch PWNED)` and the backtick payload each create the marker). Observed: 7 passed, 15 subtests, 0 skipped.

## Mutants (Task 3)

Each anchor appears exactly once in scope_bind.py (mutated_helper asserts the count before replacing); each mutant makes its scenario report a problem, and `test_mutant_scenarios_hold_on_the_real_helper` proves all seven scenarios hold on the real helper.

| Mutant test | Anchor | Replacement | Scenario broken |
|-------------|--------|-------------|-----------------|
| test_mutant_duplicate_count_dropped | `    if len(exact) == 1:` | `>= 1` | duplicate 01-setup prints one path |
| test_mutant_container_rule_dropped | `return name in CONTAINER_NAMES or name.endswith(CONTAINER_SUFFIX)` | `return False` | phases/milestones/v1-phases/x-phases fall through to not found |
| test_mutant_prefix_ambiguity_dropped | `    if len(prefixed) == 1:` | `>= 1` | prefix id 01 resolves to one folder |
| test_mutant_symlink_followed_trips (T-68-05) | `follow_symlinks=False` | `follow_symlinks=True` | symlink phases/09-link to an outside dir resolves |
| test_mutant_unprintable_mask_dropped_trips (T-68-03) | `    if _unprintable(path):` (in `_list_line`) | `if False:` | raw `$` name listed on stderr |
| test_mutant_structural_rule_dropped_trips | `return m.endswith(CONTAINER_SUFFIX)` (in `_holds_phases`) | `return True` | milestones/v2.0/03-x resolves |
| test_mutant_id_rule_dropped_trips | the `bad_id = (re.fullmatch(...) is None or phase_id in (".", ".."))` statement | `bad_id = False` | `a/b` and `..` give not found instead of HALT_PHASE_ID |

AST locks: `phase_path_problems` (no open/os.open/io.open/os.read/.read/.read_text/.read_bytes in any function reachable from `phase`; no `.turingmind` string in the module; vacuity reported when `phase` is absent) trips on four planted snippets and ignores an open in an unreachable function; `import_problems` (exact set datetime, json, os, re, sys, tempfile, carry_state, review_archive; bans __import__/eval/exec/compile) trips on three. The unreadable-state fixture (mode 000 `.turingmind/state/format-53/01-setup.json` in the duplicate layout) gives a byte-identical refusal and leaves bytes, mode, size and mtime unchanged.

## Verification run

- Task 3 verify: `stdlib_only.py` -> `37 shipped .py files; third-party imports: none`; `pytest test_scope_bind.py test_scope_bind_prose.py test_stdlib_only.py` -> 73 passed, 75 subtests, 0 skipped.
- `-k "duplicate or prefix or container or before_state or mutant"` -> 25 passed; `-k mutant` -> 8 passed (7 mutants + scenario baseline).
- CLI: `scope_bind.py phase --planning .planning --id ..` -> HALT_PHASE_ID, rc 1; scratch duplicate layout -> 0 bytes stdout, both paths on stderr, rc 1.
- Unchanged-prose regression: test_pasted_name_guard.py, test_cross_call_vars.py, test_scope_args.py -> 129 passed, 518 subtests.
- `git diff --stat HEAD~2 -- carry_state.py review_archive.py statepath.py phases` -> empty; no skip markers in either new test file.
- Wave-end full suite (wave 1 = this plan only): `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` -> exit 0, 5045 passed, 3 skipped, 7659 subtests in 602.87s. The 3 skips are the existing macOS non-UTF-8 folder-name skips (test_closeout_fresh.py x2, test_scope_trust.py x1), the same set as the Phase 67 baseline (4993 passed, 3 skipped); no new skip.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Robustness] Byte-exact output for non-UTF-8 folder names**
- **Found during:** Task 1/3
- **Issue:** os.scandir returns surrogate escapes for a name that is not valid UTF-8; `sys.stdout.write` would raise UnicodeEncodeError under a UTF-8 locale, breaking the never-raise rule.
- **Fix:** `_emit` writes through `stream.buffer` with `surrogateescape`; `_unprintable` also counts surrogate escapes, so such a name is masked in lists.
- **Cost if wrong:** a raw non-UTF-8 unique path reaches the fence's printed-name guard as raw bytes (same as 2.15.0 find output).
- **Files modified:** scope_bind.py — **Commit:** f2391b51, 5bd9e1d6

**2. [Rule 1 - Bug avoided] Id rule uses `re.fullmatch`**
- **Found during:** Task 3
- **Issue:** `^[A-Za-z0-9._-]+$` with `re.match` accepts a trailing `\n`.
- **Fix:** `re.fullmatch(r"[A-Za-z0-9._-]+", ...)`.
- **Cost if wrong:** none known; strictly narrower.
- **Commit:** 5bd9e1d6

**3. [Rule 3 - Contract ambiguity] Not-implemented check precedes option parsing**
- **Found during:** Task 1
- **Issue:** the feature block says range/pr/target-* with *any* arguments answer REASON_NOT_IMPLEMENTED, while `_parse` would refuse unknown options with REASON_ARGS.
- **Fix:** `run` answers not-implemented for those four before parsing; 68-03/68-05 remove that line as they implement each.
- **Cost if wrong:** one line for 68-03/68-05 to delete.
- **Commit:** f2391b51

**4. [Rule 2] Empty `--planning` or missing `--id` -> REASON_ARGS**; `_dirs` catches OSError and ValueError (superset of the three named errors) so the lookup never raises. Commit f2391b51 / 5bd9e1d6. Cost if wrong: none.

### Interpretations recorded (not deviations)
- Masked list line always uses the bare location (`active` / `archive`), matching the interface block's masked-line format.
- Not-found tail: `Available: a, b, ..., and N more` where N counts distinct names not shown (beyond MAX_LISTED, plus unprintable ones).
- Extra tests beyond the behavior block: exact beats prefix, the dash rule (`1` vs `10-foo`), absolute `--planning`, symlinked `-phases` milestone, Available cap, in-process proof that bad and container ids are refused before any `os.scandir`, lock vacuity and reachability.

## Known Stubs

- `scope_bind.py` `range`, `pr`, `target-check`, `target-stamp` answer `refused: scope_bind subcommand not implemented` (exit 2) by design; implemented in 68-03 and 68-05. The lookup is not yet wired into `00-scope.md` (68-02).

## Threat Flags

None beyond the plan's register (T-68-01..05 mitigated as listed; no new surface).

## TDD Gate Compliance

RED `test(68-01)` f2391b51 precedes GREEN `feat(68-01)` 5bd9e1d6. No refactor commit.

## Self-Check: PASSED

Files present: scope_bind.py, test_scope_bind.py, test_scope_bind_prose.py. Commits present: f2391b51, 93055540, 5bd9e1d6.

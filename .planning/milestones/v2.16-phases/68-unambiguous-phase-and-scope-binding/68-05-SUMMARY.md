---
phase: 68-unambiguous-phase-and-scope-binding
plan: 05
subsystem: review-state
tags: [target-identity, saved-progress, archive, schema, 999.45, BIND-03]
requires: ["68-01", "68-03"]
provides:
  - "scope_bind.py target-check: TARGET=new | match | adopt | set-aside (+ SUPERSEDED=, NOTICE=); Close out refusal naming the owner and both next steps"
  - "scope_bind.py target-stamp: the only writer of root `target` (TARGET_RECORD=written | unchanged; HALT_STAMP_OTHER | HALT_STAMP_STATE)"
  - "exports: valid_target_value, valid_target, display, review_command, read_state_for_target, target_check, write_target, target_stamp, HALT_SET_ASIDE, HALT_STAMP_OTHER, HALT_STAMP_STATE, NOTICE_TAIL, COMMANDS"
  - "review_archive.SUPERSEDED_INFIX and superseded_base (library-only; no CLI arm)"
  - "future-schema.json: root_optional `target`, `_rollback.phase68_added`"
affects: [68-08, 68-09, 68-10]
tech-stack:
  added: []
  patterns:
    - "owner identity = exact (kind, value) string equality; never a sanitized key"
    - "stored owner validated per kind before it is formatted into any output"
    - "one read site (read_state_for_target) and one write site (write_target), each AST-locked with trip and vacuity tests"
key-files:
  created: []
  modified:
    - plugins/vibe-check/scripts/scope_bind.py
    - plugins/vibe-check/scripts/test_scope_bind.py
    - plugins/vibe-check/scripts/review_archive.py
    - plugins/vibe-check/scripts/test_review_archive.py
    - plugins/vibe-check/scripts/fixtures/future-schema.json
    - plugins/vibe-check/scripts/test_state_shape.py
    - plugins/vibe-check/scripts/test_carry_state.py
    - plugins/vibe-check/scripts/test_scope_trust_prose.py
decisions:
  - "A PR owner in another repository is shown as `PR <host>[:<port>]/<owner>/<repo>#<n>`; the plan's parenthetical '(a pull request in another repository)' was read as a gloss, not display text"
  - "target-check also refuses (exit 2) a --state path holding a control character or DEL, because the path is printed in SUPERSEDED= and NOTICE= and a line break would forge a TARGET= line"
  - "REASON_NOT_IMPLEMENTED removed: no subcommand is a stub any more; the old stub test is replaced by bad-argument rows for both target subcommands"
metrics:
  duration: "~60 min (incl. full suite)"
  completed: 2026-11-29
  tasks: 3
  files: 8
---

# Phase 68 Plan 05: Saved-progress owner target Summary

Saved progress now has one owner: an optional root `target` = `{kind, value}`. `scope_bind.py target-check` compares kind and value exactly. A review run moves any file that is not this target's aside, no-clobber, as `<state>.superseded-<date>[-N]` and starts at pass 1, with a notice that says what is not carried forward. A Close out run refuses, moves nothing, and names the owner's close-out step and this target's review command. `target-stamp` is the only writer of the key. The strict schema accepts the key without requiring it, and the existing readers and writers keep it and ignore it, so no state is migrated. The helpers are not yet wired into the prose (68-08).

## Commits

| Task | Commit | Subject |
|------|--------|---------|
| 1 | dc22d637 | feat(68-05): schema entry for the saved-progress owner and the superseded archive name |
| 2 (RED) | 20192d5e | test(68-05): RED target-check and target-stamp grid; carry_state keeps and ignores a root target |
| 3 (GREEN) | fba92d5b | feat(68-05): saved progress has one owner; review archives a different owner's file, Close out refuses |
| wave-end fix | 20955081 | test(68-05): schema pin allows only the recorded root target addition |

## Sentences as implemented

`<C>` is the command word (`review` or `deep-review`).

NOTICE (finalize 0): one of three heads, then NOTICE_TAIL.
- Different valid owner: `Saved progress for <owner> was archived (kept at <archive path>). Starting <this> at pass 1.`
- No recorded owner: `Saved progress here was saved by an earlier version of vibe-check, which did not record which review it belongs to. It was archived (kept at <archive path>). Starting <this> at pass 1.`
- Invalid owner, or a file that is not UTF-8 JSON or not an object: `Saved progress here could not be matched to a review. It was archived (kept at <archive path>). Starting <this> at pass 1.`
- NOTICE_TAIL: ` Open findings in the archived progress are not carried forward. A default review's pass 1 covers only uncommitted changes: run /<C> <start>..HEAD to re-review committed work.` (`<start>` is printed literally.)

Refusal (finalize 1, stderr, exit 1):
- Different valid owner: `Saved progress belongs to <owner>, not <this>. Nothing was written or archived. <owner close-out step> to close out <owner>, or run <this review command> to archive that progress and start <this> at pass 1.`
- No recorded owner: `Saved progress here was saved by an earlier version of vibe-check, which did not record which review it belongs to, so it cannot be closed out. Nothing was written or archived. Run <this review command> to archive it (it is kept next to the state file under a .superseded-<date> name) and start <this> at pass 1.`
- Invalid or unreadable: `Saved progress here could not be matched to a review, so it cannot be closed out. Nothing was written or archived. Run <this review command> to archive it (it is kept next to the state file under a .superseded-<date> name) and start <this> at pass 1.`

Display and commands:

| Kind | Display | Review command | Owner close-out step |
|------|---------|----------------|----------------------|
| default `feat/a` | branch feat/a | /C | Switch to branch feat/a and run /C --finalize |
| default `""` | a detached HEAD | /C | Check out that commit and run /C --finalize |
| pr `12` | PR #12 | /C 12 | Run /C 12 --finalize |
| pr `github.com/other/repo#12` | PR github.com/other/repo#12 | /C https://github.com/other/repo/pull/12 | Run /C https://github.com/other/repo/pull/12 --finalize |
| range `main..x` | range main..x | /C main..x | Run /C main..x --finalize |
| gsd `02-code-review` | phase 02-code-review | /C 02-code-review | Run /C 02-code-review --finalize |
| all `src/api` / `""` | --all src/api / --all (whole tree) | /C --all src/api / /C --all | Run /C --all src/api --finalize |

Observed acceptance row (scratch directory): a state owned by `{pr, "12"}` checked with `--kind pr --value 13 --repo r --finalize 1 --command review` exited 1 with `Saved progress belongs to PR #12, not PR #13. Nothing was written or archived. Run /review 12 --finalize to close out PR #12, or run /review 13 to archive that progress and start PR #13 at pass 1.` The same file with `--finalize 0` exited 0 and printed TARGET=set-aside, the `.superseded-2026-11-29` path and the notice with the tail.

## Legacy rule (no recorded target)

| Saved file | This run | Review (finalize 0) | Close out (finalize 1) |
|------------|----------|---------------------|------------------------|
| readable object, no `target` | gsd, repo non-empty, id does not start with `<repo>-` | TARGET=adopt (untouched) | TARGET=adopt |
| readable object, no `target` | gsd whose id starts with `<repo>-`, or repo empty | set aside, earlier-version notice | refused, earlier-version wording |
| readable object, no `target` | default, pr, range, all | set aside, earlier-version notice | refused, earlier-version wording |
| invalid `target` (not an object, extra or missing keys, unknown kind, value failing its rule) | any | set aside, generic notice, owner never echoed | refused, generic wording |
| not UTF-8, not JSON, NaN, not an object | any | set aside, generic notice | refused, generic wording |

## Mutant table

Each anchor appears exactly once in scope_bind.py (`mutated_helper` asserts the count). `test_mutant_target_scenarios_hold_on_the_real_helper` proves all eight scenarios hold unmutated. I ran each mutant by hand: every one fails by a wrong outcome, not by a crash.

| Mutant test | Anchor -> replacement | Observed break |
|-------------|-----------------------|----------------|
| test_mutant_slug_compare_trips | `same_value = stored["value"] == value` -> compare after `/`->`-` | feat/a owner checked as feat-a gave TARGET=match |
| test_mutant_kind_ignored_trips | `same_kind = stored["kind"] == kind` -> `True` | default `main..x` owner checked as range `main..x` gave TARGET=match |
| test_mutant_archived_suffix_trips | `review_archive.superseded_base(state_path, date)` -> `basename + ".archived-" + date` | `_closed_under_current` became True |
| test_mutant_finalize_sets_aside_trips | `if finalize == "1":` -> `if False:` | Close out run printed TARGET=set-aside and moved the state |
| test_mutant_legacy_default_adopted_trips | `legacy_gsd = kind == "gsd" and repo != ""` -> `legacy_gsd = repo != ""` | legacy default and PR files gave TARGET=adopt |
| test_mutant_legacy_gsd_repo_prefix_rule_dropped_trips | `could_be_branch_key = value.startswith(repo + "-")` -> `False` | legacy file checked as gsd `repo-feat` gave TARGET=adopt |
| test_mutant_stored_owner_validation_dropped_trips | `owner_known = valid_target(stored)` -> `isinstance(stored, dict)` | `$(touch PWNED)` owner echoed on review and on Close out |
| test_mutant_stamp_overwrites_other_owner_trips | `return (EXIT_HALT, "", HALT_STAMP_OTHER)` -> `pass` | stamp pr 13 over pr 12 printed TARGET_RECORD=written and rewrote the file |

Locks, each with trip and vacuity tests:
- `test_write_site_is_write_target_only`: every write or move call (os write family, tempfile, write-mode open/fdopen, `.write`/`.dump`, `review_archive.*` other than `superseded_base`) is in `write_target`. The allowed exceptions are the one `review_archive.archive` in `target_check` (exactly one is required) and `_emit`'s standard-stream write. There must be an `os.replace` in `write_target`. 5 trip snippets.
- `test_state_read_site_is_single`: every open or read is in `read_state_for_target`. 2 trip snippets.

## Verification run

- Task 1: future-schema.json parses. `test_review_archive.py` + `test_state_shape.py` gave 168 passed, 169 subtests. `-k supersede` selected 6 tests and `-k "target or phase68"` selected 6. The `phase68_added` grep count is 1. archive-compat-schema.json equals d5acc19. `review_archive.py supersede --state-file x` printed argparse's invalid-choice line and exited 2. `add_parser` count in the diff is 0.
- Task 1 neighbours: carry_writers, confirmed_fix, finalize_archive_prose, statepath, verified_fixes, score, finalize_card and lean-v2.15 finalize_capture gave 1007 passed, 1323 subtests.
- Task 2 (RED, on 20192d5e): `-k test_target_` exited 1 with 193 failed subtests and 386 `AssertionError` lines. There were 0 import, name, syntax, type, key or attribute errors. `test_carry_state.py -k target` gave 3 passed (record-decisions and record-fix-verdicts keep `target`, and the four read subcommands answer byte-identically). carry_state.py and scope_bind.py were unchanged.
- Task 3 verify: `stdlib_only.py` printed `37 shipped .py files; third-party imports: none`. `test_scope_bind.py`, `test_review_archive.py`, `test_state_shape.py` and `test_stdlib_only.py` gave 316 passed, 768 subtests. `test_carry_state.py -k target` gave 3 passed. `-k "test_target_ or mutant or write_site"` gave 60 passed (the bar is 32), and `-k "mutant_legacy_gsd or mutant_stored_owner or mutant_stamp"` selected 3. `os.replace(` and `review_archive.archive(` each count 1. carry_state, state_shape, statepath, finalize_inputs and phases/ are unchanged since HEAD~3. `test_closeout_fresh.py -k only_intended` gave 3 passed, 397 subtests.
- Wave-end full suite (`pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` on fba92d5b) gave 1 failed, 5174 passed, 3 skipped and 8378 subtests in 655 s. The 3 skips are the known non-UTF-8 folder skips on macOS, so there is no new skip. The failure was `test_scope_trust_prose.PersistDiffRange.test_diff_range_schema_unchanged`, a Phase 67 byte pin on future-schema.json (deviation 4). After the fix (20955081), `test_scope_trust_prose.py` + `test_state_shape.py` gave 171 passed and 202 subtests. The full suite was not re-run after that one-file test fix.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Security] Refuse a --state path holding a control character**
- **Found during:** Task 3
- **Issue:** The state path is printed in the SUPERSEDED= and NOTICE= lines. A path with a line break could forge a `TARGET=` line for the fence that reads this output.
- **Fix:** `_target_args_ok` refuses (exit 2, REASON_ARGS) a path with a character below 0x20 or DEL. This applies to both subcommands and is covered by a row in `test_target_subcommands_bad_arguments`.
- **Cost if wrong:** A real state path holding a control character would get a usage refusal. Statepath builds sanitized names, so this should never happen.
- **Files modified:** scope_bind.py, test_scope_bind.py
- **Commit:** fba92d5b

**2. [Rule 3 - Blocking] Replaced the 68-01 "not implemented" stub test**
- **Found during:** Task 3
- **Issue:** `test_other_subcommands_not_implemented` pinned the stub answer that this plan replaces.
- **Fix:** Replaced it with bad-argument rows for both target subcommands. `REASON_NOT_IMPLEMENTED` is removed, and `test_no_subcommand_is_a_stub` pins its absence.
- **Cost if wrong:** None in shipped behavior. Only a test name changed.
- **Files modified:** scope_bind.py, test_scope_bind.py
- **Commit:** fba92d5b

**3. [Rule 2 - Correctness] Strict `--date` validation**
- **Found during:** Task 3
- **Issue:** The plan's argument rules did not list `--date`, but the value becomes part of an archive file name.
- **Fix:** `--date` must be a real calendar date in YYYY-MM-DD form. Anything else exits 2 before any file is touched. `2026-1-2`, `2026-02-30` and `""` are tested.
- **Cost if wrong:** A fence passing a different date format would halt. The fence uses `date +%Y-%m-%d` or omits the option.
- **Files modified:** scope_bind.py
- **Commit:** fba92d5b

**4. [Rule 3 - Blocking] Phase 67 schema byte pin**
- **Found during:** the wave-end full suite
- **Issue:** `test_diff_range_schema_unchanged` (Phase 67) required future-schema.json to equal `a2f86b71` byte for byte. Its purpose is that the effective range adds no schema key. This plan's root `target` is a recorded, required schema change, so the pin failed.
- **Fix:** The test now removes exactly the recorded Phase 68 addition and requires the rest to equal the base. That addition is `target` at the end of root_optional, `_rollback.phase68_added`, and the two appended sentences, matched literally. A new trip test runs four mutants, each of which still fails it: a new pass key, another root key, another `_rollback` entry, and extra `_purpose` text.
- **Cost if wrong:** A later edit that rewords the two Phase 68 sentences fails this pin and must update the literals here. That is the safe direction.
- **Files modified:** test_scope_trust_prose.py
- **Commit:** 20955081

## Assumption Drift (advisory)

- **Found during:** Task 3. **Planned:** display `pr "h/o/r#12"` as `"PR h/o/r#12" (a pull request in another repository)`. **Actual:** the display is `PR h/o/r#12`, and the parenthetical is treated as a gloss. **Why:** every other display row is the quoted text only, and the 68-08 prose is free to add the gloss. **Cost if wrong:** one string in `display` and its test rows.

## Requirement status

BIND-03 is not marked complete. This plan delivers the helpers. The resume and Close out outcomes become user-visible only when 68-08 wires them into Phase 0.5, Phase 4.5 and Close out, and 68-09 runs the journeys.

## Threat Flags

None beyond the plan's register: T-68-18..23b are all covered by the tests and mutants above.

## Self-Check: PASSED

All 8 modified files exist; commits dc22d637, 20192d5e, fba92d5b and 20955081 are in history.

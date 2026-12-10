---
phase: 69-safe-helper-invocation
plan: 05
subsystem: instruction-files
tags: [consumer-fallback, stopped-step, no-branch-sites, mutants, D-06]
requires:
  - phase: 69-02
    provides: "all_calls/Call.unit, tier_a_calls, PlantedRepo, run_in, EXPECTED_COUNTS"
  - phase: 69-04
    provides: "bound-variable same-call checks (the 12 `bound` calls)"
provides:
  - "test_helper_consumers.py: consumer_class + EXPECTED_CLASSES, NO_BRANCH_SITES, PROSE_SITES; BRANCH_ROWS (58 fences) stopped-vs-done; NO_BRANCH_RULINGS + sentence lock; D06Safety fixtures; SAFETY_TESTS"
  - "three one-sentence outcomes for silent fences (05-state.md, 30-collect-score.md, 45-persist.md)"
affects: [69-06, 71]
tech-stack:
  added: []
  patterns: ["two-sided stopped/done detector: real fence with VC_ROOT empty vs the same fence with a stand-in python3 shell function"]
key-files:
  created:
    - plugins/vibe-check/scripts/test_helper_consumers.py
  modified:
    - plugins/vibe-check/phases/review/05-state.md
    - plugins/vibe-check/phases/review/30-collect-score.md
    - plugins/vibe-check/phases/review/45-persist.md
decisions:
  - "case-rc also covers a stored exit code the fence prints for the prose to branch on (fixcheck.py after: `echo \"after-check exit $rc\"`, prose: non-zero -> undo); without this the two after-check fences would be misread as `none`"
  - "Every planned degrade ruling held on its fixture; no row moved to STOP"
  - "Row 9 (range line) stays CITE: 45-persist.md already says `diff_range` is copied from the printed literal, never computed; 40-render.md is not modified by this plan"
metrics:
  duration: "~80 min"
  completed: 2026-11-30
  tasks: 3
  files: 4
---

# Phase 69 Plan 05: Consumer fallbacks for a helper that cannot run Summary

Every one of the 91 helper calls in the instruction files is now sorted by how its caller reacts when the helper cannot run, and the test file proves it. None of the 58 fences that branch on the result reports a step as done, and none writes anything. The 11 fences that do not branch print nothing. Each of those now has a sentence in the instructions that says what the silence means, and each "continue with a fallback" ruling was checked with the real helpers. Three sentences were added: 478 bytes in three files.

## Commits

| Gate | Commit | Content |
|------|--------|---------|
| Task 1 (tests, passing) | `8795c53e` | test(69-05): classifier, pinned classes, branching-fence table, stand-in control |
| Task 2 (RED) | `1fe20a75` | test(69-05): no-branch walk, D06Safety fixtures, rulings sentence lock (fails on the 3 ADD rows) |
| Task 3 (GREEN) | `0f1ce15e` | feat(69-05): three sentences in 05-state.md, 30-collect-score.md, 45-persist.md |

## Class counts (pinned in EXPECTED_CLASSES)

| Class | Calls |
|-------|------:|
| if | 51 |
| case-rc | 13 |
| bound | 12 |
| prose | 3 |
| none | 12 (11 fences) |
| **Total** | **91** (= sum of EXPECTED_COUNTS 92 minus the hook) |

There are 58 branching fences, and BRANCH_ROWS has one row for each. The table matches the classifier's fence set in both directions.

## Observed results

- Task 1: `-k "D06Classes or D06Branching"` gave 7 passed and 243 subtests passed. The skip-marker grep returned 0, and `git diff --quiet` on phases, agents and test_helper_invocation_safe.py returned 0.
- With `VC_ROOT=""`, every one of the 58 rows printed Python's `can't open file`. None was reported done: each either exited non-zero or printed its stop-arm text. No planted marker appeared, and the repository tree, including `.git` (minus `.git/index`) and `.turingmind/`, was byte-identical before and after. Both bash and zsh were checked.
- With the stand-in `python3`, every row was reported done in both shells, so the detector sees the difference.
- Hand check: I deleted the `-c` pass-through line from the stand-in. That gave 4 failures: `test_the_stub_passes_inline_programs_through` under bash and zsh, plus the completed-step row for 05-state-all.md statepath under bash and zsh, whose inline JSON reader stopped running. I then restored the file from a backup. The pass-through rule is load-bearing.
- Task 2: `-k "not every_silent_fence... and not removing_each_sentence"` gave 15 passed and 274 subtests passed. `-k every_silent_fence_has_its_stated_outcome` exited 1 with an AssertionError naming only the three ADD rows (snapshot-collect, stop-line, scope-record). The mutant test failed only for those three rows. No ImportError, NameError or SyntaxError occurred. Neither phases nor any other script changed.
- Task 3 verify: the five named modules gave 385 passed and 2029 subtests passed, and the three greps passed. With the full module, the sentence lock and one removal mutant per ruling fragment pass (10 fragments in 9 rulings).
- Full suite (main checkout, GREEN tree before commit, `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`): **5403 passed, 3 skipped, 2 warnings, 10133 subtests passed in 1228.66s**, rc 0, 0 failed. That is 5386 at b1262b95 plus the 17 new tests. The skip set is the same three non-UTF-8 folder probes. No existing test pinned the edited paragraphs, and no whole-file hash moved.

## Walk table (11 fences, 3 prose sites)

The fixture result is from `D06NoBranch.test_silent_fence_prints_no_result_line`: with `VC_ROOT=""`, in both shells, in a planted repo.

| # | Fence | What it printed | Sentence the text relies on | CITE/ADD | Pinning test |
|---|-------|-----------------|-----------------------------|----------|--------------|
| 1 | 00-scope.md take (default) | no `REVIEWED_SNAPSHOT=`; Python's line; disk unchanged | 30-collect-score.md: "Substitute for `<REVIEWED_SNAPSHOT>` the literal Phase 0 printed after `REVIEWED_SNAPSHOT=` (empty if it printed none)" | CITE | sentence lock `snapshot-take` + `test_take_then_collect_degrades_to_nothing_recorded` |
| 2 | 00-scope.md take (PR) | same | same | CITE | same |
| 3 | 00-scope.md take (range) | same | same | CITE | same |
| 4 | 00-scope-all.md take | same | same | CITE | same |
| 5 | 30-collect-score.md collect (default/GSD/--all) | none of `REVIEWED_TREE=`/`NEARBY_LINE_RANGES=`/`REMOVED_LINE_RANGES=`; disk unchanged | the new sentence (below) | ADD | `snapshot-collect` lock + the two collect safety tests |
| 6 | 30-collect-score.md collect (range) | same | same | ADD | same |
| 7 | 30-collect-score.md collect (PR, `gh` stubbed) | same | same | ADD | same |
| 8 | 05-state.md stop-line (`--form stop`) | no `STOP_LINE=`; disk unchanged | the new house STOP sentence (below) | ADD | `stop-line` lock + `tsbp.silent_fence_problems` |
| 9 | 40-render.md range line | no `RANGE_LINE=`/`DIFF_RANGE=`; exit 2 | 40-render.md: "If the fence exits non-zero, render `Reviewed: range could not be read` in its place and continue"; 45-persist.md `diff_range`: "copy it, never compute or edit it" | CITE | `range-line` lock (2 fragments) + `test_missing_range_line_cannot_vouch_for_a_range` |
| 10 | 45-persist.md scope record | no `SCOPE_RECORD=`; disk unchanged | the new sentence (below) | ADD | `scope-record` lock + `test_missing_scope_record_cannot_start_the_next_pass_from_it` |
| 11 | 30-collect-score.md git-safety (`gitsnap.py compare`, then `gitguard.py notices` in each arm) | `GIT STATE CHANGED DURING THE REVIEW — pass halted (rc=2)`; no `Blocked:` line | 30-collect-score.md: "`gitsnap.py compare` exited 2, or any other non-zero code" (under "`rc` 1 or 2 — STOP the pass") | CITE | `git-safety` lock + the BRANCH_ROWS row |
| P1 | 90-finalize.md:53 `finalize_gate.py review-closed` (prose) | informational (the call text is refused by Tier A) | "(exit 0 = a Phase-53 close)" | CITE | `finalize-gate-prose` lock + Tier A membership |
| P2 | 2c-codex-kickoff.md:97 `echo '{}' \| codex_gate.py` (prose) | informational | "Never launch on a gate failure" | CITE | `codex-gate-prose` lock + Tier A membership |
| P3 | 40-render-all.md:41 `chunks.py --budgets` (prose) | informational | "never re-type them" | CITE | `chunk-budgets-prose` lock + Tier A membership |

The `0)` arm of fence 11, where gitsnap runs and gitguard is missing, cannot be reached in a session. Since 69-03 the git-safety hook blocks the Bash call itself when gitguard.py is missing, so no sentence was added.

## Owner rulings: what you see when each helper cannot run

| Step | What you see | Continue or stop | Differs from 2.15.0? | Proof |
|------|--------------|------------------|----------------------|-------|
| Any step whose fence branches on the helper (58 fences: fix loop, Finalize, scope binding, chunking, scoring inputs, git-safety snapshot, Codex gate, …) | that fence's own stop or "could not" line plus Python's `can't open file` line; nothing is written | stops (or the step's existing documented skip, e.g. "dedup.py failed — rendering every finding as its own row") | No | `D06Branching` (both shells, two-sided) |
| Snapshot at the start of a pass (`worktree_snap.py take`) | no snapshot line; the pass continues | continues; at the end nothing is recorded as reviewed, so the next pass re-asks decisions near changed code | No (2.15.0 text already said "empty if it printed none") | `test_take_then_collect_degrades_to_nothing_recorded` |
| Snapshot collection before scoring (`worktree_snap.py collect`) | none of its three lines; the pass continues | continues with all three values empty: decisions are re-asked rather than kept, and Close out refuses until a later pass records what it reviewed | **Wording added** (the text now says what "no lines at all" means); the behavior is the 2.15.0 empty-values fallback | `test_empty_collect_values_cannot_keep_a_decision`, `test_empty_collect_values_cannot_close_out` |
| "No new changes since pass N" stop line (`scope_trust.py range-line --form stop`) | nothing from the fence | **STOP**: the model may not write the "No new changes" line itself | **Wording added**; it was already a stop point, but the line could have been written by hand | sentence lock + house STOP check |
| `Reviewed:` line in the report (`scope_trust.py range-line`) | `Reviewed: range could not be read`; the report renders | continues; nothing later trusts a range | No | `test_missing_range_line_cannot_vouch_for_a_range` |
| Recording how far this machine reviewed (`scope_trust.py record`) | no record line | continues; the next pass asks where to start | **Wording added** ("no line at all" = `not-written`) | `test_missing_scope_record_cannot_start_the_next_pass_from_it` |
| Git-safety check after the agents (`gitsnap.py compare` + `gitguard.py notices`) | "GIT STATE CHANGED DURING THE REVIEW — pass halted (rc=2)" | stops | No (the wording names the wrong cause; recorded, allowed by D-05) | BRANCH_ROWS row + `git-safety` lock |
| Three helper commands the prose names (Finalize gate check, Codex gate example, chunk budgets) | Python's one refusal line | informational: no value flows on | No | Tier A (69-02) + lock |

No row moved from its planned ruling, and every degrade fixture passed.

Known wording, recorded and not changed (D-05 allows it because both are still stops): when the real cause is a missing helper, the 90-finalize.md finalize-inputs `*` arm says "carry_state.py failed" and the git-safety `*` arm says "GIT STATE CHANGED".

## Safety fixture evidence (each with a control)

- **Snapshot take:** a live collect with `--before ''` on a state that has a reviewed tree printed `REVIEWED_TREE=`, `NEARBY_LINE_RANGES=` and `REMOVED_LINE_RANGES=`, all empty. Control: a real take, then collect, printed a 40-hex tree and `{}`.
- **Keep a decision:** pass 1 deferred a finding at line 40, and line 37 was then edited. The true `NEARBY_LINE_RANGES` was `{"src/a.py":[[37,37]]}`, so the live score.py re-asked the decision. The degraded envelope (key omitted, removed empty) re-asked a superset of that. Control: a forged `{}` kept it. Forced re-ask: a 3-line insertion moved a decided record from 40 to 43. With an empty `REMOVED_LINE_RANGES=` the record was re-asked. Control: the true values `{}`/`{[1,3]}` kept it.
- **Close out:** a pass entry with no `reviewed_tree` went through the live 90-finalize.md finalize-inputs fence. Result: `action: refuse`, `report: null`, stale cause `unverifiable`, state file bytes unchanged, no REVIEW.md. On the next pass, a degraded collect printed all three values empty again. With a fresh snapshot, nearby and removed stayed empty. Control: the same pass with a reviewed tree gave `action: write`.
- **Range line:** the AST walk of the 37 shipped scripts found no string constant `diff_range`. Mutant: a scratch source with one was reported. The live bind fence printed identical lines when `diff_range` was absent, made up, or true. The live record fence with `--expect ""`, and with a commit other than the saved head, printed `SCOPE_RECORD=not-written` and left `.git` unchanged. Control: the true head printed `written`.
- **Scope record:** pass B was saved without running the record step. With no private copy, the bind printed `SCOPE_STATUS=no-record`. With an earlier copy for A, it printed `SCOPE_STATUS=mismatch`. Neither printed `LAST_REVIEWED_SHA=<B>`. Control: after the record step ran for B, the bind printed `LAST_REVIEWED_SHA=<B>` and `SCOPE_BASIS=trusted`.

## Added sentences (verbatim)

- 05-state.md, at the end of the stop-line placeholder paragraph (step 4): `If the fence prints neither a \`STOP_LINE=\` line nor a refusal, STOP: it has not run, and the "No new changes" line is never written by hand.`
- 30-collect-score.md, first sentence after the third collect fence: `A collect fence that prints none of the three lines (no \`REVIEWED_TREE=\` line) did not run: treat all three values as empty, so nothing is recorded as reviewed and the next pass re-asks; never fill them in by hand.`
- 45-persist.md, at the end of the scope-record paragraph: `A fence that prints no \`SCOPE_RECORD=\` line at all (the helper did not run) means the same as \`SCOPE_RECORD=not-written\`.`

40-render.md is not modified by this plan (row 9 stays CITE).

## Byte table

| File | Before | After | Delta |
|------|-------:|------:|------:|
| phases/review/05-state.md | 33208 | 33349 | +141 |
| phases/review/30-collect-score.md | 50331 | 50546 | +215 |
| phases/review/40-render.md | 26096 | 26096 | 0 |
| phases/review/45-persist.md | 12266 | 12388 | +122 |
| **Total** | 121901 | 122379 | **+478** (< 900) |

No fence line changed: `git diff -U0 1fe20a75 -- plugins/vibe-check/phases | grep -E '^[+-] *(python3|if |case |\[ )'` printed nothing. No helper call was added, so EXPECTED_COUNTS is unchanged and test_helper_invocation_safe.py passes.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The `case-rc` rule as written would misclassify the two after-check fences**
- **Found during:** Task 1
- **Issue:** `fixcheck.py after` (agents/fix.md and 50-fix-loop.md) stores `rc=$?` and prints `after-check exit $rc`. The prose then branches on it (non-zero -> undo). There is no `case` in the fence, so the plan's rule called these `none`: 14 `none` calls in 13 fences instead of the expected 12 in 11. Per the plan, that would have been a stop-and-report finding.
- **Fix:** `case-rc` also accepts a stored exit code that the fence prints, since the prose branches on that printed value. The research site table already described these two sites as "echo rc (non-0 -> undo)" next to the other rc consumers. Their BRANCH_ROWS rows use `done_literal="after-check exit 0"`: with the helper missing the fence prints `after-check exit 2`, which is not done, and the stand-in prints `exit 0`, which is done.
- **Cost if wrong:** If these are meant to count as `none`, they need two more rulings, a CITE of "the after-check exit was anything other than 0, undo" in each file. The behavior is already a stop (undo), so no sentence would be added.
- **Files modified:** test_helper_consumers.py
- **Commit:** 8795c53e

**2. [Rule 3 - Blocking] Rulings grouped per fence group, not one row per fence**
- **Found during:** Task 2
- **Issue:** One sentence covers the four take fences, and another covers the three collect fences. With one ruling per fence, removing a shared sentence would change the problems of the sibling rows, which contradicts the mutant test's "every other row unchanged" claim.
- **Fix:** NO_BRANCH_RULINGS has 9 rulings, following the plan's own grouping (1-4, 5-7, 8, 9, 10, 11, plus the 3 prose sites). Each ruling lists its fences, and a test asserts that the rulings cover exactly the 11 walked fences, each once. Row 9 carries two CITE fragments (40-render.md and 45-persist.md), and each gets its own removal mutant.
- **Cost if wrong:** None for coverage, since every fence is still tied to one ruling and one sentence.
- **Commit:** 1fe20a75

**3. [Rule 3] The house STOP check applies only to silent stop rows**
- **Issue:** The plan says stop rows must also pass `tsbp.silent_fence_problems`. Row 11 (git-safety) is not silent: it prints its halt line, so the house "neither a … line nor" sentence does not apply.
- **Fix:** A ruling carries a `silent` literal only for the stop-line row. Row 11 is locked by its CITE fragment alone.
- **Cost if wrong:** Low. Row 11's stop is also proven by its BRANCH_ROWS row.

## Assumption Drift (advisory)

**1. Fences run from a script file, not on stdin**
- **Found during:** Task 1
- **Planned:** run fences with `thi.run_in` (script on the shell's stdin).
- **Actual:** `run_script` writes the fence to a file and runs it with stdin at /dev/null. The stand-in drains a piped stdin, `[ -p /dev/stdin ]`, so upstream writers never take SIGPIPE under `pipefail`. Draining the shell's own script stdin would eat the rest of the fence.
- **Cost if wrong:** None for the verdicts. The fence text is the same either way.

**2. The collect "does not heal" claim, stated precisely**
- **Planned:** "the next pass's three values are empty again".
- **Actual:** That holds when the next pass is also degraded (no snapshot). With a working snapshot, the next pass records its own reviewed tree, which is legitimate: its reviewers read it. Its since-review and removed ranges stay empty, so nothing about the unrecorded pass is trusted. The test asserts both.

## Pending (Phase 71)

Whether the model obeys the three new sentences in a live session (no hand-written "No new changes" line, no filled-in collect values, reading no `SCOPE_RECORD=` line as not-written) can only be seen live. It is recorded as pending, not passed.

## Known Stubs

None.

## Threat Flags

None. T-69-23..27 and T-69-32 are covered as the plan lists; T-69-27 (live obedience) is pending for Phase 71.

## TDD Gate Compliance

`test(69-05)` 8795c53e (passing tests) and `test(69-05)` 1fe20a75 (RED: the sentence lock fails by AssertionError on the 3 ADD rows) come before `feat(69-05)` 0f1ce15e (GREEN).

## Self-Check: PASSED

- FOUND: plugins/vibe-check/scripts/test_helper_consumers.py (1298 lines, 17 tests; contains `class D06`, `NO_BRANCH_RULINGS`, `SAFETY_TESTS`, `consumer_class`, `tier_a_calls`)
- FOUND: commits 8795c53e, 1fe20a75, 0f1ce15e
- Instruction greps: `neither a \`STOP_LINE=\` line nor` (05-state.md), `none of the three lines` + `REVIEWED_TREE=` (30-collect-score.md), `SCOPE_RECORD=\` line` (45-persist.md)

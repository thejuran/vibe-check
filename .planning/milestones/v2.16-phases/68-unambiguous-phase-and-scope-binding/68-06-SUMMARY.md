---
phase: 68-unambiguous-phase-and-scope-binding
plan: 06
subsystem: review-scope
tags: [range-allowlist, pr-ref-allowlist, prose-fence, 999.48, OQ-2, BIND-03]
requires: ["68-03", "68-04"]
provides:
  - "00-scope.md range mode: first fence `scope_bind.py range` (typed range in a quoted here-document VC_TYPED_RANGE_7f3a, body and terminator at column 0), prints RANGE=; every run incl. --finalize"
  - "00-scope.md PR mode: first fence `scope_bind.py pr --remote \"$(git remote get-url origin 2>/dev/null)\"` (VC_TYPED_PR_c41d), prints PR_REF= and PR_TARGET=; no gh, no network"
  - "every later range / PR site substitutes the printed literal inside double quotes (\"<range>\" / \"<pr-ref>\"); no bare <ref> command placeholder left under phases/"
  - "test_scope_bind_prose.py: Repro999_48, RangeFence, PrFence, RangeFenceMutants, PrFenceMutants; range_site_problems, pr_site_problems (EXEMPT_TEXTS with expiry), mode_journey, stub_gh, recording_stubs, pr_repo, range_repo; SILENT_FENCE_SITES gains RANGE= and PR_REF="
affects: [68-08, 68-09, 68-10]
tech-stack:
  added: []
  patterns:
    - "typed text reaches a shell only as the body of a quoted here-document; every later site takes the helper's printed literal inside double quotes"
    - "a mode journey runs every fence of the mode in order as the model would, so 'stops before anything else runs' is tested, not asserted from prose"
key-files:
  created: []
  modified:
    - plugins/vibe-check/phases/review/00-scope.md
    - plugins/vibe-check/phases/review/10-triage.md
    - plugins/vibe-check/phases/review/30-collect-score.md
    - plugins/vibe-check/phases/review/40-render.md
    - plugins/vibe-check/phases/review/45-persist.md
    - plugins/vibe-check/phases/deep-review/2c-codex-kickoff.md
    - plugins/vibe-check/scripts/test_scope_bind_prose.py
    - plugins/vibe-check/scripts/test_diff_ranges.py
    - plugins/vibe-check/scripts/test_worktree_snap.py
    - plugins/vibe-check/scripts/test_scope_trust_prose.py
decisions:
  - "The PR fence keeps `git remote get-url origin` (no existing lock rejected it), so the `git config --get remote.origin.url` fallback was not needed"
  - "The prose says `PR_REF=<reference>` (not `<ref>`) so the site lock can forbid every bare `<ref>` outside the three exempt texts"
  - "Old-side PR and range payloads end with `; :` so the payload runs the same on BSD and GNU `touch` whatever flags follow the placeholder"
metrics:
  duration: "~55 min (incl. full suite)"
  completed: 2026-11-29
  tasks: 3
  files: 10
---

# Phase 68 Plan 06: Range and PR reference checked once, reused as printed literals Summary

Range mode and PR mode of `00-scope.md` now each start with one check fence that reads the typed text from a quoted here-document and runs `scope_bind.py range` / `scope_bind.py pr` before any other command, on every run including `--finalize`. A refused value stops the review with the helper's message and nothing else runs. Every later use (the diff, the triage stat, Phase 3's range row and collect call, the render arguments, the persisted `diff_range`, the Codex kickoff endpoints, every `gh` call) substitutes the printed `RANGE=` / `PR_REF=` literal inside double quotes. On the literal 2.15.0 prose (d5acc19) the same payloads create the marker file.

## Commits

| Task | Commit | Subject |
|------|--------|---------|
| 1 (RED) | 0b09479d | test(68-06): 999.48 and PR-reference reproductions on 2.15.0; candidate RED |
| 2 (GREEN range) | 62d85145 | feat(68-06): typed range is allowlisted once and reused as a printed literal |
| 3 (GREEN PR) | 5c6b5df9 | feat(68-06): typed PR reference is allowlisted once and reused as a printed literal |

## RED evidence (Task 1)

On 0b09479d:
- `-k "repro_999_48 or repro_pr_ref"`: 3 passed, 14 subtests. Every old-side row creates the marker.
- Candidate selection (`range_allowlist_fence or pr_ref_fence or range_sites or pr_ref_sites or range_accepted or range_and_pr or range_prose_stops or pr_ref_prose_stops`): exit 1, 44 failed (counting subtests), 113 `AssertionError` lines, no import/name/syntax/type/key/attribute error. The tail line holds no "error".
- `grep -c "stub_gh("` = 5; `grep -c "git fetch\|git pull\|git push\|ls-remote"` = 0. No file under `phases/` changed.

## Reproductions on d5acc19 (old side, byte-identical materialized files)

| Old site | Payloads that create the marker |
|----------|---------------------------------|
| 00-scope.md range fence `git diff <range>` | `main..$(touch PWNED)`, ``main..`touch PWNED` ``, `main..feat; touch PWNED; :` |
| 00-scope.md snapshot fence `--range "<range>"` | quote-break `main..x"; touch PWNED; "` |
| 30-collect-score.md range row `git diff ... <range>` | the three range payloads |
| 10-triage.md `{{git diff --stat <range>}}` | the three range payloads |
| 00-scope.md PR-head fence `gh pr view <ref> --json headRefOid` | `1; touch PWNED; :`, `https://x/o/r/pull/1$(touch PWNED)` (stub `gh` on PATH) |
| 00-scope.md PR diff fence `gh pr diff <ref> --patch` / `gh pr view <ref> --json title,...` | the same two |

## Site table (before -> after)

| File | Before (d5acc19 / branch base) | After |
|------|-------------------------------|-------|
| 00-scope.md mode 3 heading | `$SCOPE_ARGS` matches `<ref>..<ref>` | contains `..` (and is not PR mode); `..` text always goes to the range check |
| 00-scope.md range mode | snapshot fence first | range-check fence first, then snapshot `--range "<range>"` (same literal) |
| 00-scope.md range diff | `git diff <range>` | `git diff "<range>"` |
| 10-triage.md | `{{git diff --stat <range>}}` | `{{git diff --stat "<range>"}}` + sentence naming the literal printed after `RANGE=` |
| 30-collect-score.md range row | `... --dst-prefix=b/ <range>` | `... --dst-prefix=b/ "<range>"` + the literal named |
| 30-collect-score.md Range route | "substitute the same `<range>` literal the range row used" | "substitute the literal printed after `RANGE=` by 00-scope.md for `"<range>"`" |
| 40-render.md range row | "(the same `<range>` literal ...)" | "(`"<range>"` is the literal printed after `RANGE=` ...)" |
| 45-persist.md `diff_range` | "Range: the range text as the user gave it. PR: `pr:<ref>`" | "Range: the literal printed after `RANGE=` by 00-scope.md, copied unchanged. PR: `pr:` followed by the literal printed after `PR_REF=`" |
| 2c-codex-kickoff.md | `RANGE_A="<range only: A of A..B>"`, `gh pr view <ref>` in PR_HEAD_SHA | endpoints are the text before/after `..`/`...` of the `RANGE=` literal, never the typed arguments; `gh pr view "<pr-ref>"` with the `PR_REF=` literal named |
| 00-scope.md PR mode | PR-head fence first, `gh pr view <ref>` | PR-check fence first, then `gh pr view "<pr-ref>"`; PR-head guard lines byte-identical to d5acc19 (checked with `grep -cxF` on both sides) |
| 00-scope.md PR diff + range source | `gh pr diff <ref> --patch`, `gh pr view <ref> --json title,...`, `gh pr diff <ref> --color never` | `"<pr-ref>"` in all three |
| 30-collect-score.md PR row + PR route | `gh pr diff <ref> --color never`, `gh pr view <ref>` | `"<pr-ref>"` + the literal named |

Left unquoted on purpose (exempt by exact text, and the lock fails if a listed file loses its text): `Run `/review <range>` again, then Close out.` and `Run `/review <ref>` again, then Close out.` in 90-finalize.md, and `{"refs": [<ref>,` in 90-finalize.md and 50-fix-loop.md. Neither file was touched (`git diff --stat` empty).

## Needle changes in existing tests (only the needle; no assertion weakened)

| Test | Before | After |
|------|--------|-------|
| test_diff_ranges.py `TestProseRangeFence.test_fence_shape` | `"git diff %s <range>" % flags` | `'git diff %s "<range>"' % flags` |
| same | `"gh pr diff <ref> --color never"` | `'gh pr diff "<pr-ref>" --color never'` |
| test_worktree_snap.py `test_snapshot_is_taken_before_each_reviewed_diff` | `"   git diff <range>\n"`, `"gh pr diff <ref> --patch"` | `'   git diff "<range>"\n'`, `'gh pr diff "<pr-ref>" --patch'` |
| test_worktree_snap.py PR route `fill` | `fence.replace("<ref>", "7")` | `fence.replace("<pr-ref>", "7")` |
| test_scope_trust_prose.py `DIFF_RANGE_NEEDLES` | `"the range text"`, `"pr:<ref>"` | `` "printed after `RANGE=`" ``, `` "`pr:` followed by the literal printed after `PR_REF=`" `` |

test_scope_bind_prose.py: `run_shell` gained an optional `extra_env` (default none, existing callers unchanged); `SILENT_FENCE_SITES` gained the `RANGE=` and `PR_REF=` rows. No `test_footprint.py` size pin failed.

## Mutant table

Each mutant first shows the live text passes the same check.

| Mutant test | Change | What trips |
|-------------|--------|------------|
| test_mutant_range_site_unquoted_trips | `git diff "<range>"` -> `git diff <range>` | range_site_problems reports exactly that 00-scope.md line |
| test_mutant_range_check_fence_removed_trips | range-check fence removed | the range journey with `HEAD@{1}..HEAD` reports "not refused" |
| test_mutant_range_heredoc_unquoted_trips | `<<'VC_TYPED_RANGE_7f3a'` unquoted | `main..$(touch PWNED)` creates the marker |
| test_mutant_range_heredoc_terminator_indented_trips | terminator indented 3 spaces | heredoc_column_problems reports it; the fence exits 0 and prints nothing |
| test_mutant_range_silent_fence_stop_sentence_removed_trips | only the range STOP sentence removed | silent_fence_problems reports exactly the `RANGE=` site (PHASE_DIR=, FINALIZE_MODE=, ARGS_READ=1 sentences still present) |
| test_mutant_pr_ref_site_unquoted_trips | `gh pr diff "<pr-ref>" --patch` unquoted | pr_site_problems reports exactly that line; range_site_problems reports nothing |
| test_mutant_pr_check_fence_removed_trips | PR-check fence removed | the PR journey with `13$(touch PWNED)` reports "not refused" and the marker is created |
| test_mutant_pr_heredoc_unquoted_trips | `<<'VC_TYPED_PR_c41d'` unquoted | `13$(touch PWNED)` creates the marker |
| test_mutant_pr_heredoc_terminator_indented_trips | terminator indented | lock reports it; the fence exits 0 and prints nothing |
| test_mutant_pr_silent_fence_stop_sentence_removed_trips | only the PR STOP sentence removed | silent_fence_problems reports exactly the `PR_REF=` site |
| test_mutant_pr_remote_argument_emptied_trips | `--remote "$(git remote get-url origin 2>/dev/null)"` -> `--remote ""` | number and same-repository address print different PR_TARGET values |
| test_mutant_pr_prose_one_form_advice_restored_trips | the "are the same review" sentence replaced by one-form advice | one_review_problems reports both the missing phrase and the advice |

## Verification run

- Task 2 verify: selection 14 passed; the five modules 411 passed, 345 subtests. `mutant_range` selects 5. Prose-reading modules (21 more, incl. test_scope_args, test_tracecheck, test_step_count) 1915 passed, 1 skipped (baseline skip).
- Task 3 verify (8 modules): 538 passed, 1015 subtests, exit 0, no new skip. `-k "pr_ref_fence or mutant_pr"`: 14 passed. `-k "pr_ref or range_sites or mutant or heredoc_fence_lines"`: 35 passed.
- Acceptance greps: `scope_bind.py" range` 1; `scope_bind.py" pr` 1; `remote get-url origin` 1 on the same line; bare `<range>` lines 0; `^<range as typed>$` 1, `^VC_TYPED_RANGE_7f3a$` 1, `^<PR reference as typed>$` 1, `^VC_TYPED_PR_c41d$` 1; `git diff "<range>"` 1; `git diff --stat "<range>"` 1; 45-persist `printed after `RANGE=`` 1; `HEAD@{1}` 2; `use the same form` 0; `are the same review` 1; `<ref>` outside exempt texts 0; `gh pr [a-z]* <ref>` 0; `gh pr view "<pr-ref>" --json headRefOid` 1.
- Plan verification: `test_scope_trust.py -k range_line` 17 passed (unchanged).
- Full suite: see below.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Prose vs lock] `PR_REF=<ref>` in the prescribed intro text**
- **Found during:** Task 3
- **Issue:** The plan's PR intro sentence says "The fence prints `PR_REF=<ref>`", which is a bare `<ref>` and fails the plan's own `<ref>` site lock and acceptance grep.
- **Fix:** wrote `PR_REF=<reference>`.
- **Cost if wrong:** none; display text only.
- **Commit:** 5c6b5df9

**2. [Rule 3 - Payload portability] old-side payloads end with `; :`**
- **Issue:** `1; touch PWNED` followed by the prose's `--json ...` / `--patch` relies on BSD `touch` treating those as file names; GNU `touch` rejects them and creates nothing.
- **Fix:** separator payloads are `1; touch PWNED; :` and `main..feat; touch PWNED; :`; the `$(...)` and backtick payloads are as planned.
- **Cost if wrong:** none; the reproduction is stronger, not weaker.

**3. [Rule 3 - Quote-break on an unquoted site] quote-break reproduced at the quoted snapshot site**
- **Issue:** a quote-break payload does nothing at the unquoted `git diff <range>` site (the `"` opens a quote rather than closing one); there a plain `;` separator is the break.
- **Fix:** the `git diff <range>` fence is reproduced with dollar, backtick and separator payloads; the quote-break is reproduced at the d5acc19 snapshot fence's `--range "<range>"`, also reached by the typed range.
- **Cost if wrong:** low; both sites are on the old side and both run the payload.

**4. [Rule 2 - Extra locks] terminator-indented mutants for both fences**
- Added test_mutant_range_heredoc_terminator_indented_trips and test_mutant_pr_heredoc_terminator_indented_trips (the column rule's silent failure, observed as (0, "", "")).

### Interpretations recorded
- The refusal tests run a mode journey (every fence of the mode in order, as the model would) so "a refused value runs nothing else" is observed, not inferred.
- The silent-fence mutants evaluate all sites except the other mode's new row, so the range mutant can turn green before Task 3 adds the PR sentence; after Task 3 both full-site checks pass.
- `range_site_problems` and `pr_site_problems` also report vacuity (no quoted site at all) and a file using the quoted placeholder without naming the printed literal.

## Assumption Drift (advisory)

- **Found during:** Task 3. **Planned:** the PR-mode prose "tells the user to keep to one form of the reference" and must stop doing so. **Actual:** no such advice exists under `phases/`, in README, or anywhere at d5acc19 (`git grep -i "same form"`). **Why:** the advice was described in planning, not shipped. The lock (`are the same review` once, `use the same form` absent) and its mutant were added anyway, so the advice cannot be added later. **Cost if wrong:** none.

## Known Stubs

None. `PR_TARGET=` is printed but not yet consumed: Phase 0.5's owner check and Phase 4.5's owner record wire it in 68-08 (by plan).

## Threat Flags

None beyond the register. T-68-24, T-68-25, T-68-26, T-68-26b, T-68-26c and T-68-27b are mitigated by the tests and mutants above. T-68-27 (the model pasting raw typed text at a later site) stays transferred to the Phase 71 live checks.

## TDD Gate Compliance

RED `test(68-06)` 0b09479d precedes GREEN `feat(68-06)` 62d85145 (range) and 5c6b5df9 (PR). No refactor commit.

## Full suite

Run on 5c6b5df9 (wave 4 has this one plan; every plan of the wave is committed). Command: `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`.

Result: exit 0, 5208 passed, 3 skipped, 8433 subtests passed, in 593.60s.
- The 3 skips are the baseline macOS non-UTF-8 folder-name skips: test_closeout_fresh.py:1630, test_closeout_fresh.py:1638 and test_scope_trust.py:1204. No new skip.
- The 2 warnings are the existing GridSummary lines.
- Baseline after 68-05: 5174 passed + 1 failure that 20955081 fixed; this run confirms that fix in a full run. This plan adds 34 tests.

## Self-Check: PASSED

Files present: 00-scope.md, test_scope_bind_prose.py, 68-06-SUMMARY.md. Commits 0b09479d, 62d85145, 5c6b5df9 present; none deletes a file.

## State updates

STATE.md (plan 7 of 10, last activity, next step) and ROADMAP.md (68-06 checked) committed in a0f99205. `requirements.mark-complete BIND-03` was run and then reverted: plans 68-07 to 68-10 also carry BIND-03, and 68-03 to 68-05 left it Pending, so it stays Pending until the phase gate.

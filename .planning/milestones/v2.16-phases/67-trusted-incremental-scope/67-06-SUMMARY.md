---
phase: 67-trusted-incremental-scope
plan: 06
subsystem: review Phase 4 (render) / Phase 4.5 (persist) / README
tags: [scope-trust, range-line, render, persist, docs]
requires: [67-03 range-line helper, 67-05 SCOPE_BASIS / WIDER_LABEL / LAST_REVIEWED_SHA carried literals]
provides:
  - "40-render.md: range-line fence + route table; {{RANGE_LINE}} under the Summary line and first in the zero-findings block"
  - "templates/output-format.md: {{range_line}} under both Summary lines"
  - "45-persist.md: diff_range canonical value row (DIFF_RANGE= literal / range text / pr:<ref> / --all)"
  - "README: plain-language note on the resume question, the scripted-run stop, full PR/range coverage and the Reviewed: line"
  - "test_scope_trust_prose.py: RenderRangeLine and PersistDiffRange locks with mutants, fence runs per route and basis"
affects: [67-07 (phase gate: SCOPE-02 evidence, replay record)]
tech-stack:
  added: []
  patterns: ["fence read from prose, route arguments substituted for one placeholder run, fresh bash -s", "lock returns problems + mutants per needle", "unchanged-block check against the phase base commit"]
key-files:
  created: []
  modified:
    - plugins/vibe-check/phases/review/40-render.md
    - plugins/vibe-check/templates/output-format.md
    - plugins/vibe-check/phases/review/45-persist.md
    - README.md
    - plugins/vibe-check/scripts/test_scope_trust_prose.py
decisions:
  - "The fence carries one argument run of four placeholders; each route replaces that whole run with its row of the route table (arguments not listed are left out), so PR / range / --all never pass a basis or base"
  - "In 40-render.md the header template has one blank line between the Summary line and {{RANGE_LINE}} (so it renders as its own line in markdown); output-format.md has the token directly under each Summary line, as the plan specifies"
  - "README note is headed 'Changes after 2.15.0 (not yet released)' and placed above the 2.15.0 block; no version number invented"
  - "The diff_range row says nothing reads the value back to decide what the next pass reviews (trust rests on the private copy only)"
metrics:
  duration: "~35 min of work plus the full-suite run"
  completed: 2026-11-20
  tasks: 2
  files: 5
---

# Phase 67 Plan 06: Effective range on every report, persisted in diff_range Summary

Every review report now carries one `Reviewed: ...` line directly under its Summary line. This holds on every route (default, GSD, range, PR, `--all`), on pass 1, and in the zero-findings report. The line is the literal that `scope_trust.py range-line` printed, rendered as inert display text. The persisted pass keeps the effective range in its existing `diff_range` key, with no schema change. The README explains the new resume behaviour in plain terms.

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 (RED) | 3df8b497 | test(67-06): every report states the effective range (RED) |
| 1 (GREEN) | cac3ebfb | feat(67-06): state the effective range on every report |
| 2 (RED) | ebac01d0 | test(67-06): persisted diff_range rule and schema unchanged (RED) |
| 2 (GREEN) | 16fc0472 | feat(67-06): persist the effective range; README resume note |

## What changed

- **40-render.md.** A new paragraph, "**Effective range line (every report, pass 1 included).**", sits before the header template. It holds:
  - one bash fence: `scope_trust.py" range-line --root "$(git rev-parse --show-toplevel)" --mode "<default|gsd|range|pr|all>" --pass "<pass-number>" --basis "<scope-basis>" --base "<effective-base-sha>"`;
  - the six-row route table (default pass 1, GSD pass 1, default or GSD pass >= 2, range, PR, `--all`);
  - the literal rules: `SCOPE_BASIS=`, `LAST_REVIEWED_SHA=`, `PHASE_START=` and `WIDER_LABEL=`, with `--wider-label` passed only for `widened` / `chosen`, and the basis never upgraded by hand;
  - PR and range reports always show their full range;
  - the `RANGE_LINE=` literal is inert display text; in `--all` mode it goes under the 40-render-all.md Summary variant;
  - on a non-zero exit the report shows `Reviewed: range could not be read` and continues;
  - the `DIFF_RANGE=` literal is carried to Phase 4.5.
  `{{RANGE_LINE}}` was added under the Summary line of the header template and as the first line of the zero-findings block. 40-render-all.md is unchanged (checked against a2f86b71).
- **templates/output-format.md.** `{{range_line}}` sits directly under each of the two `**Summary:**` lines.
- **45-persist.md.** One new "Field values" row for `diff_range`, after the `mode` row:
  - default / GSD: the `DIFF_RANGE=` literal, two full ids; on a default pass 1 both are HEAD;
  - range: the range text;
  - PR: `pr:<ref>`;
  - `--all`: the string `--all`.
  The pass-entry JSON block and "Nothing else goes into the pass entry" are unchanged. future-schema.json and state_shape.py show no diff against a2f86b71.
- **README.md.** A six-bullet note above the 2.15.0 block covers the `.git` note, when the review asks and why, the stop on scripted runs (`TURINGMIND_NONINTERACTIVE`), full PR and range coverage, the `Reviewed:` line, and that deleting the note is safe.

## Tests (observed)

- Task 1 RED (after 3df8b497): `-k "render_lock or range_line"` gave 35 failed, 8 passed. The 8 passes are pre-existing 67-05 `range_line_stop` tests that match the `-k` filter.
- Task 1 GREEN: `-k "render_lock or range_line"` gave 12 passed, 32 subtests. Verify suite (test_nv_render, test_confirmed_fix, test_recovery_pairs, test_verified_fixes, test_carry_writers, test_footprint, test_cross_call_vars): 357 passed, 808 subtests. Every module that reads 40-render.md or output-format.md (including docs/design/lean-v2.15/tools/test_baseline_page.py): 348 passed, 922 subtests.
- Task 2 RED (after ebac01d0): `-k diff_range` gave 5 failed, 4 passed. The schema-unchanged, shape, new-pass-key mutant and NOTHING_ELSE subtests already held before the edit.
- Task 2 GREEN: `-k diff_range` gave 6 passed, 4 subtests. Verify suite (test_scope_trust_prose, test_state_shape, test_carry_writers, test_worktree_snap): 299 passed, 614 subtests. `git diff --quiet a2f86b71 -- future-schema.json state_shape.py` exits 0.
- Acceptance greps:
  - 40-render.md: `scope_trust.py" range-line --root` 1; `{{RANGE_LINE}}` 3 (header, zero-findings, and once in the paragraph that names the token); "pass 1 included" 1.
  - output-format.md: `{{range_line}}` 2.
  - 45-persist.md: `printed after \`DIFF_RANGE=\`` 1; "Nothing else goes into the pass entry" 1.
  - README.md: `TURINGMIND_NONINTERACTIVE` 1; `Reviewed:` 1.
- **Full offline suite:** `pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` -> **4977 passed, 3 skipped, 7566 subtests, 0 failed** (1043 s). That is 4963 + 14 new tests, with the same 3 skips. pytest reported 2 warnings. test_scope_trust_prose.py on its own reports none, so they come from elsewhere; whether they predate this plan was not checked (67-05's summary does not list warnings).
- stdlib gate: `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` -> "36 shipped .py files; third-party imports: none", rc 0.

## Mutation checks

| Guard | Mutant | Result |
|-------|--------|--------|
| render_holds | range-line fence deleted | lock reports (test_render_lock_mutant_fence_deleted) |
| render_holds | header `{{RANGE_LINE}}` deleted | lock reports |
| render_holds | zero-findings `{{RANGE_LINE}}` deleted | lock reports |
| render_holds | either `{{range_line}}` in output-format.md deleted | lock reports (2 subtests) |
| render_holds | each needle / route row removed | lock reports (12 subtests) |
| fence runs | throwaway prose edit: `--form stop` appended to the fence | 18 fence subtests failed; file restored and `cmp` confirmed |
| diff_range_holds | row deleted | lock reports |
| diff_range_holds | each needle and "Nothing else goes into the pass entry" removed | lock reports (4 subtests) |
| diff_range_holds | a new `range_reason` key in the pass-entry JSON | lock reports |

Fence runs covered these cases, all in a fresh `bash -s` in a ScopeRepo:
- default pass 1 (`DIFF_RANGE=<HEAD>..<HEAD>`);
- GSD pass 1 with a phase start (`DIFF_RANGE=<B0>..<HEAD>`) and with an empty one;
- range, PR and `--all` (no `DIFF_RANGE=` line);
- on default and GSD, every pass-2 basis: trusted, confirmed, widened with each label, and chosen with each label (the chosen line never contains "widened").

Each case printed exactly one `RANGE_LINE=` line.

**Test files edited outside this plan's files_modified list:** none.
**Named-growth pins:** none moved (test_footprint passed unchanged).

## Deviations from Plan

### Auto-fixed / adjusted

**1. [Rule 2 - test shape] Two RED commits in addition to the two task commits**
- **Found during:** Tasks 1 and 2.
- **Issue:** tdd_mode needs a RED gate before GREEN. The plan names only one commit per task.
- **Fix:** each task has a `test(67-06)` RED commit followed by its planned `feat(67-06)` commit, with the planned message.
- **Cost if wrong:** none. The extra commits change no tests.

**2. Extra locks beyond the plan's minimum**
- The render lock also requires `printed after \`DIFF_RANGE=\`` and the `Reviewed: range could not be read` fallback in the paragraph.
- The diff_range lock also requires the row to sit directly after the `mode` row, and the pass-entry JSON block to match a2f86b71 byte for byte. This guards against a new key, with its own mutant.

## Assumption Drift (advisory)

None material.

## Known Stubs

None. Every route now has a source for the line: the helper's fixed fragments, filled from the literals Phase 0 / 0.5 print.

## Threat Flags

None beyond the plan's threat model:
- T-67-07: the line is on every report shape and `diff_range` is persisted.
- T-67-08: the line is inert display text built only from fixed fragments and short shas.
- T-67-06: the PR and range route rows pass no basis or base.

## Issues for the phase gate (67-07)

- Whether the line actually appears in a live report is untested. The tests cover the prose placement and the fence output only. Rendering is Claude following the prose, which only a live run shows.

## TDD Gate Compliance

RED 3df8b497 came before GREEN cac3ebfb. RED ebac01d0 came before GREEN 16fc0472.

## Self-Check: PASSED

- FOUND: 40-render.md, output-format.md, 45-persist.md, README.md, test_scope_trust_prose.py (all modified, committed)
- FOUND: commits 3df8b497, cac3ebfb, ebac01d0, 16fc0472
- No file deletions in any commit

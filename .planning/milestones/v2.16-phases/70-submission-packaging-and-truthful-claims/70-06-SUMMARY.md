---
phase: 70-submission-packaging-and-truthful-claims
plan: 06
subsystem: plugin instruction text (cost claims)
tags: [cost-claims, estimate-gate, truthful-claims, mutants]
requires: []
provides:
  - "test_public_claims.py: dollar_claim_problems / estimate_gate_problems / cost_note_problems locks (70-07 extends with root README claims)"
affects:
  - "--all estimate gate output (phases/review/03-estimate-gate.md)"
  - "/deep-review Cost note"
tech-stack:
  added: []
  patterns: ["pure checker returning named problems + live [] + mutants that assert the text changed"]
key-files:
  created:
    - plugins/vibe-check/scripts/test_public_claims.py
  modified:
    - plugins/vibe-check/phases/review/03-estimate-gate.md
    - plugins/vibe-check/phases/review/20-dispatch.md
    - plugins/vibe-check/commands/deep-review.md
    - plugins/vibe-check/docs/architecture.md
decisions:
  - "Price phrases matched case-insensitively and widened to 'cost anchor', so stale lowercase 'cost bracket' / 'cost anchors' pointers are caught too"
  - "deep-review.md Phase 0.3 pointer (above the Cost note) edited: it told the model to anchor a cost bracket on top-tier prices"
metrics:
  duration: "~45 min (incl. 17 min full suite)"
  completed: 2026-11-30
  tasks: 2
  files: 5
---

# Phase 70 Plan 06: Remove dollar figures from shipped instruction text Summary

The `--all` estimate gate, `/review` model tiering, `/deep-review` Cost note and architecture doc no longer state dollar amounts, per-token prices or dollar brackets. A new lock (`test_public_claims.py`, 15 tests, mutants) fails if any comes back.

## Commits

| Gate | Commit | Message |
|------|--------|---------|
| RED | 5e1e8879 | test(70-06): add failing locks for cost claims in shipped instruction text |
| GREEN | 2d0a5982 | docs(70-06): remove dollar figures and price anchors from shipped instruction text |

RED run: exit 1, AssertionError only (4 failing: test_no_money_claims, test_live_gate, test_live_cost_note, test_billing_phrase_removed); allow/control tests passed; no instruction/doc file in that commit.

## Estimate example block

Before:
```
> Rough cost: **~$2–$6**. Approx time: **several to ~15 minutes**.
> _Estimate, not a quote — actual cost depends on file contents, how many agents triage skips, and prompt-cache hits. Dispatch counts are exact; dollar and time figures are ranges._
```
After:
```
> Approx time: **several to ~15 minutes**.
> _Estimate, not a quote — actual usage depends on file contents, how many agents triage skips, and your plan or API pricing. Dispatch counts are exact; the time figure is a band._
```
(The file/chunk line, agents/chunk line and "Estimated dispatches ... Upper bound" line are unchanged.)

## Gate question

Before: `"About to review {{T}} files in {{N}} chunks (~{{floor}}–{{max}} agents/chunk, ~{{lo_dispatch}}–{{hi_dispatch}} dispatches; rough cost ~${{lo}}–${{hi}}, ~{{time band}}; {{$SELECTION_SKIPPED_COUNT}} skipped at selection). How do you want to proceed?"`

After: `"About to review {{T}} files in {{N}} chunks (~{{floor}}–{{max}} agents/chunk, ~{{lo_dispatch}}–{{hi_dispatch}} dispatches, ~{{time band}}; {{$SELECTION_SKIPPED_COUNT}} skipped at selection). How do you want to proceed?"`

Four options, non-interactive branch and sentence, branch behaviors and the `chunks.py` fence are unchanged (fence verified byte-identical to HEAD~1). The "Cost bracket" bullet was deleted whole; the Cap default-K threshold now reads "about ~30–40 dispatches (roughly the dispatches of a single deep diff pass)".

## Final Cost note paragraph (commands/deep-review.md)

> This is not a measurement, and no dollar figure is given. The top-tier model on `architecture` + `bugs` is the main driver of usage; the two Opus agents `impact` and `test-sufficiency` (the latter, in diff mode, only when coverage data exists) add to every chunk. Choosing Fable as the top tier (`VIBE_CHECK_TOP_MODEL=fable`) uses a more expensive model than the default Opus. Actual cost depends on your plan or API pricing and provider, the size of the diff, and prompt-cache hits. In `--all` mode the estimate gate shows exact dispatch counts and a time band before anything starts. Codex usage is excluded and subject to the user's plan or billing arrangement. Use `/deep-review` as the final pass before a PR or `--finalize`; mid-loop, use `/review`.

## POSITIONAL_ALLOW

- `phases/deep-review/30-codex-collect.md`: `sh -c 'until [ -e "$1" ]; do sleep 2; done'`
- `agents/security.md`: `use a bound parameter ($1) and pass email in the values array`

A full inventory of `$<digit>` in shipped text found only these two positionals; everything else was a money claim.

## Mutants

Money lock (appended to clean `commands/review.md`, each reported): `Typical pass ~$2–5.`; `A pass costs about $0.25.`; `Opus is $5/$25 per MTok.`; `rough cost ~${{lo}}–${{hi}}`; `pass a bound parameter ($1) here`; plus each allow-listed fragment moved into another file is reported.
Listing floor: `commands/deep-review.md` dropped from the listing -> reported; a `docs/efficacy/` path added -> reported.
Estimate gate: time-band line removed; "Upper bound" renamed; `Rough cost: **~$2–$6**.` restored; non-interactive sentence duplicated.
Cost note: Codex billing phrase replaced -> reported.

## Verification (observed)

- Plan verify set (12 test files): 616 passed, 2215 subtests, exit 0.
- Full plugin suite: 4974 passed, 3 skipped, 9927 subtests, exit 0.
- `test_pause_batching.py` unedited (`git diff --quiet HEAD~1` exit 0); SKIP_SHA256 and ESTIMATE_GATE_PIN pass.
- Python 3.11.14 venv: `test_public_claims.py` 15 passed; Python 3.14.5 venv: 15 passed. Failing-ID sets equal (both empty).

## Deviations from Plan

**1. [Rule 1 - Bug] Stale cost-bracket pointer in deep-review.md Phase 0.3**
- **Found during:** Task 1 (inventory)
- **Issue:** Line 96 (above `## Cost note`) told the model "its cost bracket anchors on the top-tier prices ... (the gate file says how)". With the bracket removed, it would tell the model to render a bracket the gate no longer defines. The plan limited deep-review.md edits to the Cost note body to protect SKIP_SHA256; line 96 is outside that hashed section.
- **Fix:** Now reads "its time band skews up one notch (the gate file says how)", which matches the gate's existing "Deep mode skews up one notch".
- **Cost if wrong:** One sentence to revert; SKIP_SHA256 is unaffected (verified green).
- **Commit:** 2d0a5982

**2. [Rule 1 - Bug] Stale "deep cost anchors" note in 03-estimate-gate.md line 19**
- **Fix:** Dropped "and the deep cost anchors" (and the "by Plan 02" planning reference in the same clause).
- **Cost if wrong:** trivial wording.
- **Commit:** 2d0a5982

**3. [Rule 2] Checker widened**
- Price phrases are matched case-insensitively and include "cost anchor", so the two stale pointers above are locked out too. The plan listed "Cost bracket" with a capital C.
- **Cost if wrong:** a future legitimate use of "cost bracket" in prose would need rewording.

## Known Stubs

None.

## Note for Phase 71

The `--all` gate output changed (no cost line, new caveat, new question template). The live rendering of `/review --all` and `/deep-review --all` has not been checked and is a pending live check.

## Self-Check: PASSED

- FOUND: plugins/vibe-check/scripts/test_public_claims.py
- FOUND: 5e1e8879, 2d0a5982

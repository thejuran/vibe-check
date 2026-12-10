---
phase: 70-submission-packaging-and-truthful-claims
plan: 07
subsystem: root README (public claims)
tags: [readme, efficacy-claims, cost-claims, labels, mutants]
requires:
  - "70-06 test_public_claims.py (dollar_claim_problems, POSITIONAL_ALLOW)"
provides:
  - "readme_claim_problems: 11 named README clauses, each with mutants"
affects:
  - "README.md (70-08 edits the setup section next)"
tech-stack:
  added: []
  patterns: ["pure checker returning clause-prefixed problems + live [] + mutants asserting the text changed"]
key-files:
  created: []
  modified:
    - README.md
    - plugins/vibe-check/scripts/test_public_claims.py
decisions:
  - "Codex (configured default) label also applied to the Quick Start comment (line 139) and the Features Models row (line 226), per 'Codex label everywhere in current text'; both locations are in the plan's allowed diff list"
  - "POSITIONAL_ALLOW keyed 'README.md' for the root README; a read_allow_source helper resolves that entry to the repo root so the 70-06 control test still reads the right file"
metrics:
  duration: "~25 min"
  completed: 2026-11-30
  tasks: 2
  files: 2
---

# Phase 70 Plan 07: Truthful README claims Summary

The root README now shows the v2.11 15/15 result beside the stricter 12/15 reading, says the MISS verdict was due to false alarms, says bytes and step counts are not token usage or billing, replaces the dollar ranges with a "What drives usage (not measured)" paragraph, calls the Codex lane "Codex (configured default)", and names Claude models by family. Each statement is locked by a named clause in `test_public_claims.py`.

## Commits

| Gate | Commit | Message |
|------|--------|---------|
| RED | d023e50d | test(70-07): add failing README claims lock, one clause and mutant per statement |
| GREEN | f424ae80 | docs(70-07): make the README's v2.11, size, usage and model statements truthful |

RED run (observed): `-k Readme` exit 1, 12 failed / 7 passed, AssertionError only (no Import/Name/Syntax error); `-k "not Readme"` 15 passed; `git diff --quiet HEAD~1 -- README.md` exit 0. The live-README test reported the clause ids: codex-billing, codex-label, codex-outcomes, model-families, no-money, size-disclaimer, usage-not-measured, v211-both-readings, v211-miss-kept.

## Final v2.11 paragraph opening

> **v2.11 (previous release — last measured).** v2.11 caught 15/15 issues (12/15 under a stricter reading of one diff's titles), but received a MISS verdict due to false alarms. 2.11 was re-measured on the same 12 sealed organic diffs × 3 ... **Result: false alarms 5/18 (sealed literal 8/21, never deciding), catches 15/15 (12/15 under a stricter reading of one diff's titles) — a MISS.**

The rest of the paragraph (false-alarm detail, ship decision, caveats, link to `RESULTS-v2.11.md`) is unchanged. The "Release not B3-measured" paragraph is unchanged.

## Final cost paragraph

> **What drives usage (not measured).** `/deep-review` uses more agents and stronger models than `/review`. The top-tier model on `bugs` and `architecture` is the main driver, and choosing Fable as the top tier (`VIBE_CHECK_TOP_MODEL=fable`) uses a more expensive model. `--all` shows exact dispatch counts and a time band and asks before dispatching. Actual cost depends on your plan or API pricing and provider, diff size and cache hits. Codex usage is excluded and subject to the user's plan or billing arrangement. No dollar figures are published because none could be recalculated from current models and pricing.

## v2.11 headline occurrences

| Location | Disposition |
|----------|-------------|
| README.md line 103 (v2.11 paragraph) | Changed: both readings, owner's sentence; locked by `v211-both-readings` / `v211-miss-kept` |
| README.md lines 109, 111 ("15/15" in the v2.10 paragraphs) | Not v2.11; historical v2.10 record, already carries its 14/15 / 12/15 basis note; unchanged |
| plugins/vibe-check/docs/architecture.md | No "15/15" hit |
| plugins/vibe-check/README.md | No "15/15" hit |

No second public statement of the v2.11 headline exists, inside or outside `files_modified`.

## VERSION_ALLOW

Empty. The grep from the Quick Start heading down found exactly the expected hits (lines 136, 152, 158, 159, 165, 167, 169, 225, 226, 357, 358), all statements of what runs today, all changed in Task 2. The one historical record with a version name (line 113, "a Fable 5.1 session") sits above Quick Start and is untouched.

## Before / after

- **152** before: "...The default is Opus (the `opus` alias — Opus 5 as of the 2026-09-08 price check); Fable 5.1 is opt-in:" / after: "...The default is Opus (the `opus` alias); Fable is opt-in:"
- **158** before: "- **Default (`opus`)** — Opus 5 (as of 2026-09-08); works on every paid Claude tier with no delay. Leave it unset and you're fine." / after: "- **Default (`opus`)** — Opus; works on every paid Claude tier with no delay. Leave it unset and you're fine."
- **159** before: "- **`fable`** — opt up to Fable 5.1 *only if your subscription includes Fable*. ..." / after: "- **`fable`** — opt up to Fable *only if your subscription includes Fable*. ..."
- **165** before: "...every reviewer agent runs on Sonnet 5 with Haiku 4.5 triage, ... downgraded to Haiku 4.5 in both commands..." / after: "...every reviewer agent runs on Sonnet with Haiku triage, ... downgraded to Haiku in both commands..."
- **225** before: "`bugs` + `architecture` (Opus 5 default, Fable 5.1 opt-in)" / after: "`bugs` + `architecture` (Opus default, Fable opt-in)"

README diff hunks (observed): 68, 103, 136, 139, 152, 158-159, 165, 167, 169, 201, 225-226, 357-358, 364. All are named locations; v2.10 paragraph and "Also after 2.15.0" blocks untouched.

## Clauses and mutants

| Clause | Mutant(s) | Live status before GREEN |
|--------|-----------|--------------------------|
| v211-both-readings | "12/15" deleted from the v2.11 paragraph | RED |
| v211-miss-kept | "MISS" -> "PASS" in the paragraph; " due to false alarms" removed from the owner's sentence (paragraph still holds "false alarms", asserted) | RED |
| v211-link-kept | link target removed | guard (held before) |
| not-measured-kept | "Release not B3-measured" paragraph removed (also checks the v2.15.0 "no v2.15 false-alarm or catch numbers" statement) | guard (held before) |
| size-disclaimer | first sentence removed; "do not guarantee" -> "guarantee" | RED |
| no-money | "~$2–5" appended to the usage paragraph; "$0.25" added | RED |
| codex-billing | billing phrase replaced | RED |
| usage-not-measured | heading renamed back to "Rough cost" | RED |
| codex-label | "GPT-5-codex" restored in What runs where / `[noise].codex` row / file tree (3 subtests) | RED |
| codex-outcomes | "failed: reason / " removed | RED |
| model-families | "Sonnet 5" in What runs where; "Opus 5" in the Configuration lead-in; "Fable 5.1" in the Top-tier row; "Haiku 4.5" in the `/review` paragraph (4 subtests) | RED |

Plus `test_version_allow_entries_are_records_with_reasons` (vacuous while VERSION_ALLOW is empty).

## Verification (observed)

- `test_public_claims.py`: 31 passed, 18 subtests, exit 0.
- `test_helper_invocation_safe.py -k Readme`: 7 passed. `test_gitguard.py -k TestBoundaryDecision`: 6 passed.
- README-reading set (test_chunks, test_closeout_fresh, test_fixcheck, test_recovery_pairs, test_resolver, test_scope_bind_prose, test_score43, test_select_files, test_verified_fixes): 646 passed, 2 skipped, 1655 subtests, exit 0.
- Acceptance greps: owner v2.11 sentence, both size sentences and the Codex billing phrase each appear exactly once; no `~$`; `grep -n "GPT-5" README.md` empty; no version token from Quick Start down.
- `git diff --quiet db5bbb28 -- plugins/vibe-check/docs/efficacy` exit 0.
- Python 3.11.14 venv: `test_public_claims.py` 31 passed; Python 3.14.5 venv: 31 passed. Failing-ID sets equal (both empty).
- Full plugin suite not re-run for this plan (only the README-reading files and the lock file).

## Deviations from Plan

**1. [Rule 3 - Blocking] POSITIONAL_ALLOW control test reads plugin files**
- **Found during:** Task 1
- **Issue:** Adding a root-README entry to `POSITIONAL_ALLOW` would make the 70-06 control test read `plugins/vibe-check/README.md`, which lacks the SQL line.
- **Fix:** `read_allow_source(rel)` reads the repo-root README for the `README.md` entry; the control test uses it.
- **Cost if wrong:** If a plugin-relative `README.md` were ever listed as shipped text, the entry would be ambiguous; today it is not listed.
- **Commit:** d023e50d

**2. [Rule 2] Codex label applied to two more current-state places**
- **Found during:** Task 2
- **Issue:** Quick Start comment (line 139) and Features Models row (line 226) said "Codex adversarial pass" with no label; the plan says the label applies everywhere in current text, and both lines are in the allowed diff list.
- **Fix:** Both now say "Codex (configured default) adversarial pass".
- **Cost if wrong:** Two short wording reverts; not locked by a clause.
- **Commit:** f424ae80

Not changed: the `.vibe-check.toml` code-block comment (line 188, "gate the /deep-review Codex adversarial pass") is owned by 70-08 and outside the allowed diff list.

## Known Stubs

None.

## Self-Check: PASSED

- FOUND: README.md, plugins/vibe-check/scripts/test_public_claims.py
- FOUND: d023e50d, f424ae80

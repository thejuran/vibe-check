# Phase 70: Submission packaging and truthful claims - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-30
**Phase:** 70-submission-packaging-and-truthful-claims
**Areas discussed:** Plugin-folder README, Python version promise, Codex label and outcomes, Efficacy and cost claims

---

## Plugin-folder README

| Option | Description | Selected |
|--------|-------------|----------|
| Standalone essentials | ~300–600 words, links to main README | ✓ (refined) |
| Short pointer | ~60–100 words + links | |
| Full mirror | Copy the whole main README | |

**User's choice:** Include what it does, installation, both commands, Python and Codex prerequisites, the Phase 69 safety boundary, and the license; distinguish required setup from optional features; link to main README; 300–600 words is a target, not a quota.

| Option | Description | Selected |
|--------|-------------|----------|
| Both, one wording | Same section in both READMEs + parity test | ✓ (refined) |
| Plugin README only | | |
| Main README only | | |

**User's choice:** Same concise setup section in both READMEs with a focused parity check; distinguish required Python setup from optional Codex setup; extended troubleshooting stays in the main README.

| Option | Description | Selected |
|--------|-------------|----------|
| Split them | Split oversized test files, same tests | ✓ (refined) |
| Leave and disclose | | |
| Move tests out of plugin | | |

**User's choice:** Split along existing classes/feature groups, each comfortably below 256 KiB; preserve bodies, fixtures, discovery; verify every original test is still collected and passed/skipped counts match — counts alone could hide a missing test replaced by a duplicate.

---

## Python version promise

| Option | Description | Selected |
|--------|-------------|----------|
| Claim only what we test | Run suite on oldest + newest, document tested range | ✓ (refined) |
| Require 3.11+ | | |
| Recommend, don't promise | | |

**User's choice:** Run on proposed minimum and 3.14; document exact versions verified; claim a range only with CI coverage across it; below 3.11 verify and document that .vibe-check.toml is ignored, defaults apply, visible notice; don't lower the minimum if validation fails.

| Option | Description | Selected |
|--------|-------------|----------|
| Add to CI | Oldest + 3.14 on every PR | ✓ (refined) |
| One-time record | | |

**User's choice:** Every PR on oldest supported + 3.14, incl. below-3.11 fallback check; call them tested versions; include intervening versions if the docs promise them.

---

## Codex label and outcomes

| Option | Description | Selected |
|--------|-------------|----------|
| Always 'configured default' | | ✓ (refined) |
| Show model when reliable | Read Codex settings | |

**User's choice:** "Codex (configured default)" wherever no explicit model is passed; remove hardcoded GPT-5-codex; don't read settings; show a specific model only if the run itself reliably reports it.

| Option | Description | Selected |
|--------|-------------|----------|
| Separate 'failed' wording | ⊘ skipped vs ✗ failed | ✓ |
| Keep 'skipped' + clearer reason | | |

**User's choice:** ⊘ skipped for never attempted; ✗ failed for timeouts, crashes, unreadable output; preserve reason codes and statuses; test both paths.

---

## Efficacy and cost claims

| Option | Description | Selected |
|--------|-------------|----------|
| Inline, same sentence | | ✓ (refined) |
| Separate caveat line | | |

**User's choice:** "v2.11 caught 15/15 issues (12/15 under a stricter reading of one diff's titles), but received a MISS verdict due to false alarms." Both readings wherever the headline appears; keep not-measured disclosure and link to results.

| Option | Description | Selected |
|--------|-------------|----------|
| Keep, state what's in | | |
| Remove dollar figures | | |

**User's choice (Other):** Keep dollar ranges only if recalculable from current models, current pricing and documented usage assumptions; otherwise remove until defensible. Label unmeasured, state inclusions; Codex usage excluded and subject to the user's plan/billing — not necessarily a separate charge.

| Option | Description | Selected |
|--------|-------------|----------|
| Add one disclaimer | | ✓ |
| Reword each instance | | |

**User's choice:** One disclaimer where figures first appear (owner wording); remove unsupported monetary-savings claims elsewhere; no rewrite of historical entries.

---

## Claude's Discretion

- README structure/prose; proposed Python minimum and CI mechanics; split boundaries and node-ID mapping; slug → skipped/failed mapping and rendering; candidate check record location/format and Codex companion offline compatibility record.

## Deferred Ideas

- Reading Codex settings to name the model; moving tests out of the plugin folder; a measured-usage cost estimate (needs accounting, 999.12 NO-GO).

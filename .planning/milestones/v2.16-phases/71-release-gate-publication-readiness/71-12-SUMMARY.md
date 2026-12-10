---
phase: 71-release-gate-publication-readiness
plan: 12
subsystem: release
tags: [verify, audit, owner-go-no-go, complete-milestone, publish]
requirements-completed: [GATE-07, GATE-08, GATE-09]
key-decisions:
  - "Record corrections (owner, 2026-12-07): GATE-07 rows 71.14-71.16 added with reproductions against 2.15.0"
  - "REV-678 (2026-12-07): independent review of fix rounds 6-8; Codex count fixed (afb79956); PR uncommitted-edits case and other items carried"
  - "X3-R (2026-12-07): pass-2 narration is an observation; carried-only count proven offline"
  - "REV-9 (2026-12-09): identity match fix (36a937fd), offline proof"
  - "REV-10 (2026-12-09): stop iterating; rare pass-2+ Codex miscounts a known limit"
  - "Release decision (2026-12-09): Go — merge when green"
completed: 2026-12-09
---

# Phase 71 Plan 12: Close and publish 2.16.0 — Summary

Ran 71-CLOSE-RUNBOOK.md from the main session in the 2.15.0 order, on `feat/v2.16-phase-71`.

## Task 1 — entry gate, verification, security, UAT, audit (runbook 1a to 1c)

- Entry gate (1a) passed on each candidate; final: `REQUIRED: 50 of 50 PASS; pending 0; failed 0` on `36a937fd`.
- Phase verification, first run (candidate `902b1758`): `gaps_found` — the GATE-07 record lacked rows for the three live-batch fixes and three sentences (sign-off, release record, public notes) overclaimed; the step-1a recount skipped the three PRC-1 rows. Owner chose "Correct the records" and "Yes, review them" (independent review of fix rounds 6-8). Records corrected (R71f reproductions against 2.15.0; 50 of 50; filter widened and mutation-tested).
- Independent reviews 71-FIX6/7/8-REVIEW.md → ruling REV-678: Codex count fix (new candidate `afb79956`, gates 2f, CI 47892199618, S0 recheck, paid X3 pass 1 + pass 2 PASS); ruling X3-R on the evidence split.
- Re-verification on `afb79956`: `gaps_found` (its own fix diff unreviewed) → 71-FIX9-REVIEW.md found two undercounts → ruling REV-9: identity-match fix (candidate `36a937fd`, gates 2g with G1 re-run alone after a reviewer-interference failure, CI 48463146808, S0 recheck) → 71-FIX10-REVIEW.md → ruling REV-10: stop iterating, rare miscounts a known limit.
- Re-verification on `36a937fd`: **passed**, 69/69, `publish_status: pending close`.
- `/bm:secure-phase 71`: first audit 75/76 (T-71-29b: rounds 9-10 lacked a security review) → 71-FIX9-10-SECURITY-REVIEW.md (no exploitable vulnerability, two info notes carried) → **threats_open: 0**.
- `/bm:verify-work 71`: 71-UAT.md complete — 50 passed, 0 issues, 2 skipped (owner-ruled offline-only); answered from recorded live rows; transition not run.
- `/bm:audit-milestone v2.16`: **tech_debt** — 18/18 requirements, 6/6 phases, 6/6 integration, 5/5 flows, no gaps.

## Task 2 — owner decision (runbook 1d)

Question: "Release vibe-check 2.16.0 now? …" — **Selection, verbatim:** "Go — merge when green (Recommended)" (2026-12-09, AskUserQuestion in the main session). `Merge: when green`.

## Task 3 — archive and publish (runbook 1e to 10)

Step 1e: backlog 999.56 (Phase 71 carried items; 999.52 was taken by CLEAN-TREE), live outcome notes under 999.50, 999.51, 999.53, 999.55; this summary; plan, requirements and phase closed by the three named commands; milestone archived without its tag.

## Deviations

- Backlog number 999.56 instead of the plan's 999.52 (taken during the live batch).
- Three new candidates inside this plan (`afb79956`, `36a937fd`), each from an owner ruling on an independent review finding, each fully re-gated; the paid live run was one (X3), as authorized.
- G1 on `36a937fd` first failed from interference (a reviewer's temporary mutant file in `scripts/` vanished mid-copy); re-run alone: 5709 passed.

## Publish result

pending — filled after the release (runbook steps 4 to 10)

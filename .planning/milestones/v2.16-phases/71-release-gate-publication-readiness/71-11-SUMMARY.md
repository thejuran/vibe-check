---
phase: 71-release-gate-publication-readiness
plan: 11
subsystem: release
tags: [release-record, release-notes, runbook, sign-off-page, portal-not-submitted]
requires: ["71-10"]
provides: ["71-RELEASE-RECORD.md (offline, live and portal in separate sections; not-submitted statement; readiness claim), 71-RELEASE-NOTES.md (user-facing 2.16.0 notes), 71-CLOSE-RUNBOOK.md (1a-1e on the branch, then 2-10 publish; 19 fences), 71-SIGNOFF.md (Status: AWAITING OWNER)"]
affects: ["71-12"]
key-files:
  created:
    - .planning/phases/71-release-gate-publication-readiness/71-RELEASE-RECORD.md
    - .planning/phases/71-release-gate-publication-readiness/71-RELEASE-NOTES.md
    - .planning/phases/71-release-gate-publication-readiness/71-CLOSE-RUNBOOK.md
    - .planning/phases/71-release-gate-publication-readiness/71-SIGNOFF.md
    - .planning/phases/71-release-gate-publication-readiness/71-11-SUMMARY.md
  modified:
    - .planning/phases/71-release-gate-publication-readiness/71-VALIDATION.md
key-decisions:
  - "Carried review items go to backlog 999.56, not 999.52 as the plan said: 999.52 was taken during the live batch by the CLEAN-TREE ruling"
  - "Runbook step 3 expects 41 shipped .py files (G5 on C), not the 38 the plan quoted from 71-06; headblob.py, prhead.py and codex_line.py were added after 71-06"
  - "G12 on the release pull request head is recorded in the step 10 record commit, not on the branch, so no commit is pushed between the check fence and the merge"
  - "71-VALIDATION.md nyquist_compliant left false: every task has an automated verify, but not every earlier SUMMARY records that its verify ran; feedback latency not met (full suite 2111.93 s)"
requirements-completed: []
status: complete
---

# 71-11 Summary: release record, release notes, close runbook and sign-off page

## Live outcome

Hold rule checked first: the 71-10 Task 3 recompute script printed `REQUIRED: 47 of 47 PASS; pending 0; failed 0 | owner-ruled, not counted: L70-2/codex-failed-line, L70-3/root-empty`, matching 71-LIVE.md. The release is not held.

## Records

- `.planning/phases/71-release-gate-publication-readiness/71-RELEASE-RECORD.md` — internal. Offline (G1-G7, G12 with re-check at close; 63 repair rows, 49 reproduced on 2.15.0 with a regression on C, 14 n/a with reasons; `unexplained differences: none`), Live (approval and every ruling id, the verdict line, a per-check table, usage totals, runs beyond one per check), Portal (four rows, all not run), Not submitted (exact statement and `Readiness claim: ready to submit; portal checks not yet run`), Accepted differences (D-20 relative-path hook item in full), Dependencies (403, no Dependabot PR, stdlib only), Validation gaps and waivers, Carried, Publish status (`prepared; … nothing published`).
- `.planning/phases/71-release-gate-publication-readiness/71-RELEASE-NOTES.md` — user-facing, for `gh release create`. Lead paragraph, 13 change bullets, the README's 7 known limits in the same words plus the 2.1.328 minimum and five limits listed only in these notes (declared host, late archive notice, PR relabel, clean-tree commits, repeat review of reviewed work), the verification line once, `Full list in the README.` No portal, submission, internal id, dollar amount or relative-path item.
- `.planning/phases/71-release-gate-publication-readiness/71-CLOSE-RUNBOOK.md` — the 2.15.0 order: 1a entry gate (recomputes the live verdict), 1b verification + secure-phase + verify-work, 1c audit, 1d owner decision, 1e archive on the branch with the three closing commands before complete-milestone (tag declined), then 2 freshness, 3 dependency re-check, 4 release PR with the unique-names check rule, 5 tree identity, 6 tag on origin/main, 7 GitHub release, 8 remote verification, 9 plugin update, 10 clean-up, record commit path and the Roadmaps page check.
- `.planning/phases/71-release-gate-publication-readiness/71-SIGNOFF.md` — one page, `Status: AWAITING OWNER`, verification and audit lines pending for 71-12 Task 1, `## Decision` empty.

## Verification

- Task 1 automated verify: PASS (`VERIFY_OK`).
- Task 2 automated verify: PASS (`VERIFY2_OK`; 20 `bash -s <<'BASH'` occurrences, 19 fences).
- Every runbook fence passes `bash -n`. Step 1a was run for real on the current tree and passed (read-only). Step 4's check logic was run read-only against the merged Phase 70 pull request #17: 4 rows, unique names exactly `offline (3.11)` and `offline (3.14)`, 0 outside pass.
- Shipped tree still equals C `902b1758`; no `v2.16` tag; nothing verified, archived, tagged or published.

## Commits

- `2faf8d8c` docs(71-11): release record and release notes
- `9d5c5376` docs(71-11): close runbook and sign-off page (pushed to `origin/feat/v2.16-phase-71`)

## Deviations

1. Backlog number for the carried review items: 999.56 instead of 999.52 (taken by CLEAN-TREE). Recorded in the record and in runbook step 1e.
2. Step 3 expected stdlib-gate count: 41 instead of 38 (three helpers added after 71-06; G5 on C prints 41).
3. G12 is written into the release record in the step 10 commit rather than on the branch before the merge (the 2.15.0 runbook committed it on the branch and then had to re-run the check on the moved head).

## Next

71-12: run the runbook from step 1a in the main session. The owner's go or no-go is taken after phase verification and the milestone audit.

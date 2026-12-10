---
phase: 71-release-gate-publication-readiness
verified: 2026-12-08T02:05:00Z
status: gaps_found
score: 67/69 must-haves verified (the 9 publish must-haves of plan 71-12 are pending close and not scored)
has_blocking_gaps: true
overrides_applied: 0
publish_status: pending close — nothing published. Not run: runbook steps 1c (milestone audit), 1d (owner go or no-go), 1e (milestone archive on the branch, backlog entry 999.56, requirements ticked), 2 to 10 (freshness, dependency re-check, release pull request with offline (3.11) and offline (3.14) green on its head, squash merge, tree identity on origin/main, tag v2.16 on origin/main, GitHub release, plugin update, clean-up). origin/main is still 3400e72c, no v2.16 tag exists locally or on origin, no pull request is open, the latest GitHub release is v2.15.
candidate: afb7995633f8d9a92e0d12c9c94fe8067c5a6e2f
re_verification:
  previous_status: gaps_found
  previous_score: 63/69
  previous_candidate: 902b17588699c70d9ae4f923546aa25ec7257c8e
  gaps_closed:
    - "SC1 / GATE-07 record: 71-REPLAY.md section 4 now has rows 71.14 to 71.16 (headblob, prhead, codex_line) with reproductions against 2.15.0 (run R71f), section 5 lists the three behaviour changes and the moved pins, the header names the candidate; the release record, sign-off page and notes sentences were corrected. The reproductions were re-derived in this verification on the current tree."
    - "Live-verdict gate: 71-CLOSE-RUNBOOK.md step 1a now reads the PRC-1 rows; 71-LIVE.md verdict reads 50 of 50. Mutation-tested here: a PRC-1 row set to FAIL now holds the release."
    - "Human item 1 (independent review of fix rounds 6 to 8): done, 71-FIX6/7/8-REVIEW.md; owner ruling REV-678 recorded verbatim."
    - "Human item 2 (notes verification line): reworded to 'Each fix has a reproduction against 2.15.0 and was verified on 2.16.0 by offline tests and in a real Claude Code session.'"
  gaps_remaining: []
  regressions: []
  new_since_previous:
    - "New candidate afb79956 (ruling REV-678). Its own fix diff 902b1758..afb79956 has no code review and no security review on record (gap 1 below)."
gaps:
  - truth: "71-07 truth 1: code review and security review ran on the exact candidate (D-08); every fix diff gets its own code and security review before the candidate is re-recorded (71-07 threat T-71-29b)"
    status: failed
    severity: blocking
    reason: "The candidate changed to afb79956 on 2026-12-07. The fix diff 902b1758..afb79956 (8 shipped files, +939 -71; of that 4 behaviour files, +70 -26: codex_line.py now imports the scorer module and reads the scorer envelope on file descriptor 3, the score fence that every /review and /deep-review runs gained that argument, and wording in 30-codex-collect.md and 00-scope.md) has no review of either kind on record. 71-CANDIDATE-REVIEW.md ends at fix round 8 (1a3cf2bf..902b1758) and contains no mention of afb79956, REV-678 or 71-XLINE2-FIX.md; there is no 71-FIX9-REVIEW.md; the afb79956 entry of 71-CANDIDATE.md is the only candidate entry that does not say where its fix diff was reviewed. The owner's REV-678 selection authorized offline gates, CI, an install recheck and one paid deep review for the new candidate; it did not waive the review, and the question did not raise it. The independent review of the previous round (fix round 8) is what found the defect this diff repairs, so the same step is missing for exactly the newest code in the release. Everything else about the diff checks out: RED re-derived here (4a4968d4: 11 failed, 31 passed), the tests pass on the candidate, all offline gates and CI are green, and the X3 live session ran it."
    artifacts:
      - path: ".planning/phases/71-release-gate-publication-readiness/71-CANDIDATE-REVIEW.md"
        issue: "No '## Fix round 9: review of the fix diff' section for 902b1758..afb79956. The last line 'Open owner stops: 0' therefore still passes the runbook entry gate although the newest diff was never reviewed."
      - path: ".planning/phases/71-release-gate-publication-readiness/71-CANDIDATE.md"
        issue: "The '## C (71-12 REV-678 ruling)' entry names the spec, the RED commit and the finding it fixes, but no review of the fix diff."
    missing:
      - "A code review and a security review of `git diff 902b1758..afb79956 -- . ':(exclude).planning'` by a separate reviewer (the same bm-code-reviewer form used for 71-FIX6/7/8-REVIEW.md), recorded as fix round 9 in 71-CANDIDATE-REVIEW.md with the file still ending 'Open owner stops: 0', and a pointer added to the 71-CANDIDATE.md entry."
      - "If the review has no must-fix finding: no new candidate, no test run, no live session and no paid usage. If it finds one, that is an owner stop (fix and a new candidate, or a known limit)."
      - "Or the owner's explicit acceptance of the diff without a review (override text at the end of this file)."
  - truth: "71-10 truth 4: the record states plainly whether every required check passed (also: records moved to the new candidate)"
    status: partial
    severity: minor
    reason: "Several sentences still name the superseded candidate 902b1758 as the candidate. None changes a verdict; each was re-checked against afb79956 here and holds."
    artifacts:
      - path: ".planning/phases/71-release-gate-publication-readiness/71-LIVE.md"
        issue: "Last line of '## Verdict': 'Every required live check passed on candidate 902b17588699c70d9ae4f923546aa25ec7257c8e.' The candidate is afb79956; only the S0 recheck and X3 ran on it, the other verdicts are carried forward by owner rulings. '## Evidence' lists S0 rechecks up to 902b1758 and omits the afb79956 recheck and X3. Setup bullet 2 quotes the hook-file comparison against 902b1758 and says S0 was rechecked 'on cf3f66d7 and on C' (it was rechecked on six candidates)."
      - path: ".planning/phases/71-release-gate-publication-readiness/71-RELEASE-RECORD.md"
        issue: "'## Offline (GATE-07)' source line says the gates were 'last re-run on C in section 2e (2026-12-06, owner ruling X-LINE)' and 'sections 2a to 2e'; the table below it correctly cites section 2f."
      - path: ".planning/phases/71-release-gate-publication-readiness/71-REPLAY.md"
        issue: "The R71f note says the run was made on a tree 'equal to C 902b1758'; rows 71.14 to 71.16 cite its counts (54 passed, 111 subtests). On afb79956 the same selectors give 58 passed, 115 subtests and the same problem-function output (re-run here). Row 71.16 does not name the two pass-2 tests of the REV-678 fix; section 2f does."
      - path: ".planning/phases/71-release-gate-publication-readiness/71-CLOSE-RUNBOOK.md"
        issue: "Introduction: 'at the time of writing 902b1758…'. Harmless (every fence reads C from 71-CANDIDATE.md)."
    missing:
      - "The four files' stale candidate references brought up to afb79956; the 71-LIVE.md verdict sentence reworded to say which sessions ran on afb79956 and that the rest are carried forward by ruling."
  - truth: "Owner ruling REV-678 items 2 to 4 and ruling X3-R: findings not fixed are carried to the backlog at runbook step 1e"
    status: partial
    severity: minor
    reason: "Runbook step 1e builds backlog entry 999.56 from 71-RELEASE-RECORD.md '## Carried'. That list stops at fix round 8's inline items (IN-14 to IN-17) and does not name anything from the three independent reviews or from X3-R, so those items would not reach the backlog. The list's lead-in also says the carried findings are 'nothing in the shipped tree', which is not true of 71-FIX6-REVIEW.md SA-01 and 71-FIX7-REVIEW.md SA-02 (both about shipped instruction text)."
    artifacts:
      - path: ".planning/phases/71-release-gate-publication-readiness/71-RELEASE-RECORD.md"
        issue: "'## Carried' omits: 71-FIX6-REVIEW.md IN-01, IN-02, IN-04, IN-05 and SA-01 (two git lookups on a file name still written as model instructions); 71-FIX7-REVIEW.md IN-01, IN-03, SA-01, SA-02 (nothing re-confirms HEAD between the PR-head check and the snapshot) and WR-02's note under 999.53; 71-FIX8-REVIEW.md IN-01, IN-03, IN-04; the X3-R polish item (premature Codex outcome narration)."
    missing:
      - "The omitted items added to '## Carried' (WR-02 is already a known limit in 71-RELEASE-NOTES.md; it only needs its 999.53 note), and the 'nothing in the shipped tree' wording corrected."
---

# Phase 71: Release gate — publication readiness — Verification Report

**Phase Goal:** 2.16.0 ships through the existing close-and-publish workflow with reproduction and regression evidence for every repair, offline and live evidence recorded separately, and portal submission left to separate owner authorization.
**Verified:** 2026-12-08T02:05:00Z
**Status:** gaps_found (publish pending close — see front matter)
**Re-verification:** Yes — after gap closure and a new candidate (afb79956 replaced 902b1758 under ruling REV-678)

Method: claims were re-derived in this session from the working tree, git history and GitHub, not read off a SUMMARY or the previous report. Where a gate was re-run its result is given; where it was not, the row says so. No live Claude Code session was run and no paid usage was spent.

## Summary

Both gaps of the previous report are closed, and I confirmed each closure independently instead of reading it off the record. The candidate itself is in good order: the full offline suite reproduces the recorded figure exactly on this machine, CI is green on the exact candidate, and the live evidence for the new candidate holds up against the files I spot-checked.

One blocking gap is new, and it comes from the new candidate:

1. **Blocking: the newest fix was never reviewed.** The change that made afb79956 (the Codex count fix plus wording) has no code review and no security review on record. Every earlier fix has one, and the independent review of the previous round is what found the defect this change repairs. Closing it needs one review run and a record entry; it needs a new candidate only if that review finds something.

Two minor gaps are record upkeep:

2. **Minor: stale candidate references.** A handful of sentences still call 902b1758 the candidate, including the last line of the live verdict.
3. **Minor: carried findings missing from the backlog source list.** The items the owner sent to the backlog under REV-678 and X3-R are not in the list the runbook uses to write the backlog entry.

All three close with planning-file edits unless the review in gap 1 finds a must-fix problem.

## What changed since the previous verification (checked, not taken on trust)

| Claimed change | Check made here | Result |
|---|---|---|
| Rows 71.14 to 71.16 with reproductions against 2.15.0 (R71f) | The tests' own problem functions applied to the d5acc19 texts and to the tree: all four headblob sites, the score fence, the render file and the PR scope file report problems on 2.15.0 and `[]` on the candidate. `headblob.py`, `prhead.py`, `codex_line.py` are absent at d5acc19. `score.py` sha256 is identical at d5acc19 and the candidate, so `test_prhead.py::Reproduced` runs the 2.15.0 scorer byte for byte. | Holds. Rows 71.14 and 71.16 are old-text reproductions and say so; the live misses were seen on earlier 2.16 candidates, which the rows, the record and the sign-off page state plainly. |
| Section 5 additions and pin moves; corrected header | Read. Three behaviour changes listed with their locks; stdlib 38 to 41, helper-call, helper-consumer and other moved locks listed; header `candidate:` equals 71-CANDIDATE.md; one `unexplained differences: none` line; no `## Gate failures` section. | Holds |
| Record, sign-off and notes sentences corrected | Read. 66 rows, 52 repairs, 14 n/a: counted from section 4 (66 rows, 14 with n/a). | Holds |
| Runbook step 1a counts the PRC-1 rows; verdict 50 of 50 | Script extracted from the runbook and run: `REQUIRED: 50 of 50 PASS; pending 0; failed 0`, exit 0. Mutants: PRC-1/stop-pass1 set to FAIL → `49 of 50 … failed 1`, exit 1; L66-1 set to FAIL → the same. | Holds; the guard can now trip |
| Independent reviews of fix rounds 6 to 8; ruling REV-678 | 71-FIX6/7/8-REVIEW.md exist (0/0/5, 0/2/3, 0/1/4 critical/warning/info). Ruling recorded with the four questions and the verbatim selections. FIX8 WR-01 fixed in afb79956; FIX7 WR-01 lock added; FIX7 WR-02 is the last known limit in 71-RELEASE-NOTES.md. | Holds; the backlog half is gap 3 |
| New candidate afb79956, RED 4a4968d4 | One `candidate:` line; `git diff --quiet "$C" HEAD -- . ':(exclude).planning'` exit 0; plugins tree c9ef65fb. RED re-derived from a clean export of 4a4968d4: `11 failed, 31 passed`. | Holds |
| Offline gates (section 2f, 71-GATES-afb79956.txt) | See Behavioral Spot-Checks. Full suite re-run once: identical figure. | Holds |
| CI run 47892199618 | Read from GitHub: head afb79956, `offline (3.11)` success, `offline (3.14)` success. | Holds |
| Live X3 and S0 recheck; ruling X3-R | See Live evidence. | Holds |

## Goal Achievement

### Observable Truths — roadmap success criteria

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| SC1 | Each implemented repair has a reproduction that fails on 2.15.0 and a regression that passes on the candidate; controls pass on both; investigation-only leads close with documented non-reproduction | VERIFIED | 71-REPLAY.md section 4: 66 rows, 52 repairs with named reproduction and regression, 14 n/a with reasons; section 6 closes the investigation-only leads. The three rows added since the last report were re-derived here (table above). The REV-678 count fix repairs a defect that existed only on candidate 902b1758, never in 2.15.0; it is recorded as a refinement of row 71.16 in section 2f with its RED commit, which I reproduced. |
| SC2 | Full offline suite and replay against 2.15.0 run on the exact candidate; every difference is an accounted intended repair | VERIFIED | Full suite re-run here on the tree equal to afb79956: `5706 passed, 3 skipped, 2 warnings, 10527 subtests passed` (the three recorded macOS skips), the same figure as section 2f and 71-CANDIDATE.md. `score.py` byte-identical to 2.15.0. Stdlib gate `41 shipped .py files; third-party imports: none`. CI green on the exact candidate. Section 5 ends `unexplained differences: none`. The standalone replay command (170 runs) and the validator were not re-run separately this time; both were reproduced in the previous verification on 902b1758 and the scorer has not changed since. |
| SC3 | Offline and live evidence in separate sections; live checks only under an owner-approved bounded proposal; nothing unapproved reported as passed; a pending required check prevents the readiness claim | VERIFIED | 71-REPLAY.md is `Evidence class: OFFLINE` and ends "Live evidence: none in this file"; 71-LIVE.md is `Evidence class: LIVE`; 71-RELEASE-RECORD.md keeps Offline, Live and Portal apart. Approval `Status: APPROVED (owner, 2026-12-01)`. `## Checks`: 50 PASS, 2 `OFFLINE-ONLY (owner ruling 2026-12-02)`, 0 FAIL, 0 PENDING, no duplicate, row set equal to the plan's. The REV-678 carried-only case is recorded as offline evidence, not as a live pass, exactly as ruling X3-R directs. Portal rows read "not run". |
| SC4 | Ships via the existing workflow; record states portal submission was not performed and needs separate owner authorization | Portal statement VERIFIED; publish PENDING CLOSE | 71-RELEASE-RECORD.md `## Not submitted`: "Claude developer-portal submission was not performed. It needs separate owner authorization." with `Readiness claim: ready to submit; portal checks not yet run`. The sign-off page repeats it. Publish steps are prepared in the runbook, not performed — see `publish_status`. |

### Observable Truths — plan must-haves

| Plan | Truths | Status | Evidence |
|------|--------|--------|----------|
| 71-01 | 4 | 4 VERIFIED | Regression check: 71-HOOK-DECISION.md present; hook files unchanged since the last report. |
| 71-02 | 5 | 5 VERIFIED | `gitguard.py`, `gitguard_entry.py`, hooks.json and the manifest are byte-identical between 0842472a and afb79956 (`git diff --stat` on those paths empty). |
| 71-03 | 5 | 5 VERIFIED | Hook locks run inside the full suite, which passed. |
| 71-04 | 7 | 7 VERIFIED | Unchanged since the last report; CI green. |
| 71-05 | 5 | 5 VERIFIED | plugin.json at the candidate: version 2.16.0, icon path, `network.hosts` = `api.github.com` only. |
| 71-06 | 6 | 6 VERIFIED | One `candidate:` line; Dependabot section present (alerts disabled, HTTP 403; no open Dependabot pull request; stdlib only; no setting changed); CI green on the candidate. |
| 71-07 | 6 | 5 VERIFIED, 1 FAILED (gap 1) | Truths 2 to 6 hold on afb79956 (the plan's "38 files" is 41 after three listed pin moves). Truth 1 fails: the review covers every diff up to 902b1758, not the diff that made the candidate. |
| 71-08 | 9 | 9 VERIFIED | Live plan, approval, rulings; S0 provenance per candidate including afb79956; H and P carry because no hook, hooks.json or manifest byte changed. |
| 71-09 | 5 | 5 VERIFIED | Rows unchanged, each PASS with its ruling where one applies. |
| 71-10 | 6 | 5 VERIFIED, 1 PARTIAL minor (gap 2) | Verdict script now sees every required row and cannot disagree with the table. The plain-language verdict sentence names the superseded candidate. Clean-up confirmed again after X3 (below). |
| 71-11 | 7 | 7 VERIFIED | Record sections separate; not-submitted statement; D-20 item absent from user-facing text; runbook order 1a to 1e then 2 to 10; sign-off page `Status: AWAITING OWNER`. The notes' verification line now reads "Each fix has a reproduction against 2.15.0 and was verified on 2.16.0 by offline tests and in a real Claude Code session", the form the owner set in D-18, with the live batch passed. Note for the owner: two listed behaviours (the `✗ Codex failed` line and the empty plugin root) are covered by tests only, by ruling; the sign-off page says so, the one-line notes sentence does not. |
| 71-12 | 9 | PENDING CLOSE (not scored, not a gap) | No SUMMARY yet, as expected. Independent verification is its first must-have; this file is that step. |

**Score:** 67/69 verified; 1 failed (blocking), 1 partial (minor). Gap 3 is an artifact-level defect and is not counted against a truth.

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `plugins/vibe-check/scripts/codex_line.py` | VERIFIED, WIRED | Called once, from the score fence of `30-collect-score.md`, with `--envelope /dev/fd/3`; `40-render.md` renders the printed line. Not reviewed (gap 1). |
| `plugins/vibe-check/scripts/headblob.py`, `prhead.py` | VERIFIED, WIRED | Unchanged since the last report. |
| hooks.json, `gitguard.py`, `gitguard_entry.py`, plugin.json, icon | VERIFIED | Unchanged since 0842472a. |
| `71-CANDIDATE.md` | VERIFIED with gap 1 | One 40-hex candidate line; the afb79956 entry has no review pointer. |
| `71-REPLAY.md` | VERIFIED | Rows 71.14 to 71.16, section 2f, section 5 additions. Stale R71f note (gap 2). |
| `71-GATES-afb79956.txt` | VERIFIED | Raw gate output; the suite line matches my re-run. |
| `71-CANDIDATE-REVIEW.md` | PARTIAL | Ends `Open owner stops: 0`; no fix round 9 (gap 1). |
| `71-FIX6-REVIEW.md`, `71-FIX7-REVIEW.md`, `71-FIX8-REVIEW.md` | VERIFIED | Independent, deep, with findings dispositioned by ruling REV-678. |
| `71-XLINE2-FIX.md` | VERIFIED | Spec matches the shipped diff. |
| `71-LIVE-PLAN.md`, `71-LIVE.md` | VERIFIED with gap 2 | Rulings REV-678 and X3-R verbatim; S0 recheck and X3 sections; stale verdict sentence. |
| `71-RELEASE-RECORD.md` | PARTIAL | Corrected counts and sentences; stale source line (gap 2); incomplete `## Carried` (gap 3). |
| `71-RELEASE-NOTES.md`, `71-SIGNOFF.md` | VERIFIED | Corrected; the new known limit is present. |
| `71-CLOSE-RUNBOOK.md` | VERIFIED | Step 1a filter widened and mutation-tested. |

### Key Link Verification

| From | To | Status | Details |
|------|----|--------|---------|
| 71-CANDIDATE.md `candidate:` | gates, install, runbook fences | WIRED | every fence reads it with sed and asserts 40 hex |
| 71-REPLAY.md header `candidate:` | 71-CANDIDATE.md | WIRED | both afb79956 (was not matching) |
| 71-LIVE-PLAN.md check ids | 71-LIVE.md verdict table | WIRED | row sets equal, PRC-1 included |
| Runbook step 1a | 71-LIVE.md checks table | WIRED | holds the release on an L row or a PRC-1 row failure (mutation-tested) |
| Runbook step 1a | 71-CANDIDATE-REVIEW.md last line | PARTIAL | the line reads `Open owner stops: 0`, but the file does not cover the newest diff, so the check passes without saying anything about it (gap 1) |
| Runbook step 1e | 71-RELEASE-RECORD.md `## Carried` | PARTIAL | the list it copies into backlog 999.56 is incomplete (gap 3) |
| Score fence | `codex_line.py` | WIRED | one call, `|| :` kept, envelope on file descriptor 3 |

### Behavioral Spot-Checks (run in this verification, on the tree equal to afb79956)

| Behavior | Result | Status |
|----------|--------|--------|
| Tree equals candidate | `git diff --quiet "$C" HEAD -- . ':(exclude).planning'` exit 0; working tree clean apart from an untracked `.playwright-mcp/` folder | PASS |
| Full offline suite, local, one run | `5706 passed, 3 skipped, 2 warnings, 10527 subtests passed in 1371.75s`; the three recorded skips | PASS, equals the record |
| `test_headblob.py`, `test_prhead.py`, `test_codex_line.py` | `58 passed, 115 subtests passed` | PASS |
| RED commit 4a4968d4, clean export | `11 failed, 31 passed` on the two changed test files | as recorded |
| Old-text reproductions on d5acc19 | problems reported at all four headblob sites, the score fence, the render file and the PR scope file; `[]` on the candidate | PASS |
| Stdlib gate | `41 shipped .py files; third-party imports: none` | PASS |
| CI-left-out tests | `5 passed, 10 subtests passed` | PASS |
| `score.py` identity with 2.15.0 | sha256 c6488729… on both | PASS |
| CI on the candidate (GitHub) | run 47892199618, head afb79956, both jobs success | PASS |
| Live-verdict recompute script | `REQUIRED: 50 of 50 PASS; pending 0; failed 0`; trips on a PRC-1 and on an L-row failure | PASS |
| Debt markers in the shipped diff origin/main..candidate | none | PASS |
| Standalone replay command, validator, hook matrix on a 3.11 venv | not re-run separately (hook matrix and replay tests ran inside the full suite on the default interpreter) | NOT RE-RUN |

### Live evidence (checked separately from offline)

- Checks table: 50 PASS and 2 owner-ruled `OFFLINE-ONLY (owner ruling 2026-12-02)` (L70-2/codex-failed-line, L70-3/root-empty; D-22 items b and d). Those two are owner decisions, not passes. NOT-REQUIRED rows: none.
- On afb79956 itself: the S0 install recheck (L70-1 row cites it) and X3, pass 1 and pass 2 (L70-2 outcome line and rendering). Every other verdict is carried forward from an earlier candidate under the owner's rulings; REV-678 authorized exactly those two live steps for the new candidate.
- X3 spot-check: both main transcripts are at the recorded paths and hash to the recorded sha256 values (1649db16… and 38580989…); each contains the generated line `✓ Codex joined — 2 findings (2 cross-confirmed)`. The three evidence files of pass 2 match their recorded checksums, and running the candidate's `codex_line.py` on them prints the same line.
- Ruling X3-R is recorded verbatim and applied as written: pass 2 is live evidence for integration and rendering only; the carried-only case the fix targets is offline evidence (`test_pass2_carried_codex_row_counts_nothing`, `test_pass2_fresh_codex_counts`, both present and passing), and the record says the live run could not tell the new counting rule from the old one.
- Six passes rest on a criterion the owner narrowed or revised by ruling; the record lists them and claims nothing beyond them.
- The score fence changed in afb79956 and is shared by `/review`, which was not run live on afb79956. That path is covered offline under bash and zsh, and `--command review` prints an empty line without reading the envelope. This is within what REV-678 authorized; noted so the owner knows what the carry-forward rests on.
- Clean-up after X3 confirmed: the installed record shows only `vibe-check@thejuran`, user scope, 2.15.0 at d5acc199; no `vc-rc71` marketplace, cache folder or temp folder; the throwaway repository does not resolve on GitHub.

### Requirements Coverage

| Requirement | Plans | Status | Evidence |
|-------------|-------|--------|----------|
| GATE-07 | 71-01 to 71-07 | SATISFIED for the evidence it names; the candidate-review step of 71-07 is open (gap 1) | per-repair table complete, gates and replay on the exact candidate, differences accounted |
| GATE-08 | 71-08 to 71-11 | SATISFIED (gap 2 is wording) | separate records, owner approval and rulings, no unrun check reported as passed, no pending required row |
| GATE-09 | 71-06, 71-11, 71-12 | Portal clause SATISFIED; ships clause PENDING CLOSE | not-submitted statement present; publish prepared in the runbook |

No orphaned requirement: REQUIREMENTS.md maps exactly GATE-07, GATE-08 and GATE-09 to Phase 71, and each is claimed by at least one plan. All three still read Pending there; the runbook ticks them at step 1e.

### Anti-Patterns Found

| File | Pattern | Severity | Impact |
|------|---------|----------|--------|
| 71-CLOSE-RUNBOOK.md step 1a | the `Open owner stops: 0` check cannot notice a candidate whose newest diff has no review section | Warning | gap 1; a check that the last fix-round range ends at the candidate would close it |
| 71-LIVE.md, 71-RELEASE-RECORD.md, 71-REPLAY.md, 71-CLOSE-RUNBOOK.md | superseded candidate named as the candidate | Warning | gap 2 |
| .planning/STATE.md | `last_updated` 2026-12-07T05:30Z and `last_activity` still describe 71-11; the 71-12 work since (new candidate, X3) is not reflected | Info | refresh at the next edit; the runbook forbids completion state before step 1e, which this is not |
| 71-VALIDATION.md | front matter still `status: draft`, `nyquist_compliant: false` | Info | not a must-have of this phase |

### Human Verification Required

None. Gap 1 is decided by running the review or by the owner's override, not by a manual test.

### Gaps Summary

The previous report's two gaps are closed and the closures hold under re-derivation. The remaining blocking gap exists because the candidate moved again: the last code change was taken through an owner ruling, a spec, RED and GREEN commits, every offline gate, CI and a live session, but not through the code and security review that every earlier fix diff received. Given that the last such review found a real defect, the step matters for this diff in particular. The two minor gaps are sentences and one list that were not brought up to the new candidate.

Closing all three needs: one independent review of `902b1758..afb79956` recorded as fix round 9, and edits to 71-CANDIDATE-REVIEW.md, 71-CANDIDATE.md, 71-LIVE.md, 71-RELEASE-RECORD.md, 71-REPLAY.md and one line of 71-CLOSE-RUNBOOK.md. The candidate does not change unless the review finds a must-fix problem.

If the owner prefers to accept gap 1 without a review, add to this file's front matter:

```yaml
overrides:
  - must_have: "Code review and security review ran on the exact candidate; every fix diff gets its own code and security review before the candidate is re-recorded"
    reason: "The fix diff 902b1758..afb79956 (ruling REV-678) is accepted on its tests, offline gates, CI and the X3 live session, without a separate code and security review"
    accepted_by: "{name}"
    accepted_at: "{ISO timestamp}"
```

---

_Verified: 2026-12-08T02:05:00Z_
_Verifier: Claude (bm-verifier)_

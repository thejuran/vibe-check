---
phase: 71-release-gate-publication-readiness
verified: 2026-12-10T04:30:00Z
status: passed
score: 69/69 must-haves verified (the 9 publish must-haves of plan 71-12 are pending close and not scored)
has_blocking_gaps: false
overrides_applied: 0
publish_status: pending close — nothing published. Not run: runbook steps 1b remainder (secure-phase, verify-work), 1c (milestone audit), 1d (owner go or no-go), 1e (milestone archive on the branch, backlog entry 999.56, requirements ticked), 2 to 10 (freshness, dependency re-check, release pull request with offline (3.11) and offline (3.14) green on its head, squash merge, tree identity on origin/main, tag v2.16 on origin/main, GitHub release, plugin update, clean-up). origin/main is still 3400e72c, no v2.16 tag exists locally or on origin, no pull request is open, the latest GitHub release is v2.15.
candidate: 36a937fd0bf91826d11e284237384a1ad7f55042
re_verification:
  previous_status: gaps_found
  previous_score: 67/69
  previous_candidate: afb7995633f8d9a92e0d12c9c94fe8067c5a6e2f
  gaps_closed:
    - "Blocking: the fix diff 902b1758..afb79956 now has its own independent review (71-FIX9-REVIEW.md, deep, 0 critical / 2 warning / 3 info). Its two warnings were real undercounts; the owner ruled 'Fix now, offline proof' (REV-9), which made candidate 36a937fd. The newest diff afb79956..36a937fd has its own review too (71-FIX10-REVIEW.md, 0 critical / 2 warning / 3 info); the owner ruled 'Ship 36a937fd, known limit' (REV-10). Every fix diff in the release now has a review on record and every finding has a disposition."
    - "Minor: 71-LIVE.md verdict sentence now names 36a937fd and says which sessions ran on which candidate; 71-RELEASE-RECORD.md offline source line cites section 2g; 71-REPLAY.md R71f note says which candidate it ran on; the runbook introduction names the current candidate."
    - "Minor: 71-RELEASE-RECORD.md '## Carried' now lists the items of 71-FIX6/7/8-REVIEW.md, the X3-R polish item and the fix round 10 items, and marks the three shipped-behaviour items as such."
  gaps_remaining: []
  regressions: []
  new_since_previous:
    - "New candidate 36a937fd (RED 5af730e9, rulings REV-9 and REV-10). Re-gated offline (71-REPLAY.md section 2g), CI run 48463146808 green, S0 install recheck in a real session. No paid run, as ruled."
    - "Five record inaccuracies found (warnings below). None changes a verdict; all are planning-file edits."
warnings:
  - "Usage total is stale. 71-LIVE.md '## Usage (D-02)' and 71-RELEASE-RECORD.md say 36 entries: input 3,598; cache creation 8,424,888; cache read 225,362,744; output 991,942. The file now records 39 entries (X3 pass 1, X3 pass 2 and the S0 recheck session on 36a937fd are missing from the table and the total). Recomputed here: input 4,186; cache creation 10,764,527; cache read 263,727,881; output 1,203,790."
  - "71-RELEASE-RECORD.md Live section says 'X3 on C' and 'X2 (outcome line and rendering on C)'. C is 36a937fd; X3 ran on afb79956 and X2 on 902b1758. The S0-recheck ruling list there and in 71-LIVE.md stops at REV-678 or X-LINE and omits REV-9."
  - "71-LIVE.md '## Evidence' lists S0 rechecks up to 902b1758 and omits afb79956 and 36a937fd; Setup bullet 2 still quotes the hook-file comparison against 902b1758 (re-run here against 36a937fd: still empty)."
  - "Both carried lists still send 'the 30-codex-collect.md line 3 wording' to the backlog (999.55); it was fixed in afb79956."
  - "71-CANDIDATE-REVIEW.md ends at fix round 8 and does not point to fix rounds 9 and 10, so the runbook step 1a check of its last line says nothing about the two newest diffs. .planning/STATE.md last_updated is 2026-12-07 and still describes 71-11."
---

# Phase 71: Release gate — publication readiness — Verification Report

**Phase Goal:** 2.16.0 ships through the existing close-and-publish workflow with reproduction and regression evidence for every repair, offline and live evidence recorded separately, and portal submission left to separate owner authorization.
**Verified:** 2026-12-10T04:30:00Z
**Status:** passed (publish pending close — see front matter)
**Re-verification:** Yes — after gap closure and a new candidate (36a937fd replaced afb79956 under rulings REV-9 and REV-10)

Method: claims were re-derived in this session from the working tree, git history and GitHub, not read off a SUMMARY or the previous report. Where a gate was re-run its result is given; where it was not, the row says so. No live Claude Code session was run and no paid usage was spent. Owner rulings (71-LIVE-PLAN.md, including REV-678, X3-R, REV-9 and REV-10) are treated as the owner's decisions and are not re-argued.

## Summary

The blocking gap of the previous report is closed, and so are its two minor gaps. The release candidate 36a937fd is in good order: every fix diff has an independent review on record, the offline gates and CI are green on the exact commit, the scorer is byte-identical to 2.15.0, and the live record does not claim more than was run.

- **Review of the newest code.** Both diffs made since 902b1758 have their own review. The first review found two real undercounts, which were fixed test-first. The second found rare miscounts of one status-line number, which the owner accepted as a known limit. That limit is in the release notes and in the carried list.
- **Known limit, in plain terms.** On a second or later `/deep-review` pass, the number in the Codex outcome line can be off by one in three rare cases. Which findings are reported is not affected. The proper fix needs a scorer change, which this release deliberately does not make.
- **Not done yet.** Nothing is published. The publish steps and the nine publish must-haves of plan 71-12 are pending close, as expected.

Five record inaccuracies remain (front matter `warnings`). The one worth fixing before the record reaches `origin/main` is the usage total, which leaves out the paid X3 review and understates recorded usage by about 15 percent. None of the five changes a verdict, and none needs a new candidate, a test run or a re-verification.

## What changed since the previous verification (checked, not taken on trust)

| Claimed change | Check made here | Result |
|---|---|---|
| Fix round 9 review of 902b1758..afb79956 | 71-FIX9-REVIEW.md read: scope line names the diff, 8 files, deep, reproductions with the real scorer. | Holds |
| Ruling REV-9 → candidate 36a937fd, RED 5af730e9 | Ruling recorded with question, verbatim selections and option text. RED re-derived from a clean export of 5af730e9: `8 failed, 38 passed` on the two changed test files (the new Needs-verification, re-report, whole-record mutant and second STOP sentence tests). | Holds |
| Fix round 10 review of afb79956..36a937fd | 71-FIX10-REVIEW.md read: scope line names the diff, 4 files, deep. Diff read here: one helper (`codex_line.py`, 48 lines), one wording line, two test files. The line the helper prints is still built only from counts and fixed texts; no new process, file or network use. | Holds |
| Ruling REV-10: ship 36a937fd, known limit | Recorded verbatim. FIX10 WR-01 is the last-but-one known limit in 71-RELEASE-NOTES.md and is in 71-RELEASE-RECORD.md `## Carried` with WR-02 and IN-01 to IN-03. | Holds |
| The fix is not decorative | Mutants in a scratch copy of the candidate: whole-record match restored → 2 behavioural subtests fail (with the source-text mutant test excluded); fresh-member check dropped → 7 failed. | Guards trip |
| Gates on 36a937fd (section 2g, 71-GATES-36a937fd.txt) | See Behavioral Spot-Checks. | Holds |
| G1 first run failed by reviewer interference | The failing name `codex_line_mutant_*.py` is the temp file `test_codex_line.py` creates in `scripts/` (`tempfile.mkstemp(prefix="codex_line_mutant_"`); several suite tests copy that folder. Two pytest processes at once explains a file vanishing mid-copy. CI does not run tests in parallel. The alone re-run and both CI jobs passed; 5,712 tests collect here = 5,709 + 3 skips. | Explanation consistent; not a candidate failure |
| CI run 48463146808 | Read from GitHub: head 36a937fd, event push, `offline (3.11)` success, `offline (3.14)` success. | Holds |
| S0 recheck on 36a937fd | See Live evidence. | Holds |
| Stale references and carried list corrected | Read. Corrected as claimed; the remainder is in `warnings`. | Mostly holds |

## Goal Achievement

### Observable Truths — roadmap success criteria

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| SC1 | Each implemented repair has a reproduction that fails on 2.15.0 and a regression that passes on the candidate; controls pass on both; investigation-only leads close with documented non-reproduction | VERIFIED | 71-REPLAY.md section 4: 66 rows, 14 marked n/a with reasons, 52 repairs with a named reproduction and regression (counted here). Section 6 closes the investigation-only leads. The REV-678 and REV-9 changes refine row 71.16; they repair defects that existed only on 2.16 candidates, never in 2.15.0, and each has a RED commit (4a4968d4 re-derived last time, 5af730e9 re-derived here). `test_headblob.py`, `test_prhead.py`, `test_codex_line.py` on the candidate: `61 passed, 125 subtests passed`. |
| SC2 | Full offline suite and replay against 2.15.0 run on the exact candidate; every difference is an accounted intended repair | VERIFIED | Tree equals candidate (`git diff --quiet "$C" HEAD -- . ':(exclude).planning'` exit 0). Recorded suite `5709 passed, 3 skipped` (alone run, raw output on file); not re-run here (optional, about 25 minutes); 5,712 tests collect. Replay re-run here: 170 runs compared, 0 differing, 0 unallowed. `score.py` sha256 c6488729… at d5acc19 and on the tree; `git diff v2.15 36a937fd -- score.py` empty. Stdlib gate re-run: `41 shipped .py files; third-party imports: none`. CI green on the exact commit. Section 5 has exactly one `unexplained differences: none` line; no `## Gate failures` section. |
| SC3 | Offline and live evidence in separate sections; live checks only under an owner-approved bounded proposal; nothing unapproved reported as passed; a pending required check prevents the readiness claim | VERIFIED | 71-REPLAY.md is `Evidence class: OFFLINE` and ends "Live evidence: none in this file"; 71-LIVE.md is `Evidence class: LIVE`; the release record keeps Offline, Live and Portal apart. Approval `Status: APPROVED (owner, 2026-12-01)`. Checks table: 50 PASS, 2 `OFFLINE-ONLY (owner ruling 2026-12-02)`, 0 FAIL, 0 PENDING. The 36a937fd counting change is recorded as offline evidence, not as a live pass (rulings X3-R, REV-9); the verdict sentence says X3 ran on afb79956. Portal rows read "not run". |
| SC4 | Ships via the existing workflow; record states portal submission was not performed and needs separate owner authorization | Portal statement VERIFIED; publish PENDING CLOSE | 71-RELEASE-RECORD.md `## Not submitted`: "Claude developer-portal submission was not performed. It needs separate owner authorization." with `Readiness claim: ready to submit; portal checks not yet run`. The sign-off page repeats it. Publish steps are prepared in the runbook, not performed — see `publish_status`. |

### Observable Truths — plan must-haves

| Plan | Truths | Status | Evidence |
|------|--------|--------|----------|
| 71-01 to 71-04 | 21 | 21 VERIFIED | Regression check: no byte under `hooks/`, of `gitguard.py`, `gitguard_entry.py` or the manifest changed between 0842472a and 36a937fd (`git diff --quiet` exit 0). Hook matrix recorded green on 3.11 and 3.14 in section 2g; CI green. |
| 71-05 | 5 | 5 VERIFIED | plugin.json at the candidate: version 2.16.0, icon path, `network.hosts` = `api.github.com` only. |
| 71-06 | 6 | 6 VERIFIED | One `candidate:` line, 40 hex, a commit; plugins tree c042f644 as recorded; Dependabot section present; CI green on the candidate. |
| 71-07 | 6 | 6 VERIFIED | Truth 1 (review of the exact candidate; every fix diff reviewed) now holds: rounds 1 to 8 in 71-CANDIDATE-REVIEW.md, rounds 6 to 10 as independent reviews 71-FIX6..10-REVIEW.md, dispositions by rulings REV-678, REV-9, REV-10. The two newest reviews have no section headed "security"; their content covers the relevant surface (interpreter flags, stdlib only, envelope handling, fence quoting), and the diff adds none. Truths 2 to 6 hold on 36a937fd (the plan's "38 files" is 41 after three listed pin moves). |
| 71-08 | 9 | 9 VERIFIED | Live plan, approval, rulings; S0 provenance per candidate including 36a937fd; H and P carry because no hook, hooks.json or manifest byte changed. |
| 71-09 | 5 | 5 VERIFIED | Rows unchanged, each PASS with its ruling where one applies. |
| 71-10 | 6 | 6 VERIFIED | Verdict script reproduces `50 of 50` and trips on a mutated row. The plain-language verdict is now correct. Usage is recorded per session in each section; the summary table and total are stale (warning 1). Clean-up confirmed again (below). |
| 71-11 | 7 | 7 VERIFIED | Record sections separate; not-submitted statement; D-20 item absent from user-facing text; runbook order 1a to 1e then 2 to 10; sign-off page `Status: AWAITING OWNER`, naming 36a937fd and the REV-10 known limit. |
| 71-12 | 9 | PENDING CLOSE (not scored, not a gap) | No SUMMARY yet, as expected. Independent verification is its first must-have; this file is that step. |

**Score:** 69/69 verified. SC4's publish clause and plan 71-12's nine must-haves are pending close.

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `plugins/vibe-check/scripts/codex_line.py` | VERIFIED, WIRED | Called once from the score fence with `--envelope /dev/fd/3`; fence and `40-render.md` unchanged since afb79956. Matches on agent, file, line and title. Reviewed (FIX10). |
| `headblob.py`, `prhead.py`, hooks.json, `gitguard.py`, `gitguard_entry.py`, plugin.json, icon | VERIFIED | Unchanged since the last report. |
| `71-CANDIDATE.md` | VERIFIED | One candidate line; the 36a937fd entry names its RED commit, the review that found the defect and the review of the fix. |
| `71-REPLAY.md` | VERIFIED | Header candidate equals 71-CANDIDATE.md; section 2g; interference recorded in the open. |
| `71-GATES-36a937fd.txt` | VERIFIED | Raw output; stdlib and replay lines match my re-runs. |
| `71-FIX9-REVIEW.md`, `71-FIX10-REVIEW.md` | VERIFIED | Independent, deep, scoped to the exact diffs. |
| `71-CANDIDATE-REVIEW.md` | VERIFIED with warning 5 | Ends `Open owner stops: 0`; no pointer to rounds 9 and 10. |
| `71-XLINE2-FIX.md` | VERIFIED | Follow-up section matches the shipped diff. |
| `71-LIVE-PLAN.md`, `71-LIVE.md` | VERIFIED with warnings 1, 3, 4 | Rulings verbatim; S0 recheck section; correct verdict sentence. |
| `71-RELEASE-RECORD.md` | VERIFIED with warnings 1, 2, 4 | Gate table on 36a937fd; carried list complete for the review findings. |
| `71-RELEASE-NOTES.md`, `71-SIGNOFF.md` | VERIFIED | Known limit present. The sign-off page says "Five smaller limits … in the release notes only"; the notes mark seven that way. |
| `71-CLOSE-RUNBOOK.md` | VERIFIED | Step 1a fence run read-only here: passes. |

### Key Link Verification

| From | To | Status | Details |
|------|----|--------|---------|
| 71-CANDIDATE.md `candidate:` | gates, install, runbook fences | WIRED | every fence reads it with sed and asserts 40 hex |
| 71-REPLAY.md header `candidate:` | 71-CANDIDATE.md | WIRED | both 36a937fd |
| 71-LIVE-PLAN.md check ids | 71-LIVE.md verdict table | WIRED | row sets equal, PRC-1 included |
| Runbook step 1a | 71-LIVE.md checks table | WIRED | holds the release on a pending or failed row (mutation-tested here) |
| Runbook step 1a | 71-CANDIDATE-REVIEW.md last line | WIRED, weak | passes; does not cover rounds 9 and 10 (warning 5). The rulings close those rounds. |
| Runbook step 1e | 71-RELEASE-RECORD.md `## Carried` | WIRED | the list it copies into backlog 999.56 now holds the review items |
| Score fence | `codex_line.py` | WIRED | one call, `|| :` kept, envelope on file descriptor 3 |

### Behavioral Spot-Checks (run in this verification, on the tree equal to 36a937fd)

| Behavior | Result | Status |
|----------|--------|--------|
| Tree equals candidate | exit 0; working tree clean apart from an untracked `.playwright-mcp/` folder | PASS |
| `test_headblob.py`, `test_prhead.py`, `test_codex_line.py` | `61 passed, 125 subtests passed` | PASS |
| RED commit 5af730e9, clean export | `8 failed, 38 passed` on the two changed test files | as expected |
| Mutant: whole-record match restored | 2 behavioural subtests fail | guard trips |
| Mutant: fresh-member check dropped | 7 failed | guard trips |
| Scorer replay against d5acc19 | 170 compared, 0 differing, 0 unallowed, exit 0 | PASS |
| `score.py` identity with 2.15.0 | sha256 c6488729… on both | PASS |
| Stdlib gate | `41 shipped .py files; third-party imports: none` | PASS |
| Test collection | 5,712 collected (5,709 + 3 recorded skips) | matches the record |
| CI on the candidate (GitHub) | run 48463146808, head 36a937fd, both jobs success | PASS |
| Runbook step 1a fence | `REQUIRED: 50 of 50 PASS; pending 0; failed 0`; "entry gate passed"; a row set to PENDING → `49 of 50`, exit 1 | PASS |
| Debt markers in the shipped diff origin/main..candidate | none | PASS |
| Full offline suite, CI-left-out tests, validator, hook matrix on a 3.11 venv | not re-run here; recorded in section 2g and 71-GATES-36a937fd.txt | NOT RE-RUN |

### Live evidence (checked separately from offline)

- Checks table: 50 PASS and 2 owner-ruled `OFFLINE-ONLY (owner ruling 2026-12-02)` (L70-2/codex-failed-line, L70-3/root-empty). Those two are owner decisions, not passes. NOT-REQUIRED rows: none.
- On 36a937fd itself: only the S0 install recheck (L70-1). X3 ran on afb79956; every other verdict ran on an earlier candidate and is carried forward under the owner's rulings. REV-9 authorized exactly this for the new candidate: install recheck, no paid run.
- The carry-forward rests on a fact I checked: between afb79956 and 36a937fd the score fence (`30-collect-score.md`) and the report rendering (`40-render.md`) did not change. Only the helper's counting, one wording line and tests did.
- S0 recheck spot-check: the session transcript is at the recorded path and hashes to the recorded sha256 (b28b44b3…). It holds exactly one tool call (Bash `ls`) and names both plugin commands, as recorded. The provenance export equals `git archive 36a937fd plugins/vibe-check`.
- X3 transcripts still hash to the recorded values (1649db16…, 38580989…).
- Clean-up confirmed: the installed record shows only `vibe-check@thejuran`, user scope, 2.15.0 at d5acc199; no `vc-rc71` marketplace, cache folder or temp folder; the throwaway project's local settings read `{}`; the throwaway repository does not resolve on GitHub.
- The counting rule of 36a937fd has offline proof only. This is what rulings X3-R and REV-9 chose; the records say so.

### Requirements Coverage

| Requirement | Plans | Status | Evidence |
|-------------|-------|--------|----------|
| GATE-07 | 71-01 to 71-07 | SATISFIED | per-repair table complete, gates and replay on the exact candidate, differences accounted, every fix diff reviewed |
| GATE-08 | 71-08 to 71-11 | SATISFIED | separate records, owner approval and rulings, no unrun check reported as passed, no pending required row |
| GATE-09 | 71-06, 71-11, 71-12 | Portal clause SATISFIED; ships clause PENDING CLOSE | not-submitted statement present; publish prepared in the runbook |

No orphaned requirement: REQUIREMENTS.md maps exactly GATE-07, GATE-08 and GATE-09 to Phase 71, and each is claimed by at least one plan. All three still read Pending there; the runbook ticks them at step 1e.

### Anti-Patterns Found

| File | Pattern | Severity | Impact |
|------|---------|----------|--------|
| 71-LIVE.md `## Usage (D-02)`, 71-RELEASE-RECORD.md | total says "every usage figure recorded in this file" but leaves out X3 pass 1, X3 pass 2 and the S0 recheck session on 36a937fd | Warning | the durable record understates recorded usage. The X3 part was already missing at the previous verification and was not caught there. |
| 71-RELEASE-RECORD.md Live section | "X3 on C", "X2 (… on C)"; ruling lists omit REV-9 | Warning | names the wrong candidate for two sessions; 71-LIVE.md's verdict sentence has it right |
| 71-LIVE.md `## Evidence`, Setup bullet 2 | S0 recheck list and hook-file comparison stop at 902b1758 | Info | the comparison still holds on 36a937fd |
| 71-LIVE.md and 71-RELEASE-RECORD.md carried lists | a fixed wording item still listed for backlog 999.55 | Info | would put a done item in the backlog |
| 71-CANDIDATE-REVIEW.md; runbook step 1a | no pointer to fix rounds 9 and 10 | Info | the last-line check cannot see the newest reviews |
| .planning/STATE.md | `last_updated` 2026-12-07, activity still 71-11 | Info | refresh at the next edit; the runbook forbids completion state before step 1e, which this is not |
| 71-VALIDATION.md | front matter still `status: draft`, `nyquist_compliant: false` | Info | not a must-have of this phase |
| `test_codex_line.py` | writes its mutant temp file into the source `scripts/` folder | Info | two pytest runs at once can fail each other, as happened in G1's first run; serial runs and CI are unaffected |

### Human Verification Required

None.

### Notes for the owner

- The release notes end "Each fix has a reproduction against 2.15.0 and was verified on 2.16.0 by offline tests and in a real Claude Code session." Three listed behaviours rest on tests only, by your rulings: the `✗ Codex failed` line, the empty plugin root, and the exact counting rule of the Codex line as it stands in 36a937fd. The sign-off page says so for the first two.
- The known limit is a count in one status line. It does not affect which findings a review reports.

### Gaps Summary

No gaps. The previous blocking gap (an unreviewed fix diff) is closed by two independent reviews and two owner rulings, and the closures hold under re-derivation. What remains is record upkeep: five warnings, of which the usage total and the two "on C" session attributions are worth correcting before step 1e commits the record for `origin/main`. They are planning-file edits and do not need another verification.

---

_Verified: 2026-12-10T04:30:00Z_
_Verifier: Claude (bm-verifier)_

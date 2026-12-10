# vibe-check 2.16.0 — release sign-off

Status: SIGNED OFF (owner, 2026-12-09)

Candidate: 36a937fd (version 2.16.0). It replaced 902b1758 in two steps after independent reviews of the last fixes found errors in the Codex outcome line's count (rulings REV-678, REV-9); a further review found rare miscounts you accepted as a known limit (REV-10). Nothing outside planning files has changed since the checks ran. Nothing has been published.

**What ships:** a resumed review asks before it skips anything, and every report says what it covered; saved progress belongs to exactly one review and is never silently reused by another; the helpers and the git-safety hook start up more safely; packaging and wording are tidied (a listing icon, the declared network host, Codex labels, no dollar estimate). Reviewers, scoring and scores are unchanged.

## Automated checks (on 36a937fd)

| Check | What it shows | Result |
|---|---|---|
| All automated tests on this Mac | 5,709 pass; the 3 skips are the known Mac folder-name tests | PASS |
| Tests GitHub's run leaves out | The 5 left-out tests pass here | PASS |
| Earlier phases' comparisons with 2.15.0 | Every phase still at or above its recorded count | PASS |
| Past reviews re-scored the same as 2.15.0 | 170 archived runs, 0 differences; scorer byte-identical | PASS |
| No third-party code shipped | 41 shipped Python files use only the standard library | PASS |
| Claude Code accepts the plugin | Local validation passes with nothing to report, the network host declared | PASS |
| Git-safety hook cases | 104 pass on Python 3.11 and on 3.14 | PASS |
| GitHub's automatic test run | Green on this candidate on Python 3.11 and 3.14; runs again on the release pull request and must be green before merge | PASS (again at close) |

Every fix since 2.15.0 has a reproduction on 2.15.0 and a test that passes on this candidate. For three of them (the safe file-read helper, pull-request reviews running only on the pull request's head, and the generated Codex line) the reproduction on 2.15.0 is in its own code or instruction text; the live failures they fix were seen on earlier 2.16 candidates. Those three rows were added to the record on 2026-12-07, after the independent verification found them missing. Every difference from 2.15.0 is on the intended list; unexpected differences: none.

## Live checks (real Claude Code sessions)

Every required live check passed: 50 of 50, none pending, none failed (the earlier count of 47 left out the three required pull-request-head rows, which passed). Two rows are covered by tests only, by your ruling on 2026-12-02: the "Codex failed" line (it needs a Codex run that starts and then fails) and the "plugin root empty" hook case (Claude Code sets the plugin root, so it cannot be produced live). No check was ruled not required. Six checks passed on a narrower or revised criterion you ruled on; the release record lists them and claims nothing beyond them. Three fixes came out of the live checks (file reads go through one checked helper; pull-request reviews run only on the pull request's head; the Codex outcome line is generated, not written by the model), each re-tested offline and live.

## Independent checks (filled in before you are asked)

Phase verification: passed — 69/69 must-haves verified (the 9 publish must-haves of plan 71-12 are pending close and not scored); candidate 36a937fd; publish steps pending, as expected before release
Security: 76 threats, 0 open (71-SECURITY.md, verified 2026-12-09; the publish safeguards are present and not yet exercised)
UAT: complete — 50 passed, 0 issues, 2 skipped (the two offline-only rows you ruled on 2026-12-02); answered from the recorded live checks, no session re-run (71-UAT.md)
Milestone audit: tech_debt — 18/18 requirements, 6/6 phases, 6/6 integration links, 5/5 flows, no gaps; carried items are tech debt you already ruled on; report .planning/v2.16-MILESTONE-AUDIT.md

## What users will notice

- A resumed review that cannot confirm where it left off asks you where to start before any reviewer runs; scripted runs stop instead.
- Each report names what it reviewed on a `Reviewed:` line.
- An ambiguous phase name, a malformed range or a pull request reviewed from the wrong commit stops the review with a clear message.
- Saved progress from another review is archived (never deleted), and Close out never closes another review's progress.
- The git-safety hook blocks Bash, edit and agent calls when its scripts are broken, the hook times out (10 seconds) or Python 3 is missing.
- The Codex outcome line of a deep review is always shown; the cost estimate has no dollar range.

## Limits users can hit

- Python 3 missing from PATH blocks those calls in every session until Python is installed or the plugin is disabled.
- If both hook scripts are empty files, calls are not blocked.
- Reviews left in progress by 2.15.0 restart at pass 1 the first time; their open findings do not carry over.
- `/review 12` in a GSD project is still read as a pull-request number.
- Needs Claude Code 2.1.328 or later.
- Seven smaller limits are listed in the release notes only, including two from the last reviews: a pull-request review with uncommitted local edits can mark a saved finding fixed, and the Codex line's count can be off by one in rare cases on later passes.

## Hook trade-off you already ruled on

- Python missing now blocks every matched call in every session until it is fixed (your choice for the documented hook form, 2026-12-01).
- One old protection was given up: if Claude Code ever passed the hook an unexpanded plugin path, the hook would run a script from the repository, as 2.15.0 did (accepted 2026-12-01; not in the user-facing notes).

## Dependencies

Dependabot alerts are turned off on this repository, so the alerts list could not be read; there are no open Dependabot pull requests; the shipped scripts use only Python's standard library. No setting was changed.

## Not part of this release

No portal submission: Claude developer-portal submission was not performed and needs your separate authorization. The portal's own checks (validation, name availability, security scan and policy review, the icon's first save) have not been run. The claim is "ready to submit; portal checks not yet run".

## Tag and title

Tag `v2.16`, title `v2.16 — Publication readiness`, tag message `vibe-check 2.16.0 — publication readiness` (confirm or change).

## Decision

**Question asked:** "Release vibe-check 2.16.0 now? (Sign-off page: 71-SIGNOFF.md. All gates, 50/50 live checks, verification, security and milestone audit passed on candidate 36a937fd; the plugin-directory submission is not part of this.)" (options, in order: "No-go — hold the release" / "Go — ask me before merging" / "Go — merge when green (Recommended)")

**Selection, verbatim:** "Go — merge when green (Recommended)"

**Date:** 2026-12-09

**Channel:** AskUserQuestion in the main session (`/bm:execute-phase 71 --interactive`, plan 71-12 Task 2)

Merge: when green

Tag and title as proposed: tag `v2.16`, title `v2.16 — Publication readiness`, tag message `vibe-check 2.16.0 — publication readiness`.


Full record: 71-RELEASE-RECORD.md · notes: 71-RELEASE-NOTES.md · live checks: 71-LIVE.md · close steps: 71-CLOSE-RUNBOOK.md

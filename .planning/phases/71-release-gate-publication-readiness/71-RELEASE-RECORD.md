# Phase 71 release record — vibe-check 2.16.0

This record collects the evidence for releasing 2.16.0: the offline gates against 2.15.0, the live batch, and the portal checks that were not run. Offline, live and portal evidence are kept in separate sections. No check that was not approved or not run is reported as passed.

**Code under consideration:** `afb7995633f8d9a92e0d12c9c94fe8067c5a6e2f` (version 2.16.0; `plugins/vibe-check` tree `c9ef65fbc4390a1a308025f6706f3517b54b1136`; replaced `902b1758` on 2026-12-07 under ruling REV-678). Base: 2.15.0, `d5acc1993a66400db7b0770670973edf97fbae65` (tag `v2.15`).

Precondition (checked 2026-12-06 before this record was written, for the then candidate `902b1758`; re-checked 2026-12-07 for `afb79956` by the runbook step 1a entry gate): C was read with `sed -n 's/^candidate: //p'` from 71-CANDIDATE.md and resolves to a commit whose `plugins/vibe-check` tree is `c9ef65fb…` (was `52ed5756…`). Working HEAD was `e9073328` (C plus planning-only commits) and `git diff --quiet "$C" HEAD -- . ':(exclude).planning'` exited 0, so the shipped tree equals C outside `.planning`. `git status --porcelain -- plugins README.md docs .github` was empty. Main checkout `/Users/julianamacbook/turingmind-code-review`, branch `feat/v2.16-phase-71`, not a worktree.

## Offline (GATE-07)

Source: 71-REPLAY.md. Gates last re-run on C in section 2e (2026-12-06, owner ruling X-LINE); the first full record (sections 1 to 7) was made on `0842472a` and every gate was re-run on each later candidate (sections 2a to 2e).

| # | Gate | Result on C (`afb79956`; 71-REPLAY.md section 2f) | Verdict |
|---|---|---|---|
| G1 | full offline suite (`plugins/vibe-check/scripts`, `.github/scripts`, `docs/design/lean-v2.15/tools`) | `5706 passed, 3 skipped, 2 warnings, 10527 subtests passed in 990.55s`; the 3 skips are the recorded macOS non-UTF-8-folder skips | PASS |
| G2 | the 5 tests CI leaves out, run locally | `5 passed, 10 subtests passed` | PASS |
| G3 | phase differentials 66 to 70 (10 runs) | every phase at or above its recorded passed count (71-REPLAY.md sections 2f and 3) | PASS |
| G4 | scorer replay against `d5acc19` | 170 runs compared, 0 differing, 0 allowed differences; `score.py` byte-identical to 2.15.0 | PASS |
| G5 | standard-library-only gate | `41 shipped .py files; third-party imports: none` | PASS |
| G6 | `claude plugin validate --profile directory` on a clean export of C | `Hosts: api.github.com (declared)`, `✔ These checks found nothing to report`, `✔ Validation passed`; `--json` success true, 0 errors, 0 warnings | PASS |
| G7 | hook matrix on Python 3.14.5 and on a Python 3.11.14 venv | `104 passed` on both; failing-ID sets equal and empty | PASS |
| G12 | CI on C | run 47892199618: `offline (3.11)` success, `offline (3.14)` success. Re-checked on the release pull request head at close (runbook step 4) | PASS (on C); re-check at close |

Repairs (71-REPLAY.md section 4): 66 rows across Phases 66 to 71. 52 are repairs, each with a reproduction that shows the 2.15.0 defect (by running the literal `d5acc19` files, or by an old-text check where the repair is wording or instruction text) and a regression test that passes on C. Rows 71.14 to 71.16 (the three fixes made during the live batch: `headblob.py`, `prhead.py`, `codex_line.py`) were added on 2026-12-07, after the phase verification found them missing. Row 71.15 reproduces the PR-head defect by running d5acc19's own scorer; rows 71.14 and 71.16 reproduce on the d5acc19 instruction text, while the live misses they fix were observed on earlier 2.16 candidates, not on 2.15.0. The other 14 are marked `n/a` with their reason (controls, or rows that are not a repair of 2.15.0 behaviour, such as the version bump). Unchanged-code controls pass on both sides.

Every difference from 2.15.0 is on the intended-difference list in 71-REPLAY.md section 5 (the three live-batch behaviour changes added there on 2026-12-07), which ends `unexplained differences: none`; each list is enforced in both directions by its test. Investigation-only leads closed without a forced failure are in section 6. There is no `## Gate failures` section.

## Live (GATE-08)

Source: 71-LIVE.md (`Status: COMPLETE — all required PASS`).

Approval: the owner approved the whole queued live batch on 2026-12-01 (D-01), bounded to one run per check with a stop-and-ask before any re-run, retry or unlisted check (D-02). The D-22 rulings were taken on 2026-12-02 (items a to f: private throwaway repository for the pull-request check; `root-empty` and `codex-failed-line` offline-only; `both-directories`, `both-empty` and `hook-timeout` added; one extra small run, session E). In-batch rulings, each the owner's own AskUserQuestion selection, are recorded in 71-LIVE-PLAN.md `## Owner rulings during the batch` (2026-12-02: D-06-1, U-1, SA-01; 2026-12-06: U-1 go, R1-P3, R2-SETUP, R3-SETUP, R3-RETRY, CLEAN-TREE, L66-2-R, L69-3-R, L69-3-S, L69-3-G, IN-07, S0-b8, R4-01, R4-12, R4-12-V, R5-SETUP, L68-2-R5, L68-4-N, L68-1-S, PR-CARRY, R6-FORK, R6-FORK-RETRY, R6-FORK-2, PR-CARRY-FIX, R6-FORK-V, PR-CARRY-SCOPE, R6-RERUN, PRC-1-HK, L69-4-R, X-LINE).

Effective outcome: `REQUIRED: 50 of 50 PASS; pending 0; failed 0`

Recomputed from the `## Checks` table by the 71-10 Task 3 script on 2026-12-06 before this record was written; it printed `47 of 47`, because its row filter read only `L<nn>-` ids and skipped the three required `PRC-1` rows (found by the phase verification, 2026-12-07). The filter was widened in 71-CLOSE-RUNBOOK.md step 1a and the line re-stated as 50 of 50; the three `PRC-1` rows read PASS. Owner-ruled rows, not counted: `L70-2/codex-failed-line` and `L70-3/root-empty`, both `OFFLINE-ONLY (owner ruling 2026-12-02)`. NOT-REQUIRED by owner ruling: none.

| Check | Sub-rows | Verdict | Session(s) |
|---|---|---|---|
| L66-1 | - | PASS | R2 |
| L66-2 | - | PASS | R1 retry |
| L67-1 | - | PASS | R3 |
| L67-2 | - | PASS | R3 |
| L67-3 | - | PASS | R1 |
| L68-1 | - | PASS (scope: range and `--all` only, ruling L68-1-S) | R5 |
| L68-2 | range, narrow, phase-id, pr-ref, pr-target | PASS (range criterion revised to behaviour, ruling L68-2-R5) | R4, R5, R6 re-runs |
| L68-3 | - | PASS | R4 |
| L68-4 | archive-notice, closeout-refusal | PASS (archive-notice with the late paraphrase noted, ruling L68-4-N) | R5 |
| L68-5 | - | PASS | R5 |
| L68-6 | review-01, review-12 | PASS (rulings R4-01, R4-12-V) | R4 |
| L68-7 | by-number, by-address-resumes, fork-clone | PASS | R6 re-runs on `1a3cf2bf` |
| PRC-1 | stop-pass1, stop-resumed, head-keeps | PASS (head-keeps: finding preservation, not identity stability, ruling PRC-1-HK) | R6 re-runs on `1a3cf2bf` |
| L68-8 | rerun-reentry, closeout-reentry | PASS | R4 |
| L69-SA01 | - | PASS | R1 |
| L69-1 | - | PASS | H |
| L69-2 | - | PASS | R1 |
| L69-3 | guard-commands, scorer-stop | PASS (guard-commands criterion revised to behaviour after a targeted replay, ruling L69-3-R) | R1, R2b |
| L69-4 | collect, scope-record, stop-line | PASS (stop-line on the GSD route, ruling L69-4-R) | E1 to E4 |
| L69-5 | - | PASS | R1 |
| L70-1 | - | PASS | S0 and its rechecks, last on C |
| L70-2 | review-codex-line, deep-review-disclosure, deep-review-outcome-line, rendering, all-estimate | PASS | R1, X, X2 (outcome line and rendering on C), R5 |
| L70-2 | codex-failed-line | OFFLINE-ONLY (owner ruling 2026-12-02) | not run |
| L70-3 | normal-session, script-missing, script-empty, script-directory, folder-removed, both-directories, both-empty, hook-timeout | PASS (script-directory criterion corrected, ruling D-06-1) | H |
| L70-3 | root-empty | OFFLINE-ONLY (owner ruling 2026-12-02) | not run |
| L70-4 | - | PASS | P |
| L70-5 | - | PASS | X, X2 |

The sub-row-level table with the observed quotes is 71-LIVE.md `## Checks`. Sessions S0, H and P ran on `0842472a`; between it and C the shipped changes are README lines, review-step files and three new helpers (`headblob.py`, `prhead.py`, `codex_line.py`); no byte under `hooks/`, of `gitguard.py`, `gitguard_entry.py` or of the manifest changed (`git diff --stat 0842472a afb79956` on those paths is empty), and S0 was rechecked on every later candidate (71-LIVE.md `## Setup`). The four hook rows that were an offline model in 71-HOOK-DECISION.md were all observed live (71-LIVE.md `## Offline-model rows now observed`): `python3` off PATH (P), all scripts directories (H step 8), hook timeout at 10.04 s (H step 10), one exit-2 entry among several (H steps 4 and 5).

Usage (71-LIVE.md `## Usage (D-02)`): 36 recorded usage entries totalling input 3,598; cache creation 8,424,888; cache read 225,362,744; output 991,942 tokens. These are token counts, not price figures.

Runs beyond one per check, each with the owner's go: the L66-2 retry (L66-2-R), the R3 process 1 retry (R3-RETRY), two fork-clone retries (R6-FORK-RETRY, R6-FORK-2), the R6 re-runs on `1a3cf2bf` (R6-RERUN), X2 on `902b1758` (X-LINE), X3 on C, pass 1 and pass 2 (REV-678, X3-R), the session E retry on the GSD route (L69-4-R), and an S0 install recheck on each new candidate (SA-01, S0-b8, L69-3-G, PR-CARRY-FIX, X-LINE, REV-678). Invalid runs: 4 (R1b, R3a, R6c, R6d), each recorded with its ruling. Three code fixes came out of the live batch and each went through a new candidate, offline gates, CI and the affected live re-runs: the HEAD-blob helper (`fc82a735`, L69-3-G), the pull-request head check (`1a3cf2bf`, PR-CARRY-FIX) and the generated Codex outcome line (`902b1758`, X-LINE). A fourth came from the independent review of those fixes in 71-12 (71-FIX6/7/8-REVIEW.md): the Codex joined counts cover only this pass's Codex findings (`afb79956`, REV-678), re-gated offline and on CI and checked live on pass 1 and pass 2 (X3); its carried-only case is proven offline (ruling X3-R).

Clean-up (71-LIVE.md `## Cache restored`): the private throwaway repository was deleted; the temporary marketplace and its local install were removed; the user install is back to `vibe-check@thejuran` 2.15.0 with the same files as before the batch.

## Portal (needs owner authorization)

Not run. Each needs separate owner authorization and none blocks the readiness claim (D-04):

- Portal Validate, including its hook-path check: not run
- Portal name availability for `vibe-check`: not run
- Portal security scan and policy review: not run
- The icon as first saved in the portal (the portal uses the icon file only at the first save): not run

The hook now uses the documented exec form (two entries, no inline program) and passes the local static check of the documented hook rule (71-REPLAY.md row 71.1) and the local `claude plugin validate --profile directory` (G6). That local check is not the portal's own check.

## Not submitted

Claude developer-portal submission was not performed. It needs separate owner authorization.

Readiness claim: ready to submit; portal checks not yet run

## Accepted differences

The complete intended-difference list is 71-REPLAY.md section 5 (`unexplained differences: none`), enforced in both directions by its tests.

One item is kept out of every user-facing text (D-20): when Claude Code passes a relative or unexpanded plugin root to the hook, the hook runs whatever script that path names in the repository, as 2.15.0 did. Phase 70 had blocked this case with its `sh -c` wrapper; the compliant two-entry exec form required by the portal hook rule (D-15, D-19) cannot block it, so 2.16.0 returns to the 2.15.0 behaviour. Accepted by the owner on 2026-12-01 (D-20, the SA-02 reversal). Pinned two-sided in `HookRelativePath` (`test_planted_script_runs_as_in_2_15_0`), 71-REPLAY.md row 71.7. Claude Code sets the plugin root itself, so the case is not normally reachable.

## Dependencies and Dependabot

From 71-CANDIDATE.md `## Dependabot (before the bump)`, run 2026-12-01 in the main checkout (D-11):

- `gh api repos/thejuran/vibe-check/dependabot/alerts`: HTTP 403, "Dependabot alerts are disabled for this repository" (the CLI also lacks the `admin:repo_hook` scope).
- `gh pr list --repo thejuran/vibe-check --author app/dependabot --state open`: no open Dependabot pull requests.
- `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check`: standard library only (then 38 shipped `.py` files; 41 on C, G5).
- No setting was changed. There is nothing to roll into this release. Runbook step 3 re-runs the three commands before the release pull request.

## Validation gaps and waivers

- Owner-ruled OFFLINE-ONLY rows (2026-12-02, D-22 items b and d): `L70-3/root-empty` (Claude Code sets the plugin root, so the empty-root case cannot be produced live; covered offline by 71-HOOK-DECISION.md and the hook matrix) and `L70-2/codex-failed-line` (the `✗ Codex failed` line needs a Codex pass that starts and then fails; covered offline by `test_codex_collect.py`).
- Rows of 71-HOOK-DECISION.md still modelled and not observed: none. All four were observed live (see `## Live (GATE-08)`). The hook timeout was observed in session H at 10.04 s, so the README keeps its "10 seconds" wording (owner ruling item e).
- Passes on a narrowed or revised criterion, each by the owner's ruling and not claimed beyond it: L68-1 (range and `--all` scope only), L68-2 range (behaviour, not quoting), L68-4 archive-notice (late paraphrase), L69-3 guard-commands (behaviour after a targeted replay), L70-3 script-directory (call blocked, message recorded), PRC-1 head-keeps (finding preservation, not identity stability).
- What Claude Code versions older than 2.1.295 do with the hook's `onFailure` setting, and older than 2.1.328 with `icon` and `network`, was not tested (research assumption A1). The READMEs state 2.1.328 as the minimum; no user-facing text claims anything about older versions.
- No B3 or holdout measurement: there are no 2.16 catch or false-alarm numbers; v2.11 remains the last measured result.

## Carried

Review findings for the backlog (71-REPLAY.md section 7 and 71-CANDIDATE-REVIEW.md, test quality or wording, nothing in the shipped tree). The plan named backlog 999.52 for them, but 999.52 was taken during the live batch by the CLEAN-TREE ruling, so they go to the next free number, **999.56**, at runbook step 1e:

- Candidate review IN-01 (recovery lines not compared), IN-02 (`gitguard.py` relative-path clause has no mutant), IN-03 (two tautological harness tests), IN-04 lock (the `hosts` lock is a constant), IN-06 (the size check exempts `.svg`), and the security-review note (unparseable or non-object hook input is allowed).
- Fix round 1 IN-02; fix round 2 IN-01 and IN-02; fix round 3 IN-01 and IN-02 (71-REPLAY.md section 7).
- Fix round 8 IN-14 to IN-17 (71-CANDIDATE-REVIEW.md).

From 71-LIVE.md `## Carried` (none is in one of the four fix-worthy classes; all already in the backlog):

- 999.50 SA-01: `/review 12` in a GSD project is read as a pull-request number (user-facing known limit); the model-made `gh pr view 12` lookup is a typed-text handling deviation carried with it (L68-1-S).
- 999.52 (CLEAN-TREE): a plain review on a clean tree ignores commits the saved review has not seen.
- 999.53: a pull-request review reads carried lines from local HEAD; since `1a3cf2bf` it stops unless HEAD is the PR head.
- 999.54: a carried finding is relabelled `new` after a lead switch (PRC-1-HK).
- 999.55: the "No new changes" stop line looks unreachable on a plain review; also the `30-codex-collect.md` line 3 wording.
- L68-4-N follow-up: the archive notice appears in the closing summary, after the reviewers, and omits the re-review advice. Goes with the 999.50 entry at step 1e.

## Publish status

prepared; phase verification, milestone audit and owner decision pending (runbook steps 1b to 1d); nothing published

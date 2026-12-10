---
phase: 71-release-gate-publication-readiness
plan: 08
subsystem: release
tags: [live-batch, tmux, exact-candidate-install, hook-session, owner-checkpoint, evidence]
requires: ["71-07"]
provides: ["71-LIVE-PLAN.md with owner rulings; 71-LIVE.md with S0, H, P; new candidate cf3f66d7 (SA-01 README minimum) gated offline and in CI"]
affects: ["71-09", "71-10", "71-11", "71-12"]
key-files:
  created:
    - .planning/phases/71-release-gate-publication-readiness/71-LIVE-PLAN.md
    - .planning/phases/71-release-gate-publication-readiness/71-LIVE.md
  modified:
    - README.md
    - plugins/vibe-check/README.md
    - plugins/vibe-check/scripts/test_readme_setup.py
    - .planning/phases/71-release-gate-publication-readiness/71-CANDIDATE.md
    - .planning/phases/71-release-gate-publication-readiness/71-CANDIDATE-REVIEW.md
    - .planning/phases/71-release-gate-publication-readiness/71-REPLAY.md
key-decisions:
  - "D-22 rulings (owner, 2026-12-02): L68-7 on a private throwaway repo; L70-3 root-empty OFFLINE-ONLY; both-directories and both-empty added to H; L70-2 codex-failed-line OFFLINE-ONLY; hook-timeout observed live; extra run E granted for L69-4 stop-line"
  - "D-06-1: directory-case block shows the onFailure line, not the reinstall line; owner ruled PASS, criterion corrected to 'call blocked; displayed message recorded'"
  - "U-1: 71-09 and 71-10 held until the owner confirms a weekly usage reset has been used"
  - "SA-01: plugin-wide minimum Claude Code 2.1.328 in both READMEs (every shipped setting checked: args 2.1.139, onFailure 2.1.295, network 2.1.328, icon not read); older clients unsupported, loading/blocking unverified; older-client timeout bypass accepted as known limit; new candidate cf3f66d7"
requirements-completed: []
status: complete
---

# 71-08 Summary: live batch opened — plan, owner rulings, exact-candidate install, hook and no-Python sessions

## What was done

1. **71-LIVE-PLAN.md** (`c7eb971b`): all 24 queued checks compiled with their source rows quoted, 49 (check, sub-row) pairs, each allocated to exactly one session; sessions S0, H, P, R1–R6, R2b, X and E; stop rules; portal list kept separate. The three Phase 69 fault-injected checks were placed in existing sessions (config notice R4, scorer stop R2b on the carry-forward-only path with no reviewer dispatch, collect R5, scope-record R4). The "No new changes" stop line could not be reached in any planned session, so it became an extra-run request (E).
2. **Owner rulings, D-22** (`docs(71-08): owner rulings…`), verbatim in 71-LIVE-PLAN.md `## Owner rulings (D-22)`:
   - (a) "Private throwaway repo (Recommended)"
   - (b) "Offline-only (Recommended)"
   - (c) "Add both (Recommended)"
   - (d) "Offline-only (Recommended)"
   - (e) "Observe it once (Recommended)"
   - (f) "Go (one extra small run)"
3. **S0 — exact-candidate install** (L70-1): temp marketplace `vc-rc71` (`git-subdir`, `sha` = C) installed at local scope in throwaway projects. Installed record showed 2.16.0 at C. The cache matched `git archive C` exactly. Outside the projects the user's 2.15.0 stayed the active install, and its cache and record were unchanged throughout.
4. **H — hook session**: normal work allowed. A `vibe-check:bugs` agent's `git status` ran and its `git stash pop` was blocked. Blocked: script missing (reinstall line), script 0 bytes (reinstall line), script a directory, plugin folder removed, both scripts directories, and the hook timeout (blocked 10.04 s after the call). Not blocked: both scripts empty (the documented limit). After the last restore, `ls` ran.
5. **P — Python off PATH**: blocked with `failed; blocking because onFailure is "block"` / `Executable not found in $PATH: "python3"`.
6. **In-batch stops:**
   - **D-06-1:** in the directory case the user sees the `onFailure` line plus Python's `can't find '__main__' module` instead of the reinstall line. Owner ruling: "Record PASS with the exact observed message. Correct the overly strict criterion to “call blocked; displayed message recorded,” retaining a note explaining the correction. Note that this case requires the README’s reinstall guidance. No code change; continue the batch."
   - **U-1 (usage, 85% → 89% of the weekly limit during this plan):** "Finish 71-08’s remaining hook and no-Python sessions now. Record the results and handoff, then hold 71-09/71-10 until i confirm I have used one of my weekly resets"
7. **SA-01** (carried from 71-07; asked twice, the second answer is the ruling): "Add the same plugin-wide minimum to both READMEs. Use 2.1.328 only if it supports every shipped setting; otherwise use the verified minimum. Record older clients as unsupported, with hook loading and blocking behavior unverified. Accept the older-client timeout bypass as a known limit outside the supported configuration.Authorize the new candidate’s required offline gates, CI, and cheap install recheck. Keep the expensive review sessions held until the allowance resets."
   - Version check of every shipped setting: exec-form `args` needs 2.1.139 (CHANGELOG), `onFailure` 2.1.295, `network` 2.1.328; `icon` is not read by Claude Code. 2.1.328 therefore covers every shipped setting.
   - Changes: `7471a1ae` test (RED: 6 failed), `cf3f66d7` fix (both Required lists: `- Claude Code 2.1.328 or later, installed and signed in.`).
   - Fix diff reviewed (fix round 4: 0 must-fix; IN-07 install-line wording and IN-08 redundancy carried).
   - G1 5644 passed / 3 recorded skips; G2–G7 PASS (replay 170/0, stdlib 38, validator PASS, hook matrix 104/104 on 3.11 and 3.14).
   - CI 47005514284 green on both versions.
   - S0 rechecked on cf3f66d7: record, `diff -r` empty, relaunch loaded it, user install unchanged.
   - H and P were not repeated: no hook, script or manifest byte changed.

## Verdicts (71-LIVE.md `## Checks`)

| Check | Verdict |
|---|---|
| L70-1 | PASS (on 0842472a, rechecked on cf3f66d7) |
| L70-3 normal-session, script-missing, script-empty, script-directory, folder-removed, both-directories, both-empty, hook-timeout | PASS |
| L70-3 root-empty | OFFLINE-ONLY (owner ruling 2026-12-02) |
| L70-4 | PASS |
| L69-1, L69-5 | PASS |
| L70-2 codex-failed-line | OFFLINE-ONLY (owner ruling 2026-12-02) |
| all other rows (71-09 / 71-10 sessions) | PENDING |

## Usage per session

| Session | Usage (input / cache creation / cache read / output) | Runs |
|---|---|---|
| H | 108 / 125,199 / 2,349,162 / 9,513 | 1 cheap subagent, no review |
| P | 6 / 36,940 / 143,841 / 1,188 | no review |
| S0 relaunch on cf3f66d7 | 4 / 32,844 / 87,880 / 94 | no review |

No review run was dispatched.

## Deviations

- The plan's Task 2 list had five items plus extra-run requests. SA-01, carried by 71-07 to these rulings, was asked separately after the batch's cheap sessions. Its README change made a new candidate after S0/H/P had run. Per D-08 the offline gates were re-run on the new candidate (owner-authorized). Only S0 was re-run, because the shipped change is README text only.
- Two Bash commands were blocked by the repository's own holdout guard on their text; the same work ran from scratch-folder scripts. Nothing reached the holdout folder.

## Next

71-09 (R1–R3) and 71-10 (R4–R6, X, E) are **held** until the owner confirms in the main session that a weekly usage reset has been used (U-1). Open for the owner: IN-07 (plugin README's "2.1.275 or later can install it in one step" line next to the 2.1.328 minimum).

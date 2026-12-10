---
phase: 67
slug: trusted-incremental-scope
status: offline-complete-live-pending
nyquist_compliant: true
wave_0_complete: true
created: 2026-11-19
---

# Phase 67 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Source: `67-RESEARCH.md` §"Validation Architecture". Revised 2026-11-19 after plan-check (D-13, split task 67-05-T2a/T2b, sequential waves). Revised again 2026-11-19 after plan-check iteration 2 (refusal-reason parity with 2.15.0 and its mutant R; the unanswered-prompt stop).

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | unittest-style classes collected by pytest 9.0.3 |
| **Config file** | none (CI invocation in `.github/workflows/offline-suite.yml`) |
| **Quick run command** | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_trust.py plugins/vibe-check/scripts/test_scope_trust_prose.py plugins/vibe-check/scripts/test_diff_ranges.py -k "scope_trust or HeadSha or incremental"` |
| **Full suite command** | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` |
| **Stdlib gate** | `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` |
| **Replay** | `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/replay-67.md` → expect 170 compared / 0 differing |
| **Estimated runtime** | quick: measured 51.92 s (2026-11-20); full ~11-18 min (4977 passed at 16fc0472) |

**What the quick `-k` selects (checked on pytest 9.0.3, 2026-11-19):** pytest matches `-k` against the module file name as well as class and test names. `scope_trust` therefore selects every test in `test_scope_trust.py` and in `test_scope_trust_prose.py` (their planned class and test names, such as `TrustCore.test_legit_resume` or `PersistRecordFence.test_persist_record_*`, do not contain `scope_trust` themselves; the file name is what matches). In `test_diff_ranges.py` only tests whose class or name contains `HeadSha` or `incremental` are selected (`TestStateHeadShaFence`, `test_incremental_route_uses_the_printed_last_reviewed_sha`). Until 67-04 creates `test_scope_trust_prose.py`, drop that path from the command (pytest errors on a missing file).

Run from the repository root (`cd "$(git rev-parse --show-toplevel)"`). Use bare `pytest` (not `python3 -m pytest`). Run fences under `bash -s`, never zsh. No new test may skip on Linux (CI left-out guard); macOS-only skips (non-UTF-8 folder) are allowed.

---

## Sampling Rate

- **After every task commit:** quick command + any touched existing module (`test_diff_ranges.py`, `test_cross_call_vars.py`, `test_pasted_name_guard.py`, `test_worktree_snap.py`, `test_closeout_fresh.py -k last_reviewed`)
- **After every plan wave:** full suite (waves are sequential: one plan per wave, 67-01 … 67-07)
- **Before `/bm:verify-work`:** full suite + stdlib gate + replay vs `d5acc19`, recorded in `67-REPLAY.md` with the intended-difference list
- **Max feedback latency:** under 60 s (quick, estimated), ~10 min (wave)

---

## Per-Task Verification Map

Task IDs are `<plan>-T<task>`; plan 67-05 has tasks T1, T2a, T2b, T3. `…` stands for `pytest -q -p no:cacheprovider`. Helper-level tests live in `test_scope_trust.py`; fence, chain and prose-lock tests live in `test_scope_trust_prose.py`.

| Task ID | Req / SC | Behavior | Threat Ref | Test Type | Automated Command | Status |
|---------|----------|----------|------------|-----------|-------------------|--------|
| 67-01-T2 | SC-1 / SCOPE-01 | literal `d5acc19` bind fence + carry_state accept `head_sha=HEAD` (and a committed-state shape); the old range source hides the committed change | T-67-01 | differential (old literal) | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_trust.py -k repro_999_27_old` | ✅ green (2026-11-20, 16fc0472) |
| 67-01-T2 (RED), 67-02-T2 (GREEN) | SC-1 / SCOPE-01 | candidate helper: same state → exit 3, `SAVED_SHA=`, no `LAST_REVIEWED_SHA=` | T-67-01 | real-git CLI | `… plugins/vibe-check/scripts/test_scope_trust.py -k repro_999_27_candidate` | ✅ green (2026-11-20, 16fc0472) |
| 67-05-T1/T2a/T2b | SC-1 / SCOPE-01 | through the real fences: unconfirmed → wider → range includes the committed change; stop → nothing written | T-67-01 | real-git fence | `… plugins/vibe-check/scripts/test_scope_trust_prose.py -k repro_999_27_candidate` | ✅ green (2026-11-20, 16fc0472) |
| 67-01-T2, 67-02-T1/T2 | SC-2 | HEAD passes `merge-base --is-ancestor`; ancestor-only and always-true mutants fail SC-1 | T-67-01 | real-git + mutant | `… plugins/vibe-check/scripts/test_scope_trust.py -k "ancestor or mutant"` | ✅ green (2026-11-20, 16fc0472) |
| 67-01-T1/T2, 67-02-T1/T2, 67-05-T1/T2a | SC-2 / D-03 | refusal reason line per input class is the one literal 2.15.0 prints: invalid JSON → `refused: state is not valid JSON`; malformed state (`{}`, `{"passes": []}`) → `refused: malformed state: passes`; only a well-formed state with a non-sha head_sha → the head_sha line; mutant R (all collapsed to the head_sha line) fails at helper level and at fence level | T-67-02 | differential (old literal) + mutant | `… plugins/vibe-check/scripts/test_scope_trust.py plugins/vibe-check/scripts/test_scope_trust_prose.py -k "refusal_reason or only_intended"` | ✅ green (2026-11-20, 16fc0472) |
| 67-01-T2, 67-05-T2a | SC-2 | CR-01 refusal unchanged and first (both sides byte-identical) | T-67-02 | existing + differential | `… plugins/vibe-check/scripts/test_scope_trust.py -k cr01_control` ; `… plugins/vibe-check/scripts/test_diff_ranges.py -k HeadSha` ; `… plugins/vibe-check/scripts/test_scope_trust_prose.py -k only_intended` | ✅ green (2026-11-20, 16fc0472) |
| 67-02-T1/T2, 67-04-T1, 67-05-T1/T2a | SC-3 / SCOPE-02 | legit pass ≥ 2 resume: trusted, silent, new change only | — | real-git chain | `… plugins/vibe-check/scripts/test_scope_trust.py plugins/vibe-check/scripts/test_scope_trust_prose.py -k legit_resume` | ✅ green (2026-11-20, 16fc0472) |
| 67-04-T1, 67-05-T1/T2a | SC-3 | fix-loop Rerun after a committed fix resumes silently | — | chain | `… plugins/vibe-check/scripts/test_scope_trust_prose.py -k rerun_silent` | ✅ green (2026-11-20, 16fc0472) |
| 67-03-T1/T2, 67-05-T1/T2b, 67-06-T1 | SC-3 / D-09 / D-10 | range line per mode and basis; step-4 stop names the compared range; render placement | T-67-07 | unit + prose lock + fence | `… plugins/vibe-check/scripts/test_scope_trust.py plugins/vibe-check/scripts/test_scope_trust_prose.py -k "range_line or render_lock"` | ✅ green (2026-11-20, 16fc0472) |
| 67-03-T1/T2 | D-05 | wider start per mode (branch point, phase start), skip counts, off-branch and absent saved commit | T-67-10 | real-git | `… plugins/vibe-check/scripts/test_scope_trust.py -k wider` | ✅ green (2026-11-20, 16fc0472) |
| 67-03-T1/T2, 67-05-T1/T2b | D-13 | GSD with empty `PHASE_START` resolves to the branch point with main and covers the committed change; a mutant that falls back to HEAD fails | T-67-01 | real-git + mutant + fence | `… plugins/vibe-check/scripts/test_scope_trust.py plugins/vibe-check/scripts/test_scope_trust_prose.py -k "gsd_empty_phase_start or mutant"` | ✅ green (2026-11-20, 16fc0472) |
| 67-03-T1/T2, 67-05-T1/T2b | D-13 | no wider start (on main / no main ref): label `none`, never HEAD; prompt offers only saved / stop and says "No wider start exists"; `confirm --choice wider` refuses | T-67-17 | real-git + fence + prose lock + mutant | `… plugins/vibe-check/scripts/test_scope_trust.py -k "wider"` ; `… plugins/vibe-check/scripts/test_scope_trust_prose.py -k no_wider` | ✅ green (2026-11-20, 16fc0472) |
| 67-03-T1/T2, 67-06-T1 | D-13 | "widened" only when the range really reaches further back than the saved commit; otherwise basis `chosen` (no "widened" in the line); always-widened mutant fails | T-67-07 | unit + mutant + fence | `… plugins/vibe-check/scripts/test_scope_trust.py -k "wider or range_line or mutant"` ; `… plugins/vibe-check/scripts/test_scope_trust_prose.py -k range_line` | ✅ green (2026-11-20, 16fc0472) |
| 67-02-T1/T2, 67-05-T1/T2b | D-06 | "use the saved commit anyway" writes the record; next pass silent | — | real-git | `… plugins/vibe-check/scripts/test_scope_trust.py plugins/vibe-check/scripts/test_scope_trust_prose.py -k confirm_once` | ✅ green (2026-11-20, 16fc0472) |
| 67-05-T1/T2a/T2b/T3 | D-07 | `FINALIZE_MODE=1` binds nothing, no prompt, no helper call | — | existing + differential + lock | `… plugins/vibe-check/scripts/test_cross_call_vars.py -k x3_state_file` ; `… plugins/vibe-check/scripts/test_scope_trust_prose.py -k "only_intended or finalize"` | ✅ green (2026-11-20, 16fc0472) |
| 67-02-T1/T2, 67-05-T1/T2b | D-08 | no record (upgrade, fresh clone) → unconfirmed with the upgrade wording; no trust-once path | T-67-04 | unit + prose lock | `… plugins/vibe-check/scripts/test_scope_trust.py plugins/vibe-check/scripts/test_scope_trust_prose.py -k no_record_wording` | ✅ green (2026-11-20, 16fc0472) |
| 67-05-T1/T2b | D-04 / D-11 | a prompt outcome other than the two bind choices (dismissed, free text, question cannot be asked) is a stop: nothing bound, no fence run, no paid reviewer | T-67-18 | prose lock + mutant | `… plugins/vibe-check/scripts/test_scope_trust_prose.py -k not_answered` | ✅ green (2026-11-20, 16fc0472) |
| 67-05-T1/T2b | D-11 | non-interactive + unconfirmed → stop before any reviewer, explains how to confirm | T-67-01 | prose lock + mutant | `… plugins/vibe-check/scripts/test_scope_trust_prose.py -k noninteractive_stop` | ✅ green (2026-11-20, 16fc0472) |
| 67-05-T1/T2b | D-12 | PR/range never narrowed by saved state, no prompt, no empty-incremental stop | T-67-06 | prose lock + mutant | `… plugins/vibe-check/scripts/test_scope_trust_prose.py -k pr_range_not_narrowed` | ✅ green (2026-11-20, 16fc0472) |
| 67-02-T1/T2 | Worktrees | record under the per-worktree git dir; no collision | — | real-git | `… plugins/vibe-check/scripts/test_scope_trust.py -k worktree` | ✅ green (2026-11-20, 16fc0472) |
| 67-02-T1/T2 | Non-UTF-8 | folder `repo\xff` round-trip (Linux) | — | real-git, macOS-skip | `… plugins/vibe-check/scripts/test_scope_trust.py -k non_utf8` | ✅ green on Linux (throwaway python:3.14 container at 16fc0472: test_scope_trust.py + test_scope_trust_prose.py 162 passed, 0 skipped); skips on macOS by design (1 skipped) |
| 67-02-T1/T2, 67-04-T2 | Contract | helper writes only under the store; `00-contract.md` + spines name the path | T-67-03 | real-git + prose lock | `… plugins/vibe-check/scripts/test_scope_trust.py plugins/vibe-check/scripts/test_scope_trust_prose.py -k contract` | ✅ green (2026-11-20, 16fc0472) |
| 67-02-T1/T2 | Imports | helper import set exact; every `subprocess.run` argv list + timeout; single write site | T-67-05 | AST lock | `… plugins/vibe-check/scripts/test_scope_trust.py -k imports` | ✅ green (2026-11-20, 16fc0472) |
| 67-02-T1/T2 | Imports (lock can fail) | each AST lock reports a problem on a broken helper copy: `shell=True` / string argv, an extra import, `os.replace` or a write outside `write_record` | T-67-05, T-67-03 | AST lock-trip | `… plugins/vibe-check/scripts/test_scope_trust.py -k lock_trips` | ✅ green (2026-11-20, 16fc0472) |
| 67-04-T1 | D-01 | Phase 4.5 record fence writes the private copy and never fails the pass | T-67-01 | prose lock + fence | `… plugins/vibe-check/scripts/test_scope_trust_prose.py -k persist_record` | ✅ green (2026-11-20, 16fc0472) |
| 67-06-T2 | Discretion | effective range in `diff_range`; schema unchanged | T-67-07 | prose lock + shape | `… plugins/vibe-check/scripts/test_scope_trust_prose.py -k diff_range` | ✅ green (2026-11-20, 16fc0472) |
| 67-07-T1 | GATE | full suite + stdlib + replay 0-diff + intended-difference record | T-67-16 | gate | full suite + replay above; `67-REPLAY.md` | ✅ green (16fc0472: full suite 4977 passed / 3 skipped / exit 0; stdlib 36 files, none; replay 170 compared / 0 differing; 67-REPLAY.md) |
| 67-07-T2 | Records | validation map closed; `### 999.27` entry carries the outcome note and the research note; no new backlog heading | T-67-15 | record check | `grep -q "Repaired in Phase 67" .planning/ROADMAP.md && grep -q "Carried from Phase 67 research" .planning/ROADMAP.md` | ✅ green (grep checks pass; `### 999.` heading count unchanged at 25) |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `plugins/vibe-check/scripts/test_scope_trust.py` — materializer for `05-state.md` + `30-collect-score.md` + `carry_state.py` + `diff_ranges.py` at `d5acc19`, real-git fixtures, mutants (SC-1 fixture must FAIL on 2.15.0 code first) — plan 67-01
- [x] `plugins/vibe-check/scripts/test_scope_trust_prose.py` — fence, chain and prose-lock tests — plans 67-04..67-06
- [x] Shared fixture: repo with base commit, committed change, optional uncommitted edit, `main` + `origin/HEAD`, a second linked worktree
- [x] D-13 fixtures: GSD with an empty phase start on a feature branch (branch point found) and on `main` (no wider start) — plans 67-03 and 67-05
- [x] Update existing tests that bind the step-2 fence (R8 in RESEARCH.md): seed a record or expect unconfirmed

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live AskUserQuestion prompt wording and option flow on an unconfirmed default-mode resume, and the D-11 non-interactive stop | SCOPE-01 (D-04, D-11) | Prompt is driven by the model in a live Claude Code session | In a scratch repo with a committed state file whose `head_sha` = HEAD and a committed change, run `/vibe-check:review` (pass ≥ 2); confirm the prompt shows saved commit + skip counts and the three options, and the report carries the `Reviewed:` line with the reason. **Status: pending. Not run in this phase; owned by the Phase 71 release gate and needs an owner-approved bounded proposal.** |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 60s (quick): measured 51.92 s on 2026-11-20 (176 passed, 1 skipped, 162 subtests; run alone after the full suite). Recorded in 67-REPLAY.md section 6.1.
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** offline gate passed on 16fc0472 (2026-11-20, 67-07). The Manual-Only live check is still not run (pending an owner-approved proposal, Phase 71), so live evidence is not claimed.

---
phase: 71
slug: release-gate-publication-readiness
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-01
---

# Phase 71 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.3 (unittest-style classes) |
| **Config file** | none (CI flags in `.github/workflows/offline-suite.yml`) |
| **Quick run command** | `pytest -q -p no:cacheprovider <touched test files>` (hook: `plugins/vibe-check/scripts/test_hook_invocation_safe.py`; docs: `plugins/vibe-check/scripts/test_readme_setup.py`; manifest/icon: `test_package_limits.py`) |
| **Full suite command** | `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` |
| **Estimated runtime** | ~900–1600 seconds (only the 3 recorded macOS non-UTF-8-folder skips expected) |

---

## Sampling Rate

- **After every task commit:** Run the touched test files only (quick command). A RED step must show pytest exit code exactly 1 with at least the stated number of failed tests and 0 errors (exit 2 or 5 is not a RED).
- **Full offline suite:** three times, as the plans do: at 71-04 GREEN (after the hook switch), at 71-06 on the tree that becomes the candidate, and at 71-07 gate G1 on the exact candidate. Not after every plan: 71-03 ends red by design (its locks fail until 71-04 switches the hook), so there is no full-suite gate between 71-03 and 71-04; 71-01 and 71-02 run their touched files only.
- **Replay:** `replay.py diff --base rev:d5acc19` (expect 170/0) at 71-07 gate G4 on the exact candidate.
- **Push early:** after 71-04 GREEN the branch is pushed and Linux CI must be green on `offline (3.11)` + `offline (3.14)`; again at the candidate (71-06) and on the release pull request head (runbook step 4).
- **Before `/bm:verify-work`:** Full suite green on the exact candidate locally AND CI green on `offline (3.11)` + `offline (3.14)` at the candidate. Phase verification, `/bm:verify-work 71` and `/bm:audit-milestone v2.16` run on the phase branch before the release pull request (runbook steps 1b and 1c); the publish steps are confirmed afterwards by the post-publish fences.
- **Max feedback latency:** quick ≤ 120 s; full ≤ 1600 s

---

## Per-Task Verification Map

Filled by the planner/executor per plan. Requirement → test map from 71-RESEARCH.md "Validation Architecture":

| Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|----------|-----------|-------------------|-------------|--------|
| GATE-07 | 66–70 repros fail on literal d5acc19, pass on candidate | differential | per-phase selectors (RESEARCH "GATE-07 repair inventory") | ✅ | ✅ green on C 0842472a: 71-REPLAY.md sections 3–4 (per-phase selectors, all at or above recorded counts) |
| GATE-07 | D-15/D-19 hook rows (C5 + onFailure); 28 valid-script cases equal 2.15.0; SA-02 row pinned as intended difference (D-20) | differential + mutants | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_hook_invocation_safe.py` | ✅ re-baseline | ✅ green on C 0842472a: `48 passed, 94 subtests passed` (G7 3.14/3.11: 104 passed each) |
| GATE-07 | `gitguard_entry.py check` refuses missing/0-byte/dir/relative script with the reinstall line | unit + mutants | `pytest … test_hook_invocation_safe.py -k Entry` | ✅ | ✅ green on C 0842472a: `-k Entry` 11 passed, 29 subtests |
| GATE-07 | manifest 2.16.0, `network.hosts == ["api.github.com"]`, icon PNG square 512–2048 px < 2 MB | unit | `pytest … test_package_limits.py -k "Manifest or Icon"` | ✅ | ✅ green on C 0842472a: `-k "Manifest or Icon"` 8 passed, 4 subtests |
| GATE-07 | README hook text names every tested case + D-19 limits + min Claude Code version; old "four tested cases" sentence trips | lock + mutants | `pytest … test_readme_setup.py` | ✅ re-baseline | ✅ green on C 0842472a: `88 passed, 93 subtests passed` |
| GATE-07 | stdlib-only runtime, shipped `.py` count | unit | `pytest .github/scripts/test_stdlib_only.py` | ✅ | ✅ green on C 0842472a: `21 passed`; gate prints `38 shipped .py files; third-party imports: none` |
| GATE-07 | scorer replay vs 2.15.0 | tool | `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/diff.md` | ✅ | ✅ green on C 0842472a: 170 compared, 0 differing |
| GATE-07 | validator: ICON_MISSING + "Hosts not declared" on v2.15 export, absent on candidate | CLI gate | `claude plugin validate --profile directory` on `git archive` exports | n/a | ✅ green on C 0842472a: v2.15 ICON_MISSING + hosts not declared; C success, `Hosts: api.github.com (declared)` |
| GATE-08 | every required live row PASS; offline/live/portal sections separate | manual (live, tmux) | 71-LIVE.md verdicts | n/a | ✅ green on C 36a937fd: `REQUIRED: 50 of 50 PASS; pending 0; failed 0` (recomputed from the checks table 2026-12-07 with the widened row filter that includes the three `PRC-1` rows; 47 of 47 on 2026-12-06 left them out); 2 rows OFFLINE-ONLY by owner ruling 2026-12-02; offline, live and portal in separate sections of 71-RELEASE-RECORD.md |
| GATE-09 | release PR head has exactly the two required checks, none outside pass; `git diff --quiet C origin/main -- . ':(exclude).planning'`; tag on origin/main, release Latest, plugin.json 2.16.0 on main, installed sha == origin/main, "portal not submitted" in the record on origin/main | tool | close runbook fences and 71-12 Task 3 verify (post-publish) | n/a | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] Extend `fail_open_rows`/`start_outcome` in `test_hook_invocation_safe.py` with the `onFailure: "block"` rule (rc ∉ {0,2}, cannot-start, timeout → blocked) plus a control proving the harness still reports a fail-open form
- [x] Measurement script (scratchpad) producing 71-HOOK-DECISION.md tables for F1 / C5 / C5+onFailure on 3.11 and 3.14 before any shipped edit
- [x] `gitguard_entry.py` tests; manifest/icon tests
- [x] Before-side of the hook repro pinned to `3400e72c` (main) or `d5acc19` (v2.15), never a phase-branch commit

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Queued live batch (66: 2, 67: 3, 68: 8, 69: SA-01 + items 1–5, 70 non-portal Pending rows) | GATE-08 | Needs real Claude Code sessions with the exact candidate installed | tmux-driven sessions per 71 live runbook; one run per check (D-02); stop-and-ask on failure (D-06) |
| `onFailure: "block"` observed in-session (directory script, python3 off PATH; hook timeout only with the owner's approval at the 71-08 checkpoint, otherwise the README drops the 10-second term) | GATE-07/08 | Offline harness models, does not observe, Claude Code behaviour | Hook session H / python3-off-PATH session |
| Icon appearance | D-14 | Owner approval before commit | Show rendered PNG to owner (71-05 Task 2, a human-action stop; selection recorded in 71-ICON-SELECTION.md) |
| Owner rulings before the live batch | D-22 | Only the owner can create outward-facing items or reclassify a required check | 71-08 Task 2, a human-action stop; never auto-selected |
| Release go or no-go | D-07, D-08 | One-way public merge, tag and release | 71-12 Task 2, a human-action stop after phase verification and milestone audit; never auto-selected |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 1600s — met on C 36a937fd: the full suite took 1545.18 s (71-REPLAY.md section 2g; 990.55 s on afb79956, 2111.93 s on 902b1758)
- [ ] `nyquist_compliant: true` set in frontmatter — left false (71-11): every task has an automated verify, but not every earlier plan's SUMMARY records that its verify ran, so it is not claimed

**Approval:** pending (GATE-09 is confirmed by the close runbook; 71-12)

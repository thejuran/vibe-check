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

- **After every task commit:** Run the touched test files only (quick command)
- **After every plan wave:** Run the full suite + `replay.py diff --base rev:d5acc19` (expect 170/0)
- **Before `/bm:verify-work`:** Full suite green on the exact candidate locally AND CI green on `offline (3.11)` + `offline (3.14)` at the candidate and the final PR head
- **Max feedback latency:** quick ≤ 120 s; full ≤ 1600 s

---

## Per-Task Verification Map

Filled by the planner/executor per plan. Requirement → test map from 71-RESEARCH.md "Validation Architecture":

| Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|----------|-----------|-------------------|-------------|--------|
| GATE-07 | 66–70 repros fail on literal d5acc19, pass on candidate | differential | per-phase selectors (RESEARCH "GATE-07 repair inventory") | ✅ | ⬜ pending |
| GATE-07 | D-15/D-19 hook rows (C5 + onFailure); 28 valid-script cases equal 2.15.0; SA-02 row pinned as intended difference (D-20) | differential + mutants | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_hook_invocation_safe.py` | ✅ re-baseline | ⬜ pending |
| GATE-07 | `gitguard_entry.py check` refuses missing/0-byte/dir/relative script with the reinstall line | unit + mutants | `pytest … test_hook_invocation_safe.py -k Entry` | ❌ W0 | ⬜ pending |
| GATE-07 | manifest 2.16.0, `network.hosts == ["api.github.com"]`, icon PNG square 512–2048 px < 2 MB | unit | `pytest … test_package_limits.py -k "Manifest or Icon"` | ❌ W0 | ⬜ pending |
| GATE-07 | README hook text names every tested case + D-19 limits + min Claude Code version; old "four tested cases" sentence trips | lock + mutants | `pytest … test_readme_setup.py` | ✅ re-baseline | ⬜ pending |
| GATE-07 | stdlib-only runtime, shipped `.py` count | unit | `pytest .github/scripts/test_stdlib_only.py` | ✅ | ⬜ pending |
| GATE-07 | scorer replay vs 2.15.0 | tool | `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/diff.md` | ✅ | ⬜ pending |
| GATE-07 | validator: ICON_MISSING + "Hosts not declared" on v2.15 export, absent on candidate | CLI gate | `claude plugin validate --profile directory` on `git archive` exports | n/a | ⬜ pending |
| GATE-08 | every required live row PASS; offline/live/portal sections separate | manual (live, tmux) | 71-LIVE.md verdicts | n/a | ⬜ pending |
| GATE-09 | tag on origin/main, release Latest, plugin.json 2.16.0 on main, installed sha == origin/main, "portal not submitted" in record | tool | close runbook fences | n/a | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Extend `fail_open_rows`/`start_outcome` in `test_hook_invocation_safe.py` with the `onFailure: "block"` rule (rc ∉ {0,2}, cannot-start, timeout → blocked) plus a control proving the harness still reports a fail-open form
- [ ] Measurement script (scratchpad) producing 71-HOOK-DECISION.md tables for F1 / C5 / C5+onFailure on 3.11 and 3.14 before any shipped edit
- [ ] `gitguard_entry.py` tests; manifest/icon tests
- [ ] Before-side of the hook repro pinned to `3400e72c` (main) or `d5acc19` (v2.15), never a phase-branch commit

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Queued live batch (66: 2, 67: 3, 68: 8, 69: SA-01 + items 1–5, 70 non-portal Pending rows) | GATE-08 | Needs real Claude Code sessions with the exact candidate installed | tmux-driven sessions per 71 live runbook; one run per check (D-02); stop-and-ask on failure (D-06) |
| `onFailure: "block"` observed in-session (directory script, python3 off PATH) | GATE-07/08 | Offline harness models, does not observe, Claude Code behaviour | Hook session H / python3-off-PATH session |
| Icon appearance | D-14 | Owner approval before commit | Show rendered PNG to owner |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 1600s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending

---
phase: 70
slug: submission-packaging-and-truthful-claims
status: complete
nyquist_compliant: true
wave_0_complete: true
created: 2026-11-30
closed: 2026-12-01
---

# Phase 70 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Source: 70-RESEARCH.md §Validation Architecture, adjusted for owner decisions D-13 (Option B: fix fences, 3.11 + 3.14 tested) and D-14 (hook command change) in 70-CONTEXT.md.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.3 running unittest-style classes (stdlib only in plugin code) |
| **Config file** | none (locked: `no_config_file_holds` forbids pytest.ini/pyproject/conftest) |
| **Quick run command** | `pytest -q -p no:cacheprovider <touched test files>` (bare `pytest`, never `python3 -m pytest`) |
| **Full suite command** | `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` |
| **Stdlib gate** | `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` |
| **Baseline** | 5,410 passed / 3 skipped at Phase 69 gate; re-record at `db5bbb28` before any edit |
| **Estimated runtime** | full suite several minutes; quick runs < 60 s |

---

## Sampling Rate

- **After every task commit:** quick run of touched test files
- **After every plan wave:** full suite + stdlib gate
- **Before `/bm:verify-work`:** full suite green on 3.14 and 3.11 locally, CI green for every matrix job on the pushed branch, replay unchanged
- **Max feedback latency:** ~60 s per task

---

## Requirement → Verification Map

| Req / SC | Behavior | Test Type | Automated Command (as run in 70-10 on 6c62ced5) | Result |
|----------|----------|-----------|-------------------|-------------|
| PKG-01 / SC-1 | Plugin README ≥40 prose words, Phase 69 D-10 note verbatim, no `python3` literal, valid links, required vs optional setup sections | static lock + mutants | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_readme_setup.py` (in the Phase 70 locks run) and `pytest -q plugins/vibe-check/scripts/test_helper_invocation_safe.py -k Readme` (full suite) | ✅ 54 tests in the 456-passed locks run; full suite green |
| PKG-01 / D-02 | Shared setup block identical in both READMEs | static lock + drop/reword mutant per copy | `test_readme_setup.py` (`parity_problems`) | ✅ (same run) |
| PKG-01 / SC-1 | Directory validator passes on clean export; word count + link check recorded | recorded command | `git archive 6c62ced5 plugins/vibe-check \| tar -x -C $OUT; claude plugin validate --profile directory $OUT/plugins/vibe-check`; `prose_word_count`; `curl` per URL | ✅ exit 0 `✔ Validation passed` (ICON_MISSING warning + network.hosts advice open); 585 words; 3/3 URLs 200 — `70-CANDIDATE-CHECKS.md` rows 1-3 |
| D-03/D-04 | Every original node ID collected after split with same outcome; no tracked file > 256 KiB in plugin folder | script + mutation | `python3 -I 70-nodeid-compare.py selftest` (+ 70-01 compare run: 5,422 IDs OK); `pytest -q plugins/vibe-check/scripts/test_package_limits.py` | ✅ selftest OK; 6 passed (locks run); size scan: none over 262,144 |
| PKG-02 / D-13 | Three indented inline `-c` fences fail on a pre-3.14 interpreter before fix, pass after | two-sided fixture + mutants | `pytest -q plugins/vibe-check/scripts/test_codex_fence_python.py` (two-sided evidence on 3.11 in 70-02) | ✅ passed on candidate (locks run + companion fixtures 148 passed); CI 3.11.18 green |
| PKG-02 / D-05/D-07 | Docs name exactly the CI-tested versions (3.11, 3.14); CI runs both on every PR; per-version skip set | static lock + mutants | `pytest -q .github/scripts plugins/vibe-check/scripts/test_readme_setup.py` | ✅ passed (locks run); CI run 46581958134 green on 3.11 and 3.14 |
| PKG-02 / D-06 | Older-Python statement truthful (unsupported below 3.11; TOML notice behavior existing) | unit (existing) | `pytest -q plugins/vibe-check/scripts/test_config.py -k tomllib` | ✅ 1 passed |
| PKG-03 / D-08 | No `GPT-5` model token in current text; "Codex (configured default)"; launch passes no `--model` | static lock + mutants | `pytest -q plugins/vibe-check/scripts/test_agent_prompts.py` (`test_label_is_configured_default`, `test_no_model_override` + regressions) | ✅ passed (locks run) |
| PKG-03 / D-09 | joined / skipped / failed wording by outcome; exactly one Codex line; off line unchanged | fixture (real fences) + static | `pytest -q plugins/vibe-check/scripts/test_codex_collect.py plugins/vibe-check/scripts/test_agent_prompts.py` | ✅ passed (locks run) |
| PKG-04 / D-10–D-12 | v2.11 both readings, MISS attributed, not-measured line, link; no `$` amounts; D-12 disclaimer; Codex billing sentence | static lock + mutants | `pytest -q plugins/vibe-check/scripts/test_public_claims.py` (the README claims lock lives here, not in test_readme_setup.py) | ✅ passed (locks run) |
| D-14 / D-14a / D-14b / D-14c | 70-04 outcome FALLBACK: `sh -c` entry with `[ -f "$1" ] && [ -s "$1" ]`; four failure cases blocked when Python is available, each two-sided with a tripping mutant; valid script equals 2.15.0; `python3` missing measured not blocked (accepted limit); portal-rule conflict recorded as KNOWN RISK | measurement table + static lock + per-case fixture + mutants + README wording lock | `pytest -q plugins/vibe-check/scripts/test_gitguard.py -k HooksJson`; `pytest -q plugins/vibe-check/scripts/test_hook_invocation_safe.py`; `pytest -q plugins/vibe-check/scripts/test_readme_setup.py -k "python_missing or fail_closed or hook_doc"` | ✅ 14 passed; hook file in locks run + `HookFailClosed or HookValidScript or python3_missing` 10 passed; README 13 passed (python_missing/fail_closed) and hook_doc in locks run |
| PKG-05 / SC-5 | Candidate record lists each check performed (with evidence) or pending; companion offline checks pass | existing fixtures + record | `pytest -q plugins/vibe-check/scripts/test_codex_gate.py plugins/vibe-check/scripts/test_codex_translate.py plugins/vibe-check/scripts/test_codex_collect.py plugins/vibe-check/scripts/test_codex_fence_python.py` | ✅ 148 passed, 29 subtests; record `70-CANDIDATE-CHECKS.md` |
| Regression | Full suite, stdlib gate, replay vs 2.15.0 unchanged | full | `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`; `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check`; `replay.py diff --base rev:d5acc19 …` | ✅ 5565 passed, 3 skipped (baseline set), 0 failed; 37 files, no third-party; 170 compared, 0 differing — `70-REPLAY.md` |

----------|----------|-----------|-------------------|-------------|
| PKG-01 / SC-1 | Plugin README ≥40 prose words, Phase 69 D-10 note verbatim, no `python3` literal, valid links, required vs optional setup sections | static lock + mutants | `pytest -q plugins/vibe-check/scripts/test_readme_setup.py plugins/vibe-check/scripts/test_helper_invocation_safe.py -k "Readme or readme"` | ❌ W0 `test_readme_setup.py` |
| PKG-01 / D-02 | Shared setup block identical in both READMEs | static lock + drop/reword mutant per copy | same file | ❌ W0 |
| PKG-01 / SC-1 | Directory validator passes on clean export; word count + link check recorded | recorded command | `claude plugin validate --profile directory` on `git archive` export | record in `70-CANDIDATE-CHECKS.md` |
| D-03/D-04 | Every original node ID collected after split with same outcome; no tracked file > 256 KiB in plugin folder | script + mutation | node-ID compare script; size scan | ❌ W0 (before-lists at `db5bbb28` + compare script) |
| PKG-02 / D-13 | Three indented inline `-c` fences fail on a pre-3.14 interpreter before fix, pass after | two-sided fixture + mutants | real-fence fixture run on 3.11–3.13 interpreter | ❌ W0 |
| PKG-02 / D-05/D-07 | Docs name exactly the CI-tested versions (3.11, 3.14); CI runs both on every PR; per-version skip set | static lock (README ↔ workflow `python-version`) + mutants | `pytest -q .github/scripts/test_workflow_shape.py .github/scripts/test_left_out_guard.py plugins/vibe-check/scripts/test_readme_setup.py -k python` | extend existing |
| PKG-02 / D-06 | Older-Python statement truthful (unsupported below 3.11; TOML notice behavior existing) | unit (existing) | `pytest -q plugins/vibe-check/scripts/test_config.py -k tomllib` | ✅ |
| PKG-03 / D-08 | No `GPT-5` model token in current runtime/contract/README text; "Codex (configured default)"; launch passes no `--model` | static lock + mutants | `pytest -q plugins/vibe-check/scripts/test_agent_prompts.py -k "codex"` | extend existing |
| PKG-03 / D-09 | joined / skipped / failed wording by outcome; exactly one Codex line; off line unchanged | fixture (real fences) + static | `pytest -q plugins/vibe-check/scripts/test_codex_collect.py plugins/vibe-check/scripts/test_agent_prompts.py -k "collect or outcome"` | extend existing |
| PKG-04 / D-10–D-12 | 12/15 beside 15/15, MISS attributed to false alarms, not-measured line, link to RESULTS-v2.11; no `$` amounts in README/commands/phase cost text or `--all` estimate output; D-12 disclaimer; Codex billing sentence | static lock + mutants | `pytest -q plugins/vibe-check/scripts/test_readme_setup.py -k claims` | ❌ W0 |
| D-14 / D-14a / D-14b / D-14c | 70-04 decision point. COMPLIANT: hook command has no inline program, no extra variable, no substitution/wildcard; full paths from `${CLAUDE_PLUGIN_ROOT}`; blocks in every D-14a case on Python 3.11 and 3.14. FALLBACK (D-14b): the Phase 69 `sh -c` entry keeps its regular-file test and gains a non-empty test; the unresolved portal-rule conflict is recorded as a known risk in 70-CANDIDATE-CHECKS.md. Both outcomes: the four failure cases (script missing, script path a directory, plugin root empty, script 0 bytes) blocked and each locked two-sided with a tripping mutant; a valid script runs with decisions identical to 2.15.0. D-14c: `python3` missing from PATH measured as not blocked, recorded as an accepted known limit in both READMEs and the candidate record; every fail-closed claim limited to the tested cases when Python is available | measurement table + static lock + per-case behavior fixture + mutants + README wording lock | `pytest -q plugins/vibe-check/scripts/test_gitguard.py -k HooksJson plugins/vibe-check/scripts/test_hook_invocation_safe.py` and `pytest -q plugins/vibe-check/scripts/test_readme_setup.py -k "python_missing or fail_closed or hook_doc"` | extend existing; ❌ W0 `test_readme_setup.py` |
| PKG-05 / SC-5 | Candidate record lists each check performed (with evidence) or pending; companion offline checks pass | existing fixtures + record | `pytest -q plugins/vibe-check/scripts/test_codex_gate.py plugins/vibe-check/scripts/test_codex_translate.py plugins/vibe-check/scripts/test_codex_collect.py` | ✅ |
| Regression | Full suite, stdlib gate, replay vs 2.15.0 unchanged | full | full suite command + replay as in 69-06 | ✅ |

---

## Wave 0 Requirements

- [x] (70-08, claims part in 70-06/70-07 `test_public_claims.py`) `plugins/vibe-check/scripts/test_readme_setup.py` — D-02 parity, PKG-01 content, PKG-02 tested-version text, PKG-04 claims locks (each with a mutant)
- [x] (70-01) Node-ID before-lists + outcome baseline at `db5bbb28` (before the split) + compare script
- [x] (70-02) Two-sided fence reproduction on a pre-3.14 interpreter (D-13)
- [x] (70-05, pinned for 3.11 in 70-09) Per-version skip set extension to the D-20 left-out guard (owner-authorized in D-13)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Marketplace install of the exact candidate; portal name validation; portal Validate (incl. hook rule) | PKG-05 | Live/portal actions need owner authorization (Phase 71) | Listed as **pending** in `70-CANDIDATE-CHECKS.md`, never marked passed |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Every new lock mutation-tested (no decorative guards)
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending

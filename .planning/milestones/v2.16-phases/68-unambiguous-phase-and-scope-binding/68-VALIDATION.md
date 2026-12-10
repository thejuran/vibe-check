---
phase: 68
slug: unambiguous-phase-and-scope-binding
status: complete
nyquist_compliant: true
wave_0_complete: true
created: 2026-11-29
---

# Phase 68 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source: 68-RESEARCH.md § Validation Architecture.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | unittest-style classes collected by pytest 9.0.3 |
| **Config file** | none (CI invocation in `.github/workflows/offline-suite.yml`) |
| **Quick run command** | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind.py plugins/vibe-check/scripts/test_scope_bind_prose.py plugins/vibe-check/scripts/test_pasted_name_guard.py plugins/vibe-check/scripts/test_review_archive.py plugins/vibe-check/scripts/test_statepath.py plugins/vibe-check/scripts/test_scope_args.py` |
| **Full suite command** | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` |
| **Stdlib gate** | `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` |
| **Replay** | `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/replay-68.md` → expect 170 compared / 0 differing |
| **Estimated runtime** | quick ~30 s; full ~11–18 min (68-10 observed, run alongside other gates: quick 202 s, full 924 s) |

Run from the repo root with bare `pytest`; run multi-line shell under `bash -s`. No new test may skip on Linux (`.github/ci-left-out-tests.txt`).

---

## Sampling Rate

- **After every task commit:** quick run command, plus any existing module the task touched (`test_cross_call_vars.py`, `test_scope_trust_prose.py`, `test_closeout_fresh.py -k only_intended`)
- **After every plan wave:** full suite command (written as a "Wave-end gate" line in the `<verification>` of the last plan of each wave: 68-01, 68-03, 68-05, 68-06, 68-07, 68-08, 68-09; 68-10 Task 2 runs it for wave 8)
- **RED commits:** a RED check passes only when pytest exits 1 with an `AssertionError` and no `error` in its summary line (never a collection error or zero tests selected); the RED verify commands check this themselves
- **After a prose edit:** every test module that names the edited file, found by `grep -l` (68-02, 68-04, 68-07 verify commands)
- **Before `/bm:verify-work`:** full suite + stdlib gate + replay vs `d5acc19` recorded in `68-REPLAY.md`
- **Max feedback latency:** ~30 seconds (quick run)

---

## Per-Task Verification Map

Requirement-level map with the task that makes each row green.

| Task | Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|------|-------------|----------|-----------|-------------------|-------------|--------|
| 68-01-T2 | BIND-01 | d5acc19 silently picks one of two `01-setup`; accepts `phases` / `milestones` / `v1-phases`; prefix `v1` reaches a container; a typed id carrying `$(touch ...)` runs the command (repro, old side green) | fence repro | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k repro_sa01` | ✅ | ✅ green |
| 68-01-T1, 68-01-T3 | BIND-01 | Duplicate exact → refuse, list both, no path printed (D-01) | unit | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind.py -k duplicate` | ✅ | ✅ green |
| 68-01-T3 | BIND-01 | Ambiguous prefix → list candidates with location, ask for full name (D-02) | unit | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind.py -k prefix` | ✅ | ✅ green |
| 68-01-T3 | BIND-01 | `phases`, `milestones`, `*-phases` refused; prefix `v1` not found (D-03); ids `.` and `..` refused by the id rule | unit | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind.py -k container` | ✅ | ✅ green |
| 68-01-T3, 68-02-T1 | BIND-01 | Refusal before any state read (unreadable planted state; AST no-`open` lock, proven to trip) | lock + fixture | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind.py -k before_state && pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k before_state` | ✅ | ✅ green |
| 68-02-T1, 68-02-T2 | BIND-01 | Duplicate / prefix / container refusals through the real `00-scope.md` fence; typed id payload runs nothing; every `VC_TYPED_` here-document under `phases/` has its body line and terminator at column 0 (tree-wide lock + mutant; kept passing by 68-04, 68-06, 68-07); a silent fence is a STOP | fence + prose lock | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k "fence_refuses or fence_lists or fence_refused or typed_id or heredoc_fence_lines or silent_fence"` | ✅ | ✅ green |
| 68-02-T2 | BIND-02 | Unique phase resolves flat and milestone-nested, same id + state key | fence | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k both_layouts` | ✅ | ✅ green |
| 68-02-T2 | BIND-02 | Differential vs d5acc19: only listed lookup cases differ (both directions) | differential | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k only_intended_lookup` | ✅ | ✅ green |
| 68-02-T2 | BIND-02 | WR-01 sentence in 05-state.md and README claims only what is enforced; mutant | prose lock | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k wr01` | ✅ | ✅ green |
| 68-03-T1, 68-03-T2 | 999.48 (BIND-03) | Range allowlist grid (D-10/D-11); PR-reference grid; PR identity: number == same-repository web address (host, owner and repo name ignore case), tab addresses trimmed, other repository and unparseable remote distinct, payload in path/query/fragment refused (D-04, owner decision); accepted values double-quote safe; nothing runs on refusal | unit | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind.py -k "range_allowlist or pr_ref or double_quote_safe"` | ✅ | ✅ green |
| 68-04-T1, 68-04-T2 | 999.48 / OQ-1 (BIND-03) | Typed arguments: payload runs on the d5acc19 normalizer and Phase 0.6 fences, not on the candidate; parity for every existing table row (bash + zsh); both fences have a silent-fence STOP sentence (Phase 0.6 prints `ARGS_READ=1` so a silent fence is visible) | two-sided fence | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k typed_args && pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_args.py` | ✅ | ✅ green |
| 68-05-T1 | BIND-03 | `.superseded-` archive name: no-clobber, `-N` suffixes, not treated as closed, library-only (no CLI arm) | unit | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_review_archive.py -k supersede` | ✅ | ✅ green |
| 68-05-T1, 68-05-T2 | BIND-03 | Schema accepts root `target`; archive-compat unchanged; `record-decisions` / `record-fix-verdicts` keep it; read subcommands unaffected | schema | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_state_shape.py plugins/vibe-check/scripts/test_carry_state.py -k "target or phase68"` | ✅ | ✅ green |
| 68-05-T2, 68-05-T3 | BIND-03 | Owner check: new / match / adopt / set-aside / Close out refusal; stamp single writer; notice says what is not carried forward (D-04..D-09) | unit | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind.py -k "test_target_ or write_site"` | ✅ | ✅ green |
| 68-06-T1 | 999.48 | d5acc19 range fences execute injected payloads; d5acc19 PR fences execute a crafted reference (repro) | fence repro | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k "repro_999_48 or repro_pr_ref"` | ✅ | ✅ green |
| 68-06-T2, 68-06-T3 | 999.48 | Range / PR check fences refuse before any command; accepted range diff equals 2.15.0; PR fence prints one identity for a number and a same-repository address, using only `git remote get-url origin` (no `gh`, no network); both fences print their literal in bash and zsh as extracted | fence | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k "range_allowlist_fence or pr_ref_fence or range_accepted"` | ✅ | ✅ green |
| 68-06-T2, 68-06-T3 | 999.48 | Every `<range>` and PR-reference site quoted and uses the printed literal (separate range and PR checks; the two user-facing messages in 90-finalize.md and the `{"refs": [<ref>,` JSON example in 90-finalize.md and 50-fix-loop.md exempt by exact text, guarded against outliving it); silent-fence STOP per mode; mutants | prose lock | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k "range_sites or pr_ref_sites or prose_stops"` | ✅ | ✅ green |
| 68-07-T1, 68-07-T2, 68-09-T1 | BIND-03 | `--all` narrow-A / narrow-B / whole tree: one key on d5acc19 in a fresh shell (repro); distinct state through resume + Close out on the candidate; narrowed selection; a narrow pasted with its quotes is refused; a silent guard with a typed narrow stops instead of selecting the whole tree; a narrow holding a line break is refused; the containment fence refuses a printed narrow that leaves the repo through a symlink | repro + journey | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k all_narrow` | ✅ | ✅ green |
| 68-08-T1, 68-08-T3 | BIND-03 | `feat/a` vs `feat-a`: one file on d5acc19 (repro); review archives, Close out refuses, same branch resumes | repro + journey | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k branch_collision` | ✅ | ✅ green |
| 68-08-T1, 68-08-T2, 68-08-T3 | BIND-03 | PR #12→#13, PR→range, default→range, repo `02`×`code-review` vs GSD `02-code-review`; wrong Close out on d5acc19 (repro); PR number ↔ same-repository web address resumes and closes out across forms; other-repository address is a different owner | repro + journey | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k target_kinds` | ✅ | ✅ green |
| 68-09-T1 | BIND-03 | Same range text after both ends moved resumes; `..` vs `...` differ; resumed range reviews the updated code | journey | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k range_identity` | ✅ | ✅ green |
| 68-09-T1 | BIND-03 | Legacy state (no `target`) per D-09: GSD proven adopted; others archived on review, refused on Close out; bytes kept in `.superseded-` | journey | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k legacy` | ✅ | ✅ green |
| 68-09-T2 | BIND-03 | Every Close out refusal clears by its named commands (Phase 66 D-16); no refusal across PR forms; state keys unchanged vs d5acc19 | journey + differential | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k "refusal_clears or refusal_names or refusal_never or only_intended_state"` | ✅ | ✅ green |
| 68-01-T3 … 68-10-T1 | all | Named single-anchor mutants each trip their test (one per guard, incl. symlink, masking, structural rule, id rule, legacy-GSD prefix, stored-owner validation, stamp refusal, check-after-migrate order, PR host / owner / repo-name case, PR port rule, same-repository check, PR here-document quoting, indented here-document terminator, the `--all` variants of the fence-removed and finalize-hardwired mutants, per-mode silent-fence STOP sentences, narrow line-break refusal, containment bind, and the prose locks for the lookup fence, the unquoted narrow token, the repo derivation, the single writer and stamp order, and the spine stop sentence) | mutation | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind.py plugins/vibe-check/scripts/test_scope_bind_prose.py -k mutant` | ✅ | ✅ green |
| 68-01-T1 | all | Stdlib gate + count pin 37 | gate | `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check && pytest -q -p no:cacheprovider .github/scripts/test_stdlib_only.py` | ✅ | ✅ green |
| 68-10-T1 | all | README changes block covers the phase, the upgrade note, what is not carried forward, and number == web address (no "one form" advice); mutants | prose lock | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind_prose.py -k readme` | ✅ | ✅ green |
| 68-10-T2 | all | Full suite, replay vs d5acc19 (170 / 0), untouched-file byte identity, changed-file list scoped with `-- . ':!.planning'`, known residuals recorded, in 68-REPLAY.md | gate | `see 68-10-PLAN.md Task 2` | ✅ | ✅ green (dd4428f7: 5296 passed, 3 skipped; replay 170/0) |

Task ids are `<plan>-T<task number>` (for example `68-05-T3` = 68-05-PLAN.md Task 3). Bound by the planner on 2026-11-29 and kept in step with the plan revision of the same day (no task was added, removed or moved; rows gained behaviors only); 68-10 Task 3 sets the final status.

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `plugins/vibe-check/scripts/scope_bind.py` — contract skeleton so RED tests run against something
- [x] `plugins/vibe-check/scripts/test_scope_bind.py` — unit grid, AST locks, mutants
- [x] `plugins/vibe-check/scripts/test_scope_bind_prose.py` — d5acc19 materializer + blob-identity test; repro grid; candidate journeys
- [x] Layout fixture helper: flat, nested, duplicate, container, prefix-ambiguous, subfolder-in-phase
- [x] `.github/scripts/test_stdlib_only.py` count pin bump

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions | Status |
|----------|-------------|------------|-------------------|--------|
| Live model pastes the printed literal (not the raw typed text) into later commands | BIND-03 / 999.48 | Live-model behavior can't be observed offline | Carried to Phase 71 live checks, as in Phase 67 | not run (pending, Phase 71) |
| Live model puts the `$NARROW` token on the here-document line without its shell quotes | BIND-03 | Live-model behavior | Phase 71 live list (68-REPLAY.md section 7, item 5) | not run (pending, Phase 71) |
| `/review 01` routing (digits-only goes to PR mode; leading zero refused there) reads sensibly to a user | BIND-01 | Needs a real session | Phase 71 live list (item 6) | not run (pending, Phase 71) |
| PR reviewed as a number, then as this repository's web address, resumes and closes out; same pair in a fork clone | BIND-03 | Needs a real session and a real remote | Phase 71 live list (item 7) | not run (pending, Phase 71) |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [ ] Feedback latency < 60s (not met when observed: the quick run took 202 s while the full suite ran alongside it; not re-timed alone)
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** offline gate recorded 2026-11-29 on dd4428f7 (68-REPLAY.md); phase verification and the owner's sign-off pending; live rows not run (Phase 71)

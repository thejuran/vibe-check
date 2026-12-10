# Milestones

## v2.16 Publication readiness (Shipped: 2026-12-10)

**Phases completed:** 6 phases, 58 plans, 14 tasks

**Key accomplishments:**

- Verdict.
- Measured all four hook start-up forms on Python 3.11.14 and 3.14.5 (identical results). The chosen two-entry + `onFailure: block` form blocks every failure row except "all scripts 0 bytes". The offline harness now judges blocks through a single function, `entry_blocks`, that knows the `onFailure` field.
- The hook now has a second script, `gitguard_entry.py check`, and `gitguard.py hook` checks it in turn. Each script blocks with the reinstall line if the other is missing, empty, not a regular file, or reached through a path that is not absolute. Both scripts can exit only 0 or 2. The live hooks.json is unchanged; 71-04 switches it.
- This plan rewrites every hook test for your chosen form: two plain `python3` entries, each with `"onFailure": "block"`. The tests fail now, by design, because the live hooks.json is still the Phase 70 `sh -c` form. A dry run with the target text in place passed all three test files, so 71-04 only needs to write `TARGET_HOOKS_JSON` and update the README text to turn them green.
- The live git-safety hook is now two plain `python3` entries, each with `"onFailure": "block"`, and both READMEs list exactly the cases the measured table reads BLOCKED, the one case it does not (both scripts empty), the python-missing blocking behaviour and the minimum Claude Code version (2.1.295; 2.1.328 for the network disclosure).
- plugin.json now reads 2.16.0, declares `api.github.com` as its only network host (named in the plugin README with the GitHub Enterprise caveat) and carries the listing icon the owner chose — a white checkmark on a green rounded tile; the validator passes on a clean export with no findings.
- Root README relabelled for release 2.16.0 with a locked 7-bullet "Known limits in 2.16.0" list; candidate C = `6a50a02ba0534d29130dfa617a79a1d50e5e27e0` pushed and green on offline (3.11) and offline (3.14).
- Review of the 2.16.0 candidate found one real hook fail-open (deeply nested review-agent input) and one missing version caveat; both fixed test-first through three reviewed fix rounds. New candidate `0842472a` passes every offline gate (suite, replay 170/0, stdlib 38, validator, hook matrix on 3.11 and 3.14, CI) with no unexplained difference from 2.15.0.

---

## v2.15 Lean orchestration (Shipped: 2026-11-16)

**Phases:** 62–65 (62: 11/11 plans, 63: 11/11, 64: recorded skip, 65: 7/7) · **Release:** 2.15.0, candidate `b073e31` (PR #12 squash `d5acc19`, tag `v2.15` on origin/main, GitHub release v2.15 (Latest); CI green on the PR head) · **Git:** dd8e4ab..b073e31, plugin + README 26 files, +7,833/−736 · **Timeline:** 2026-11-13 → 2026-11-16 · **Suite:** 4126 passed (scripts), 4599 (repo root), 0 failed, 0 skipped; Mac-only 7; mode/recovery 898; replay vs 2.14.1: 170 runs, 0 differences; 25/26 previously caught defects kept, 0 regressed · **Audit:** tech_debt, 17/17 requirements, integration 7/7, flows 2/2 (`milestones/v2.15-MILESTONE-AUDIT.md`)

**Not measured.** There was no B3 or holdout run, and cost visibility was NO-GO (owner, Phase 62): savings are reported as loaded bytes and counted steps, never tokens or dollars. v2.11 (5/18 · 15/15, MISS) remains the last measured result.

**Key accomplishments:**

- **Baseline and CI (P62, 999.12):** the 2.14.1 behaviour and footprint are pinned under `docs/design/lean-v2.15/` with the improvement criterion written down first; the offline suite and the stdlib-only check run in GitHub Actions on every push and PR to `main` (proven red on a deliberately broken branch). Cost visibility: NO-GO, so the milestone is judged on labelled byte and step counts.
- **Finalize extraction (P63):** Close out's fingerprint, counting and decision commands now run through one tested stdlib helper that returns one result. The extraction alone took Close out from 92 to 83 steps and 136,114 to 129,451 bytes; a permanent side-by-side test runs the literal 2.14.1 step beside the helper (833 scenarios). Four rounds of one-difference-per-round were closed in follow-up PR #11.
- **Cross-call variable check (P63):** one general check walks every phase file and fails on a shell value read across Bash calls; all nine reproduced places were fixed.
- **Extension (P64):** closed as a recorded skip (owner); the candidate carries the Finalize extraction alone.
- **Release gate (P65):** G1–G11 PASS on `b073e31`; WR-02 (empty GSD phase id) reproduced as a regression from 2.14.1 and fixed in the one owner-approved fix round; bounded three-session live smoke PASS. Net at release: Close out 136,114 → 131,381 bytes, 92 → 85 steps; each review path grew +1,705 to +1,966 bytes and +2 steps (named growth, owner-signed). Inline Python in review steps now runs isolated (closes a 2.14.1 `json.py` planting hole).

### Known limits (owner-accepted)

- **999.34:** Phase 62 baseline checks that pass on inputs they should reject (WR-02/WR-03 bypassed by Phase 65's direct recounts).
- **999.35–999.38:** Finalize card temp-file plumbing not yet extracted; cross-call check exceptions and blind spots; helper matches 2.14.1 on inputs it could refuse; Phase 63 review carry.
- **999.39:** a GSD phase lookup can pick one of two same-named phase folders (release-notes known limit); `05-state.md` wording overclaims; test tidiness.
- **Deferred families:** evidence/envelope assembly and dispatch selection need their own baseline; 999.32 fix-loop Rerun stays in backlog.

Known deferred items at close: 4 (see STATE.md Deferred Items)

---

## v2.14 Decision reliability (Shipped: 2026-10-30)

**Phases:** 59–61 (59: 6/6 plans, 60: 16/16 incl. three gap rounds, 61: 5/5 incl. option-B regate) · **Tasks:** 92 · **Release:** 2.14.0, candidate `47978aa` (release PR, squash to main, tag `v2.14` on origin/main per 61-CLOSE-RUNBOOK.md) · **Git:** f2b6a36..47978aa, plugin + README 18 files, +6,000/−108 · **Timeline:** 2026-10-28 → 2026-10-30 · **Suite:** 3821 passed, 0 failed; real-chain 193, mode/recovery 520; replay vs 2.13: 170 runs, 0 differing · **Audit:** tech_debt, 16/16 requirements, integration 8/9, flows 5/5 (`milestones/v2.14-MILESTONE-AUDIT.md`)

**Not measured.** There was no B3 or holdout run. This is a reliability release, judged by reproduced-failure fixtures, mutation checks, replay, and a live smoke of the default review and Close out (owner-approved bounded proposal). v2.11 (5/18 · 15/15, MISS) remains the last measured result.

**Key accomplishments:**

- **Stale decisions re-asked (P59, 999.23):** the wrong-keep shapes CR-01, CR-02 and CR-04 were each reproduced on the real chain and fixed. Evidence is now pooled by obligation/hash, so the reopen/keep result does not depend on row order, the lead, or how rows are split or merged. A deferred member dropped by `min_confidence` stays open. The `--all` deferral-drop path did not reproduce, so it was recorded and dropped.
- **Exact change evidence (P60, 999.24):** nearby/in-diff ranges now come only from added or deleted lines of a real `git diff`, on the default, GSD, range, PR, incremental and `--all` routes. The 3-line-context assumption is gone, except in replay's archival copy.
- **Reliable Finalize (P60, 999.25):** the BLOBFILE/GATEFILE paths are printed and reused literally. A failed or refused attempt writes no report, and a retry revalidates freshness first. This took three gap rounds, which closed the stale-blob recount (WR-01) and the `--finalize` head_sha wedge (WR-02).
- **Release gate (P61):** G1–G9 passed on the candidate, and a live smoke ran under a bounded proposal. Its finding C1 (uncommitted code re-asked) was disclosed in the README under owner Decision 1 = B and re-gated on 47978aa.
- **Integration check:** Phase 60's ranges feed Phase 59's reopen logic through cross-route real-diff fixtures. Finalize's recount reuses Phase 59's `decision_state` and does not recompute it separately.

### Known limits (owner-accepted)

- **999.23 residuals:** the card omits the row's own line when a single edit reaches both it and another spot (WR-01). The "still deferred" note drops from pass 3 onward (WR-02). Both fail toward asking.
- **999.26:** wordier plain-English title references ask instead of resolving (fails safe).
- **999.27:** a committed state file's `head_sha` can narrow the pass ≥ 2 range (hardening deferred).
- **999.28 / C1:** the default route re-asks decisions on uncommitted code every pass, with a false "nearby" reason. This is listed first in the README known limits.
- **PR route:** fails closed above GitHub's diff limits (R17). Range extraction and reopen behaviour are each tested but never chained in one fixture. Only the default review and Close out had a live check.

Known deferred items at close: 4 (see STATE.md Deferred Items)

---

## v2.13 Reliable fix closure and recovery (Shipped: 2026-10-28)

**Phases:** 56–58 (56: 6/6 plans, 57: 23/23 incl. four gap rounds, 58: 23/23 incl. two review rounds + a rollback) · **Release:** 2.13.0 (tag `v2.13`; one squash PR per phase into main, then a release PR) · **Git:** a6c1a24..8e70383 = 4 commits on main (3 squashed phase PRs), 172 files, +40,104/−1,603; plugin 35 files, +15,290/−262 · **Timeline:** 2026-10-18 → 2026-10-28 · **Suite:** 3588 passed, 0 failed · **Audit:** tech_debt, 14/14 requirements (`milestones/v2.13-MILESTONE-AUDIT.md`)

**Not measured.** No B3 or holdout run; this is a closure/recovery release judged by reproduced-failure regression fixtures, mutants and replay (0 regressed). v2.11 (5/18 · 15/15, MISS) remains the last measured result.

**Key accomplishments:**

- **Verified fixes close (P56):** an independent reviewer's confirmation closes a fixed finding on a later run without a dummy edit or a repeated owner confirmation; the owner's six-row iPlayarr case (code added beneath an unchanged pinned line, a tests-only fix, four Codex-origin rows) closes with no "fixed in <sha>" dismissal; `/review` closes a `/deep-review`-only finding or says why it cannot; stale evidence and "still applies" keep findings open.
- **Decision continuity (P57):** defer/dismiss decisions survive line shifts, regrouping and unrelated edits; a decision reopens on a nearby edit, a corroborated severity rise or a newcomer concern, and the card says which; a deferred finding stays open below threshold instead of vanishing.
- **Clear actions and recovery (P58):** "Fix all"/"Apply all" name the rows they skip; each inconclusive re-check reason prints "Next run:" / "You can:" recovery steps that match the code; a clear plain-English answer to a decision card is translated to the card grammar and acted on, and an unclear one gets one follow-up about only the missing piece.
- **Reproduce-first discipline held:** every change landed behind a failing fixture; non-reproducing paths were recorded and dropped (57: N1–N6; 58: bug C, fixed in v2.12).

### Known limits (owner-accepted)

- **999.23:** three wrong-keep shapes where a decided finding is not re-asked after its evidence changes (CR-01, CR-02, CR-04), plus min_confidence and `--all` deferral-loss edges — Phase 57 closed under the D-19 hard stop.
- **999.24:** default-context diffs widen the nearby window to ~8 lines (over-asks only).
- **999.25:** Finalize `$BLOBFILE` across Bash calls (fails safe: Finalize stops).
- **999.26:** wordier plain-English title references ask instead of resolving (fails safe).
- **Unverified live:** the model's own extraction of references from a free-text card answer (D-15; UAT kept in 58-HUMAN-UAT.md).

Known deferred items at close: 6 (see STATE.md Deferred Items)

---

## v2.12 Quiet without hiding (Shipped: 2026-10-17 — UNMET, measurement incomplete; shipped under owner waiver)

**Phases:** 51–54 executed (51: 10/10 plans, 52: 14/14, 53: 14/14, 54: 14/15 + follow-ups 54-16/54-17); Phase 55 measurement campaign DEFERRED · **Release:** 2.12.0 (tag `v2.12` → a4b0c3f, fast-forward of main, atomic push) · **Git:** v2.11.1..v2.12 = 408 commits, 733 files, +170,141/−973 (mostly design evidence and measurement tooling under docs/design/) · **Timeline:** 2026-10-07 → 2026-10-17

**Outcome: UNMET — measurement incomplete.** v2.12's noise target (B3 false alarms ≤ 3/18 · catches 15/15) was not demonstrated: the release measurement campaign (B3 ×3, sealed six-case holdout ×3, 16 preservation + 2 clean-tree accepted-fix runs) was not completed. Owner decision 2026-10-17 (credit budget): live measurement paused, 54-11 re-sweep cancelled, Phase 55 measurement deferred, objective changed to preserving the reliability improvements. v2.11 (5/18 · 15/15, MISS) remains the last measured result.

**Key accomplishments:**

- Sealed six-case holdout (keyed HMAC seal, role isolation, leak-clear on positive evidence) built for an independent release check (Phase 51) — not yet used for measurement.
- Fix-agent hardening + accepted-fix harness (Phase 52): git guard closes bypasses and stops refusing read-only `cd`/`grep`/`sed -n`; mid-pass tag fetch allowed; deterministic fix-commit subjects; whole-token `--finalize`; a containment-sandboxed SDK harness that runs accept → apply → rerun → Close out → finalize end to end.
- Three-outcome reachability replaces the v2.10 helper-gap rule; a never-filtered Needs-verification group with mechanical admission blocks Finalize until each item is decided (Phase 53).
- Release hardening (Phase 54): placeholder NV answers never discard a proven finding; no-overwrite REVIEW.md/state archives with copy fallback and visible stop; separate format-53 state with verified, no-overwrite migration; a confirmed fix closes only after an independent re-check; freeze/identity tooling and containment proofs for measurement.
- Owner-approved independent review of the 21-file post-review delta (~$10–12); three follow-up fixes (88ed70e) locally tested and replay-checked without independent re-review.

### Known Gaps

- **FRZ-01–FRZ-04:** release gates on the final candidate, committed freeze manifest, live identity validation and freeze record — not completed (54-13 delta review replaced by the owner-approved 21-file review; 54-14 not run).
- **MEAS-01–MEAS-05:** B3 ×3, holdout ×3, accepted-fix runs, RESULTS-v2.12.md, MET/UNMET record from gates — not run; outcome recorded UNMET.
- **MEAS-06:** 2.12.0 published under an explicit owner waiver disclosed in the README and tag notes; gates did not pass and RESULTS-v2.12.md was not written.
- **Deferred behavior:** a fixed Needs-verification item gets one automatic independent re-check (next run only); cosmetic "Fix all" label (K2).

Known deferred items at close: 3 (see STATE.md Deferred Items)

---

## v2.11 Quiet loop (Shipped: 2026-10-08)

**Phases completed:** 6 phases (45–50), 41 plans · **Releases:** 2.11.0 (tag `v2.11` → 2a420db), 2.11.1 patch (tag `v2.11.1` → 44c7cbf) · **Git:** v2.10..v2.11.1 = 211 commits, 527 files, +56,832/−5,604 · **Timeline:** 2026-10-01 → 2026-10-08

**Key accomplishments:**

- **Lane gating on evidence (P45):** test-sufficiency is not dispatched when no coverage artifact exists, and the reason is printed on the Phase 1d line; the framework-skill trigger is pinned by a test.
- **Carry-forward integrity (P46):** one writer per state field family; unresolved findings never expire, they close only by verified resolution or an evidence-bound owner decision; a decision snapshot makes "unchanged since pass N" computable.
- **Pause batching (P47):** one card per fix-loop pass and one card at finalize, with pending findings folded in rather than re-asked.
- **Fix-agent verification + git safety (P48):** the fix agent verifies before committing, and each fix lands as its own hunk-isolated commit; review agents cannot mutate git (PreToolUse guard plus before/after snapshot).
- **Measured + released (P49):** B3 ×3 first pass is a MISS on false alarms (5/18 vs ≤3) with catches 15/15. The owner shipped as measured under a disclosed waiver (2.11.0 is not B3-measured because of 11c8afc).
- **Gap closure (P50):** the milestone audit found Close out and `--finalize` broken in phase and plain mode (shipped undisclosed in 2.11.0). Fixed and published as 2.11.1, also under the not-B3-measured waiver.

**Accepted deviation:** REL-01 (false alarms 5/18 vs ≤3/18). **Known tech debt:** see `milestones/v2.11-MILESTONE-AUDIT.md` (spine finalize trigger reads as a substring test; backlog 999.21 fix-agent/gitguard carries; first-run migration misfire; orchestrator follow-ups).

---

## v2.10 Opus 5 rebuild + quiet down (Shipped: 2026-10-01)

**Phases completed:** 6 phases (38, 40-44; Phase 39 dissolved), 44 plans
**Release:** plugin 2.10.0 · annotated tag `v2.10` (object 96564aa → edc450e) · main + tag + feat/v2.9 atomic push, exact-hash verified

**Key accomplishments:**

- B3 ground-truth set grown 6 → 12 sealed organic diffs; v2.10 pass bar pre-registered before any change; Claude-5 baseline on unchanged 2.9.0: catch 15/15 · FP 19/21
- Prose diet: review/deep-review restructured into progressive-disclosure phase files, deterministic families extracted to tested scripts, all helpers resolved from the trusted plugin root, fix-agent path validation (TRUST-01/02)
- Wave 1 scorer interventions (B-SEV, B-REWEIGHT, H-LANE) tuned offline via a zero-catch-regression replay harness; Wave 2 agent-side safe-change recognition + confidence ceilings
- Honest post-change measurement: untuned first pass MISS (false alarms 6/18, catches 13/15); one prompts-only retune → combined PASS 3/18 · 15/15, explicitly flagged as tuned on the same set
- README made current for Claude 5 (models, tiering, config, labeled cost estimates) with corrected provenance, measured-setup disclosure, and known-issue / known-tradeoff disclosures

**Tech debt carried:** fix.md description vs pinned Opus; measurement scripts ship in install; 214c7df post-measurement Codex-wait change (disclosed in RESULTS); 999.20 stash-pop; Rule-2 quieting.

---

## v2.9 Prove it (Shipped: 2026-07-08)

**Phases completed:** 9 phases, 6 plans, 8 tasks

**Key accomplishments:**

- Wired the `codex` knob live end-to-end: `--codex off|auto|on` now reaches config.py in all 5 review modes via a Phase-0 `$SCOPE_ARGS` normalizer, the BashOutput smoke gate is launch-gated so a non-launching Codex never hard-blocks the native review, and every `/deep-review` run prints exactly one legible Codex-status line — prose/dispatch only, score.py byte-frozen.
- 1. [Rule 2 - Missing critical] Sentinel persists `start_branch`/`start_sha`
- Owner drove `/deep-review` N=3 across all 6 committed test diffs; every run's isolated fresh state (len(passes)==1, head_sha==base_sha) + full-worktree diff (tree.diff.sha256 == kit-build value) is committed at its run boundary — 18/18 scoreable, verified on disk, ready for Wave 3 scoring.
- vibe-check's first-ever aggregate quality numbers — catch-rate 8/9, false-positive-rate 6/9 — scored from 18 owner-driven /deep-review runs against a cryptographically pre-registered answer-key blob, with a D-11 verdict to PROCEED on the FP-driving design challenges.

---

## v2.8 Tunable, quieter reviews (Shipped: 2026-07-01 — early manual close)

**Phases completed:** 30–32 in full + 33 partial (33-01 only), 11 plans; Phase 34 superseded by a
manual close (owner directive "merge everything and push as 2.8"). plugin.json 2.8.0 (`6002cae`),
merge commit `f19be14` on main (real merge — main carried 14 Fable-findings-doc commits), annotated
tag `v2.8`, main+tag+branch pushed and hash-verified. Suite at ship: 356 tests + 221 subtests.

**Delivered (planned scope):**

- **Phase 30 — config surface**: `scripts/config.py`, the never-raise `.vibe-check.toml` reader
  (per-key degrade-to-default + warning, never aborts a review; 1-MiB pre-parse DoS guards);
  precedence CLI flag > toml > default; first consumers `thresholds` (band floors via
  `band_for(score, thresholds)`), `disabled` agent roster (core-agent disable announced),
  `top_model`. Zero-config path byte-identical to v2.7 (GOLDEN_DIGEST frozen).

- **Phase 31 — confidence axis**: `agent_confidence` visible on every rendered finding;
  `min_confidence` (config) / `--min-confidence N` (flag) filter BEFORE scoring with the dropped
  count in the honesty summary ("Below min_confidence" row). Post-ship amendment (Fable A3): the
  valid range is 0–49 — ≥ 50 is refused with a warning, because the pre-scoring filter would
  silently annihilate findings that score into the critical band.

- **Phase 32 — script-enforced noise knobs**: `idiom_floor` band cap (ACTIVE by default at
  `medium`; explicit `off` sentinel distinct from omission) and the reason-aware
  `// vibe-ignore: <reason>` marker (reasoned rides the −50 silenced path; a BARE marker does NOT
  suppress and instead emits one synthetic low "suppression without reason" audit finding).

- **Phase 33 — PARTIAL**: 33-01 shipped the config.py `codex` off/auto/on knob (validated,
  tested). 33-02 (orchestrator wiring: `--codex` flag, always-announce line, fix-loop label —
  LEGIBLE-01/02/03) was plan-approved but never executed → the knob ships validated-but-inert;
  deep-review keeps its v2.2 Codex flow. Deferred.

**Delivered (unplanned scope — the Fable second-model review remediation, buckets 1–3 of
`docs/design/FABLE-REVIEW-FINDINGS.md`):**

- Scorer fixes: absorbed dedup losers recorded in `filtered[]` as `absorbed-into: <hash>` (A2,
  + render rows); deterministic equal-score tie-break by stable_hash (A4); agent-forged
  `status:"persisted"` scrubbed at ingress (A5, security); residual malformed-input crash guards
  — non-hashable severity, lone surrogates via `surrogatepass`, string range endpoints (A6/F9);
  non-finite floats sanitized to null + `allow_nan=False` backstop (A11); case-insensitive
  silenced markers incl. `//nolint`/`#noqa` (A13); `intent-doc-match` drop reason (F8); honest
  out-of-diff docs (A12).

- `scripts/guard.py` + 22 tests: the ONE fail-closed, missing-path-tolerant path-containment
  check, replacing ≥5 drifted inline copies (four failed OPEN on empty `$ROOT` — including the
  copy guarding fix.md's auto-committing path; the realpath variants silently downgraded Codex
  findings about deleted files). All sites in review.md / deep-review.md / fix.md /
  codex-adversarial.md rewired (A7/B2, A10/B3).

- State-key branch slug (A9): slashed branch names no longer break the flat-filename disjointness
  proof or silently restart carry-forward.

- Gen-2 calibration retrofit on the 9 gen-1 agents (A1): off-hunk confidence ceilings +
  `pending:` notes, per-check severity tags, SAFE never-flag lists, confidence anchors — onto
  bugs (+ `logic-error` home, race-condition FP guard), architecture (testable gates, severity
  caps), compliance (+20-amplifier calibration, qualified-rule discipline), impact (notes must
  also emit findings), framework-react, and the 4 language agents (go's two deterministic FPs
  deleted/version-gated, A14; angular's :37 contradiction fixed, A15). No new checks; no scorer
  or `CATEGORY_DOMAIN` changes.

**Known deferred (recorded in STATE.md):** 33-02 wiring (⚠ needs rebase — the Fable work edited
the same review.md regions); Phase-34 planted-fixture smoke proofs + per-phase deep-review gates
(Phase 33's deep review never ran); Fable answer-key fixes (A8/A16), security.md critique pass,
B3 harness execution, design challenges, twin proposals.

---

## v2.7 Framework coverage (Shipped: 2026-06-30)

**Phases completed:** 12 phases, 7 plans, 13 tasks

**Key accomplishments:**

- Task 1 — `agents/framework-express.md` (new, 146 lines).
- framework-vue reviewer (sonnet) catching Vue 3 Composition-API defects across five categories — reactivity / composition-api / lifecycle-cleanup / template / props — with the Vue 3.5 defineProps-destructure false positive guarded out, wired across all six touchpoints plus .vue language routing, locked by a no-twin regression test (suite green at 144).
- framework-angular reviewer (sonnet) catching Angular defects across five categories — rxjs-leaks / change-detection / di-scope / lifecycle / rxjs-composition — with the modern-idiom false positive (takeUntilDestroyed/takeUntil(destroy$)/async-pipe/self-completing-sources/signals) guarded out, wired across all six touchpoints, locked by a no-twin regression test (suite green at 145).
- Security-weighted Electron reviewer agent (six CVE-class categories, renderer-XSS → Node-RCE framing) wired across six touchpoints, including the v2.7 milestone's FIRST real score.py twin (`ipc-validation` → `security`) with a broad-blast-radius cross-confirm regression test.
- RN-native reviewer (six categories, four FP-guards) dispatched DISTINCTLY from web React via a dual-emit triage rule, with the list-perf->impact twin closing WIRE-02 at the full 12-agent fleet — the LAST framework agent in v2.7.
- Proved all five v2.7 framework agents (Express, Vue, Angular, Electron, React Native) fire on their framework, catch a planted defect in an owned category, and stay silent on a no-framework diff — via seven separate scoped runs recorded in RESULTS-v2.7.md (written, UNSIGNED).
- Plan:

---

## v2.5 Sharper, more legible reviews (Shipped: 2026-06-28)

**Phases completed:** 13 phases, 8 plans, 35 tasks

**Key accomplishments:**

- Fixed the copy-paste-broken abandon/resume hint and the `--all --finalize` wrong-state-file bug in `commands/review.md`, and verified the untrusted `PRIOR_PHASE`→`mv` allowlist guard survived — restoring a working resume command and unblocking whole-codebase finalize (the exact defect that forced Phase 12 to skip `--finalize`).
- Deleted the orphaned second scoring contract (with its phantom "High" band) from false-positive-rules.md and pointed it at scoring.md, then reconciled architecture.md by fixing the forbidden "Opus + thinking"/path contradictions and de-pinning its drift-prone version and cost figures.
- deep-review.md now cites review.md by stable section name (Selection table / `--all` per-chunk dispatch loop / branch-flip guard) instead of drifting line numbers, and Codex `title` gets a sanitize-and-KEEP pass (fences/backticks/newlines/control chars neutralized, finding kept, `=` permitted) specified in the codex-adversarial.md contract and mirrored at the Phase 3 translation step.
- Stdlib-only `score.py` (json/hashlib/re/sys) extracts the orchestrator's by-hand scoring into a pure-function stdin->JSON/stdout->JSON batch filter, pinned by the plugin's first test suite (66 unittest cases incl. a frozen golden sha256, an AST import-set guard, and a fail-closed malformed-stdin case).
- review.md Phase 3 now pipes findings through `score.py` once per pass with dev-safe path resolution (working-tree first) and a fail-closed gate that HALTS the review on any scorer error; the five by-hand scoring decision blocks are deleted, Phase 4 asserts a scored_by_script + per-finding band render gate, and Phase 4.5 consumes the script's stable_hash — scoring is now structurally un-skippable, with zero deep-review.md edits.
- Replaced the gameable title-substring +10 matcher in `score.py` with an ORDER-INDEPENDENT category-domain confirmation (union-find native absorption components + an ambiguity-safe adversarial single-domain bridge), and corrected the three prose files that still coached the dead title-substring game.
- Hardened the carry-forward content key in `score.py` (ROBUST-03) so a low-entropy first line (`}`, `);`) is disambiguated by surrounding context WITHOUT ever churning an unchanged finding — the compare now widens BOTH sides to a >=2-line window or DEGRADES to the first-line compare, never a window-vs-single-line asymmetry; the frozen `stable_hash` golden is unmoved (D-07).
- Hardened the "scoring ran" invariant into an unhedged HARD render gate in `review.md` (absent `scored_by_script` ⇒ HALT, no report — ROBUST-04 D-08), added a codex-aware parallel-dispatch detect-and-WARN that never misfires on a normal Codex deep-review (D-09), and added an all-prose single-writer regression-lock to `test_score.py` that is both sound (no SCOPE_HASH false positive) and complete (catches an unfenced prose writer) — ROBUST-01 D-10. `score.py` is untouched; the suite is 109 → 119, all green.
- skip-rules.md gains a conservative docs/planning denylist category and a path-segment code-.md allowlist override (agents/commands/templates/skills) that WINS over the denylist, so a default `--all` excludes planning/docs locations while keeping vibe-check's own instructional `.md` source.
- `commands/review.md` Phase 0 now APPLIES Plan 19-01's docs/planning denylist + code-.md allowlist via an `$INCLUDE_DOCS`-branched mode-5 step d (default `--all` reviews source not docs; `--include-docs` restores the whole tree and the run reports "docs/planning" as a skip reason), accepts a bare `all` as `--all` silently, and concludes with one clean `Mode: …` line — all `$ALL_MODE`-only, with the four diff handlers and the `$NARROW` guard byte-stable, and `/deep-review --all` inheriting everything by delegation (verified, not duplicated).
- Five stdlib-only defensive guards on `score.py` so a single malformed agent finding can no longer hard-crash a review run: a `_valid_finding` non-dict container guard + ingress filter, a `_safe_window` string-element coercion (C3 + HOLE 1), an import-free non-finite `agent_confidence` guard (HOLE 2), and an envelope fail-closed list-guard (C4/C5/C6, D-02) — all 123 existing tests stay green, formula/banding/thresholds/golden-digest untouched.
- The T1-T21 malformed-shape regression suite that LOCKS the Wave-1 score.py crash guards plus the three v2.4-dogfood hygiene fixes (subprocess timeouts, single GOLDEN_DIGEST constant, tightened loose assertions) — every dogfood-named crash class and the two adversarial-found holes now have an explicit case asserting the post-hardening OUTCOME (skip+report / kept-and-degraded / fail-closed / valid-empty), not merely "did not raise"; the full suite is 140 tests green (123 prior + 17 new), score.py untouched, the golden digest frozen value preserved.
- New deep-review-only `test-sufficiency` agent that judges test adequacy by consuming an orchestrator-injected `<coverage-artifacts>` block — risk-weighting gaps by file role, surfacing branch-coverage weakness in plain language, and skipping-and-noting cleanly when no coverage data exists.
- Wires the Plan 21-01 test-sufficiency agent into `/deep-review`: a Phase 1d coverage-artifact discovery pre-step (two-stage repo-level gate + per-chunk assembly) that injects a gated `<coverage-artifacts>` block into the agent's prompt only, the dispatch-roster rows (deep-only), a budget-gate update counting the new always-on opus agent, and a surgical impact.md carve-out so the two agents don't double-report.

---

## v2.4 Dogfood-driven hardening (Shipped: 2026-06-26)

**Phases completed:** 12 phases, 12 plans, 22 tasks

**Key accomplishments:**

- Neutralized the fix loop's Step A apply-choice menu in `/review` (and `/deep-review` by delegation) — stripped the "(Recommended)" marker from "Apply all findings" and removed the prose note that framed apply-all as the user's preferred workflow, so a developer choosing how to apply review findings is no longer nudged toward blind autonomous bulk-commit.
- Fixed the copy-paste-broken abandon/resume hint and the `--all --finalize` wrong-state-file bug in `commands/review.md`, and verified the untrusted `PRIOR_PHASE`→`mv` allowlist guard survived — restoring a working resume command and unblocking whole-codebase finalize (the exact defect that forced Phase 12 to skip `--finalize`).
- Deleted the orphaned second scoring contract (with its phantom "High" band) from false-positive-rules.md and pointed it at scoring.md, then reconciled architecture.md by fixing the forbidden "Opus + thinking"/path contradictions and de-pinning its drift-prone version and cost figures.
- deep-review.md now cites review.md by stable section name (Selection table / `--all` per-chunk dispatch loop / branch-flip guard) instead of drifting line numbers, and Codex `title` gets a sanitize-and-KEEP pass (fences/backticks/newlines/control chars neutralized, finding kept, `=` permitted) specified in the codex-adversarial.md contract and mirrored at the Phase 3 translation step.
- Replaced the bare triple-backtick fence around the attacker-influenceable `{{current_code}}` snippet with a render-time CommonMark longest-run-aware fence-sizing rule (`max(3, N+1)` backticks), so an embedded ``` run can no longer close the report fence early and spoof the report.
- Stdlib-only `score.py` (json/hashlib/re/sys) extracts the orchestrator's by-hand scoring into a pure-function stdin->JSON/stdout->JSON batch filter, pinned by the plugin's first test suite (66 unittest cases incl. a frozen golden sha256, an AST import-set guard, and a fail-closed malformed-stdin case).
- review.md Phase 3 now pipes findings through `score.py` once per pass with dev-safe path resolution (working-tree first) and a fail-closed gate that HALTS the review on any scorer error; the five by-hand scoring decision blocks are deleted, Phase 4 asserts a scored_by_script + per-finding band render gate, and Phase 4.5 consumes the script's stable_hash — scoring is now structurally un-skippable, with zero deep-review.md edits.
- Replaced the gameable title-substring +10 matcher in `score.py` with an ORDER-INDEPENDENT category-domain confirmation (union-find native absorption components + an ambiguity-safe adversarial single-domain bridge), and corrected the three prose files that still coached the dead title-substring game.
- Hardened the carry-forward content key in `score.py` (ROBUST-03) so a low-entropy first line (`}`, `);`) is disambiguated by surrounding context WITHOUT ever churning an unchanged finding — the compare now widens BOTH sides to a >=2-line window or DEGRADES to the first-line compare, never a window-vs-single-line asymmetry; the frozen `stable_hash` golden is unmoved (D-07).
- Hardened the "scoring ran" invariant into an unhedged HARD render gate in `review.md` (absent `scored_by_script` ⇒ HALT, no report — ROBUST-04 D-08), added a codex-aware parallel-dispatch detect-and-WARN that never misfires on a normal Codex deep-review (D-09), and added an all-prose single-writer regression-lock to `test_score.py` that is both sound (no SCOPE_HASH false positive) and complete (catches an unfenced prose writer) — ROBUST-01 D-10. `score.py` is untouched; the suite is 109 → 119, all green.
- Outcome: v2.4 "Dogfood-driven hardening" is PROVEN, VERSIONED, and TAGGED (locally).

---

## v2.3 Whole-codebase review mode (Shipped: 2026-06-22)

**Phases completed:** 12 phases, 13 plans, 16 tasks

**Key accomplishments:**

- Task 1 (commit f3c1f42) — Phase-0 mode 5 + Phase-0.5 state branch + Phase-1 triage note:
- `/vibe-check:deep-review --all` is now recognized — selection inherited from review.md Phase-0 mode 5 via the existing delegation — and deep-review's own Phase-2.5 architecture prompt swaps `<diff>`→`<files>` under `$ALL_MODE`, completing SELECT-01 on both commands and extending REVIEW-01 to deep mode's architecture agent.
- A deterministic `--all`-gated risk-scoring + chunk-packing step that ranks `$REVIEW_SET` by path-tier (primary) and churn (within-tier), then greedily packs files into 1800-line budget chunks (riskiest seed first, same-directory neighbors filled before spill, over-budget file = own chunk), emitting the `$CHUNK_PLAN` contract with per-file and per-chunk line totals.
- Converted review.md's `--all` interior from a single whole-set dispatch into a sequential per-chunk loop over `$CHUNK_PLAN`: per-chunk triage on `$CHUNK_FILES_i` (Site B), a per-chunk one-turn fan-out building `$FILES_BLOCK_i` and binding BOTH prompt halves to chunk `i` (Site C / Site C-bind), responses accumulating into `$AGENT_RESPONSES`, and Phase 3 running EXACTLY ONCE after the loop — with `$ALL_MODE` overrides adjacent to BOTH legacy Phase-3 hand-offs so neither is reachable per-chunk.
- Closed out Phase 8's two propagation edits: Site D generalized review.md's `--all` reviewed-partial coverage note from "reviewed as a single unit" to the per-chunk oversized-single-file case, triggered DETERMINISTICALLY off `$CHUNK_PLAN`'s recorded per-chunk LINE total (not triage's `size_tier`); Site E EDITED deep-review.md's Phase-2 contract so `/deep-review --all` EXECUTES review.md's per-chunk loop with deep's agent table (architecture+impact per chunk), retiring the old single-unit Differences-table dispatch — with the Codex blocks byte-unchanged.
- `--all` audit output correctness: an `$ALL_MODE` `in_reviewed_set` finding-validity gate, a RENDER-ONLY cross-file dedup display grouping, a C+W/`--full` listing bar, and the P10-C coverage arithmetic fix — all confined to the `$ALL_MODE` branch so the diff path stays byte-stable.
- `/deep-review --all` now fail-closed skips Codex with a named `whole-repo-non-representable` arm (REVIEW-04), and two new Phase-10 notes confirm that 10-01's review.md `in_reviewed_set` / RENDER-ONLY cross-file dedup / listing-bar edits reach `/deep-review --all` by delegation with the deep ≥70 threshold left untouched.
- `--all` is now REPORT-FIRST — a plain `--all` renders the audit, persists state, and stops with a discoverable next-step line (no auto "apply all?" prompt); `--all --fix` is the deliberate opt-in into the existing, unchanged Phase-5 fix loop — implemented as four additive, `$ALL_MODE`-guarded edits to `review.md` with the diff path byte-stable.
- Date:

---

## v2.2 Codex adversarial reviewer (Shipped: 2026-06-21)

**Phases completed:** 3 phases (4-6), 6 plans, 24 commits (v2.1..v2.2)

**Delivered:** Codex (GPT-5-codex) as a second, independent adversarial reviewer in `/deep-review`, with its findings flowing through vibe-check's existing merge/dedup/score/cross-confirm pipeline like a native reviewer. Additive and prompt-only.

**Key accomplishments:**

- **Phase 4** — `agents/codex-adversarial.md`: the Codex→vibe-check translation contract (verdict rule, full field map, `agent_notes` carry, untrusted-data posture, path trust-boundary, fallback policy, worked example). The spec-of-record everything else points at.
- **Phase 5** — `commands/deep-review.md` orchestrator Codex step: `setup --json` probe (gated on `.ready`), versioned-cache plugin-path resolution, one disclosure line, exact-or-skip diff targeting, self-contained 300s `timeout` watchdog, `run_in_background` launch + `BashOutput` collection, translate + join at Phase 3 entry (cross-confirm +10), graceful skip-and-note degradation. `agents/index.md` selection-matrix row. MERGE-01 four-files-unchanged guard (review.md, scoring.md, agent-output-schema.md, triage.md byte-unchanged).
- **Phase 6** — live efficacy proof in this Codex-authenticated repo (planted SQLi + null-deref on a throwaway branch): Codex ran + attributed (EFF-01); **2 findings cross-confirmed +10 dual-attribution** (EFF-02a); de-authenticated run completed with the skip-and-note line (EFF-02b); owner sign-off recorded. Closed the carried-over T-05-09 BashOutput viability gate from the main session.
- **plugin.json bumped 2.1.0 → 2.2.0**; annotated tag `v2.2`. marketplace.json untouched.

**Process note:** Phase 6's plan went through 3 Codex adversarial-review rewrite passes that hardened the release/auth gates (recovery-first auth restore, structured cross-confirm evidence gate, tag-bound-to-commit verification). The residual critical (gitignored `.planning/` approval state can't be cryptographically bound to the tag) is covered by the live in-session human sign-off checkpoint.

**Known deferred:** ASYNC-01/02/03 (background folding, Codex in /review, configurable model/effort) → future milestone. Framework review agents (Express/Vue/Angular/Electron/React-Native) → Phase 999.1 backlog.

---

## v2.1 FastAPI review agent (Shipped: 2026-06-18)

**Phases completed:** 4 phases, 3 plans, 7 tasks

**Key accomplishments:**

- Authored `framework-fastapi.md` — an 11-category FastAPI reviewer prompt with co-located false-positive gates, a tight FastAPI-mechanism-only lane (generic IDOR/path-traversal deferred to security), and per-check severity calibrated to the orchestrator's scorer math.
- One-liner:

---

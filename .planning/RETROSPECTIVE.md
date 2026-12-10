# Retrospective: vibe-check

Living retrospective across milestones. Newest milestone sections are added above the Cross-Milestone Trends section.

## Milestone: v2.2 — Codex adversarial reviewer

**Shipped:** 2026-06-21
**Phases:** 3 (4-6) | **Plans:** 6 | **Commits:** 24 (v2.1..v2.2)

### What Was Built
Codex (GPT-5-codex) as a second, independent adversarial reviewer in `/deep-review`: a contract agent (`codex-adversarial.md`), an orchestrator Codex step in `deep-review.md` (probe → exact-or-skip diff targeting → background launch with a self-contained 300s watchdog → translate → join at Phase 3 entry → cross-confirm +10 → skip-and-note degradation), and a selection-matrix row. Additive, prompt-only, four core files byte-unchanged (MERGE-01). plugin.json 2.1.0→2.2.0, annotated tag v2.2.

### What Worked
- **Cross-model review on the plan caught real holes the plan-checker passed.** The gsd-plan-checker PASSED Phase 6's plan; Codex adversarial review then found 4 high + 1 critical across three passes (auth-restore not actually guarded, weak-run could ship EFF-01-only, sign-off substring bypass, false-green release verify, tag-not-bound-to-commit). Complementary signal, not redundant.
- **Planting a defect in a throwaway branch made EFF-02a deterministic.** Both planted defects (SQLi + null-deref) cross-confirmed +10 on the first authenticated run — no D-06 fallback needed.
- **The efficacy test doubled as the integration check.** The live `/deep-review` run exercised the full Phase 4→5→6 chain end-to-end, which is stronger evidence than a static integration-checker pass.
- **Recovery-first auth invariant + fingerprint check** meant the de-auth proof never risked leaving the user logged out (once the broker-pin gotcha was found).

### What Was Inefficient
- **The de-auth recipe was wrong twice before it worked.** Research said "move auth.json aside"; that was insufficient (broker caches the session). Even after broker teardown + move-aside, *restore* stayed `ready:false` until the per-project broker pin under `~/.claude/plugins/data/codex-openai-codex/state/<project>/broker.json` was cleared. Cost a few diagnostic cycles; now captured to memory.
- **Two zsh unquoted-glob errors** (`*/broker.json`, `broker*.json`) aborted shell steps mid-way; switched to `find`.
- **The SDK's auto-extracted milestone accomplishments were garbage** (pulled deviation-log lines); had to hand-write the MILESTONES.md entry.
- **3 adversarial rewrite passes + 1 over-cap pass** on the plan — worth it for irreversible auth/tag ops, but the last critical (gitignored approval state) was un-closeable at the plan level and only recognized as such after a 4th pass.

### Patterns Established
- **Exact-or-skip external-reviewer diff targeting** — run the external tool ONLY when its representable range provably equals the orchestrator's resolved diff; else fail closed to skip-and-note.
- **Join translated external output at Phase 3 entry** so it rides every merge/dedup/score step like a native agent (cross-confirm for free).
- **Release-gate verification reads from the tagged commit (`v2.2^{commit}`), never the working tree** — closes the accidental-false-green class.
- **Live human checkpoint covers what gitignored state can't bind** — for release gates, accept that `.planning/` approval state can't be cryptographically tied to the tag; rely on the in-session sign-off.

### Key Lessons
- Cross-model adversarial review on the *plan* (not just the code) earns its cost on phases with irreversible operations.
- When de-authenticating a cached/brokered companion, the credential file is not the only state — find and clear the broker/session pin, and verify restore with a no-secret fingerprint.
- Reuse the prior milestone's release shape (v2.1 → v2.2: plugin.json bump + annotated tag) as the template; it removes guesswork.

### Cost Observations
- Model mix: opus on the heavy reasoning (researcher, planner, plan-checker was sonnet, native bugs/architecture/impact opus); Codex (GPT-5-codex) for the adversarial passes + the live efficacy review.
- Sessions: 1 (this milestone run, resumed at Phase 6 from prior-session Phases 4-5).
- Notable: most tokens went to the 3-pass adversarial hardening of a 3-plan validation phase — high ratio of review-to-build because the build was tiny (a version bump) but the operations were irreversible.

## Milestone: v2.5 — Sharper, more legible reviews

**Shipped:** 2026-06-28
**Phases:** 4 (19-22) | **Plans:** 8 | **Commits:** 42 (v2.4..v2.5)

### What Was Built
`--all` that reviews *source, not noise* (a docs/planning denylist + a code-`.md` allowlist
override in `templates/skip-rules.md`, consumed by `review.md`'s mode-5 selection with an
`--include-docs` escape hatch; bare `all` accepted; one-line `Mode:` conclusion). The deterministic
core `score.py` crash-proofed against malformed agent output (container guard, `_safe_window`,
non-finite-confidence guard, fail-closed envelope) and pinned by a T1-T21 malformed-shape matrix. A
new deep-review-only **test-sufficiency agent** — a consume-only coverage reader that risk-weights
gaps and skips-and-notes when no coverage data exists, with the coverage responsibility carved out
of `impact.md`. plugin.json 2.4.0→2.5.0, annotated un-pushed tag `v2.5`.

### What Worked
- **The dogfood caught two real cross-file-drift defects in the tool's OWN contracts** — a
  `review.md` finalize-loop reading `medium_acknowledgments` from a per-pass path nothing writes,
  and a `framework-react` category drift that blocked React↔TS cross-confirm. The exact bug class
  the tool exists to catch, found by pointing the tool at itself. Owner asked to fix before sign-off.
- **The Phase-22 review caught my *fix* over-reaching.** The first React fix mapped all four React
  categories to the broad `style` domain — which would have let an `a11y` finding silently absorb an
  unrelated co-located `type-safety` finding. The review gate drove a tighter correction (map only
  the genuine `hooks`↔`react-hook` twin). The process caught its own mistake before tagging.
- **Verifying the fix end-to-end with a constructed cross-confirm case** (hooks+react-hook still
  merge; a11y+type-safety stay separate) gave hard evidence the tightening was right, not just
  plausible — and became two regression-lock tests the integration check recommended.
- **The frozen golden digest stayed unmoved through every score.py change**, proving each was
  behavior-preserving for existing fixtures.

### What Was Inefficient
- **The moving-HEAD / DOGFOOD_HEAD reconciliation cost real care.** The dogfood ran on one commit,
  then in-milestone fixes + a review tightening + a regression test each moved the runtime source,
  so the tag's source-parity gate (tag must stamp byte-identical runtime to DOGFOOD_HEAD) kept
  failing until DOGFOOD_HEAD was repointed to the last runtime-touching commit and the three threads
  re-confirmed there. Honest, but several extra sync+verify cycles.
- **The install cache needed re-syncing four times** as HEAD advanced through fixes/review/docs —
  each a clean-build-from-committed + `diff -r` + registry repoint. Correct, but repetitive.
- **The orchestrator path produces no per-phase VERIFICATION.md**, so the milestone audit had to
  establish satisfaction from SUMMARY frontmatter + dogfood + integration-check (the v2.4 precedent)
  rather than the audit workflow's assumed per-phase verifier output.

### Patterns Established
- **The dogfood is allowed to expand the close.** When the self-review finds real defects, fixing
  them in-milestone (then re-verifying) is the right call — it's the whole point of dogfooding a
  review tool, not a scope violation.
- **Review the fix, not just the original.** A surgical fix that bypasses the per-phase gate gets
  its own focused review before tagging — the gate caught a silent-drop regression a "tiny diff"
  intuition would have shipped.
- **Map only genuine cross-agent twins in CATEGORY_DOMAIN.** A coarse shared domain merges (and
  absorbs) unrelated co-located findings; only categories that are true twins of another agent's
  category should share a domain. Locked with a regression test.
- **DOGFOOD_HEAD names the last runtime-touching commit, re-confirmed.** When post-dogfood fixes
  move the runtime source, repoint DOGFOOD_HEAD and re-run the thread checks there — never let the
  tag claim efficacy-proven over un-dogfooded code.

### Key Lessons
- A review tool pointed at itself is the strongest efficacy test there is — but only if you actually
  fix what it finds and then re-review the fix.
- Source-parity gates between "what was dogfooded" and "what gets tagged" are worth the friction:
  they force the provenance to stay honest when the tree moves under you.
- Tightening is safer than broadening for cross-confirm: prefer the conservative twin-only mapping
  and let a co-located finding stand alone rather than risk a silent absorption.

### Cost Observations
- Model mix: opus on the close-review (bugs + architecture agents), integration checker, and the
  orchestration; the dogfood ran the deep `--all` roster (bugs/architecture top-tier, impact +
  test-sufficiency opus, the rest sonnet). Codex fail-closed on the whole-repo `--all` range (no
  adversarial pass this milestone).
- Sessions: 2 (Phases 19-21 in a prior session; Phase 22 close resumed post-relaunch, spanning a
  context compaction).
- Notable: a high review-to-build ratio at the close — the build was small (a denylist, guards, one
  agent, a version bump) but the dogfood-found fixes + the review-of-the-fix + the tag source-parity
  reconciliation carried the token weight.

## Milestone: v2.9 — Prove it

**Shipped:** 2026-07-08
**Phases:** 3 | **Plans:** 6

### What Was Built
33-02 codex wiring made live (LEGIBLE-01/02/03) + all deferred v2.8 smoke proofs (PROOF-01/02); the committed pre-registered B3 ground-truth kit + 18 owner runs → first measured numbers (catch 8/9, FP 6/9, D-11 verdict); the v2.9.0 close with atomic hash-verified publish.

### What Worked
Pre-registration made the numbers provable (key-blob digest + manifest ordering survived every audit re-derivation). Findings-scoped adversarial rewrites converged where full-plan ones historically ballooned. The atomic-push + exact-hash publish gate executed clean on the fresh path, zero STOPs.

### What Was Inefficient
The phase-37 adversarial loop ran 10 passes / 9 rewrites — most post-pass-4 findings were codex red-teaming the resume scaffolding the rewrites themselves added (bookkeeping corners, rc-masking family). Cap-bump pauses worked as designed but the tail cost real wall-time. Phase 35's wrapper session skipped the verifier — caught only at milestone audit (retroactive verification closed it).

### Patterns Established
Classify-then-capture for any state-dependent persistence; rc-preserving capture-then-test for every command-substituted helper; per-commit (not net-diff) leak checks over release ranges; no-checkout local ref push (`git push . branch:main`) for dirty-worktree fast-forwards.

### Key Lessons
The scorer's confidence-driven banding produced live FPs during this milestone's own close review (impact affirmations banded critical/warning) — the exact B-SEV/H-CORE behavior the B3 numbers quantified. Next milestone's scoping input is already measured.

### Cost Observations
- Model mix: opus-heavy (planner/executor/verifier + deep-review top tier), sonnet checkers, haiku triage
- Sessions: 4 across the milestone (checkpoint-resumed cleanly at every /clear boundary)
- Notable: codex adversarial passes ~5-8 min each; 10-pass gate ≈ half the phase-37 wall time

## Milestone: v2.10 — Opus 5 rebuild + quiet down

**Shipped:** 2026-10-01 (plugin 2.10.0, tag `v2.10`)
**Phases:** 6 (38, 40-44; 39 dissolved) | **Plans:** 44

### What Was Built
- B3 set grown to 12 sealed organic diffs; pass bar pre-registered; Claude-5 baseline (catch 15/15 · FP 19/21)
- Prose diet into phase files + tested scripts; trusted-plugin-root helper resolution; fix-agent path validation
- Scorer Wave 1 (B-SEV / B-REWEIGHT / H-LANE) via offline replay; agent Wave 2 safe-change recognition
- Honest measurement: untuned MISS 6/18 · 13/15 → one retune → combined PASS 3/18 · 15/15 (tuned on same set)
- 2.10.0 release with Claude-5 README docs and disclosed known issues

### What Worked
- Pre-registration + sealed keys kept the result honest; the README leads with the untuned MISS
- Gates-before-publish (owner chose to run test/security/deep-review before the push in Phase 44)
- Shadow review (H3 sample 2) caught 5 README honesty defects the deep review and Codex missed — a disjoint catch
- Codex re-reviews of the follow-up fixes caught misleading backup advice before it shipped

### What Was Inefficient
- Release plan publish logic needed two adversarial/checker rounds (SHA binding, tag-subject line, transcript-sidecar grep)
- README honesty fixes took three follow-up commits (provenance → backup advice → working-tree-intact advice)
- Orchestrator flow publishes inside EXECUTE while gates run after it — needed a manual reorder

### Patterns Established
- Publish bound to recorded, gate-passed SHAs with explicit refspecs; owner pre-push checkpoint shows exact SHAs + exposure
- Assistant-driven measurement runs via tmux (disclosed as such)

### Key Lessons
- For release phases, run quality gates BEFORE the publish step (feed back to julian-orchestrator)
- README claims about provenance/setup must be checked against RESULTS by a second reviewer — the primary review checked numbers, not framing
- Start each milestone on its own branch

### Cost Observations
- Model mix: Opus 5.5 orchestrator; Fable planner; Opus executors/reviewers; Sonnet checkers; Codex gpt-6-astra adversarial
- Notable: per-README-edit re-review cycles (5 agents + Codex each) were the largest Phase 44 cost

## Milestone: v2.11 — Quiet loop

**Shipped:** 2026-10-08 (plugin 2.11.0, tag `v2.11`; patch 2.11.1, tag `v2.11.1`)
**Phases:** 6 (45-50; 50 = audit gap closure) | **Plans:** 41

### What Was Built
- Lane gating on evidence (test-sufficiency skipped without coverage, with the reason on the Phase 1d line)
- Carry-forward integrity: single writer per field family, no expiry, evidence-bound owner decisions
- Pause batching: one card per fix-loop pass, one at finalize, pending findings folded in
- Fix-agent verify-before-commit + hunk-isolated commits; read-only git for detection agents (guard + snapshot)
- B3 ×3 measurement (MISS 5/18 · 15/15, shipped as measured) and 2.11.0; 2.11.1 fixes Close out / `--finalize`

### What Worked
- The milestone audit's cross-phase integration check caught a shipped, undisclosed defect that every per-phase verification had missed, because the broken file was in no phase's `files_modified`
- Gates-first release flow (gate stop → orchestrator gates → re-entry → owner go-ahead → atomic push) ran cleanly twice; v2.11 tag immutability was asserted before and after the 2.11.1 push
- Executable fence tests with mutants (test_scope_args.py) instead of wording locks

### What Was Inefficient
- A carried defect ("D2") was dropped because Phase 48 reused the same label for something unrelated; carry items need unique IDs, not per-phase letters
- Phase 46 adversarial review: 4 codex passes each found new criticals in the obligation layer; Phase 48: 4 rewrites past the cap
- The git guard over-blocked read-only `cd`/`grep`/`sed -n` from every review agent (9 notices on the phase-50 review)
- A post-measurement review fix (11c8afc) forced a waiver; release-review findings after measurement are a recurring pattern

### Patterns Established
- Release waiver line generated from `git rev-list` and parity-checked against README and tag bodies
- Patch release inside the same milestone, with a new tag, never moving the milestone tag
- Subagent executors refuse relayed approval for irreversible pushes; the orchestrator session runs the publish step on the owner's direct approval

### Key Lessons
- Run the milestone integration audit BEFORE the release phase publishes, not after: here it found a defect that had already shipped
- Track carried items by requirement or backlog ID, never by a reusable letter label
- Prose state machines need one owner per predicate (the finalize trigger is defined in three places)

### Cost Observations
- Model mix: Opus 5.5 orchestrator; Opus planners and executors (the Fable planner stalled in P47); Sonnet checkers and verifiers; Codex gpt-6-astra adversarial
- Notable: the B3 ×3 window (36 runs, assistant-driven via tmux) and the Phase-46/48 adversarial loops dominated cost

## Milestone: v2.12 — Quiet without hiding

**Shipped:** 2026-10-17 (2.12.0, UNMET — measurement incomplete; owner waiver)
**Phases:** 51–54 executed, 55 measurement deferred | **Plans:** 52 of 53 planned + follow-ups 54-16/54-17

### What Was Built
- Sealed six-case holdout with role isolation (unused for measurement so far)
- Fix-agent hardening and a sandboxed accepted-fix harness
- Three-outcome reachability + never-filtered Needs-verification group
- No-overwrite archives, format-53 state migration, independent re-check before a confirmed fix closes
- Freeze/identity tooling and containment proofs for measurement

### What Worked
- Mutation-tested locks and replay/diff checks caught regressions deterministically and cheaply
- One owner-approved, scoped deep review of the post-review delta (~$10–12) found real items; local tests confirmed and fixed them

### What Was Inefficient
- Candidate/manifest churn: five restarts on 10-17 cost $79–105 in proof runs alone, mostly from environment drift (owner settings, a desktop app rewriting the Codex config) and late tooling bugs
- Release measurement was planned as one long, expensive campaign with no spending cap; credits ran out before it could run
- Measurement machinery (freeze kit, holdout launcher, containment proofs) grew larger than the product changes it was meant to measure

### Patterns Established
- Costed decisions: any paid run needs a bounded, owner-approved proposal with a cap; stop between runs, never mid-run
- Reuse equivalent checks on unchanged code; review only deltas and their caller interactions
- Separate "outcome" from "shipping": UNMET can ship under an explicit waiver, disclosed in README and tag

### Key Lessons
- Bind measurement runs to an environment the owner's apps can't touch, or the identity check will keep stopping them
- Size the measurement campaign and its budget before building its machinery
- Wording fixes document a limitation; they don't remove it — track the behavior separately

### Cost Observations
- Live review run ≈ $7–10 (Fable top tier); containment proof ≈ $6–8; coordinator sessions $5–60/day
- Notable: the planned remaining campaign was ≈ $950–1,500 — larger than the budget available

---

## Milestone: v2.13 — Reliable fix closure and recovery

**Shipped:** 2026-10-28 (2.13.0; not B3-measured)
**Phases:** 56–58 | **Plans:** 52 (6 + 23 + 23)

### What Was Built
- Independent re-check closes a fixed finding on a later run with no dummy edit or repeated confirmation; the six-row iPlayarr case closes with no dismissal
- Decisions bound to evidence: survive line shifts, regrouping and unrelated edits; reopen on a nearby edit, corroborated severity rise or newcomer concern; deferred findings stay open below threshold
- "Fix all" names what it skips; per-reason "Next run:" / "You can:" recovery steps; plain-English card answers translated through the same strict parser and acted on

### What Worked
- Reproduce-first: every change behind a failing fixture; non-reproducing paths (57 N1–N6, 58 bug C) recorded and dropped instead of becoming invented work
- Post-execution code review (turned on 2026-10-25) caught real false-closure and wrong-keep bugs that plan-checking and passing plan tests missed — in every phase
- One branch and one PR per phase kept merges small and clean
- Owner hard stops (D-19, D-21 rollback) ended loops that weren't converging

### What Was Inefficient
- Phase 57 took four structural gap rounds (23 plans for 3 requirements): each "root fix" moved the pooling gap to the next unpooled producer path
- Phase 58 needed two review rounds and a rollback of a looser title matcher that misdirected a dismissal
- Verifier reports went stale against close-out doc edits (ROADMAP Phase 58 header, REQUIREMENTS wording) and had to be re-checked at audit

### Patterns Established
- Hard stop after N structural rounds: carry remaining reproduced defects as numbered backlog items with their repros as acceptance fixtures
- Fail-safe preference for ambiguity: when an answer or match is unclear, ask one narrow follow-up rather than guess
- Printed-path rule for temp files across Bash calls (shell variables don't survive)

### Key Lessons
- When the same defect class keeps reappearing in new code paths, fix it at the single consumer (carry_state's per-hash read), not at each producer
- Keep code review on for anything touching closure or decision logic
- Requirement counts understate effort when the requirement is an invariant over many code paths (DECN-03)

### Cost Observations
- No paid measurement runs; all evidence local (pytest, mutants, replay)
- Notable: review-driven gap rounds dominated the milestone's session time

---

## Milestone: v2.14 — Decision reliability

**Completed:** 2026-10-30 (2.14.0 signed off on 47978aa; release in progress; not B3-measured)
**Phases:** 59–61 | **Plans:** 27 (6 + 16 + 5)

### What Was Built
- Stale decisions are re-asked when their evidence changes. CR-01, CR-02 and CR-04 were each reproduced and fixed, and evidence is now pooled by obligation/hash, so row order, lead and grouping no longer change the outcome.
- Deferred members dropped by `min_confidence` stay open. The `--all` deferral drop did not reproduce, so it was recorded and dropped.
- Nearby/in-diff ranges come only from changed lines of a real `git diff` on every route.
- Finalize reuses printed paths, writes nothing on failure, and revalidates freshness before a retry.
- The release gate ran G1–G9 plus a bounded live smoke. The smoke found C1, which went into the README through Decision 1 = B.

### What Worked
- Both owner rules held. The one-cycle stop (STALE-06) closed Phase 59 in one cycle and parked WR-01/WR-02. No growth per round meant each of Phase 60's three gap rounds was tied to a reproduced FINL-02 failure.
- Putting real-git-diff fixtures through the real scorer proved the Phase 60 → 59 wiring on every route except PR.
- The live smoke found a real user-visible defect (C1) that all offline gates missed.
- The README-only re-candidate (plugins/ byte-identical) let C1 be disclosed without re-running the live smoke.

### What Was Inefficient
- Phase 60 needed three gap rounds (16 plans for 5 requirements). Each review round found a new Finalize failure path (stale blob recount, the head_sha wedge on `--finalize`).
- The first sign-off described option A as "README silent on C1" when the README actually contradicted it. The verifier caught this and forced a re-sign.
- The traceability table went stale (FINL-02 still said "awaiting re-verification") and was corrected only at the audit.

### Patterns Established
- Tag origin/main after a tree-identity check against the gated candidate, never the branch tip. Squash merges orphan branch commits.
- A disclosure-only change re-gates as a new candidate, with live evidence carried over only when the shipped plugin is byte-identical.
- The audit records structurally narrow gates (replay is single-pass) so nobody assumes they cover more than they do.

### Key Lessons
- Offline suites prove the logic. Only a live run on uncommitted code exposed C1, so keep a bounded live smoke in every release gate that touches decision flow.
- Sign-off pages must quote what the README actually says, not summarise it.
- Finalize keeps producing failure paths at its shell boundaries, which supports Lean orchestration's Finalize-first extraction.

### Cost Observations
- One owner-approved bounded live smoke. Otherwise all evidence was local (pytest 3821, mutants, replay of 170 runs).
- Notable: as in v2.13, review-driven gap rounds dominated session time (Phase 60).

---

## Milestone: v2.15 — Lean orchestration

**Completed:** 2026-11-16 (2.15.0 shipped: PR #12 squash `d5acc19`, tag `v2.15` on origin/main, GitHub release v2.15 (Latest); not B3-measured)
**Phases:** 62–65 | **Plans:** 29 (11 + 11 + 0 recorded skip + 7)

### What Was Built
- A pinned 2.14.1 baseline (suite, 170-run replay, five Finalize situations, byte and step counts) with the improvement criterion written before any extraction, and an offline-suite CI workflow on every push and PR to `main`.
- Cost visibility judged from existing records: NO-GO, so every savings claim is labelled bytes and counted steps.
- Close out's fingerprint, counting and decision commands now run through one tested stdlib helper (extraction alone: 92 → 83 steps, 136,114 → 129,451 bytes; at release 85 steps, 131,381 bytes).
- One general check for shell values read across Bash calls; nine reproduced places fixed.
- A release gate (G1–G11 + bounded live smoke) that passed on the first candidate after the one WR-02 fix round.

### What Worked
- Writing the improvement criterion and baseline before touching code made the pass/fail call mechanical (D-16: judged on the extraction alone).
- The permanent side-by-side test of the literal 2.14.1 Finalize step beside the helper (833 scenarios) ended the one-difference-per-round loop at round 5.
- The recorded-skip option for Phase 64 kept the milestone bounded without inventing work.
- CI on every push caught nothing new but removed the manual "did the suite run" question from every merge.

### What Was Inefficient
- Phase 63 verification found one gate-decision difference from 2.14.1 per round for four rounds before the side-by-side test existed — the one-sided parity tests had a decorative-guard blind spot.
- Phase 62's own baseline checks passed on inputs they should reject (999.34); Phase 65 had to bypass them with direct recounts.
- Two of the release's safety stops added +1,705 to +1,966 bytes to each review path, so the milestone's size win is on Close out only.

### Patterns Established
- For any "same as version X" claim, build a two-sided differential test against the literal old procedure first.
- Cost/usage claims need an independent run total; without one, report labelled byte/step counts and say so.
- A conditional phase can close as a recorded skip with the deferred families named.

### Key Lessons
- Extraction parity is cheapest to prove when the old procedure stays runnable beside the new one.
- The "no growth per round" rule held across four verification rounds and one fix round; everything else went to 999.34–999.39.
- A pre-release regression (WR-02) was caught by reproducing carried review items on the candidate before building it.

### Cost Observations
- One owner-approved bounded live smoke (3 sessions, est. $20–30). All other evidence was local or CI (suite 4126/4599, replay 170 runs, 833-scenario side-by-side).
- Notable: Phase 63's verification rounds dominated session time, as gap rounds did in v2.13 and v2.14.

---

## Milestone: v2.16 — Publication readiness

**Shipped:** 2026-12-09 (2.16.0, candidate `36a937fd`)
**Phases:** 6 (66–71) | **Plans:** 58

### What Was Built
- Close out freshness, trusted incremental scope, unambiguous phase and scope binding, safe helper invocation, submission packaging (Phases 66–70).
- A release gate with per-repair reproduction against 2.15.0, the exact-candidate offline suite and replay, and a bounded live batch (50/50 required checks).

### What Worked
- Independent reviews of every fix diff: each of rounds 1–3 and 6–9 found real problems the writing session had missed, including a regression introduced by a fix (round 9).
- The phase verifier caught an evidence record that overclaimed ("every fix reproduced on 2.15.0") before the owner was asked.
- Mutation-testing the gates themselves: the step-1a recount silently skipped three required rows until a mutant showed it.

### What Was Inefficient
- Fix rounds reviewed inline by the writing session (6–8) had to be reviewed again at the close, which produced two more candidates late.
- Fixing a count the scorer cannot attribute (Codex members carried vs fresh) by inference in a helper chased edge cases round after round; the owner stopped it (REV-10). The structural fix belongs in score.py.
- Running a reviewer in parallel with the full suite caused a false G1 failure (temporary mutant file in `scripts/`).

### Patterns Established
- Every fix diff gets its own independent code and security review before it becomes the candidate — no inline self-review.
- Gate scripts are mutation-tested like product code.
- Records say exactly where a reproduction ran (2.15.0 code, 2.15.0 text, or an earlier candidate).

### Key Lessons
- When a helper has to infer something the producer could record, stop after one round and move the fix to the producer.
- Run the full suite alone; reviewers that write temporary files into the tree must not overlap it.

## Cross-Milestone Trends

| Milestone | Phases | Plans | Shipped | Efficacy |
|-----------|--------|-------|---------|----------|
| v2.1 FastAPI review agent | 3 (1-3) | 3 | 2026-06-18 | EFF-02 PASS (N=3, 3/3 criticals) |
| v2.2 Codex adversarial reviewer | 3 (4-6) | 6 | 2026-06-21 | EFF-01/EFF-02 PASS (2 cross-confirms, de-auth degraded) |
| v2.5 Sharper, more legible reviews | 4 (19-22) | 8 | 2026-06-28 | CLOSE-01 PASS (`--all` self-dogfood, owner sign-off, 2 self-defects caught + fixed) |
| v2.13 Reliable fix closure and recovery | 3 (56-58) | 52 | 2026-10-28 | Not measured (regression fixtures + replay 0 regressed; known limits 999.23–999.26) |
| v2.14 Decision reliability | 3 (59-61) | 27 | 2026-10-30 | Not measured (suite 3821/0, replay 170 runs 0 differing, live smoke PASS with C1 disclosed; known limits 999.23 residuals, 999.26–999.28) |
| v2.15 Lean orchestration | 4 (62-65) | 29 | 2026-11-16 | Not measured (suite 4126/0, replay vs 2.14.1 170 runs 0 differing, live smoke PASS; Close out 92 → 85 steps; known limits 999.34–999.39) |

**Recurring pattern:** every milestone closes with an efficacy test + owner sign-off as the human
bar — the right verification shape for a prompt-only review plugin where coverage, not unit tests, is
the contract. From v2.3 on, that efficacy test is the tool dogfooding itself on its own codebase;
v2.5 is the first where the dogfood found real self-defects that were fixed before sign-off rather
than deferred.

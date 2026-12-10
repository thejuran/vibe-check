# Phase 71: Release gate — publication readiness - Context

**Gathered:** 2026-12-01
**Status:** Ready for planning

<domain>
## Phase Boundary

2.16.0 ships through the existing close-and-publish workflow with reproduction and regression evidence for every repair from Phases 66–70, offline and live evidence recorded in separate sections, and a record that Claude developer-portal submission was not performed (GATE-07, GATE-08, GATE-09). This phase also closes the small portal-prep leftovers the owner pulled in (D-12..D-16). No portal submission, no reviewer/scorer change, no new capability.

</domain>

<decisions>
## Implementation Decisions

### Live checks (GATE-08)
- **D-01:** The owner APPROVED running the whole queued live batch in this phase (2026-12-01). All checks draw from one usage pool, so there is no free/paid split. This message is the owner-approved bounded proposal GATE-08 requires.
- **D-02:** Bound: run each queued check **once**, minimal runs. One review run may cover several checks where it legitimately can. **Stop and ask** before any re-run, a retry after a failure, or any check not on the queued list. Record what each run used (count and kind of runs, plus usage where it can be read).
- **D-03:** **Every queued non-portal check is REQUIRED** for the publication-readiness claim. The queued list, which the planner must compile exactly from the sources below, is:
  - 66: live shape-1 journey; live Close out refusal (66-VERIFICATION.md Deferred Items)
  - 67: 3 checks (67-HUMAN-UAT.md)
  - 68: 8 checks, including SA-01 digits-only args in a GSD project (999.50) and WR-01 fix-loop re-entries (68-HUMAN-UAT.md)
  - 69: SA-01, the 06-config fence never prints CONFIG_JSON (69-HUMAN-UAT.md, ROADMAP 999.51)
  - 70: the non-portal Pending rows of 70-CANDIDATE-CHECKS.md: marketplace install of the exact candidate plus relaunch; live `/review` and `/deep-review` Codex lines and the `--all` estimate; in-session hook blocking cases plus a normal session still working; `python3` off PATH observation; a real Codex launch after sign-in
- **D-04:** Portal checks (portal Validate including its hook-path check, name availability, safety scan and policy review) go on a **separate "needs portal authorization" list** that does NOT block the claim. The claim is worded as **"ready to submit; portal checks not yet run"**, never as portal-validated.
- **D-05:** Claude drives the live sessions through **tmux** (the Phase 41–43 pattern) and captures the output as evidence. The owner steps in only for what Claude cannot do, such as the Codex sign-in. Park the clone's auto-memory before measurement-style sessions (see memory note phase40-batch1-validation-findings).
- **D-06:** If a live check fails: **stop, show the owner what it printed**, state whether it falls under one of the four fix-worthy classes (reproduced gate failure, data loss, silent finding loss, broken required workflow), and recommend fix-now or known-limit. **The owner rules before anything changes.** A failed required check blocks the claim until it is fixed.

### Release gating (GATE-07, GATE-09)
- **D-07:** **Hold the release** until every required check has passed. 2.16.0 is not tagged or released while any required check is pending or failed. Consequence: recording a required-check failure as a known limit holds the release indefinitely, so the only ways forward are a fix in this phase or an explicit owner reclassification of that check as not required.
- **D-08:** Order: build the candidate (including D-12..D-16 changes), then run offline gates and replay on the exact candidate commit, then install the exact candidate and run the live batch, then record the results, and only then tag and release. Live checks run **before** tagging. If any code changes after a live check (a fix under D-06), the offline gates and the affected live checks re-run on the new candidate. Each re-run counts as a re-run under D-02, so ask first.
- **D-09:** Publishing otherwise follows the standing directive and the existing workflow: release PR, tree-identity check, tag on `origin/main`, `gh release create`, plugin update and relaunch. This holds once D-07 allows it. The internal release record states that Claude developer-portal submission was **not performed** and needs separate owner authorization (GATE-09).
- **D-10:** GATE-07 evidence: one reproduction per implemented repair that fails on 2.15.0 and a regression that passes on the candidate. Unchanged-code controls pass on both. Investigation-only leads close with documented non-reproduction, with no artificial failure. The full applicable offline suite and the replay against 2.15.0 run on the exact candidate commit. Every difference maps to an intended repair, and any unexplained difference blocks. Reuse the per-phase REPLAY.md and VERIFICATION evidence where the code is unchanged. The new D-12..D-16 changes need their own repro and regression.
- **D-11:** Release-time dependency review per the global rule: Dependabot is disabled for vibe-check (alerts API 403). State that, plus the stdlib-only runtime, in the release decision. Change no setting.

### Portal-prep leftovers (owner pulled all four into this phase)
- **D-12:** Fix the README hook text that says **"four tested cases"** (root README line ~55, and the matching text in the plugin README or shared setup section) so it truthfully lists every tested case after the hook decision in D-15. Update its wording-lock tests.
- **D-13:** Declare **`network.hosts`** in `plugin.json` accurately for what the plugin's hooks and commands reach, which clears the validator's "Hosts not declared" advice. Claude decides exactly what to declare, from evidence. Codex reaches OpenAI through the separate Codex plugin, and the declaration must not overclaim or underclaim.
- **D-14:** Add a listing **icon: a simple single-colour checkmark mark** that reads well at small sizes, made to the portal's documented size and format rules. **Show it to the owner before committing.** The portal uses the icon file only once, at the first save, so this is the listing icon.
- **D-15:** Revisit the **hook `sh -c` form** (70-04 FALLBACK / D-14 conflict). **Portal compliance wins**: if research again finds no compliant form that blocks every failure case, switch to the compliant two-entry form (C5 from 70-04, or a better compliant form if research finds one). The cases it cannot block (from 70-04: all scripts 0 bytes, all scripts are directories) become documented user-facing limits in both READMEs and the release notes. This reverses Phase 70 D-14a. This hook change needs a 2.15.0/candidate repro and regression under D-10, and the in-session hook checks (D-03) run on the new form.

### Release notes wording
- **D-16:** Known limits: list in plain language **every limit a user could actually hit**, for example `python3` off PATH means the hook can't run, the D-15 hook cases, and any user-visible carried items. Internal code-review leftovers (999.46–999.51 internals) stay in the backlog and out of the notes.
- **D-17:** The release notes **do not mention** the Claude plugin directory or portal. The "not submitted" statement lives only in the internal release record (D-09).
- **D-18:** The verification line in the notes is a **single short line**, such as "Each fix was reproduced on 2.15.0 and verified on 2.16.0 by offline tests and in a real Claude Code session". It must be true when written: no live claim unless the live batch passed. Details stay in the release record.

### Owner rulings at plan-phase (2026-12-01, after research)
- **D-19:** Hook form (D-15): use the compliant two-entry form (C5) **plus `"onFailure": "block"`** on both entries. The owner accepts the consequence: with `python3` missing, Claude Code blocks every matched tool call in every session until Python is installed or the plugin is disabled. This replaces the D-14c "python3 missing → allowed" limit. The README shared setup section states the minimum Claude Code version for this behaviour (2.1.295+; `network` needs 2.1.328+). `gitguard_entry.py check` keeps printing the reinstall line when the script is missing, empty, not a regular file, or not absolute. Remaining unblocked case (all scripts 0 bytes) and the python3-blocks-everything behaviour go in both READMEs and the release notes (D-16).
- **D-20:** SA-02 reversal accepted: under any compliant exec form the relative/unexpanded-root case returns to 2.15.0 behaviour. Pin it two-sided as an intended difference in the hook differential tests and record it in the internal release record. It is **not** listed in the user-facing release notes (not normally reachable).
- **D-21:** All five Phase 69 carried live checks are REQUIRED (adds to D-03): (1) hook block message with the script missing, (2) config notice shown to the user, (3) the model runs the new guard commands and the scorer stop as written, (4) the model obeys the 69-05 silent-fence sentences, (5) hook with the script present in a live session (WR-03, 999.51). Fold them into the existing hook session and review runs; aim for zero extra runs.
- **D-22 (Claude's call, surface at execution):** L68-7 needs a real small PR. Creating a throwaway repo or a new PR is outward-facing, so ask the owner at an execution checkpoint before creating either. The L70-3 "plugin root empty" sub-row cannot be produced live; ask the owner at that checkpoint to mark it offline-only (D-07 says only the owner reclassifies a required check).

### Claude's Discretion
- Exact `network.hosts` contents (D-13)
- Run grouping, meaning which review run covers which checks (D-02)
- Release-record file layout, keeping offline and live in separate sections and the portal list separate
- Mechanics of installing the exact candidate before tagging (marketplace pins `ref: main`, so use a local or branch install that is tree-identical to the candidate)
- Version bump to 2.16.0 (plugin.json is still 2.15.0)

</decisions>

<specifics>
## Specific Ideas

- "It's all coming out of the same usage pool": the owner does not distinguish free from paid live checks. Budget them as one batch and use the minimum number of runs.
- The readiness claim must stay honest: "ready to submit; portal checks not yet run".
- Release notes stay user-facing: limits a user can hit, one verification line, no portal talk.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements and scope
- `.planning/ROADMAP.md` §"Phase 71: Release gate — publication readiness" — goal and 4 success criteria
- `.planning/REQUIREMENTS.md` — GATE-07, GATE-08, GATE-09 (owner-corrected wording)
- `.planning/ROADMAP.md` backlog 999.44, 999.46–999.51 — carried items. User-facing ones feed the D-16 notes.

### Live-check sources (D-03, compile the exact list from these)
- `.planning/phases/66-close-out-freshness/66-VERIFICATION.md` — Deferred Items (2 live checks)
- `.planning/phases/67-trusted-incremental-scope/67-HUMAN-UAT.md` — 3 live checks
- `.planning/phases/68-unambiguous-phase-and-scope-binding/68-HUMAN-UAT.md` — 8 live checks
- `.planning/phases/69-safe-helper-invocation/69-HUMAN-UAT.md` — SA-01 06-config check (the Linux CI item is already done)
- `.planning/phases/70-submission-packaging-and-truthful-claims/70-CANDIDATE-CHECKS.md` — Pending table (split into portal and non-portal), Row 8 hook KNOWN RISK, Row 12 python3 limit

### Offline evidence to reuse or replay (D-10)
- `.planning/phases/6[6-9]-*/6?-REPLAY.md`, `.planning/phases/70-*/70-REPLAY.md` — per-phase replay vs 2.15.0
- `.planning/phases/6[6-9]-*/6?-VERIFICATION.md`, `.planning/phases/70-*/70-VERIFICATION.md`

### Hook decision (D-15)
- `.planning/phases/70-submission-packaging-and-truthful-claims/70-04-HOOK-DECISION.md` — candidate forms incl. C5, measured rows
- `.planning/phases/70-submission-packaging-and-truthful-claims/70-CONTEXT.md` — D-14/D-14a/b/c original rulings
- `plugins/vibe-check/hooks/hooks.json` — current entry

### Release workflow
- Memory notes milestone-close-always-publishes, release-gates-before-publish, one-branch-pr-per-phase, vibe-check-dependabot-disabled — standing release directives
- `/Users/julianamacbook/Documents/Codex/planning/PLANNING-FORMAT.md` — STATE/ROADMAP format rules

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `plugins/vibe-check/scripts/test_readme_setup.py` — README wording locks (PythonMissing, FailClosed, parity). Extend these for D-12/D-15 wording.
- `plugins/vibe-check/scripts/test_hook_invocation_safe.py` — hook case grid on 3.11/3.14. Re-baseline it for the D-15 form.
- `claude plugin validate --profile directory` on a `git archive` export — the Phase 70 Row 1 recipe. Re-run it after D-13/D-14/D-15.
- Full suite command: `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` (~15 min)

### Established Patterns
- `.planning` is gitignored. Tracked planning files commit with `git add -u`/`git add -f`, and `bm-sdk commit` refuses ignored paths.
- Push the phase branch early so Linux CI runs. main requires `offline (3.11)` + `offline (3.14)`.
- Never pin tests to a phase-branch commit, because a squash merge plus branch delete makes it unreachable.
- Plans run sequentially in the main checkout (no worktrees, because worktree executors cannot see the gitignored `.planning` files).

### Integration Points
- `plugins/vibe-check/.claude-plugin/plugin.json` — version bump, `network.hosts`, icon field
- `README.md` + `plugins/vibe-check/README.md` — shared setup section (parity-locked), hook text, limits

</code_context>

<deferred>
## Deferred Ideas

- Portal submission, portal Validate, name availability, safety scan and policy review: need separate owner authorization (GATE-09 / D-04)
- Internal code-review leftovers 999.46–999.51: stay in the backlog
- Reviewer efficiency milestone: conditional, its own gate

</deferred>

---

*Phase: 71-release-gate-publication-readiness*
*Context gathered: 2026-12-01*

# Phase 68: Unambiguous phase and scope binding - Context

**Gathered:** 2026-11-29
**Status:** Ready for planning

<domain>
## Phase Boundary

An ambiguous phase name or a colliding scope key cannot cause a review or Close out to target the wrong phase or the wrong saved state (BIND-01, BIND-02, BIND-03; backlog 999.39 SA-01/WR-01, 999.45, 999.48).

In scope: the GSD phase lookup (duplicate exact/prefix matches, container names), the `05-state.md` state-isolation wording, target identity for saved progress across default / PR / range / branch / narrowed `--all`, and the typed range-text allowlist (999.48). Out of scope: a general state-format migration, renaming existing state files, the 999.49 carried items, Phase 69 helper-invocation safety.

</domain>

<decisions>
## Implementation Decisions

### Same-named phases (BIND-01)
- **D-01:** When two or more phase folders share the exact same name (e.g. `.planning/milestones/v1-phases/01-setup` and `.planning/phases/01-setup`), the review stops **before reading any candidate's contents or loading saved review progress**, lists every matching path, and suggests: (a) use a range review `/review <start>..HEAD`, or (b) rename one folder so the phase name is unique, then retry. No qualified-id syntax (`v1-phases/01-setup`) is added; the phase-id guard (`^[A-Za-z0-9._-]+$`, no `/`) is unchanged; no new state key.
- **D-02:** When a short id matches several folders by prefix (e.g. `01` → `01-setup` in an archive and `01-auth` in active phases), list every match with its location (active `.planning/phases/` or which milestone archive), then say: "Retry with the full folder name, for example 01-setup or 01-auth." If the full names are also identical, D-01 applies.
- **D-03:** Container names (`phases`, `milestones`, any `*-phases` folder such as `v1-phases`) are refused as phase ids even when they match exactly one directory, before any state is read (locked by success criterion 1, not re-asked).

### Target identity for saved progress (BIND-03)
- **D-04:** A saved-progress file has an **owner target** = review kind + its identifying value: default review → the exact branch name; PR review → the PR number; range review → the range text exactly as typed; GSD phase → the resolved phase folder name; narrowed `--all` → the narrow path (or whole tree). Review kind is part of identity: a default review, PR #13 and a range review are distinct targets even on the same branch.
- **D-05:** The exact branch name is stored and compared (not the sanitized filename), so `feat/a` and `feat-a` are distinct targets even though they share a sanitized state filename. No filename/key change; no state-format migration.
- **D-06:** Range identity is the typed text: `main..feat` typed again resumes the saved progress even when either branch moved. Different endpoints, or `..` versus `...`, are different targets. Target identity is separate from code freshness: a resumed range review still reviews the updated code (Phase 67 D-12: PR/range are never narrowed by saved state) and must not reuse stale findings or checks.
- **D-07:** On `/review` when the saved progress belongs to a different target: **archive** it (preserved, not deleted), announce it plainly (e.g. "Saved progress for PR #12 was archived. Starting PR #13 at pass 1."), and start the new target at pass 1. No user action required.
- **D-08:** On Close out (`--finalize`) when the saved progress belongs to a different target: refuse, write no report, leave saved progress untouched, and name the owner with both next steps, e.g. "Saved progress belongs to PR #12, not PR #13. Run /review 12 --finalize to close out PR #12, or /review 13 to archive that progress and start PR #13." (Consistent with Phase 66 D-03 refusal conventions; D-16 no refusal loops — the named commands must clear it, proven by a committed test.)
- **D-09:** Pre-release saved progress (no recorded target): resume **only when the saved data proves the complete target identity**. A recorded diff range alone does not prove a PR number or distinguish a PR review from a range review; a phase name must resolve uniquely under D-01..D-03. If identity is missing, ambiguous or mismatched: on `/review`, archive with a notice and start at pass 1 (D-07); on Close out, refuse and leave state untouched (D-08). Never guess.

### Range text allowlist (999.48)
- **D-10:** One check at the point Phase 0 first reads the range, before any command runs, covering both existing uses (`00-scope.md` range mode and the `40-render.md` `scope_trust.py range-line --range` call). Require two non-empty endpoints separated by exactly `..` or `...`. Allowed characters: ASCII letters, digits, `.`, `_`, `/`, `-`, `~`, `^`. Reject either endpoint starting with `-`. Reflog forms (`HEAD@{1}`, `@{upstream}`) are refused.
- **D-11:** The refusal shows examples (`main..feat`, `origin/main...HEAD`, `main~3..main`, `HEAD^..HEAD`) and explains that reflog forms need a commit ID instead.
- **D-12:** Validated endpoints are passed as quoted/structured arguments, never through shell evaluation. Reproduce first with a fixture on 2.15.0 code (999.48 repair shape).

### Carried forward (locked, not re-asked)
- Each repair starts with a reproduction that fails on 2.15.0 code; unique phases still resolve in both layouts (flat and milestone-nested), with fixtures for each (SC 2).
- WR-01: reword `05-state.md:16` ("two GSD phases never share one state file") to claim only what the checks enforce (SC 2).
- Narrowed `--all` (narrow-A vs narrow-B vs whole tree) gets a recorded outcome through resume and Close out. Scout finding: the `05-state-all.md` statepath fence consumes `${NARROW:-}` without binding it in that call, so a fresh shell likely hashes every narrowed run to the whole-tree key; if reproduced, repair it (bind the printed literal) rather than refuse.
- Smallest safe refusal over redesign; unreproduced shapes dropped with a committed proof (Phase 66 D-08/D-10). Every refusal clearable (Phase 66 D-16). No general state-format migration; existing state and archives preserved (BIND-03).
- One branch/PR for this phase: `feat/v2.16-phase-68` (this discussion rides with it).

### Claude's Discretion
- Where the target identity is recorded (new key in the state file vs a field derivable from existing pass entries), provided it respects `state_shape.py` / `future-schema.json` and needs no migration of existing files.
- How "archive" is implemented (reuse the existing archive path in `review_archive.py` / migration archive where possible) and the exact notice/refusal wording within D-07/D-08/D-11.
- PR identity normalization (`13` vs a `/pull/13` URL count as the same PR).
- Exact container-name rule for D-03 (e.g. `phases`, `milestones`, `*-phases`) and where the duplicate/container checks live (the lookup fence vs a tested helper).
- Fixture design for each BIND-03 shape through resume and Close out, and which shapes end as "existing protection proven" vs "repaired" vs "refused".

</decisions>

<specifics>
## Specific Ideas

- The owner wants one consistent rule for every "different target" case: review archives + announces + starts fresh; Close out refuses + names the owner + gives both commands.
- "Never guess": ambiguity anywhere (phase lookup, legacy identity) resolves to a refusal or an archive-and-fresh-start, never to picking one.
- Range refusal message must teach the allowed forms with examples.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements and backlog
- `.planning/ROADMAP.md` §Phase 68 — goal and 3 success criteria
- `.planning/ROADMAP.md` §999.39, §999.45, §999.48 — source carries, reassessment notes, repair shapes
- `.planning/REQUIREMENTS.md` — BIND-01, BIND-02, BIND-03

### Prior phase decisions
- `.planning/phases/66-close-out-freshness/66-CONTEXT.md` — Close out refusal conventions (D-01..D-03, D-08, D-10, D-16)
- `.planning/phases/67-trusted-incremental-scope/67-CONTEXT.md` — D-12 PR/range never narrowed; range line; scope_trust record keyed by state key
- `.planning/phases/67-trusted-incremental-scope/67-REVIEW.md` — SA-01 (range text reaches shell)

### Code
- `plugins/vibe-check/phases/review/00-scope.md` — mode detection, PR/range handling, GSD lookup fence (~lines 77–127)
- `plugins/vibe-check/phases/review/00-scope-all.md` — `$NARROW` parse and guard
- `plugins/vibe-check/phases/review/05-state.md` — state-file binding for GSD and default/PR/range; line 16 wording (WR-01)
- `plugins/vibe-check/phases/review/05-state-all.md` — `--all` state key fence (`${NARROW:-}` binding)
- `plugins/vibe-check/phases/review/40-render.md` — `scope_trust.py range-line --range` use
- `plugins/vibe-check/scripts/statepath.py` — the one state-path rule
- `plugins/vibe-check/scripts/state_shape.py`, `future-schema.json` — constraints on new state keys

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `scripts/statepath.py` (`resolve`, `resolve_current`, `_resolve_flat`, `_resolve_all`): the single state-path rule; default/PR/range share one `<repo>-<branch-slug>` derivation.
- `scripts/guard.py`: tested containment guard already used after phase resolution.
- `scripts/scope_trust.py`: Phase 67 per-state-key private record and `range-line` — the range allowlist must cover its `--range` input.
- `scripts/review_archive.py` / existing migration archive: candidates for D-07 archiving.
- `scripts/test_pasted_name_guard.py`, `test_scope_args.py`: existing test patterns for lookup/scope fences.

### Established Patterns
- Fences print literals (`PHASE_DIR=`, `STATE_FILE=`) that later Bash calls must substitute — shell variables don't survive across calls (the root of the suspected `${NARROW:-}` bug).
- Refusals are "Review halted — …; nothing was scored." on stderr + exit 1, before state is touched.
- PR/range/default all key state by branch slug today; `--all` uses `by-mode/all/<12hex>` (hash of repo:branch:narrow).

### Integration Points
- Phase 0 (`00-scope.md`) lookup + range read → Phase 0.5 (`05-state*.md`) state binding → Phase 4.5 persist → Finalize (`90-finalize.md`) reads `$STATE_FILE`.

</code_context>

<deferred>
## Deferred Ideas

- Qualified phase ids (e.g. `v1-phases/01-setup`) to pick between same-named phases — rejected for this phase (needs a new state key); revisit only if the refusal proves too blunt in practice.
- Separate saved progress per PR/range/branch (switching back resumes) — rejected in favour of archive-and-fresh-start; would need a key change.

</deferred>

---

*Phase: 68-unambiguous-phase-and-scope-binding*
*Context gathered: 2026-11-29*

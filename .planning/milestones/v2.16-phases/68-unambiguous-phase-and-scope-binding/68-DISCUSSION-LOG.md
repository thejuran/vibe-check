# Phase 68: Unambiguous phase and scope binding - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-11-29
**Phase:** 68-unambiguous-phase-and-scope-binding
**Areas discussed:** Same-named phases, Other PR / range, Look-alike branches, Range text allowed

---

## Same-named phases

| Option | Description | Selected |
|--------|-------------|----------|
| Refuse + next step | Stop, list folders, suggest range review or rename | ✓ |
| Allow a qualified id | Accept `v1-phases/01-setup`; new state key | |
| Prefer the active copy | Auto-pick `.planning/phases/` copy; contradicts SC 1 | |

**User's choice:** Refuse + next step — stop before reading any candidate's contents or saved progress, list all paths, suggest `/review <start>..HEAD` or renaming a folder.

| Option | Description | Selected |
|--------|-------------|----------|
| List + type full name | List matches with location; "retry with the full folder name" | ✓ |
| List only | List and stop | |

**User's choice:** List + type full name; identical full names fall back to the same-name rule.

## Other PR / range

| Option | Description | Selected |
|--------|-------------|----------|
| Set aside + fresh start | Archive PR #12 progress, start PR #13 at pass 1 | ✓ |
| Refuse until handled | Stop until Close out or discard | |
| Separate progress per PR | New key per PR/range | |

| Option | Description | Selected |
|--------|-------------|----------|
| Refuse, name the owner | No report, state untouched, both next commands | ✓ |
| Close out what's saved | Close out other target with a warning | |

| Option | Description | Selected |
|--------|-------------|----------|
| Same text = same range | `main..feat` resumes even if branches move | ✓ |
| Same commits only | Resume only on identical endpoints | |

**Notes:** Keep target identity separate from code freshness; resuming must review updated code, never reuse stale findings or checks.

## Look-alike branches

| Option | Description | Selected |
|--------|-------------|----------|
| Same rule as PR switch | Store exact branch name; archive + fresh start; Close out refuses | ✓ |
| Separate files per branch | New filename key | |

| Option | Description | Selected |
|--------|-------------|----------|
| Yes, different target | Review kind is part of identity | ✓ |
| No, default and PR share | Today's behavior | |

## Range text allowed

| Option | Description | Selected |
|--------|-------------|----------|
| Refs + ~ and ^ | Letters, digits, `. _ / - ~ ^`; `..`/`...`; no leading `-`; no reflog | ✓ |
| Also allow @{...} | Accept reflog forms | |
| Plain refs only | No `~`/`^` | |

**Notes:** Two non-empty endpoints; refusal shows examples and says reflog forms need a commit ID; endpoints passed as quoted arguments, never shell-evaluated.

| Option | Description | Selected |
|--------|-------------|----------|
| Infer, else set aside | Adopt only when saved data shows the target | ✓ (strict) |
| Always adopt | Assume current target | |
| Always set aside | Archive all old progress once | |

**Notes:** Strict evidence: a diff range alone doesn't prove a PR number or PR-vs-range; phase must resolve uniquely. Missing/ambiguous/mismatched → archive on review, refuse on Close out.

## Claude's Discretion

Where target identity is stored, archive mechanism, wording, PR-ref normalization, container-name rule, fixture design.

## Deferred Ideas

Qualified phase ids; separate saved progress per target (both rejected for this phase).

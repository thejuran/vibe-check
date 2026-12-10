# Phase 71: Release gate — publication readiness - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents. Decisions are in 71-CONTEXT.md.

**Date:** 2026-12-01
**Mode:** discuss (default)
**Areas:** Live checks, Ship with pending checks, Portal-prep leftovers, Release notes wording

## Live checks
- Approach. Offered: free now plus paid by proposal / free only, waive paid / leave all pending. Owner first asked "what do you mean by paid?", then said "it's all coming out of the same usage pool". Re-asked as one batch: owner chose **Yes, minimal runs** (approved now; stop and ask before any re-run).
- Required set. Offered: repairs + install + hook / every queued check / install + hook only. Owner chose **Every queued check**.
- Portal checks. Owner chose a **separate portal list** that does not block the claim ("ready to submit; portal checks not yet run").
- On failure. Owner chose **Stop, show, then decide**.
- Driver. Owner chose **Claude via tmux**.

## Ship with pending checks
- Owner chose **Hold the release** until every required check passes (over shipping without the claim).
- Order. Owner chose **Before tagging**.

## Portal-prep leftovers
- Owner selected all four: fix the README "four cases" text, declare network.hosts, add an icon, revisit the hook sh -c form.
- Hook. If no compliant form blocks every case, **portal compliance wins** (C5-style; 0-byte and directory cases become documented limits).
- Icon. Owner chose a **simple checkmark mark**, to be shown to the owner before committing.

## Release notes wording
- Limits: **user-facing ones listed**.
- Portal: **not mentioned** in the notes.
- Evidence: **one short line**.

## Claude's discretion
network.hosts contents, run grouping, release-record layout, the method for installing the exact candidate, the version bump.

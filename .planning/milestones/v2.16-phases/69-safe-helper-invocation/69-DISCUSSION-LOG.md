# Phase 69: Safe helper invocation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in 69-CONTEXT.md.

**Date:** 2026-11-30
**Mode:** discuss (default)
**Areas selected:** Your own PYTHONPATH, Missing helper outcome, Broken guard hook, User-facing note (all four)

## Your own PYTHONPATH
- Options: Always ignore (Recommended) / Opt-out env var
- Owner: Always ignore Python startup settings, with no opt-out. Keep VIBE_CHECK_PLUGIN_ROOT as the separate development override. If a concrete compatibility need emerges later, address it narrowly rather than restoring unrestricted startup behavior.

## Missing helper outcome
- Options: Keep per-helper outcome (Recommended) / Stop the whole review
- Owner: Keep per-helper outcomes. Make the refusal visible, preserve existing fallbacks, and ensure a stopped step cannot be reported as successfully completed. Config may use defaults with a notice; the scorer must halt, and the path guard must treat the path as outside the repo.

## Broken guard hook
- Options: Block with clear message (Recommended) / Allow with warning
- Owner: Fail closed. Block the tool call with a clear message that the git-safety hook is missing and the plugin must be reinstalled. Include recovery instructions that can be followed outside the blocked session.

## User-facing note
- Options: Short README note now (Recommended) / Leave to Phase 70
- Owner (free text, the note itself): "vibe-check prevents reviewed repositories from injecting Python startup code into its helpers and refuses helper calls with empty or missing paths. It trusts your Python interpreter and virtual environment, along with your Git and Node installations and configuration; it does not sandbox those prerequisites." Recorded as the README note for this phase (D-10).

## Claude's Discretion
- Interpreter flags (-E -s vs -I), guard mechanism, refusal wording, tree-wide lock shape.

## Deferred Ideas
- 999.38 R2-WR-03; version manager / active venv selection; future narrow compatibility exception.

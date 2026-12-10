# Phase 69: Safe helper invocation - Context

**Gathered:** 2026-11-30
**Status:** Ready for planning

<domain>
## Phase Boundary

Repository Python startup code cannot run through the plugin's helper or hook invocations (ambient `PYTHONPATH`/startup imports such as a repository `sitecustomize.py`; empty-path execution such as `python3 ""` running a repository `__main__.py`), and an empty or missing helper path refuses in the same call with a one-line message and runs nothing. Trusted sibling imports between the plugin's own scripts keep working; normal helper and hook calls behave as on 2.15.0. Trusted interpreter, virtual environment, git/node configuration and OS permissions remain documented prerequisites, not sandboxed (HELP-01, HELP-02; backlog 999.43, promoting 999.38 R2-WR-01/02).

Out of scope (milestone exclusions): sandboxing arbitrary interpreters, git/node configuration or the OS; R2-WR-03 (inline-check shape recognition) beyond what the inventory naturally covers; version-manager / active-venv selection of `python3`; broad orchestration refactor.

</domain>

<decisions>
## Implementation Decisions

### Python startup settings (HELP-01)
- **D-01:** Helpers and the hook **always** ignore Python startup/import settings (`PYTHONPATH`, `PYTHONSTARTUP`, user site-packages and the other `PYTHON*` startup variables). **No opt-out** env var or config switch.
- **D-02:** `VIBE_CHECK_PLUGIN_ROOT` stays the separate, unchanged development override (it selects the trusted plugin root; it is not a Python startup setting).
- **D-03:** If a concrete compatibility need appears later, address it narrowly (that one need), never by restoring unrestricted startup behavior. Record it as a backlog item rather than widening this phase.

### Empty or missing helper path (HELP-02)
- **D-04:** Every inventoried helper call refuses in the **same call** when its path is empty or missing: one visible line, nothing executed (never `python3 ""`, never a `__main__.py` from the reviewed repo).
- **D-05:** After the refusal, each consumer keeps its **existing 2.15.0 fallback** — no new outcomes:
  - config helper → defaults, **with a visible notice**;
  - scorer → **halts** the review;
  - path guard (`guard.py`) → the path is treated as **outside the repo** (fail closed);
  - every other helper → the step it belongs to stops.
- **D-06:** A stopped step must **never be reported as successfully completed** (no success line, no state/report written as if the step ran). Planner must prove this per consumer with fixtures.

### Git-safety hook (gitguard)
- **D-07:** If the hook's script path is empty or missing, the hook **fails closed**: the tool call is blocked with a clear message saying the vibe-check git-safety hook is missing and the plugin must be reinstalled.
- **D-08:** The message includes **recovery instructions that work outside the blocked session** (the block also stops the user's own session's tool calls), e.g. run the reinstall from a separate terminal and then relaunch Claude Code. Exact commands are Claude's discretion but must be correct for the `vibe-check@thejuran` install.
- **D-09:** Normal hook behavior (allow/deny decisions, the main session and non-vibe-check agents never affected) is byte-for-byte unchanged from 2.15.0 when the script is present.

### User-facing note
- **D-10:** Add a short README note **in this phase** using the owner's wording (light edits for placement only):
  > vibe-check prevents reviewed repositories from injecting Python startup code into its helpers and refuses helper calls with empty or missing paths. It trusts your Python interpreter and virtual environment, along with your Git and Node installations and configuration; it does not sandbox those prerequisites.
  Phase 70 later folds it into the full Python/companion setup docs; Phase 70 must not contradict it.

### Carried forward (locked, not re-asked)
- Reproduce first: the 999.43 reproductions (PYTHONPATH `sitecustomize.py` marker printing before a helper runs; `python3 ""` executing a repository `__main__.py`) are fixtures that FAIL on the literal 2.15.0 (`d5acc19`) command forms before any repair; a lead that does not reproduce is recorded with evidence and dropped.
- Two-sided differential against the literal 2.15.0 procedure; mutation-test every lock (no decorative guards); tree-wide locks for every call-site form.
- Benign markers only; no network, no live model run; paid/live checks need separate approval (Phase 71).
- Existing SHA / pasted-name / path guards stay. `$VC_ROOT`, `$GUARD_PY`, `$CONFIG_PY`, `$SCORE_PY` remain resolved once by the TRUST-01 resolver.

### Claude's Discretion
- Interpreter flags: `-E -s` is the demonstrated candidate; `-I` would drop the script directory from `sys.path` and break sibling imports in ~10 scripts — choose and justify with import-compatibility evidence. Check that `-E` dropping `PYTHONUTF8`/`PYTHONIOENCODING` does not regress the Phase 66 Linux non-UTF-8 fix.
- Mechanism for the same-call empty/missing guard (inline `[ -f … ] ||` form, a tiny wrapper, or another shape) and the hook wrapper shape in `hooks.json`.
- Exact wording of the one-line refusals.
- The tree-wide lock (extend `test_inline_python_isolated.py` or add a sibling test) covering every inventoried form, including the hook and agent-file calls.

</decisions>

<specifics>
## Specific Ideas

- Owner's README wording is given verbatim in D-10.
- Guard-hook recovery must be usable when the session itself is blocked — instructions point to a separate terminal.
- "If a concrete compatibility need emerges later, address it narrowly rather than restoring unrestricted startup behavior."

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements and scope
- `.planning/ROADMAP.md` §"Phase 69: Safe helper invocation" — goal + 3 success criteria
- `.planning/ROADMAP.md` §"999.43" — fresh offline probes, smallest scope, `-E -s` as candidate (not approved universal patch)
- `.planning/ROADMAP.md` §"999.38" — R2-WR-01/02/03 origin, set-aside items (venv/version manager, git/node)
- `.planning/ROADMAP.md` v2.16 milestone goal / finish line / exclusions
- `.planning/REQUIREMENTS.md` — HELP-01, HELP-02

### Origin reviews
- `.planning/milestones/v2.15-phases/63-finalize-extraction-and-cross-call-variable-check/63-REVIEW.md`
- `.planning/milestones/v2.15-phases/63-finalize-extraction-and-cross-call-variable-check/63-REVIEW-2.md` — R2-WR-01/02 findings
- `.planning/milestones/v2.15-phases/65-release-gate-orchestration-equivalence-and-useful-savings/65-REPRO-WR02.md` — reproduce-on-literal-old-code standard

### Code
- `plugins/vibe-check/phases/shared/01-bootstrap.md` — TRUST-01 resolver binding `$VC_ROOT`/`$GUARD_PY`/`$CONFIG_PY`/`$SCORE_PY`
- `plugins/vibe-check/phases/review/30-collect-score.md` — `$SCORE_PY` fail-closed consumer (existing same-call guard pattern)
- `plugins/vibe-check/phases/review/06-config.md` — `$CONFIG_PY` degrade-to-defaults consumer
- `plugins/vibe-check/phases/review/00-scope.md`, `00-scope-all.md` — `$GUARD_PY` consumers
- `plugins/vibe-check/hooks/hooks.json` + `plugins/vibe-check/scripts/gitguard.py` — the hook invocation
- `plugins/vibe-check/scripts/test_inline_python_isolated.py` — existing `-I` lock for inline Python (model for the new lock)
- `plugins/vibe-check/README.md` — target for the D-10 note

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `test_inline_python_isolated.py`: extracts real program text from the live instruction files and runs it beside a planted module; the same technique fits the `sitecustomize.py` / `__main__.py` markers.
- `test_cross_call_vars.py` (`PLUGIN_ROOT`, `bash_fences`, `read_rel`): fence extraction helpers.
- Phase 66–68 literal-`d5acc19` materializer/differential harnesses for the reproduce-first fixtures.

### Established Patterns
- ~80 script calls of the form `python3 "$VC_ROOT/scripts/<x>.py"` across `phases/` and `commands/`, plus `python3 "$GUARD_PY"`/`"$CONFIG_PY"`/`"$SCORE_PY"`; 10 more `python3` mentions in `agents/`. Only 3 sites have a same-call emptiness check today (`$GUARD_PY` ×2, `$SCORE_PY`).
- 12 inline `python3 -I -c` calls are already isolated and locked.
- Runtime is stdlib-only (`config.py` uses `tomllib`, no `tomli` fallback), so ignoring user site-packages does not affect config reading.
- ~10 scripts insert their own directory into `sys.path`; others rely on the script directory being `sys.path[0]`.
- Hook: `hooks.json` runs `python3` with args `["${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"]`; a missing file makes Python exit 2, which Claude Code treats as a block — 2.15.0 already fails closed, with a cryptic message.

### Integration Points
- Every helper call site in `plugins/vibe-check/phases/**`, `commands/**`, `agents/**`, and `hooks/hooks.json`.

</code_context>

<deferred>
## Deferred Ideas

- 999.38 R2-WR-03 (inline-check recognises today's command shapes only) — stays carried unless the inventory lock covers it naturally.
- Version manager / active virtual environment choosing `python3` — documented prerequisite (D-10), not repaired.
- Any future narrow compatibility exception for startup settings (D-03) — backlog if a concrete need appears.

</deferred>

---

*Phase: 69-safe-helper-invocation*
*Context gathered: 2026-11-30*

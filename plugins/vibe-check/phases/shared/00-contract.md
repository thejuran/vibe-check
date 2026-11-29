# HARD CONTRACT (read this before doing anything)

> **Shared.** Read FIRST — before any phase and before any other file — by both `/review` and `/deep-review`, from the head of the command spine.

This command is an **orchestrator** — its sole job is to execute the phases its command spine lists, in order. The phases are NOT optional, NOT a menu, and NOT a template for inspiration. If you find yourself "skipping ahead to the report" or "improvising a summary file," STOP — that is a failure mode. Follow the prose step-by-step, in numerical phase order, top to bottom.

**Output paths — non-negotiable:**

- **WRITE only to `.turingmind/`** in the user's project. Specifically: `.turingmind/state/format-53/<$PHASE_ID>.json` where `<$PHASE_ID>` is the full resolved phase directory name (Phase 4.5; see Phase 0.5 for the exact filename rule — never abbreviate; the older flat `.turingmind/state/<key>.json` is read once as a migration source and never written), optional `.turingmind/reviews/<ISO timestamp>/` (Phase 4.5 snapshot), `.turingmind/REVIEW.md` (only via Finalize mode), and the transient scratch paths `.turingmind/git-guard/` (the before/after git snapshot and the block log), `.turingmind/fixstage/` and `.turingmind/fixcheck/` (fix-agent scratch, removed after each finding).
- **One exception, inside the repository's git directory:** `scripts/scope_trust.py`, and nothing else, keeps one small record per review under `<git dir>/vibe-check/scope-trust/` (written at Phase 4.5 after the state file, and at Phase 0.5 only when the owner chooses to use a saved starting point). It is never a ref, object, index entry or config, nothing in the working tree changes, and deleting it only makes the next review ask where to start.
- **NEVER write to `.planning/`** — that namespace belongs to GSD. The tool READS PLAN.md/SPEC.md/RESEARCH.md from there (Phase 1.5) but writes nothing.
- **NEVER write per-phase review files** like `.planning/phases/<id>/<NN>-REVIEW.md` or `<NN>-DEEP-REVIEW.md` even if you see GSD/other plugins creating files in that location. **This tool does not produce per-phase artifacts in `.planning/`.** The single authoritative artifact is `.turingmind/REVIEW.md`, written by `--finalize`.
- Mid-loop `/review` and `/deep-review` invocations **print findings to the chat transcript only**. No file write of the report itself. State file under `.turingmind/state/` is the only review state persisted by a non-finalize pass (the scratch paths above are transient).

**Phase progression — non-negotiable:**

- Announce each phase as you enter it with one line: `✓ Phase N — <name>` (or `⊘ Phase N — <name> (skipped: <reason>)` if a skip condition fires). The user reads these announcements to verify the orchestrator is on track.
- Load every phase file with the **Read tool** — never with `cat`, `head`, `sed` or any other Bash command — and Read it BEFORE you announce that phase. The Read of a phase's file is the record that its instructions were loaded; an announcement line is for the human reader and is never evidence that a phase ran. Write announcements in your reply text, never inside a Bash command.
- Phase 4 (Render) MUST be followed by Phase 4.5 (Persist state). Phase 4.5 MUST be followed by Phase 5 (Interactive fix loop) UNLESS one of Phase 5's documented skip conditions applies.
- The presence of Phase 5 as the next step is non-negotiable for any stateful invocation with findings. "I already rendered the report so I'm done" is the failure mode — Phase 5 is part of the user-facing contract, not a polish step.
- **Subagents run in the foreground.** Every `Task` (Agent) call this command makes sets `run_in_background: false` — triage, the Phase-2 reviewers and the `fix` agent alike. Each phase collects its agents' results in the very next turn; a background dispatch ends the turn before they return and the review stops mid-pass with nothing collected. Parallel calls in one tool-use block still run concurrently.

**If unsure, surface the uncertainty rather than improvise.** Print "I'm uncertain about <specific phase or step> — orchestrator prose is ambiguous here" and stop. That is always preferable to inventing behavior that violates the contract above.

# Phase 67: Trusted incremental scope - Context

**Gathered:** 2026-11-19
**Status:** Ready for planning

<domain>
## Phase Boundary

Repository-controlled state cannot silently narrow the base of an incremental (pass >= 2) review, and the user sees the effective review range (SCOPE-01, SCOPE-02; backlog 999.27).

The resume base today is the last pass's `head_sha` from the state file under `.turingmind/state/format-53/`, which lives inside the reviewed repo and can be committed (the first-run tip only suggests gitignoring it). `carry_state.py last-head-sha` checks only that the value looks like a commit id (Phase 60 CR-01, command-injection refusal). A crafted valid id, including current HEAD, empties the incremental diff and hides a committed change. HEAD also passes `merge-base --is-ancestor`, so ancestry alone is not a repair.

In scope: reproduce on 2.15.0 first (fixture that fails on `d5acc19` code), establish a trusted or owner-confirmed resume base, show the effective range. Out of scope: decision-identity redesign (999.31), general state-format migration, phase/scope-key binding (Phase 68), helper invocation hardening (Phase 69), sandboxing git config or the OS.

</domain>

<decisions>
## Implementation Decisions

### How trust is established
- **D-01:** After each pass is persisted, the plugin also records the reviewed commit in a private copy inside the repository's git directory (under `.git`, which commits, PRs and clones never carry). On resume, the saved `head_sha` is trusted only when it matches that private copy for the same review (same state key). Normal resumes on the same machine stay silent.
- **D-02:** No private copy, or one that does not match the saved `head_sha`, means the saved starting point is **unconfirmed**. Expected unconfirmed cases include a planted or committed state file, a fresh clone, a second machine, and a hand-edited `head_sha` (today's halt message tells owners to edit it by hand; that path now leads to the confirmation prompt, not silent trust).
- **D-03:** The Phase 60 CR-01 refusal of anything but a 40/64-hex commit id stays and still runs first. The new check sits on top of it and never replaces it. An ancestor check may be kept as an extra signal, but trust must not rest on it (a fixture must show HEAD passing `merge-base --is-ancestor`).

### When the saved starting point is unconfirmed
- **D-04:** Stop and ask before any paid reviewer starts. The prompt shows the saved commit and what it would skip (commit and file counts between the wider start and the saved commit). It offers: (a) review from the wider start, (b) use the saved commit anyway, (c) stop.
- **D-05:** The wider start per mode is the mode's own pass-1 start: GSD phase uses the phase start commit, PR uses the PR base, range uses the range start. **Default mode** (no arguments) uses the branch point with the main branch (merge-base), named with its commit and file count.
- **D-06:** Choosing "use the saved commit anyway" writes the private copy, so later passes on this machine resume silently (asked once per unconfirmed state, not every pass). Choosing the wider start also leaves a trusted private copy once that pass persists.
- **D-07:** `--finalize` / Close out is unaffected. It reads the state file, not the diff, and must not gain this prompt.

### Upgrading open reviews
- **D-08:** Reviews in progress before this release have no private copy. Their first post-upgrade pass gets the same confirmation prompt (D-04), worded for the upgrade case (e.g. "this review started before vibe-check could confirm its starting point"). There is no special "trust once" path that a planted file could imitate. No state-format migration.

### Showing the range
- **D-09:** Every review output, pass 1 included, carries one line naming the effective range, e.g. `Reviewed: a1b2c3d..e4f5a6b + uncommitted changes (pass 3, since your last review)`. The "No new changes since pass N" stop message also names what it compared.
- **D-10:** When the range is not a normal trusted resume, the line appends a short reason, e.g. `(widened: saved starting point unconfirmed; you chose branch point with main)` or `(saved starting point confirmed by you)`.

### Decided at plan-phase (owner, 2026-11-19, after research)
- **D-11:** Non-interactive runs (no one can answer the D-04 prompt) with an unconfirmed saved starting point **stop before any paid reviewer** and explain how to confirm the starting point. They never auto-widen and never silently use the saved commit. (Matches the estimate gate / FRESH-01 "never starts paid reviewers automatically".)
- **D-12:** PR and range modes never consult the saved commit to choose what is reviewed: the step 3/4 wording in `05-state.md` is corrected so those modes can never be narrowed by saved state and never hit "No new changes since pass N" from the saved commit. They get **no** D-04 prompt and always show their full range on the D-09 line. The D-04 prompt applies only to default and GSD-phase modes (the modes that resume from the saved commit).

- **D-13:** (owner, 2026-11-19, after plan-check) GSD-phase mode with no phase start commit (empty `PHASE_START`) uses the default-mode wider start: the branch point with the main branch. If no branch point exists (e.g. on main), there is no wider start: the prompt offers only "use the saved commit anyway" or "stop" and says plainly that no wider start exists. The wider start must never fall back to HEAD, and the word "widened" is used only when the range actually reaches further back than the saved commit.

### Claude's Discretion
- Private-copy location, file format and keying (including git worktrees via the common git dir) and its write timing relative to Phase 4.5 persist.
- Exact prompt and range-line wording within D-04/D-09/D-10, and short-sha length.
- Main-branch detection for D-05, and the edge where the default-mode branch point equals HEAD (e.g. reviewing on `main` itself). Pick a safe, clearly worded outcome; never silently fall back to the saved commit.
- Whether the range line also goes into the persisted pass entry (`diff_range` already exists; adding keys must respect `state_shape.py` / `future-schema.json`).

</decisions>

<specifics>
## Specific Ideas

- Reproduce-first rule (milestone): the 999.27 helper/Git reproduction at `c1461c5e` must become a committed fixture that fails on 2.15.0 (`d5acc19`) code before any repair. If a shape does not reproduce, record evidence and drop it; do not invent work.
- Legitimate pass >= 2 resume with a trusted private copy must still review only the new changes (SC-3), with no prompt.
- Replay against 2.15.0 should differ only by intended changes (the new range line and prompts on unconfirmed state). Planner to state the expected replay delta explicitly, since D-09 adds a line to pass-1 output too.
- The fix loop's Rerun after a committed fix must not prompt (its own previous pass wrote the private copy).

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements and scope
- `.planning/ROADMAP.md` §"Phase 67: Trusted incremental scope" — goal and success criteria 1-3
- `.planning/ROADMAP.md` §"999.27" — original R25 record and the 2026-11-16 reassessment reproduction (HEAD accepted, empty incremental diff, ancestry insufficient)
- `.planning/REQUIREMENTS.md` — SCOPE-01, SCOPE-02
- `.planning/milestones/v2.14-MILESTONE-AUDIT.md` — R25 deferral history

### Implementation touchpoints
- `plugins/vibe-check/phases/review/05-state.md` — state-file key resolution, step 2 `LAST_REVIEWED_SHA` fence, step 3 incremental range, steps 4-5 empty-diff exits
- `plugins/vibe-check/scripts/carry_state.py` — `last_head_sha` (~line 1202) and `last-head-sha` CLI; CR-01 refusal (`REASON_HEAD_SHA`)
- `plugins/vibe-check/phases/review/00-scope.md` — per-mode pass-1 starts (default `HEAD`, PR, range, GSD `PHASE_START`)
- `plugins/vibe-check/phases/review/45-persist.md` — pass entry (`head_sha`, `diff_range`), the single writer of pass state
- `plugins/vibe-check/phases/review/40-render.md` — review output where the range line goes
- `plugins/vibe-check/phases/review/07-first-run.md` — `.gitignore` tip (state may be committed)
- `plugins/vibe-check/scripts/statepath.py` — the one state-key rule

### Prior phase conventions
- `.planning/phases/66-close-out-freshness/66-CONTEXT.md` — reproduce-on-2.15.0 materializer pattern, refusal-must-be-clearable (D-16) and replay-delta discipline

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `carry_state.py last-head-sha`: the existing single read point for the resume base; the natural place to add the private-copy comparison while keeping CR-01.
- `worktree_snap.py`: already writes a per-pass `reviewed_tree` and a store under `.turingmind/`; a model for small per-pass side records.
- Phase 66 v2.15 (`d5acc19`) materializer and `replay.py` / `test_replay.py`: reproduce-on-old-code and replay-difference harness.
- Tests: `test_carry_state.py`, `test_diff_ranges.py`, `test_state_shape.py`, `test_cross_call_vars.py`.

### Established Patterns
- Prose fences print literals (`LAST_REVIEWED_SHA=...`) that later Bash calls substitute; a shell variable never survives into a separate call.
- Helpers are stdlib-only Python, never raise on bad input, and print a refusal reason with non-zero exit.
- Interactive stops use AskUserQuestion before paid dispatch (cf. the Phase 0.3 estimate gate in `03-estimate-gate.md`).

### Integration Points
- Phase 0.5 step 2 (bind base) → the new trust check and prompt → step 3 range → Phase 3 range source in `30-collect-score.md`.
- Phase 4.5 persist → write the private copy.
- Phase 4 render → range line; step 4 "No new changes" message.

</code_context>

<deferred>
## Deferred Ideas

None. The discussion stayed within phase scope.

</deferred>

---

*Phase: 67-trusted-incremental-scope*
*Context gathered: 2026-11-19*

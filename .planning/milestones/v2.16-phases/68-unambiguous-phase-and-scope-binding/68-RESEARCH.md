# Phase 68: Unambiguous phase and scope binding - Research

**Researched:** 2026-11-29
**Domain:** Prose-orchestrated review plugin (Markdown phase files + stdlib Python helpers): GSD phase lookup, saved-progress target identity, typed-range allowlist
**Confidence:** HIGH for the code facts (read and reproduced in this session); MEDIUM for how the live model substitutes typed arguments into fences (not observable offline)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Same-named phases (BIND-01)
- **D-01:** When two or more phase folders share the exact same name (e.g. `.planning/milestones/v1-phases/01-setup` and `.planning/phases/01-setup`), the review stops **before reading any candidate's contents or loading saved review progress**, lists every matching path, and suggests: (a) use a range review `/review <start>..HEAD`, or (b) rename one folder so the phase name is unique, then retry. No qualified-id syntax (`v1-phases/01-setup`) is added; the phase-id guard (`^[A-Za-z0-9._-]+$`, no `/`) is unchanged; no new state key.
- **D-02:** When a short id matches several folders by prefix (e.g. `01` → `01-setup` in an archive and `01-auth` in active phases), list every match with its location (active `.planning/phases/` or which milestone archive), then say: "Retry with the full folder name, for example 01-setup or 01-auth." If the full names are also identical, D-01 applies.
- **D-03:** Container names (`phases`, `milestones`, any `*-phases` folder such as `v1-phases`) are refused as phase ids even when they match exactly one directory, before any state is read (locked by success criterion 1, not re-asked).

#### Target identity for saved progress (BIND-03)
- **D-04:** A saved-progress file has an **owner target** = review kind + its identifying value: default review → the exact branch name; PR review → the PR number; range review → the range text exactly as typed; GSD phase → the resolved phase folder name; narrowed `--all` → the narrow path (or whole tree). Review kind is part of identity: a default review, PR #13 and a range review are distinct targets even on the same branch.
- **D-05:** The exact branch name is stored and compared (not the sanitized filename), so `feat/a` and `feat-a` are distinct targets even though they share a sanitized state filename. No filename/key change; no state-format migration.
- **D-06:** Range identity is the typed text: `main..feat` typed again resumes the saved progress even when either branch moved. Different endpoints, or `..` versus `...`, are different targets. Target identity is separate from code freshness: a resumed range review still reviews the updated code (Phase 67 D-12: PR/range are never narrowed by saved state) and must not reuse stale findings or checks.
- **D-07:** On `/review` when the saved progress belongs to a different target: **archive** it (preserved, not deleted), announce it plainly (e.g. "Saved progress for PR #12 was archived. Starting PR #13 at pass 1."), and start the new target at pass 1. No user action required.
- **D-08:** On Close out (`--finalize`) when the saved progress belongs to a different target: refuse, write no report, leave saved progress untouched, and name the owner with both next steps, e.g. "Saved progress belongs to PR #12, not PR #13. Run /review 12 --finalize to close out PR #12, or /review 13 to archive that progress and start PR #13." (Consistent with Phase 66 D-03 refusal conventions; D-16 no refusal loops — the named commands must clear it, proven by a committed test.)
- **D-09:** Pre-release saved progress (no recorded target): resume **only when the saved data proves the complete target identity**. A recorded diff range alone does not prove a PR number or distinguish a PR review from a range review; a phase name must resolve uniquely under D-01..D-03. If identity is missing, ambiguous or mismatched: on `/review`, archive with a notice and start at pass 1 (D-07); on Close out, refuse and leave state untouched (D-08). Never guess.

#### Range text allowlist (999.48)
- **D-10:** One check at the point Phase 0 first reads the range, before any command runs, covering both existing uses (`00-scope.md` range mode and the `40-render.md` `scope_trust.py range-line --range` call). Require two non-empty endpoints separated by exactly `..` or `...`. Allowed characters: ASCII letters, digits, `.`, `_`, `/`, `-`, `~`, `^`. Reject either endpoint starting with `-`. Reflog forms (`HEAD@{1}`, `@{upstream}`) are refused.
- **D-11:** The refusal shows examples (`main..feat`, `origin/main...HEAD`, `main~3..main`, `HEAD^..HEAD`) and explains that reflog forms need a commit ID instead.
- **D-12:** Validated endpoints are passed as quoted/structured arguments, never through shell evaluation. Reproduce first with a fixture on 2.15.0 code (999.48 repair shape).

#### Carried forward (locked, not re-asked)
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

### Deferred Ideas (OUT OF SCOPE)
- Qualified phase ids (e.g. `v1-phases/01-setup`) to pick between same-named phases — rejected for this phase (needs a new state key); revisit only if the refusal proves too blunt in practice.
- Separate saved progress per PR/range/branch (switching back resumes) — rejected in favour of archive-and-fresh-start; would need a key change.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| BIND-01 | Ambiguous exact or prefix phase matches are rejected, and phase-container names are rejected even when they match only one directory. Ambiguity refusals show the candidates; every refusal happens before review state is accessed. | Repro of the 2.15.0 fence (§Reproductions R1–R4); structural candidate rule + name rule (Pattern 1); helper with no file reads (Pattern 1, Don't Hand-Roll); "before state" lock (Validation). |
| BIND-02 | Unique phases resolve in both supported layouts, and the overbroad state-isolation claim is corrected. | GSD's own archive layout is `.planning/milestones/<version>-phases/<phase>` (verified in GSD `milestone.cjs:244`, `verify.cjs:419`); WR-01 text at `05-state.md:16` and the parallel README line 43 (Pitfall 7). |
| BIND-03 | Narrowed `--all`, colliding branch names (`feat/a`, `feat-a`) and distinct PR/range identities each have an evidence-backed outcome through resume and Close out. No general state-format migration. | Reproductions R5–R9 (all reproduce a concrete wrong target, so all are "repaired", not "proven"); root `target` key + single-writer stamp helper (Pattern 3); `supersede` archive that does not trip `_closed_under_current` (Pitfall 3); `NARROW=` printed literal (Pattern 4). |
| (999.48) | Typed range text allowlisted before any shell use. | Six `<range>` sites found, not two (Pitfall 5); quoted-heredoc hand-off pattern (Pattern 2); the `$ARGUMENTS` normalizer exposure (Open Question 1). |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

No project-level `CLAUDE.md` exists in the repo (checked `./CLAUDE.md` and `plugins/vibe-check/CLAUDE.md`). No `.claude/skills/` or `.agents/skills/`. The owner's global `~/.claude/CLAUDE.md` applies and its Security section is **absolute**:

- Never pass user input to `subprocess`/`exec`/`spawn` (or a shell) without an allowlist or structured arguments. This is the rule 999.48 exists to restore, and it also covers the PR `<ref>` (Open Question 2).
- Never log sensitive data; never expose internal error details to end users. Refusal reasons must be fixed strings that do not echo untrusted values (the repo already follows this: `statepath.py` REASONS, `state_shape.py` REASONS).
- Guard nullable returns; release resources on every path (`with`, `try/finally`); never swallow exceptions silently.
- Style yields to the existing codebase conventions (stdlib-only helpers, fixed-reason refusals, printed `NAME=` literals across Bash calls, prose fences run under `bash -s`).
- Planning-file format rule (PLANNING-FORMAT.md) applies to STATE/ROADMAP edits, not to this research.

Project memory rules that bind planning (from MEMORY.md; owner-authored):
- **Decorative guards:** mutation-test every lock; for "same as 2.15.0" claims build a two-sided differential against the LITERAL old procedure (`git show d5acc19:...`), never a re-typed copy.
- **Scope discipline:** new work only for a reproduced gate failure, data loss, silent finding loss, or a broken required workflow.
- **Release gates before publish; one branch/PR per phase** (`feat/v2.16-phase-68`).
- Bare `pytest` works; `python3 -m pytest` does not in some gates. Run multi-line shell as `bash -s <<'BASH' … BASH` (the Bash tool is zsh).

## Summary

Every BIND-03 shape and both BIND-01 shapes reproduce on 2.15.0 code as a concrete wrong target, so the honest outcome for each is "repaired", not "existing protection proven". The 2.15.0 lookup fence (unchanged since `d5acc19`) takes the first `find` hit for a duplicate exact name, accepts `phases`/`milestones`/`v1-phases` as phase ids, and also resolves the prefix `v1` to the container `v1-phases`. Default, PR and range reviews all share the one `<repo>-<branch-slug>.json` file, so `feat/a` and `feat-a` share a file, and PR #12 progress carries into PR #13 (step 2's `$CARRYFORWARD` runs on every route). A repo named `02` on branch `code-review` also lands on the same file as GSD phase `02-code-review`. The narrowed `--all` key is built from `${NARROW:-}`, which nothing ever sets in a Bash call, so a fresh shell hashes every narrowed run to the whole-tree key.

The repair has three parts. (1) A tested stdlib helper does the phase lookup with a structural candidate rule (`.planning/phases/<x>` at depth 1, `.planning/milestones/*-phases/<x>` at depth 2) plus the D-03 name rule. It refuses duplicates and ambiguous prefixes with the candidate list, and it never opens a file. (2) A root-level `target` record (`{"kind", "value"}`) is added to the state file by one single-writer helper. It is checked in Phase 0.5 right after the forward migration: on `/review` a mismatched, missing or unprovable target is moved aside to a new `.superseded-<date>` archive name, and on `--finalize` the run is refused before `finalize_inputs.py`. (3) A range allowlist runs in the first fence that touches the range, reads the text through a quoted heredoc, and prints a validated `RANGE=` literal. Every later `<range>` site substitutes that literal inside double quotes.

The biggest planning risks are what the literal reading of the locked decisions implies. (a) Under D-09, every in-flight default, PR or range review saved by 2.15.0 is set aside once on the first `/review` after upgrade, and Close out of such a review is refused, because 2.15.0 recorded neither the exact branch nor a reliable `diff_range` (its persist prose said only `"<resolved range>"`). (b) The typed arguments first reach a shell in the `$SCOPE_ARGS` normalizer fence (`printf '%s' "$ARGUMENTS"`), before range mode is even detected. (c) The PR `<ref>` (a `/pull/` URL) reaches the shell unquoted at five sites, which is the same class of problem as 999.48. All three are written up below as open questions with recommendations.

**Primary recommendation:** Add one new stdlib helper (working name `scripts/scope_bind.py`, subcommands `phase`, `range`, `pr`, `target-check`, `target-stamp`). Add `target` to `future-schema.json` `root_optional`, plus a `phase68_added` rollback note. Add `review_archive.py supersede`. Print `NARROW=` from `00-scope-all.md` and substitute it in `05-state-all.md`. Build every test as a fixture that is green on the materialized `d5acc19` procedure (the reproduction) and RED on the candidate until the repair lands, with a mutant for every guard.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Phase-id lookup, duplicate/prefix/container refusal | Python helper (`scope_bind.py phase`) | Prose fence in `00-scope.md` mode 4 (calls it, keeps the printed-name guard) | Directory names come from the reviewed repo (untrusted); counting candidates robustly (names with newlines, filesystem-dependent `find` order) needs real code, not `find | head -1` |
| Range allowlist | Python helper (`scope_bind.py range`) fed by a quoted heredoc | Prose: every later `<range>` site substitutes the printed `RANGE=` literal | A check must run before any shell evaluates the text; a quoted heredoc body is never expanded by bash |
| Target identity check (resume / archive / refuse) | Python helper (`scope_bind.py target-check`) | Prose `05-state.md` / `05-state-all.md` (fence placement, notice and refusal text) | Reads untrusted state JSON; must validate the stored owner before printing it |
| Target recording | Python helper (`scope_bind.py target-stamp`), the single writer of root `target` | Prose `45-persist.md` (runs it right after the state write) | Mirrors `carry_state.py record-decisions` ("ONLY write path for the root `decisions` family") |
| Moving saved progress aside | `review_archive.py` (new `supersede` subcommand) | — | Reuses the no-clobber `archive()`; must not use the `.archived-` name that means "closed" |
| State path / key | `statepath.py` (unchanged) | `05-state*.md` fences | D-05: no filename or key change |
| `--all` narrow binding | Prose `00-scope-all.md` (print `NARROW=`) | `05-state-all.md` (substitute the literal) | Cross-call variables survive only as printed literals (established pattern) |
| Schema contract | `fixtures/future-schema.json` + `state_shape.py` | `45-persist.md` prose ("no other root key is allowed") | The schema wins over prose where they disagree (45-persist.md:8) |

## Reproductions run in this session (2.15.0 behaviour)

The lookup fence in `00-scope.md` is byte-identical between `d5acc19` and HEAD (`git diff d5acc19 HEAD -- 00-scope.md` touches only the snapshot prose, not lines 84–97). [VERIFIED: git diff]

Executed the 2.15.0 lookup logic in a scratch layout with `.planning/phases/{01-setup,02-auth}` and `.planning/milestones/v1-phases/{01-setup,02-db}` [VERIFIED: bash run]:

| # | Input | 2.15.0 result | Wrong target? |
|---|-------|---------------|---------------|
| R1 | `01-setup` (exact, twice) | `PHASE_DIR=.planning/phases/01-setup` (first `find` hit; readdir order, filesystem-dependent) | Yes: silently picks one; both share `format-53/01-setup.json` |
| R2 | `phases` | `PHASE_DIR=.planning/phases`, `PHASE_ID=phases` | Yes: a container is reviewed as a phase |
| R2b | `milestones` / `v1-phases` | accepted (`PHASE_ID=milestones` / `v1-phases`) | Yes |
| R2c | `v1` (prefix) | resolves uniquely to `.planning/milestones/v1-phases` | Yes: prefix match reaches a container (not named in SC1; covered by the structural rule) |
| R3 | `01` / `02` (prefix, 2 matches) | `PHASE_DIR=` empty, no message from the fence; downstream stops with "the phase id is empty" | Safe by accident, but no candidate list (D-02 not met) |
| R4 | `03` (no match) | `PHASE_DIR=` empty | Same accidental stop; the "not found" list is prose-only |

Branch and `--all` keys through `statepath.py` [VERIFIED: ran `statepath.py`]:
- R5: `feat/a` and `feat-a` → both `.turingmind/state/format-53/r-feat-a.json`.
- R6: `--all` narrow `""`, `src/api`, `src/web` → three different keys when `narrow` is passed; but the `05-state-all.md` fence passes `"${NARROW:-}"`, and no Bash fence anywhere sets `NARROW` (it is bound in prose only; `grep NARROW` over the phase files shows no `NARROW=` print). In a fresh shell `${NARROW:-}` is empty → every narrowed run gets the whole-tree key. `test_cross_call_vars.py` does not catch this, because its rule skips a name "set in no earlier fence" (`test_name_set_in_no_earlier_fence_is_no_violation`).
- R7 (derived from the code): PR #12 then PR #13 from the same local branch → same file. Step 2's `$CARRYFORWARD` (05-state.md:109) runs on every route; only steps 3–5 are limited to default/GSD (05-state.md:141). So PR #12's open findings are carried into PR #13's pass, and Close out of #13 decides on them.
- R8 (derived from the code): default review then range or PR review on the same branch → same file; range-mode Close out can close the default review's findings.
- R9 (new finding, derived from the code): GSD and default keys share the flat `format-53/` namespace. Repo basename `02` on branch `code-review` → `02-code-review.json`, identical to GSD phase `02-code-review`. Kind-in-identity (D-04) closes it with no key change.
- `--all` appends rather than replaces: a fresh `--all` run with an existing file appends a `pass_number: 1` entry and keeps every root key ("Existing state file. Keep every root key it already has" 45-persist.md; "PROCEEDS to write its state file" 05-state-all.md:34). Before the R6 fix, narrow-A, narrow-B and whole-tree runs pile into one file and share `decisions`.

## Standard Stack

No external packages. Everything is in the existing stack. [VERIFIED: codebase + `.github/workflows/offline-suite.yml`]

### Core
| Component | Version | Purpose | Why Standard |
|-----------|---------|---------|--------------|
| Python stdlib | 3.14 (CI `python-version: '3.14'`; local 3.14.5) | All helpers | `.github/scripts/stdlib_only.py` gate: shipped `.py` files may import stdlib only |
| pytest | 9.0.3 (CI pins `pytest==9.0.3`) | Runs unittest-style test classes | Existing suite: 4521 tests collected |
| git | 2.55.0 local | Fixtures (`gitfixture.py`), `git show d5acc19:<path>` materializers | Existing pattern |
| /bin/bash | 3.2.57 (macOS) | Shipped fences run under it; tests run fences with `/bin/bash -s` | `test_pasted_name_guard.py`, `test_cross_call_vars.py` |

### Supporting (existing in-repo modules to reuse)
| Module | Purpose | When to Use |
|--------|---------|-------------|
| `scripts/gitfixture.py` | Temp repos (`make_repo`, `write`, `git`) | Every new fixture |
| `test_cross_call_vars.py` (`bash_fences`, `fence_holding`, `substitute`, `seed_scope_record`) | Extract real fences from the live phase files and substitute placeholders | Fence-level tests; never retype a fence |
| `test_scope_trust.py::materialize_v215_review`, `test_closeout_fresh.py::materialize_v215` | Materialize `d5acc19` files with `git show` and prove blob identity | Reproductions and differentials on the literal 2.15.0 procedure |
| `review_archive.py archive()` | No-clobber move (hard link, else exclusive-create copy) | The new `supersede` subcommand |
| `statepath.py` | The one key rule | Unchanged; tests compute expected keys through it |
| `carry_state.py` | `_check_roots` tolerates unknown root keys (only `decisions`, `medium_acknowledgments`, `fix_verdicts` are type-checked) | Confirms a root `target` key does not break existing readers |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Root `target` key in the state file | Sidecar file `<state>.target.json` or a record in the git-dir private store (like `scope_trust`) | A sidecar can drift from the state (copied without it, archived separately). The git-dir store does not travel with the state, so every clone would read as "no target" and be archived. The root key moves with the archive and is what Finalize already reads. Cost: one schema line plus a rollback note. **Use the root key.** |
| Target stored on each pass entry | Root key | A pass-level key would need `pass_optional` plus per-pass comparison. One target per file is the invariant after this phase, so the root is the natural place. |
| Lookup kept as an inline `find` fence | `scope_bind.py phase` | Inline `find` cannot count candidates whose names contain a newline, and its order varies by filesystem. A helper can be mutation-tested and AST-locked to make no file reads. Cost: stdlib count pin 36 → 37. |
| `supersede` reusing `review_archive.py state` (`.archived-<date>`) | New `.superseded-<date>` name | `.archived-` means "closed": `_closed_under_current()` (review_archive.py:180) then blocks bringing a legacy file forward for that key forever. Use a distinct name. |

**Installation:** none.

## Package Legitimacy Audit

This phase installs no external packages. slopcheck was not run (nothing to check). New code is stdlib Python inside `plugins/vibe-check/scripts/`, gated by `.github/scripts/stdlib_only.py`.

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---------|----------|-----|-----------|-------------|-----------|-------------|
| (none) | — | — | — | — | — | — |

**Packages removed due to slopcheck [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
/review <args> | /deep-review <args> | ... --finalize
        │
        ▼
Phase 0 normalizer fence ──(typed args: first shell exposure, see OQ-1)──► SCOPE_ARGS, FINALIZE_MODE
        │
        ├─ PR mode ──► [NEW] scope_bind.py pr  (validate + normalize ref) ──► PR_REF= / TARGET_VALUE=
        ├─ range mode ─► [NEW] scope_bind.py range (quoted heredoc stdin) ──► RANGE= (allowlisted)
        │                   └─ refuse: examples + "reflog forms need a commit ID"; no command ran
        ├─ GSD mode ──► sandbox ^[A-Za-z0-9._-]+$ ──► [NEW] scope_bind.py phase
        │                   ├─ container name → refuse
        │                   ├─ >1 exact → refuse, list paths, suggest range review / rename
        │                   ├─ 0 exact, >1 prefix → refuse, list with location, "retry with full name"
        │                   └─ 1 → PHASE_DIR= / PHASE_ID= (printed-name guard kept) ──► guard.py containment
        └─ --all ─────► 00-scope-all narrow guard ──► [NEW] print NARROW=<validated literal>
        │
        ▼   (no .turingmind read before this point)
Phase 0.5: statepath key (unchanged) ──► STATE_FILE=
        │
        ├─ forward migration (review_archive.py migrate; unchanged)
        ▼
[NEW] scope_bind.py target-check --state STATE_FILE --kind K --value V --finalize 0|1
        ├─ no state file ───────────────────────────► TARGET=new → pass 1 (step 1)
        ├─ target == (K,V) ─────────────────────────► TARGET=match → existing flow (step 2…)
        ├─ legacy, proven (GSD only, see Pattern 3) ─► TARGET=adopt → existing flow
        └─ mismatch / missing / unprovable / invalid
              ├─ FINALIZE 0 → review_archive.py supersede → notice → pass 1
              └─ FINALIZE 1 → refuse (no report, state untouched), name owner + both commands
        │
        ▼
Phases 1–4 … Phase 4.5 state write (model) ──► [NEW] scope_bind.py target-stamp (single writer of root "target")
        │
        ▼
Finalize (90-finalize.md) reads STATE_FILE (only reached when target-check printed match/adopt)
```

### Recommended Project Structure
```
plugins/vibe-check/
├── scripts/
│   ├── scope_bind.py            # NEW: phase | range | pr | target-check | target-stamp
│   ├── review_archive.py        # + `supersede` subcommand (.superseded-<date>[-N])
│   ├── fixtures/future-schema.json  # + root_optional "target"; _rollback.phase68_added
│   ├── test_scope_bind.py       # NEW: helper units + mutants + AST locks
│   └── test_scope_bind_prose.py # NEW: real-fence journeys, d5acc19 repros, differentials
├── phases/review/00-scope.md    # mode 2/3/4 fences call scope_bind; <range>/<ref> sites quoted
├── phases/review/00-scope-all.md# print NARROW=
├── phases/review/05-state.md    # target-check fence; WR-01 wording
├── phases/review/05-state-all.md# substitute <narrow> literal; target-check
├── phases/review/45-persist.md  # target-stamp after write; root-key sentence updated
└── phases/shared/90-finalize.md # sentence: Finalize is reached only after target-check match/adopt
.github/scripts/test_stdlib_only.py  # count pin 36 → 37 (+ assertIn scope_bind.py)
```

### Pattern 1: Phase lookup with a structural candidate rule
**What:** Candidates are only directories at real phase positions: `.planning/phases/<name>` (depth 1) and `.planning/milestones/<m>-phases/<name>` (depth 2, parent ends with `-phases`). The D-03 name rule refuses the typed id when it is `phases`, `milestones`, or matches `*-phases`. Matching is exact name first, then a `<arg>-` prefix. Exact count >1 → D-01 refusal; exact 0 and prefix >1 → D-02 refusal; exact 0 and prefix 0 → "not found" with an available list.
**Why structural:** GSD archives completed phases at `.planning/milestones/<version>-phases/<phase>` [VERIFIED: GSD `bin/lib/milestone.cjs:244` `path.join(archiveDir, \`${version}-phases\`)`, `verify.cjs:419` `MILESTONE_ARCHIVE_DIR_RE = /^v\d+.*-phases$/i`]. The 2.15.0 `find … -maxdepth 2` also matches containers (R2, R2c) and subfolders inside a phase (`.planning/phases/01-setup/research` would resolve for `/review research`). The structural rule removes all three; the name rule makes D-03 explicit even when the structure would only say "not found".
**Behaviour change to list in the differential:** depth-2 folders under `.planning/phases/<phase>/` and depth-2 folders under a non-`-phases` milestone folder no longer resolve. This repo has neither (`find .planning/milestones -mindepth 1 -maxdepth 1 -type d | grep -v -- '-phases$'` printed nothing) [VERIFIED].
**Never read contents:** use `os.scandir` / `os.listdir` with `is_dir(follow_symlinks=False)`; AST-lock the module so `phase` calls no `open(`. Do not follow symlinked directories (a symlinked phase folder could point outside `.planning/`; `guard.py` containment still runs after).
**Example (helper core, sketch):**
```python
# Source: this research; mirrors statepath.py's fixed-REASONS style
CONTAINER_NAMES = ("phases", "milestones")
def _is_container(name):
    return name in CONTAINER_NAMES or name.endswith("-phases")

def candidates(planning):
    out = []  # (relpath, location label)
    flat = os.path.join(planning, "phases")
    for e in _dirs(flat):                       # depth 1 only
        out.append(("phases/" + e, "active"))
    ms = os.path.join(planning, "milestones")
    for m in _dirs(ms):
        if m.endswith("-phases"):
            for e in _dirs(os.path.join(ms, m)):  # depth 2 under *-phases only
                out.append(("milestones/%s/%s" % (m, e), m))
    return out
```
Output contract (stdout on success): `PHASE_DIR=.planning/<rel>` and `PHASE_ID=<name>`, keeping today's two lines so `05-state.md` and the readers in `test_pasted_name_guard.py` are unchanged. The refusal goes to stderr as `Review halted — …; nothing was scored.`, exit 1, with no `PHASE_DIR=` line. The candidate list is printed on stderr, one path per line, after the same `$ \` " \ \n \r` check (a name holding them is shown as `<unprintable name>`, never echoed raw).

### Pattern 2: Typed text enters a helper through a quoted heredoc, never a shell word
**What:** The first fence that touches the range passes it on stdin through a quoted-delimiter heredoc. Bash never expands a quoted heredoc body. The helper validates it and prints `RANGE=<text>`. The allowlist excludes every character that is live inside double quotes, so later sites can safely use `"<range>"` with the printed literal.
```bash
# Source: bash manual, "Here Documents": a quoted delimiter suppresses expansion of the body
if RANGE_OUT=$(python3 "$VC_ROOT/scripts/scope_bind.py" range <<'VC_TYPED_RANGE_7f3a'
<range as typed>
VC_TYPED_RANGE_7f3a
); then printf '%s\n' "$RANGE_OUT"; else exit 1; fi
```
The only escape is a line equal to the delimiter. Use an unguessable delimiter. The helper refuses any input with more than one line, or with a trailing line after the range, so a typed newline is refused rather than becoming a second command. [CITED: https://www.gnu.org/software/bash/manual/bash.html#Here-Documents]
**Allowlist algorithm (D-10):** strip exactly one trailing `\n`; refuse any other control character. Find the first `..`; the separator is `...` if the next character is `.`, else `..`. Left = before, right = after. Refuse if: left or right is empty; either contains a character outside `[A-Za-z0-9._/~^-]`; either starts with `-`; right contains `..` or starts with `.` (so `a....b` and `a..b..c` refuse); left ends with `.`. `@`, `{`, `}`, `:` are outside the set, so `HEAD@{1}`, `@{upstream}` and `HEAD:path` refuse. On refusal, print D-11's examples and the reflog sentence on stderr, exit 1, and run nothing else.
**Behaviour change to list:** a one-sided range (`main..`, `..feat`) is refused (D-10 requires two non-empty endpoints). `scope_trust._range_end` treats an empty end as HEAD today.

### Pattern 3: Root `target` record, single writer, checked before Finalize
**Shape:** `"target": {"kind": "default|pr|range|gsd|all", "value": "<string>"}` at the state root.
- default: exact `git branch --show-current` output (`""` when detached; see Pitfall 8)
- pr: normalized ref (Open Question 2)
- range: the validated `RANGE=` text, byte for byte (D-06)
- gsd: the `PHASE_ID=` literal
- all: the validated `NARROW=` literal, or `""` for the whole tree

**Schema:** add `"target"` to `future-schema.json` `root_optional`. Add `_rollback.phase68_added: {"root": ["target"]}` and one sentence to the `procedure` text (downgrading = remove the root `target`; the only loss is that the next run treats the file as legacy). Leave `archive-compat-schema.json` alone; it is descriptive and must never be tightened (state_shape.py docstring). A state without `target` still validates. No migration.
**Reader tolerance:** 2.15.0 readers ignore unknown root keys (`carry_state._check_roots` type-checks only three named families) [VERIFIED: carry_state.py:271-283]. `state_shape.py` runs in tests and batch tooling, not at review runtime [VERIFIED: grep]. The planner must add a test that `carry_state.py record-decisions` (which rewrites the state) keeps an unknown root `target` key, since it re-serializes the root [ASSUMED: preserved, not yet tested].
**Writer:** `scope_bind.py target-stamp --state S --kind K --value V` runs in its own Bash call right after the Phase 4.5 write (the same position as `scope_trust.py record`). It writes atomically (temp file + `os.replace`). It is a no-op when the target already equals (K, V); it adds the key when absent (a new file or an adopted legacy GSD file); it refuses (exit 1, nothing written) when a different target is present, which cannot happen after target-check and therefore signals a bug. Update the 45-persist.md "New state file … no other root key is allowed" sentence to name `target` and its only writer.
**Checker output** (one fence in `05-state.md` after the migration fence and before step 1; one in `05-state-all.md` after `STATE_FILE=`):
- `TARGET=new` (no file) → step 1.
- `TARGET=match` → continue.
- `TARGET=adopt` → a legacy GSD file whose identity is proven (below) → continue; stamp at 4.5.
- `TARGET=set-aside` + `OWNER=<display>` (review run) → the helper itself calls the shared `archive()` with the `.superseded-` name, then prints `SUPERSEDED=<path>` and the D-07 notice → step 1 (pass 1).
- Refusal (finalize run): exit 1, stderr names the owner and both commands, nothing moved. The spine must stop before `finalize_inputs.py`.

**Legacy proof (D-09), as tight as the data allows:**
- gsd: proven when the phase resolved uniquely through Pattern 1 AND the phase id does not start with `<repo-basename>-` (otherwise a default review on some branch could have written the same file, R9). Otherwise not proven.
- default / pr / range: never proven. 2.15.0 stored no branch name, and its `diff_range` was the free-form `"<resolved range>"` [VERIFIED: `git show d5acc19:…/45-persist.md` line 16], so neither the kind nor the branch can be recovered. They are set aside on `/review` and refused on Close out. (See Open Question 3 for the upgrade impact.)
- all: never proven (before the R6 fix every narrowed run wrote the whole-tree key).

**Validation of the stored owner before printing:** kind ∈ enum; pr value is digits (or the normalized URL form); range value passes Pattern 2's allowlist; gsd value matches `^[A-Za-z0-9._-]+$`; all value matches `^[A-Za-z0-9._*/-]*$`; default value has no character below 0x20, no `$ \` " \`, and is at most 255 bytes. A stored target that fails is treated as "unprovable": set aside on review; on finalize, refuse with a generic owner phrase ("an unrecognised review") and do not echo the value. This keeps statepath's rule that reasons never echo untrusted values.

**D-08 refusal commands by owner kind** (the commands must actually clear it, D-16):

| Owner | "Close that one out" | "Start this one" |
|-------|----------------------|------------------|
| PR #12 | `/review 12 --finalize` | `/review 13` |
| range `main..x` | `/review main..x --finalize` | `/review <this range>` |
| default on branch `feat/a` | switch to `feat/a`, then `/review --finalize` | `/review` (on this branch) |
| GSD `02-code-review` (only reachable via R9) | `/review 02-code-review --finalize` | `/review` |
| `--all src/api` | `/review --all src/api --finalize` | `/review --all <this narrow>` |
| legacy / unprovable | none (cannot be closed out by this version; see OQ-3) | `/review <this target>` |

Use the command the run was invoked as (`/review` or `/deep-review`), as 90-finalize.md:70 already does.

### Pattern 4: `--all` narrow as a printed literal
`00-scope-all.md` step b already validates `$NARROW` against `^[A-Za-z0-9._*/-]+$` after the `case` pre-reject. Once that guard passes (and on the whole tree), print exactly one `NARROW=<value>` line (empty for the whole tree). Replace `"${NARROW:-}"` in the `05-state-all.md` fence with `"<narrow>"`, documented as "the literal printed after `NARROW=` — substitute it". The value can safely sit inside double quotes because the allowlist has no `$`, backtick, `"` or `\`, and `*` is inert in double quotes. The Phase 0.3 Narrow re-entry re-runs 00-scope-all, so the latest printed `NARROW=` wins; state that in the prose. The other `00-scope-all.md` fences that read `$NARROW` (the `case` check, the `grep`, `LITERAL_PREFIX`, `PATHSPEC`) have the same fresh-shell hazard. A fresh shell there means "no narrow" for the selection, so the guard is skipped and the whole tree is selected. Put the assignment `NARROW='<narrow>'` in the guard fence only after the value has been checked through a heredoc (Pattern 2), or route the narrow through `scope_bind.py` too. Mark this as discovered scope: it is a wrong-scope selection, not a wrong-state target. The planner decides whether it meets the scope-discipline bar (it does reproduce as a wrong review set).

### Anti-Patterns to Avoid
- **`find … | head -1`** for any "the one match": the order is the filesystem's readdir order and differs between macOS and Linux CI.
- **Placing typed text inside double quotes or unquoted in a fence** (`git diff <range>`, `gh pr view <ref>`): this is what 999.48 removes.
- **Re-using `review_archive.py state` for a set-aside:** it marks the key closed (Pitfall 3).
- **Model-written `target` JSON:** keep one helper as the writer (as for `decisions` and `fix_verdicts`).
- **Comparing the sanitized state filename as identity:** that comparison is exactly what fails for `feat/a` vs `feat-a` (D-05).
- **A one-sided differential** ("candidate matches the old code on the good cases") with no proof that the old code fails the bad ones: the decorative-guard lesson.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| No-clobber archive move | A new mv/cp routine | `review_archive.archive(src, dir_, base, suffix)` | Already handles hard-link vs copy, `-N` suffixes, races, and release on failure |
| Temp git repos in tests | Ad-hoc `subprocess git init` | `gitfixture.make_repo/write/git` | Shared conventions, isolated config |
| Extracting fences from phase files | Regex in each test | `test_cross_call_vars.bash_fences` / `fence_holding` / `substitute` | Keeps tests bound to the live prose; never retype a fence |
| 2.15.0 old side | A re-typed old fence | `git show d5acc19:<path>` materializers plus a blob-identity test | The decorative-guard lesson; Phase 67 `test_materializer_is_literal_d5acc19` |
| State key derivation | A new key function | `statepath.resolve_current` | D-05: no key change |
| Containment of the resolved phase dir | A new path check | `guard.py --root "$PWD/.planning" --path "$PWD/$PHASE_DIR"` (unchanged) | Already the one tested guard |
| Commit-id validation | A new regex | `carry_state._commit_sha` | Same rule everywhere |

**Key insight:** every value in this phase crosses from untrusted text (typed arguments, folder names, saved JSON) into either a shell or a path decision. The codebase already has one way to do each crossing safely: a helper validates the value, prints `NAME=` with a fixed reason on failure, and later fences paste the printed literal inside double quotes. Extend that pattern; do not invent a parallel one.

## Runtime State Inventory

This phase changes how existing saved state is interpreted, so the inventory applies.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | Users' `.turingmind/state/format-53/<repo>-<slug>.json` (default/PR/range) and `<phase>.json` (GSD) written by 2.15.0 have no `target`. `by-mode/all/<12hex>.json` files written before the R6 fix are all whole-tree keyed and may mix narrow runs. Legacy flat `.turingmind/state/*.json` files are still migrated forward by `review_archive.py migrate` (unchanged). | **No data migration** (locked). Code: target-check treats a missing `target` per the D-09 proof rules. Default/PR/range/all legacy files are set aside on `/review` (new `.superseded-<date>` name, bytes preserved) and refused on Close out. GSD legacy files with a proven identity are adopted and stamped. |
| Live service config | None. The plugin has no external service; the marketplace pins `ref: main`. | None (verified: no service config in the repo; the plugin runs locally). |
| OS-registered state | None. No launchd, cron or hooks register state keys (`hooks/` holds Claude Code hook scripts, which are not state keys). | None. |
| Secrets/env vars | `TURINGMIND_NONINTERACTIVE` (behaviour flag) is unchanged. No secret names involved. | None. |
| Build artifacts / installed packages | The installed plugin cache (`~/.claude/plugins/cache/...`) carries the old phase files until resync plus relaunch (memory: "Install chronically stale"). The scope-trust private store under the git dir (`vibe-check/scope-trust/<sha256(state path)>.json`) is keyed by state path, not target. | Note in the PR and release notes that a relaunch is needed. Scope-trust records need no action: after a set-aside, pass 1 never reads the record, pass 1's persist overwrites it on default/GSD, and an unmatched record makes the next pass ask (safe). |

## Common Pitfalls

### Pitfall 1: Testing "which duplicate was picked"
**What goes wrong:** a repro asserts that 2.15.0 picks `.planning/phases/01-setup`, and it passes on macOS but fails on Linux CI.
**Why:** `find` returns entries in readdir order.
**How to avoid:** on the old side, assert "exit 0, exactly one `PHASE_DIR=` line naming one of the two candidates, no refusal". On the new side, assert both paths are listed and no `PHASE_DIR=` line is printed.

### Pitfall 2: "Before any state file is read" is asserted only in prose
**How to avoid:** (a) an AST lock that `scope_bind.py phase` makes no `open(` call and no `.turingmind` reference; (b) a fixture with a planted `.turingmind/state/format-53/01-setup.json` set to mode `000` (or a FIFO), showing the refusal comes out unchanged and the file's atime/bytes are untouched; (c) a mutant that reads state first must trip (b).

### Pitfall 3: Archiving a superseded state as `.archived-<date>`
**What goes wrong:** `_closed_under_current()` (review_archive.py:180-189) sees `<key>.json.archived-*` and treats the review as closed, so `migrate` will never bring a legacy file forward for that key. The report and archive history also cannot tell "closed" from "set aside".
**How to avoid:** new suffix `.superseded-<date>[-N]`, reusing `archive()`. Add a test that a superseded file does not make `_closed_under_current` true.

### Pitfall 4: Target check placed before the forward migration
**What goes wrong:** the check sees "no file", then the migration copies the legacy file in, and the run resumes it unchecked.
**How to avoid:** run target-check after the migration fence and before step 1, in both review and finalize runs. On `--all` there is no migration, so it runs right after `STATE_FILE=`.

### Pitfall 5: Only two range sites quoted
**Found in this session:** `<range>` appears at six sites: `00-scope.md:70` (`--range "<range>"`), `00-scope.md:74` (`git diff <range>`, **unquoted**), `30-collect-score.md:73` (unquoted), `30-collect-score.md:100` (quoted), `10-triage.md:28` (`git diff --stat <range>`, **unquoted**), `40-render.md:83` (quoted). Also `45-persist.md` `diff_range` ("the range text as the user gave it") goes into JSON written by the model. [VERIFIED: grep]
**How to avoid:** every site substitutes "the literal printed after `RANGE=`" inside double quotes. Add a lock test that every `<range>` placeholder in `phases/` is either `"<range>"` or names the printed literal, with a mutant that unquotes one site.

### Pitfall 6: Narrow re-entry and the printed literal
**What goes wrong:** Phase 0.3 "Narrow scope" sets a new narrow, but 05-state-all substitutes the first `NARROW=` printed.
**How to avoid:** the prose says "the most recent `NARROW=` line". A journey test covers whole-tree → narrow re-entry → state key equals the narrowed key.

### Pitfall 7: WR-01 fixed in one place only
`05-state.md:16` says "so two GSD phases never share one state file". README.md:43 says "(A pre-release 2.15 build could instead let two GSD phases share one saved-progress file; this was fixed before release and never shipped.)" Both overclaim while SA-01 stands. After the repair, the true claim is: "An empty id stops the review here; same-named or ambiguous phases are refused at lookup (Phase 0), so a GSD state file is bound to one uniquely resolved folder name." Add a prose lock that the old sentence is gone, with a mutant that restores it. The README release-notes wording is Phase 70's (truthful claims), but the "Changes after 2.15.0" bullet for this phase should be added here.

### Pitfall 8: Detached HEAD
`git branch --show-current` prints `""` on a detached HEAD, giving key `<repo>-.json` (statepath allows an empty branch). Two different detached reviews share one target (`default`, `""`). This is pre-existing and not in D-04's examples. Recommend recording `value: ""` and showing the owner as "a detached HEAD". The planner may choose to refuse a resume on detached HEAD instead (see Assumptions A3).

### Pitfall 9: Fixture count and stdlib pin
Adding `scope_bind.py` moves `.github/scripts/test_stdlib_only.py` pins `36` → `37` at two places (lines 81 and 97) and needs an `assertIn` for the new path. That test counts `git ls-files`, so `git add` the file before running it (Phase 67 lesson).

### Pitfall 10: Existing locks anchored on the old fence text
`test_pasted_name_guard.py::TestPhaseDirGuard` uses `fence_holding(SCOPE_REL, "PHASE_DIR=$(find")` and `GUARD_NEEDLE`; `test_cross_call_vars.py` has mutant `test_x1_phase_dir_print_removed_trips`; `test_scope_args.py` anchors `SCOPE_ARGS=$(printf '%s' "$ARGUMENTS"`. Keep the `case "$PHASE_DIR" in *[\$\`\"\\$'\n\r']*)` guard line and the `printf 'PHASE_DIR=%s\n'` line in the rewritten fence so these locks keep meaning something. Change the anchor needle in the same commit, never delete the test.

### Pitfall 11: The `$ARGUMENTS` normalizer is the true first shell exposure
`SCOPE_ARGS=$(printf '%s' "$ARGUMENTS" …)` (00-scope.md:19). Phase files are read with the Read tool, so `$ARGUMENTS` is not substituted at load time. The live model must paste the typed text into that fence, or the fence sees an unset variable and every mode, including `--finalize`, breaks. If the model pastes `main..$(cmd)` into those double quotes, the command runs before range mode is detected. The tests model `ARGUMENTS` as an environment variable (`test_scope_args.py:129`), which hides this. See Open Question 1. [ASSUMED: live-model substitution behaviour not observed offline]

## Code Examples

### Reproduction on the literal 2.15.0 fence (pattern from Phase 67)
```python
# Source: plugins/vibe-check/scripts/test_scope_trust.py:110 (materialize_v215_review) — reuse the approach
V215 = "d5acc19"
def old_scope_fence(case):
    text = gitfixture.git(REPO_ROOT, "show",
        V215 + ":plugins/vibe-check/phases/review/00-scope.md").stdout
    return fence_holding_text(text, "PHASE_DIR=$(find")   # the literal old lookup fence

def test_repro_sa01_duplicate_exact_old_picks_one(self):
    repo = self.layout(["phases/01-setup", "milestones/v1-phases/01-setup"])
    rc, out, err = run_bash(substitute(old_scope_fence(self), [("<arg>", "01-setup")]), repo)
    self.assertEqual(rc, 0)
    self.assertEqual(len(printed(out, "PHASE_DIR")), 1)          # silently one
    self.assertIn(printed(out, "PHASE_DIR")[0],
                  {".planning/phases/01-setup", ".planning/milestones/v1-phases/01-setup"})
```

### Range injection repro (old side runs the payload; new side refuses before any command)
```python
# Payload only touches a marker inside the temp repo (test_pasted_name_guard.py convention)
PAYLOADS = ["main..$(touch PWNED)", "main..`touch PWNED`", 'main.."; touch PWNED; "',
            "main..x\ntouch PWNED", "-x..main", "HEAD@{1}..HEAD", "main..", "a....b"]
# old side: materialized d5acc19 00-scope.md range fence `git diff <range>` -> marker exists for the first three
# new side: scope_bind range fence -> rc 1, D-11 examples on stderr, no RANGE= line, no marker
```

### Journey for a target mismatch (default on feat/a → default on feat-a → Close out)
```python
# 1) on feat/a: pass 1 persisted through the real 05-state.md + target-stamp fences -> target {"default","feat/a"}
# 2) checkout feat-a; /review: target-check prints TARGET=set-aside, SUPERSEDED=<…>.superseded-<date>,
#    notice; state absent -> pass 1; stamp -> {"default","feat-a"}; superseded bytes == step-1 bytes
# 3) checkout feat/a; --finalize: refused (rc 1), stderr names "branch feat-a" and both commands,
#    no REVIEW.md, state bytes unchanged
# 4) D-16: run the named command (/review on feat/a) -> set-aside + pass 1 -> --finalize proceeds to
#    finalize_inputs (no refusal loop)
# Old side (d5acc19 fences): step 2 resumes feat/a's pass as pass 2 (PASS_NUMBER=2, carries its findings) -> repro
```

## State of the Art

| Old Approach (2.15.0) | Current Approach (this phase) | Impact |
|--------------|------------------|--------|
| `find -maxdepth 2 … | head -1` lookup | Structural candidate rule plus refusal with a candidate list | No silent pick; containers and phase subfolders never resolve |
| State identity = sanitized filename | State identity = root `target` (kind + exact value) | `feat/a`/`feat-a`, PR #12/#13, default/range and GSD/default collisions are all distinguished with no key change |
| Typed range pasted unvalidated at six sites | One allowlist via heredoc; printed literal quoted everywhere | Closes 999.48 |
| `${NARROW:-}` in a fresh shell | Printed `NARROW=` literal | Narrowed `--all` keys are per narrow |

**Deprecated/outdated:** the `05-state.md:16` isolation sentence; the README.md:43 parenthetical.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The live model pastes typed `$ARGUMENTS` text into the normalizer fence's double quotes (making it the first shell exposure) | Pitfall 11, OQ-1 | If the model instead quotes safely, OQ-1's extra work is defence in depth only; if it pastes raw, a range allowlist placed later does not meet D-10's "before any command runs" |
| A2 | `carry_state.py record-decisions` keeps unknown root keys when it rewrites the state | Pattern 3 | If it drops `target`, every state with decisions becomes "legacy" after a card answer and is set aside next run. Must be tested in Wave 0 |
| A3 | Treating a detached HEAD as target value `""` is acceptable to the owner | Pitfall 8 | Two detached reviews would still share progress (pre-existing behaviour) |
| A4 | No real-world layout puts phases at `.planning/milestones/<non -phases dir>/<phase>` or uses subfolders under a phase as review targets | Pattern 1 | A user with such a layout would get "not found" after upgrade; the refusal suggests a range review as a workaround |
| A5 | The owner accepts that legacy default/PR/range in-flight reviews cannot be closed out after upgrade (literal D-09) | Pattern 3, OQ-3 | Users mid-review at upgrade must restart that review; nothing is lost (archive kept) but the close is |

## Open Questions (RESOLVED)

All four were ruled on 2026-11-29. Each ruling is recorded under its question; the recommendations are kept as the record of what was considered.

1. **Where is "the point Phase 0 first reads the range"? (OQ-1)**
   - What we know: the normalizer fence `SCOPE_ARGS=$(printf '%s' "$ARGUMENTS" …)` runs before mode detection, and the model fills it in from the typed text (A1). Tests set `ARGUMENTS` as an env var, so they cannot see this.
   - What's unclear: whether the live model pastes the raw text inside those double quotes.
   - Recommendation: make the normalizer read the arguments through the same quoted heredoc (`ARGUMENTS=$(cat <<'VC_TYPED_ARGS_…' … )`), which keeps `test_scope_args.py` semantics (it still sets the variable). The range check then sits in the first range fence. This removes the exposure for every mode. It is a small change to a heavily locked fence, so the planner should give it its own task, plus a two-sided test that a `$(touch …)` argument runs on the d5acc19 fence when pasted the way the model would and does not run on the candidate. If the owner wants to hold strictly to D-10's two named sites, record this as a carried finding instead.
   - **RESOLVED (2026-11-29): INCLUDED, in 68-04.** The normalizer fence and the Phase 0.6 flag fence read the typed arguments from a quoted here-document, with a two-sided test against d5acc19. The here-document is read at statement level (`IFS= read -r -d ''`), not inside `$( ... )` as sketched above: under bash 3.2 a `)` in the body ends a command substitution.

2. **PR `<ref>` (OQ-2)**
   - What we know: PR mode is "`^[0-9]+$` or contains `/pull/`" with no allowlist; `<ref>` is unquoted at `00-scope.md:54,61,62`, `30-collect-score.md:74,105`, and in `2c-codex-kickoff.md:20`. This is the same class as 999.48 and is covered by the absolute CLAUDE.md security rule.
   - Recommendation: `scope_bind.py pr` (heredoc input) accepts `^[1-9][0-9]*$` or `^https?://[A-Za-z0-9.-]+(:[0-9]+)?/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+/pull/[1-9][0-9]*/?$` (GitHub Enterprise hosts included). It prints `PR_REF=<ref>` and `PR_TARGET=<identity>`. Identity: a bare number → `#13`; a URL → `<host>/<owner>/<repo>#13`. `13` and its URL therefore count as different targets: a needless fresh start, never a wrong target. Making them equal would need `gh` on every Close out (a network call). The owner listed PR normalization under discretion, but the allowlist part goes beyond "identity". The planner should confirm it fits the scope-discipline rule (it reproduces as command execution, the same as SA-01).
   - **RESOLVED (2026-11-29): INCLUDED (68-03 helper, 68-06 prose), with an owner decision that overrides the identity recommendation above.** A PR number and a web address for the SAME repository's PR are the same review target (D-04 as written): a same-repository `/pull/<n>` address has the identity `<n>`. "Same repository" is decided locally from the `origin` remote (`git remote get-url origin`; host, owner and repository name compared ignoring case, the repo name added by a follow-up owner ruling the same day), with no network call and no `gh`, so the concern above about needing `gh` on every Close out does not arise. An address for a different repository, or any address when the remote cannot be parsed, keeps the distinct identity `<host>/<owner>/<repo>#<n>` and is never treated as the local PR. Tab addresses (`.../pull/13/files`, `.../pull/13/commits`, trailing `/`, `?query`, `#fragment`) are accepted and trimmed to `.../pull/13`; the trimmed-off part is validated too, and the printed `PR_REF` stays an allowlisted literal. The helper prints `PR_REF=` and `PR_TARGET=`. The README no longer advises using one form.

3. **Upgrade impact of strict D-09 (OQ-3)**
   - What we know: 2.15.0 states carry no branch name and a free-form `diff_range`, so every in-flight default/PR/range review is set aside on the first `/review` after upgrading, and `--finalize` on it is refused with no way to close it in 2.16.
   - Recommendation: keep the locked strict rule. Make the refusal text say plainly that this progress was saved by an earlier version, that it is kept at `<archive path>` after `/review`, and that the review restarts at pass 1. Put it in the README "Changes after 2.15.0" list. Raise it once with the owner at the plan checkpoint as a product consequence, not as a question about re-opening D-09.
   - **RESOLVED (2026-11-29): D-09 kept strict.** Plain-language notice and refusal wording (68-05) and a README upgrade note (68-10). The notice and the README also say that open findings in the archived progress are not carried forward and that a default review's pass 1 covers only uncommitted changes, with `/review <start>..HEAD` to re-review committed work.

4. **Scope of the `00-scope-all.md` `$NARROW` fresh-shell reads (Pattern 4, last paragraph)**
   - Recommendation: include it. It reproduces as a wrong review set (narrowed `--all` reviews the whole tree), it sits in the same file as the locked R6 repair, and the fix is the same printed-literal move.
   - **RESOLVED (2026-11-29): INCLUDED, in 68-07.** The narrow guard prints `NARROW=`, and the selection fences and the state-key fence bind that printed literal.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| python3 | helpers, tests | ✓ | 3.14.5 (CI 3.14) | — |
| pytest | suite | ✓ | 9.0.3 | — |
| git (full history incl. tag `v2.15` → `d5acc1993a66…`) | `git show d5acc19:` materializers | ✓ | 2.55.0 | — |
| /bin/bash | fence execution in tests | ✓ | 3.2.57 | — |
| /bin/zsh | `test_scope_args.py` runs the normalizer under both shells | ✓ | 5.9 | skipped automatically if absent |
| gh | not needed offline (PR fixtures stub or skip `gh`) | ✓ | 2.86.0 | — |

**Missing dependencies with no fallback:** none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | unittest-style classes collected by pytest 9.0.3 |
| Config file | none (CI invocation in `.github/workflows/offline-suite.yml`) |
| Quick run command | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_bind.py plugins/vibe-check/scripts/test_scope_bind_prose.py plugins/vibe-check/scripts/test_pasted_name_guard.py plugins/vibe-check/scripts/test_review_archive.py plugins/vibe-check/scripts/test_statepath.py plugins/vibe-check/scripts/test_scope_args.py` |
| Full suite command | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` (4521 collected today; ~11–18 min) |
| Stdlib gate | `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` |
| Replay | `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/replay-68.md` → expect 170 compared / 0 differing (score.py untouched) |

Run from the repo root, with bare `pytest`. Run any shell under `bash -s`. No new test may skip on Linux (CI left-out guard, `.github/ci-left-out-tests.txt`).

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| BIND-01 | d5acc19 fence silently picks one of two `01-setup` (repro, old side green) | fence repro | `pytest -q plugins/vibe-check/scripts/test_scope_bind_prose.py -k repro_sa01` | ❌ Wave 0 |
| BIND-01 | Duplicate exact → refuse, list both paths, suggest range/rename, no `PHASE_DIR=` | unit + fence | `pytest -q …/test_scope_bind.py -k duplicate` | ❌ Wave 0 |
| BIND-01 | Ambiguous prefix (`01`, `02`) → list with location, "retry with the full folder name" | unit + fence | `… -k prefix` | ❌ Wave 0 |
| BIND-01 | `phases`, `milestones`, `v1-phases`, and prefix `v1` refused (old side accepts all four) | repro + unit | `… -k container` | ❌ Wave 0 |
| BIND-01 | Refusal happens before any state read (planted unreadable state; AST no-`open` lock; mutant) | lock + mutant | `… -k before_state` | ❌ Wave 0 |
| BIND-02 | Unique phase resolves flat and milestone-nested (two fixtures), same `PHASE_ID`, same state key | fence | `… -k both_layouts` | ❌ Wave 0 |
| BIND-02 | Differential vs d5acc19 over a layout grid: only listed cases differ (duplicates, containers, prefix-to-container, phase subfolders, non-`-phases` milestone dirs) | differential | `… -k only_intended_lookup` | ❌ Wave 0 |
| BIND-02 | WR-01 sentence replaced in 05-state.md (and README bullet), mutant restores it | prose lock | `… -k wr01` | ❌ Wave 0 |
| BIND-03 | `--all` narrow-A / narrow-B / whole tree: d5acc19 fence gives one key in a fresh shell (repro); candidate gives three; Close out of narrow-A after a whole-tree run reads narrow-A's state | journey | `… -k all_narrow` | ❌ Wave 0 |
| BIND-03 | `feat/a` vs `feat-a`: old resumes as pass 2 (repro); new sets aside + pass 1; Close out on the other refuses; D-16 clear | journey | `… -k branch_collision` | ❌ Wave 0 |
| BIND-03 | PR #12 → PR #13, PR → range, default → range on one branch, repo `02` × branch `code-review` vs GSD `02-code-review`: repro on old, set-aside / refuse on new, D-16 clear | journey | `… -k target_kinds` | ❌ Wave 0 |
| BIND-03 | Same range text after both branches moved resumes (D-06); `..` vs `...` differ; the resumed pass still reviews the full current range | journey | `… -k range_identity` | ❌ Wave 0 |
| BIND-03 | Legacy state (no `target`): GSD proven → adopt; default/PR/range/all → set aside on review, refuse on finalize; bytes preserved in `.superseded-` | journey | `… -k legacy` | ❌ Wave 0 |
| BIND-03 | `supersede` no-clobber, `-N` suffixes, does not make `_closed_under_current` true | unit | `pytest -q …/test_review_archive.py -k supersede` | ❌ Wave 0 (file exists) |
| BIND-03 | `future-schema.json` accepts root `target`, archive-compat unchanged, `_rollback.phase68_added` present; `record-decisions` keeps `target` | schema | `pytest -q …/test_state_shape.py …/test_carry_state.py -k target` | ❌ Wave 0 (files exist) |
| 999.48 | d5acc19 range fences execute `$(…)`/backtick/quote-break payloads (repro, marker created) | fence repro | `… -k repro_999_48` | ❌ Wave 0 |
| 999.48 | Allowlist grid (D-10 accept/refuse incl. reflog, leading `-`, one-sided, `....`, newline/heredoc-delimiter) + D-11 text; nothing runs on refusal | unit + fence | `… -k range_allowlist` | ❌ Wave 0 |
| 999.48 | Every `<range>` site in `phases/` is quoted and names the printed literal; mutant unquotes one | prose lock | `… -k range_sites` | ❌ Wave 0 |
| (all) | Mutants: drop duplicate count, drop container rule, drop prefix ambiguity, accept `@`, drop leading-`-` check, compare slug not branch, ignore kind, archive with `.archived-`, skip target-check on finalize, `${NARROW:-}` restored → each trips its named test | mutation | `pytest -q … -k mutant` | ❌ Wave 0 |
| (all) | Stdlib gate + count pin 37 | gate | `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check && pytest -q .github/scripts/test_stdlib_only.py` | ✅ (pin edit) |

### Sampling Rate
- **Per task commit:** quick run command above, plus any existing module the task touched (`test_cross_call_vars.py`, `test_scope_trust_prose.py`, `test_closeout_fresh.py -k only_intended`).
- **Per wave merge:** full suite.
- **Phase gate:** full suite + stdlib gate + replay vs `d5acc19`, recorded in `68-REPLAY.md` with the intended-difference list (Phase 67 format). Live checks are carried to Phase 71 as in Phase 67, unless the owner says otherwise.

### Wave 0 Gaps
- [ ] `plugins/vibe-check/scripts/scope_bind.py`: contract skeleton (subcommands answer as 2.15.0 would, or refuse "not implemented"), so the RED tests run against something
- [ ] `plugins/vibe-check/scripts/test_scope_bind.py`: unit grid, AST locks (no `open` in `phase`, imports allowlist), mutants
- [ ] `plugins/vibe-check/scripts/test_scope_bind_prose.py`: d5acc19 materializer (00-scope.md, 00-scope-all.md, 05-state.md, 05-state-all.md, 45-persist.md, statepath.py, review_archive.py) with a blob-identity test; repro grid (old side green); candidate journeys (RED)
- [ ] Layout fixture helper: flat, nested, duplicate, container, prefix-ambiguous, subfolder-in-phase
- [ ] `.github/scripts/test_stdlib_only.py` pin 36 → 37 (with the file `git add`ed)

## Security Domain

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | partial | The saved-progress owner check (target identity) stops one review's decisions from closing another's findings |
| V5 Input Validation | **yes** | Allowlists for range (D-10), PR ref (OQ-2), phase id (existing sandbox + structural lookup), narrow (existing); values cross into shells only as validated printed literals in double quotes or through quoted heredocs |
| V6 Cryptography | no | (SHA-1 in `statepath` is a key digest, not security; unchanged) |
| V12 Files/Resources | yes | No-clobber archive; containment guard on the phase dir; no following of symlinked phase dirs |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Command substitution via typed range or PR URL (`$(…)`, backticks, quote break, newline) | Elevation / Tampering | Quoted-heredoc hand-off to an allowlisting helper; printed literal re-used only inside double quotes |
| Option injection (`-x..main`, `--output=…`) | Tampering | Refuse an endpoint starting with `-`; `--end-of-options` where git supports it (scope_trust already uses it) |
| Planted or committed state naming a different owner, with a crafted owner string | Spoofing / Info disclosure | Validate the stored target against the kind's allowlist before display; never echo an invalid value; set aside or refuse |
| Malicious folder names in `.planning/` (newlines forging `PHASE_DIR=` lines) | Tampering | Helper counts with `os.scandir` (no newline splitting); the existing printed-name guard is kept; candidate list printed with unprintable names masked, on stderr only |
| Same-named phase used to close another phase's findings | Repudiation / Tampering | Duplicate refusal (D-01) before any state read |

## Sources

### Primary (HIGH confidence)
- Codebase, read in this session: `phases/review/00-scope.md`, `00-scope-all.md`, `05-state.md`, `05-state-all.md`, `45-persist.md`, `45-persist-all.md`, `03-estimate-gate.md`, `07-first-run.md`, `phases/shared/90-finalize.md`, `commands/review.md`; `scripts/statepath.py`, `review_archive.py`, `scope_trust.py`, `carry_state.py`, `state_shape.py`, `fixtures/future-schema.json`; tests `test_pasted_name_guard.py`, `test_cross_call_vars.py`, `test_scope_args.py`, `test_closeout_fresh.py`, `test_scope_trust.py`
- `git diff d5acc19 HEAD` on the key files; `git show d5acc19:plugins/vibe-check/phases/review/45-persist.md`
- Executed reproductions (scratch layout; `statepath.py` CLI) in this session
- GSD plugin source: `bin/lib/milestone.cjs:244`, `bin/lib/verify.cjs:419,445`, `bin/lib/init.cjs:530` (archive layout `milestones/<version>-phases`)
- `.planning/phases/67-trusted-incremental-scope/67-REVIEW.md` (SA-01), `67-REPLAY.md`, `67-VALIDATION.md`, `67-01-PLAN.md` (d5acc19 materializer convention)
- `.github/workflows/offline-suite.yml`, `.github/scripts/test_stdlib_only.py`

### Secondary (MEDIUM confidence)
- GNU Bash manual, Here Documents (quoted delimiter suppresses expansion): https://www.gnu.org/software/bash/manual/bash.html#Here-Documents [CITED; standard POSIX behaviour, not re-fetched this session]

### Tertiary (LOW confidence)
- How the live model substitutes `$ARGUMENTS` / `<range>` into fences (A1); not observable offline

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH. No new packages; versions probed.
- Architecture: HIGH for the helper/record/archive design (follows existing single-writer and printed-literal patterns); MEDIUM for OQ-1 placement (depends on live-model behaviour).
- Pitfalls: HIGH. Each is tied to a file and line read or run in this session.

**Research date:** 2026-11-29
**Valid until:** 2026-12-29 (internal codebase; stable unless phases 69–71 land first and touch the same fences)

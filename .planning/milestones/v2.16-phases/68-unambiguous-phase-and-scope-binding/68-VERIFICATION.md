---
phase: 68-unambiguous-phase-and-scope-binding
verified: 2026-11-30T04:25:00Z
verified_commit: 9ee54fc8
status: human_needed
score: 15/15 must-haves verified offline (live behaviour not run)
has_blocking_gaps: false
overrides_applied: 0
evidence_classes:
  offline: verified (full suite 5317 passed / 3 known skips and targeted modules re-run on 9ee54fc8, independent hand reproduction through the live fences and the literal 2.15.0 fences, 14 verifier-written mutants all tripped, scorer replay 170/0, stdlib gate 37)
  live: pending (not run; needs an owner-approved bounded proposal; Phase 71 owns it)
human_verification:
  - test: "In a real session, run a GSD phase review, a range review, a PR review and a narrowed `--all` review whose typed text holds shell text (for example `main..$(touch X)`), and one with an ordinary value."
    expected: "The model puts the typed text only on the here-document line of each check fence, keeps that line and the terminator at the start of the line, and stops when a check fence prints nothing. For a typed `--all` narrow it never continues as a whole-tree review."
    why_human: "The fences are instructions the model follows. Offline tests run the fences as written; they cannot show a live model fills them as written. 68-REPLAY.md section 7 item 1. Paid run, not approved."
  - test: "Follow one range review and one PR review from Phase 0 to Phase 4.5."
    expected: "Every later command uses the printed `RANGE=`, `PR_REF=`, `NARROW=` and `PHASE_ID=` values, and the saved-progress owner is the `PR_TARGET=` value, not `PR_REF=`."
    why_human: "Printed-literal substitution is model behaviour. 68-REPLAY.md section 7 item 2."
  - test: "Run a default, PR, range, GSD and `--all` review, then run each again."
    expected: "The owner check runs before the state is read and the owner record runs after the state write on every route; the second run of the same review resumes (`TARGET=match`) with no archive notice."
    why_human: "If the model skips the record step, the next run archives valid progress. Only a live run shows it holds. 68-REPLAY.md section 7 item 3."
  - test: "On one branch, review PR 12, then run `/review 13`, then `/review 12 --finalize`."
    expected: "The archive notice (including the sentence that open findings are not carried forward) and the Close out refusal (owner named, both commands named) read correctly, and no report is written on the refusal."
    why_human: "Message clarity and the stop before Finalize are user-facing behaviour. 68-REPLAY.md section 7 item 4."
  - test: "Run `/review --all 'src/**/*.ts'`."
    expected: "The narrow goes on the here-document line without its quotes; a line pasted with quotes is refused, never bound."
    why_human: "Model behaviour. 68-REPLAY.md section 7 item 5."
  - test: "In a GSD project run `/review 01`, `/review 12` and `/review 01-setup`."
    expected: "Record what the user sees for a digits-only argument (it goes to PR mode today, as on 2.15.0; a leading zero is refused by the PR check) and confirm the full folder name reaches the phase lookup."
    why_human: "Owner ruling SA-01: carried to backlog 999.50 and this live list. Routing between PR mode and GSD mode is decided by the model from the prose. 68-REPLAY.md section 7 item 6."
  - test: "Review a PR by number, then by this repository's web address; repeat in a clone whose `origin` is a fork."
    expected: "The two forms resume and close out as one review in the normal clone; record the outcome in the fork clone (known residual)."
    why_human: "Needs a real remote and `gh`. 68-REPLAY.md section 7 item 7 and section 8 residual 2."
  - test: "From the fix-loop card choose Close out, and separately a Rerun that carries close out; also the no-findings close-out. Do it on a default review with every fix committed and on a GSD phase review."
    expected: "The typed-arguments line holds `${original_args} --finalize` (or `--close-out-after-rerun`) written out; Phase 0 prints `FINALIZE_MODE=1` (or `CLOSE_OUT_AFTER_RERUN=1`) and Finalize runs instead of one more review pass."
    why_human: "Code-review fix WR-01 is a prose instruction for a model-made re-entry. 68-REPLAY.md section 7 item 8."
---

# Phase 68: Unambiguous phase and scope binding — Verification Report

**Phase goal:** An ambiguous phase name or a colliding scope key cannot cause a review or Close out to target the wrong phase or the wrong saved state.
**Verified:** 2026-11-30 on `9ee54fc8` (branch `feat/v2.16-phase-68`; phase base `fb0d9dc7`; 2.15.0 = `d5acc19`)
**Status:** human_needed
**Re-verification:** No — initial verification

## Verdict in plain terms

- **The repairs work offline.** I reproduced each wrong-target case on the literal 2.15.0 instructions by hand, then ran the same case through the current instructions in throwaway repositories, separately from the phase's own tests. Every case now stops, archives or binds its own file as the decisions say.
- **The guards are real.** I wrote 14 mutants of my own (6 in the helper, 8 in the instruction files) and ran the phase's tests against each in a scratch clone. All 14 failed the tests.
- **No blocking gap.** All three success criteria and the 999.48 fold-in hold on the code.
- **Live evidence is pending.** The instructions are followed by the model in a real session. That was not run, so the status is `human_needed`, not `passed`. Phase 71 owns the eight live checks.

## Evidence classes (recorded separately)

| Class | Status | What it rests on |
|-------|--------|------------------|
| Offline | Verified | full offline suite re-run once on `9ee54fc8` (5317 passed, 3 known macOS skips, exit 0); 13 phase modules re-run separately (1239 passed, 2406 subtests, exit 0); hand runs through the live fences under bash and zsh; 14 verifier mutants tripped; scorer replay vs `d5acc19` 170 compared / 0 differing; stdlib gate 37 files, no third-party import |
| Live | Pending, not passed | Nothing was run in a real session. Eight items in `68-REPLAY.md` section 7, owned by Phase 71 |

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | SC 1: the 999.39 reproduction is a fixture that fails on 2.15.0 code | VERIFIED | `Repro999_39` (5 tests) runs files materialized from `d5acc19` with a blob-identity test. Hand run of the literal `d5acc19` fence on my own layout: two `01-setup` folders gave `PHASE_DIR=.planning/phases/01-setup`, rc 0; `phases`, `milestones`, `v1-phases` each resolved, rc 0; ambiguous `01` printed an empty `PHASE_DIR=`, rc 0; `x$(touch PWNED_OLD)` created the marker file |
| 2 | SC 1: duplicate exact or prefix matches stop and list the candidates | VERIFIED | Live `00-scope.md` fence, bash and zsh: `01-setup` in two folders gave rc 1, both paths with locations, range-or-rename advice, no `PHASE_DIR=`. `01` matching `01-auth` and `01-setup` gave rc 1, three paths listed, "Retry with the full folder name, for example 01-auth or 01-setup." Same full name in two archives via prefix `03` gave the duplicate refusal (D-01 over D-02) |
| 3 | SC 1: container names are refused even when unique | VERIFIED | `phases`, `milestones`, `v1-phases`, `x-phases` each rc 1 with the "folder that holds phases" message; prefix `v1` no longer reaches `v1-phases` (not found, available names listed). `scope_bind.py` lines 245-247, 309-310: the rule runs before any directory listing |
| 4 | SC 1 / BIND-01: every lookup refusal happens before any review state is read | VERIFIED | Refusals above were produced with the phase's state file planted and set to mode 000; file untouched. The `phase` path in `scope_bind.py` (lines 234-337) opens no file and names no `.turingmind` path; the lookup is in Phase 0, the first state access is Phase 0.5. Fence set to fail open (my mutant M12) trips `test_before_state_fence_refuses_with_unreadable_state` |
| 5 | SC 2: unique phases resolve in both layouts | VERIFIED | Flat: `02` and `02-db` gave `.planning/phases/02-db`. Nested only (no `.planning/phases`): `02`, `02-code-review`, `1` (not `10-foo`), `10` each resolved under `.planning/milestones/v1.0-phases/`, same `PHASE_ID=` as the folder name. `OnlyIntendedLookup` 8 must-not-differ rows vs `d5acc19` pass |
| 6 | SC 2: the `05-state.md` isolation sentence claims only what is enforced | VERIFIED | Line 16 now reads "same-named or ambiguous phases are refused at lookup (Phase 0), so a GSD state file is bound to one uniquely resolved folder name". The old sentence "two GSD phases never share one state file" is absent from `plugins/vibe-check` and `README.md`. Restoring it (my mutant M10) fails the lock |
| 7 | SC 3: narrowed `--all` has a recorded outcome (repaired) through resume and Close out | VERIFIED | Literal `d5acc19` key fence in a fresh shell bound `5a34f41c4909.json` whatever the narrow. Live fences: whole tree, `src/api`, `src/web`, `whole-tree` gave four different keys; each scope's Close out answered `TARGET=match` on its own file with its own narrow as owner. Restoring `${NARROW:-}` (M7) and dropping the `--all` owner check (M13) both trip tests |
| 8 | SC 3: `feat/a` vs `feat-a` has a recorded outcome (repaired) | VERIFIED | Both branches still print the same `STATE_FILE=` (key unchanged). Progress stamped on `feat/a`: Close out on `feat-a` gave rc 1, "Saved progress belongs to branch feat/a, not branch feat-a…" naming both commands, state byte-identical; a review on `feat-a` archived it as `.superseded-2026-11-29` (bytes identical) and reported `TARGET=set-aside`; `feat/a` itself resumed with `TARGET=match` |
| 9 | SC 3: distinct PR / range / default identities have a recorded outcome (repaired) | VERIFIED | Progress stamped as PR 12 on `main`: Close out as PR 13, range `main..feat`, default, GSD `02-x` and another repository's PR 12 each refused naming PR 12 and both commands; state untouched after five refusals; PR 12 Close out matched; a PR 13 review archived it. `target-stamp` refused to overwrite a different owner. PR number and this repository's web address (any case, tab address) share identity `13`; another repository or no readable remote gets `<host>/<owner>/<repo>#<n>` |
| 10 | SC 3: no state-format migration; existing state and archives preserved | VERIFIED | `statepath.py`, `state_shape.py`, `carry_state.py`, `finalize_inputs.py`, `score.py`, `archive-compat-schema.json` byte-identical to `fb0d9dc7` (`git diff --quiet` rc 0). Only schema change: optional root `target` in `future-schema.json` with `_rollback.phase68_added`. Planted `.archived-2026-01-01` and `.migrated-format-53` files survived the journeys unchanged. Three set-asides on one day gave `-2`, `-3` names, each with its own bytes (no clobber). `OnlyIntendedStateBinding` (78 cases): default, PR, range and GSD keys equal to 2.15.0 |
| 11 | 999.48: typed range text is allowlisted before any shell use | VERIFIED | `scope_bind.py range`: 4 example forms accepted and printed back unchanged; 13 bad forms refused (one-sided, reflog, leading `-`, four dots, second separator, `$(…)`, `;`, space, quote, `HEAD:path`, line break) with the fixed message that shows the examples and the reflog sentence and never echoes the input. Through the live fence under bash and zsh, three payloads ran nothing (no marker file). Every `<range>` and `<pr-ref>` site in `phases/` and `commands/` is quoted (23 sites, 5 files); the only bare `<ref>` text left is a JSON example in prose. The same here-document entry is used for typed arguments, PR reference, phase id and `--all` narrow (6 openers, all quoted) |
| 12 | D-08 / D-16: every Close out refusal is clearable by the commands it names | VERIFIED | Hand run: after the refusal on `feat-a`, the named "run /review" step archived the file and the next Close out answered `TARGET=new`; the named owner step (`/review 12 --finalize`) answered `TARGET=match`. `RefusalClears` passes; removing the Close out refusal (M5) and making the owner fence answer match (M8) trip tests |
| 13 | D-09: saved progress with no recorded owner is never guessed | VERIFIED | Unstamped file: Close out as default, PR and range each refused with the earlier-version wording and one clearing command. GSD `02-code-review` in repo `r` gave `TARGET=adopt`; GSD id `r-code-review` (could be a repo-branch key) was not adopted. An invalid stored owner (`x$(touch P)`) and a broken JSON file were refused on Close out without echoing the value and without touching the file. Adopting every legacy file (M6) trips tests |
| 14 | Guards are not decorative | VERIFIED | 14 verifier-written mutants in a scratch clone, each a single-anchor change, all tripped: duplicate picks first; container rule off; `@{}` allowed in a range; owner compare ignores value; Close out never refuses; any legacy file adopted; `${NARROW:-}` restored; owner fence answers match; range here-document unquoted; old isolation sentence restored; stamp fence a no-op; lookup fence fails open; `--all` owner check dropped; PR fence remote emptied. The phase's own 87 mutant tests also pass |
| 15 | Records: owner rulings recorded; live checks pending, not passed | VERIFIED | WR-03 fixed (`:whole-tree` token in `05-state-all.md`; a typed `:whole-tree` narrow is refused by the guard; narrow `whole-tree` and the whole tree bind different files). SA-01 and IN-01/02/04/05/06 are in ROADMAP backlog 999.50; SA-01 is also `68-REPLAY.md` section 7 item 6. SA-02 and SA-03 are `68-REPLAY.md` section 8 residuals 3 and 4. `68-REPLAY.md` section 7 and `68-VALIDATION.md` list the live rows as "PENDING" / "not run"; nothing is marked passed |

**Score:** 15/15 truths verified offline

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `plugins/vibe-check/scripts/scope_bind.py` | `phase`, `range`, `pr`, `target-check`, `target-stamp` | VERIFIED | 733 lines, all five subcommands implemented and called from the instruction files; no stub left |
| `plugins/vibe-check/phases/review/00-scope.md` | lookup, range and PR check fences; quoted sites | VERIFIED | Fences call `scope_bind.py phase` / `range` / `pr`; ran as extracted under bash and zsh |
| `plugins/vibe-check/phases/review/00-scope-all.md` | narrow guard prints `NARROW=`; later fences bind the literal | VERIFIED | Guard refuses quotes, `..`, leading `-`, pathspec magic, shell text; prints `NARROW=` for valid values |
| `plugins/vibe-check/phases/review/05-state.md` | corrected sentence; owner-check fence after migration | VERIFIED | Sentence present; fence present and ran |
| `plugins/vibe-check/phases/review/05-state-all.md` | key fence takes the printed narrow; `--all` owner check | VERIFIED | `SCOPE_TOKEN` line and `--kind all` check present and ran |
| `plugins/vibe-check/phases/review/45-persist.md` | `target-stamp` fence, single writer | VERIFIED | Fence present and ran; refuses a different owner |
| `plugins/vibe-check/phases/shared/90-finalize.md`, `commands/review.md`, `commands/deep-review.md` | Close out stops before Finalize on an owner-check stop | VERIFIED | Sentence present in all three |
| `plugins/vibe-check/scripts/review_archive.py` | `SUPERSEDED_INFIX`, `superseded_base` | VERIFIED | Present; used in-process by `target_check` |
| `plugins/vibe-check/scripts/fixtures/future-schema.json` | optional root `target`; rollback note | VERIFIED | `root_optional` holds `target`; `phase68_added` present |
| `plugins/vibe-check/scripts/test_scope_bind.py` | unit grid, locks, mutants | VERIFIED | 2490 lines, 30 mutant tests |
| `plugins/vibe-check/scripts/test_scope_bind_prose.py` | 2.15.0 reproductions, journeys, differentials | VERIFIED | 4799 lines, 17 reproduction tests, 57 mutant tests |
| `README.md` | Phase 68 notes and upgrade note | VERIFIED | Lines 38-48: lookup refusals, saved-progress owner, `feat/a` / `feat-a` share one file, narrowed `--all`, upgrade consequence |
| `68-REPLAY.md`, `68-VALIDATION.md`, ROADMAP notes | evidence and intended-difference record | VERIFIED | Present; "Repaired in Phase 68" notes on 999.39, 999.45, 999.48; 999.50 added |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|----|--------|---------|
| `00-scope.md` mode 4 | `scope_bind.py phase` | quoted here-document, one argv value, `else exit 1` | WIRED | Ran; refusal reaches the user and stops the fence |
| `00-scope.md` mode 3 | `scope_bind.py range` | quoted here-document, `|| exit 1`, prints `RANGE=` | WIRED | Ran; later sites use `"<range>"` |
| `00-scope.md` mode 2 | `scope_bind.py pr` | here-document plus `git remote get-url origin` | WIRED | Prints `PR_REF=` and `PR_TARGET=`; emptying the remote (M14) trips a test |
| `00-scope-all.md` guard | `05-state-all.md` key fence | printed `NARROW=` literal as `"<narrow>"` | WIRED | Three narrows, three keys |
| `05-state.md` / `05-state-all.md` | `scope_bind.py target-check` | fence after migration, before the state parse; `--finalize` takes the printed literal | WIRED | A placeholder left for `<finalize-mode>` is refused (rc 1), so a Close out is never treated as a review |
| `45-persist.md` | `scope_bind.py target-stamp` | own call after the state write | WIRED | Written, then `unchanged` / refused |
| `scope_bind.target_check` | `review_archive.archive` | sibling import, no second move routine | WIRED | No-clobber names observed |
| Finalize spines | Phase 0.5 owner check | stop before reading `90-finalize.md` | WIRED (prose) | Whether the model obeys is a live check |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Phase tests pass on HEAD | `pytest -q -p no:cacheprovider -rs` on 13 modules (`test_scope_bind`, `test_scope_bind_prose`, `test_scope_args`, `test_pasted_name_guard`, `test_statepath`, `test_review_archive`, `test_state_shape`, `test_carry_state`, `test_cross_call_vars`, `test_scope_trust_prose`, `test_diff_ranges`, `test_worktree_snap`, `test_stdlib_only`) | 1239 passed, 2406 subtests, exit 0, 317 s | PASS |
| Scorer unchanged vs 2.15.0 | `replay.py diff --base rev:d5acc19` | 170 compared, 0 differing | PASS |
| Stdlib-only gate | `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` | 37 files, no third-party import | PASS |
| Untouched helpers | `git diff --quiet fb0d9dc7 HEAD -- statepath.py state_shape.py finalize_inputs.py carry_state.py score.py archive-compat-schema.json` | rc 0 | PASS |
| Full offline suite | `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` | 5317 passed, 3 skipped (the known macOS non-UTF-8 folder-name skips: `test_closeout_fresh.py:1630`, `:1638`, `test_scope_trust.py:1204`), 8625 subtests, exit 0, 898 s; run once by the verifier on `9ee54fc8` | PASS |

### Probe Execution

Step 7c: no `scripts/*/tests/probe-*.sh` probes are declared by this phase. Not applicable.

### Requirements Coverage

| Requirement | Source plans | Description | Status | Evidence |
|-------------|--------------|-------------|--------|----------|
| BIND-01 | 68-01, 68-02, 68-10 | Ambiguous exact or prefix matches and container names rejected; candidates shown; before state is accessed | SATISFIED (offline) | Truths 1-4 |
| BIND-02 | 68-01, 68-02, 68-10 | Unique phases resolve in both layouts; isolation claim corrected | SATISFIED (offline) | Truths 5-6 |
| BIND-03 | 68-03 to 68-10 | Narrowed `--all`, colliding branches, PR/range identities each have an evidence-backed outcome through resume and Close out; no migration | SATISFIED (offline) | Truths 7-13 |

Every requirement ID the ROADMAP maps to Phase 68 appears in a plan's `requirements` field. No orphaned requirement. `REQUIREMENTS.md` still shows the three as unchecked / "Pending", and the ROADMAP phase line is unchecked; that is the orchestrator's close-out bookkeeping, not a gap.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | — | No `TBD`, `FIXME` or `XXX` in any file the phase changed | — | — |
| `00-scope.md` | 58, 103 | A digits-only argument matches PR mode before GSD mode, so the D-02 example `01` is refused by the PR check, and `/review 12` in a GSD project reviews PR 12 | Info | Same as 2.15.0. Owner ruling SA-01: backlog 999.50 and the Phase 71 live list. Not re-opened here |
| `05-state.md`, `45-persist.md` | 54, 72 | The default review reads the branch from git in three separate fences | Info | A branch switch mid-review mislabels the owner. Carried: 999.50 IN-01 |

### Things the next step should know (not gaps)

1. **`68-REPLAY.md` sections 1-5 were recorded on `dd4428f7`**, before the six code-review fixes. I re-ran the replay, the stdlib gate and the 13 phase modules on `9ee54fc8`; they agree with the record.
2. **The Phase 71 section of the ROADMAP has no plan yet.** The eight live checks live only in `68-REPLAY.md` section 7 (and SA-01 in 999.50). Phase 71 planning must pull them in.
3. **Linux CI has not run on this branch** (nothing pushed). The Linux skip set is expected unchanged (no new skip markers in the diff) but is unconfirmed.
4. **`68-REVIEW-FIX.md` reports 5 unnamed failures in a linked worktree** at the same commit, attributed to the worktree lacking local data. My own main-checkout run of the full suite at the same commit had no failure (5317 passed), which matches the orchestrator's run.
5. **Upgrade consequence (owner-accepted, in the README):** default, PR, range and `--all` reviews in progress under 2.15.0 are archived on the next review and cannot be closed out until reviewed again.

### Human Verification Required

Eight live checks, all owned by Phase 71 and none approved to run yet. They are listed in the frontmatter with what to do and what to expect. In short:

1. Typed text goes only on the here-document line; a silent check fence stops the run.
2. Printed `RANGE=`, `PR_REF=`, `NARROW=`, `PHASE_ID=` values are used later; the owner is `PR_TARGET=`.
3. The owner check and the owner record run on every route; a second run resumes.
4. The archive notice and the Close out refusal read correctly; no report on a refusal.
5. A quoted `--all` narrow is entered without its quotes.
6. Digits-only arguments in a GSD project (`/review 01`, `/review 12`): record what the user sees (SA-01).
7. PR by number and by web address is one review; record the fork-clone outcome.
8. Fix-loop Close out and Rerun re-entries set the Finalize / close-out flags.

### Gaps Summary

No gaps. Every success criterion and all three requirements hold on the code at `9ee54fc8`, by tests and by independent hand runs. The status is `human_needed` only because the live checks have not been run.

---

_Verified: 2026-11-30_
_Verifier: Claude (bm-verifier)_

# Phase 67: Trusted incremental scope - Research

**Researched:** 2026-11-19
**Domain:** vibe-check review orchestration (prose phase files + stdlib Python helpers + real-git fixtures)
**Confidence:** HIGH (every claim below is from this repo at `feat/v2.16-phase-67` = `a2f86b71`, from `d5acc19` via `git show`, or from a local git 2.55 probe; no external libraries involved)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### How trust is established
- **D-01:** After each pass is persisted, the plugin also records the reviewed commit in a private copy inside the repository's git directory (under `.git`, which commits, PRs and clones never carry). On resume, the saved `head_sha` is trusted only when it matches that private copy for the same review (same state key). Normal resumes on the same machine stay silent.
- **D-02:** No private copy, or one that does not match the saved `head_sha`, means the saved starting point is **unconfirmed**. Expected unconfirmed cases include a planted or committed state file, a fresh clone, a second machine, and a hand-edited `head_sha` (today's halt message tells owners to edit it by hand; that path now leads to the confirmation prompt, not silent trust).
- **D-03:** The Phase 60 CR-01 refusal of anything but a 40/64-hex commit id stays and still runs first. The new check sits on top of it and never replaces it. An ancestor check may be kept as an extra signal, but trust must not rest on it (a fixture must show HEAD passing `merge-base --is-ancestor`).

#### When the saved starting point is unconfirmed
- **D-04:** Stop and ask before any paid reviewer starts. The prompt shows the saved commit and what it would skip (commit and file counts between the wider start and the saved commit). It offers: (a) review from the wider start, (b) use the saved commit anyway, (c) stop.
- **D-05:** The wider start per mode is the mode's own pass-1 start: GSD phase uses the phase start commit, PR uses the PR base, range uses the range start. **Default mode** (no arguments) uses the branch point with the main branch (merge-base), named with its commit and file count.
- **D-06:** Choosing "use the saved commit anyway" writes the private copy, so later passes on this machine resume silently (asked once per unconfirmed state, not every pass). Choosing the wider start also leaves a trusted private copy once that pass persists.
- **D-07:** `--finalize` / Close out is unaffected. It reads the state file, not the diff, and must not gain this prompt.

#### Upgrading open reviews
- **D-08:** Reviews in progress before this release have no private copy. Their first post-upgrade pass gets the same confirmation prompt (D-04), worded for the upgrade case (e.g. "this review started before vibe-check could confirm its starting point"). There is no special "trust once" path that a planted file could imitate. No state-format migration.

#### Showing the range
- **D-09:** Every review output, pass 1 included, carries one line naming the effective range, e.g. `Reviewed: a1b2c3d..e4f5a6b + uncommitted changes (pass 3, since your last review)`. The "No new changes since pass N" stop message also names what it compared.
- **D-10:** When the range is not a normal trusted resume, the line appends a short reason, e.g. `(widened: saved starting point unconfirmed; you chose branch point with main)` or `(saved starting point confirmed by you)`.

### Claude's Discretion
- Private-copy location, file format and keying (including git worktrees via the common git dir) and its write timing relative to Phase 4.5 persist.
- Exact prompt and range-line wording within D-04/D-09/D-10, and short-sha length.
- Main-branch detection for D-05, and the edge where the default-mode branch point equals HEAD (e.g. reviewing on `main` itself). Pick a safe, clearly worded outcome; never silently fall back to the saved commit.
- Whether the range line also goes into the persisted pass entry (`diff_range` already exists; adding keys must respect `state_shape.py` / `future-schema.json`).

### Deferred Ideas (OUT OF SCOPE)
None. The discussion stayed within phase scope.

Also out of scope per the phase boundary: decision-identity redesign (999.31), general state-format migration, phase/scope-key binding (Phase 68), helper invocation hardening (Phase 69), sandboxing git config or the OS.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SCOPE-01 | Repository-controlled state cannot silently choose a narrower review base: a crafted valid commit ID in saved state, including the current HEAD, cannot hide a committed change from an incremental review. An ancestor check alone is insufficient; existing command-injection refusal is preserved. | Reproduced locally on the literal `d5acc19` helper (Finding R1). Bind point = `05-state.md:60-71`; single consumer = `30-collect-score.md:72` + `05-state.md:104-107`. New helper design (Pattern 1/2), private-copy location (Pattern 3), CR-01 kept first (Pattern 1), PR/range step-4 hazard (Pitfall 2). |
| SCOPE-02 | The user sees the effective review range for an incremental review, and a legitimate incremental resume still reviews only the new changes. | Render insertion points `40-render.md:72-79`, `:104-110`, `templates/output-format.md:14,188`; step-4 stop `05-state.md:107`; persist hook `45-persist.md:66`; fix-loop Rerun goes through persist (`50-fix-loop.md:225`) so it resumes silently (Pattern 4). |
</phase_requirements>

## Project Constraints (from CLAUDE.md / owner rules)

No `./CLAUDE.md` in the repo; no `.claude/skills` or `.agents/skills`. Owner-global rules and memory that bind this phase:

- **Security (absolute):** never pass untrusted input to `subprocess` without an allowlist or structured args; never log sensitive data; generic messages out. -> every git call in the new helper is an argv list; every sha is validated before use.
- **Release gates / GATE-07:** each repair needs a reproduction that fails on 2.15.0 (`d5acc19`) and a regression that passes on the candidate; unchanged-code controls pass on both; replay against 2.15.0 with intended differences named. Investigation-only leads close with documented non-reproduction.
- **GATE-08:** offline and live evidence recorded separately; no paid/live check without an owner-approved bounded proposal.
- **Scope discipline** (memory): add work only for a reproduced gate failure, data loss, silent finding loss, or broken required workflow. Observations outside SCOPE-01/02 go to the backlog, not into this phase.
- **Decorative guards** (memory): mutation-test every lock; for "same as version X" claims build a two-sided differential against the LITERAL old procedure (`git show d5acc19:...`).
- **Orchestrator fences under zsh** (memory): the Bash tool is zsh; tests and manual probes run fences as `bash -s`.
- **One branch/PR per phase**: work stays on `feat/v2.16-phase-67`.
- **Plugin house rules** (observed in code): helpers are stdlib-only and never raise on bad input; they print a fixed refusal reason and exit non-zero; prose fences print literals (`X=<value>`) that later Bash calls substitute, because a shell variable never survives into a separate Bash call; inline `python3 -c` carries `-I`; helpers run as `python3 "$VC_ROOT/scripts/x.py"`.
- **Plugin contract** `phases/shared/00-contract.md:9`: "WRITE only to `.turingmind/`". D-01 needs one write under `.git`; the contract and both spines (`commands/review.md:12`, `commands/deep-review.md:12`) must be amended, not silently violated (Pitfall 6).

## Summary

The 999.27 hole is narrow and fully located. Phase 0.5 step 2 (`plugins/vibe-check/phases/review/05-state.md:60-71`) binds `$LAST_REVIEWED_SHA` through `carry_state.py last-head-sha`, which only checks that the value is 40/64 lowercase hex (`carry_state.py:1190-1218`). That printed literal is the only base for the pass >= 2 range source (`30-collect-score.md:72`, `05-state.md:104-105`) and for the step-4 "No new changes since pass N" stop (`05-state.md:107`). I reproduced it on the literal `d5acc19` helper: a state file whose last `head_sha` is current HEAD is accepted (exit 0), `git diff --name-only <saved>` is empty while `git diff --name-only <base>` lists the committed file, and `merge-base --is-ancestor <saved> HEAD` passes. The existing test `test_diff_ranges.py::TestStateHeadShaFence::test_prints_the_validated_sha` already encodes this behaviour: it writes `head_sha = HEAD` and asserts the fence prints it. That test is the natural seed of the SC-1 fixture.

`carry_state.py` cannot host the fix. Its tests lock its import set to exactly `{json, os, sys}`, ban `subprocess`, `tempfile`, `shutil` and `pathlib`, and require every `open()` to be read-only (`test_carry_state.py:1008-1090`). The repair therefore belongs in a new stdlib helper (recommended name `scope_trust.py`). It imports `carry_state` for the unchanged CR-01 check, which runs first, then compares the validated sha with a private record under the per-worktree git dir, `git rev-parse --git-path vibe-check/scope-trust`. I verified on git 2.55 that this resolves to `.git/vibe-check/...` in the main worktree and to `.git/worktrees/<name>/vibe-check/...` in a linked worktree. That matches `.turingmind/` state, which is also per-worktree. Phase 4.5 persist writes the record after the state file, and the fix loop's Rerun goes back through persist, so it resumes silently. Finalize skips the bind entirely (`FINALIZE_MODE=1`), which satisfies D-07 unchanged.

The phase touches no scorer code. `replay.py diff --base rev:d5acc19` should stay at 170 runs compared and 0 differing, and the Finalize differential (`TestOnlyIntendedDifferences`) should stay byte-identical. The intended differences are all at the prose and fence level: the trust check and prompt in Phase 0.5, a range line on every report, a range in the step-4 stop message, and the private-copy write in Phase 4.5. Five existing test modules run the step-2 bind fence directly. They must seed a private copy or change their expectation, and the plan must list these as intended differences.

**Primary recommendation:** Add `scripts/scope_trust.py` (`check` / `wider` / `confirm` / `record` / `range-line`), wire it into `05-state.md` step 2 (replacing the bare `last-head-sha` fence while keeping its CR-01 halt text), `45-persist.md` (record after the state write), and `40-render.md` (range line). Rebind `LAST_REVIEWED_SHA=` to the chosen base so that `30-collect-score.md` and step 3 stay unchanged. Make PR and range routes explicitly non-narrowing in step 3/4.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| CR-01 sha-shape refusal | Helper (`carry_state.last_head_sha`, unchanged) | Prose fence (halt text) | Already the single validated read point; D-03 keeps it first |
| Trust decision (saved vs private copy) | New helper `scope_trust.py check` | — | Deterministic, testable; prose only branches on exit code |
| Private-copy write | New helper `scope_trust.py record` | Prose (45-persist call site, D-06 confirm path) | Atomic write and keying are not prose work |
| Wider-start computation and skip counts | New helper `scope_trust.py wider` | Prose (passes mode literals: `PHASE_START`, range start, PR base) | Git calls with fixed argv; counts must be exact |
| Owner prompt (D-04/D-08) | Prose (AskUserQuestion in 05-state step 2) | Helper supplies facts | Interactive tool lives only in the orchestrator |
| Effective base handoff to range source | Prose literal `LAST_REVIEWED_SHA=` | `30-collect-score.md:72` (unchanged) | Keeps the one-consumer contract and existing tests' needles |
| Range line text (D-09/D-10) | Helper `range-line` (fixed wording, slug reasons) | Prose render (40-render, step-4 stop) | Wording fixed and unit-testable; no free text on argv |
| Persisted range | `45-persist.md` `diff_range` value | — | Key already required, value unconstrained; no schema change |

## Standard Stack

No external packages. Everything is Python stdlib, git, and the existing plugin modules.

### Core
| Component | Version (verified) | Purpose | Why |
|---------|---------|---------|--------------|
| Python stdlib (`hashlib, json, os, subprocess, sys, tempfile`) | local 3.14.5; CI `python-version: '3.14'` | new helper | House rule: stdlib-only, enforced by `.github/scripts/stdlib_only.py` in CI |
| git | local 2.55.0; CI ubuntu-24.04 image | `rev-parse --git-path`, `merge-base`, `rev-list --count`, `diff --name-only -z` | Already required by every route |
| `carry_state.py` (import, read-only) | repo | CR-01 `last_head_sha` / `_commit_sha` | D-03: unchanged check, runs first |
| `gitfixture.py` | repo | temp repos with isolated git config | Test house helper (`helper_env`, `make_repo`) |
| pytest | 9.0.3 (local and CI pin) | test runner | `pytest -q -p no:cacheprovider ...` is the CI invocation |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| New `scope_trust.py` | Extend `carry_state.py last-head-sha` (CONTEXT's suggested spot) | Blocked: `TestImportSet.ALLOWED = {json, os, sys}`, `TestNoWritePath` bans subprocess/tempfile and write-mode `open`. Changing those locks weakens a deliberate "this module never writes or runs git" guarantee |
| Extend `worktree_snap.py` | — | Its docstring and `test_worktree_snap.py:720` assert "writes nothing to `.git`"; mixing in a `.git` write muddies that guarantee |
| `--git-common-dir` (shared) | `--git-path` (per-worktree) | Common dir lets two worktrees with the same state key (same `PHASE_ID`, or detached `<repo>-.json` with the same folder basename) overwrite each other's record. That produces spurious prompts. It fails safe, but it is noisy. Per-worktree matches `.turingmind/` locality |
| Persist the reason in a new pass key | Put the effective range in existing `diff_range` | A new key needs `future-schema.json` `pass_optional` + `_rollback` entry; `45-persist.md:47` says "Nothing else goes into the pass entry … anything worth saying belongs in the chat transcript" |

**Installation:** none.

## Package Legitimacy Audit

No external packages are installed by this phase. slopcheck was not run because there is nothing to check. All code is stdlib plus existing in-repo modules.

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---------|----------|-----|-----------|-------------|-----------|-------------|
| (none) | — | — | — | — | — | — |

**Packages removed:** none. **Packages flagged:** none.

## Key Findings (file:line evidence)

### R1. The 999.27 reproduction holds on the literal `d5acc19` helper [VERIFIED: local run]
Run under `bash -s` with `git show d5acc19:plugins/vibe-check/scripts/carry_state.py`:
```
rc=0 sha=b367135be593 head=b367135be593
incremental (vs saved): []
vs original base: [f.txt]
saved passes merge-base --is-ancestor
```
Repo shape: commit `base` (f.txt = `a`), commit `change` (f.txt += `INJECT`) = HEAD; state `{"passes":[{"pass_number":1,"head_sha":"<HEAD>","findings":[]}]}`. Both SC-1 and SC-2 shapes reproduce.

### R2. How Phase 0.5 binds and uses the base [VERIFIED: codebase]
- State key: `05-state.md:6-28`. GSD = `.turingmind/state/format-53/${PHASE_ID}.json`; default/PR/range = `.turingmind/state/format-53/<repo-basename>-<branch-slug>.json` (slug = `/`->`-`). Both fences refuse `$ ` `` ` `` `"` `\` and newlines in the name, and print `STATE_FILE=<literal>`. `statepath.py` (`resolve_current`) is the one rule (`statepath.py:1-73`, imports exactly `{hashlib, json, re, sys}`).
- Step 1 (`:52`): no state -> pass 1, `LAST_REVIEWED_SHA=null`.
- Step 2 (`:58-71`): `PASS_NUMBER = passes[-1].pass_number + 1`; the bind fence:
  - `FINALIZE_MODE=1` -> `:` (binds nothing). **D-07 is already satisfied structurally.**
  - else `LAST_REVIEWED_SHA=$(python3 "$VC_ROOT/scripts/carry_state.py" last-head-sha < "$STATE_FILE")` -> `printf 'LAST_REVIEWED_SHA=%s\n'`; on failure the halt line `Review halted — the state file's last-pass head_sha is not a commit sha; nothing was scored. Set that pass's head_sha …` + `exit 1`.
  - This exact halt text is pinned by `test_diff_ranges.py:1601-1607` (`HEAD_SHA_HALT`). Keep it byte-identical, or update the pin deliberately.
- Step 3 (`:104-105`): "Narrow diff to incremental: `$LAST_REVIEWED_SHA..HEAD` + staged + unstaged"; range source `git diff … "<last-reviewed-sha>"`. **No mode condition in the text.**
- Step 4 (`:107`): `If incremental diff empty AND $CARRYFORWARD empty AND FINALIZE_MODE=0: print "No new changes since pass {{$PASS_NUMBER - 1}}." and stop.` **This is the D-09 message site.**
- Step 5 (`:109-122`): carry-forward-only path; no dispatch.
- `$TOUCHED_PATHS` anchors (`:81`) use earlier passes' `head_sha` from the (untrusted) state, but only as re-check triggers, never as scope. Out of scope (see Open Q4).
- `carry_state.py last-head-sha` call site: `05-state.md:64` only. `last_head_sha` = `carry_state.py:1202-1216`; `_commit_sha` just above (`len in (40,64)` and all chars in `_HEX`); CLI branch `:1537-1542`; `REASON_HEAD_SHA` `:212`.

### R3. The range consumer table [VERIFIED: `30-collect-score.md:68-77`]
| Route | Range source |
|---|---|
| default pass 1 | `git diff … HEAD` |
| GSD pass 1 | `git diff … "<phase-start-sha>"` (`HEAD` when empty) |
| **default or GSD, pass >= 2** | `git diff … "<last-reviewed-sha>"` — the printed `LAST_REVIEWED_SHA=` literal only |
| range | `git diff … <range>` (fixed every pass) |
| PR | `gh pr diff <ref> --color never` (fixed every pass) |
| `--all` | none; `05-state-all.md:34` forces pass 1, `LAST_REVIEWED_SHA=null`, skips steps 2-5 |

**Implication:** for scoring ranges, only default and GSD are narrowed. PR and range already use their pass-1 range on every pass, so D-05's wider start is what they get by construction. But step 3/4's text is route-agnostic (see Pitfall 2).

### R4. Per-mode pass-1 starts (the D-05 wider start) [VERIFIED: `00-scope.md`]
- Default (`:37-49`): pass 1 is uncommitted only (`git diff HEAD`). Phase 0 itself stops with "No changes to review." on an empty working tree, except on the fix-loop Rerun after committed fixes and on `FINALIZE_MODE=1` (`:49`). **So the default-mode 999.27 shape needs an uncommitted change in the fixture, or must go through the Rerun path.** D-05 wider start = `merge-base HEAD <main>`, which needs new detection (Pattern 5).
- PR (`:51-65`): `PR_HEAD` is bound via `gh pr view --json headRefOid` and hex-validated in place. A PR base would come from `gh pr view <ref> --json baseRefOid --jq .baseRefOid` with the same in-place validation. `2c-codex-kickoff.md:74` already computes `MB=$(git merge-base HEAD "$PR_BASE_REF")` for Codex.
- Range (`:67-76`): `<range>` literal; start = `git rev-parse --verify --quiet "<A>^{commit}"`.
- GSD (`:111-125`): `PHASE_START=$(git log --reverse --format=%H -- "$PHASE_DIR" | head -1)`, hex-checked at `:114`, printed `PHASE_START=` at `:122`. Empty means "no history yet; staged + unstaged only".

### R5. Persist and the fix loop [VERIFIED]
- `45-persist.md:10-28`: pass entry, nine required keys incl. `"head_sha": "<current HEAD>"` and `"diff_range": "<resolved range>"`; `:47` "Nothing else goes into the pass entry"; `:66` "Append to `state.passes`, write to state file." **This is the hook point for `scope_trust.py record`.**
- `future-schema.json:7-9`: `diff_range` is in `pass_required`; `state_shape.check_pass_entry` checks presence only, not its value. `diff_range` has **no production reader** (grep over scripts, phases, commands and agents finds only `45-persist.md:16`). Writing `"<base-sha>..<head-sha>"` is shape-safe.
- Fix loop Rerun (`50-fix-loop.md:225`): "loop back to Phase 0 … State file persists; … Phase 0.5 detects the new commits since the last pass's `head_sha`". Each pass goes 0 -> 0.5 -> … -> 4.5 (persist) -> 5. So the pass before the Rerun has written the private copy, and the Rerun's bind is **trusted, no prompt**.
- Finalize: the spine (`commands/review.md:97-99`) runs 0 -> 0.5 -> 0.6 -> finalize; step-2's `FINALIZE_MODE=1` arm binds nothing. `90-finalize.md` never reads `LAST_REVIEWED_SHA`. Finalize and `record-decisions` / `record-fix-verdicts` never append passes, so the last `head_sha` and the private copy stay equal.

### R6. Prompt placement [VERIFIED]
- The Phase 0.3 estimate gate is **`--all` only** (`commands/review.md:85-87`, `03-estimate-gate.md:8`), and `--all` never resumes (`05-state-all.md:34`). The new prompt therefore never coexists with 0.3.
- The first paid call is Phase 1's triage Task (`10-triage.md:21`, Haiku), preceded by its git-safety snapshot. Phase 0.5 runs before 0.6, 0.7 and 1. **Put the prompt inside Phase 0.5 step 2**, after the CR-01/trust check and before step 3. That is before any agent, matching D-04.
- Non-interactive precedent: `03-estimate-gate.md:55` fails closed under `$TURINGMIND_NONINTERACTIVE` (print, stop, dispatch nothing). See Open Q1.
- `AskUserQuestion` is already in both spines' `allowed-tools` (`review.md:2`, `deep-review.md:2`).

### R7. Render sites for D-09 [VERIFIED]
- `40-render.md:72-79`: the report header block `## Code Review` / `**Summary:** Reviewed {{N}} files, {{L}} lines changed` (mirrors `templates/output-format.md:14` and `:188`). The range line goes directly under `**Summary:**`.
- `40-render.md:104-110`: the zero-findings block (`✅ No significant issues found.`) needs the line too.
- `40-render.md:20-32`: the pass > 1 headline (`**Pass N** — …`). An alternative site, but D-09 wants pass 1 too, so use the Summary.
- `05-state.md:107`: the step-4 stop, "No new changes since pass N." -> append what it compared.
- Existing short-sha convention in render: `head_sha[:7]`, `commit_sha[:7]` (`40-render.md:41`). Use 7.

### R8. Existing tests that run the step-2 bind fence (must change with the repair) [VERIFIED: grep]
| Test | What it asserts today | Why it changes |
|---|---|---|
| `test_diff_ranges.py::TestStateHeadShaFence::test_prints_the_validated_sha` (`:1752`) | state head = **HEAD**, no record -> prints `LAST_REVIEWED_SHA=HEAD` | This IS the 999.27 shape; becomes "unconfirmed". |
| `test_diff_ranges.py::…::test_incremental_route_uses_the_printed_last_reviewed_sha` (`:1255`) | state head = sha0 -> prints sha0 -> ranges | Needs a seeded private copy (trusted path). |
| `test_diff_ranges.py` `head_sha_binding_holds` (`:1660-1689`) | static needles: `HEAD_SHA_CALL = 'carry_state.py" last-head-sha < "$STATE_FILE"'`, `HEAD_SHA_PRINT`, `HEAD_SHA_HALT`, `"$FINALIZE_MODE"` branch | The fence's call line changes; update needles, keeping the CR-01 halt and the FINALIZE branch. |
| `test_cross_call_vars.py::test_x3_state_file` (`:1313-1356`) | fresh-shell bind prints `LAST_REVIEWED_SHA=<HEAD>` | Seed record or expect the unconfirmed literal. |
| `test_pasted_name_guard.py::test_good_names_print_and_round_trip` (`:354-372`) | `rest[1][1] == "LAST_REVIEWED_SHA=%s\n" % sha` (seeded HEAD) | Same. |
| `test_worktree_snap.py::_Chain.last_reviewed_sha` (`:266-270`) + `persist()` (`:250-262`) | chain pass1 -> persist -> bind | `persist()` must also run the new record fence (this improves chain fidelity). |
| `test_closeout_fresh.py:1381` (`self.last_reviewed_sha`) | via the `_Chain` above | Inherits the fix. |
| `test_decision_continuity.py:5502-5603` | prose text about the bind fence | Re-read when changing wording. |

The CR-01 tests (`TestStateHeadShaFence.test_injection_payload_halts_without_executing`, `test_other_non_sha_values_halt`, `test_missing_state_file_halts`, `test_carry_state.py:878-990`) must pass **unchanged**. That is SC-2's "existing refusal still passes".

### R9. Phase 66 harness to copy [VERIFIED: `test_closeout_fresh.py:84-160, 292-310`]
- `V215_COMMIT = "d5acc19"`; `_git_show(spec)` with `clean_env()` (drops inherited `GIT_*` except the two config switches, since a linked worktree may set `GIT_DIR`); `materialize_v215(case)` writes each module into `mkdtemp`, cleanup via `addCleanup`; `test_differential_materializer_is_literal_d5acc19` proves blob identity with `git hash-object --no-filters`.
- Comparison rule: both sides are subprocesses with the same argv, cwd, env and stdin (`/dev/null`); compare raw `(returncode, stdout bytes)`.
- For Phase 67 the old side needs `05-state.md` (to extract the old fence with `_fence_holding(text, HEAD_SHA_CALL)`) **and** `scripts/carry_state.py`, both from `d5acc19`, laid out as `<tmp>/phases/review/05-state.md` + `<tmp>/scripts/carry_state.py` with `VC_ROOT=<tmp>`.
- Replay: `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/replay-67.md`. It replays **score.py only**, and Phase 67 does not touch score.py. Expected: 170 compared, 0 differing (same as 66-REPLAY.md §1/§5.1).

### R10. CI constraints [VERIFIED: `.github/workflows/offline-suite.yml`, `.github/scripts/left_out_guard.py`]
- Ubuntu 24.04, Python 3.14, pytest 9.0.3. The suite runs **from a detached linked worktree** (`git worktree add --detach "$RUNNER_TEMP/wt" HEAD`) with `fetch-depth: 0`, so `git show d5acc19:…` works.
- **Skip guard:** `RECORDED_SKIPS` is pinned. "A later difference is a stop, never an edit to this list." **No new test may skip on Linux.** A test that skips on macOS and runs on Linux is fine (the Phase 66 non-UTF-8 pattern, `test_closeout_fresh.py:1598-1645`).
- Stdlib gate: `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` covers the new helper.
- Phase 66's Linux-only bug: git output decoded with U+FFFD replacement no longer named a real non-UTF-8 folder. The fix decodes with `os.fsdecode` (66-VERIFICATION.md:219). The same hazard applies to any path the new helper takes from git (`--git-path` output) and to the state-key string.

## Architecture Patterns

### System Architecture Diagram

```
 /review | /deep-review  (args)
        |
        v
 Phase 0 scope ──► mode literal (default | GSD PHASE_START= | range <A..B> | PR <ref>)
        |                                   |
        v                                   | (FINALIZE_MODE=1) ──► Phase 0.6 ──► Finalize (no trust check; D-07)
 Phase 0.5 step 1: state file? ── no ──► pass 1 ──► … ──► range line "Reviewed: <pass-1 range> (pass 1)"
        | yes
        v
 step 2: scope_trust.py check --state STATE_FILE
        |   (1) carry_state.last_head_sha  ── not 40/64 hex ──► CR-01 halt (exit 2, unchanged text)
        |   (2) read .git[/worktrees/X]/vibe-check/scope-trust/<sha256(key)>.json
        |
        ├── record == saved ──► LAST_REVIEWED_SHA=<saved>, SCOPE_BASIS=trusted  (silent)
        |
        └── missing | mismatch ──► exit 3: SAVED_SHA=, SCOPE_STATUS=no-record|mismatch
                 |
                 v
          PR / range route? ── yes ──► no narrowing exists: use route's fixed diff, no prompt (Open Q2)
                 | no (default / GSD)
                 v
          scope_trust.py wider --mode M [--phase-start X] --saved S
                 → WIDER_START=, WIDER_LABEL=, SKIP_COMMITS=, SKIP_FILES=, SAVED_PRESENT=
                 |
          $TURINGMIND_NONINTERACTIVE? ── yes ──► print facts, STOP (Open Q1)
                 | no
                 v
          AskUserQuestion: (a) review from wider start  (b) use saved anyway  (c) stop
                 |                       |                         |
                 v                       v                         v
     LAST_REVIEWED_SHA=<wider>   scope_trust.py confirm       "Stopped — nothing reviewed"
     SCOPE_BASIS=widened         (writes record = saved)      (no state write)
                 |               LAST_REVIEWED_SHA=<saved>
                 |               SCOPE_BASIS=confirmed
                 └──────────┬────────────┘
                            v
 step 3 range source: git diff … "<LAST_REVIEWED_SHA literal>"   (30-collect-score.md:72 unchanged)
 step 4 empty & no carry ──► "No new changes since pass N (compared <b7>..<h7> + uncommitted changes)." stop
                            v
 Phase 1 triage (first paid call) → 2 dispatch → 3 score → 4 render (+ RANGE_LINE under Summary)
                            v
 Phase 4.5 persist: write state (diff_range="<base>..<head>") ──► scope_trust.py record --state STATE_FILE
                            v                                     (record = state.passes[-1].head_sha, atomic)
 Phase 5 fix loop ── Rerun ──► Phase 0 … step 2: record == saved ──► trusted, silent
```

### Recommended file changes
```
plugins/vibe-check/
├── scripts/scope_trust.py            # NEW helper (check | wider | confirm | record | range-line)
├── scripts/test_scope_trust.py       # NEW: unit + real-git + d5acc19 differential + mutants
├── phases/review/05-state.md         # step 2 fence + prompt; step 3/4 route clarity; step-4 message
├── phases/review/45-persist.md       # record fence after the state write; diff_range canonical value
├── phases/review/40-render.md        # range line under Summary and in the zero-findings block
├── templates/output-format.md        # range line in both Summary templates (:14, :188)
├── phases/shared/00-contract.md      # allowed write: .git/…/vibe-check/scope-trust/ (one small record)
├── commands/review.md, deep-review.md # spine one-liner "Write only to .turingmind/" amended
└── (existing tests listed in R8)     # seed record / change expectation
README.md                              # 2.16 behaviour note: first resume after upgrade/clone asks once
```
Do **not** add a new `phases/review/*.md` file. `test_footprint.py` has a coverage lock (every phase sub-file must be in `footprint.MODE_PATHS`), so a new file means extra maintenance.

### Pattern 1: CR-01 first, then trust (helper `check`)
**What:** one call that keeps the old refusal byte-for-byte and adds the comparison.
```python
# scope_trust.py (sketch; stdlib only)
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # closeout_fresh.py pattern
import carry_state

def check(root, state_path):
    state = carry_state.read_json_file(state_path)            # None on missing/invalid
    if state is None or carry_state.state_reason(state) is not None:
        return refuse(carry_state.REASON_HEAD_SHA)            # same reason the old CLI printed
    saved = carry_state.last_head_sha(state)                  # CR-01, unchanged (D-03)
    if saved is None:
        return refuse(carry_state.REASON_HEAD_SHA)            # exit 2
    rec = read_record(root, state_path)                       # None on any failure
    if rec == saved:
        print("LAST_REVIEWED_SHA=" + saved); print("SCOPE_BASIS=trusted"); return 0
    print("SAVED_SHA=" + saved)
    print("SCOPE_STATUS=" + ("mismatch" if rec else "no-record"))
    return 3                                                  # unconfirmed: never prints LAST_REVIEWED_SHA=
```
Fence shape (bash; exit-code branch, CR-01 halt text preserved):
```bash
if [ "$FINALIZE_MODE" = "1" ]; then
  :  # Finalize reads the state file, not the diff; LAST_REVIEWED_SHA is never consumed on this run.
else
  python3 "$VC_ROOT/scripts/scope_trust.py" check --root "$(git rev-parse --show-toplevel)" --state "$STATE_FILE"
  rc=$?
  case $rc in
    0|3) : ;;   # 0 printed LAST_REVIEWED_SHA= (trusted); 3 printed SAVED_SHA= (ask the owner below)
    *) echo "Review halted — the state file's last-pass head_sha is not a commit sha; nothing was scored. Set that pass's head_sha …" >&2; exit 1 ;;
  esac
fi
```
Note that the old "missing state file" behaviour was a halt (`test_missing_state_file_halts`). Keep that.

### Pattern 2: Rebind, don't add a second consumer
After the owner chooses, a second fence prints `LAST_REVIEWED_SHA=<chosen>` (wider: from `wider`'s `WIDER_START=`; saved: from `confirm`, which also writes the record). Step 3 and `30-collect-score.md:72` keep reading only "the literal printed after `LAST_REVIEWED_SHA=`". The `SUBSTITUTED_VALUE_SENTENCE` / `HEAD_SHA_NEEDLES` locks in `test_diff_ranges.py:1612-1627` keep holding with minimal text edits. Every value printed after `LAST_REVIEWED_SHA=` must come from a helper that validated it as 40/64 hex (the wider start is a git-produced sha; re-validate anyway).

### Pattern 3: Private copy, location, format, keying, atomic write
- **Location:** `git -C <root> rev-parse --git-path vibe-check/scope-trust` (relative to root in the main worktree, absolute in linked worktrees; join with root as `worktree_snap._git_path` does, `worktree_snap.py:156-160`). Run git as `["git", "--no-optional-locks", "-c", "core.fsmonitor=false", …]` with `timeout` (`worktree_snap.py:141-153`). Decode output with `os.fsdecode(proc.stdout.rstrip(b"\n"))`, never `.decode("utf-8","replace")` (Phase 66 Linux lesson).
  - Probe (git 2.55): main -> `.git/vibe-check/scope-trust`; linked worktree -> `<common>/.git/worktrees/w2/vibe-check/scope-trust` [VERIFIED: local probe].
- **Key:** filename = `sha256(os.fsencode(<STATE_FILE literal>)).hexdigest() + ".json"`. Hashing avoids every filename-safety and non-UTF-8 issue in branch-derived keys. Do not store the path in the file.
- **Format:** `{"v": 1, "head_sha": "<40/64 hex>"}`. Reading must fail closed: anything unparseable or non-hex counts as no-record, and a `json.load` error never raises out of the helper.
- **Write:** `os.makedirs(store, mode=0o700, exist_ok=True)`; `fd, tmp = tempfile.mkstemp(dir=store, prefix=".tmp-")`; write; `os.fsync`; `os.replace(tmp, final)`; remove `tmp` in `finally` on failure. This mirrors `worktree_snap._import_objects` (`worktree_snap.py:428-446`: copy to a temp name in the same dir, then `os.replace`).
- **Record source:** `record` reads `state.passes[-1].head_sha` **from the just-written state file** (validated by `carry_state.last_head_sha`), not a fresh `git rev-parse HEAD`. The record then always equals what the next bind reads.
- **Failure posture:** `record` is advisory. On failure it prints a one-line note and exits 0; the next pass asks (fail-safe). It must never fail the persist step.

### Pattern 4: Effective range bookkeeping
- `SCOPE_BASIS` slug ∈ {`first-pass`, `trusted`, `widened`, `confirmed`} plus `WIDER_LABEL` slug ∈ {`branch-point`, `phase-start`, `head`} (superseded by D-13: there is no `head` label, and a `chosen` basis is used when the picked start does not reach further back than the saved commit). `range-line --mode M --base B --head H --pass N --basis SLUG [--wider-label L]` prints `RANGE_LINE=Reviewed: …`. Only slugs and hex go on argv, never free text.
- Suggested wording:
  - trusted: `Reviewed: a1b2c3d..e4f5a6b + uncommitted changes (pass 3, since your last review)`
  - widened: `… (pass 3, widened: saved starting point unconfirmed; you chose the branch point with main)`
  - confirmed: `… (pass 3, saved starting point confirmed by you)`
  - default pass 1: `Reviewed: uncommitted changes on e4f5a6b (pass 1)`; GSD pass 1: `Reviewed: <ps7>..<h7> + uncommitted changes (pass 1, from the phase's first commit)`; PR: `Reviewed: PR #42 (all changes)`; range: `Reviewed: <A>..<B>`; `--all`: `Reviewed: tracked files at <h7> (--all)`.
- Persist `diff_range` as `"<effective-base-sha>..<head_sha>"` for default/GSD (full shas), the range text for range mode, `pr:<ref>` for PR mode (planner's choice; there is no reader). Keep the reason out of the state, per `45-persist.md:47`.

### Pattern 5: Main-branch detection and wider start (default mode)
Order, each candidate as a fixed ref (no user input):
1. `git symbolic-ref --quiet refs/remotes/origin/HEAD` -> e.g. `refs/remotes/origin/main` (local, so no network)
2. `refs/heads/main`, 3. `refs/heads/master`, 4. `refs/remotes/origin/main`, 5. `refs/remotes/origin/master`

Use the first that passes `git rev-parse --verify --quiet <ref>^{commit}`. Then `git merge-base HEAD <ref>`, validated as 40/64 hex. Skip counts: `git rev-list --count <wider>..<saved>` and `git diff --no-ext-diff --no-textconv --name-only -z <wider> <saved>` (count NULs; non-UTF-8 safe). Only compute these when `git cat-file -e <saved>^{commit}` succeeds (`SAVED_PRESENT=1`). When the saved commit is absent locally (fresh clone, other machine), option (b) "use saved anyway" cannot run, because the range fence would halt. Offer only (a) and (c).

**Edge (discretion, recommended):** when no main ref is found, or `merge-base == HEAD` (reviewing on main itself), or HEAD is unborn, there is no distinct wider start. `wider` prints `WIDER_START=` empty and `WIDER_LABEL=none`. The prompt says plainly "there is no earlier branch point to widen to (you are on main)" (wording superseded by D-13: the prompt says "No wider start exists" and does not refer to a wider start). It also states what the saved point covers: the commits between saved and HEAD, and "only uncommitted changes" when saved == HEAD. It offers (b) use saved anyway and (c) stop, and the stop text names the explicit alternative `/vibe-check:review <commit>..HEAD` (range mode). Nothing falls back silently.

GSD wider start = the `PHASE_START=` literal from Phase 0; when empty, use `HEAD` and `WIDER_LABEL=head`. **Superseded by D-13 (owner, 2026-11-19):** when `PHASE_START` is empty, GSD uses the default-mode branch point with the main branch; if none exists the label is `none` and the prompt offers only "use the saved commit anyway" or "stop". The wider start never falls back to HEAD.

### Anti-Patterns to Avoid
- **Ancestor-only trust:** HEAD passes `merge-base --is-ancestor` (R1). Any check of the form "saved is ancestor of HEAD" accepts the attack. A mutant that swaps the record compare for an ancestor check must fail the SC-1 test.
- **Trust-once for upgrades:** D-08 forbids it. Any "if no store dir exists, trust" rule is imitable by a planted file on a fresh clone.
- **Reading `head_sha` by hand in prose:** the existing lock `HEAD_SHA_OLD` (`test_diff_ranges.py:1608`) forbids it; keep only helper-printed literals.
- **Recording at Phase 0.5 for the trusted path:** only persist (after a completed pass) and the explicit "use saved anyway" confirm write the record. Otherwise a halted pass could bless a base nobody reviewed from.
- **Free text on argv** (prompt wording, reasons): use slugs (`carry_state.py:116` house rule).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| sha shape validation | new regex in prose or new helper | `carry_state.last_head_sha` / `_commit_sha` | D-03; one CR-01 rule |
| per-worktree git dir | parse `.git` file / `gitdir:` lines | `git rev-parse --git-path …` | handles worktrees, submodules, `GIT_DIR` |
| atomic file replace | write-then-rename by hand in prose | helper `tempfile.mkstemp` + `os.replace` | crash-safe; same-dir rename |
| old-code reproduction | re-typed "2.15.0 behaviour" | `git show d5acc19:…` materializer (`test_closeout_fresh.py:125`) | decorative-guard lesson: differential against the LITERAL old procedure |
| temp repos | ad-hoc git env | `gitfixture.helper_env` / `make_repo` + `GIT_CEILING_DIRECTORIES` + `clean_env` | isolates global config and inherited `GIT_DIR` (CI runs in a linked worktree) |
| path decoding from git | `.decode("utf-8", "replace")` | `os.fsdecode` | Phase 66 Linux non-UTF-8 folder bug |

## Runtime State Inventory

This phase adds runtime state; it renames nothing. Listed here because the new state outlives code.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | Existing `.turingmind/state/format-53/*.json` files in users' repos have no private copy | None (D-08: first post-upgrade pass asks once; no migration) |
| Live service config | None — verified: no external service holds review scope | none |
| OS-registered state | None | none |
| Secrets/env vars | `$TURINGMIND_NONINTERACTIVE` read by the new prompt branch | code edit only (Open Q1) |
| Build artifacts | Installed plugin cache is chronically stale (memory "Install chronically stale"); new `scope_trust.py` reaches the cache only after a version bump + relaunch | Release-time step, not this phase |
| New state this phase creates | `<git-dir>/vibe-check/scope-trust/<sha256>.json` per state key, per worktree; never pruned | README note; deleting it only causes one extra prompt |

## Common Pitfalls

### Pitfall 1: The default-mode reproduction never reaches Phase 0.5
**What goes wrong:** a fixture with a clean working tree stops in Phase 0 ("No changes to review.", `00-scope.md:49`) before the bind, so it "passes" on 2.15.0.
**How to avoid:** the default-route SC-1 fixture must carry an uncommitted change (or model the Rerun path). The GSD route has no Phase 0 empty-stop; prefer GSD for the cleanest shape, plus one default-route case.

### Pitfall 2: PR/range routes can still be emptied by step 4
**What goes wrong:** step 3/4 text (`05-state.md:104-107`) is route-agnostic. Read literally on a PR pass >= 2 with `head_sha = HEAD` and empty carry-forward, it computes a local "incremental diff" against HEAD, finds nothing, and prints "No new changes since pass 1". The whole PR is then hidden. The scoring table (`30-collect-score.md:68-76`) says PR/range never narrow, but step 4 does not.
**How to avoid:** make step 3/4 explicit. Narrowing and the empty-incremental stop apply only to default and GSD; PR and range always use their route's fixed diff. A prose lock test should pin this. See Open Q2 for the prompt question.

### Pitfall 3: Existing fence tests silently encode the bug
**What goes wrong:** `test_prints_the_validated_sha` asserts that `head_sha = HEAD` is printed. A careless repair "fixes" that test by seeding a record, which hides that the default unconfirmed behaviour changed.
**How to avoid:** list every R8 test in the plan as an intended difference with before/after. Keep one test that asserts the unseeded HEAD case is now unconfirmed (that is SC-1), and seed records only in tests whose subject is something else.

### Pitfall 4: Record and state disagree
**What goes wrong:** `record` computes `git rev-parse HEAD` while persist wrote a different `head_sha` (HEAD moved mid-pass). The next pass then prompts for no reason, or worse, trusts a base nobody reviewed from.
**How to avoid:** `record` reads the last `head_sha` back from the state file it follows.

### Pitfall 5: Non-UTF-8 paths and keys (Linux-only)
**What goes wrong:** as in Phase 66, a repo folder or branch name with invalid UTF-8 makes `--git-path` output or the key un-round-trippable when decoded with `"replace"`.
**How to avoid:** `os.fsdecode` on git output, `os.fsencode` before hashing the key. Add a Linux-runnable test using the `TestClearableNonUtf8Folder` probe-and-skip pattern; it skips only where the filesystem refuses the name (macOS), never on CI.

### Pitfall 6: The write contract says ".turingmind only"
**What goes wrong:** `00-contract.md:9` and both spines say "WRITE only to `.turingmind/`". An orchestrator that follows the contract strictly may refuse to run the record fence, or a reviewer flags the change as a contract violation.
**How to avoid:** amend the contract with one precise allowed path (`<git dir>/vibe-check/scope-trust/`, written only by `scope_trust.py`, never a ref, object, index or config). Mirror the amendment in the spine one-liners. Note that `gitsnap.py` compares refs, HEAD, index, stash, reflog and in-progress markers only (`gitsnap.py:17-35`), so this file never trips the git-safety gate, and the `gitguard` hook guards subagents only (`hooks.json`), not the main session that runs persist.

### Pitfall 7: CI skip guard
**What goes wrong:** a new test that skips on Linux (for example "no main branch on runner") fails CI permanently.
**How to avoid:** build every git precondition inside the fixture (`git init -b main`, explicit `refs/remotes/origin/HEAD` via `git symbolic-ref` when testing detection). Never depend on the runner's checkout, which is detached.

### Pitfall 8: Stop leaves a worktree snapshot behind
**What goes wrong:** Phase 0 already ran `worktree_snap.py take` (a temp dir) before Phase 0.5. Choosing "stop" leaves it, the same known leftover as 999.30 / the README 2.14.1 note.
**How to avoid:** accept it and mention it; do not add pruning (999.30 is deferred).

## Code Examples

### SC-1 differential skeleton (old literal fence vs candidate)
```python
# test_scope_trust.py (sketch). Source pattern: test_closeout_fresh.py:84-160, test_diff_ranges.py:1643-1655
V215 = "d5acc19"
def materialize_old_fence(case):
    tmp = tempfile.mkdtemp(prefix="v215-"); case.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
    for rel in ("phases/review/05-state.md", "scripts/carry_state.py"):
        data = _git_show(V215 + ":plugins/vibe-check/" + rel)
        os.makedirs(os.path.join(tmp, os.path.dirname(rel)), exist_ok=True)
        open(os.path.join(tmp, rel), "wb").write(data)
    text = open(os.path.join(tmp, "phases/review/05-state.md"), encoding="utf-8").read()
    return tmp, tdr._fence_holding(text, tdr.HEAD_SHA_CALL)

def test_repro_999_27_old_fence_hides_committed_change(self):
    # repo: base commit B, committed change C=HEAD on f.txt, plus an uncommitted edit (default route)
    old_root, fence = materialize_old_fence(self)
    proc = run_bind_fence(fence, repo, state_with_head(HEAD), env_extra={"VC_ROOT": old_root, "FINALIZE_MODE": "0"})
    self.assertEqual(printed(proc, "LAST_REVIEWED_SHA"), HEAD)       # old: crafted HEAD accepted
    self.assertNotIn(committed_lines, ranges_for(printed_sha))         # committed change hidden
    self.assertEqual(git("merge-base", "--is-ancestor", HEAD, "HEAD").returncode, 0)   # SC-2

def test_repro_999_27_candidate_is_unconfirmed(self):
    proc = run_bind_fence(new_fence, repo, state_with_head(HEAD))      # no private copy
    self.assertEqual(proc.returncode, 0)                               # fence continues to the prompt
    self.assertNotIn("LAST_REVIEWED_SHA=", proc.stdout)                # never silently bound
    self.assertIn("SAVED_SHA=" + HEAD, proc.stdout)
    # then the "wider start" fence: ranges include the committed change
```

### Mutants that must each fail a named test
1. `record` writes nothing -> SC-3 legit-resume test sees a prompt.
2. compare replaced by `True` -> SC-1 candidate test binds HEAD.
3. compare replaced by `merge-base --is-ancestor` -> SC-1 candidate test binds HEAD (SC-2).
4. CR-01 call removed (raw `head_sha` used) -> injection test creates the marker file.
5. key ignores the state path -> the two-key isolation test trusts the wrong review.
6. `confirm` does not write -> the D-06 "asked once" test prompts twice.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `$LAST_REVIEWED_SHA = state.passes[-1].head_sha` (hand-read) | helper-printed literal, hex-only (CR-01) | v2.14 Phase 60 | closed injection, not scope trust |
| hex-only trust | hex (CR-01) + private-copy match or owner confirmation | this phase | closes 999.27 |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Non-interactive runs should stop (not auto-widen) when the base is unconfirmed | Open Q1 | CI users with committed state would be blocked every pass; a product decision for the owner |
| A2 | PR/range routes need no prompt because they never narrow (after Pitfall 2's text fix) | Open Q2 | Reinterprets D-04/D-05 for two routes; owner should confirm |
| A3 | `refs/remotes/origin/HEAD` -> `main` -> `master` is an adequate main detection | Pattern 5 | A repo whose trunk is e.g. `develop` gets the "no branch point" edge, which is safe but less helpful |
| A4 | 7-char short shas in the range line are acceptable (existing render convention) | Pattern 4 | Ambiguity in very large repos; cosmetic |
| A5 | The fix agent (exempt from the hook) will not tamper with `.git/vibe-check/` | Security | Fix agent is already trusted to commit; out of this phase's threat scope |

## Open Questions (RESOLVED)

All four questions are closed (owner decisions D-11, D-12 and D-13 in 67-CONTEXT.md, 2026-11-19). The original text is kept below; each item ends with its resolution.

1. **Non-interactive (`$TURINGMIND_NONINTERACTIVE`) with an unconfirmed base.**
   - Known: D-04 says "stop and ask", and the estimate gate fails closed in this mode (`03-estimate-gate.md:55`). Every fresh CI clone is "unconfirmed" by D-02.
   - Unclear: whether scripted runs should stop or auto-widen (auto-widening is never narrower, so it satisfies SCOPE-01, but it spends reviewers without approval).
   - Recommendation: **stop**, printing the saved commit, the wider start and the skip counts. This is consistent with FRESH-01's "never starts paid reviewers automatically" and with the estimate gate. Confirm with the owner.
   - **RESOLVED: D-11.** Non-interactive runs with an unconfirmed saved starting point stop before any paid reviewer and explain how to confirm; never auto-widen, never silently use the saved commit.
2. **PR and range routes.**
   - Known: their scoring ranges never use `LAST_REVIEWED_SHA` (R3), so the D-05 wider start is what they already review. Only the step-4 empty stop can hide them (Pitfall 2).
   - Recommendation: fix step 3/4 so PR/range never narrow and never take the empty-incremental stop. The trust check still runs (cheap, gives the range line its basis), but no prompt is shown, because nothing can be narrowed. The range line says "PR #N (all changes)". If the owner prefers the literal D-04 prompt on PR/range too, use `gh pr view <ref> --json baseRefOid` (hex-validated like `PR_HEAD`) and the range's `<A>` as wider starts.
   - **RESOLVED: D-12.** PR and range modes never consult the saved commit to choose what is reviewed, get no D-04 prompt, never take the empty-incremental stop, and always show their full range.
3. **Should Finalize's archive also delete the private record?** Not needed. A stale record only trusts a sha the owner actually reviewed on this machine, and the next pass-1 persist overwrites it. Leave Finalize untouched (D-07).
   - **RESOLVED: no change.** Finalize never reaches the check (D-07); the record is left in place.
4. **Out-of-scope observation (backlog, not this phase):** the same committed state file can also carry planted `decisions` (dismiss/defer) and `reviewed_tree`, and the `$TOUCHED_PATHS` anchors use earlier passes' `head_sha`. These affect closure and re-ask behaviour, not the review base, so they are outside SCOPE-01. Under the scope-discipline rule, record them as a backlog note rather than adding work.
   - **RESOLVED: out of Phase 67 scope.** Carried as a note appended to the existing `### 999.27` backlog entry in ROADMAP.md by plan 67-07 Task 2. It is not a new backlog item and adds no work.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| git | helper, fixtures | ✓ | 2.55.0 (local) | — |
| python3 | helper, tests | ✓ | 3.14.5 (local); CI 3.14 | — |
| pytest | test runner | ✓ | 9.0.3 (`~/.local/bin/pytest`) | — |
| bash | fence tests (`bash -s`) | ✓ | system | — |
| full history incl. `d5acc19` | materializer | ✓ local; CI `fetch-depth: 0` | — | — |
| gh CLI | only if Open Q2 chooses PR-base prompt | not probed | — | the recommended option needs none |

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | unittest-style classes collected by pytest 9.0.3 |
| Config file | none (CI invocation in `.github/workflows/offline-suite.yml`) |
| Quick run command | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_trust.py plugins/vibe-check/scripts/test_diff_ranges.py -k "ScopeTrust or HeadSha or incremental"` |
| Full suite command | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` (~10 min; 66 baseline 4790 passed) |
| Stdlib gate | `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` |
| Replay | `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/replay-67.md` -> expect 170 compared / 0 differing |

Use bare `pytest`; `python3 -m pytest` is unreliable here (memory). Run fences under `bash -s`, never zsh.

### Phase Requirements -> Test Map
| Req / SC | Behavior | Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SC-1 / SCOPE-01 | d5acc19 bind fence + carry_state accept `head_sha=HEAD`, and the range hides the committed change (default with uncommitted edit; GSD) | differential (old literal) | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_trust.py -k repro_999_27_old` | ❌ Wave 0 |
| SC-1 / SCOPE-01 | candidate: same state -> no `LAST_REVIEWED_SHA=`, `SAVED_SHA=`, exit 3; "wider" choice -> ranges include the committed lines; "stop" -> nothing written | real-git fence | `… -k repro_999_27_candidate` | ❌ Wave 0 |
| SC-2 | fixture shows `merge-base --is-ancestor <HEAD> HEAD` = 0; ancestor-check mutant fails SC-1 | real-git + mutant | `… -k "ancestor or mutant"` | ❌ Wave 0 |
| SC-2 | CR-01 refusal unchanged (injection payload, `HEAD`, `""`, `None`, uppercase, missing file) | existing + new through new fence | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_diff_ranges.py -k HeadSha` and `test_carry_state.py -k head_sha` | ✅ (update needles) |
| SC-3 / SCOPE-02 | pass 1 persist -> record; commit new change; pass 2 bind trusted, silent, ranges = new change only | real-git chain | `… -k legit_resume` | ❌ Wave 0 |
| SC-3 | fix-loop Rerun after committed fix resumes silently | chain | `… -k rerun_silent` | ❌ Wave 0 |
| SC-3 / D-09 | range line text per basis/mode; step-4 message names compared range; render prose places it under Summary and in the zero-findings block | unit + prose lock | `… -k "range_line or render_lock"` | ❌ Wave 0 |
| D-06 | "use saved anyway" writes the record; next pass silent | real-git | `… -k confirm_once` | ❌ Wave 0 |
| D-07 | `FINALIZE_MODE=1` fence binds nothing, no prompt, no helper call | existing + updated | `pytest … test_cross_call_vars.py -k x3_state_file` | ✅ (update) |
| D-08 | no record (upgrade/fresh clone) -> unconfirmed with upgrade wording; no trust-once path | unit | `… -k no_record_wording` | ❌ Wave 0 |
| Worktrees | record lands under `.git/worktrees/<name>/…`; two worktrees with the same key don't collide | real-git | `… -k worktree` | ❌ Wave 0 |
| Non-UTF-8 | folder `repo\xff` (Linux): record/check round-trip | real-git, macOS-skip | `… -k non_utf8` | ❌ Wave 0 |
| Pitfall 2 | step 3/4 prose: PR/range never narrow nor take the empty stop | prose lock + mutant | `… -k pr_range_not_narrowed` | ❌ Wave 0 |
| Contract | `00-contract.md` and spines name the new path; helper writes only there (AST lock on write sites) | prose/AST lock | `… -k contract` | ❌ Wave 0 |
| Imports | helper import set exact; every `subprocess.run` has argv list + timeout | AST lock | `… -k imports` | ❌ Wave 0 |
| GATE-07 | full suite + stdlib + replay 0-diff on exact candidate | gate | full suite + replay commands above | ✅ |

### Sampling Rate
- **Per task commit:** quick command, plus the touched existing module (`test_diff_ranges.py`, `test_cross_call_vars.py`, `test_pasted_name_guard.py`, `test_worktree_snap.py`, `test_closeout_fresh.py -k last_reviewed`).
- **Per wave merge:** full suite.
- **Phase gate:** full suite + stdlib gate + replay vs `d5acc19` recorded in a `67-REPLAY.md` with the intended-difference list (below), before `/bm:verify-work`.

### Expected intended differences vs 2.15.0 (for the replay/differential record)
1. Step-2 bind on a state with no matching private record: 2.15.0 prints `LAST_REVIEWED_SHA=<saved>`; the candidate prints `SAVED_SHA=` and asks (default/GSD) or uses the fixed route diff (PR/range).
2. Every report gains one `Reviewed: …` line under Summary (pass 1 included); the step-4 stop message gains the compared range.
3. Phase 4.5 writes `<git-dir>/vibe-check/scope-trust/<sha256>.json`.
4. `diff_range` value becomes the canonical effective range (no reader; shape unchanged).
5. score.py, carry_state.py, finalize_inputs.py, worktree_snap.py: byte-identical to `d5acc19`'s versions as of `a2f86b71` (replay 0 differing; `TestOnlyIntendedDifferences` unchanged).

### Wave 0 Gaps
- [ ] `plugins/vibe-check/scripts/test_scope_trust.py`: materializer for `05-state.md` + `carry_state.py` at `d5acc19`, real-git fixtures, mutants
- [ ] Shared fixture: repo with base commit, committed change, optional uncommitted edit, `main` + `origin/HEAD` setup, a second linked worktree
- [ ] Update R8 tests (seed record via the new record fence, or expect unconfirmed)

## Security Domain

Security enforcement is on (config has no `security_enforcement: false`); ASVS L1.

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | partly | the owner decides the base; repo content cannot (private copy outside the repo's tracked tree) |
| V5 Input Validation | yes | 40/64-hex for every sha from state, gh or git before any command (`carry_state._commit_sha`); state-path literal already refuses `$ \` " \ newline` (`05-state.md:12,25`); argv lists only, no shell |
| V6 Cryptography | minimal | `hashlib.sha256` only for the filename key (not a security boundary) |
| V12 Files | yes | atomic same-dir `mkstemp` + `os.replace`; store `0o700`; path derived from git, never from state content |

### Threat Model Sketch (STRIDE)
| Threat | STRIDE | Mitigation |
|---------|--------|---------------------|
| Committed/planted state with crafted `head_sha` (incl. HEAD) hides committed changes | Tampering | Private record in git dir (not carried by clone/PR); no match -> owner prompt; ancestor check not relied on |
| Crafted `head_sha` with shell metacharacters | Tampering/Elevation | CR-01 unchanged, runs first; `$(…)` never reaches a shell |
| Planted private record | Tampering | Commits and clones cannot write inside `.git`; only a local actor with filesystem access could (out of scope: OS sandboxing) |
| Spoofed trust via "upgrade" path | Spoofing | No trust-once path (D-08); missing record = unconfirmed |
| Repo git config running programs during helper git calls | Elevation | `-c core.fsmonitor=false`, `--no-ext-diff --no-textconv`, no `-C`/`--git-dir` from state; broader helper hardening is Phase 69 |
| PR/range empty-incremental stop hides an entire PR | Tampering | Step 3/4 made route-explicit (Pitfall 2) |
| Owner never learns what was reviewed | Repudiation | D-09 range line on every report + step-4 message; `diff_range` persisted |
| Error text leaks state contents | Info disclosure | helper prints only shas, counts, slugs; refusal reasons fixed strings |
| Prompt fatigue on fresh clones | Denial of service (usability) | Accepted by D-02; asked once per state (D-06) |

## Sources

### Primary (HIGH confidence, this repo)
- `plugins/vibe-check/phases/review/05-state.md` (whole file), `00-scope.md`, `30-collect-score.md:60-124`, `45-persist.md`, `40-render.md`, `03-estimate-gate.md`, `10-triage.md:1-30`, `50-fix-loop.md:221-225`, `05-state-all.md:34`
- `plugins/vibe-check/commands/review.md`, `commands/deep-review.md:1-4`, `phases/shared/00-contract.md:7-12`, `phases/shared/90-finalize.md:3,11`
- `plugins/vibe-check/scripts/carry_state.py` (`:96-101`, `:175-232`, `:1190-1216`, `:1459-1584`), `statepath.py:1-150`, `worktree_snap.py:1-200,428-446`, `gitsnap.py:1-69`, `gitguard.py:1-80`, `hooks/hooks.json`
- `scripts/fixtures/future-schema.json`, `state_shape.py:280-310`
- Tests: `test_carry_state.py:878-1090`, `test_diff_ranges.py:1245-1300,1596-1780`, `test_cross_call_vars.py:1313-1356`, `test_pasted_name_guard.py:354-372`, `test_worktree_snap.py:195-280`, `test_closeout_fresh.py:1-200,292-310,1598-1645`, `gitfixture.py`
- `.github/workflows/offline-suite.yml`, `.github/scripts/left_out_guard.py:50-90`
- `.planning/phases/66-close-out-freshness/66-REPLAY.md`, `66-VERIFICATION.md:219`, `ROADMAP.md` §Phase 67 and §999.27, `REQUIREMENTS.md`
- Local probes: 999.27 reproduction on `d5acc19` helper; `git rev-parse --git-path` in main vs linked worktree (git 2.55.0)

### Secondary / Tertiary
- None needed. No external documentation was consulted, because the phase uses only git plumbing already used elsewhere in the plugin.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH. Stdlib and git only; the import locks were read directly.
- Architecture: HIGH for bind, consumer, persist, render and the finalize sites (file:line). MEDIUM for the PR/range route behaviour, because the prose is ambiguous (Open Q2).
- Pitfalls: HIGH. Reproduced locally (R1), test sites enumerated by grep (R8), CI constraints read from the workflow.

**Research date:** 2026-11-19
**Valid until:** until the next change to `05-state.md`, `30-collect-score.md` or `carry_state.py` (stable internal code; about 30 days)

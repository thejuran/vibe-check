# Phase 69: Safe helper invocation - Research

**Researched:** 2026-11-30
**Domain:** CPython interpreter startup isolation, POSIX/zsh same-call guards in instruction-file fences, Claude Code PreToolUse hook exec form
**Confidence:** HIGH (every load-bearing claim was probed offline in this session on macOS Python 3.14.5 and 3.9.6, and in offline Linux containers for Python 3.11 and 3.14)

## Summary

Both 999.43 leads reproduce on the literal 2.15.0 tree (`d5acc19`, materialized with `git archive`), through the real command forms:

- **Startup code.** The real `05-state-all.md` statepath fence, run with `PYTHONPATH=.` in a repo holding `sitecustomize.py`, ran the marker. The real hook command (`python3 <root>/scripts/gitguard.py hook`) ran it too.
- **Empty path.** `SCORED=$(... | python3 "$SCORE_PY")` with an empty `SCORE_PY` ran the repo's `__main__.py` and exited 0 with empty output. The prose guard command `python3 "$GUARD_PY" --root … --path x` with an empty `GUARD_PY` also ran `__main__.py` and **exited 0, which the caller reads as "path contained"**. So a hostile repo can run code and approve its own path in the same step.

The repair has two separate parts, because no single interpreter flag covers both:

1. **HELP-01:** add `-E -s` to every script invocation, including the hook. `-E -s` stops `PYTHONPATH`, `PYTHONSTARTUP`, `PYTHONSAFEPATH` and the user site folder (both `sitecustomize` and `usercustomize`) from running repo code. It keeps the script's own folder first on `sys.path`, so sibling imports still work. All 31 shipped scripts start cleanly under `-E -s` on 3.14 and 3.9, with no import error.
   - `-I` breaks `codex_translate.py` (`No module named 'guard'`) and `worktree_snap.py` (`No module named 'diff_ranges'`).
   - `-P` does not exist before 3.11, and alone it blocks neither reproduction.
2. **HELP-02:** guard the path in the same call. `python3 -E -s ""` **still runs `__main__.py`** (verified; `-I` and `-P` do too).
   - `$GUARD_PY`, `$CONFIG_PY` and `$SCORE_PY` can be empty. Each call that uses one needs `[ -f "$VAR" ]` in the same command, which also refuses a missing file or a directory.
   - The 79 `"$VAR_ROOT/scripts/x.py"` sites (written `$VC_ROOT` in the code) can never pass an empty string. An empty `VC_ROOT` gives the absolute path `/scripts/x.py`, and Python already refuses that in one line with exit 2 and runs nothing (once `-E -s` stops startup code).
3. **Hook:** use the exec form `sh -c '<guard>; exec python3 -E -s "$1" hook' vibe-check-gitguard "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"`. This gives the D-07/D-08 fail-closed message. When the script is present it is byte-identical to the old form: a prototype matched 2.15.0's rc, stdout and stderr on a deny payload.

**Primary recommendation:** Use one plan per part:
- `-E -s` on all 91 inventoried invocations;
- `[ -f "$VAR" ]` same-call guards on the 12 bound-variable sites;
- the `sh` exec-form hook wrapper;
- the README note;
- one new tree-wide lock file, `test_helper_invocation_safe.py`.

Every part goes reproduce-first: old-side tests run against the materialized `d5acc19` tree, and each lock gets mutants.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Ignore Python startup settings for helpers | Instruction files (fences/prose in `phases/`, `agents/`) | — | The interpreter flags are part of the command text the model runs. The scripts cannot protect themselves, because `sitecustomize` runs before the script's first line. |
| Ignore startup settings for the hook | Hook config (`hooks/hooks.json`, spawned by Claude Code) | `gitguard.py` docstring (residuals) | Claude Code spawns the argv itself; only `hooks.json` controls the flags. |
| Empty/missing path refusal (bound vars) | Instruction files (same-call `[ -f ]`) | Bootstrap resolver (unchanged, still prints empty on purpose) | Variables do not survive between Bash calls, so the check must sit in the invoking call. |
| Empty/missing path refusal (hook) | Hook config (`sh` exec-form wrapper) | — | Python's own missing-file exit 2 already blocks, but its message is cryptic and has no recovery steps (D-07/D-08). |
| Consumer fallback after refusal (D-05/D-06) | Instruction files (existing if/else/case arms) | Helper exit-code contracts | The consumers already branch on the exit code. The phase must prove none of them maps the refusal to success. |
| Locks / reproduction | Tests (`plugins/vibe-check/scripts/test_*.py`) | CI (`offline-suite`, Linux, zsh installed) | Follows the existing test-first and two-sided differential pattern. |
| User-facing note (D-10) | Docs (`plugins/vibe-check/README.md`, new file) | — | The owner named this file, and it does not exist yet (see Open Questions). |

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Python startup settings (HELP-01)
- **D-01:** Helpers and the hook **always** ignore Python startup/import settings (`PYTHONPATH`, `PYTHONSTARTUP`, user site-packages and the other `PYTHON*` startup variables). **No opt-out** env var or config switch.
- **D-02:** `VIBE_CHECK_PLUGIN_ROOT` stays the separate, unchanged development override (it selects the trusted plugin root; it is not a Python startup setting).
- **D-03:** If a concrete compatibility need appears later, address it narrowly (that one need), never by restoring unrestricted startup behavior. Record it as a backlog item rather than widening this phase.

#### Empty or missing helper path (HELP-02)
- **D-04:** Every inventoried helper call refuses in the **same call** when its path is empty or missing: one visible line, nothing executed (never `python3 ""`, never a `__main__.py` from the reviewed repo).
- **D-05:** After the refusal, each consumer keeps its **existing 2.15.0 fallback** — no new outcomes:
  - config helper → defaults, **with a visible notice**;
  - scorer → **halts** the review;
  - path guard (`guard.py`) → the path is treated as **outside the repo** (fail closed);
  - every other helper → the step it belongs to stops.
- **D-06:** A stopped step must **never be reported as successfully completed** (no success line, no state/report written as if the step ran). Planner must prove this per consumer with fixtures.

#### Git-safety hook (gitguard)
- **D-07:** If the hook's script path is empty or missing, the hook **fails closed**: the tool call is blocked with a clear message saying the vibe-check git-safety hook is missing and the plugin must be reinstalled.
- **D-08:** The message includes **recovery instructions that work outside the blocked session** (the block also stops the user's own session's tool calls), e.g. run the reinstall from a separate terminal and then relaunch Claude Code. Exact commands are Claude's discretion but must be correct for the `vibe-check@thejuran` install.
- **D-09:** Normal hook behavior (allow/deny decisions, the main session and non-vibe-check agents never affected) is byte-for-byte unchanged from 2.15.0 when the script is present.

#### User-facing note
- **D-10:** Add a short README note **in this phase** using the owner's wording (light edits for placement only):
  > vibe-check prevents reviewed repositories from injecting Python startup code into its helpers and refuses helper calls with empty or missing paths. It trusts your Python interpreter and virtual environment, along with your Git and Node installations and configuration; it does not sandbox those prerequisites.
  Phase 70 later folds it into the full Python/companion setup docs; Phase 70 must not contradict it.

#### Carried forward (locked, not re-asked)
- Reproduce first: the 999.43 reproductions (PYTHONPATH `sitecustomize.py` marker printing before a helper runs; `python3 ""` executing a repository `__main__.py`) are fixtures that FAIL on the literal 2.15.0 (`d5acc19`) command forms before any repair; a lead that does not reproduce is recorded with evidence and dropped.
- Two-sided differential against the literal 2.15.0 procedure; mutation-test every lock (no decorative guards); tree-wide locks for every call-site form.
- Benign markers only; no network, no live model run; paid/live checks need separate approval (Phase 71).
- Existing SHA / pasted-name / path guards stay. `$VC_ROOT`, `$GUARD_PY`, `$CONFIG_PY`, `$SCORE_PY` remain resolved once by the TRUST-01 resolver.

### Claude's Discretion
- Interpreter flags: `-E -s` is the demonstrated candidate; `-I` would drop the script directory from `sys.path` and break sibling imports in ~10 scripts — choose and justify with import-compatibility evidence. Check that `-E` dropping `PYTHONUTF8`/`PYTHONIOENCODING` does not regress the Phase 66 Linux non-UTF-8 fix.
- Mechanism for the same-call empty/missing guard (inline `[ -f … ] ||` form, a tiny wrapper, or another shape) and the hook wrapper shape in `hooks.json`.
- Exact wording of the one-line refusals.
- The tree-wide lock (extend `test_inline_python_isolated.py` or add a sibling test) covering every inventoried form, including the hook and agent-file calls.

### Deferred Ideas (OUT OF SCOPE)
- 999.38 R2-WR-03 (inline-check recognises today's command shapes only) — stays carried unless the inventory lock covers it naturally.
- Version manager / active virtual environment choosing `python3` — documented prerequisite (D-10), not repaired.
- Any future narrow compatibility exception for startup settings (D-03) — backlog if a concrete need appears.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| HELP-01 | Ambient `PYTHONPATH`/startup imports (e.g. a repository `sitecustomize.py`) and empty-path execution (e.g. a repository `__main__.py`) cannot run repository code across the actual helper and hook invocations, while trusted sibling imports keep working. No OS/interpreter sandbox. | Inventory (§Invocation Inventory: 91 sites + hook); flag evidence (§Flag Choice: `-E -s` blocks sitecustomize/usercustomize/PYTHONSTARTUP/PYTHONSAFEPATH, keeps sibling imports, works on 3.9–3.14, no Linux encoding regression); reproductions on `d5acc19` (§Reproductions). |
| HELP-02 | An empty or missing helper path refuses in the same call, and normal helper and hook calls still work. | `python3 -E -s ""` still runs `__main__.py` → explicit same-call `[ -f ]` on bound vars (§Same-Call Guard); `$VC_ROOT/…` composed paths are never empty (§Tier A); hook wrapper (§Hook); per-consumer fallback map (§D-05/D-06 Consumer Map); exit-2 collision audit. |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

There is no project `./CLAUDE.md`. The user's global CLAUDE.md and the project memory add these directives:

- **Security (absolute):**
  - Never pass user input to `subprocess`/`exec`/`spawn` without an allowlist or structured arguments. The hook wrapper passes the path as a positional argument (`$1`), never by splicing text into shell code.
  - Never expose internal error details to end users. The refusal lines name the missing path only, with no tracebacks.
- **Resources:** tests use `addCleanup` for temp dirs. This is already the house style (`_temp_dir`, `Planted.setUp`).
- **Owner is a product manager:** frame technical choices as user impact, risk and maintenance. Owner approval is not code review, so verification must come from tests.
- **Memory: decorative guards.** Mutation-test every lock. For any "same as 2.15.0" claim, build a two-sided differential against the literal old procedure, not a one-sided parity test.
- **Memory: fences under zsh.** The Bash tool runs zsh here. Run hand-run fences as `bash -s <<'BASH' … BASH`, and test real fences under both bash and zsh (CI installs zsh).
- **Memory: scope discipline.** Add new work only for a reproduced gate failure, data loss, silent finding loss, or a broken required workflow. Carry everything else.
- **Memory: one branch/PR per phase.** Work on `feat/v2.16-phase-69` (current branch). `.planning/` is gitignored.
- **Process (Phase 67/68 plans):**
  - use bare `pytest`, not `python3 -m pytest`;
  - no test may skip on Linux (the only allowed skips are on the recorded list, D-20);
  - CI leaves out the tests on `.github/ci-left-out-tests.txt`; do not add to it.
- **Stdlib-only runtime:** `.github/scripts/stdlib_only.py` gates the shipped scripts. Nothing new may import third-party code.

## Standard Stack

No packages are installed. The phase uses interpreter flags, POSIX `sh`, and the Claude Code hook exec form.

### Core
| Mechanism | Version / availability | Purpose | Why standard |
|-----------|-----------------------|---------|--------------|
| `python3 -E` | All CPython 3.x [VERIFIED: probe 3.9.6, 3.11.18, 3.14.5, 3.14.10] | Ignore every `PYTHON*` env var (PYTHONPATH, PYTHONSTARTUP, PYTHONSAFEPATH, PYTHONUTF8, PYTHONIOENCODING, PYTHONUSERBASE…) | [CITED: docs.python.org/3/using/cmdline.html#cmdoption-E] |
| `python3 -s` | All CPython 3.x [VERIFIED: probe] | Don't add the user site dir (blocks `usercustomize.py` and user `.pth`) | [CITED: docs.python.org/3/using/cmdline.html#cmdoption-s] |
| `[ -f "$X" ]` | POSIX test, bash + zsh [VERIFIED: zsh probe] | Same-call refusal of empty, unset, missing, or directory path | False for `""`, unset, nonexistent and directories. `[ -n ]` misses missing paths and directories. |
| Claude Code hook exec form (`command` + `args`) | Current docs [CITED: code.claude.com/docs/en/hooks] | Spawn without a shell; `${CLAUDE_PLUGIN_ROOT}` substituted per arg as a plain string | Already used by `hooks.json`. The docs recommend it for path placeholders. |
| `sh -c '<script>' <name> <arg>` | POSIX, macOS/Linux [VERIFIED: prototype] | Hook wrapper that receives the path as `$1` (no text splicing) and `exec`s python (same process, same stdin, stdout, stderr and rc) | Lets the hook print a custom fail-closed line without giving up exec-form quoting safety. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `-E -s` | `-I` | `-I` = `-E -s -P`. It drops the script folder from `sys.path`, which breaks `codex_translate.py` and `worktree_snap.py` [VERIFIED: probe]. Those two import siblings without inserting their own folder. Rejected. |
| `-E -s` | `-P` / `PYTHONSAFEPATH` | Added in 3.11 (3.9/3.10 would fail on an unknown option). It does nothing about PYTHONPATH or sitecustomize, and it would also break the two scripts above. Rejected. |
| `-E -s` | `-E -s -X utf8` | Would force UTF-8 mode even under non-UTF-8 locales. That is a behavior change vs 2.15.0 that this phase does not need (see the encoding evidence). Rejected. |
| `[ -f "$VAR" ]` guard | `"${VAR:?msg}"` | In a non-interactive shell `${VAR:?}` **exits the whole shell**. That kills the consumer's own fallback arm (config → defaults would become a halt), and bash and zsh word the message differently. Rejected. |
| `[ -f "$VAR" ]` guard | `"${VAR:-/nonexistent-sentinel}"` | One token per site, and Python's missing-file exit 2 drives the existing arms. But the message is Python's, not vibe-check's, and the trick is obscure. Acceptable fallback only. |
| `sh` exec-form hook wrapper | Shell-form `command` string | `${CLAUDE_PLUGIN_ROOT}` is spliced as text into `sh -c` code, so a quote or `$` in the path breaks quoting. Phase 48 chose exec form for this reason. Rejected. |
| `sh` exec-form hook wrapper | `python3 -I -c '<launcher>' <path> hook` with `runpy.run_path` | Keeps `python3` as the command word, so the "python3 missing" case is unchanged. But it adds runpy frames to tracebacks and changes `sys.path[0]`. Byte-identity also becomes harder to argue, and the launcher program is one more inline program to lock. Second choice. |
| Explicit guard on every `$VC_ROOT/scripts/x.py` site | `-E -s` only on those sites | An explicit guard on all 79 sites adds about 7 KB of instruction text (about 90 bytes × 79), loaded on every review path. It buys only nicer wording, because the composed path is never empty. See Tier A. |

**Installation:** none.

## Package Legitimacy Audit

No external packages are installed or recommended in this phase. The runtime stays stdlib-only and is gated by `.github/scripts/stdlib_only.py`. slopcheck was not run because there is nothing to check.

**Packages removed due to slopcheck [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Reproductions (999.43 on literal 2.15.0)

Method: `git archive d5acc19 plugins/vibe-check | tar -x` into a scratch dir. Each command ran under `env -i` (PATH only) in a fresh git repo. The repo held a `sitecustomize.py` and a `__main__.py`, and each one only creates a marker file in that repo. [VERIFIED: probe, 2026-11-30]

| # | Real 2.15.0 command form | Condition | Observed |
|---|---|---|---|
| R1 | `05-state-all.md` statepath fence (lines 14–29 at d5acc19, `| python3 "$VC_ROOT/scripts/statepath.py"`), run by `bash -c` | `PYTHONPATH=.` | rc 0, **sitecustomize marker created** |
| R2 | `SCORED=$(printf '{}' \| python3 "$SCORE_PY")` (30-collect-score.md:135 form; its emptiness check lives in a separate earlier fence) | `SCORE_PY=` | **`__main__.py` ran**, rc 0, empty output |
| R3 | `python3 "$GUARD_PY" --root "$(git rev-parse --show-toplevel)" --path "x"` (prose form at 90-finalize:293, 05-state:132, 50-fix-loop:263, 01d-coverage:28, codex-adversarial:114) | `GUARD_PY=` | **`__main__.py` ran, rc 0 = "contained"** (the guard approves) |
| R4 | Hook argv `python3 <old-root>/scripts/gitguard.py hook` (exec form, cwd = repo) | `PYTHONPATH=.` | rc 0, **sitecustomize marker created** |
| R5 | Hook argv with empty plugin root → `python3 /scripts/gitguard.py hook` | — | rc 2 (blocks), stderr `…/Python: can't open file '/scripts/gitguard.py': [Errno 2] No such file or directory`. Fails closed, but the message is cryptic and gives no recovery steps. |
| C1 | Same as R4 with `python3 -E -s` | `PYTHONPATH=.` | rc 0, no marker |
| C2 | `python3 -E -s ""`, `-I ""`, `-P ""` | cwd holds `__main__.py` | **all three ran `__main__.py`**. No flag fixes HELP-02. |

R1–R4 are the reproduce-first fixtures, and they fail on 2.15.0 as required. Both leads reproduce, so nothing is dropped.

## Invocation Inventory

Scanned: every `.md`/`.json` under `plugins/vibe-check/{phases,commands,agents,hooks,templates}`.
- `commands/*.md` hold no `python3` calls; they `Read` the phase files.
- No script has an exec bit or a shebang [VERIFIED: `ls -la`, `head -1`], so every helper runs only through `python3`.
- The only other interpreter is `node "$CODEX_PLUGIN_ROOT/scripts/codex-companion.mjs"` (2c-codex-kickoff.md:36, :145). Node config is a documented prerequisite (out of scope).

### Counts by form [VERIFIED: regex scan, this session]

| Form | Sites | Of which prose (model-composed) | Same-call emptiness/missing check today |
|------|------:|------:|------|
| `python3 "$VC_ROOT/scripts/<x>.py"` | 79 | 3 (90-finalize:53 finalize_gate, 2c-codex-kickoff:97 codex_gate, 40-render-all:41 chunks) | n/a: path is never empty (Tier A) |
| `python3 "$GUARD_PY"` | 9 | 5 (90-finalize:293, 01d-coverage:28, 05-state:132, 50-fix-loop:263, agents/codex-adversarial:114) | 4 fences use `[ -n "$GUARD_PY" ] &&` (00-scope:131, 00-scope-all:45, agents/fix.md:30, :46). That catches **empty** only, not missing or a directory. The 5 prose sites have none. |
| `python3 "$CONFIG_PY"` | 2 | 1 (06-config.md:27 describes the shape) | fence 06-config:43 `if [ -n "$CONFIG_PY" ]` (empty only) |
| `python3 "$SCORE_PY"` | 1 | 0 | **none in the same call**. The `[ -n "$SCORE_PY" ]` check sits in the separate step-3 fence (30-collect-score:118). |
| `python3 -I -c '…'` (inline) | 12 | 0 | already isolated and locked by `test_inline_python_isolated.py`. Out of scope. |
| Hook `"command":"python3","args":["${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py","hook"]` | 1 | — | none (python's own exit 2) |
| **Total script invocations** | **91 + hook** | 9 | 5 of 12 bound-var sites (all `[ -n`) |

Agent files: `agents/fix.md` has 8 script calls: guard ×2, fixstage ×5, fixcheck ×2, minus one shared line. Its resolver twin sets `VC_ROOT="${CLAUDE_PLUGIN_ROOT}"` (loader-substituted) with fallback `VIBE_CHECK_PLUGIN_ROOT`. `agents/codex-adversarial.md` has 1 prose guard call.

### Per-script counts (`$VC_ROOT/scripts/…`)
batch_card 13 · fixstage 12 · worktree_snap 7 · scope_trust 6 · scope_bind 6 · carry_state 5 · review_archive 4 · gitguard 4 · fixcheck 4 · gitsnap 3 · chunks 3 · finalize_gate 2 · codex_gate 2 · statepath 1 · select_files 1 · finalize_inputs 1 · diff_ranges 1 · dedup 1 · coverage 1 · coverage_gate 1 · codex_translate 1.

### Per-file counts (script invocations, all forms; for the lock's EXPECTED_COUNTS)
| File | Sites |
|------|------:|
| phases/review/50-fix-loop.md | 19 (18 VC_ROOT + 1 GUARD prose) |
| phases/shared/90-finalize.md | 13 (12 + 1 GUARD prose) |
| phases/review/05-state.md | 10 (9 + 1 GUARD prose) |
| agents/fix.md | 8 (6 + 2 GUARD) |
| phases/review/30-collect-score.md | 8 (7 + 1 SCORE) |
| phases/review/00-scope.md | 7 (6 + 1 GUARD) |
| phases/review/00-scope-all.md | 3 (2 + 1 GUARD) |
| phases/review/40-render-all.md | 3 |
| phases/deep-review/2c-codex-kickoff.md | 2 |
| phases/deep-review/01d-coverage.md | 2 (1 + 1 GUARD prose) |
| phases/review/05-state-all.md | 2 |
| phases/review/06-config.md | 2 (CONFIG) |
| phases/review/45-persist.md | 2 |
| phases/deep-review/30-codex-collect.md, 02-chunk-plan.md, 03-estimate-gate.md, 10-triage.md, 40-render.md | 1 each (10-triage line 10 holds 2: gitsnap + gitguard on one line) |
| agents/codex-adversarial.md | 1 (GUARD prose) |
| hooks/hooks.json | 1 (exec form) |

The planner should regenerate these counts with the lock's own regex (the full site table is below) rather than copy them. Line-level de-duplication (two calls on one line) differs by counting method.

<details><summary>Full site table (file:line · fence/prose · target · control context) — 91 rows</summary>

```
phases/shared/90-finalize.md:21  fence finalize_inputs.py  $(), case $? (0/4/5/* ; * = stop)
phases/shared/90-finalize.md:53  prose finalize_gate.py
phases/shared/90-finalize.md:57  fence review_archive.py  if $()
phases/shared/90-finalize.md:89  fence batch_card.py  if $()
phases/shared/90-finalize.md:153,170,188,208  fence batch_card.py  if
phases/shared/90-finalize.md:268  fence carry_state.py  if
phases/shared/90-finalize.md:293  prose $GUARD_PY
phases/shared/90-finalize.md:304  fence finalize_gate.py  if &&
phases/shared/90-finalize.md:305,318  fence review_archive.py  if
phases/deep-review/01d-coverage.md:28  prose $GUARD_PY
phases/deep-review/01d-coverage.md:65  fence coverage_gate.py  if $()
phases/deep-review/2c-codex-kickoff.md:88  fence codex_gate.py  if $() (else __CODEX_GATE_FAILED__)
phases/deep-review/2c-codex-kickoff.md:97  prose codex_gate.py
phases/deep-review/30-codex-collect.md:54  fence codex_translate.py  if $() (else __CODEX_UNTRANSLATABLE__)
phases/review/00-scope-all.md:45  fence $GUARD_PY  elif [ -n ] &&
phases/review/00-scope-all.md:75  fence select_files.py  if $() pipefail
phases/review/00-scope-all.md:104  fence worktree_snap.py take  (no branch; "empty on failure")
phases/review/00-scope.md:47,73,95  fence worktree_snap.py  (no branch)
phases/review/00-scope.md:65,90  fence scope_bind.py  ||
phases/review/00-scope.md:115  fence scope_bind.py  if $()
phases/review/00-scope.md:131  fence $GUARD_PY  [ -n ] && … || refuse
phases/review/02-chunk-plan.md:25  fence chunks.py  if $()
phases/review/03-estimate-gate.md:22  fence chunks.py  if $()
phases/review/05-state-all.md:22  fence statepath.py  if $() pipefail
phases/review/05-state-all.md:38  fence scope_bind.py  ||
phases/review/05-state.md:36  fence review_archive.py  if
phases/review/05-state.md:55  fence scope_bind.py  || exit 1
phases/review/05-state.md:85  fence scope_trust.py check  case $? (0|3 ok; * halt)
phases/review/05-state.md:102,123  fence scope_trust.py  if !
phases/review/05-state.md:132  prose $GUARD_PY
phases/review/05-state.md:141,152  fence carry_state.py  if $()
phases/review/05-state.md:168  fence scope_trust.py range-line --form stop  (no branch; prints STOP_LINE=)
phases/review/05-state.md:178  fence gitsnap.py take && gitguard.py reset  if
phases/review/06-config.md:27  prose $CONFIG_PY
phases/review/06-config.md:44  fence $CONFIG_PY  if [ -n ]; CONFIG_EXIT=$?
phases/review/10-triage.md:10  fence gitsnap.py && gitguard.py  if
phases/review/30-collect-score.md:14  fence gitsnap.py compare; case rc (* = "GIT STATE CHANGED" halt)
phases/review/30-collect-score.md:16,17  fence gitguard.py notices (inside the case)
phases/review/30-collect-score.md:82  fence diff_ranges.py  if $()
phases/review/30-collect-score.md:95,100,106  fence worktree_snap.py collect  (no branch; "always exits 0")
phases/review/30-collect-score.md:135  fence $SCORE_PY  $(); SCORE_EXIT=$?; step-5 fail-closed check
phases/review/40-render-all.md:19  fence coverage.py  if $()
phases/review/40-render-all.md:41  prose chunks.py
phases/review/40-render-all.md:52  fence dedup.py  if $()
phases/review/40-render.md:73  fence scope_trust.py range-line  (no branch)
phases/review/45-persist.md:73  fence scope_bind.py  ||
phases/review/45-persist.md:81  fence scope_trust.py record  (no branch)
phases/review/50-fix-loop.md:27,45,114  fence batch_card.py  if $()
phases/review/50-fix-loop.md:97,131,180,200,252  fence batch_card.py  if
phases/review/50-fix-loop.md:162,311  fence carry_state.py  if
phases/review/50-fix-loop.md:237,332  fence fixstage.py preflight; case rc (* = could not run)
phases/review/50-fix-loop.md:263  prose $GUARD_PY
phases/review/50-fix-loop.md:344  fence fixstage.py begin; case rc (* = refused)
phases/review/50-fix-loop.md:354  fence fixstage.py && fixcheck.py  if
phases/review/50-fix-loop.md:364  fence fixstage.py  if
phases/review/50-fix-loop.md:374  fence fixcheck.py after; echo rc (non-0 → undo)
phases/review/50-fix-loop.md:381  fence fixstage.py undo; case rc (* = errored)
phases/review/50-fix-loop.md:392  fence fixstage.py commit; case rc (0/3/4/5/*)
agents/codex-adversarial.md:114  prose $GUARD_PY
agents/fix.md:30,46  fence $GUARD_PY  if [ -n ] && … else refuse
agents/fix.md:78  fence fixstage.py begin; case rc
agents/fix.md:93  fence fixstage.py && fixcheck.py  if
agents/fix.md:113  fence fixstage.py  if
agents/fix.md:131  fence fixcheck.py after; echo rc
agents/fix.md:143  fence fixstage.py undo; case rc
agents/fix.md:167  fence fixstage.py commit; case rc
```
</details>

## Flag Choice: evidence for `-E -s`

| Question | Evidence | Verdict |
|---|---|---|
| Does `-E -s` block the PYTHONPATH sitecustomize marker? | R1/R4 vs C1. Also `usercustomize.py` via PYTHONPATH and `PYTHONSTARTUP` (startup only applies to interactive mode, but `-E` ignores it anyway) [VERIFIED] | Yes |
| Does `-s` matter beyond `-E`? | With fake `HOME`, a `usercustomize.py` and a `.pth` in `site.getusersitepackages()` ran under `-E` alone and did not run under `-E -s` [VERIFIED] | Yes, keep both. This gives a mutant that only a HOME-based fixture catches. |
| Sibling imports | 13 scripts import siblings. 11 insert their own folder first (`sys.path.insert`). `codex_translate.py` (imports `guard`) and `worktree_snap.py` (imports `diff_ranges`) rely on `sys.path[0]` = script folder. Under `-E -s`: all 31 non-test scripts start with no ImportError on 3.14 and 3.9. Under `-I`: those two fail [VERIFIED] | `-E -s` keeps them working; `-I` breaks them |
| Ambient `PYTHONSAFEPATH=1` on 2.15.0 | Without `-E`, `sys.path[0]` becomes stdlib, which would break those two scripts; with `-E` it is ignored [VERIFIED] | `-E` fixes a latent fragility |
| Minimum Python | `config.py` imports `tomllib` lazily and degrades to defaults below 3.11 ("tomllib unavailable (Python < 3.11)"). Phase 70 documents the fallback. `-E`/`-s` exist on every 3.x; `-P` only on 3.11+ [VERIFIED: config.py:374-378, probe /usr/bin/python3 3.9.6] | `-E -s` is safe across supported versions |
| Phase 66 Linux non-UTF-8 fix | The fix is `os.fsdecode` on git output (66-VERIFICATION.md:219; `TestClearableNonUtf8Folder`, `test_scope_trust.py` non-UTF-8 probe). Linux containers (3.11, 3.14): under `LC_ALL=C`/`POSIX`, Python enables UTF-8 mode itself (PEP 540), with or without `-E`. `fsdecode(b"repo\xff")` gives `'repo\udcff'` in every case. `-E` only drops a **user-set** override: with `LC_ALL=C PYTHONUTF8=0`, 2.15.0 gets ASCII and `-E` gets UTF-8; `PYTHONIOENCODING=latin-1` is ignored under `-E`. macOS is always UTF-8 [VERIFIED: docker `--network none` on local images python:3.11-slim, python:3.14-slim] | No regression for C/POSIX/UTF-8 locales. The only residual: a user who sets a non-UTF-8 **named** locale (e.g. ISO-8859-1) **and** `PYTHONUTF8=1` loses the override. `fsdecode` still round-trips under latin-1. LOW risk, record as a known difference. |
| Does `-E` change child processes? | `os.environ` keeps `PYTHONPATH` under `-E` [VERIFIED] | Children (git, `fixcheck.py`'s pytest runner, `fixstage.py`'s git hooks) inherit the env as on 2.15.0. This is by design: running repo tests and hooks is accepted fix-flow behavior, and git config is a documented prerequisite. |
| Does `-E -s` block `python3 ""`? | C2 | **No.** A same-call path guard is required. |

## Same-Call Guard Mechanism (HELP-02)

### Tier A: `"$VC_ROOT/scripts/<x>.py"` (79 sites): add `-E -s` only

The composed path can never be the empty string:
- empty or unset `VC_ROOT` (fresh shell, unresolved root) gives the absolute `/scripts/<x>.py`;
- Python refuses a nonexistent file with one stderr line (`can't open file '/scripts/x.py': [Errno 2] No such file or directory`) and **exit 2**, and runs nothing;
- once `-E -s` is present, startup code does not run either [VERIFIED: rc 2, no marker].

So D-04 holds in the same call without new text. D-05 "the step stops" then depends on each consumer's existing non-zero arm (see the consumer map).
- Cost: 6 bytes per site, about 474 bytes in total across all paths.
- Wording is the interpreter's, not vibe-check's.
- If the owner wants vibe-check wording at every site, each site needs an explicit `[ -f "$VC_ROOT/scripts/x.py" ] || { echo …; <stop>; }`. That is about +90 bytes × 79, roughly +7 KB of instruction text on every review path, which is material against the byte accounting the project publishes. **Recommendation: Tier A uses Python's line**, and the lock proves rc ≠ 0, one stderr line and no marker for every site with `VC_ROOT=""`.

### Tier B: bound variables (`$GUARD_PY` ×9, `$CONFIG_PY` ×2, `$SCORE_PY` ×1): explicit `[ -f "$VAR" ]` in the same command

Use `-f`, not `-n`:
- `[ -f ]` is false for empty, unset, missing **and directory** paths;
- a directory path holding `__main__.py` would run under `python3 <dir>`;
- `[ -n ]` misses missing paths and directories.

Recommended shapes, each keeping the consumer's existing arm:

```bash
# GUARD (fences 00-scope:131, 00-scope-all:45, agents/fix.md:30,:46): [ -n → [ -f, add -E -s; the else/|| arm already prints one refusal line
[ -f "$GUARD_PY" ] && python3 -E -s "$GUARD_PY" --root "$PWD/.planning" --path "$PWD/$PHASE_DIR" \
  || { echo "Phase resolution escaped .planning/ — refusing."; exit 1; }

# GUARD (the 5 prose commands): print the command the model must run, with the refusal inline
{ [ -f "$GUARD_PY" ] || { echo "vibe-check: guard.py path is empty or missing — path refused" >&2; false; }; } \
  && python3 -E -s "$GUARD_PY" --root "$(git rev-parse --show-toplevel)" --path "<file>"

# SCORE (30-collect-score:135): move/duplicate the fail-closed line INTO the invocation fence
[ -f "$SCORE_PY" ] || { echo "score.py not found under the trusted plugin root (\$VC_ROOT='$VC_ROOT') — scoring cannot run, review HALTED." >&2; exit 1; }
SCORED=$(printf '%s' "$FINDINGS_ENVELOPE_JSON" | python3 -E -s "$SCORE_PY")
SCORE_EXIT=$?

# CONFIG (06-config:43): -f, plus a visible notice in the else arm only when a path was expected
if [ -f "$CONFIG_PY" ]; then
  CONFIG_JSON=$(REPO_ROOT="$CONFIG_REPO_ROOT" … python3 -E -s "$CONFIG_PY"); CONFIG_EXIT=$?
else
  CONFIG_JSON=""; CONFIG_EXIT=0
  echo "vibe-check: config.py path is empty or missing — using default settings" >&2
fi
```

[ASSUMED wording] The refusal texts are drafts (Claude's discretion). Keep each to one line and name the helper; never print a traceback.

**`exit` in fences:** existing fences already use `exit 1` (05-state.md:55, 30-collect-score:118). That is established and fine in the Bash tool.

**Do not use `${VAR:?}`:** it ends the whole non-interactive shell, so the config degrade arm would become a halt, and bash and zsh word the error differently.

### Exit-code-2 collision audit

Python's missing-file exit code is 2. Several helpers use 2 themselves:
- guard: refuse;
- fixcheck `after`: no baseline;
- scope_trust: refused arguments.

A grep of every `case` arm in `phases/` and `agents/` found **no arm that treats 2 as success** [VERIFIED: grep]. Every exit-2 path lands in `*` (stop/errored/refused) or in the non-zero branch of an `if`. Two arms are honest about stopping but name the wrong cause:
- 90-finalize:21 `*` says "carry_state.py failed";
- 30-collect-score:14 `*` says "GIT STATE CHANGED DURING THE REVIEW".

Both still stop, which is acceptable under D-05. List them as known wording in the replay record.

## D-05 / D-06 Consumer Map (what "refuse" leads to, per consumer)

| Consumer class | Sites | 2.15.0 fallback on non-zero / empty output | D-06 fixture needed |
|---|---|---|---|
| Scorer `$SCORE_PY` | 30-collect-score:135 | halt (step 5 fail-closed check) | empty and missing `SCORE_PY` give one line, exit 1, no `SCORED`; never reaches render. Old side R2 shows rc 0 with empty output. |
| Config `$CONFIG_PY` | 06-config:44 | **empty:** silent defaults (CONFIG-01 "zero-config silence", 06-config:62). **Missing (non-empty):** python exit 2, so `CONFIG_EXIT≠0` and one config-health warning plus defaults (06-config:63) | empty and missing both give defaults plus one visible line. **Intended difference vs 2.15.0:** the empty arm gains a visible line (D-04/D-05). Update the 06-config:62 prose and name it in the replay. |
| Guard `$GUARD_PY` | 9 sites | refuse (path not contained, so the file is skipped or the run halts) | empty gives one line and non-zero, and the caller's refuse arm runs. Old side R3 shows rc 0 (approves!). |
| `if X=$(python3 …)` / `if python3 …` consumers | ≈45 sites | else arm prints a halt/uncertain line, or `exit 1` | sample each distinct else arm with `VC_ROOT=""`; none prints the success line |
| `case $rc` consumers (fixstage/fixcheck/scope_trust check/gitsnap) | ≈14 | `*` arm = stop/errored | rc 2 lands in `*` (table-driven test) |
| **No-branch consumers** | worktree_snap take (00-scope:47,73,95; 00-scope-all:104), worktree_snap collect (30-collect-score:95,100,106), scope_trust range-line (05-state:168, 40-render:73), scope_trust record (45-persist:81), gitguard notices (30-collect-score:16,17) | The prose says the helper "prints … empty on failure, never an error" or "always exits 0". A missing script prints **nothing** on stdout. | **Highest D-06 risk.** Prove that the prose maps "no `NAME=` line printed" to the documented degrade, never to success. Examples: an absent `REVIEWED_SNAPSHOT=` must mean the empty-snapshot re-ask path, and an absent `STOP_LINE=` must not lead to a fabricated "No new changes" stop. The house pattern for this is the "If the fence prints neither … STOP" sentence (06-config:52, 00-scope). Where a fence lacks it, adding one line is the minimal fix. Otherwise record the existing degrade as the 2.15.0 fallback. |

## Hook (D-07 / D-08 / D-09)

How Claude Code runs it [CITED: code.claude.com/docs/en/hooks]:
- Exec form (`args` present) spawns `command` directly; there is no shell. `${CLAUDE_PLUGIN_ROOT}` is substituted into each arg as a plain string and also exported as an env var.
- PreToolUse **exit 2 blocks**, and stderr becomes the block message: Claude gets it as the tool error, prefixed `PreToolUse:<Tool> hook error: [<command>]: …`, and the user sees the hook error in the transcript.
- Another non-zero exit, a hook that **cannot start** (command not on PATH), or a timeout is a **non-blocking** error, so the call proceeds unless `onFailure: "block"` is set.

So in 2.15.0:
- missing script: python exits 2, which blocks (cryptic message);
- missing `python3`: the hook cannot start, which fails open. This residual is documented in the gitguard.py docstring (line 132).

**Recommended `hooks.json` entry:**

```json
{
  "type": "command",
  "command": "sh",
  "args": ["-c",
           "[ -f \"$1\" ] || { echo \"vibe-check: the git-safety hook script is missing ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code.\" >&2; exit 2; }; exec python3 -E -s \"$1\" hook",
           "vibe-check-gitguard",
           "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"],
  "timeout": 10
}
```

Prototype results [VERIFIED: spawned as an argv list, no shell, `PYTHONPATH=.`, repo with sitecustomize]:
- **present** + deny payload: rc 2, stderr and stdout **identical** to the 2.15.0 direct form;
- **empty root**: rc 2, one-line message naming `/scripts/gitguard.py`;
- **stale root**: rc 2, same message;
- no marker in any case.

Notes for the planner:
- **Message accuracy:** the matcher is `Bash|Agent|Task|Write|Edit|MultiEdit|NotebookEdit|EnterWorktree|ExitWorktree`. Read/Grep are not blocked, so do not say "every tool call". The block hits **every session** where the plugin is enabled, including the main session, because the script that would check `agent_id` cannot run. That is why the recovery must happen in a separate terminal (D-08).
- **Recovery commands** [VERIFIED: `claude plugin --help` on this machine; `vibe-check@thejuran` 2.15.0 installed at user scope]:
  - Use `claude plugin uninstall vibe-check@thejuran` then `claude plugin install vibe-check@thejuran`, then relaunch.
  - Prefer that over `claude plugin update`: memory records that `update` no-ops on a same-version cache.
  - `claude plugin disable vibe-check@thejuran` is an emergency alternative.
  - The stale-root case after a mid-session `claude plugin update` is cured by relaunch alone. The message could say "(or, if you just updated vibe-check, relaunch Claude Code)". [ASSUMED: owner may prefer fewer words.]
- **D-09 byte-identity:** `exec` replaces `sh` with the same python process, so stdin, stdout, stderr, rc, `sys.argv[0]` and `__file__` are unchanged. The only behavior change is the startup flags (`-E -s`), which is the HELP-01 intended difference. Prove it with a differential over the existing `HOOK_CASES` corpus (`test_gitguard.py`): spawn the **literal** `hooks.json` entry of each side (d5acc19 materialized vs candidate) in a clean env, and compare rc/stdout/stderr byte for byte.
- **Residual unchanged:** `python3` missing → `sh` reports exit 127 → non-blocking, fails open, as in 2.15.0 (only the notice text differs). Update the gitguard.py docstring residual list and add "script missing fails closed (D-07)".
- **Windows:** in exec form the command must resolve to a real executable. `sh` is usually not on the Windows PATH outside Git Bash, so the hook could not start there and would fail open. Today's `python3` command has a similar Windows risk. [ASSUMED] vibe-check targets macOS/Linux (all fences are bash). Record this, do not solve it.
- **`test_gitguard.py::_hooks_json_problems`** pins `command == "python3"` and the exact `args`. Update it in lockstep and keep its matcher mutant.
- **`test_inline_python_isolated.py`** scans `hooks/hooks.json` for inline `python3 -c`. The `sh` wrapper contains `exec python3 -E -s "$1" hook`, which is not inline, so its EXPECTED_COUNTS are unaffected. Verify.

## Architecture Patterns

### Data flow

```
model reads phase file ──► Bash call (zsh/bash, fresh shell)
        │                        │
        │                        ├─ [Tier B] [ -f "$VAR" ] ── false ─► one refusal line ─► consumer's existing arm (halt / defaults / refuse)
        │                        │                └─ true ─┐
        │                        ├─ [Tier A] "$VC_ROOT/scripts/x.py" (never empty) ─┐
        │                        ▼                                                  ▼
        │                  python3 -E -s <abs path> … ── missing ─► "can't open file" rc 2 ─► consumer's non-zero arm
        │                        │ present
        │                        ▼
        │                  helper runs: sys.path[0]=scripts/ (siblings OK); no PYTHON*, no user site
        ▼
Claude Code tool call ─► PreToolUse matcher ─► exec: sh -c '<guard>; exec python3 -E -s "$1" hook' _ <root>/scripts/gitguard.py
                                                  ├─ missing ─► stderr recovery line, exit 2 ─► BLOCK (all sessions)
                                                  └─ present ─► gitguard.py hook (unchanged decision) ─► 0 allow / 2 deny
```

### Recommended file layout (new/changed)
```
plugins/vibe-check/
├── hooks/hooks.json                          # sh exec-form wrapper
├── phases/**.md, agents/fix.md, agents/codex-adversarial.md   # -E -s on 91 sites; [ -f ] on 12 bound-var sites
├── phases/review/06-config.md                # empty-arm notice; CONFIG-01 prose update
├── scripts/gitguard.py                       # docstring residuals only (no logic change)
├── scripts/test_helper_invocation_safe.py    # NEW tree-wide lock + repro + differential + mutants
├── scripts/test_inline_python_isolated.py    # docstring + test_a_shipped_script… updated to -E -s
└── README.md                                 # NEW (D-10 note), see Open Questions
```

### Pattern: literal-old materializer (reuse)
`test_scope_bind_prose.py:105` `materialize_v215_scope` writes the d5acc19 files as raw bytes into a temp plugin root. `test_materializer_is_literal_d5acc19` proves blob identity with `git rev-parse` against `git hash-object`. Also reuse:
- `old_fence(root, rel, needle)` to extract one Bash fence by needle;
- `tccv.substitute` to fill placeholders;
- `tpng.run_bash(script, cwd, extra_env)` to run `/bin/bash -s` with `VC_ROOT`/`GUARD_PY` env (pass `VC_ROOT=<old root>` for the old side).

The old side must materialize the **scripts** too (statepath.py, score.py, guard.py, config.py, gitguard.py), not only the phase files.

### Pattern: planted marker (reuse)
`test_inline_python_isolated.Planted` uses a temp dir with a planted module that only creates a marker file. Extend it with:
- `sitecustomize.py`, `usercustomize.py` and `__main__.py` markers;
- a fake `HOME` with a user-site `usercustomize.py` (path from `site.getusersitepackages()` under that HOME, computed with the same interpreter) to catch the `-s` mutant;
- `PYTHONPATH=.` to catch the `-E` mutant.

### Pattern: tree-wide lock with pinned counts
Copy `test_inline_python_isolated.py` (`instruction_files()`, `EXPECTED_COUNTS`, a scan self-test `test_the_scan_catches_each_form`). The new regex must find a `python3` (or `python`, `python3.N`, `/usr/bin/python3`) command word followed by options and then a script operand (`"$VC_ROOT/scripts/…"`, `"$GUARD_PY"`, `"$CONFIG_PY"`, `"$SCORE_PY"`, or any `scripts/…py`), including:
- options with values (`-X utf8`, `-W ignore`);
- combined short options (`-Es`);
- line continuations;
- `hooks.json` args.

A **relative** script operand (`python3 scripts/x.py`) is always a lock failure. This covers part of R2-WR-03 for script calls only; R2-WR-03 for inline commands stays carried.

### Anti-Patterns to Avoid
- **`-I` on script calls:** breaks two scripts (above).
- **`[ -n "$VAR" ]` as the path check:** misses missing paths and directories.
- **`${VAR:?}`:** ends the shell, turning a degrade into a halt.
- **Shell-form hook with `${CLAUDE_PLUGIN_ROOT}` spliced into code:** quoting breaks on unusual paths.
- **A wrapper *script* for helper calls:** its own path would be just as empty or unresolved. A guard cannot live in a file it has to locate.
- **One-sided parity tests** (memory: decorative guards). Every "unchanged from 2.15.0" claim needs the literal old fence or hook run beside the candidate.
- **Running helper smoke tests via `sys.executable script.py`:** that skips the flags. The lock must execute the command text extracted from the instruction file.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Ignoring env startup | Code in each script that scrubs `sys.path`/`os.environ` | `-E -s` on the command line | `sitecustomize` runs **before** the script's first line; in-script code is too late. |
| Fence extraction | New markdown parser | `test_cross_call_vars.bash_fences`, `read_rel`, `substitute` | Already handles tildes/backticks and indentation; used by Phases 63–68. |
| Old-side code | Re-typed 2.15.0 commands | `git show d5acc19:<path>` materializer + blob-identity test | Re-typing is how earlier parity tests went one-sided. |
| Temp git repos | Ad-hoc `git init` | `gitfixture.make_repo/write/git`, `clean_env()` | Nulls global git config and strips `GIT_*` vars. |
| Hook spawning in tests | `sys.executable gitguard.py hook` | Parse `hooks.json`, substitute `${CLAUDE_PLUGIN_ROOT}`, `subprocess.run(argv)` without a shell | Exercises the real argv Claude Code spawns (docs: exec form = no shell). |

## Common Pitfalls

### Pitfall 1: Literal command needles in existing tests
**What goes wrong:** about 20 prose tests pin exact strings such as `'python3 "$VC_ROOT/scripts/scope_trust.py" record --root '` and fail once `-E -s` is inserted.
**Where** [VERIFIED: grep]: test_carry_writers:271-284, test_finalize_archive_prose:54,138-158, test_fixcommit:566, test_git_safety_prose:303, test_diff_ranges:1204, test_finalize_inputs:1384,1433, test_fix_loop_card:507-510,2440, test_finalize_card:1016-1019,1711, test_scope_bind_prose:662, test_gitguard:41, test_lane_gating:366, test_pasted_name_guard:224, test_resolver:388-389,574, test_scope_trust_prose:37, test_statepath:455, test_cross_call_vars:639,745,1271, test_inline_python_isolated:155,237-249.
**How to avoid:** update the needles in the same commit as the prose change.
- Do **not** update needles that deliberately describe the **old** side; check each one for "frozen old needle" intent (e.g. `test_scope_bind_prose` keeps `OLD_*` constants).
- `test_resolver.py:574` counts `'python3 "$GUARD_PY" --root "$GREPO"'` occurrences (2). Recount after the change.

### Pitfall 2: The guard approves on empty path (R3)
**What goes wrong:** for the guard, `__main__.py` exiting 0 is read as "contained". It is code execution and a bypass in the same step.
**How to avoid:** prove the guard path with a dedicated test per guard site (fence and prose), old side rc 0 versus candidate non-zero.

### Pitfall 3: The config arm goes from silent to visible
**What goes wrong:** D-05's "visible notice" turns 2.15.0's silent empty-`CONFIG_PY` arm (CONFIG-01) into a printed line.
**How to avoid:** name it as an intended difference in the replay record, and update the 06-config.md:60-62 prose. `test_config.py:58,344` "zero-config silence" concerns an absent **`.vibe-check.toml`** with a reader present, which is unaffected. Verify.

### Pitfall 4: No-branch consumers report success on empty output
**What goes wrong:** see the consumer map. A missing `worktree_snap.py`/`scope_trust.py` prints nothing, and the prose may let the model carry on as if the step ran.
**Warning sign:** a fence without a "If the fence prints neither … STOP" sentence.

### Pitfall 5: zsh vs bash
**What goes wrong:** the Bash tool runs zsh. Both shells pass a quoted empty `"$X"` as an empty argument, so `python3 -E -s "$X"` runs `__main__.py` under zsh too [VERIFIED], and `[ -f ""` is false in both.
**How to avoid:** run each behavioral fence test under `/bin/bash` and `zsh`. CI installs zsh, so there is no Linux skip.

### Pitfall 6: macOS interpreter path in Python's message
**What goes wrong:** the Tier A refusal line starts with the framework binary path (`/opt/homebrew/Cellar/…/Python.app/Contents/MacOS/Python: can't open file …`).
**How to avoid:** match on `can't open file` and the script path, never on the prefix.

### Pitfall 7: The Linux-only encoding path
**What goes wrong:** the non-UTF-8 folder probes skip on macOS (3 known skips).
**How to avoid:** keep them green in CI after the change. The container probe in this research shows no difference under `-E` for C/POSIX locales.

### Pitfall 8: Byte accounting
**What goes wrong:** `-E -s` adds about 550 bytes across instruction files, and the Tier B guards add about 1–1.5 KB. The README publishes per-path byte deltas each release.
**How to avoid:** the planner should record the per-path deltas for Phase 71. Footprint tests pin baseline revisions only (`test_footprint.py`, `test_path_records.py`) and are not affected [VERIFIED].

### Pitfall 9: Linked-worktree suite failures
**What goes wrong:** 68-VERIFICATION notes 5 unnamed failures in a linked worktree (missing local data), with `use_worktrees: true`.
**How to avoid:** take the phase gate suite from the main checkout.

## Code Examples

### Run a helper command form exactly as written, in a planted dir (sketch)
```python
# Source: pattern of test_inline_python_isolated.Planted + test_pasted_name_guard.run_bash
env = {"PATH": os.environ["PATH"], "PYTHONPATH": ".", "HOME": fake_home,
       "VC_ROOT": plugin_root, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
proc = subprocess.run([shell, "-s"], input=(fence + "\n").encode(), cwd=planted_repo,
                      env=env, capture_output=True, timeout=60)
assert not markers(planted_repo)          # sitecustomize / usercustomize / __main__ never ran
```

### Spawn the literal hooks.json entry (no shell)
```python
# Source: code.claude.com/docs/en/hooks (exec form: placeholders substituted per arg, no shell)
hook = json.load(open(HOOKS_JSON))["hooks"]["PreToolUse"][0]["hooks"][0]
argv = [hook["command"]] + [a.replace("${CLAUDE_PLUGIN_ROOT}", root) for a in hook["args"]]
proc = subprocess.run(argv, input=payload.encode(), cwd=repo, env=env, capture_output=True, timeout=10)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `-I` as the universal "safe" flag | `-E -s` when the script folder must stay on `sys.path`; `-I` for `-c` inline | `-P`/`PYTHONSAFEPATH` added in 3.11; `-I` implies `-P` since 3.11 [CITED: docs.python.org cmdline] | 63-REVIEW-2 WR-01 already noted "-I is not a drop-in … removes the script's folder on newer versions". Confirmed. |
| Shell-form hooks | Exec form (`args`) recommended for path placeholders | current Claude Code docs | Keep exec form. The wrapper is `sh` spawned in exec form with the path as `$1`. |
| `onFailure` unset | `onFailure: "block"` (v2.1.295+) makes can't-start, timeout and other exits block [CITED: hooks docs] | recent | **Not recommended here:** it would turn "python3 missing" and **timeouts** into blocks of every Bash call in every session. That is a product change outside D-07's scope (missing script only). |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Refusal wording drafts (guard/config/score/hook lines) are acceptable | Same-Call Guard, Hook | Wording churn only; owner may edit (Claude's discretion per CONTEXT) |
| A2 | Tier A may rely on Python's own "can't open file" line instead of vibe-check wording | Same-Call Guard Tier A | If the owner reads D-04 as "vibe-check-worded line at every site", about 7 KB of extra instruction text is needed. Surface it at plan review as a product tradeoff. |
| A3 | vibe-check targets macOS/Linux only; the `sh` exec-form hook not starting on Windows (fails open, as `python3` may today) is acceptable | Hook | Windows users would lose the guard; no evidence of Windows users |
| A4 | Recovery message may also mention "relaunch only" for the stale-after-update case | Hook | Message length only |
| A5 | `plugins/vibe-check/README.md` (new file) is the right home for the D-10 note, rather than the root README | Open Questions | Phase 70 builds that file anyway; low risk |
| A6 | Users with a named non-UTF-8 locale plus `PYTHONUTF8=1` are negligible | Flag Choice | Such a user would see latin-1 stdio in helpers; `fsdecode` still round-trips |

## Open Questions (RESOLVED)

1. **Where the D-10 README note lives.**
   - What we know: CONTEXT names `plugins/vibe-check/README.md`, which **does not exist** [VERIFIED]. Phase 70 SC1 creates it as a standalone README of at least 40 prose words. The root `README.md` has a "Requirements" section (line 137) and a "Limitations" section (line 373). It is also locked by `test_gitguard.py` for the WebFetch/MCP boundary sentence.
   - Recommendation: create `plugins/vibe-check/README.md` now with a title, a one-line description, and the D-10 note verbatim, and lock the exact sentence with a test (like `BOUNDARY_SENTENCE`). Phase 70 expands around it. Optionally add the same sentence under root "Requirements". If so, lock both copies so they cannot drift.
   - Creating the file adds a `.md` under the plugin root, which `test_inline_python_isolated.instruction_files()` scans. The note contains no `python3 -c` text, so there is no effect.
   - RESOLVED: 69-06 Task 1 creates `plugins/vibe-check/README.md` with the D-10 note and adds the same note to the root `README.md`; both copies are locked to one constant (`HELPER_SAFETY_NOTE`) with drop and reword mutants per copy.
2. **No-branch consumers (Pitfall 4).**
   - What's unclear: whether each existing prose fallback already prevents a fabricated success when the helper prints nothing.
   - Recommendation: the planner adds one task that walks the 11 no-branch sites with `VC_ROOT=""`. For each site, either cite the existing stop sentence, or add a minimal "prints nothing → STOP" sentence (the house pattern), test-first.
   - RESOLVED: 69-05 walks the 11 no-branch fences and the 3 prose sites with `VC_ROOT=""` (Task 2), proves each "continue with a fallback" ruling safe with a fixture or turns it into a stop, and locks one stated outcome per fence (cite the existing sentence, or add one, test-first; Task 3).
3. **Baseline suite count.** RESOLVED: 5317 passed, 3 known skips, on `7a7bb828` (see Validation Architecture).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| python3 (Homebrew) | suite, probes | ✓ | 3.14.5 | — |
| /usr/bin/python3 | older-interpreter compatibility probe | ✓ | 3.9.6 | — |
| zsh | fence runs under the Bash tool's shell | ✓ (macOS); CI installs it | — | — |
| git (full history incl. d5acc19) | materializer | ✓ | — | CI uses `fetch-depth: 0` |
| docker + local `python:3.11-slim`, `python:3.14-slim` | optional Linux encoding probe (`--network none`) | ✓ | 29.9.3 | CI Linux run covers it |
| pytest | suite | ✓ (CI pins 9.0.3) | — | — |
| claude CLI | verifying recovery commands | ✓ | — | — |

No blocking gaps.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (CI pins 9.0.3) running unittest-style classes |
| Config file | none (CI flags in `.github/workflows/*.yml`) |
| Quick run command | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_helper_invocation_safe.py plugins/vibe-check/scripts/test_inline_python_isolated.py plugins/vibe-check/scripts/test_gitguard.py` |
| Full suite command | `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` |
| Baseline | 5317 passed, 3 skipped (known macOS non-UTF-8 folder skips), 8625 subtests, exit 0, about 900 s. Phase 68 verifier on `9ee54fc8`. Since then the only change under `plugins/`, `.github/` and `docs/` is `test_scope_bind_prose.py` (+30/−9, review fixes squashed into `ff91927d`), **Re-run in this research session on `7a7bb828` (main checkout): 5317 passed, 3 skipped (the same three macOS non-UTF-8 skips: `test_closeout_fresh.py:1630`, `:1638`, `test_scope_trust.py:1204`), 8625 subtests, exit 0, 887 s.** This is the baseline. |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| HELP-01 | R1/R4 reproduce on d5acc19 (old side only; pass before and after) | integration (real fences, materialized old tree, bash + zsh) | `pytest -q test_helper_invocation_safe.py -k Repro999_43` | ❌ Wave 0 |
| HELP-01 | Every inventoried site carries `-E -s`; pinned per-file counts; scan self-test includes `-X utf8`, `-Es`, continuation and relative-path shapes | static lock + mutants | `pytest -q test_helper_invocation_safe.py -k "Scan or Counts"` | ❌ Wave 0 |
| HELP-01 | Each site's interpreter+flags prefix, run on the real script in a planted dir with `PYTHONPATH=.` and fake-HOME user site, shows no marker. Mutants: drop `-E` gives the PYTHONPATH marker; drop `-s` gives the user-site marker. | behavioral | `pytest -q test_helper_invocation_safe.py -k Planted` | ❌ Wave 0 |
| HELP-01 | Sibling imports work: `codex_translate.py` and `worktree_snap.py` (plus one inserting script) run through their real fence form under `-E -s`. A `-I` mutant gives ModuleNotFoundError. | behavioral | `pytest -q test_helper_invocation_safe.py -k Sibling` | ❌ Wave 0 |
| HELP-01 | Hook: the literal hooks.json argv with `PYTHONPATH=.` shows no marker | behavioral | `pytest -q test_helper_invocation_safe.py -k Hook` | ❌ Wave 0 |
| HELP-02 | Bound-var sites: `[ -f "$VAR" ]` in the same command (static). Empty, unset, missing and directory all give one stderr line, no `__main__` marker, and the consumer's arm (score halts, config defaults + notice, guard refuses). Old side R2/R3: marker present, guard rc 0. | static + behavioral (bash + zsh) + differential | `pytest -q test_helper_invocation_safe.py -k "BoundVar or Repro"` | ❌ Wave 0 |
| HELP-02 | Tier A: every `$VC_ROOT` site with `VC_ROOT=""` gives rc ≠ 0, `can't open file`, and no marker | behavioral, table-driven over the inventory | `pytest -q test_helper_invocation_safe.py -k TierA` | ❌ Wave 0 |
| HELP-02 / D-06 | Per consumer class: the refusal never prints the success line or writes state (sample each distinct arm; all 11 no-branch sites) | behavioral | `pytest -q test_helper_invocation_safe.py -k D06` | ❌ Wave 0 |
| HELP-02 / D-07/08 | Hook with empty or stale root: rc 2, one line containing `vibe-check@thejuran`, `separate terminal`, `relaunch`; no python ran | behavioral | `pytest -q test_helper_invocation_safe.py -k HookMissing` | ❌ Wave 0 |
| HELP-02 / D-09 | Hook differential: literal d5acc19 hooks.json + gitguard.py vs candidate over `HOOK_CASES`, clean env, gives identical rc/stdout/stderr | differential | `pytest -q test_helper_invocation_safe.py -k HookDifferential` | ❌ Wave 0 |
| HELP-02 | Normal calls unchanged: sampled fences (statepath, score, config, guard ×2, gitsnap) give identical output on d5acc19 vs candidate in a clean env | differential | `pytest -q test_helper_invocation_safe.py -k Differential` | ❌ Wave 0 |
| D-10 | README note sentence present verbatim (and in every copy if duplicated) | static + mutant | `pytest -q test_helper_invocation_safe.py -k Readme` | ❌ Wave 0 |
| contract | `hooks.json` static contract updated (`sh` exec form, args, matcher, timeout ≤ 10) | static + matcher mutant | `pytest -q test_gitguard.py -k HooksJson` | ✅ (update) |
| regression | Existing needle tests updated; full suite green, no new skip | full | full suite command | ✅ |

### Sampling Rate
- **Per task commit:** quick run command plus the specific prose test files whose needles changed.
- **Per wave merge:** full suite command.
- **Phase gate:** full suite green on the main checkout (not a linked worktree), with Linux CI green on the pushed commit, before `/bm:verify-work`.

### Wave 0 Gaps
- [ ] `plugins/vibe-check/scripts/test_helper_invocation_safe.py`: inventory scan and counts, Repro999_43 (old side), planted behavioral, Tier A, bound-var, D-06 consumers, hook missing/differential, README lock, mutants. Reuse `test_cross_call_vars`, `test_pasted_name_guard.run_bash`, `test_scope_bind_prose` materializer helpers, `gitfixture`, and `test_gitguard.HOOK_CASES`/`_payload`.
- [ ] Old-side materializer must include scripts (`statepath.py`, `score.py`, `guard.py`, `config.py`, `gitguard.py`, `gitsnap.py`) and `hooks/hooks.json` at d5acc19, with a blob-identity test.
- [ ] No framework install needed.

## Security Domain

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | yes (guard.py containment decisions) | same-call `[ -f ]` so an empty guard path can never "approve" |
| V5 Input Validation | yes (paths, env) | `-E -s` ignores env-controlled interpreter config; existing PATH_RE and guard.py stay |
| V6 Cryptography | no | — |
| V10 Malicious Code / V14 Configuration | yes | interpreter flags in the command text; hook fails closed on a missing script |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Repo `sitecustomize.py`/`usercustomize.py` reached via ambient `PYTHONPATH` or the user site | Elevation of privilege / Tampering | `-E -s` on every script call and on the hook |
| Empty interpreter operand runs cwd `__main__.py` | Elevation of privilege | `[ -f "$VAR" ]` in the same call; composed `$VC_ROOT/…` paths are never empty |
| Guard exit code forged by repo code (R3) | Spoofing / Elevation | Guard never runs without `[ -f ]`; refusal is non-zero |
| Missing hook script disabling the git-safety guard | Tampering (reviewed repo git state) | Hook wrapper fails closed (exit 2) with out-of-session recovery |
| Child processes inheriting `PYTHONPATH` (fixcheck's pytest, git hooks) | — | By design. Running repo tests/hooks after an owner-accepted fix is existing behavior; documented prerequisite (D-10), not in scope |
| `NODE_OPTIONS`/git config in the codex companion and git calls | — | Out of scope (milestone exclusion: git/node configuration is a documented prerequisite) |

## Sources

### Primary (HIGH confidence)
- Offline probes in this session: reproductions R1–R5, C1–C2 on `git archive d5acc19`; flag matrix on 3.14.5 and 3.9.6; Linux containers 3.11.18 and 3.14.10 with `--network none`; zsh empty-path and `[ -f ]` behavior; `-I` and `-E -s` import smoke of all 31 shipped scripts; hook wrapper prototype vs the 2.15.0 direct form.
- Repo code: `phases/shared/01-bootstrap.md`, `phases/review/{00-scope,00-scope-all,05-state,05-state-all,06-config,30-collect-score,40-render,45-persist,50-fix-loop}.md`, `phases/shared/90-finalize.md`, `agents/{fix,codex-adversarial}.md`, `hooks/hooks.json`, `scripts/{gitguard,config,finalize_inputs,fixcheck,fixstage}.py`, tests `test_inline_python_isolated.py`, `test_cross_call_vars.py`, `test_scope_bind_prose.py`, `test_pasted_name_guard.py`, `test_gitguard.py`.
- https://code.claude.com/docs/en/hooks: exec vs shell form, placeholder substitution, PreToolUse exit-2 block semantics, can't-start/timeout = non-blocking, `onFailure`.
- `claude plugin --help` / `uninstall --help` / `update --help` on this machine; `claude plugin list` shows `vibe-check@thejuran` 2.15.0 at user scope.

### Secondary (MEDIUM confidence)
- docs.python.org/3/using/cmdline.html (`-E`, `-s`, `-I`, `-P`), cited from knowledge and consistent with every probe.
- `.planning/milestones/v2.15-phases/63-…/63-REVIEW-2.md` WR-01/02/03; ROADMAP 999.38/999.43; 66-VERIFICATION.md:219 (Linux fsdecode fix); 68-VERIFICATION.md (suite baseline); 48-RESEARCH.md (why exec form was chosen).

### Tertiary (LOW confidence)
- None relied on.

## Metadata

**Confidence breakdown:**
- Standard stack (flags, guard shape, hook form): HIGH. Every claim was probed on both shells and on 3 interpreter versions plus Linux.
- Inventory: HIGH for counts by regex. The planner should regenerate them with the lock's own regex.
- Consumer fallbacks (D-05/D-06): MEDIUM. Branch structure was read for every site, but the 11 no-branch sites need the per-site walk in Open Question 2.
- Pitfalls: HIGH (grep-verified needle list; exit-2 audit).

**Research date:** 2026-11-30
**Valid until:** 2026-12-30 (stable interpreter semantics; re-check the hooks docs if Claude Code updates)

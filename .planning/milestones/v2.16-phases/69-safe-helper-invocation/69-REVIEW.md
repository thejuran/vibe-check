---
phase: 69-safe-helper-invocation
reviewed: 2026-11-30T21:47:48Z
depth: standard
files_reviewed: 42
files_reviewed_list:
  - README.md
  - plugins/vibe-check/README.md
  - plugins/vibe-check/agents/codex-adversarial.md
  - plugins/vibe-check/agents/fix.md
  - plugins/vibe-check/hooks/hooks.json
  - plugins/vibe-check/phases/deep-review/01d-coverage.md
  - plugins/vibe-check/phases/deep-review/2c-codex-kickoff.md
  - plugins/vibe-check/phases/deep-review/30-codex-collect.md
  - plugins/vibe-check/phases/review/00-scope-all.md
  - plugins/vibe-check/phases/review/00-scope.md
  - plugins/vibe-check/phases/review/02-chunk-plan.md
  - plugins/vibe-check/phases/review/03-estimate-gate.md
  - plugins/vibe-check/phases/review/05-state-all.md
  - plugins/vibe-check/phases/review/05-state.md
  - plugins/vibe-check/phases/review/06-config.md
  - plugins/vibe-check/phases/review/10-triage.md
  - plugins/vibe-check/phases/review/30-collect-score.md
  - plugins/vibe-check/phases/review/40-render-all.md
  - plugins/vibe-check/phases/review/40-render.md
  - plugins/vibe-check/phases/review/45-persist.md
  - plugins/vibe-check/phases/review/50-fix-loop.md
  - plugins/vibe-check/phases/shared/90-finalize.md
  - plugins/vibe-check/scripts/gitguard.py
  - plugins/vibe-check/scripts/test_carry_writers.py
  - plugins/vibe-check/scripts/test_cross_call_vars.py
  - plugins/vibe-check/scripts/test_diff_ranges.py
  - plugins/vibe-check/scripts/test_finalize_archive_prose.py
  - plugins/vibe-check/scripts/test_finalize_card.py
  - plugins/vibe-check/scripts/test_fix_loop_card.py
  - plugins/vibe-check/scripts/test_fixcommit.py
  - plugins/vibe-check/scripts/test_git_safety_prose.py
  - plugins/vibe-check/scripts/test_gitguard.py
  - plugins/vibe-check/scripts/test_helper_consumers.py
  - plugins/vibe-check/scripts/test_helper_invocation_safe.py
  - plugins/vibe-check/scripts/test_hook_invocation_safe.py
  - plugins/vibe-check/scripts/test_inline_python_isolated.py
  - plugins/vibe-check/scripts/test_lane_gating.py
  - plugins/vibe-check/scripts/test_pasted_name_guard.py
  - plugins/vibe-check/scripts/test_resolver.py
  - plugins/vibe-check/scripts/test_scope_bind_prose.py
  - plugins/vibe-check/scripts/test_scope_trust_prose.py
  - plugins/vibe-check/scripts/test_statepath.py
findings:
  critical: 1
  warning: 3
  info: 2
  total: 6
status: issues_found
---

# Phase 69: Code Review Report

**Reviewed:** 2026-11-30T21:47:48Z
**Depth:** standard
**Files Reviewed:** 42
**Status:** issues_found

## Narrative Findings (AI reviewer)

## Summary

I reviewed the `a6e848a4..HEAD` diff: the `sh` exec-form hook wrapper, the `-E -s` flags on all 91 instruction-file calls, the `[ -f "$VAR" ]` same-call checks on `$GUARD_PY`/`$CONFIG_PY`/`$SCORE_PY`, the D-06 sentences, the READMEs and the three new test files.

What held up:
- The hook wrapper passes the plugin path as `$1`, so it is never part of the shell text. Quoting is correct under sh/dash.
- Prose guard commands use `if …; then python3 …; else …; false; fi`, which returns the right exit code in both bash and zsh.
- The new tests are mostly behavioural: real fences are run in bash and zsh, with two-sided differentials against the literal d5acc19 text. They are not decorative.
- The hook tests (63) pass locally.

The main problem: `-E` makes the git-safety hook ignore `PYTHONUTF8`, and the hook decodes stdin with the locale codec. I reproduced a fail-open in which a review agent's `git stash pop` is allowed. Other issues:
- The new 05-state.md stop-line sentence is worded so that it does not fire in the case it was written for.
- The Tier A "runs nothing" claim depends on `/scripts/<name>.py` not existing on the machine.
- No live check covers the normal (script-present) path of the rewritten hook.

## Critical Issues

### CR-01: Git-safety hook fails open for review agents under a non-UTF-8 locale; `-E` removes the `PYTHONUTF8=1` workaround

**File:** `plugins/vibe-check/hooks/hooks.json:11` (with `plugins/vibe-check/scripts/gitguard.py:1514-1518`, `1354-1357`)
**Issue:** `gitguard.py hook` reads stdin as text in the locale encoding (`sys.stdin.read()`). A `UnicodeDecodeError` is a `ValueError`, so `run()` catches it and returns 0, which allows the call. Under a named non-UTF-8 locale, any command containing a byte sequence the codec rejects is therefore allowed, including commands from guarded review agents. An attacker-authored diff can get a review agent to add such a comment through prompt injection. Before this phase, setting `PYTHONUTF8=1` avoided this. With `-E`, that variable is ignored, so those users lose the guard. This also makes the D-09 claim ("byte-for-byte unchanged when the script is present") false for them. Research assumption A6 and REPLAY residual 5 looked only at helper stdio and missed this hook fail-open.

Reproduced with the live `gitguard.py`. The payload is a review agent (`agent_id` set, `agent_type: vibe-check:bugs`) running `git stash pop # é…`:
```
LC_ALL=ja_JP.eucJP python3 -E -s gitguard.py hook            -> rc=0  (allowed)
LC_ALL=ja_JP.SJIS  python3 -E -s gitguard.py hook            -> rc=0  (allowed)
LC_ALL=ja_JP.eucJP PYTHONUTF8=1 python3 gitguard.py hook     -> rc=2  (blocked, 2.15.0 form + override)
LC_ALL=ja_JP.eucJP python3 -E -s -X utf8 gitguard.py hook    -> rc=2  (blocked)
same locale, ASCII-only `git stash pop`                       -> rc=2
```
Users on such a locale who never set `PYTHONUTF8` were already exposed on 2.15.0. `-X utf8` closes the gap for everyone.
**Fix:** Add `-X utf8` to the hook interpreter. Optionally add it to the helpers too, which makes residual 5 moot. `flag_problems` already accepts `-X <value>`. Alternatively, make `run()` read `sys.stdin.buffer.read().decode("utf-8", "surrogateescape")` and treat a decode failure as a deny for guarded agents, not an allow:
```json
"args": ["-c", "[ -f \"$1\" ] || { …; exit 2; }; exec python3 -E -s -X utf8 \"$1\" hook", "vibe-check-gitguard", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"]
```
Then:
- Update `HOOK_SHELL_PIECES` and `WRAPPER_TEXT`, and `HookFlags`'s expected `("-E", "-s")`.
- Add a HookDifferential/HookPlanted row that runs a guarded agent's mutating command containing non-ASCII bytes under `LC_ALL=ja_JP.eucJP`. Skip it when the locale is absent, and pin that it blocks.

## Warnings

### WR-01: 05-state.md stop-line sentence does not fire for a helper that cannot run, because Python's line counts as "a refusal"

**File:** `plugins/vibe-check/phases/review/05-state.md:168`
**Issue:** The 69-05 sentence reads: "If the fence prints neither a `STOP_LINE=` line nor a refusal, STOP: it has not run, and the "No new changes" line is never written by hand." When `$VC_ROOT` is empty or stale, the fence prints Python's `can't open file '…/scripts/scope_trust.py'` line. 69-REPLAY.md itself calls this "Python's one-line refusal" (section 4 and the Tier A wording). A model can reasonably read that line as "a refusal", so the STOP clause never triggers. The step also never says what to do after a refusal. That leaves the model free to write the "No new changes since pass N" line itself, which is the outcome D-06 forbids. The `stop-line` lock in test_helper_consumers.py checks only the substring "neither a `STOP_LINE=` line nor", so it cannot catch this wording problem. The other two silent-fence sentences (30-collect-score.md: "prints none of the three lines"; 45-persist.md: "prints no `SCOPE_RECORD=` line") depend only on whether the expected line appears and are fine.
**Fix:** Make the trigger depend only on the result line, and say what a refusal means:
```
If the fence prints no `STOP_LINE=` line (a `refused:` line, Python's `can't open file`, or nothing), STOP: the line could not be made, and the "No new changes" line is never written by hand.
```
Update the `stop-line` ruling fragment to match.

### WR-02: The Tier A claim that an empty root "runs nothing" depends on `/scripts/<name>.py` not existing

**File:** all 79 `python3 -E -s "$VC_ROOT/scripts/<name>.py"` sites (for example `plugins/vibe-check/phases/review/00-scope.md:39`, `05-state-all.md:21`, `50-fix-loop.md:236`)
**Issue:** The fences use `"$VC_ROOT"` literally, and a shell variable does not survive between Bash calls. So if the model forgets to substitute it, `$VC_ROOT` is empty, and that is a routine failure, not a rare one. The operand then becomes the absolute path `/scripts/<name>.py`. HELP-02 and D-04 ("refuses in the same call … nothing executed"), REPLAY intended-difference 2, and `TierA::test_empty_root_refuses_in_the_same_call` all assume that file does not exist. A top-level `/scripts` folder is common in container and devcontainer images. If `/scripts/statepath.py`, `/scripts/worktree_snap.py` or similar exist there, they run with the reviewed repo as the working directory. No `-E`/`-s`/`-I` flag prevents this (InterpreterFacts C2 shows the same for an empty operand). The test passes only because the dev machine has no `/scripts`. This is not a new defect (2.15.0 is the same), but the phase now claims it is fixed.
**Fix:** Either check it in the same call, as the bound variables now do (for example `[ -n "$VC_ROOT" ] || { echo "vibe-check: plugin root is empty — step refused" >&2; exit 1; }` in each Tier A fence). Or, at minimum, record "an empty `$VC_ROOT` resolves to `/scripts/<name>.py`; a machine where that path exists will run it" as a known residual in 69-REPLAY.md section 9, and remove "runs nothing" from intended-difference 2 and the ROADMAP 999.43 note.

### WR-03: No live check covers the normal path of the rewritten hook

**File:** `plugins/vibe-check/hooks/hooks.json:10-11`; `.planning/phases/69-safe-helper-invocation/69-REPLAY.md` section 12
**Issue:** Every PreToolUse call for Bash, Write, Edit, Agent and the other matched tools, in every session with the plugin enabled (the main session included), now goes through `sh -c '<script>' vibe-check-gitguard <path>`. The offline harness (`thi.hook_argv`/`spawn_hook`) copies Claude Code's documented exec-form behaviour: no shell, `${CLAUDE_PLUGIN_ROOT}` replaced in each argument. It does not observe what Claude Code actually does. If Claude Code joins `command` and `args` into one string, substitutes differently, or quotes `args[1]` differently, the result is one of two silent failures: every matched tool call in every session is blocked (exit 2 from a failing `[ -f "$1" ]`), or the guard stops working (a non-2 error, which does not block). The 2.15.0 argv was simple enough to survive most such differences; the new `-c` script is not. Section 12 lists only the missing-script message (a), not the script-present path.
**Fix:** Add a Phase 71 live item covering three things with the script present: a main-session Bash call is allowed, a `vibe-check:*` review agent's `git stash pop` is blocked with gitguard's own message, and a read-only `git status` from that agent is allowed. Record it next to (a)–(d) as PENDING.

## Info

### IN-01: 06-config.md still describes the config call in its old, notice-less form in two places

**File:** `plugins/vibe-check/phases/review/06-config.md:22-23, 27, 54`
**Issue:** The summary on line 27 gives the invocation as `[ -f "$CONFIG_PY" ] && CONFIG_JSON=$(… python3 -E -s "$CONFIG_PY")`. That has no `else` arm, so a model that composes from this summary gets silent defaults and no notice, and `$CONFIG_EXIT` is never set. The `(4) DEGRADE` comment ("CONFIG_PY stays empty") and the "Flag WITHOUT a resolvable `config.py` (the `$CONFIG_PY`-empty arm)" heading still talk only about an empty path, while the fence now also covers missing paths and directories. The fence itself is correct.
**Fix:** Point line 27 at the fence ("the `if [ -f "$CONFIG_PY" ]; then …; else <notice>; fi` fence below") and change "empty" to "empty or not a file" in the comment and the heading.

### IN-02: The bound-variable static lock accepts a `[ -f ]` check that does not actually gate the call

**File:** `plugins/vibe-check/scripts/test_helper_invocation_safe.py:1827-1847`
**Issue:** `bound_var_guard_problems` only checks that `[ -f "$VAR" ]` appears somewhere in the unit before the call. `[ -f "$GUARD_PY" ]; python3 -E -s "$GUARD_PY" …` (with `;`), or `[ -f "$GUARD_PY" ] || true; python3 …`, both pass. 11 of the 12 bound sites are also run by `BoundVarBehavior`/`BoundVarMutants`, which would catch it there. The 12th, the 06-config.md line-27 inline shape (IN-01), is only covered by this static check.
**Fix:** Require the check to be joined to the call (`[ -f "$VAR" ] && python3` or `if [ -f "$VAR" ]; then python3`), or add a `;`-separated mutant to `test_static_mutants` and make it trip.

## Set aside (needs ruling)

### SA-01: The 06-config.md fence never prints `$CONFIG_JSON` or `$CONFIG_EXIT`

**Where:** `plugins/vibe-check/phases/review/06-config.md:34-50`
**Why excluded:** This predates the phase (2.15.0 is the same) and is outside HELP-01/02. Phase 69 only changed the empty/missing discriminant, which now correctly depends on printed output (the notice line).
**Effect if left as is:** The parse step ("From the parsed JSON …") and the reader-misbehaved arm (non-zero `$CONFIG_EXIT`, unparseable `$CONFIG_JSON`) depend on values the fence keeps in shell variables. The phase text itself says those do not survive into a separate Bash call. If the model cannot see them, a user's `.vibe-check.toml` settings (`min_confidence`, `codex = "off"`, thresholds) may be silently ignored, with no config-health warning.
**Needs:** A ruling on whether this should be checked live (Phase 71) or filed as a backlog item to add `printf 'CONFIG_EXIT=%s\nCONFIG_JSON=%s\n'` to the fence.

### SA-02: The agents/fix.md sibling fence uses variables bound in another call (known carried residual)

**Where:** `plugins/vibe-check/agents/fix.md:46`
**Why excluded:** Already recorded in `deferred-items.md` and REPLAY residual 8; not reported again as new.
**Effect if left as is:** A sibling found after step 0 is always recorded as `errored`. This is safe (it fails closed).
**Needs:** None for this review; listed only for traceability.

---

_Reviewed: 2026-11-30T21:47:48Z_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: standard_

# Phase 71: Release gate — publication readiness - Pattern Map

**Mapped:** 2026-12-01
**Files analyzed:** 23 (10 shipped/tracked code+doc files, 5 test files, 8 phase records) plus 1 scratch-only file
**Analogs found:** 21 / 23 (icon PNG and temp marketplace JSON have no in-repo analog)

All paths are relative to `/Users/julianamacbook/turingmind-code-review`. `65/` below means `.planning/milestones/v2.15-phases/65-release-gate-orchestration-equivalence-and-useful-savings/`; `70/` means `.planning/phases/70-submission-packaging-and-truthful-claims/`.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `plugins/vibe-check/hooks/hooks.json` (modify: C5 + `onFailure`, D-15/D-19) | config | event-driven (PreToolUse) | `COMPLIANT_HOOKS_JSON` in `plugins/vibe-check/scripts/test_readme_setup.py` L119-135 + live hooks.json | exact (shape) |
| `plugins/vibe-check/scripts/gitguard_entry.py` (NEW, `check` subcommand) | utility / CLI | request-response (stdin payload -> exit 0/2 + one stderr line) | `plugins/vibe-check/scripts/guard.py` (fail-closed CLI) + `gitguard.py` `run()`/`hook_main` L1350-1546 | role-match |
| `plugins/vibe-check/scripts/gitguard.py` (modify: docstring "how the hook is run", Pitfall 4 `_is_subagent_call` inside try, `_plugin_script_names` picks up new file) | service | request-response | itself, L1268-1394, L1513-1546 | exact |
| `plugins/vibe-check/.claude-plugin/plugin.json` (version 2.16.0, `icon`, `network.hosts`) | config | static | itself (8 lines) + research "Manifest additions" | exact |
| `plugins/vibe-check/.claude-plugin/icon.png` (NEW) | asset | file-I/O (generated once) | none in repo (no tracked PNG) | no analog |
| `README.md` (root; L55 hook bullet, L63 note, L165 owner python3 sentence, shared setup block) | docs | static | itself L48-64, L165 | exact |
| `plugins/vibe-check/README.md` (setup block L25-34, hook paragraph L40) | docs | static | itself | exact |
| `plugins/vibe-check/scripts/test_hook_invocation_safe.py` (re-baseline for C5+onFailure) | test | differential (literal d5acc19 vs live) | itself | exact |
| `plugins/vibe-check/scripts/test_readme_setup.py` (FOUR_CASE_TERMS, PythonMissing, FailClosed, HookDoc) | test | wording lock + mutants | itself | exact |
| `plugins/vibe-check/scripts/test_gitguard.py` `TestHooksJson` + `_hooks_json_problems` (L1485-1574, L1873-1971) | test | static contract + mutants | itself | exact |
| `plugins/vibe-check/scripts/test_helper_invocation_safe.py` (`hook_argv` reads entry [0][0] only L317-324; `Inventory::test_live_hook_carries_the_hook_options` L1063-1072) | test | static/inventory | itself | exact |
| `plugins/vibe-check/scripts/test_package_limits.py` (add Manifest/Icon classes) | test | file-I/O (git ls-files + parse) | itself L1-93 | exact |
| `.github/scripts/test_stdlib_only.py` (pin 37 -> 38, L81 and L98) | test | count pin | itself | exact |
| `.planning/phases/71-*/71-CANDIDATE.md` | record | — | `65/65-CANDIDATE.md` | exact |
| `.planning/phases/71-*/71-HOOK-DECISION.md` | record | measurement table | `70/70-04-HOOK-DECISION.md` | exact |
| `.planning/phases/71-*/71-REPLAY.md` | record (OFFLINE) | — | `70/70-REPLAY.md` | exact |
| `.planning/phases/71-*/71-LIVE-PLAN.md` | record (proposal/run plan) | — | `65/65-LIVE-SMOKE-PROPOSAL.md` | role-match |
| `.planning/phases/71-*/71-LIVE.md` | record (LIVE) | — | `65/65-LIVE-SMOKE.md` | exact |
| `.planning/phases/71-*/71-RELEASE-RECORD.md` | record | — | `65/65-RELEASE-RECORD.md` | exact |
| `.planning/phases/71-*/71-RELEASE-NOTES.md` | user-facing notes | — | `65/65-RELEASE-NOTES.md` | exact |
| `.planning/phases/71-*/71-CLOSE-RUNBOOK.md` | runbook | — | `65/65-CLOSE-RUNBOOK.md` | exact |
| `.planning/STATE.md`, `.planning/ROADMAP.md` (ship) | record | — | PLANNING-FORMAT.md + 65 runbook step 10 closing paragraph | role-match |
| `<scratch>/vc-rc71/.claude-plugin/marketplace.json` (scratch, never committed) | config | — | none in repo | no analog |

## Pattern Assignments

### `plugins/vibe-check/hooks/hooks.json` (config, event-driven)

**Analog:** the "portal-rule entry" fixture already in `test_readme_setup.py` L119-135 (exec form, no shell):
```json
          {
            "type": "command",
            "command": "python3",
            "args": ["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"],
            "timeout": 10
          }
```
Keep from the live file: the single matcher `"Bash|Agent|Task|Write|Edit|MultiEdit|NotebookEdit|EnterWorktree|ExitWorktree"` and the top-level `"description"` (must keep "FIX-03", "999.20", "main session", "fix agent" per `hook_description_problems`, `test_gitguard.py` L1518-1529). Add the second entry `gitguard_entry.py check` and `"onFailure": "block"` on both (RESEARCH "Hook entry" example). The description's `DESCRIPTION_MISSING_SCRIPT` sentence ("When Python is available and the guard's script is missing ...", test_gitguard L1507-1510) no longer describes D-19 behaviour (python3 missing now blocks) -> rewrite description and the lock together.

---

### `plugins/vibe-check/scripts/gitguard_entry.py` (NEW utility CLI)

**Analog 1 — module shape and fail-closed exit discipline:** `plugins/vibe-check/scripts/guard.py`
- Docstring opens with `"""<name>.py — <one line>.` then a "Contract (fail CLOSED on every ambiguity):" bullet list and an "I/O: stdlib-only ... CLI:" block (guard.py L1-44). Copy that structure.
- Imports (L46-48): `import argparse`, `import os`, `import sys` only (stdlib gate counts it).
- argparse usage errors must never be exit 0 (L94-99):
```python
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        # argparse exits 2 on usage errors — keep that (non-zero => refused),
        # but never let it be exit 0.
        return 2
```
- Entry point (L113-114): `if __name__ == "__main__":\n    sys.exit(main(sys.argv[1:]))`

**Analog 2 — hook CLI and stdin handling:** `gitguard.py` `run()` L1513-1524 (subparser `hook`, `sys.stdin.read()` guarded by `except (OSError, ValueError)`), returns 0/2 only.

**Recovery line text (must survive as `missing-script-message`)** — copy verbatim from the current hooks.json shell program:
```
vibe-check: the git-safety hook script is missing or empty (<path>), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code.
```
`assert_recovery_line` (test_hook_invocation_safe L187-197) checks: rc 2, empty stdout, exactly one newline-terminated stderr line, every `RECOVERY_PIECES` (L65-74) term, `"(%s)" % path`, no `Traceback`, no `can't open file`. D-19: print it when `gitguard.py` (sibling, located via `os.path.dirname(os.path.realpath(__file__))` as `_plugin_script_names` does at gitguard.py L1270) is missing, 0 bytes, not a regular file, or not absolute. Must never exit anything other than 0 or 2 on any input (with `onFailure: "block"` exit 1 blocks every session — Pitfall 4).

---

### `plugins/vibe-check/scripts/gitguard.py` (modify)

**Pitfall 4 site** (L1359-1366): `_is_subagent_call(data)` and `data.get("agent_type")` run outside the `try` at L1371; today any exception there exits 1 (fails open). Under `onFailure` it would block every session. Keep the 0/2-only contract; existing pattern for "never raise" is the `except Exception:  # noqa: BLE001 — <reason>` form at L1384 and L1390.

**Script-name set** (L1268-1273) auto-includes `gitguard_entry.py` (lists every `*.py` in scripts/). Confirm `classify` refuses `scripts/gitguard_entry.py` like other plugin scripts (docstring L30-31 rule) — add a test, do not edit the function.

**Prefix check of `gitguard_entry.py`** (C5's "draft prefix" in `70/70-04-HOOK-DECISION.md` L81): if added, place it in `run()` before `hook_main`, same return-2 + recovery-line contract.

---

### `plugins/vibe-check/.claude-plugin/plugin.json` (config)

Current file is 8 lines, two-space JSON, one key per line, `author` inline object. Add (RESEARCH "Manifest additions"):
```json
  "version": "2.16.0",
  "icon": "./.claude-plugin/icon.png",
  "network": { "hosts": ["api.github.com"] }
```
Remote-verify grep in the runbook depends on the exact `"version": "2.16.0"` spelling (65 runbook L216).

---

### `plugins/vibe-check/.claude-plugin/icon.png` (asset) — no analog

Use RESEARCH "Icon generator" (stdlib `zlib`+`struct`, run with `python3 -I` from the scratchpad, generator NOT shipped). Constraints: square PNG, 512-2048 px, < 2 MB. `test_package_limits.py` already exempts images from the 256 KiB rule (`IMAGE_EXTENSIONS`, L27). Owner sees it before commit (D-14).

---

### `README.md` and `plugins/vibe-check/README.md` (docs)

**Sentences that change under D-15/D-19** (all wording-locked; change text and lock in the same task):
- Root L55 bullet (inside the `**Also after 2.15.0 (not yet released) — helper and hook safety.**` bold block): "...in four tested cases: its script is missing, its script is an empty (0-byte) file, its script path is a directory, or the plugin folder path is empty. ... This covers those four cases only; it is not a check of the script's contents."
- Root L63: "When Python is available, an empty (0-byte) git-safety hook script now blocks ..."
- Root L165 (`OWNER_PYTHON3_SENTENCE`): "If `python3` is unavailable on PATH, the safety hook cannot run and tool calls are not blocked." -> flips under D-19.
- Shared setup block (both READMEs, parity-locked; plugin README L29): `PYTHON_MISSING_SENTENCE` "If the Python 3 command is unavailable on your PATH, the safety hook cannot run and tool calls are not blocked." -> flips; also add the minimum Claude Code version sentence (2.1.295+ for `onFailure`, 2.1.328+ for `network`) here per D-19. The plugin README must not contain the literal `python3` (`plugin_readme_problems`, test_readme_setup L404).
- Plugin README L40 "What it runs, sends and fetches" paragraph: same four-case wording; must keep "blocked until the plugin is reinstalled" (L417) and "OpenAI", "gh" (L401-403). The `network.hosts` disclosure sentence (api.github.com; GitHub Enterprise caveat) belongs here.
- Known-limit text for D-16/D-19: "all scripts 0 bytes" (unblocked) and "python3 missing blocks every matched call until Python is installed or the plugin is disabled".

---

### `plugins/vibe-check/scripts/test_hook_invocation_safe.py` (test, differential)

Re-baseline, do not rebuild. Reusable pieces already multi-entry:
- `hook_entries` / `entry_argvs` / `named_paths` (L245-268) — already iterate every entry.
- `matrix_rows` (L326-343) already adds `ROW_ALL_MISSING/ALL_EMPTY/ALL_DIRECTORIES` when >1 named path.
- `fail_open_rows` block rule (L363-366) — the one line to extend for `onFailure`:
```python
            rcs = [start_outcome(argv, payload, planted.repo, planted.env())
                   for argv in entry_argvs(hooks_json_text, root)]
            if 2 not in rcs or planted.seen():
                reported.append(name)
```
  New rule: an entry carrying `"onFailure": "block"` also blocks on `rc not in (0, 2)`, `CANNOT_START`, or timeout. Add a control proving the harness still reports a fail-open form (pattern: `test_always_allow_mutant` L585-590).
- `start_outcome` (L107-114) returns `CANNOT_START` on `FileNotFoundError`; add timeout handling there.
- Mutant helper `_mutant_or_fail` (L548-551) and `json_edit` (L422-426, edits entry [0][0] only — generalise to pick an entry index).

Classes whose expectations flip (each needs a two-sided pin):
- `HookFailClosed` (L561-639) — `SIZE_TEST`/`FILE_TEST`/`ABSOLUTE_TEST` shell-text mutants (L540-545) disappear with `sh`; replace with entry-level mutants (drop `onFailure`, drop entry B, entry B exits 1).
- `HookRelativePath` (L642-713) — D-20: under exec form the relative/unexpanded case returns to 2.15.0 (repo script runs). Convert to a pinned reversed difference.
- `HookDifferential.test_listed_differences_and_no_others` (L759-841) — `LISTED_DIFFERENCES` (L77-84) changes: remove `relative-script-path-blocked`, add `directory-blocked`, `python3-missing-blocked`, `timeout-blocked` (RESEARCH "Hook listed differences under D-15 change"). Subtest pattern to copy (old side on `thi.materialize_v215`, new side on `live_argv`):
```python
        with self.subTest("empty-script-blocked"):
            # 2.15.0 ran a 0-byte gitguard.py and allowed the call.
            repo = tgg._make_repo(self)
            payload = tgg._payload(None, command="git status", cwd=repo)
            old_root = thi.materialize_v215(self)
            open(os.path.join(old_root, SCRIPT_REL), "wb").close()
            rc_old, _out, err_old = thi.spawn_hook(
                old_argv(old_root), payload, repo, clean_hook_env())
            self.assertEqual(rc_old, 0, err_old)
```
- `HookResidual.test_python3_missing_is_non_blocking` (L902-914) — D-14c limit is replaced by D-19; becomes "python3 missing -> CANNOT_START on every entry, which `onFailure` turns into a block" (offline model; live P session observes it, Pitfall 2).
- `live_argv` (L98-99) calls `thi.hook_argv`, which reads only `["PreToolUse"][0]["hooks"][0]` (test_helper_invocation_safe L317-324). Every single-entry caller must be reviewed for two entries.
- Module docstring "HOW THE HOOK IS RUN HERE" (L5-10) must state the new block rule.
- Before-side for the Phase 70 hook repro: pin `3400e72c` (main), never a phase-branch commit.

---

### `plugins/vibe-check/scripts/test_readme_setup.py` (test, wording lock)

Checker + mutant shape to copy (pure checker returns named problems; every mutant asserts its text changed — module docstring L33-34, helper `_replace_once` L484-488):
```python
def _replace_once(test, text, old, new):
    test.assertIn(old, text)
    mutated = text.replace(old, new, 1)
    test.assertNotEqual(mutated, text)
    return mutated
```
Constants to re-baseline: `FOUR_CASE_TERMS` (L93-95), `OVERCLAIM_MARKERS` (L81-83), `PYTHON_MISSING_SENTENCE` / `OWNER_PYTHON3_SENTENCE` (L63-68), `COMPLIANT_MISSING_FRAGMENT` / `FALLBACK_MISSING_FRAGMENT` (L88-89).
Functions: `fail_closed_claim_problems` (L363-375; its "python is available" qualifier rule conflicts with D-19's "python missing blocks" sentence — rework), `hook_doc_problems` (L454-478; `sh_form` detection by reinstall text in hooks.json no longer works because the reinstall line moves into `gitguard_entry.py` — detect by entry shape instead).
Tests that assert the Phase 70 form and must be re-pointed: `HookDoc.test_hook_doc_live_entry_is_the_fallback_form` (L969-972), `FailClosed.test_fail_closed_overclaim_mutant_each_readme` (L898-907, uses "This covers those four cases only"), `PythonMissing` (L644-674). D-12 mutant: restore the Phase 70 sentence and assert the new lock trips (RESEARCH "New repairs" table).

---

### `plugins/vibe-check/scripts/test_gitguard.py` `TestHooksJson` (test, static contract)

`_hooks_json_problems` (L1532-1574) hard-codes the Phase 70 shell form (`command` must be `sh`, four args, `HOOK_SHELL_PIECES` L1486-1498). Rewrite for two exec-form entries; keep the matcher loop (L1547-1549) and timeout rule (L1570-1573). Mutant pattern to copy (L1915-1919):
```python
    def _mutant(self, old, new, problem):
        text = self._text()
        mutated = text.replace(old, new, 1)
        self.assertNotEqual(mutated, text)
        self.assertIn(problem, _hooks_json_problems(mutated))
```
New mutants: `onFailure` removed/`"bogus"`, `-X utf8` removed, entry B removed, script path not under `${CLAUDE_PLUGIN_ROOT}/scripts/`.

---

### `plugins/vibe-check/scripts/test_package_limits.py` (test; add Manifest/Icon)

Copy its own layout: docstring listing pure checker + test classes (L1-12), path constants (L19-24), pure checker function (L31-36), `TestLive...` class reading the real tree (L79-88). New pure checkers: `manifest_problems(data)` (version `2.16.0`, `network.hosts == ["api.github.com"]`, `icon` path exists) and `png_problems(bytes)` (signature, IHDR width == height, 512-2048, size < 2 MB), each with boundary tests in the `TestOversized` style (L60-76). Stdlib only (`struct`, `json`).

---

### `.github/scripts/test_stdlib_only.py` (test; count pin)

Two pins move 37 -> 38 (Pitfall 5): L81 `self.assertEqual(expected, 37)` and L98 `"37 shipped .py files; third-party imports: none"`. Optionally add `self.assertIn(os.path.join("scripts", "gitguard_entry.py"), files)` next to L84-87. Name the pin move in 71-REPLAY.md.

---

### `71-CANDIDATE.md`

**Analog:** `65/65-CANDIDATE.md` header (L1-6) — every runbook fence reads `candidate:` with `sed -n 's/^candidate: //p'`:
```
# Phase 65 release candidate
candidate: b073e31fb77f3f5ca32747f8c549ec552687b1be
parent: d31787df35a3689cfdbed36ae48e6ff84a4d3205
version: 2.15.0
suite_on_edited_tree: 4126 passed, 0 failed, 0 skipped (...)
fix_round: WR-02 (65-03)
```
Then `## C (current candidate, …)` with `git show --stat`, and `## Dependabot (before the bump)` table (D-11: 403 + stdlib-only). Add `plugins/vibe-check tree:` id as 70-CANDIDATE-CHECKS does (L5).

### `71-HOOK-DECISION.md`

**Analog:** `70/70-04-HOOK-DECISION.md`. Copy: key-value header (L1-4: `OUTCOME:`, `START-COMMIT:`, `MISSING-MESSAGE-FRAGMENT:`, `PYTHON3-MISSING:`), `## Interpreters` (L11-18, 3.11 via `uv python find 3.11`, 3.14 Homebrew, PATH-folder-with-only-`python3` method), `## How it was measured` (L20-48), `## Harness controls` (L50-56, always-allow `python3 /dev/null` control), candidate/static-check table (L66-82), per-form `#### <form>` row tables "Row | Python 3.11.14 | Python 3.14.5" (L149-163). Forms to measure: B1 (2.15.0), F1 (Phase 70 at `3400e72c`), C5, C5+onFailure. Record owner ruling D-19/D-20. Mark onFailure rows "offline model of documented behaviour" until H/P sessions observe them.

### `71-REPLAY.md` (OFFLINE section)

**Analog:** `70/70-REPLAY.md`: bullet header (candidate, tree id, base `d5acc19`, date, **Evidence class: OFFLINE**, interpreters), then `## 1. Scorer replay`, `## 2. Offline suite, stdlib gate and CI`, `## 3. Earlier differentials unchanged (Phases 66 to 69)`, `## 4. Phase 70 intended differences from 2.15.0` (numbered rows), `## 5. Reproductions and mutants`, `## 6. Residuals and carried items`, `## 7. Live evidence: none run`. For 71: section 3 covers 66-70 selectors from RESEARCH "GATE-07 repair inventory"; section 4 is the consolidated repair table incl. investigation-only leads closed by non-reproduction; D-12..D-15 repro/regression rows; explicit pin moves (stdlib 37->38, LISTED_DIFFERENCES). End with "unexplained differences: none".

### `71-LIVE-PLAN.md`

**Analog:** `65/65-LIVE-SMOKE-PROPOSAL.md` sections: `Status:` line, `## Why`, `## Scope`, `## Method`, `## Estimated cost`, `## Stop rules`, `## What this does NOT trigger`, `## Owner ruling`. For 71 approval already exists (D-01) — record it as `Status: APPROVED (owner, 2026-12-01)` citing D-01/D-02/D-21/D-22. Body: compiled list L66-1..L70-5 + 69 items 1-5 verbatim with source rows, session grouping table (S0, H, P, R1-R6, X), stop rules from D-02/D-06.

### `71-LIVE.md` (LIVE section)

**Analog:** `65/65-LIVE-SMOKE.md`. Copy: `Status:` + `Approval:` lines (L3-5); `## Setup` with `C:` asserted against 71-CANDIDATE.md (L9-10), throwaway repo description, auto-memory slug asserted absent (L29), launch line (L31-32; for 71 it is the temp-marketplace install, not `--plugin-dir`); `## Sessions` with one `### S<n> — <command> (tmux <name>, session <id>)` per run, transcript sha256 list, containment line, memory park; `## Evidence` E-items incl. provenance count (L107); `## Carried (D-10)` classified against the four classes (L111-118); `## Verdict`; `## Cache restored` (L128-133; for 71: uninstall local scope, remove `vc-rc71` marketplace, re-enable `vibe-check@thejuran`). Add per-session usage (D-02) and a per-check PASS/FAIL table keyed by L-ids. Never commit transcripts; hashes only.

### `71-RELEASE-RECORD.md`

**Analog:** `65/65-RELEASE-RECORD.md`. Copy: intro + `**Code under consideration:**` + `Precondition` paragraph (L1-7); `## Gate results — C (…)` table `| # | Gate | Requirement | Result on C | Verdict |` (L11-30, G-rows: G1 full suite, G2 Mac-only, G3 differentials 66-70, G4 replay vs `rev:d5acc19`, G5 stdlib, G6 validator on `git archive` export, G7 hook matrix, G12 CI 3.11+3.14); `## Raw output`; `## Accepted differences`; `## Dependencies and Dependabot` (L198-206 wording); `## Live smoke` -> rename `## Live (GATE-08)` with `Effective outcome:` line (L223-233); `## Validation gaps and waivers`; `## Publish status` (L257-260). Add sections required by D-04/D-09: `## Portal (needs owner authorization)` list and `## Not submitted` ("Claude developer-portal submission was not performed; needs separate owner authorization"). Claim wording: "ready to submit; portal checks not yet run".

### `71-RELEASE-NOTES.md`

**Analog:** `65/65-RELEASE-NOTES.md`: one-paragraph lead; `Same behaviour as 2.15.0 except:` bullet list; `Known limits:` bullet list in plain language; footer line(s). For 71: one verification line (D-18), no portal/directory mention (D-17), limits per D-16/D-19 (all-scripts-0-bytes; python3 missing blocks every matched call; minimum Claude Code version), SA-02 reversal NOT listed (D-20).

### `71-CLOSE-RUNBOOK.md`

**Analog:** `65/65-CLOSE-RUNBOOK.md` steps 1-10, copied fence-for-fence. Common preamble (L11-18):
```bash
cd /Users/julianamacbook/turingmind-code-review
CAND=$( { ls .planning/phases/65-release-gate-orchestration-equivalence-and-useful-savings/65-CANDIDATE.md \
          .planning/milestones/v2.15-phases/65-release-gate-orchestration-equivalence-and-useful-savings/65-CANDIDATE.md 2>/dev/null || true; } | head -1)
test -n "$CAND" || { echo "65-CANDIDATE.md NOT FOUND — STOPPING"; exit 1; }
C=$(sed -n 's/^candidate: //p' "$CAND")
[[ "$C" =~ ^[0-9a-f]{40}$ ]] || { echo "CANDIDATE SHA INVALID — STOPPING"; exit 1; }
```
Substitutions: `65`->`71`, phase dir, `feat/v2.16-phase-71`, `v2.15`->`v2.16`, title `v2.16 — Publication readiness`, tag message `vibe-check 2.16.0 — publication readiness`, version greps `2.16.0` (L216, L250), "release page on 2.15" (L194). Entry gate (L22-33): replace the SIGNOFF check with "71-LIVE.md every REQUIRED row PASS, none pending" (D-07). G12 fence (L123-141): require both `offline (3.11)` and `offline (3.14)` check names pass on the PR head, not just workflow `offline-suite`. Stdlib line expected `38 shipped .py files` (L88). Keep: freshness assert (L61-66), tree identity loop over `plugins/vibe-check README.md` (L170-172), tag `origin/main` (L188-189), `gh release create … --verify-tag --latest --notes-file` (L203), installed_plugins check (L242-253), `reset --keep` realign after ancestry assert (L268-272). Every fence wrapped in `bash -s <<'BASH' … BASH`.

## Shared Patterns

### Fail-closed exit contract (hook path)
**Source:** `gitguard.py` `hook_main` docstring L1351-1358 and `guard.py` L94-99.
**Apply to:** `gitguard_entry.py`, any `gitguard.py` edit. Only exit 0 (allow) or 2 (block, one stderr line); with `onFailure: "block"` every other exit or a crash blocks all sessions.

### Two-sided differential against literal 2.15.0
**Source:** `thi.materialize_v215` (test_helper_invocation_safe L143) + `HookDifferential` subtests (test_hook_invocation_safe L759-841).
**Apply to:** every D-15/D-20 hook row and every new "intended difference". Old side asserts 2.15.0 behaviour, new side asserts the candidate; reversed rows (SA-02) assert equality.

### Mutant-tested locks
**Source:** `_replace_once` (test_readme_setup L484-488), `_mutant_or_fail` (test_hook_invocation_safe L548-551), `TestHooksJson._mutant` (test_gitguard L1915-1919).
**Apply to:** every new or changed lock (README wording, hooks.json contract, manifest/icon checker, stdlib pin). A mutant first asserts the text changed, then asserts the named problem.

### Candidate pinning in record fences
**Source:** 65 runbook preamble + freshness assert `git diff --quiet "$C" HEAD -- . ':(exclude).planning'` (L61).
**Apply to:** 71-REPLAY, 71-LIVE setup, 71-RELEASE-RECORD precondition, 71-CLOSE-RUNBOOK, G6 validator fence.

### Evidence-class separation
**Source:** `70/70-REPLAY.md` header "**Evidence class: OFFLINE.**" and section `## 7. Live evidence: none run`; `65/65-RELEASE-RECORD.md` separate `## Live smoke` section.
**Apply to:** 71-REPLAY (offline only), 71-LIVE (live only), 71-RELEASE-RECORD (Offline | Live | Portal | Not submitted).

### Secrets in evidence
Record transcript sha256 only (65-LIVE-SMOKE L45-54); never commit transcripts or tmux captures containing tokens.

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `plugins/vibe-check/.claude-plugin/icon.png` | asset | generated file | No image is tracked in the repo; use RESEARCH "Icon generator" (stdlib) from the scratchpad |
| `<scratch>/vc-rc71/.claude-plugin/marketplace.json` | config (scratch) | — | Repo has no marketplace file (marketplace lives in `thejuran/marketplace`); use RESEARCH "Exact-candidate install" JSON (`git-subdir` + `sha`) |

## Conventions

Convention derivation skipped (`verify conventions --derive --scope plugins/vibe-check/scripts` returned `{"skipped": true, "reason": "no-app-files"}`). Observed by reading instead: shipped scripts are stdlib-only Python with snake_case file names, module docstring first, `argparse` CLIs returning int exit codes via `sys.exit(main(sys.argv[1:]))`; tests are `unittest.TestCase` classes run by pytest, with pure `*_problems` checkers plus mutants; JSON config is two-space indented. Planning records are Markdown with `bash -s <<'BASH'` fences. The CJS/ESM dual-resolver split does not apply to this repo.

## Metadata

**Analog search scope:** `plugins/vibe-check/{hooks,scripts,.claude-plugin}`, `.github/scripts`, `README.md`, `plugins/vibe-check/README.md`, `.planning/phases/70-*`, `.planning/milestones/v2.15-phases/65-*`
**Files scanned:** ~20 read or outlined
**Pattern extraction date:** 2026-12-01

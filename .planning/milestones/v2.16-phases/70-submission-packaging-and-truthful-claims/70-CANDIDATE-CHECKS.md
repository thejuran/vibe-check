# Phase 70: Candidate check record

- **Date:** 2026-12-01
- **Candidate commit:** `6c62ced54856c62a6cda54182ea1c121b12a3794`. CI ran on `0352eb53`, which has the same plugins/vibe-check tree. The commit between them touches `.planning/` only. See 70-REPLAY.md header.
- **plugins/vibe-check tree:** `0177b934ae849165a5069855663cfa59bfca8b0e`
- **Re-recorded 2026-12-01 at the final candidate (after owner rulings SA-01/SA-02, plan 70-11):** commit `e9f0007b8f927186b4805ab7210d715654891c6c` (e9f0007b), plugins/vibe-check tree `c3f560640813d853874ceeaee393580caa6763f1`. 70-11 commits: 8b5b983a test(70-11) RED locks, 7f39e843 fix(70-11) SA-01 (printed `✗ Codex failed: <what happened>` without the `(code: timeout)` suffix; saved entry unchanged), e9f0007b fix(70-11) SA-02 (hook refuses a script path that is not absolute). CI run https://github.com/thejuran/vibe-check/actions/runs/46672710147: success on Python 3.11 and 3.14 (each 5572 passed, 2 skipped, 5 deselected, 10327 subtests; skip guard: skipped set matches the recorded 2 on both). Re-run on e9f0007b locally: full suite `pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` 5576 passed, 3 skipped, 10308 subtests, exit 0; replay 170 compared, 0 differing, score.py sha256 unchanged (c6488729...); stdlib gate 37 shipped .py files, no third-party imports; directory validator on a `git archive HEAD plugins/vibe-check` export exit 0, `Validation passed` with the same one icon warning; no tracked file over 262,144 bytes (largest 217071 test_scope_bind_prose.py), 193 tracked files; Phase 66-69 differentials unchanged (only_intended 3/2/7 passed; helper+hook `-k differ` 12 passed, 242 subtests, +1 subtest from the new `relative-script-path-blocked` entry). Two new intended differences (SA-01, SA-02) are listed in 70-REPLAY.md section 4 rows 11 and 12. **The `Re-recorded ... 6413f3a9` line below and every earlier candidate id are history.**
- **(History) Re-recorded 2026-12-01 at the then-final candidate:** commit `6413f3a9adaf11ae33aacc069c78e61e9cff2226`, plugins/vibe-check tree `14ebdd7adabbaf8128187a9654292f980850d1f5`. After 70-10, review fix WR-01 (6413f3a9) changed one README.md sentence and two test files under plugins/vibe-check/scripts (test_codex_fence_python.py docstring, test_readme_setup.py lock assertion), so the tree differs from 0177b934. On 6413f3a9 (per 70-VERIFICATION.md): CI run https://github.com/thejuran/vibe-check/actions/runs/46635865496 success on Python 3.11 and 3.14 (each 5561 passed, 2 skipped, 5 deselected, skip guard matched); local bare `pytest` from the repo root 7493 passed, 3 skipped (same 3 macOS non-UTF-8 folder skips); replay 170 compared, 0 differing; stdlib gate 37 files, no third-party imports; directory validator on a clean `git archive 6413f3a9` export exit 0 with the one icon warning; hook entry run directly: valid script exit 0, missing / 0-byte / directory / empty root / plugin folder removed exit 2. The rows below that name 6c62ced5 / 0177b934 / run 46581958134 are the pre-WR-01 evidence and are kept as history; the IDs above are the candidate.
- **Plugin version (`plugin.json`):** 2.15.0. The version bump is Phase 71's.
- **Claude Code CLI:** 2.1.333 (Claude Code)
- **Portal submission: NOT performed and not authorized.**
- **Evidence class:** OFFLINE. The only network use was the plain HTTP status requests in row 3.

- **New intended differences at e9f0007b (70-11):** SA-01 printed Codex failed line without `(code: timeout)`; SA-02 relative / unexpanded hook script path blocked. Rows and pinning tests in 70-REPLAY.md section 4 rows 11-12; measured hook rows in 70-04-HOOK-DECISION.md (section "Post-verification change: SA-02").

Every check below ran on the candidate commit above unless a row says otherwise.

## Performed (offline)

| # | Check | Command | Result | Output excerpt |
|---|---|---|---|---|
| 1 | Directory validator on a clean export | `OUT=$(mktemp -d); git archive 6c62ced5 plugins/vibe-check \| tar -x -C "$OUT"; claude plugin validate --profile directory "$OUT/plugins/vibe-check"` | exit 0, passed with 1 warning and the advice lines below (not resolved) | `Hosts not read for: hooks (1), commands (2)` / `Hosts not declared: list what these parts reach under "network.hosts" in plugin.json` / `⚠ Found 1 plugin directory warning:` / `❯ .claude-plugin/plugin.json icon: No icon (ICON_MISSING). … That file may become the listing icon only once: the first time the plugin is saved or submitted in the developer portal. Adding or changing it later does not change the icon.` / `The directory also runs a safety scan and a policy review that this command does not.` / final line `✔ Validation passed` |
| 2 | Plugin README prose word count (code excluded) | `prose_word_count` from `test_readme_setup.py` on `plugins/vibe-check/README.md` | **585** words. The portal minimum is 40. | `585` |
| 3 | Link check | Offline: list every link target in `plugins/vibe-check/README.md`. Online: `curl -s -o /dev/null -w '%{http_code}' -L --max-time 20 <url>`, once per URL, with curl's default client name | 3 links, all absolute https. All three returned 200. | 2026-12-01T05:55:55Z `200` https://github.com/thejuran/vibe-check#readme · 05:55:56Z `200` https://github.com/thejuran/vibe-check/blob/main/plugins/vibe-check/docs/efficacy/RESULTS-v2.11.md · 05:55:57Z `200` https://github.com/thejuran/vibe-check/issues |
| 4 | License | read `license` in `plugin.json` | `MIT` | `license= MIT` |
| 5 | File sizes | `git ls-files -z -- plugins/vibe-check \| xargs -0 stat -f '%z %N' \| awk '$1>262144'`, plus the five largest | none over 262,144 bytes | largest: 217071 test_scope_bind_prose.py · 209548 test_carry_state.py · 188642 test_score.py · 174675 score.py · 172695 test_decision_continuity.py |
| 6 | Inventory | `git ls-files -- plugins/vibe-check \| wc -l`; OS-metadata grep; `git ls-files -s` modes 120000/160000; `git ls-files -- '*.gitattributes' .gitattributes` | 193 tracked files (limit 512). No tracked OS metadata, no symlinks, no submodules, no `.gitattributes`. | An untracked `plugins/vibe-check/.DS_Store` (6148 bytes) is on disk. `git ls-tree HEAD plugins/vibe-check/.DS_Store` prints nothing, so the commit and the `git archive` export do not contain it. |
| 7 | Plugin name format | regex `[a-z0-9-]+` on `name` | `vibe-check`, format OK (format only; availability is pending) | `name format ok: True` |
| 8 | **KNOWN RISK:** hook command against the portal's documented hook rule (static, local) | see below | KNOWN RISK, D-14 unresolved | see below |
| 9 | Front matter of agents and commands parses | from the row 1 validator output | parses: 2 commands and 23 agents listed, no parse error | `❯ commands: vibe-check:deep-review` … `❯ agents: vibe-check:triage` |
| 10 | Codex companion offline compatibility | see below | static and local fixtures only; not authenticated, not launched | see below |
| 11 | Offline gate summary | see 70-REPLAY.md | Stdlib gate: 37 shipped .py files, no third-party imports. Replay: 170 compared, 0 differing. CI green on 3.11.18 and 3.14.10 (https://github.com/thejuran/vibe-check/actions/runs/46581958134, commit 0352eb53, same tree). Local full suite: see 70-REPLAY.md §2. | — |
| 12 | **ACCEPTED KNOWN LIMIT (D-14c)** | see below | measured limit, not a pass | see below |

### Row 8: KNOWN RISK — hook entry vs the portal's documented hook rule

70-04 outcome, line 1 of 70-04-HOOK-DECISION.md:

```
OUTCOME: FALLBACK
```

Live entry in `plugins/vibe-check/hooks/hooks.json`:

```
"command": "sh",
"args": ["-c", "[ -f \"$1\" ] && [ -s \"$1\" ] || { printf '%s\\n' \"vibe-check: the git-safety hook script is missing or empty ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code.\" >&2; exit 2; }; exec python3 -E -s -X utf8 \"$1\" hook", "vibe-check-gitguard", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"]
```

This is the Phase 69 form with one added test: the script must be a regular, non-empty file (D-14b). It still uses an inline `sh -c` program with `$1`, and the portal's documented hook rule lists that as blocking. The static check in 70-04 reports "inline program, extra variable, wildcard" for it. No form that follows the rule blocks every D-14a case. The closest candidate, C5 (two `python3` entries, each checking the other's script), fails row 8: "all scripts 0 bytes" (exit 0/0) and "all scripts are directories" (exit 1/1), on 3.11.14 and 3.14.5. The owner chose in D-14a to keep the Phase 69 form in that case. **The D-14 conflict is unresolved.** Portal Validate is expected to object, and an owner decision is needed at that point.

This is the documented rule applied locally. It is not the portal's own check, which is pending.

70-04's final table for the committed entry:

| Row | Python 3.11.14 | Python 3.14.5 |
|-----|---|---|
| 1 present | equal to 2.15.0 (28 cases) | equal to 2.15.0 (28 cases) |
| 2 script missing | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 3 script 0 bytes | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 4 script path is a directory | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 5 plugin root empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 6 plugin root absent | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| 7 plugin folder empty | exit 2; BLOCKED; marker no | exit 2; BLOCKED; marker no |
| python3 missing from PATH | exit 127; NOT BLOCKED | exit 127; NOT BLOCKED |

The 0-byte row, before and after:

| Entry | Python 3.11.14 | Python 3.14.5 |
|---|---|---|
| Before: Phase 69 entry (B2), script 0 bytes | exit 0; NOT BLOCKED | exit 0; NOT BLOCKED |
| After: committed entry, script 0 bytes | exit 2; BLOCKED | exit 2; BLOCKED |

When Python is available, the hook blocks in the four tested cases (script missing, script 0 bytes, script path is a directory, plugin root empty). This covers those four failure cases and is not a check of the script's contents.

Pass lines on the candidate. Command: `pytest -p no:cacheprovider -rA plugins/vibe-check/scripts/test_hook_invocation_safe.py -k "HookFailClosed or HookValidScript or python3_missing"`:

```
PASSED plugins/vibe-check/scripts/test_hook_invocation_safe.py::HookFailClosed::test_always_allow_mutant
PASSED plugins/vibe-check/scripts/test_hook_invocation_safe.py::HookFailClosed::test_every_named_case_can_trip
PASSED plugins/vibe-check/scripts/test_hook_invocation_safe.py::HookFailClosed::test_live_hook_blocks_every_case
PASSED plugins/vibe-check/scripts/test_hook_invocation_safe.py::HookFailClosed::test_mutant_exit_1_on_refusal
PASSED plugins/vibe-check/scripts/test_hook_invocation_safe.py::HookFailClosed::test_mutant_tests_joined_by_or
PASSED plugins/vibe-check/scripts/test_hook_invocation_safe.py::HookFailClosed::test_mutant_without_regular_file_test
PASSED plugins/vibe-check/scripts/test_hook_invocation_safe.py::HookFailClosed::test_mutant_without_size_test
PASSED plugins/vibe-check/scripts/test_hook_invocation_safe.py::HookValidScript::test_live_hook_runs_a_valid_script
PASSED plugins/vibe-check/scripts/test_hook_invocation_safe.py::HookValidScript::test_refusing_mutant_is_reported
PASSED plugins/vibe-check/scripts/test_hook_invocation_safe.py::HookResidual::test_python3_missing_is_non_blocking
====================== 10 passed, 10 deselected in 27.48s ======================
```

`git diff db5bbb28 HEAD -- plugins/vibe-check/hooks/hooks.json` shows exactly two changed lines: the description (D-14d) and `args[1]`, where the guard became `[ -f "$1" ] && [ -s "$1" ]` and the refusal now reads "missing or empty".

### Row 10: Codex companion offline compatibility (static and local fixtures only; not authenticated, not launched)

Checked 2026-12-01 against the installed companion **1.0.4** (`~/.claude/plugins/cache/openai-codex/codex/1.0.4/scripts/codex-companion.mjs`, 29,835 bytes). Version directory: `1.0.4`.

| Item | Evidence | Result |
|---|---|---|
| Discovery | The kickoff fence (`2c-codex-kickoff.md` line 25) runs `find "$HOME/.claude/plugins/cache/openai-codex/codex" -mindepth 1 -maxdepth 1 -type d \| sort -V \| tail -1` and checks for `scripts/codex-companion.mjs`. That path exists for 1.0.4. | matches |
| Readiness JSON (`setup --json`) | The companion source returns `ready: nodeStatus.available && codexStatus.available && authStatus.loggedIn`, plus `codex` (with `available`, line 898) and `auth` (with `loggedIn`, lib/codex.mjs 689/733/745). `setup` accepts the boolean option `json` (line 215). | fields present |
| Invocation arguments | `handleReviewCommand` (line 682): `valueOptions: ["base", "scope", "model", "cwd"]`, `booleanOptions: ["json", "background", "wait"]`, and the focus text is `positionals.join(" ")`. vibe-check launches `ARGS=(adversarial-review --json <codex_args> "$CODEX_FOCUS")` with `codex_args` either `--scope working-tree` or `--base <ref> --scope branch` (`codex_gate.py` lines 109-110). | accepted |
| Model | `--model` is optional (`model: options.model`, which resolves to `options.model ?? null` in lib/codex.mjs). The vibe-check launch passes none (`test_no_model_override` PASSED). | optional, none passed |
| Result payload and translation | The payload has `result: parsed.parsed`, `parseError`, `rawOutput`, `codex.status`, and no model field. The review schema (`schemas/review-output.schema.json`) requires `verdict, summary, findings, next_steps`, and each finding requires `severity, title, body, file, line_start, line_end, confidence, recommendation`. The schema has no `model` key. `codex_translate.py` reads `result.summary`, `result.verdict`, `result.findings[]` and per finding `file, line_start, title, severity, body, confidence, recommendation`. All of these exist in the schema. | fields exist |
| Failure handling | An unparseable answer surfaces as `parseError` with a null `result`. vibe-check's step-3 fence prints `__CODEX_UNTRANSLATABLE__`, which renders as `✗ Codex failed: output unreadable (code: timeout)`. A non-zero exit or the cap renders as `✗ Codex failed` with code `timeout` (70-03 fixtures). | covered by fixtures |
| Local fixtures | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_codex_gate.py plugins/vibe-check/scripts/test_codex_translate.py plugins/vibe-check/scripts/test_codex_collect.py plugins/vibe-check/scripts/test_codex_fence_python.py` | `148 passed, 29 subtests passed in 24.95s`, exit 0 |

Not authenticated, not launched. A real Codex run is pending.

### Row 12: ACCEPTED KNOWN LIMIT (D-14c)

If `python3` is unavailable on PATH, the safety hook cannot run and tool calls are not blocked.

Line 4 of 70-04-HOOK-DECISION.md:

```
PYTHON3-MISSING: NOT BLOCKED (F1 form: `sh` starts, `exec python3` fails, exit 127, non-blocking error; measured on the 3.11 and 3.14 runs alike)
```

Measured pin on the candidate (`pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_hook_invocation_safe.py -k python3_missing`, shown in the `-rA` run above):

```
PASSED plugins/vibe-check/scripts/test_hook_invocation_safe.py::HookResidual::test_python3_missing_is_non_blocking
```

This test pins the outcome as exit 127 (not blocked). It does not show protection.

Where the README states it: the shared setup section of both READMEs (`plugins/vibe-check/README.md` line 30 and `README.md` line 157, under **Required**): "If the Python 3 command is unavailable on your PATH, the safety hook cannot run and tool calls are not blocked." The root README's `#### Checking your Python version` paragraph (line 165) says: "If `python3` is unavailable on PATH, the safety hook cannot run and tool calls are not blocked." The wording lock, `pytest -p no:cacheprovider -rA plugins/vibe-check/scripts/test_readme_setup.py -k "python_missing or fail_closed"`:

```
PASSED …::PythonMissing::test_python_missing_live_blocks_state_the_limit
PASSED …::PythonMissing::test_python_missing_moved_under_optional_mutant
PASSED …::PythonMissing::test_python_missing_not_blocked_flipped_mutant
PASSED …::PythonMissing::test_python_missing_sentence_removed_mutant
PASSED …::RootReadme::test_python_missing_owner_sentence_flipped_mutant
PASSED …::RootReadme::test_python_missing_owner_sentence_removed_mutant
PASSED …::FailClosed::test_fail_closed_always_blocks_bullet_appended_mutant
PASSED …::FailClosed::test_fail_closed_controls_not_reported
PASSED …::FailClosed::test_fail_closed_live_units_are_qualified
PASSED …::FailClosed::test_fail_closed_overclaim_mutant_each_readme
PASSED …::FailClosed::test_fail_closed_plugin_qualifier_removed_mutant
PASSED …::FailClosed::test_fail_closed_release_note_qualifier_removed_mutant
PASSED …::FailClosed::test_fail_closed_root_hook_bullet_qualifier_removed_mutant
====================== 13 passed, 41 deselected in 0.07s =======================
```

The owner accepted this limit because Python is a documented prerequisite and replacing the launcher is out of scope. It is a measured limit, not a pass.

## Pending (not performed)

| Item | Unblocked by | Status |
|---|---|---|
| Portal Validate, including the portal's own hook-path check. FALLBACK: expected to object to the hook entry, which is still an inline `sh -c` program (see the KNOWN RISK row). An owner decision is needed at that point. | owner authorization (Phase 71) | Pending — Phase 71 / owner authorization → not run in Phase 71; needs owner authorization (71-RELEASE-RECORD.md) |
| Portal name availability for `vibe-check` | owner authorization | Pending — Phase 71 / owner authorization → not run in Phase 71; needs owner authorization (71-RELEASE-RECORD.md) |
| Portal security scan (and policy review) | owner authorization | Pending — Phase 71 / owner authorization → not run in Phase 71; needs owner authorization (71-RELEASE-RECORD.md) |
| Marketplace install of the exact candidate (`/plugin install`) and a session relaunch | Phase 71 | Pending — Phase 71 / owner authorization → run in Phase 71: PASS, see 71-LIVE.md L70-1 |
| Icon decision before the first portal save (the validator says the icon may become the listing icon only once) | owner decision | Pending — Phase 71 / owner authorization → not run in Phase 71; needs owner authorization (71-RELEASE-RECORD.md) |
| Live `/review` and `/deep-review` runs showing the new Codex lines (disclosure, `✗ Codex failed`, quiet or prominent rendering) and the `--all` estimate without a dollar bracket | Phase 71 | Pending — Phase 71 / owner authorization → run in Phase 71: PASS, see 71-LIVE.md L70-2 review-codex-line; PASS, see 71-LIVE.md L70-2 deep-review-disclosure; PASS, see 71-LIVE.md L70-2 deep-review-outcome-line; OFFLINE-ONLY (owner ruling 2026-12-02), see 71-LIVE.md L70-2 codex-failed-line; PASS, see 71-LIVE.md L70-2 rendering; PASS, see 71-LIVE.md L70-2 all-estimate |
| In-session check that the hook blocks, and what it prints, with the script missing, empty (0 bytes), a directory, the plugin root empty and the plugin folder removed; and that a correctly installed plugin still lets the main session work | Phase 71 | Pending — Phase 71 / owner authorization → run in Phase 71: PASS, see 71-LIVE.md L70-3 normal-session; PASS, see 71-LIVE.md L70-3 script-missing; PASS, see 71-LIVE.md L70-3 script-empty; PASS, see 71-LIVE.md L70-3 script-directory; OFFLINE-ONLY (owner ruling 2026-12-02), see 71-LIVE.md L70-3 root-empty; PASS, see 71-LIVE.md L70-3 folder-removed |
| In-session observation with `python3` off PATH (offline measurement: not blocked). The chosen form has one hook entry, so the several-entries case does not arise. | Phase 71 | Pending — Phase 71 / owner authorization → run in Phase 71: PASS, see 71-LIVE.md L70-4 |
| A real Codex launch after sign-in | owner authorization | Pending — Phase 71 / owner authorization → run in Phase 71: PASS, see 71-LIVE.md L70-5 |

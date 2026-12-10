---
phase: 71-release-gate-publication-readiness
reviewed: 2026-12-01T00:00:00Z
depth: deep
candidate: 6a50a02ba0534d29130dfa617a79a1d50e5e27e0
diff_base: origin/main
files_reviewed: 15
files_reviewed_list:
  - .github/scripts/test_stdlib_only.py
  - README.md
  - plugins/vibe-check/.claude-plugin/icon.png
  - plugins/vibe-check/.claude-plugin/plugin.json
  - plugins/vibe-check/README.md
  - plugins/vibe-check/hooks/hooks.json
  - plugins/vibe-check/scripts/gitguard.py
  - plugins/vibe-check/scripts/gitguard_entry.py
  - plugins/vibe-check/scripts/test_gitguard.py
  - plugins/vibe-check/scripts/test_helper_invocation_safe.py
  - plugins/vibe-check/scripts/test_hook_invocation_safe.py
  - plugins/vibe-check/scripts/test_package_limits.py
  - plugins/vibe-check/scripts/test_public_claims.py
  - plugins/vibe-check/scripts/test_readme_setup.py
  - plugins/vibe-check/scripts/test_scope_bind_prose.py
findings:
  critical: 0
  warning: 2
  info: 6
  total: 8
status: issues_found
---

# Phase 71: Code Review Report

**Reviewed:** 2026-12-01
**Depth:** deep
**Files Reviewed:** 15
**Status:** issues_found

## Summary

Scope: `git diff origin/main 6a50a02b` on the 15 listed files. Unchanged code was read only as context.

The new hook design holds up under adversarial reading:
- **Hook form.** `hooks.json` has two exec-form `python3` entries with no shell. Every argument is a literal or `${CLAUDE_PLUGIN_ROOT}/...`, and neither script interpolates user input into a command.
- **`gitguard_entry.py`.** It cannot exit with anything but 0 or 2. Every path, including `BaseException`, returns `REFUSE`.
- **Mutual check.** The check in `gitguard.py run()` is correctly ordered: it runs before stdin is read, it uses the path as invoked, and an `OSError` counts as a problem.
- **Breakage cases.** I traced each single-script case (missing, 0 bytes, directory, unreadable) and the empty/absent plugin root. Each one ends in an exit 2 from at least one entry, or (for a script replaced by a directory) an exit 1 that only `onFailure` turns into a block, as documented.
- **Manifest and icon.** Version 2.16.0 is consistent. The icon is a 1024x1024 RGBA PNG.

One real fail-open was **reproduced**: a deeply nested JSON value in a review agent's hook payload makes `gitguard.py hook` allow a `git push`. That is WR-01. The new `RecursionError` catch turned this into an explicit allow, when `onFailure: block` would otherwise have blocked it.

Several README claims rest only on the harness's model of `onFailure`. One of them (the 10-second timeout) is missing the minimum Claude Code version that the README gives for the `python3` case (WR-02).

Convention packs: the convention rule packs only cover JS/TS, and every reviewed file is Python, JSON, Markdown or PNG, so I did not run them. There are no CONVENTION findings.

## Warnings

### WR-01: A deeply nested hook payload lets a review agent's mutating command through (new explicit fail-open)

**File:** `plugins/vibe-check/scripts/gitguard.py:1366-1369`; pinned by `plugins/vibe-check/scripts/test_hook_invocation_safe.py:109,1022,1195-1205,1389-1397`

**Issue:** `hook_main` now catches `RecursionError` from `json.loads` and returns 0 (allow) before it checks who made the call. The payload is not parsed at that point, so the agent cannot be identified. That includes a payload whose `agent_type` is `vibe-check:bugs` and whose `tool_input.command` is `git push`.

Reproduced on the candidate scripts by appending an extra nested field to a review-agent Bash payload: `{"agent_id":"a1","agent_type":"vibe-check:bugs","tool_name":"Bash","tool_input":{"command":"git push origin main","x":[[[…]]]}}`.

| Python | Depth 3,000 | Depth 1,000,000 | Same payload, no nesting |
|---|---|---|---|
| 3.11.14 | exit 0, allowed | exit 0, allowed | exit 2, blocked |
| 3.14.5 | blocked | exit 0, allowed | exit 2, blocked |

2.15.0 also let this through: it exited 1, which counted as a non-blocking error. The candidate entry, however, carries `"onFailure": "block"`. Without the new catch, the uncaught exception would have exited 1 and been **blocked**. The catch therefore turns a fail-closed outcome back into a fail-open one for guarded agents.

`HookExitCodes` and `test_listed_differences_and_no_others` lock in `rc == 0` for "deep nesting". They only exercise a top-level list, so the review-agent case is never tested.

Reachability: it depends on whether Claude Code passes extra or nested `tool_input` keys through to the hook. That is unverified either way. This conflicts with the guard's contract: fail CLOSED for vibe-check review agents.

**Fix:** When the JSON cannot be parsed for depth reasons, decide from the raw text instead of allowing:
```python
    try:
        data = json.loads(stdin_text)
    except (TypeError, ValueError):
        return 0
    except RecursionError:
        # Unparseable by depth: fail closed if it could be a guarded agent call.
        text = stdin_text if isinstance(stdin_text, str) else ""
        if '"agent_id"' in text and GUARDED_PREFIX in text:
            sys.stderr.write(DENY_MESSAGE % REASON_INTERNAL)
            return 2
        return 0
```
Then add an `ODD_PAYLOADS` row: a review-agent `git push` payload with a nested extra field, expected exit 2. Keep the existing top-level-list row at exit 0.

### WR-02: README hook claims include a case (timeout) that is model-only and missing its Claude Code version caveat

**File:** `README.md:55` (hook bullet), `README.md:67` (known limits), `plugins/vibe-check/README.md:40`; locked by `plugins/vibe-check/scripts/test_readme_setup.py` (`TESTED_CASE_TERMS` contains `"10 seconds"`)

**Issue:** Both READMEs list "when the hook takes longer than 10 seconds" as a case that blocks calls, followed by "These are the tested cases only". Two problems:

1. **Model-only evidence.** The timeout, python3-missing and both-scripts-are-directories cases block only through `"onFailure": "block"`. The offline suite cannot observe that. Every assertion for them (`HookDifferential` timeout, `HookResidual`, `HookFailClosed`) goes through the harness's own `entry_blocks` model, so those tests would still pass if Claude Code ignored `onFailure`. `71-HOOK-DECISION.md` says these cases are "to be observed in live sessions H and P", and `test_readme_setup.py` says "10 seconds" stays only if 71-08 observes it live. At the candidate commit, the README already states it as tested.
2. **Missing version caveat.** The README limits only the `python3` case to "Claude Code 2.1.295 or later". The timeout case depends on the same field, but the hook bullet states it with no version. A user on an older Claude Code whose hook hangs gets no block, even though the README says calls are blocked. The plugin README's paragraph has no version qualifier at all.

**Fix:** Before tagging:
- Confirm the timeout and python3-missing rows in the live session.
- If the timeout row is not observed, remove "10 seconds" from `TESTED_CASE_TERMS` and both READMEs.
- If it is kept, attach the version condition to the whole sentence. For example: "…or when `python3` is not on your PATH (these last two need Claude Code 2.1.295 or later)." Mirror the clause in the plugin README.

## Info

### IN-01: Nothing checks that the two scripts print the same recovery line

**File:** `plugins/vibe-check/scripts/gitguard_entry.py:22-24,34-38`; `plugins/vibe-check/scripts/gitguard.py:1521-1525`

**Issue:** The `gitguard_entry.py` docstring says "the reinstall line text is kept equal to gitguard.py's by the hook tests". No test compares `RECOVERY_LINE` with `MISSING_SCRIPT_LINE`. `assert_recovery_line` checks only the `RECOVERY_PIECES` fragments. If someone rewords one copy (for example the reinstall command), the user sees two different messages and the suite still passes.

**Fix:** Add a test that parses both module ASTs and asserts the two string constants are equal. Or drop the claim from the docstring.

### IN-02: Removing `gitguard.py`'s relative-path refusal fails no test

**File:** `plugins/vibe-check/scripts/gitguard.py:1528-1534`

**Issue:** `_entry_script_problem`'s `not os.path.isabs(path)` clause has no test and no mutant. `HookEntryCheck._row(ROW_RELATIVE)` covers only `gitguard_entry.py`. `HookRelativePath` runs scripts planted in the repository, not the real `gitguard.py`. Deleting the clause leaves the suite green. The effect is small, because a relative invocation already runs whatever sits at that path. It is still a lock that cannot trip.

**Fix:** Add a row that runs `python3 -E -s -X utf8 scripts/gitguard.py hook` from the plugin root (cwd = root) and expects exit 2 with the recovery line naming `scripts/gitguard_entry.py`. Add the matching source mutant to a `GUARD_MUTANTS` list.

### IN-03: Tautological harness tests

**File:** `plugins/vibe-check/scripts/test_hook_invocation_safe.py:1130,1173-1181`

**Issue:**
- `test_failures_block_only_with_the_field` asserts `TIMED_OUT == "timed-out"` inside its loop. That is a constant compared with its own literal.
- `test_mutant_field_ignored_is_caught` builds a local lambda and checks that it disagrees with `entry_blocks(o, {})` on `FAILURE_OUTCOMES`. That is the same fact the previous test already asserts. Neither test touches shipped code, so they add count but no protection.

**Fix:** Delete both. If a "field ignored" mutant is wanted, monkeypatch `entry_blocks` with the mutant and assert that `fail_open_rows(two_entry_text(PLUGIN_PATH_ARGVS, False))` changes.

### IN-04: The `network.hosts` lock is a constant check, and leaves out GitHub Enterprise hosts the README says are contacted

**File:** `plugins/vibe-check/.claude-plugin/plugin.json:6`; `plugins/vibe-check/scripts/test_package_limits.py:51,105`; `plugins/vibe-check/README.md:42`

**Issue:** `manifest_problems` checks that `hosts` equals the hard-coded `["api.github.com"]`. The test cannot detect a new host the plugin starts contacting. Separately, the plugin README says PR reviews fetch "from your GitHub Enterprise host if your repository lives there" (`00-scope.md` accepts any `https://<host>/…/pull/N`). That host cannot appear in the manifest, so for GitHub Enterprise users the disclosure underclaims, which D-13 forbids.

**Fix:** Either add a clause to the plugin README saying the declared host covers github.com only and that GitHub Enterprise traffic goes to your own host, or record this as an accepted limit in the release record.

### IN-05: Plugin README leaves out the "disable the plugin" way out, and the timeout case is given a fix that doesn't apply

**File:** `plugins/vibe-check/README.md:40`; `README.md:55`

**Issue:**
- The plugin README says calls stay blocked "until the plugin is reinstalled or Python 3 is installed". The root README and `hooks.json` also offer "or the plugin is disabled", which is the only escape for a user who cannot install Python 3.
- The root bullet says that after a timeout "the calls stay blocked until the cause is fixed: reinstall the plugin … or install Python 3". A timeout blocks only that call, and neither remedy applies to it.
- Both READMEs list "Bash, file-edit and agent calls", but the matcher also covers `EnterWorktree` and `ExitWorktree`.

**Fix:** Add "or the plugin is disabled" to the plugin README sentence. Reword the timeout clause so it says each such call is blocked, not that blocking persists until a repair.

### IN-06: The size-limit check exempts SVG files even though SVG is text

**File:** `plugins/vibe-check/scripts/test_package_limits.py:43,59-64`

**Issue:** `IMAGE_EXTENSIONS` includes `.svg`, so an SVG over 256 KiB in the plugin folder passes `test_no_tracked_text_file_is_over_the_limit`. SVG is a text format and is the case the limit most plausibly applies to.

**Fix:** Remove `.svg` from `IMAGE_EXTENSIONS`, or confirm against the portal rule that SVG is exempt and cite it in a comment.

## Set aside (needs ruling)

### SA-01: What older Claude Code versions do with the new manifest and hook fields

**Where:** `plugins/vibe-check/.claude-plugin/plugin.json:5-6` (`icon`, `network`); `plugins/vibe-check/hooks/hooks.json:13,20` (`onFailure`)

**Why excluded:** These are runtime behaviours of Claude Code that this review cannot observe. `test_readme_setup.py` (`older_version_problems`) deliberately forbids any README statement about older versions.

**Effect if left as is:** If a Claude Code older than 2.1.295 or 2.1.328 rejects an unknown key instead of ignoring it, the plugin or its hooks may fail to load. That would remove the git-safety guard with no message, and the READMEs imply only that "blocking" or "the disclosure" need the newer version. If unknown keys are ignored, the effect is only the documented one.

**Needs:** A ruling on whether to observe one install on an older Claude Code, or to state a minimum Claude Code version for the plugin as a whole.

### SA-02: Users whose Python 3 is not on PATH as `python3` are blocked in every session

**Where:** `plugins/vibe-check/hooks/hooks.json:10-20`

**Why excluded:** The owner accepted this explicitly (D-19).

**Effect if left as is:** On machines where Python 3 is installed only as `python` or `py`, typically Windows, installing the plugin blocks Bash, edit, agent and worktree calls in every session, including sessions that never use vibe-check. The only escape is disabling the plugin.

**Needs:** Confirm that the release notes put this up front for Windows users, or accept as ruled.

### SA-03: A relative or unexpanded plugin root runs a script planted in the repository

**Where:** `plugins/vibe-check/hooks/hooks.json` (exec form)

**Why excluded:** The owner ruled on this (D-20): it is the same as 2.15.0 and is pinned on both sides in `HookRelativePath`.

**Effect if left as is:** Not normally reachable. If `${CLAUDE_PLUGIN_ROOT}` is ever left unexpanded, the reviewed repository's `${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py` would run as the hook.

**Needs:** Nothing further unless the ruling changes.

---

_Reviewed: 2026-12-01_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: deep_

## Security review

Skill: `security-review` (Claude Code built-in), run 2026-12-01 in the main session on the branch against `origin/main`; findings below the 8/10 confidence bar are dropped by the skill. Review focus passed: the hook can only exit 0 or 2; no path lets a call through that the README says is blocked; no shell, no interpolated user input; the manifest declares only hosts the plugin contacts.

Scope: `git diff origin/main 6a50a02ba0534d29130dfa617a79a1d50e5e27e0 -- . ':(exclude).planning'` (security-review skill, high-confidence bar >= 8/10).

Result: **No high-confidence vulnerabilities found.**

Checked and rejected:
- hooks.json: the `sh -c` wrapper became two exec-form `python3` entries with fixed argv; only `${CLAUDE_PLUGIN_ROOT}` (trusted) is substituted; no shell, no injection surface. With `"onFailure": "block"` any exit other than 0/2 (including a start failure) now blocks, closing the old exit-1 / exit-127 allow gap.
- Crash to allow: `gitguard_entry.py` main catches BaseException and returns 2; exit 0 only for a well-formed `check` with a sibling `gitguard.py` that is absolute, regular and non-empty. `gitguard.py run()` checks the entry script before reading stdin; OSError counts as a problem (block); any other exception exits 1, which now blocks.
- Second entry allowing: `gitguard_entry.py check` never decides a git command; Claude Code blocks if either hook exits 2, so it cannot override a deny from `gitguard.py hook`.
- New RecursionError -> return 0 in `hook_main` (gitguard.py:1368): no change vs origin/main (same input previously exited 1 = non-blocking = allowed); triggering needs hundreds of levels of nested JSON in schema-checked string-field tools. Pre-existing unparseable/non-dict -> 0 noted as possible later tightening (return 2), not a finding of this change.
- Path handling via sys.argv[0]: comes from hook config; relative paths fail isabs and block; scripts only stat each other, never import or run each other's contents; `-E -s` ignores env/user site. Both-scripts-0-bytes = documented known limit, needs write access to the plugin folder.
- Deserialization/eval/secrets/output: only json.loads; no eval/exec/subprocess added; stderr prints only the script path in the reinstall line.
- plugin.json: declares network.hosts ["api.github.com"] and the icon; no shipped non-test script imports urllib/http.client/socket, so no undeclared host.
- README changes: documentation, out of scope for this skill.

## Dispositions

Fix rule (71-07-PLAN.md): a defect in something this phase changed that is a wrong block or wrong allow, a crash, a false user-facing statement or a security weakness is fixed now, test first; a finding on unchanged code is classified against the four classes; style, naming and refactor suggestions are carried.

| Finding | Severity | File | Changed by this phase | Disposition | Proving test |
|---|---|---|---|---|---|
| WR-01 deeply nested review-agent payload allowed | Warning | plugins/vibe-check/scripts/gitguard.py | yes (71-02 RecursionError catch) | fixed in `af9cb328` (RED `134a7cfd`; compact-JSON tests `0842472a`); the first fix `f2731562` (RED `e357848b`) over-blocked and was replaced in fix round 2 | `test_hook_invocation_safe.py::HookExitCodes::test_review_agent_deep_payload_blocked` (spaced and compact JSON), `::test_deep_top_level_field_keeps_the_normal_verdict`, `::test_brackets_in_strings_inside_the_deep_value`, `::test_deep_payloads_not_from_review_agents_allowed` (controls: no agent_id, agent_id null, fix agent, other plugin), `::test_mutant_shallow_read_removed_allows`, `::test_mutant_string_skip_removed`, `::test_mutant_recursion_guard_removed`, `::HookDifferential::test_listed_differences_and_no_others` (row "review agent push, deep nesting": 2.15.0 exit 1, candidate call blocked) |
| WR-02 (2) timeout row stated without its Claude Code version | Warning | README.md, plugins/vibe-check/README.md | yes (71-04 README text) | fixed in `ce3c5d7f` (RED `cedbe2c9`) | `test_readme_setup.py::HookDoc::test_hook_version_sentence_in_both_readmes` (with mutant) and the exact ROOT_HOOK_BULLET / PLUGIN_HOOK_PARAGRAPH locks |
| WR-02 (1) timeout and python3-missing rows rest on the offline model of onFailure | Warning | README.md, plugins/vibe-check/README.md | yes | carried to the live batch: sessions H and P (71-08/71-10) observe both rows; `TESTED_CASE_TERMS` already says "10 seconds" stays only if observed live | live rows in 71-LIVE.md |
| IN-01 recovery lines of the two scripts not compared | Info | gitguard_entry.py, gitguard.py | yes | carried to 999.52 (test quality; the texts are equal today) | — |
| IN-02 gitguard.py relative-path clause has no mutant | Info | gitguard.py | yes | carried to 999.52 (test quality; D-20 relative path equals 2.15.0) | — |
| IN-03 two tautological harness tests | Info | test_hook_invocation_safe.py | yes | carried to 999.52 (test-only, no shipped effect) | — |
| IN-04 hosts lock is a constant; GitHub Enterprise host not declarable | Info | plugin.json, test_package_limits.py, plugins/vibe-check/README.md | yes | carried: the plugin README already names the GitHub Enterprise host; record it as a known limit in the 71-11 release notes; lock improvement to 999.52 | — |
| IN-05 plugin README omits "or the plugin is disabled"; timeout remedy wording; worktree tools unnamed | Info | plugins/vibe-check/README.md, README.md | yes | carried to the 71-08 timeout ruling: the "10 seconds" wording is re-decided there from the live row; omission/understatement, not a statement of a block that does not happen | — |
| IN-06 size check exempts .svg | Info | test_package_limits.py | yes | carried to 999.52 (no SVG ships; test-only) | — |
| SA-01 older Claude Code and the new manifest/hook fields | Owner ruled 2026-12-02 (71-08) | plugin.json, hooks.json, both READMEs | yes | plugin-wide minimum Claude Code 2.1.328 stated in both READMEs (`cf3f66d7`); older clients unsupported, loading and blocking unverified; older-client timeout bypass an accepted known limit outside the supported configuration | `7471a1ae`, `cf3f66d7` |
| SA-02 Python 3 not on PATH as `python3` blocks every session | Set aside | hooks.json | yes | no change: owner ruling D-19 (accepted consequence, in both READMEs and the known-limits list) | — |
| SA-03 unexpanded plugin root runs a repository script | Set aside | hooks.json | yes | no change: owner ruling D-20 (same as 2.15.0, pinned in HookRelativePath) | — |
| Security review | — | — | — | no high-confidence finding; the pre-existing "unparseable input allowed" note carried to 999.52 | — |

No finding concerns code this phase did not change, so no four-class owner stop arises from the candidate review.

## Fix round 1: review of the fix diff

Diff reviewed: `git diff 6a50a02ba0534d29130dfa617a79a1d50e5e27e0..ce3c5d7f -- . ':(exclude).planning'` (commits `e357848b`, `f2731562`, `cedbe2c9`, `ce3c5d7f`).

Code review (`bm-code-reviewer`, deep; full report `71-FIX1-REVIEW.md`): 0 critical, 2 warning, 4 info, 1 set aside.
- WR-01 (fix over-blocks): the raw-text test in `f2731562` also refused, on a too-deep payload, the exempt `vibe-check:fix` agent, `agent_id: null` (main session) and another plugin's agent whose command mentions `vibe-check:bugs`; reproduced on the live script. Wrong block in code this phase changed: **fixed in fix round 2** (`134a7cfd` RED, `af9cb328`).
- WR-02 (prefix half of the test untested): **fixed in fix round 2** (other-plugin control in `test_deep_payloads_not_from_review_agents_allowed`; the raw-text test itself is gone).
- IN-01 (a deep deny wrote no block record): fixed by fix round 2 as a side effect (the normal path records it; confirmed by the round-2 review).
- IN-02 (`hook_main` docstring / hooks.json description say unreadable input is allowed): after fix round 2 a payload that is not one JSON object is still allowed, so the texts stay true; carried to 999.52 for wording.
- IN-03 (README version test's mutant could never fail): fixed in `134a7cfd` (decorative mutant removed; count check kept; the exact hook-text locks are unchanged).
- IN-04 (comment said "on any version"): fixed in `134a7cfd`.
- SA-01 (whether Claude Code before 2.1.295 runs this hook form at all): same question as the candidate review's SA-01; carried to the 71-08 D-22 owner rulings.

Security review (`security-review` skill scope, high-confidence bar): no high-confidence vulnerabilities. A 200,000-level nested `git push` from `vibe-check:bugs` was denied (exit 2); another agent type was allowed (exit 0). Over-blocking of other agents noted as a usability cost, not a bypass (handled as WR-01 above).

Full suite on the round-1 tree: started, then stopped unfinished because fix round 2 changed the code under test; the full suite runs on the final tree (G1).

## Fix round 2: review of the fix diff

Diff reviewed: `git diff ce3c5d7f..af9cb328 -- . ':(exclude).planning'` (commits `134a7cfd`, `af9cb328`).

Code review (`bm-code-reviewer`, deep; full report `71-FIX2-REVIEW.md`): 0 critical, 1 warning, 2 info, 1 set aside. No wrong allow, wrong block or crash found; round-1 WR-01, WR-02, IN-01, IN-03 and IN-04 confirmed fixed on the live hook (Python 3.14.5).
- WR-01 (test gap: every test payload had spaces after `,` and `:`; a mutant skipping exactly one character after `:` allowed a compact review-agent `git push` with all tests green): fixed test-first in `0842472a` (compact variants of both blocking tests; in a scratch copy the mutant gives exit 0 on the compact payload where 2 is required, and 2 on the spaced one). Test-only; reviewed in fix round 3.
- IN-01 (four benign mutants uncaught: trailing-data check, `_UNREAD` vs `None`, unreachable `RecursionError` in the outer except, whitespace set; no assertion that a deep deny writes the block record): test quality, carried to 999.52.
- IN-02 (`_shallow_object` docstring claims more structure checking than `_skip_value` does; it can only make the hook stricter): wording, carried to 999.52.
- SA-01 (the bracket skip takes ~0.2 s at 10^6 depth and ~1.4 s at 10^7; on Claude Code before 2.1.295 a hook timeout lets the call through, so a ~70 MB nested payload would be allowed there): part of the older-Claude-Code question (candidate SA-01); the reviewer recommends accepting it (the guarded tools take plain strings). Carried to the 71-08 D-22 owner rulings with SA-01.

Security review (`security-review` skill scope, high-confidence bar): no high-confidence vulnerabilities. Payloads tried on the real script (Python 3.14.5): deep field after or before `command`, brackets and escapes in strings, `"agent_id": null` inside tool_input, a read-only command with a deep field (blocked, the safe direction), the Write tool, deep object nesting, invalid JSON with trailing data (allowed; Claude Code's serializer cannot produce it), main session (allowed). No exit other than 0 or 2. Side effect: the reviewer's test calls appended 8 lines to the gitignored `.turingmind/git-guard/blocks.jsonl`; those 8 lines were removed and the 2 earlier lines kept.

## Fix round 3: review of the fix diff

Diff reviewed: `git diff af9cb328..0842472a -- . ':(exclude).planning'` (test-only commit `0842472a`, answering fix round 2's WR-01).

Code review (`bm-code-reviewer`, standard; full report `71-FIX3-REVIEW.md`): 0 critical, 0 warning, 2 info. The compact payload parses to the same object as the spaced one for every call the tests make (rebuilt at depth 3 and compared); the placeholder swap leaves the command unchanged; mutants on the `:` and `,` skips are each killed by one form and missed by the other, so neither form is decorative; targeted run 9 passed, 17 subtests.
- IN-01 (compact mode strips separators inside other string fields too; no current caller affected): test helper quality, carried to 999.52.
- IN-02 (only one of the two tests asserts its payload is compact): test quality, carried to 999.52.

Security review: not applicable. The diff changes only a test file and no shipped runtime code, and test-only files are outside the `security-review` skill's scope.

The loop ends here: the fix-diff review has no finding that must be fixed.

| Round | Diff | Must-fix findings | Outcome |
|---|---|---|---|
| 1 | `6a50a02b..ce3c5d7f` | WR-01 over-block, WR-02 untested prefix | fixed in round 2 |
| 2 | `ce3c5d7f..af9cb328` | WR-01 compact-JSON test gap | fixed in round 3 (`0842472a`) |
| 3 | `af9cb328..0842472a` | none | loop closed |

## SA-01 owner ruling (71-08, 2026-12-02)

Asked in the main session with AskUserQuestion (options: accept as is / state a minimum version / observe an older install). Selection, verbatim: "Add the same plugin-wide minimum to both READMEs. Use 2.1.328 only if it supports every shipped setting; otherwise use the verified minimum. Record older clients as unsupported, with hook loading and blocking behavior unverified. Accept the older-client timeout bypass as a known limit outside the supported configuration.Authorize the new candidate’s required offline gates, CI, and cheap install recheck. Keep the expensive review sessions held until the allowance resets."

Version check (2026-12-02), every shipped setting against its documented minimum:

| Setting | Where | Minimum | Source |
|---|---|---|---|
| hook `args` (exec form) | hooks.json | 2.1.139 | Claude Code CHANGELOG.md, section 2.1.139: "Added hook `args: string[]` field (exec form)" |
| hook `onFailure: "block"` | hooks.json | 2.1.295 | code.claude.com/docs/en/hooks ("Requires Claude Code v2.1.295 or later"); CHANGELOG 2.1.295 |
| manifest `network` | plugin.json | 2.1.328 | code.claude.com/docs/en/plugins/manifest-reference ("Requires Claude Code v2.1.328 or later") |
| manifest `icon` | plugin.json | none (Claude Code does not read it; no validator warning from 2.1.281) | manifest reference, "Directory listing fields" |

2.1.328 supports every shipped setting, so it is the stated minimum. The manifest reference also says an unrecognized top-level manifest field "is stripped and the plugin loads"; what an older Claude Code does with the unknown hook key `onFailure` is not documented.

Recorded per the ruling:
- Claude Code older than 2.1.328 is unsupported. Whether the plugin and its hook load there, and whether its calls are blocked, is unverified.
- Accepted known limit outside the supported configuration: on Claude Code older than 2.1.295 a hook that times out lets the call through, so a very large nested input (fix round 2 note: about 70 MB) could pass the guard there.

## Fix round 4: review of the fix diff (SA-01)

Diff reviewed: `git diff 0842472a..cf3f66d7 -- . ':(exclude).planning'`: `README.md` and `plugins/vibe-check/README.md` (one line each, `- Claude Code, installed and signed in.` → `- Claude Code 2.1.328 or later, installed and signed in.`) and `plugins/vibe-check/scripts/test_readme_setup.py` (`MIN_SUPPORTED_ITEM`, a check in `required_optional_problems`, two mutants).

Code review (inline, by the executing session; the diff is one README line in each of two files plus one test check): 0 critical, 0 warning, 2 info. The RED commit `7471a1ae` failed exactly the live test and the two mutants (6 failed); after the fix, `test_readme_setup.py` 90 passed and every README-reading test file 1026 passed, 2 skipped. The parity lock still holds (both setup sections equal), and the line does not trip `older_version_problems` (it states a minimum, not older-version behaviour).
- IN-07: the plugin README's install line "Claude Code 2.1.275 or later can install it in one step" is true for the one-step install command, but a reader could take 2.1.275 as enough to run the plugin. Carried to the owner (wording only; changing it would make another candidate).
- IN-08: the Python item's sentences "This blocking needs Claude Code 2.1.295 or later. The plugin's network disclosure needs Claude Code 2.1.328 or later." are now covered by the 2.1.328 minimum. They stay true; left as is (removing them would move locks for no user gain).

Security review: no security-relevant change. The diff changes documentation text and a test only; no shipped runtime code, hook, manifest or script changed.

| Round | Diff | Must-fix findings | Outcome |
|---|---|---|---|
| 4 | `0842472a..cf3f66d7` | none | loop closed |

## IN-07 owner ruling (71-09, 2026-12-06)

Asked in the main session with AskUserQuestion: "IN-07: the plugin README now says the minimum is Claude Code 2.1.328, but the line next to it still says '2.1.275 or later can install it in one step'. A reader could take that to mean 2.1.275 is enough. What should happen?" (options: fix now, new candidate / leave as is / defer to backlog). Selection, verbatim: "Fix now, new candidate (Recommended)". The option stated that the offline gates and CI run again before any live session.

## Fix round 5: review of the fix diff (IN-07)

Diff reviewed: `git diff cf3f66d7..b8a09096 -- . ':(exclude).planning'`: `plugins/vibe-check/README.md` (two lines of the install section) and `plugins/vibe-check/scripts/test_readme_setup.py` (`INSTALL_HEADING`, `INSTALL_MIN_SENTENCE`, `install_version_problems` called from `plugin_readme_problems`, three mutants).

Code review (inline, by the executing session; the diff is two README lines plus one test check): 0 critical, 0 warning, 0 info. The RED commit `9500f76c` failed the live plugin-README test and the three new mutants (and the two tests that run `plugin_readme_problems` on the live text); after the fix `test_readme_setup.py` 93 passed. The new sentence states the same minimum as the setup section's first Required item, so the README no longer offers two Claude Code versions without saying which one is required. The one-step command itself needs 2.1.275, which is below the stated minimum, so the instruction stays true. The root README has no install section with a version and is unchanged; the setup-section parity lock is unaffected. `git grep "2\.1\.275\|any version"` outside `.planning` and the test file finds nothing shipped.

Security review: no security-relevant change. The diff changes documentation text and a test only; no shipped runtime code, hook, manifest or script changed.

| Round | Diff | Must-fix findings | Outcome |
|---|---|---|---|
| 5 | `cf3f66d7..b8a09096` | none | loop closed |

## Fix round 6: review of the fix diff (L69-3-G, headblob.py)

Owner ruling L69-3-G (71-LIVE-PLAN.md): put file-name validation and the three git reads behind one helper invocation; validation before any read; a missing helper runs none. Spec 71-GUARD-FIX.md. Implemented by a fresh agent in the main checkout (`f44d26b5` test, RED: 61 failed, 9 passed against the pre-fix tree; `fc82a735` fix). Diff reviewed: `git diff b8a09096..fc82a735 -- . ':(exclude).planning'` (10 files, +953 −33).

Code review (inline, by the executing session): 0 critical, 0 warning, 2 info.
- `headblob.py`: per name, `PATH_RE`, then a shape rule (no empty, `.` or `..` part unless the name starts `./` or `../`), then the guard command in-process (`finalize_inputs._guard_command_accepts`), and only then `rev-parse HEAD:<name>` and the two `diff --quiet` checks through `finalize_inputs._git` (argv lists, no shell, timeout); the repo root is read lazily after the first name passes the shape checks and is never a name. An empty root makes the guard refuse. Output `{name: {valid, blob, clean, head_blob}}`; exit 3 with one stderr line and empty stdout for an unreadable or malformed list; one boundary `except Exception` that writes the exception type only. `finalize_inputs.py` is unchanged.
- The four sites share one fence: `if HEAD_BLOBS=$(python3 -E -s "$VC_ROOT/scripts/headblob.py" --paths-file "<paths-file>") && [ -n "$HEAD_BLOBS" ]; then … else printf 'HEAD_BLOBS={}\n'; echo "vibe-check: headblob.py failed — every HEAD blob is null" >&2; fi`, after a `mktemp` list-file fence; the list is written with the Write tool, so no name from the reviewed diff reaches a command line. A missing, empty or failing helper → `HEAD_BLOBS={}` → every file invalid; the prose says never to run `guard.py`, `rev-parse HEAD:<file>` or the cleanliness checks by hand. 20-dispatch.md's `fix_commit` `git log` now runs only for a file the step-1 call printed `"valid": true` for.
- Tests: valid path (clean / unstaged / staged / absent at HEAD), rejected names (`a b.py`, `$(touch X).py`, `-x`, `../outside.py`, `src/../a.py`, absolute) with a recording `git` shim proving no git argv names them, missing / empty helper and empty `$VC_ROOT` running each site's fence under bash and zsh (no git run, every name null), malformed list, subfolder parity with `finalize_inputs.head_blobs`, and three helper mutants (read before validating, skip the guard, skip the shape rule) each tripping the rejected-name lock; five prose mutants trip the site lock.
- IN-09 (info): live R1 showed the Write tool can refuse a just-created `mktemp` file until it is Read first (`Couldn't write file`). At these sites an unwritten list makes the helper exit 3 → `HEAD_BLOBS={}` → every blob null: fail closed, but that pass's blob-bound re-checks are lost. Not changed.
- IN-10 (info): the `vc.XXXXXX` list files are not removed (as Close out's `BLOBFILE`); 50-fix-loop.md needs its list after the batch. Not changed.

Security review: the change narrows what reviewed-diff text can reach. File names now go only through a JSON file into argv-list git calls after validation; no new shell interpolation, no new network or write path; the helper runs with `-E -s` like every other helper. No finding.

| Round | Diff | Must-fix findings | Outcome |
|---|---|---|---|
| 6 | `b8a09096..fc82a735` | none | loop closed |

## Fix round 7: review of the fix diff (PR-CARRY-FIX / PR-CARRY-SCOPE, prhead.py)

Owner rulings PR-CARRY-FIX and PR-CARRY-SCOPE (71-LIVE-PLAN.md): a PR review runs only on the PR's head commit, checked on every PR review pass before the snapshot, diff, saved-progress read or write and any reviewer; `--finalize` unchanged. Spec 71-PRCARRY-FIX.md. Implemented inline in the main session (`cb67fa46` test, RED: 26 failed, 3 passed against the pre-fix tree; `1a3cf2bf` fix). Diff reviewed: `git diff fc82a735..1a3cf2bf -- . ':(exclude).planning'` (12 files, +1002 −23).

Code review (inline, by the executing session): 0 critical, 0 warning, 3 info.
- `prhead.py`: `--ref` / `--target` must pass `scope_bind.valid_pr_ref` / `valid_pr_target` (exit 2, one line, nothing echoed, no git call); `--pr-head` must fully match 40 or 64 lowercase hex, else exit 1 "could not read the head commit"; local HEAD via `finalize_inputs._git(["rev-parse", "--verify", "--quiet", "HEAD^{commit}"])` (argv list, no shell, timeout), failure or an empty `--root` → exit 1 "could not read this checkout's commit"; equal → `PR_HEAD_CHECK=match`, exit 0; different → exit 1 naming the PR (`scope_bind.display`), both 12-character ids and `gh pr checkout "<ref>"` (fork-capable). Every exit 1 says nothing was reviewed or written and saved progress is unchanged; the wording requires the head commit, never the branch, and says saved progress stays tied to the branch (owner wording correction).
- `00-scope.md`: the check is one line in the existing PR-head fence (already skipped on `--finalize`), after `PR_HEAD` is bound and sanitised and before `worktree_snap.py take`, with `|| exit 1`; a missing helper or empty `$VC_ROOT` fails at `python3`'s `can't open file` and stops. The prose says STOP on a non-zero exit or on no `PR_HEAD_CHECK=match` line. Only this one instruction fence calls the helper (locked).
- Tests: helper answers incl. 64-hex vs 40-hex, `$(...)`, upper-case, prefixes; bad ref/target with a recording git shim (no git call); two helper mutants (validation skipped; short-id compare) each trip; the fence under bash and zsh with a fake `gh` (mismatch, match, fork reference, gh failing/garbage/crafted, helper removed, empty root); the live PR-CARRY inputs (fixtures/prcarry, sha256 equal to the `~/.b3` copies): pass 1 and a resumed pass from `main` stop with the state byte-identical, from the PR head the carried finding is `persisted` while the same envelope read from `main` reports it fixed; three prose mutants trip. Lock updates: inventory counts (+1 `$VC_ROOT` call, `if` 55→56), the consumer branching table and no-branch keys, stdlib count 40; three `test_worktree_snap.py` PR tests that assumed a foreign or unreadable PR head let the pass continue now assert the Phase 0 stop and keep their collect-time checks (`skip_take`); `test_scope_bind_prose.py`'s check-fence-removed mutant now trips on the executed `$(...)` marker, since prhead.py also refuses the unchecked reference after `gh` already ran.
- IN-11 (info): the two helper mutants were masked by each other in the RED commit (validation hid the prefix mutant); the tightened lock (unreadable-vs-different reason, short-id mutant) went in with the fix commit, not the RED commit.
- IN-12 (info): `2c-codex-kickoff.md`'s `HEAD_IS_PR` is now always true on a PR review that reached Phase 2c; kept (defence in depth, no behaviour change).
- IN-13 (info): a race between the check's `gh pr view` and the later `gh pr diff` (a push in between) is pre-existing; `worktree_snap.py collect` already records nothing when the PR head moved (999.28). Not changed.

Security review: the change adds no shell interpolation of untrusted text (gh output reaches the helper only as an argv element after the existing hex sanitising, and is re-validated); git runs as an argv list; no new network call beyond the existing `gh pr view`, no write path. It removes a silent-finding-loss path. No finding.

| Round | Diff | Must-fix findings | Outcome |
|---|---|---|---|
| 7 | `fc82a735..1a3cf2bf` | none | loop closed |

Open owner stops: 0

## Fix round 8: review of the fix diff (X-LINE, codex_line.py)

Owner ruling X-LINE (71-LIVE-PLAN.md): generate the Codex outcome line from the saved Codex status and the scored results inside a required command. Spec 71-XLINE-FIX.md. Implemented inline in the main session (`26c7da11` test, RED: 28 failed, 5 passed against the pre-fix tree; `902b1758` fix). Diff reviewed: `git diff 1a3cf2bf..902b1758 -- . ':(exclude).planning'` (11 files, +735 −15).

Code review (inline, by the executing session): 0 critical, 0 warning, 4 info.
- `codex_line.py`: stdlib only (argparse, json, os, sys + sibling `codex_gate.SLUGS`); argparse errors raise instead of printing usage; `--command review` → `CODEX_LINE=` (empty), exit 0; joined reads stdin only then, requires a JSON object with a `findings` list of objects (else exit 2, stdout empty, one stderr line, no traceback); N = rows whose `attribution` holds `codex-adversarial`, M = those also holding another lane; skipped accepts `SLUGS` minus `timeout`; failed accepts `cap|exit|no-result|unreadable` → the four fixed texts; off → the off line; `--mode on` prefixes `⚠ ` to skipped/failed/off only; output written as UTF-8 bytes (C locale tested).
- `30-collect-score.md` step 4: the call runs inside the existing score fence after `SCORE_EXIT=$?`, only when it is 0, piped from `$SCORED`, with `|| :` so a missing helper or a refused input never changes `$SCORE_EXIT`, `$SCORED` or the fence's exit status (tested under bash and zsh, helper removed and empty `$VC_ROOT`; a mutant dropping `|| :` makes the fence exit non-zero). Substitution rules name only printed literals (`CODEX_COLLECT=`, `CODEX_FAIL=`, `__CODEX_UNTRANSLATABLE__`, the skip slug, `CODEX_OFF`) and `$CONFIG_CODEX`.
- `40-render.md`: `{{CODEX_LINE}}` directly under both `{{RANGE_LINE}}` lines; empty value (`/review`) omits the line; no `CODEX_LINE=` on a deep review → the fixed text `Codex: status line could not be generated`, never a hand-written outcome. `30-codex-collect.md` step 5 keeps the four forms as the helper's definition and says never print or compose the line by hand; `commands/deep-review.md` no longer prints the off line itself.
- Locks: inventory +1 `$VC_ROOT` call (30-collect-score.md 10, VC_ROOT 85), consumer class `none` 13 / 12 fences with a new `codex-line` degrade ruling and its safety test, stdlib 41; the 69-04 bound-variable differential against 2.15.0 now cuts the Codex-line block from the live score fence and compares the `$SCORE_PY` call only (the block is an intended addition with its own locks in `test_codex_line.py`).
- IN-14 (info): a deviation from the spec text — a skipped line refuses the `timeout` slug (spec: every `SLUGS` value), because 30-codex-collect.md step 5 says a skipped pass never prints `timeout`; a launched pass that timed out is `failed` with `cap`/`exit`/`no-result`.
- IN-15 (info): on pass 2+ N counts every scored row with `codex-adversarial` in its attribution, carried rows included (the old prose said "Codex findings surviving Phase-3 filtering", which carried rows also are). Not changed.
- IN-16 (info): the placement moved from "print at the end of Phase 3" to the report under the range line (spec design); still exactly one line per deep review.
- IN-17 (info): the RED commit's fence lock matched the scorer line exactly, but that line ends with a `# python3 … scripts/score.py` note; the lock was relaxed to a prefix match in the fix commit (test-only).

Security review: the helper reads only stdin and fixed argv words, runs no subprocess, writes nothing; the fence adds no new interpolation of untrusted text (every substituted value is a fixed word or a printed literal from a fixed set, inside double quotes, re-validated by the helper); the rendered line is inert display text from a fixed template plus two integers or a sealed slug. No finding.

| Round | Diff | Must-fix findings | Outcome |
|---|---|---|---|
| 8 | `1a3cf2bf..902b1758` | none | loop closed |
| 9 | `902b1758..afb79956` (71-12; 71-FIX6/7/8-REVIEW.md reviewed rounds 6 to 8 independently, ruling REV-678; this diff reviewed in 71-FIX9-REVIEW.md) | WR-01, WR-02 (undercounts) | fixed in `36a937fd` (REV-9) |
| 10 | `afb79956..36a937fd` (71-FIX10-REVIEW.md) | none ruled must-fix: WR-01 rare pass-2+ miscounts accepted as a known limit, the rest carried (REV-10) | loop closed |

Security review (round 9, 902b1758..afb79956): no exploitable vulnerability — no reviewed-repo text can reach the printed line, a shell, a path or a format string; the fd-3 here-string adds no shell expansion; `-E -s` blocks a planted `score.py`/`json.py` (tested); two info notes, an uncaught `RecursionError` in a narrow deep-nesting window (traceback instead of exit 2, fails safe) and a brief 0600 already-deleted here-string temp file, recorded in 71-FIX9-10-SECURITY-REVIEW.md.
Security review (round 10, afb79956..36a937fd): no security-relevant regression — the `(agent, file, line, title)` key from `score._member_ref` can always be hashed and never reaches output, the relaxed envelope acceptance still refuses non-list findings cleanly, and the `json.dumps` key step is gone; no finding.

Open owner stops: 0

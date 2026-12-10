---
phase: 71-release-gate-publication-readiness
reviewed: 2026-12-01T00:00:00Z
depth: deep
scope: fix diff 6a50a02b..ce3c5d7f (71-07 WR-01, WR-02), excluding .planning
files_reviewed: 5
files_reviewed_list:
  - plugins/vibe-check/scripts/gitguard.py
  - plugins/vibe-check/scripts/test_hook_invocation_safe.py
  - plugins/vibe-check/scripts/test_readme_setup.py
  - README.md
  - plugins/vibe-check/README.md
findings:
  critical: 0
  warning: 2
  info: 4
  total: 6
status: issues_found
---

# Phase 71: Code Review Report (fix round 1: 71-07 WR-01 / WR-02)

**Reviewed:** 2026-12-01
**Depth:** deep
**Files Reviewed:** 5
**Status:** issues_found

## Summary

I reviewed the four fix commits (e357848b, f2731562, cedbe2c9, ce3c5d7f) against `gitguard_entry.py`, `hooks/hooks.json` and the rest of `gitguard.py`.

**WR-01 (deep-nesting allow):** the fix closes the hole. A vibe-check review agent cannot get around it. Claude Code writes the top-level `agent_id` key and the `agent_type` value `vibe-check:<x>`, and the agent controls only `tool_input`, so both substrings are always in a review agent's payload. Inside a JSON string an embedded `"` is escaped (`\"agent_id\"`), so text the agent writes cannot fake the `"agent_id"` substring in the main session either. The new branch exits only 0 or 2 and prints no traceback. I checked this by running it on Python 3.14.5. The targeted tests pass: 5 tests and 9 subtests in `test_hook_invocation_safe.py`, 1 test in `test_readme_setup.py`.

The match is a raw substring check, so it is broader than the parsed-path contract. The fix agent (exempt), other plugins' agents whose payload mentions `vibe-check:`, and a payload with `"agent_id": null` are now **blocked** on a deeply nested payload, which contradicts the parsed path and the documentation (WR-01). Half of the new condition has no test that would catch its removal (WR-02).

**WR-02 (README version sentence):** the sentence is accurate. The claim that a missing, empty or directory script is refused by the other script on any version holds for the scripts as written:
- `gitguard.py` missing or plugin folder missing: CPython itself exits 2 ("can't open file"), and `gitguard_entry.py` also returns 2.
- `gitguard.py` empty: Python exits 0, and the entry script refuses it because its size is 0.
- `gitguard.py` is a directory: Python exits 1, and the entry script refuses it because `isfile` is false.
- `gitguard_entry.py` missing, empty or a directory: `run()` → `_entry_script_problem` returns 2 before stdin is read.

The claim does rely on older Claude Code honouring the exec-form `args` array. That is still an untested assumption (set aside as SA-01). The new mutant in the README test is a tautology (IN-03).

No Critical findings.

## Warnings

### WR-01: The RecursionError branch blocks payloads the parsed path allows: the exempt fix agent, other plugins' agents and `agent_id: null`

**File:** `plugins/vibe-check/scripts/gitguard.py:1370-1377`
**Issue:** The new branch denies whenever the raw text contains `"agent_id"` and `vibe-check:` anywhere. The parsed path is narrower: a non-null `agent_id`, plus an `agent_type` that starts with `vibe-check:` and is not `vibe-check:fix`. I reproduced three wrong blocks against the live script on Python 3.14.5, each with a `tool_input` extra field nested 10^6 deep:
- `agent_type: "vibe-check:fix"` (exempt) → exit 2, "guard error (fail closed)"
- `agent_type: "other:x"` with command `grep vibe-check:bugs README.md` → exit 2
- `"agent_id": null` (the main thread under `_is_subagent_call`'s own contract) → exit 2

This contradicts the plugin README ("the hook never affects the main session or other plugins' agents") and the `hooks.json` description ("leaves calls from the main session, the fix agent and other plugins' agents unaffected"). The trigger needs a nested payload deep enough to raise RecursionError (about 1000 levels on 3.11), so it is rare in practice. But the contract and the code now disagree, and no test pins this behaviour.
**Fix:** Match the specific keys rather than any occurrence, and keep the same exemptions as the parsed path. A spoofed match inside `tool_input` can only make the check stricter, and a review agent cannot remove its own top-level `agent_type`, so this is still fail-closed for review agents:
```python
_DEEP_AGENT_RE = re.compile(r'"agent_type"\s*:\s*"(vibe-check:[a-z0-9-]{1,40})"')
_DEEP_ID_RE = re.compile(r'"agent_id"\s*:\s*(?!null\b)')
...
except RecursionError:
    text = stdin_text if isinstance(stdin_text, str) else ""
    if _DEEP_ID_RE.search(text) and any(
            m not in EXEMPT_AGENTS for m in _DEEP_AGENT_RE.findall(text)):
        sys.stderr.write(DENY_MESSAGE % REASON_GUARD_ERROR)
        return 2
    return 0
```
Add control rows that must exit 0: deep + `vibe-check:fix`, deep + `other:x` with no prefix, and, if null stays "main thread", deep + `"agent_id": null`.

### WR-02: Deleting the `GUARDED_PREFIX in text` half of the new condition breaks no test

**File:** `plugins/vibe-check/scripts/test_hook_invocation_safe.py:1208-1216, 1416-1459`
**Issue:** Every deep payload with an `agent_id` comes from `nested_agent_payload()`, which always sets `agent_type` to `REVIEW_AGENT` (`vibe-check:bugs`). The only deep payload without `vibe-check:` (`"deep nesting"`) also has no `agent_id`. Mutate line 1374 to `if '"agent_id"' in text:`:
- `test_review_agent_deep_payload_blocked`: still 2
- `test_main_session_deep_payload_allowed`: still 0, because there is no `agent_id`
- the differential rows: unchanged

All tests stay green, while every other plugin's subagent with a deep payload would be blocked. The `agent_id` half is locked by the main-session control. The prefix half is decorative: nothing could fail if it were removed. The new mutant (`if False:`) only shows that the whole branch matters, not that each half does.
**Fix:** Add a parameter to `nested_agent_payload` (e.g. `agent_type=REVIEW_AGENT`) and a control test asserting exit 0 for `agent_type="other:x"` with `agent_id` present. Add a matching mutant that drops `and GUARDED_PREFIX in text` and expects that control to flip to 2. If WR-01's fix is adopted, add the same pair for the `vibe-check:fix` exemption.

## Info

### IN-01: A deep-payload deny writes no block record, so the post-review notices are silent

**File:** `plugins/vibe-check/scripts/gitguard.py:1374-1376`
**Issue:** Every other deny path calls `_record_block` before writing `DENY_MESSAGE`. The RecursionError branch cannot, because there is no parsed `cwd`. So the owner's post-review notices never show that a review agent attempted something and was blocked. The agent still sees the deny, so nothing is lost on the safety side.
**Fix:** Write a minimal record with `cwd` taken from `os.getcwd()` (the hook runs in the session cwd) and `agent="unknown-agent", tool="unknown-tool", command=""`. Wrap it in the same `try/except Exception` used at line 1404. Or note the gap in the docstring.

### IN-02: The `hook_main` docstring still says malformed input fails open

**File:** `plugins/vibe-check/scripts/gitguard.py:1360-1363`
**Issue:** "Fails OPEN for anything that cannot be attributed to a guarded agent (malformed input, ...)". An unparseable-but-attributed deep payload now fails closed, and per WR-01 so do some unattributed ones. The `hooks.json` description has the same staleness.
**Fix:** Add one clause: "a payload too deeply nested to parse fails closed when its raw text names an agent id and a vibe-check agent type."

### IN-03: The "mutant" in `test_hook_version_sentence_in_both_readmes` cannot fail

**File:** `plugins/vibe-check/scripts/test_readme_setup.py:1314-1326`
**Issue:** `ROOT_HOOK_BULLET` and `PLUGIN_HOOK_PARAGRAPH` contain `HOOK_VERSION_SENTENCE` by construction. Once `assertIn(lock, collapsed)` passes, deleting that sentence from the text always removes `lock`, so `assertNotIn(lock, mutated)` is a tautology. The real locks are `count(...) == 1` and `assertIn(lock, collapsed)`. The docstring's "Mutant:" claim overstates what is tested.
**Fix:** Drop the mutant lines. Or make it meaningful by mutating the version number (`2.1.295` → `2.1.294`) and asserting that the existing exact-text lock test (`tested_case_problems` or the equivalent) reports a problem.

### IN-04: The test comment asserts "on any version" without evidence

**File:** `plugins/vibe-check/scripts/test_readme_setup.py:90-93`
**Issue:** "a missing, empty or directory script is refused by the other script (exit 2) on any version". This is true of the scripts' exit codes. Whether a Claude Code version older than 2.1.295 runs the exec-form `command` + `args` entry at all is recorded as ASSUMED in 71-RESEARCH (A1, line 230: "behaves as C5 [ASSUMED: unknown field ignored]"). The README text itself makes no "any version" claim, so this is a comment-accuracy issue only.
**Fix:** Say "on any Claude Code version that runs the exec-form hook".

## Set aside (needs ruling)

### SA-01: Behaviour of the two-entry exec-form hook on Claude Code versions older than 2.1.295

**Where:** `plugins/vibe-check/hooks/hooks.json` (`args` arrays); README.md:55; plugins/vibe-check/README.md:40
**Why excluded:** This is outside the fix diff, and it can only be settled by running an older CLI, not by reading code.
**Effect if left as is:** The new sentence tells users on older versions that only the timeout and missing-Python rows depend on 2.1.295. If an older CLI ignored `args` or rejected the hooks file, the missing, empty and directory rows would not block there either, and the README would overstate protection for those users. The one-step install floor is 2.1.275.
**Needs:** A ruling. Options: accept as is (state 2.1.295 as the minimum for the whole hook), or verify on one pre-2.1.295 CLI before release.

---

_Reviewed: 2026-12-01_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: deep_

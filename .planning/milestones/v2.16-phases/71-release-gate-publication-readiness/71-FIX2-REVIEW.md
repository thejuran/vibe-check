---
phase: 71-release-gate-publication-readiness
reviewed: 2026-12-01T00:00:00Z
depth: deep
scope: fix diff ce3c5d7f..af9cb328 (71-07 fix round 2), excluding .planning
files_reviewed: 3
files_reviewed_list:
  - plugins/vibe-check/scripts/gitguard.py
  - plugins/vibe-check/scripts/test_hook_invocation_safe.py
  - plugins/vibe-check/scripts/test_readme_setup.py
findings:
  critical: 0
  warning: 1
  info: 2
  total: 3
status: issues_found
---

# Phase 71: Code Review Report (fix round 2: 71-07 WR-01 / WR-02 / IN-03 / IN-04)

**Reviewed:** 2026-12-01
**Depth:** deep
**Files Reviewed:** 3
**Status:** issues_found

## Summary

I reviewed commits 134a7cfd (RED tests) and af9cb328 (fix). I checked the new code against `classify`, `_record_block` and `_is_subagent_call`, then ran the live hook (`python3 -E -s -X utf8 gitguard.py hook`, Python 3.14.5) on 21 hand-built payloads and 8 source mutants.

**The round-1 findings are closed.**
- **Round 1 WR-01:** these deep payloads now exit 0, the same as the parsed path: no `agent_id`, `"agent_id": null`, `vibe-check:fix`, and `other:x` with a command naming `vibe-check:bugs "agent_id"`.
- **Round 1 WR-02:** the "other plugin" control row pins the prefix check.
- **Round 1 IN-01:** a deep-payload deny now writes a block record. I saw `{"agent": "bugs", "tool": "Bash", "command": "", "reason": "refused: no command string (fail closed)"}`.
- **Round 1 IN-03:** the tautological README mutant was removed.
- **Round 1 IN-04:** the comment now reads "without that field".

**No wrong allow, wrong block or crash found.** All probes exited 0 or 2, with no traceback:
- **Blocked (exit 2):**
  - A review agent's `git push` with the deep value inside `tool_input` (reason: no command string), as a deep top-level value placed before or after `tool_input`, or as a deep object-of-objects.
  - A deep value whose strings contain `]]}}`, `\\\\` and `\"]`.
  - Tab, CR and LF whitespace between tokens.
  - `Write` with a deep `tool_input`, and a deep list as `tool_input`.
- **Allowed (exit 0):** `git status` with a deep top-level value.
- **Allowed (exit 0), same as `json.loads` on the flat form:** trailing data, a trailing comma, an unclosed deep value, a leading BOM, and a duplicate `tool_input` (the last one wins).

None of these malformed shapes can come from Claude Code's own serialisation. The agent controls only string contents, which JSON escapes.

**No crash path:**
- `_shallow_object` catches ValueError and RecursionError around every decode.
- Slicing (`text[i:i + 1]`) cannot raise IndexError.
- `_UNREAD` never reaches `json.dumps`. `_record_block` serialises only `_short_agent`, `_short_tool`, `_sanitize_command` and the reason string, and `_find_repo_root` rejects a non-string `cwd`.

**Targeted tests pass:** 9 tests and 13 subtests in `test_hook_invocation_safe.py`, 1 test and 2 subtests in `test_readme_setup.py`.

**Mutants:**
- **Killed:** removing the string handling in `_skip_value` (by the existing mutant test), removing the escape flag, and leaving the flag unreset (both by `test_brackets_in_strings_inside_the_deep_value`).
- **Survived:** the whitespace mutant below (WR-01) and four harmless mutants (IN-01).

## Warnings

### WR-01: Every deep-payload test uses spaced JSON (`", "`, `": "`), so a whitespace regression that lets a review agent's `git push` through on compact input passes all tests

**File:** `plugins/vibe-check/scripts/test_hook_invocation_safe.py:1214-1229` (fixture); `plugins/vibe-check/scripts/gitguard.py:1404, 1414, 1425` (the `skip_ws` calls it should guard)
**Issue:** `nested_agent_payload` always builds `{"agent_id": "a1", "agent_type": ..., "tool_input": {"command": ...`, with one space after every `,` and `:`. Claude Code very likely sends compact `JSON.stringify` output with no whitespace. No fixture has that shape, so the tests cannot tell "skips any whitespace" apart from "skips exactly one space".

I checked this with the mutant `i = skip_ws(i + 1)` → `i = i + 2` after the `:` (gitguard.py:1414):
- All 8 test payloads keep their expected verdict (review push 2, top-level push 2, top-level status 0, brackets-in-strings 2, and the four controls 0).
- The compact payload `{"agent_id":"a1","agent_type":"vibe-check:bugs","tool_name":"Bash","tool_input":{"command":"git push origin main","x":[[…10^6…]]}}` exits **0**. `raw_decode` starts one character past the opening quote, raises ValueError, `_shallow_object` returns None, and the hook allows.

That reopens the round-1 WR-01 hole (a review agent's deep `git push` allowed) with every test green. The mutant `ws = " "` (dropping tab, CR and LF) also survives. It is harmless for compact input but shows the same blind spot.
**Fix:** Add a `compact=False` parameter to `nested_agent_payload` and build with `json.dumps(..., separators=(",", ":"))`-style text when it is set. Then run `test_review_agent_deep_payload_blocked` and `test_deep_top_level_field_keeps_the_normal_verdict` on both shapes:
```python
for compact in (False, True):
    with self.subTest(compact=compact):
        rc, _out, err = guard_hook(root, self.repo,
                                   nested_agent_payload(compact=compact))
        self.assertEqual(rc, 2, err[-200:])
```
Optionally add one row with `\n\t` between tokens to pin the full whitespace set.

## Info

### IN-01: Four harmless mutants of `_shallow_object` survive, and the deep-payload block record has no test

**File:** `plugins/vibe-check/scripts/gitguard.py:1404-1431`; `plugins/vibe-check/scripts/test_hook_invocation_safe.py:1429-1441`
**Issue:** Four mutants survive all tests:
- dropping the trailing-data check (`return out if skip_ws(i + 1) == len(text) else None` → `return out`)
- `_UNREAD` → `None`
- `except (ValueError, RecursionError)` → `except ValueError` (line 1430). Its RecursionError half is unreachable: key and scalar decodes cannot recurse.
- `ws = " "` (covered under WR-01)

None of them causes a wrong allow on input Claude Code can send. Dropping the trailing check only makes malformed input stricter. `_UNREAD` and `None` behave the same for every field Claude Code writes as a string. So these are documentation-of-intent gaps, not safety gaps.

Separately, round 1 IN-01 (a block record for a deep deny) is now fixed only as a side effect. No test asserts that a record is written, so a later return of a "just deny" branch would silently drop the notice again.
**Fix:** In `test_review_agent_deep_payload_blocked`, add `cwd` = the scratch repo to the payload and assert one line in `.turingmind/git-guard/blocks.jsonl` with `"reason": "refused: no command string (fail closed)"`. Either drop the RecursionError half of the outer `except` at line 1430, or comment that it is defensive.

### IN-02: `_skip_value` accepts malformed text inside a deep value that `json.loads` would reject

**File:** `plugins/vibe-check/scripts/gitguard.py:1360-1383`
**Issue:** The skip counts brackets without checking structure. For example, `"x": [[…deep…]] junk ]` would be accepted if the deep part comes before the junk. That turns such a payload into a judged object instead of "not JSON". It can only make the hook stricter (more payloads judged, the value is `_UNREAD` either way), and Claude Code cannot emit it. The docstring of `_shallow_object` ("None when `text` is not one JSON object") overstates the check.
**Fix:** Reword the docstring: "None when the top-level structure is not one JSON object; a too-deep value is skipped by bracket counting and not validated."

## Set aside (needs ruling)

### SA-01: The Python-level bracket skip is much slower than the C decoder, which matters only where a hook timeout allows the call

**Where:** `plugins/vibe-check/scripts/gitguard.py:1360-1383`
**Why excluded:** Performance is out of v1 scope. It also needs an input shape that is very unlikely to be reachable: a deep free-form object in the `tool_input` of a tool the hook would block (Bash, Write, Edit, …). Those tools' schemas take strings, not nested objects.
**Effect if left as is:** On Python 3.14.5, a 10^6-deep value takes 0.2 s and a 10^7-deep value 1.4 s (about 7M characters per second). Round 1's C-speed substring check was about 10x faster. On Claude Code 2.1.295 or later a timeout blocks, so nothing changes there. On older versions, a timeout lets the call through. A review agent's payload of roughly 70 MB of nesting would reach the 10-second limit and be allowed instead of refused.
**Needs:** A ruling: accept (my recommendation, given the shape is unreachable for the blocked tools), or cap the skip, e.g. refuse when `len(text)` exceeds a few MB and the payload names a non-exempt vibe-check agent.

---

_Reviewed: 2026-12-01_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: deep_

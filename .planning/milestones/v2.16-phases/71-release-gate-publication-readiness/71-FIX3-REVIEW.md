---
phase: 71-release-gate-publication-readiness
reviewed: 2026-12-01T00:00:00Z
depth: standard
scope: fix diff af9cb328..0842472a (71-07 fix round 2 review WR-01), excluding .planning
files_reviewed: 1
files_reviewed_list:
  - plugins/vibe-check/scripts/test_hook_invocation_safe.py
findings:
  critical: 0
  warning: 0
  info: 2
  total: 2
status: issues_found
---

# Phase 71: Code Review Report (fix round 3: answer to 71-FIX2-REVIEW WR-01)

**Reviewed:** 2026-12-01
**Depth:** standard
**Files Reviewed:** 1
**Status:** issues_found (info only)

## Summary

I reviewed commit 0842472a, which changes tests only. It adds `nested_agent_payload(compact=True)` and runs `test_review_agent_deep_payload_blocked` and `test_deep_top_level_field_keeps_the_normal_verdict` on both the spaced and the compact payload.

**71-FIX2-REVIEW WR-01 is closed.**

**The compact transformation is correct for every call the tests make.** I built each payload at a nesting depth of 3 so `json.loads` could read it, and compared the spaced and compact forms with `json.loads`:
- Default push, `git status`, `where="tool_input"` and `where="top"`, and `agent_id=None` all give the same object in both forms.
- The compact text has no space after any `,` or `:` outside the command, for example `{"agent_id":"a1",...,"tool_input":{"command":"git push origin main","x":[[[]]]}}`.
- **The command placeholder swap is correct.** The command `echo "a, b: c", x: y` comes through unchanged, and so does the edge case `command="command"`, whose JSON text matches the key `"command"`.
  - `json.dumps` escapes NUL as `\u0000`, so the `"\0"` placeholder can never clash with the command text.
  - The first match of the command's JSON text in `rest` is always the command's value, because `rest` starts with `{"command": `.
  - The only text that can match earlier is the key `"command"`, and the command `command` contains nothing the replacement would change.

**The compact case does catch the whitespace mutant.** I ran the two tests against a mutated scratch copy of gitguard.py, patching it in through `scratch_root`; the shipped gitguard.py was not touched:

| Mutant in `_shallow_object` | spaced subtest | compact subtest |
|---|---|---|
| none | pass | pass |
| after `:`, `i = skip_ws(i + 1)` → `i = i + 2` (the WR-01 mutant) | pass | **FAIL (both tests)** |
| after `:`, → `i = i + 1` | **FAIL (both tests)** | pass |
| after `,`, → `i = i + 2` | pass | **FAIL (both tests)** |
| after `,`, → `i = i + 1` | **FAIL (both tests)** | pass |

So each form kills mutants the other cannot, and neither subtest is decorative. The new `assertNotIn(b": " / b", ", data[:200])` lines are real guards too: they would fail if `compact` were ignored. All the structural text (about 120 bytes) falls inside the first 200 bytes.

**Targeted run:** `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_hook_invocation_safe.py -k HookExitCodes` → 9 passed, 17 subtests passed.

**Convention check:** no findings.

**Not addressed by this commit, and still open from 71-FIX2-REVIEW:** the `ws = " "` mutant still survives (FIX2 IN-01). That is expected, because neither form puts a tab, CR or LF between tokens. It is not a wrong-allow on input Claude Code sends.

## Info

### IN-01: `compact=True` also strips `", "` and `": "` inside `agent_id`, `agent_type` and `inner` strings. Only the command is protected.

**File:** `plugins/vibe-check/scripts/test_hook_invocation_safe.py:1231-1237`
**Issue:**
- The head (everything before `"tool_input": `) gets a plain `.replace(", ", ",").replace(": ", ":")`.
- The rest is protected only for the command text.

So any string value other than the command is silently changed. The JSON is still valid, but it holds different values:
- `agent_type="vibe-check:a, b"` becomes `"vibe-check:a,b"`.
- `agent_id='"x: y"'` becomes `"x:y"`.
- `inner='"a, b: c"'` becomes `"a,b:c"`.

I confirmed all three: `json.loads` of the compact form differs from the spaced form. No current caller passes these with `compact=True`, so no test is wrong today. But the docstring says only that spaces after `,` and `:` are dropped. A future row such as "compact + `other:x` agent named in the command" or "compact + brackets-in-strings `inner`" would test a payload different from the one its author meant, and it would do so silently.
**Fix:** Build the compact form structurally instead of by text replacement. Assemble the pieces with a separator variable, so string values are never rewritten:
```python
sep, col = (",", ":") if compact else (", ", ": ")
head = ('{"agent_id"%s%s%s' % (col, agent_id, sep)) if agent_id is not None else "{"
...
```
Or, at minimum, have the docstring say that only the command string is protected.

### IN-02: Only the first test checks that the compact payload is really compact

**File:** `plugins/vibe-check/scripts/test_hook_invocation_safe.py:1463-1472`
**Issue:** `test_review_agent_deep_payload_blocked` checks `assertNotIn(b": ", ...)` and `assertNotIn(b", ", ...)` on the compact data. `test_deep_top_level_field_keeps_the_normal_verdict` does not. That test builds its payload with `where="top"`, and the trailing `, "x": ` is rewritten in a different place from the `where="tool_input"` form.

Today the transformation is correct for `where="top"`: the mutant table above shows that the compact subtest of this test kills the mutant. A later change that left the `where="top"` tail spaced, though, would make that subtest a silent copy of the spaced one.
**Fix:** Move the compactness check into a small helper, or into `nested_agent_payload` itself when `compact=True`. A simple form: `assert b", " not in data.replace(cmd_bytes, b"")`. Then every compact caller is covered.

## Set aside (needs ruling)

None.

---

_Reviewed: 2026-12-01_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: standard_

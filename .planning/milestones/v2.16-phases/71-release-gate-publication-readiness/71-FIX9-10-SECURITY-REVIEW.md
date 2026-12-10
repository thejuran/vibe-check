---
phase: 71-release-gate-publication-readiness
reviewed: 2026-12-10T04:42:01Z
depth: deep
scope: security only, fix diffs 902b1758..afb79956 (round 9) and afb79956..36a937fd (round 10), excluding .planning; code correctness is in 71-FIX9-REVIEW.md and 71-FIX10-REVIEW.md
files_reviewed: 8
files_reviewed_list:
  - plugins/vibe-check/scripts/codex_line.py
  - plugins/vibe-check/phases/review/30-collect-score.md
  - plugins/vibe-check/phases/deep-review/30-codex-collect.md
  - plugins/vibe-check/phases/review/00-scope.md
  - plugins/vibe-check/scripts/test_codex_line.py
  - plugins/vibe-check/scripts/test_prhead.py
  - plugins/vibe-check/scripts/fixtures/xline/envelope-x.json
  - plugins/vibe-check/scripts/fixtures/xline/scored-x.json
findings:
  critical: 0
  warning: 0
  info: 2
  total: 2
status: issues_found
---

# Phase 71: Security Review (fix rounds 9 and 10: the Codex line reads the envelope)

**Reviewed:** 2026-12-10
**Depth:** deep (security only)
**Files Reviewed:** 8 (the 4 shipped files in full; tests and fixtures checked only for anything that runs or ships)
**Status:** issues_found (2 info; no critical, no warning)

## Summary

Round 9 gives `codex_line.py` a second input, `--envelope <path>`. The score fence passes it as `--envelope /dev/fd/3 3<<<"$FINDINGS_ENVELOPE_JSON"`. Round 9 also makes the helper import the sibling `score` module so it can call `score._member_ref`. Round 10 changes only the match key, from a JSON dump of the whole projected record to the tuple `(agent, file, line, title)`, and accepts envelope shapes the scorer accepts. The rest of the diff is wording, tests and fixtures.

I found no vulnerability that could be exploited, in either round. I found two hardening notes. Both fail safe: the review continues and no Codex outcome line is printed.

Experiments ran in a scratch directory outside the repo, against the real helper, with Homebrew Python 3.14.5 and macOS `/usr/bin/python3` 3.9.6, under `/bin/bash` 3.2.57 and `/bin/zsh`. Bash 5 is not installed on this machine, so its behavior below comes from its documented here-string semantics and was not run. The scratch directory was deleted afterwards. `pytest -q test_codex_line.py`: 21 passed, 28 subtests.

**What holds (with the scenario tried):**

- **No reviewed-repo text can reach the printed line.** On `joined`, the only output is `"✓ Codex joined — %d findings (%d cross-confirmed)" % (n, m)`. Both values are Python ints that the helper counts itself. The other outcomes print fixed strings or a slug checked against `codex_gate.SLUGS`. Agent-written titles, files and lines are only compared as set members and never formatted into output. Tried: a title containing `\nCODEX_LINE=FAKE %s %n`, `$(touch …)`, backticks, `${HOME}`, `$((1+1))`, a lone surrogate `\ud800`, and list or object values for title, file or line. Every case printed only the fixed template with integers, and the `%` sequences were never interpreted.
- **The here-string adds no shell expansion.** `3<<<"$FINDINGS_ENVELOPE_JSON"` expands the variable once, inside double quotes. The shell does not rescan the resulting value. A value containing `$(touch PWNED_SUBST)`, `` `touch PWNED_BT` ``, `${HOME}` and `$((1+1))` reached the helper byte-for-byte under bash 3.2 and under zsh. The match count of 1 proves the bytes were identical, and no `PWNED_*` file appeared. Bash 5 treats the here-string word the same way: one expansion, no rescan of the value. The variable is the same one the scorer call already reads with `printf '%s' "$FINDINGS_ENVELOPE_JSON"`, so this adds no new place where untrusted text meets the shell. How the variable is assigned did not change in these rounds.
- **Reviewed content cannot redirect `--envelope`.** `/dev/fd/3` is a literal in the fence, not a substituted placeholder. On macOS it is served by the kernel's fdesc filesystem, and on Linux by a `/proc` link. A repository cannot plant anything there. If the `3<<<` redirect were dropped, fd 3 is not open in the Bash tool (EBADF), and the helper refuses cleanly ("the envelope cannot be read", exit 2) instead of reading something else. Even an arbitrary path would disclose nothing. A non-JSON file containing `SECRET=hunter2` gave only "the envelope is not JSON". The refusal messages are fixed text and never echo file content or the path.
- **Importing `score` cannot be hijacked.** With `python3 -E -s script.py`, `sys.path[0]` is the script's own directory, never the current directory. `-E` ignores `PYTHONPATH` and `PYTHONSTARTUP`, and `-s` drops the user site directory. The helper's `sys.path.insert(0, <its dir>)` only repeats that directory. I put `score.py`, `json.py`, `codex_gate.py`, `argparse.py`, `os.py` and `sys.py` in the current directory, each of which writes a marker file and exits 99, and also set `PYTHONPATH=$PWD`. With `-E -s`: exit 0, correct output, no marker file. Control without `-E`: exit 99 and `PWNED_argparse` appeared, which shows that the flag is what blocks it. `score.py` imports only `hashlib`, `json`, `re` and `sys`. No file in `scripts/` has a standard-library module name. The import happens only on `joined` and has no side effects at import time, because the `__main__` guard is at line 3270. `$SCORE_PY` and the helper both resolve under the same trusted `$VC_ROOT` (`01-bootstrap.md:25`), so the import adds no new trust root.
- **Odd envelopes are refused cleanly.** Each of these gave exit 2 with one fixed stderr line: an integer of 5,000 digits (Python's int limit raises `ValueError`, which is caught), bytes that are not UTF-8, a `findings` that is not a list, a directory, and a missing fd. `NaN` tokens in stdin are tolerated and still give integer output. Round 10's `_member_ref` turns agent, file and title into str and line into an int or None, so the key can always be hashed. Round 9's `json.dumps(sort_keys=True)` key is gone, and with it one recursive step.
- **Size.** A 62 MB envelope, fed both as stdin and through the here-string: exit 0 in 5.2 s. Memory use is about twice the envelope, which is the same order as the scorer that already reads it.
- **Stdlib only, and `-E -s` kept.** The helper imports `argparse`, `json`, `os` and `sys`, plus the trusted siblings `codex_gate` and `score`. It starts no subprocess, opens no network connection and writes nothing except stdout and stderr. The fence and the tests keep `python3 -E -s`.

## Info

### IN-01: A deeply nested envelope crashes the helper with a traceback (round 9 added the envelope path)

**File:** `plugins/vibe-check/scripts/codex_line.py:99-103` (`_json_object`; called for the envelope at line 135 and for stdin at line 148)
**Issue:** `_json_object` catches `UnicodeDecodeError` and `ValueError` but not `RecursionError`, which `json.loads` raises on deep nesting. The docstring (lines 38-43) promises exit 2, one stderr line and no traceback. In the fence the scorer parses the same envelope first, so most deep inputs stop there. The helper calls `json.loads` from a few stack frames deeper than the scorer does, though, which leaves a narrow gap where the scorer succeeds and the helper crashes. Scenario, reproduced with `/usr/bin/python3` 3.9.6: an envelope with a Codex finding whose extra field nests 990 arrays deep. `score.py` exits 0. `codex_line.py` then exits 1 with a full traceback ending in `RecursionError: maximum recursion depth exceeded while decoding a JSON array`, and the traceback shows the local plugin path. At depths 988 and below both succeed, and at 992 and above the scorer halts first. On 3.14 the gap moves to roughly 100k-200k levels; I did not pin it down. Effect: `|| :` absorbs the failure, `$SCORE_EXIT` and `$SCORED` are unchanged, and the report shows its fixed "could not be generated" text. The Codex line is lost for that pass, and the stderr shows a local path to the user's own session. Nothing spreads further, and no repository text appears in the output. Reaching this needs an agent's finding JSON to nest about 1,000 levels deep, for example through prompt injection in reviewed code. The stdin parse had the same uncaught exception before round 9. Round 9 added a second parse that can hit it.
**Fix:**
```python
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise Refused("%s is not JSON" % what)
```
Optionally, also catch `MemoryError` in `main()` as a refusal. Add a test that feeds roughly 100,000 levels of nesting and expects exit 2 with no `Traceback` in stderr.

### IN-02: The here-string briefly writes the envelope to a temp file on disk

**File:** `plugins/vibe-check/phases/review/30-collect-score.md:153`
**Issue:** Bash 3.2 and zsh back a here-string with a temporary file. Bash 5.1 and later do the same when the text is larger than the pipe buffer. I watched fd 3 from inside the child process. Bash 3.2 used a regular file `/private/var/tmp/sh-thd-<n>`, and zsh used `/private/tmp/zsh<rand>`. Both were mode 0600, created exclusively, and already unlinked (nlink=0) before Python started. So the envelope, which holds code excerpts from the reviewed repository and the agents' findings, lands for a moment in a directory shared by all local users. Other users cannot read it because of the mode. If the shell were killed between writing and unlinking, the file would stay behind, still mode 0600. Step 4 describes the scorer call as "data in on stdin … no temp file", and this call does not meet that description. This is covered by T-71-30's acceptance (code excerpts from a public repository, no secrets), so it is not a vulnerability. It is recorded here so the "no temp file" property is not assumed for this fence.
**Fix:** Accept it and note it. If you want a pipe instead, pass the envelope as a second stdin-like stream through process substitution, and test it under bash 3.2 and zsh first, because process substitution behaves differently between them. Or reword the step-4 sentence so that "no temp file" applies only to the scorer call.

## Set aside (needs ruling)

### SA-01: The developer override lets reviewed code supply the helper and its `score` import

**Where:** `plugins/vibe-check/phases/shared/01-bootstrap.md:20-25`
**Why excluded:** This is the existing TRUST-01 design. When `VIBE_CHECK_PLUGIN_ROOT`, or `--plugin-dir`, points at the working tree under review (dogfooding vibe-check on itself), that tree supplies `score.py` and every helper. Rounds 9 and 10 only add one more file under the same root. They create no new trust root.
**Effect if left as is:** Only in dev mode, reviewing vibe-check with itself: the code being reviewed also runs the review. It already did before these rounds.
**Needs:** None for this candidate. Accept, as already ruled under TRUST-01.

---

_Reviewed: 2026-12-10T04:42:01Z_
_Reviewer: Claude (bm-code-reviewer, security pass)_
_Depth: deep_

---
phase: 71-release-gate-publication-readiness
reviewed: 2026-12-10T03:30:00Z
depth: deep
scope: fix diff afb79956..36a937fd (ruling REV-9, 71-XLINE2-FIX.md "Follow-up: fix round 10"; RED 5af730e9, fix 36a937fd), excluding .planning
files_reviewed: 4
files_reviewed_list:
  - plugins/vibe-check/phases/deep-review/30-codex-collect.md
  - plugins/vibe-check/scripts/codex_line.py
  - plugins/vibe-check/scripts/test_codex_line.py
  - plugins/vibe-check/scripts/test_prhead.py
findings:
  critical: 0
  warning: 2
  info: 3
  total: 5
status: issues_found
---

# Phase 71: Code Review Report (fix round 10: ruling REV-9, a fresh Codex finding is matched on identity)

**Reviewed:** 2026-12-10
**Depth:** deep
**Files Reviewed:** 4
**Status:** issues_found (2 warnings, 3 info; no critical)

## Summary

I reviewed the fix diff `afb79956..36a937fd` against 71-FIX9-REVIEW.md, the spec section "Follow-up: fix round 10" in 71-XLINE2-FIX.md, and ruling REV-9. The diff changes how `codex_line.py` matches a scored member to this pass's Codex findings. It now compares `(agent, file, line, title)` from `score._member_ref` instead of the whole record. It also accepts a missing `findings` key and skips non-object entries in the envelope, fixes the refusal wording, adds a lock for the second STOP sentence, and changes one line of 30-codex-collect.md.

**What holds:**
- **FIX9 WR-01 is fixed.** On pass 2, a Codex re-report of a carried finding with the same title at the same line now counts 1, with either lane leading and with the `problem` text reworded. `test_pass2_reported_again_counts` checks this on rows built by the real score.py. Its "codex problem reworded" subtests fail against the old whole-record match, so the test is not vacuous.
- **FIX9 WR-02 is fixed for pass 1.** A Codex Needs-verification item counts `1 findings (0 cross-confirmed)`. Both `test_needs_verification_codex_counts` and the mutant `test_whole_record_match_trips` trip on the old match.
- **The carried-only fix (REV-678, FIX8 WR-01) still holds.** On pass 2, a carried Codex row with nothing fresh gives `0 (0)`, and so does one with only a fresh `bugs` finding. This is true for regular rows, for line-less rows, and for a carried Needs-verification row (`exp10.py` A and B, "nothing fresh").
- **Odd values cannot crash the match.** `_member_ref` turns agent, file and title into strings and line into an int or None, so the key can always be hashed. Mixing a non-object with dict entries in the envelope does not raise.
- **Envelope acceptance is locked.** Refusing a missing `findings` key trips a test, and so does refusing or crashing on a non-object entry (mutants `nofindings_refuse` and `oddentry_refuse`).
- **Other rules hold.** `python3 -E -s` is unchanged in the fence and the tests. The stdlib-only test passes. `score` is still imported only on joined.
- **The PR-head second sentence is locked.** `SILENT_STOP_SENTENCE` matches 00-scope.md word for word. Both the "continue" and the "removed" mutants trip for each sentence.
- **No other wording is stale.** 30-codex-collect.md step 5 and 30-collect-score.md:156 now agree with the helper. The leftovers are listed in IN-02.

**Targeted runs:**
- `pytest -q -p no:cacheprovider test_codex_line.py test_prhead.py`: 41 passed, 70 subtests.
- `test_helper_consumers.py` and `test_helper_invocation_safe.py`: 84 passed, 1493 subtests.
- `.github/scripts/test_stdlib_only.py`: 21 passed.
- The mutants ran on a copy of the plugin in the scratchpad (`mut10/`). The scenario scripts are `exp10.py`, `exp10_old.py` (the same scenarios against the afb79956 helper), `exp10b.py`, `exp10c.py` and `exp10d.py`, all in the session scratchpad. They use the real score.py and the shipped helper.

**What is still wrong:**
- **WR-01.** The identity key fixes the two reported under-counts. It now over-counts in two cases where score.py keeps the carried copy and the fresh re-report in separate rows, and it still under-counts when score.py folds a fresh Needs-verification re-report into the carried row at the old line.
- **WR-02.** No behavioural test pins any field of the key. Dropping `line`, `title` or `file` from `_identity` leaves every behavioural test green.

## Warnings

### WR-01: The identity key counts one fresh Codex finding twice when score.py keeps the carried copy in a separate row, and counts 0 when a Needs-verification re-report moved lines

**File:** `plugins/vibe-check/scripts/codex_line.py:119-123`, `:150-155` (with `score.py:2966-3005`, the Needs-verification admission and the kept-open rows)
**Issue:** A row now counts when any of its Codex members has the same `(agent, file, line, title)` as a fresh Codex finding. A carried member that shares that identity therefore counts, even in a row that does not hold the fresh finding. In the regular group loop this is harmless, because a carried and a fresh record at the same int line always fall into one site group and form one row. score.py has three paths that leave them in separate rows:

| Case (pass 2, `codex.status` joined) | Rows score.py emits | Shipped line | afb79956 line | Correct |
|---|---|---|---|---|
| **B.** Codex Needs-verification item at `src/a.py:12`. The code at line 12 changed (carried status `needs-recheck`), and Codex raises the same item again. | 2 NV rows: the carried one keeps its stored `stable_hash`, the fresh one is hashed from the new code | `2 findings (0 cross-confirmed)` | `0 (0)` | `1 (0)` |
| **C2.** A carried Codex row falls below `min_confidence` (kept open). Codex re-reports it at higher confidence after the line's code changed. | the fresh row plus a `kept_open: below-min-confidence` row | `2 findings (0 cross-confirmed)` | `1 (0)` | `1 (0)` |
| **H.** Needs-verification item at line 12. Code is inserted above it, so it moves to line 20 with the same text, and Codex re-reports it at line 20. | 1 NV row: the carried one at line 12. score.py drops the fresh copy because the hash matches (`score.py:2977-2978`). | `0 findings (0 cross-confirmed)` | `0 (0)` | `1 (0)` |

- **B and C2 are new over-counts.** The afb79956 helper did not over-count them. B is the case FIX9 WR-02 was about, a Codex Needs-verification item, now on a fix-and-re-review loop where the owner touched the line. C2 needs `min_confidence` set and the carried confidence below it, so it is narrow.
- **H is an under-count that remains.** Lines shifting between passes are common on fix loops. The row is there, Codex re-raised it, and the line says 0.
- **A related case already existed.** A line-less Codex finding (`line` null or non-int, which score.py never groups) that Codex reports again also gives 2, with this helper and with the afb79956 one (`exp10.py` A and A2). Codex's schema requires an integer `line_start`, so this is only reachable through odd input, and I do not count it as a separate finding.
- **Effect on the user.** In B and C2 the report says Codex found 2 things this pass when it reported 1. In H it says Codex found nothing while it re-raised a listed item. This is the same harm REV-678 and REV-9 set out to remove: the line's count disagrees with what Codex actually did this pass.

**Fix:** Let each fresh Codex finding count toward at most one row, and match a Needs-verification row the way score.py merges it, by hash:
```python
import collections
def _fresh_codex(path):
    ...
    codex = [f for f in findings if isinstance(f, dict) and f.get("agent") == CODEX]
    ids = collections.Counter(_identity(f) for f in codex)
    nv_hashes = collections.Counter(
        score.stable_hash(f.get("file"), score._canonical_for_hash(f), f.get("title"))
        for f in codex if f.get("needs_verification") is not None)
    return ids, nv_hashes

# _counts: visit rows with status "new" first, then the rest. A row counts when
# one of its Codex members has an identity with a positive count left
# (decrement it), or when it is a needs-verification row whose stable_hash has
# a positive count left in nv_hashes (decrement it).
```
With the counter, B and C2 give 1, because the fresh row uses up the one fresh identity before the carried row is checked. The hash fallback gives H 1, because a fresh NV finding's hash equals the carried row's stored hash, which is exactly why score.py dropped it. Check `_canonical_for_hash` against an envelope finding before relying on it: the envelope carries the orchestrator's `canonical_line_content`, which is what score.py hashes. Add pass-2 helper tests for B, C2 and H built with `score.run`.

### WR-02: No behavioural test pins the identity key; dropping `line`, `title` or `file` from it passes every behavioural test

**File:** `plugins/vibe-check/scripts/test_codex_line.py:460-491` (the mutant), `:388-422` (`test_pass2_reported_again_counts`), `plugins/vibe-check/scripts/codex_line.py:122`
**Issue:** The full file fails on each of these three mutants of `_identity`:
- `(agent, file, title)`, with `line` dropped
- `(agent, file, line)`, with `title` dropped
- `(agent, line, title)`, with `file` dropped

But in each case the only failure is `test_whole_record_match_trips`, and only because its `self.assertNotEqual(mutant, self.source)` guard finds no text to replace. With that test excluded (`-k 'not test_whole_record_match_trips'`), all 20 other tests and 28 subtests pass for every one of the three mutants. So the lock trips on the exact text of the return line, not on behaviour. The "both again", "reworded", NV and carried-only cases all keep one carried and one fresh Codex record at the same file, line and title, so no test can tell a three-field key from a four-field one.
- **Harm such a regression would cause, reproduced with the `line` dropped (`exp10d.py`).** Pass 2 has a carried Codex row "Unvalidated input" at `src/a.py:30`, and Codex newly reports "Unvalidated input" at line 10. The shipped helper prints `1 findings`, which is correct. The mutant prints `2 findings`. Generic Codex titles repeated across sites are common.
- **Why it matters.** REV-9 asked for a test-first identity lock. A later edit that "simplifies" the key would bring back the FIX8-class over-count, and the test would not catch it.

**Fix:** Add pass-2 helper tests on real score.py rows, one for each field: a carried Codex row and a fresh Codex finding that share every field except one.
- **Line differs by more than 2** (separate rows): expect `1 findings`.
- **Same line, title differs:** use a carried-only Codex row at line 30 and a fresh Codex finding with a different title at line 30. They form one row, which holds the fresh member, so this one passes either way. Instead, put the carried row and the fresh finding in different files with the same title to pin `title` and `file` independently. Expect `1 findings` in each case.

Then rewrite `test_whole_record_match_trips` (or add a sibling) to run the three dropped-field mutants through those tests, so the lock trips on behaviour, not on source text.

## Info

### IN-01: `"findings": null` in the envelope is still refused, although score.py accepts it; FIX9 IN-01's named case is now locked the wrong way

**File:** `plugins/vibe-check/scripts/codex_line.py:132-139`; `plugins/vibe-check/scripts/test_codex_line.py:284-288` (`env-findings-null`)
**Issue:** score.py treats a missing or null `findings` as a legal empty review (`score.py:2182-2191`: `if raw_findings is not None and not isinstance(...)`; `findings = list(raw_findings or [])`). I checked this with `score.run`: it returns 0 rows. The helper reads `doc.get("findings", [])`, which keeps an explicit null, and then refuses it with `the envelope's findings is not a list`. The code comment says "a non-list `findings` halts the scorer", which is false for null. The new refusal row `env-findings-null` locks the mismatch: mutants that accept null (`doc.get("findings") or []`, or replacing the refusal with `[]`) each fail that row. FIX9 IN-01 named `"findings": null` as its example, and REV-9 says "the envelope inputs the scorer accepts are accepted", so that item is not closed for its own case. The effect is small and safe: if the orchestrator ever writes null, the report shows the "could not be generated" text instead of `0 findings (0 cross-confirmed)`.
**Fix:** `findings = doc.get("findings"); findings = [] if findings is None else findings`, keep the non-list refusal, and move `env-findings-null` from the refusal rows to the acceptance rows.

### IN-02: Two docstrings still describe the old contract

**File:** `plugins/vibe-check/scripts/codex_line.py:38-40`, `:127`
**Issue:** The module docstring's exit-2 clause still says the envelope is refused when it is "not a JSON object with a `findings` list of objects". Since this diff, a missing `findings` key and non-object entries are accepted. `_fresh_codex_keys`'s docstring says it returns findings "as score.py's member records", but it now returns identity tuples. The fix commit updated the other wording sites: 30-codex-collect.md:72, 30-collect-score.md:156 and the joined clause of the module docstring.
**Fix:** Change line 38-40 to "the envelope missing, unreadable, not a JSON object, or with a non-list `findings`". Change line 127 to "This pass's Codex findings, as (agent, file, line, title) identities under score.py's member projection."

### IN-03: The non-object-entry acceptance row cannot tell "skip the entry" from "ignore the whole envelope"

**File:** `plugins/vibe-check/scripts/test_codex_line.py:291-296` (`env-odd-entry`)
**Issue:** The row sends `{"findings": [1, "x"]}` with a scored input that has no Codex member, and expects `0 findings`. The mutant "return an empty set when any entry is not an object" passes the whole file (21 passed). That mutant would turn a joined pass with one stray entry and a real Codex finding into `0 findings` on the user's report.
**Fix:** Add a Codex finding next to the stray entries, for example `{"findings": [1, <codex finding at src/a.py:12>]}`, with a scored row that holds the matching member, and expect `1 findings`.

## Set aside (needs ruling)

None. WR-01's "count each fresh Codex finding toward at most one row" follows the spec's own definition: N is the rows "that hold one of this pass's Codex findings", and a carried copy is not this pass's finding (REV-678). It needs no new product decision.

**Operational note (not a finding):** at about 03:20Z I mistakenly copied the afb79956 helper into `plugins/vibe-check/scripts/old_codex_line_x.py` for a comparison run. I deleted it in the next command, a few seconds later, and `git status` confirms the source tree is clean. If the background full suite reports a failure that names `old_codex_line_x.py`, that failure comes from this stray file, not from the candidate.

---

_Reviewed: 2026-12-10T03:30:00Z_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: deep_

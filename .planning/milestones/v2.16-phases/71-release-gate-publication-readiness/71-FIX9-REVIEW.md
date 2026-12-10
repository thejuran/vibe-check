---
phase: 71-release-gate-publication-readiness
reviewed: 2026-12-07T21:30:00Z
depth: deep
scope: fix diff 902b1758..afb79956 (ruling REV-678, 71-XLINE2-FIX.md; RED 4a4968d4, fix afb79956), excluding .planning
files_reviewed: 8
files_reviewed_list:
  - plugins/vibe-check/phases/deep-review/30-codex-collect.md
  - plugins/vibe-check/phases/review/00-scope.md
  - plugins/vibe-check/phases/review/30-collect-score.md
  - plugins/vibe-check/scripts/codex_line.py
  - plugins/vibe-check/scripts/fixtures/xline/envelope-x.json
  - plugins/vibe-check/scripts/fixtures/xline/scored-x.json
  - plugins/vibe-check/scripts/test_codex_line.py
  - plugins/vibe-check/scripts/test_prhead.py
findings:
  critical: 0
  warning: 2
  info: 3
  total: 5
status: issues_found
---

# Phase 71: Code Review Report (fix round 9: ruling REV-678 item 1, the joined counts cover only this pass's Codex findings)

**Reviewed:** 2026-12-07
**Depth:** deep
**Files Reviewed:** 8
**Status:** issues_found (2 warnings, 3 info; no critical)

## Summary

I reviewed the fix diff `902b1758..afb79956` against 71-XLINE2-FIX.md, 71-FIX8-REVIEW.md WR-01 and ruling REV-678. The source is unchanged between `afb79956` and HEAD `2d86906b`. The diff adds `--envelope` to `codex_line.py` and matches each scored row's `members` against `score._member_ref` of the envelope's fresh `codex-adversarial` findings. It also passes the envelope on fd 3 in the score fence, updates the wording, adds the pass-2 tests, regenerates the fixtures and adds the PR-head STOP-paragraph lock.

**What holds:**
- **The FIX8 WR-01 case is fixed.** Suppose Codex reports nothing new on a later pass and only a carried Codex row remains, with or without a fresh `bugs` finding at the same line. On rows built by the real score.py, the line now says `0 findings (0 cross-confirmed)`.
- **Odd field values match on both sides.** `_member_ref` gives the same record for the envelope finding and the scored member when `line` is `"12"`, `12.0` or `true`, `title` is null or an int, `file` is an int, a `suggested_fix` synonym or an extra key is present, `current_code` is a list, or the window holds a bare `vibe-ignore`. Each case counts exactly 1. A string or NaN `agent_confidence` drops the finding in score.py, so it counts 0, which is correct.
- **Rows without members, non-dict members and non-str agents** are not counted and do not raise.
- **The fence.** I ran the exact call under `/bin/bash` 3.2 and `/bin/zsh` with envelopes of 1.9 KB, 329 KB and 2.2 MB (set in-shell, with non-ASCII, quotes, `$` and backticks in titles). Each printed one `CODEX_LINE=` line, `SCORE_EXIT=0`, and `$SCORED` was unchanged. `|| :` binds to the whole pipeline after the fd-3 redirection, so a refusal or a missing helper cannot change `$SCORE_EXIT`. The here-string's trailing newline is harmless to `json.loads`. There is no deadlock: the helper reads fd 3, which is a temp file, or on bash 5.1+ a pipe bash pre-fills only when the content fits, before it reads stdin. NUL cannot occur, because a shell variable cannot hold it.
- **The envelope is read only on `joined`.** `/review` returns before reading it, and skipped, failed and off never read it.
- **`import score`.** `$SCORE_PY` is always `$VC_ROOT/scripts/score.py` (01-bootstrap.md:25), so the projection comes from the same file that scored. score.py has no import-time side effects and imports only stdlib.
- **Other rules.** `python3 -E -s` is unchanged. The stdlib-only test passes.
- **The mutants.** Dropping the fresh-member check trips `helper_problems` (`joined-carried-codex-only`). The new STOP-sentence mutants (`continue` and removed) trip `prose_problems`. Making `--envelope` optional trips.
- **Stale wording.** None of the three stale phrases remains outside the tests that lock them.

**Targeted runs:**
- `pytest -q -p no:cacheprovider test_codex_line.py test_prhead.py`: 38 passed, 60 subtests.
- `.github/scripts/test_stdlib_only.py`, `test_helper_consumers.py` and `test_helper_invocation_safe.py`: 105 passed, 1493 subtests.
- I also ran scenario scripts on the real score.py and helper. They are listed under each finding.

The fix closes the over-count, but the new rule matches whole member records exactly, and that under-counts in two cases score.py produces:
- **WR-01.** On a later pass where Codex re-reports a carried occurrence with the same title at the same line, its fresh member is merged into the carried record or gets an `obligation` key, so the line says 0. The row itself still shows Codex cross-confirmation.
- **WR-02.** A Codex Needs-verification item is never counted, on any pass, because score.py always adds `obligation` to that row's member.

One fix closes both: match on the identity fields only, not the whole record.

## Warnings

### WR-01: On pass 2 or later, a Codex re-report of a carried finding is counted as 0 when its title and line are unchanged

**File:** `plugins/vibe-check/scripts/codex_line.py:117-131` (with `score.py:2880-2910`, the member dedup and obligation sidecar)
**Issue:** `fresh_codex` requires a member record that is byte-equal (`json.dumps(sort_keys=True)`) to `_member_ref` of a fresh envelope finding. Inside a group, score.py keeps one member per occurrence identity `(agent, stable_hash(file, canonical, title), line)` (`_finding_identity`), and it changes the record in two ways:
- **Dedup.** When a carried Codex record and this pass's re-report share that identity, only the higher-scoring one is kept as a member. The carried copy gets the `persisted` bonus, so it usually wins. The fresh record is then dropped from `members` (`continue` at `score.py:2884-2899`). If any member field differs (Codex rewording `problem` or `why_it_matters`, or a different `agent_confidence`), no member equals the fresh projection.
- **Sidecar.** When the carried Codex record was a row of its own, or the lead, on the earlier pass, the kept ref gets an `obligation` key (`score.py:2893-2898`, `2903-2907`). The member is then never byte-equal, even for an identical re-report.

Reproduced with the shipped score.py and helper. Pass 1 has `bugs` and `codex-adversarial` at `src/a.py:10/11`, in one row. Pass 2 carries that row, and `codex.status` is `joined`:

| Pass 1 lead | Pass 2 fresh findings | Line printed | Correct |
|---|---|---|---|
| bugs (conf 100 vs 80) | bugs + Codex re-report, `problem` reworded | `0 findings (0 cross-confirmed)` | `1 (1)` |
| Codex (conf 100 vs 80) | bugs + Codex, both identical to pass 1 | `0 findings (0 cross-confirmed)` | `1 (1)` |
| Codex | Codex alone, identical | `0 findings (0 cross-confirmed)` | `1 (0)` or `1 (1)`* |
| Codex row absorbed into a bugs-led row on pass 2 | pass 3: Codex identical re-report (± fresh bugs) | `0 findings (0 cross-confirmed)` | `1 (…)` |

\* With the bugs member carried, the row's attribution holds both lanes.

- **Effect on the user.** On a fix-and-re-review loop where Codex raises the same issue again under the same title, the report says Codex found nothing this pass. Meanwhile the row it re-raised carries the "Codex cross-confirmed" label and the +10, because `_corroborated_members` reads the kept Codex member. The line and the row disagree in the same report. This is the under-count mirror of FIX8 WR-01, which over-counted.
- **Why the live X3 pass 2 did not show it.** In X3 pass 2 (`~/.b3/live71-x3-evidence/`), Codex re-reported both findings under new titles ("Name lookup always raises NameError" vs "…executes an undefined query"). The identities differed, both members were kept, and the count was right. A Codex run that keeps its title hits this case.
- **What the tests cover.** `test_pass2_fresh_codex_counts` uses a new title ("codex again") at the carried line, so it is a different occurrence. No test re-reports the carried occurrence itself.

**Fix:** Match on the identity fields of the projection, not the whole record. Key both sides by `(agent, file, line, title)` from `_member_ref`, which is exactly what `_member_ref` coerces, so the odd-value cases above still match:
```python
def _key(rec):
    r = score._member_ref(rec)
    return (r["agent"], r["file"], r["line"], r["title"])
fresh = {_key(f) for f in doc["findings"] if f.get("agent") == CODEX}
...
isinstance(mem, dict) and mem.get("agent") == CODEX and _key(mem) in fresh
```
A carried Codex member then counts only when Codex reported that same occurrence this pass, which is the spec's meaning. I checked it on every row above, and each gives the correct column. It keeps `0 (0)` for both FIX8 WR-01 cases and leaves session X at `2 (2)`. Add pass-2 tests for a re-report under the same title (a reworded `problem`), with bugs leading and with Codex leading.

### WR-02: A Codex Needs-verification item is never counted, on any pass

**File:** `plugins/vibe-check/scripts/codex_line.py:126-131` (with `score.py:3002`)
**Issue:** score.py builds a Needs-verification row's only member as `dict(_member_ref(row), obligation=_NV_MEMBER_OBLIGATION)`. Because of that `obligation` key, the member is never byte-equal to `_member_ref` of the envelope finding. `codex_translate.py` emits `needs_verification` whenever Codex's body uses the `NEEDS VERIFICATION | Trigger … | Path … | Consequence …` grammar, which the Codex prompt supports by design. score.py admits such an item as a row with attribution `["codex-adversarial"]`.

- **Reproduced.** I ran pass 1 with a single admissible Codex NV item at `src/a.py:12`. The scored output has one row, band `needs-verification`, attribution `["codex-adversarial"]`, and the line reads `✓ Codex joined — 0 findings (0 cross-confirmed)`. Before this diff the attribution rule counted it, so it read `1 findings (0 cross-confirmed)`.
- **Effect on the user.** The report lists a Codex Needs-verification item while the Codex line says Codex found nothing. This is a silent behaviour change that the spec did not ask for: XLINE2-FIX defines N as rows holding "a record equal to a fresh Codex member", and this row does hold this pass's Codex finding.

**Fix:** The WR-01 identity key fixes this too, since it ignores `obligation`. Add a pass-1 helper test with a real score.py NV row from Codex that expects `1 findings (0 cross-confirmed)`. If the owner instead wants Needs-verification items left out of N, record that as a ruling and say so in 30-codex-collect.md step 5.

## Info

### IN-01: A joined envelope with `findings` absent or null, or with one non-object entry, prints no line, although score.py accepts it

**File:** `plugins/vibe-check/scripts/codex_line.py:94-104`, `:116`
**Issue:** `_json_object_with_findings` is now applied to the envelope too. It refuses `findings` absent or null, and any non-dict entry. score.py treats an absent or None `findings` as a legal empty review, and it moves non-dict entries to `filtered[]` as `malformed: non-dict finding` (`score.py:2166-2181`; both checked with `score.run`). On a joined pass where the model writes `"findings": null` (Codex and every lane returned nothing) or lets a stray value through, scoring succeeds. The helper then refuses, and the report shows the fixed "could not be generated" text instead of `0 findings (0 cross-confirmed)`. The behaviour is safe and spec-conformant ("without a `findings` list" → refused), but it is stricter than the scorer whose input it reads.
**Fix:** For the envelope only, treat a missing or None `findings` as `[]` and ignore non-dict entries, as score.py does. Keep the strict check on the scored stdin. Otherwise, accept the residual.

### IN-02: The refusal text reads "a the envelope findings row is not an object"

**File:** `plugins/vibe-check/scripts/codex_line.py:103`
**Issue:** `"a %s findings row is not an object" % what` with `what = "the envelope"` prints `codex_line.py: a the envelope findings row is not an object; no Codex line printed`. This was checked by calling the function. The text appears on stderr only.
**Fix:** Pass `what` as `"envelope"` / `"stdin"` and write `"%s is not JSON"` → `"the %s is not JSON"`, or use `"a findings row of %s is not an object"`.

### IN-03: The PR-head paragraph's second STOP ("STOP too: never continue as if the check had passed") is not locked

**File:** `plugins/vibe-check/scripts/test_prhead.py:557-567`, `plugins/vibe-check/phases/review/00-scope.md:76`
**Issue:** The new lock pins only the first STOP sentence, which covers a non-zero exit. In the same paragraph, the sentence for the case where the fence prints neither `PR_HEAD_CHECK=match` nor a 'Review halted' message is not checked. Replacing `STOP too: never continue` with `continue: never stop` leaves `prose_problems` empty (checked). That sentence covers the case where `|| exit 1` cannot help, because the fence did not run or printed nothing. FIX7 WR-01 asked for the first sentence, so this is within the ruling. I note it only because the second sentence guards the same harm.
**Fix:** Add `"If the fence prints neither `PR_HEAD_CHECK=match` nor a 'Review halted' message, STOP too"` as a second paragraph-scoped needle, and a matching mutant.

## Set aside (needs ruling)

None. WR-02's "should a Codex Needs-verification item count in N" is a product reading. The previous helper counted it, and the spec's definition ("this pass's Codex findings") includes it, so it is graded as a defect. The fix note gives the ruling route if the owner reads it differently.

---

_Reviewed: 2026-12-07T21:30:00Z_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: deep_

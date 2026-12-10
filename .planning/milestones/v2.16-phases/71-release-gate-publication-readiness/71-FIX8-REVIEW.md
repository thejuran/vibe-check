---
phase: 71-release-gate-publication-readiness
reviewed: 2026-12-07T17:34:18Z
depth: deep
scope: fix diff 1a3cf2bf..902b1758 (ruling X-LINE, 71-XLINE-FIX.md; RED 26c7da11, fix 902b1758), excluding .planning
files_reviewed: 11
files_reviewed_list:
  - .github/scripts/test_stdlib_only.py
  - README.md
  - plugins/vibe-check/commands/deep-review.md
  - plugins/vibe-check/phases/deep-review/30-codex-collect.md
  - plugins/vibe-check/phases/review/30-collect-score.md
  - plugins/vibe-check/phases/review/40-render.md
  - plugins/vibe-check/scripts/codex_line.py
  - plugins/vibe-check/scripts/fixtures/xline/scored-x.json
  - plugins/vibe-check/scripts/test_codex_line.py
  - plugins/vibe-check/scripts/test_helper_consumers.py
  - plugins/vibe-check/scripts/test_helper_invocation_safe.py
findings:
  critical: 0
  warning: 1
  info: 4
  total: 5
status: issues_found
---

# Phase 71: Code Review Report (fix round 8: ruling X-LINE, the generated Codex outcome line)

**Reviewed:** 2026-12-07
**Depth:** deep
**Files Reviewed:** 11
**Status:** issues_found (1 warning, 4 info; no critical)

## Summary

I reviewed the fix diff `1a3cf2bf..902b1758` against 71-XLINE-FIX.md and the X-LINE ruling. The diff adds `codex_line.py`, the guarded helper call in the score fence, the `{{CODEX_LINE}}` template lines, the prose changes and the lock updates.

**What holds:**
- **Helper outcomes.** Every outcome the spec names produces the right word and fixed text: joined, each skip slug, the four failure kinds, off, `--mode on` prominence, and an empty line on `/review` for every outcome.
- **Bad input.** The helper refuses invalid input with exit 2, empty stdout, one stderr line and no traceback. It never prints a joined, skipped or failed line it was not given.
- **Score fence.** The helper runs only when `SCORE_EXIT` is 0. Neither `SCORE_EXIT` nor `$SCORED` can change, and the fence ends 0 whether or not the helper runs, as it did before.
- **Large input.** Under bash and zsh, a 300 KB `$SCORED` piped to an outcome that never reads stdin gives no error and no status change (checked).
- **`/review`.** It prints `CODEX_LINE=` with nothing after it, and the render rule omits the line. The "could not be generated" fallback applies to `/deep-review` only.
- **Security.** The call uses `python3 -E -s`, and `$SCORED` goes in through a quoted `printf '%s'`. The only text that reaches the line is the counts and the fixed texts selected from allowlists. No Codex payload text, title or `agent_notes` can reach the line or a command line, and `--detail` is checked against a closed set. The helper imports only stdlib modules plus the sibling `codex_gate`.
- **`$CONFIG_CODEX`.** 06-config.md degrades it to `"auto"` and never to None, so `--mode` cannot be empty on a degrade arm.
- **Templates.** Only the two report templates carry `{{RANGE_LINE}}`, and both now carry `{{CODEX_LINE}}` directly under it.

**Targeted runs:**
- `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_codex_line.py`: 15 passed, 18 subtests.
- `test_helper_consumers.py`, `test_helper_invocation_safe.py`, `.github/scripts/test_stdlib_only.py` and `test_agent_prompts.py`: 288 passed, 1660 subtests.

**Locks I checked by hand:**
- Dropping `|| :`, removing the `if` guard, or moving the call above `SCORE_EXIT=$?` each trips `fence_problems`, because it pins the exact call line and the line order.
- Removing one `{{CODEX_LINE}}` trips `render_problems`.
- The three helper mutants trip `helper_problems`.
- `helper_problems` also catches these changes:
  - a `timeout` skip slug;
  - prominence applied to joined, or dropped from skipped, failed or off;
  - a `--detail` accepted on joined;
  - a findings row that is not an object, which would otherwise raise a traceback.

The main finding is WR-01. On a second or later pass, the joined counts include Codex attribution carried from an earlier pass. So the line can report Codex findings and cross-confirmations that Codex did not produce this pass. The other four findings are stale prose, the singular/plural wording, a missing consistency check and a test assertion that cannot fail.

## Warnings

### WR-01: On pass 2 or later, "Codex joined — N findings (M cross-confirmed)" counts Codex findings from earlier passes

**File:** `plugins/vibe-check/scripts/codex_line.py:82-100` (with the N definition rewritten at `plugins/vibe-check/phases/deep-review/30-codex-collect.md:72`)
**Issue:** `_counts` counts every scored row whose `attribution` holds `codex-adversarial`. score.py builds `attribution` from every member of the row's group, and that includes carried members from earlier passes. Kept-open rows copy their earlier-pass `attribution` verbatim (`_kept_open_rows`, `_OBLIGATION_ROW_KEYS`).

Take a pass-2 deep review where Codex joins but reports **nothing** this pass:
- A pass-1 row whose lead was a Codex finding is carried. Its group attribution still holds `codex-adversarial`.
- The line then says Codex found something, and if a Claude lane re-reports the row, that it was cross-confirmed.

Reproduced with the shipped score.py and helper. The envelope was `pass_number: 2` and `codex: {"status": "joined"}`, with one carryforward record whose `agent` is `codex-adversarial` and no Codex finding this pass:

| This pass's findings | Scored row | Generated line |
|---|---|---|
| none | `persisted`, attribution `["codex-adversarial"]` | `✓ Codex joined — 1 findings (0 cross-confirmed)` |
| one `bugs` finding on the same line | `persisted`, attribution `["codex-adversarial", "bugs"]` | `✓ Codex joined — 1 findings (1 cross-confirmed)` |

The correct line in both cases is `✓ Codex joined — 0 findings (0 cross-confirmed)`.

- **Effect on the user.** On any multi-pass `/deep-review` (the normal fix-and-re-review loop), the one Codex status line can say Codex found, and cross-confirmed, findings it did not report this pass. The line exists to answer "what did Codex do on this run", so this overstates Codex's contribution.
- **Where the definition came from.** The fix follows the spec's wording ("N = rows of `findings[]` whose `attribution` holds `codex-adversarial`"). Before this diff, the collect prose defined N as "Codex findings surviving Phase-3 filtering". The diff rewrote that to match the helper, so the change in meaning was not visible.
- **Consistency with score.py.** score.py's own `_corroborated_members` also treats a carried `codex-adversarial` member as Codex when this pass joined. The per-finding "Codex cross-confirmed" label is therefore consistent with the line. Both overstate this pass in the same way.
- **What the tests cover.** The tests use only pass-1-shaped rows, so none of them covers this case.

**Fix:** Count only rows that hold a member Codex produced on this pass. Two options:
1. Have score.py mark this pass's Codex members (e.g. a `codex_this_pass` count per row, computed from the working records that came from the envelope's `findings[]` rather than `carryforward`). The helper then counts N and M from that mark.
2. Keep the helper and pass it the count from the translated Codex object, which is a printed literal of step 3. For M, intersect that count with the rows' fresh members.

Either way, add a pass-2 row to `helper_problems` (carried Codex row plus zero Codex findings this pass, which must give `0 findings (0 cross-confirmed)`). If the owner prefers the spec wording as written, record that as a ruling and restore the earlier prose's distinction in 30-codex-collect.md, so the line is documented as "rows attributed to Codex, including earlier passes".

## Info

### IN-01: "1 findings" — the joined form never uses the singular

**File:** `plugins/vibe-check/scripts/codex_line.py:116`
**Issue:** With one Codex row, the line reads `✓ Codex joined — 1 findings (1 cross-confirmed)`. This is pinned by the `joined-others-ignored` and `joined-on-unchanged` cases in `test_codex_line.py:159-164`. The `{N} findings` form follows the spec literally. But the live record in `docs/efficacy/RESULTS-v2.9.md:64` shows the model-written line as `✓ Codex joined — 1 finding`, so the generated line now reads worse than the hand-written one did. This is a user-visible line in every one-finding report.
**Fix:** `"finding" if n == 1 else "findings"`. Update the two pinned cases and the four-form definition in 30-codex-collect.md step 5, or record a ruling that the fixed plural is accepted.

### IN-02: Stale prose still says the spine prints the off line and that the shared Phase 3 does not special-case Codex

**File:** `plugins/vibe-check/phases/deep-review/30-codex-collect.md:3`, `:6`; `plugins/vibe-check/phases/review/30-collect-score.md:168`
**Issue:** These sentences contradict the new design:
- Line 3 still says "Under `off` the spine prints the off outcome line itself". Spec item 3 and the new spine text both say the score fence's `--outcome off` produces that line.
- Line 6 still says the file "does **NOT** edit" the shared 30-collect-score.md and that "nothing else special-cases Codex".
- The Codex note at 30-collect-score.md:168 still says the envelope `codex` block is "the one Codex-specific input".

The score fence now carries Codex-specific substitutions and a Codex helper. Under `off`, 30-codex-collect.md is not read, so line 3 cannot directly cause a hand-printed off line today. But the instruction files now disagree about who prints the off line, which is the same kind of drift that caused the X failure. `collect_problems` only checks that the spine no longer has the old sentence, so it does not catch line 3.
**Fix:** Change line 3 to "…the score fence's `codex_line.py --outcome off` produces the off line, and this file is not read." Add one sentence at line 6 and at the 30-collect-score.md Codex note that names the X-LINE helper call as the second Codex-aware step. Extend `collect_problems` to reject "spine prints the off outcome line".

### IN-03: `--outcome` is still chosen by the model and is not checked against the envelope's `codex.status` in the same call

**File:** `plugins/vibe-check/phases/review/30-collect-score.md:153-156`; `plugins/vibe-check/scripts/codex_line.py:103-131`
**Issue:** The helper makes the formatting and the counts deterministic, as the ruling asks. But the outcome word still comes from the model substituting `<codex-outcome>`.
- **Example.** Suppose the model substitutes `joined` after `__CODEX_UNTRANSLATABLE__` (an untranslatable pass is saved as `skipped`). The helper then prints a confident `✓ Codex joined — 0 findings (0 cross-confirmed)` after a failure.
- **A cheap check is available.** The same fence already holds `$FINDINGS_ENVELOPE_JSON`, whose `codex.status` (`joined` / `skipped` / `off`) the model set from the same literals. Comparing the two would turn a mismatch into the safe "could not be generated" text:
  - `joined` must go with status `joined`;
  - `skipped` and `failed` must go with status `skipped`;
  - `off` must go with status `off`.
- **Severity.** There is no evidence this happens; in X the problem was a missing line, not a wrong one. It is a gap in how far the fix guarantees the "never claims success after a failure" property, not an observed defect.

**Fix (optional):** Pass `--envelope-status "$(printf '%s' "$FINDINGS_ENVELOPE_JSON" | …)"`. A simpler route is to pipe both JSON documents, or to give the helper the envelope on a second argument. Refuse when outcome and status disagree. Otherwise, record the accepted residual.

### IN-04: The fence tests' `rc == 0` assertions cannot fail, because the appended tail masks the fence's exit status

**File:** `plugins/vibe-check/scripts/test_codex_line.py:257-258`, `:345`, `:355`
**Issue:**
- **Why the assertion cannot fail.** `run_fence` appends `TAIL` (two `printf` lines) after the fence, so the script's exit status is always that of the last `printf`, which is 0. In `test_missing_helper_keeps_the_scorer_result` and `test_invalid_input_prints_no_line`, `assertEqual(rc, 0, err)` therefore passes even with `|| :` dropped.
- **Why the lock still holds.** I confirmed by reading that the `|| :` property is held by `fence_problems`, which pins the exact call line, and by `test_dropped_or_operand_makes_a_failure_visible`. So the property is locked, but these two rc assertions do not lock it, despite what the docstring says ("the fence still exits 0").
- **Same pattern elsewhere.** `D06Safety.test_missing_codex_line_keeps_the_scorer_result` in `test_helper_consumers.py:1261` delegates to the same test, so it inherits the gap.

**Fix:** Capture the fence's own status before the tail: append `__rc=$?` as the first tail line and print it, then assert on the printed value. Alternatively, drop the rc assertion and say in the docstring that `fence_problems` owns the `|| :` lock.

## Set aside (needs ruling)

None. WR-01's counting rule is what the spec says; the finding asks the owner either to change it or to rule that the spec's wording is correct.

---

_Reviewed: 2026-12-07T17:34:18Z_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: deep_

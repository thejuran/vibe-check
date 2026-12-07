# 71 X-LINE count fix — the joined counts cover only this pass's Codex findings (ruling REV-678 item 1)

Owner ruling REV-678 (71-LIVE-PLAN.md, 2026-12-07), item 1, verbatim: "Fix now (Recommended)". Option text shown: "A small helper change, test-first. It makes a new candidate: offline gates, CI and a plugin-install recheck, plus one paid deep review with Codex covering pass 1 and pass 2. Delays the release by that run."

Items 4 of the same ruling ("Ride along if fixing") add the STOP-sentence lock (71-FIX7-REVIEW.md WR-01) and the stale wording lines (FIX8 IN-02, FIX7 IN-02, FIX6 IN-03) to this candidate.

## The defect (71-FIX8-REVIEW.md WR-01, reproduced with the shipped score.py and helper)

`codex_line.py` counts every scored row whose `attribution` holds `codex-adversarial`. score.py builds `attribution` from every member of a row's group, carried members from earlier passes included, and kept-open rows copy their earlier `attribution`. On pass 2+ a row whose Codex member was carried, with no Codex finding this pass, is counted: `✓ Codex joined — 1 findings (0 cross-confirmed)` (no fresh findings) or `… 1 findings (1 cross-confirmed)` (a `bugs` finding re-reported at the same line), where the truth is `0 findings (0 cross-confirmed)`. The 71-10 diff had also rewritten the collect prose's N ("Codex findings surviving Phase-3 filtering") to match the helper.

## The fix

1. **`codex_line.py`** gains `--envelope <path>`, read only on `joined` (required there). The envelope is the JSON object the scorer received (`$FINDINGS_ENVELOPE_JSON`); its `findings[]` are this pass's agent findings (carried records arrive in `carryforward`, never in `findings[]`).
   - Fresh Codex members = the member records (score.py's own `_member_ref` projection, imported from the sibling `score` module, so the projection is the scorer's) of the envelope `findings[]` entries whose `agent` is `codex-adversarial`.
   - N = scored rows whose `members` list holds a record equal to a fresh Codex member; M = those rows whose `attribution` also holds another lane. A row with no `members` list is not counted (score.py always emits one for a survivor).
   - Refused (exit 2, no line): `--envelope` missing on joined, unreadable, not JSON, not an object, or without a `findings` list.
2. **Score fence** (`30-collect-score.md` step 4): the helper call adds `--envelope /dev/fd/3 3<<<"$FINDINGS_ENVELOPE_JSON"` (here-string: content verbatim in bash and zsh). Prose: N and M are this pass's Codex findings; carried rows do not count.
3. **`30-codex-collect.md` step 5:** N/M definition restored to this pass's surviving Codex findings. Stale lines: line 3 (the spine prints the off line itself — it no longer does, the helper does) and the "does NOT edit that file / nothing else special-cases Codex" sentence (the score fence now runs `codex_line.py`); same for the Codex note at the end of `30-collect-score.md` step 5.
4. **Ride-alongs:** `test_prhead.py` lock that the PR-head paragraph itself says STOP (a mutant `STOP` → `continue` in that paragraph must trip); `00-scope.md` `PR_TARGET` "used only by Phase 0.5's owner check and Phase 4.5's owner record" adds the PR-head check; `30-collect-score.md` step 0 "the collect-time HEAD read below" → "above".

## Tests (RED first)

`test_codex_line.py`: `helper_problems` passes an envelope; pass-2 rows from score.py itself (carried Codex row and no fresh Codex finding → `0 findings (0 cross-confirmed)`; plus a fresh `bugs` finding at the same line → `0 (0)`; a fresh Codex finding at a carried row → counted); refusals for a missing/invalid envelope on joined; session X evidence from the real X2 pass-1 rows (`~/.b3/live71-a-1796255807` saved state, members included) with their pass-1 envelope → `2 findings (2 cross-confirmed)`; fence tests under bash and zsh with a real envelope; mutant: fresh-member check dropped trips. Prose locks updated for the new call.

## New candidate

Offline gates G1–G7, CI on 3.11 + 3.14, S0 recheck, and the one authorized paid deep review with Codex on the new candidate (pass 1 and pass 2). L70-2 deep-review-outcome-line and its rendering row stay held until they pass on the new candidate.

---
phase: 67-trusted-incremental-scope
verified: 2026-11-20T22:33:27Z
verified_commit: 5b875d22b28acc34c1f842062ada75073e6b17ff
status: human_needed
score: 12/12 must-haves verified offline (live behaviour not run)
has_blocking_gaps: false
overrides_applied: 0
evidence_classes:
  offline: verified (targeted tests + independent hand reproduction on 5b875d22)
  live: pending (not run; needs an owner-approved bounded proposal; Phase 71 owns it)
human_verification:
  - test: "In a real Claude Code session, run `/vibe-check:review` (default mode) on a branch whose saved state has no matching private copy (first review after upgrade, or a state file whose last head_sha was set to current HEAD)."
    expected: "Before any reviewer starts, one question appears showing the saved commit and the commit/file counts it would skip, with the options: review from the branch point, use the saved commit anyway, stop. Choosing the wider start produces a report that covers the committed change."
    why_human: "The prompt, the option list and the 'no reviewer before the answer' ordering are instructions the model follows from 05-state.md. Offline tests run the fences and lock the wording; they cannot show a live session actually asks. Paid run, not approved yet."
  - test: "Same state, with `TURINGMIND_NONINTERACTIVE=1`."
    expected: "The run prints the saved commit, the wider start and skip counts, then the non-interactive stop text. No question, no reviewer, no state write."
    why_human: "Model-followed stop rule; only a live run shows it holds."
  - test: "A normal second pass on the same machine after a completed first pass (and a fix-loop Rerun after a committed fix)."
    expected: "No question. The report carries `Reviewed: <base7>..<head7> + uncommitted changes (pass N, since your last review)` directly under the Summary line, and only the new changes are reviewed."
    why_human: "Placement of the `Reviewed:` line in the rendered report and the record step after persist are model-performed; offline evidence covers the helper output and the fence, not the live rendering."
---

# Phase 67: Trusted incremental scope — Verification Report

**Phase goal:** Repository-controlled state cannot silently narrow the base of an incremental review, and the user sees the effective review range.
**Verified:** 2026-11-20T22:33:27Z on `5b875d22` (branch `feat/v2.16-phase-67`; phase base `a2f86b71`; 2.15.0 = `d5acc19`)
**Status:** human_needed
**Re-verification:** No — initial verification

## Verdict in plain terms

- **The repair works offline.** A planted or committed saved commit (current HEAD included) no longer narrows a default or GSD review. I reproduced this by hand in a throwaway repository, separately from the phase's own tests.
- **The code-review fixes hold.** CR-01 and WR-01 are closed in the helper itself, not only in the instructions.
- **No blocking gap.** None of the open review items (WR-02, IN-01, IN-02, IN-04, SA-01, SA-02) defeats the phase goal or a success criterion.
- **Live evidence is pending.** The prompt, the scripted-run stop and the report line are carried out by the model in a real session. That check was not run, so the status is `human_needed`, not `passed`.

## Evidence classes (recorded separately, per the milestone finish line)

| Class | Status | What it rests on |
|---|---|---|
| Offline | Verified on `5b875d22` | Targeted run: `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_scope_trust.py plugins/vibe-check/scripts/test_scope_trust_prose.py .github/scripts/test_stdlib_only.py` gave 198 passed, 1 skipped, 172 subtests passed. Plus the hand reproduction below. |
| Live | **Pending — not run** | Needs an owner-approved bounded proposal; Phase 71 release gate. |
| Full offline suite on `5b875d22` | **Not confirmed by this verification** | The orchestrator's run was still in progress when this report was written. The last recorded full-suite and replay results (67-REPLAY.md) are for `16fc0472`, four commits before HEAD. |

The one skip is `NonUtf8::test_non_utf8_folder_record_then_trusted` ("this filesystem refuses a non-UTF-8 folder name"), a macOS filesystem limit. 67-REPLAY.md records a container run at `16fc0472` with no skips; I did not re-run that.

## Independent hand reproduction (throwaway repo, removed afterwards)

Old side: `carry_state.py` taken byte-for-byte from `d5acc19` with `git show`. New side: `scripts/scope_trust.py` at HEAD.

| # | Scenario | Observed |
|---|---|---|
| 1 | Default pass at commit A, then `record --mode default --expect A` | `SCOPE_RECORD=written` |
| 2 | Commit a source change (B), then `check` | `LAST_REVIEWED_SHA=A`, `SCOPE_BASIS=trusted`, exit 0. Diff from A contains the new line. |
| 3 | Saved `head_sha` replaced with current HEAD (B) | 2.15.0 helper prints B, exit 0; the diff from B does **not** contain the committed line (the 999.27 failure). `git merge-base --is-ancestor B HEAD` exits 0. Candidate `check`: `SAVED_SHA=B`, `SCOPE_STATUS=mismatch`, exit 3, no `LAST_REVIEWED_SHA=` line. |
| 4 | Same state, private copy deleted (fresh-clone shape) | `SCOPE_STATUS=no-record`, exit 3 |
| 5 | `wider`, then `confirm --choice wider` | Branch point reported with `SKIP_COMMITS=2`, `SKIP_FILES=2`; binds the branch point, `SCOPE_BASIS=widened`; the diff from it contains the committed line. A following `check` is still unconfirmed (nothing written). |
| 6 | `head_sha` = `$(touch /tmp/...)` | Both sides: `refused: last pass head_sha is not a commit sha`, exit 2, nothing on stdout, no file created |
| 7 | `record` with `--mode range`, `pr`, `all`, empty; and `--expect` of an older commit | `SCOPE_RECORD=not-written` every time, no store directory created. A following default `check` is `no-record`. |
| 8 | Report lines | `Reviewed: 5ef29f3..5ac71de + uncommitted changes (pass 2, since your last review)`; stop form `No new changes since pass 1 (compared 5ef29f3..5ac71de + uncommitted changes).`; pass 1 `Reviewed: uncommitted changes on 5ac71de (pass 1)` |
| 9 | Range `main...feat` after main moved on | Prints `Reviewed: 5db9a73..5ac71de (pass 1, the range you gave)` while the real merge-base is `9ae1ba6` (WR-02 confirmed, see below) |

## Goal Achievement

### Observable truths

Roadmap success criteria first (the contract), then the plan truths that add detail.

| # | Truth | Status | Evidence |
|---|---|---|---|
| 1 | **SC-1.** The 999.27 reproduction fails on literal 2.15.0; after the repair that state cannot hide the committed change (covered, or the user is asked) | VERIFIED (offline) | `Repro999_27::test_repro_999_27_old_head` / `_old_committed_state` run the `d5acc19` fence and helper (`test_materializer_is_literal_d5acc19` checks blob identity). Candidate side: `Repro999_27::*candidate*` and six `Repro999_27Fences` tests through the real 05-state.md fences, in default, GSD and GSD-without-phase-start. Hand rows 3-5. |
| 2 | **SC-2.** A fixture shows HEAD passing `merge-base --is-ancestor`; the Phase 60 CR-01 refusal still passes | VERIFIED | `test_ancestor_check_accepts_the_crafted_value`; `test_mutant_3_ancestor_compare_binds_candidate`; `WiderLocks::test_wider_ancestor_use_is_display_only`. `scope_trust.check` decides by string equality only (lines 270-280). `Cr01Control` (three tests) compares against `d5acc19` output; `carry_state.py` is unchanged since the phase base. Hand rows 3 and 6. |
| 3 | **SC-3.** A legitimate pass >= 2 resume reviews only the new changes, and the effective range is stated | VERIFIED (offline) | `LegitResumeChain::test_legit_resume_is_trusted_and_narrow`, `test_rerun_silent_after_committed_fix`; `RenderRangeLine` locks and fence tests; 40-render.md range-line fence and `{{RANGE_LINE}}` in both report shapes. Hand rows 1, 2, 8. Live rendering pending. |
| 4 | Trust is a match with a private copy under the git directory; absent, unreadable or different copy is unconfirmed; no trust-once path | VERIFIED | `scope_trust.py` `record_path` / `read_record` / `check`; `NoRecord` class (absent store, empty store, bad files, version 2, fresh clone); `Worktrees`. |
| 5 | Unconfirmed start in default/GSD stops before any reviewer and asks, with facts and three options; anything else is Stop | VERIFIED (prose + locks); live UNCERTAIN (`unverifiable_runtime`) | 05-state.md lines 80-108; `StateProseLocks` prompt/options/not-answered tests with mutants. |
| 6 | Scripted runs stop: no question, no reviewer, never auto-widen, never the saved commit (D-11) | VERIFIED (prose + lock); live UNCERTAIN (`unverifiable_runtime`) | 05-state.md line 89; `test_noninteractive_stop_holds` / `_mutant`. |
| 7 | PR and range reviews are never narrowed by saved state and get no prompt (D-12) | VERIFIED | 05-state.md line 141; 30-collect-score.md range/PR rows use the fixed diff; `test_pr_range_not_narrowed_holds` / `_mutant`. |
| 8 | No wider start (on main, no main ref) never falls back to HEAD or the saved commit; "widened" only when truly wider (D-13) | VERIFIED | `wider_start` / `_branch_point`; `WiderStart`, `ConfirmWider`, `WiderMutants` 8-10; `test_no_wider_default_on_main`. |
| 9 | Close out (`--finalize`) gains no prompt and is unchanged | VERIFIED | 05-state.md bind fence `FINALIZE_MODE=1` arm; `test_finalize_no_prompt_*`; `TestOnlyIntendedDifferences67`. |
| 10 | **CR-01 fix.** A PR, range or `--all` pass never writes the private copy, so the next default pass is not trusted | VERIFIED | `record()` returns before any read when `mode not in RECORD_MODES`; 45-persist.md lines 69-75; `PersistRecordRoutes` (range, PR, all, GSD, mutant); `test_mutant_r1`. Hand row 7. |
| 11 | **WR-01 fix.** `record` writes only when the state's last head_sha equals this pass's commit and is still HEAD | VERIFIED | `record()` lines 300-311; `test_record_refuses_expect_other_than_saved`, `_when_head_moved_on`, `_when_this_pass_did_not_write_the_state`; `test_state_write_that_did_not_land_is_not_recorded`; `test_mutant_r2`, `_r3`. Hand row 7. |
| 12 | Scorer and state shape untouched; one named write outside `.turingmind/` | VERIFIED | `git diff a2f86b71..HEAD` is empty for `score.py`, `carry_state.py`, `finalize_inputs.py`, `worktree_snap.py`, `closeout_fresh.py`, `state_shape.py`, `fixtures/future-schema.json`. 00-contract.md and both spines name the record; `WritesOnlyTheStore`, `HelperLocks`, `WriteContract`. |

**Score:** 12/12 verified offline. Truths 3, 5 and 6 also have a live component that is not yet evidenced.

### Required artifacts

| Artifact | Expected | Status | Details |
|---|---|---|---|
| `plugins/vibe-check/scripts/scope_trust.py` | check, record, confirm, wider, range-line | VERIFIED | 655 lines, read in full. Argv-list git calls with timeout, one write site, stdlib only. Called from 05-state.md, 40-render.md, 45-persist.md. |
| `plugins/vibe-check/phases/review/05-state.md` | bind through `check`; wider, prompt, confirm; default/GSD-only steps 3-5; stop-line fence | VERIFIED | Lines 60-108, 141-150. |
| `plugins/vibe-check/phases/review/45-persist.md` | route-gated record fence with `--mode` and `--expect`; `diff_range` row | VERIFIED | Lines 36, 69-75. |
| `plugins/vibe-check/phases/review/40-render.md`, `templates/output-format.md` | range-line fence; token under Summary and in the zero-findings block | VERIFIED | Blank line before the token in both template blocks (IN-03 fix), locked by `test_render_lock_mutant_template_blank_line_dropped`. |
| `plugins/vibe-check/phases/review/30-collect-score.md` | pass >= 2 base is only the printed literal | VERIFIED | Row names `scope_trust.py check` or `confirm`. |
| `phases/shared/00-contract.md`, `commands/review.md`, `commands/deep-review.md`, `README.md` | named write exception; plain-language resume note | VERIFIED | Present in the phase diff. |
| `scripts/test_scope_trust.py` (2,129 lines), `scripts/test_scope_trust_prose.py` (1,405 lines) | reproduction, controls, mutants, prose locks | VERIFIED | Collected and passing. |
| `67-REPLAY.md`, `67-VALIDATION.md` | gate records, offline and live separated | PRESENT, STALE COMMIT | Both evidence classes are separated and live is marked pending. Results are for `16fc0472`, not HEAD (see Warnings). |

### Key links

| From | To | Via | Status |
|---|---|---|---|
| 05-state.md step-2 fence | `scope_trust.py check` | exit 0 and 3 continue; anything else halts with the Phase 60 sentence | WIRED |
| `scope_trust.check` | `carry_state.last_head_sha` | called before any git call or record read | WIRED |
| 05-state.md confirm fence | 30-collect-score.md pass >= 2 row | printed `LAST_REVIEWED_SHA=` literal | WIRED |
| 45-persist.md | `scope_trust.py record --mode --expect` | own Bash call after the state write, default/GSD only | WIRED |
| 40-render.md | `scope_trust.py range-line` | `RANGE_LINE=` rendered; `DIFF_RANGE=` carried to persist | WIRED |
| 05-state.md step 4 | `range-line --form stop` | `STOP_LINE=` | WIRED (no fallback wording; IN-02) |
| `test_worktree_snap._Chain.persist` | 45-persist.md record fence | fence extracted from the real file | WIRED |

### Data-flow trace

| Value | Source | Real data | Status |
|---|---|---|---|
| Bound base (`LAST_REVIEWED_SHA=`) | state file's last head_sha, only when equal to the private copy; or the helper's own recomputed wider start | Yes | FLOWING |
| Private copy | `record` after persist (default/GSD, expect = HEAD) or `confirm --choice saved` | Yes | FLOWING |
| `Reviewed:` line | `range_line` from `git rev-parse HEAD` and the bound base | Yes | FLOWING (two-dot and resume shapes); inexact for diverged `a...b` (WR-02) |

### Behavioral spot-checks

| Behavior | Command | Result | Status |
|---|---|---|---|
| Targeted tests pass on HEAD | the targeted pytest command above | 198 passed, 1 skipped, 172 subtests | PASS |
| Planted HEAD no longer binds | hand row 3 | exit 3, no `LAST_REVIEWED_SHA=` | PASS |
| Legit resume trusted and narrow | hand rows 1-2 | trusted, diff holds only the new change | PASS |
| Record refuses PR/range/all and stale expect | hand row 7 | not written | PASS |
| Injection payload refused as on 2.15.0 | hand row 6 | same line, exit 2 | PASS |

### Probe execution

No `scripts/*/tests/probe-*.sh` probes are declared for this phase. Step 7c: not applicable.

### Requirements coverage

| Requirement | Plans | Description | Status | Evidence |
|---|---|---|---|---|
| SCOPE-01 | 67-01, -02, -03, -04, -05, -07 | Repository state cannot silently choose a narrower base; ancestor check alone insufficient; injection refusal preserved | SATISFIED (offline) | Truths 1, 2, 4, 7, 8, 10, 11 |
| SCOPE-02 | 67-02, -03, -04, -05, -06, -07 | User sees the effective range for an incremental review; legitimate resume reviews only new changes | SATISFIED (offline); live rendering pending | Truths 3, 5, 6 |

Both IDs assigned to Phase 67 in REQUIREMENTS.md appear in plan frontmatter. No orphaned requirement. REQUIREMENTS.md still lists both as unchecked / "Pending"; that bookkeeping is the orchestrator's to update.

### Open code-review items — classification

| Item | Confirmed? | Blocks goal or an SC? | Why |
|---|---|---|---|
| WR-02: `a...b` range line names `a` as the start, not the merge-base | Yes (hand row 9) | No — WARNING | Affects only an explicit three-dot range whose ends have diverged. The user typed the range, the line is labelled "the range you gave", and nothing is hidden or narrowed. SCOPE-02 and SC-3 concern the incremental resume, which is exact. It does make the "every report states the effective range" sentence inexact for this one shape. Not one of the four add-work classes; backlog candidate. |
| IN-01: halt sentence blames `head_sha` for every refusal | Yes (05-state.md line 69) | No — INFO | The helper's own reason line prints just above. The sentence is deliberately byte-identical to 2.15.0. |
| IN-02: stop-line fence has no failure wording | Yes (05-state.md lines 146-150) | No — INFO | The run stops either way; only the message wording is left to the model if the helper fails. |
| IN-04: step-4 stop lock weakened | Yes (`test_scope_args.py` lines 334-342) | No — INFO | The stop wording is locked elsewhere (`test_range_line_stop_holds`, helper exact-string tests). |
| SA-01: range text inside double quotes in a shell call | Yes (40-render.md `--range "<range>"`) | No — WARNING, needs owner ruling | Same unvalidated text already reaches Bash at Phase 0 on 2.15.0 (`00-scope.md` lines 70, 74), so no new exposure. But this phase adds one more site that conflicts with the standing "no user input to a shell without an allowlist" rule. |
| SA-02: other carried fields in a committed state file (decisions, acknowledgments, fix verdicts) are still taken as given | Yes (by reading) | No — out of scope, needs owner ruling | SCOPE-01 is about which commits are reviewed. Already noted on the 999.27 roadmap entry as not reproduced and not scheduled. |

### Anti-patterns

| File | Pattern | Severity | Impact |
|---|---|---|---|
| Phase-modified files under `plugins/`, `.github/`, `README.md` | TBD / FIXME / XXX / TODO / HACK | none found | — |
| `scripts/scope_trust.py` `_range_ends` | three-dot range reported with the typed start | Warning | WR-02 above |
| `phases/review/40-render.md` | user range text substituted inside double quotes | Warning | SA-01 above |

### Warnings (records, not code)

- **Evidence is recorded for an older commit.** 67-REPLAY.md and the 999.27 roadmap note name candidate `16fc0472`. HEAD is `5b875d22`, after four review-fix commits that changed `scope_trust.py`, `45-persist.md`, `output-format.md` and the two test files. The scorer files did not change, so the replay result (170 runs, 0 differing) should be unaffected, but the full-suite count on record is not for HEAD. The orchestrator's post-fix suite result should be added to the record, and Phase 71 must re-run on the exact release candidate.
- **67-REPLAY.md's intended-difference list predates the review fixes.** It does not mention that `record` now needs `--mode` and `--expect`. These are additions since 2.15.0 inside a helper that is itself new, so no 2.15.0 behaviour changed, but the record is incomplete.
- **67-VALIDATION.md says `status: complete`** while its manual-only live check is not run. The file does mark that check as not run; the frontmatter word alone could be misread.

### Human verification required

#### 1. Unconfirmed starting point asks before any reviewer

**Test:** Real Claude Code session, default mode, saved state with no matching private copy (first review after upgrade, or last `head_sha` set to current HEAD) while a committed change exists.
**Expected:** One question before any reviewer starts, showing the saved commit and what it would skip, with the three options. The wider start yields a report that covers the committed change.
**Why human:** The model follows 05-state.md to ask; offline tests cannot show a live session does. Paid; needs an approved proposal.

#### 2. Scripted run stops

**Test:** Same state with `TURINGMIND_NONINTERACTIVE=1`.
**Expected:** Facts and the stop text; no question, no reviewer, no state write.
**Why human:** Model-followed rule.

#### 3. Normal resume is silent and shows the range

**Test:** Second pass on the same machine after a completed first pass; also a fix-loop Rerun after a committed fix.
**Expected:** No question; `Reviewed: <base7>..<head7> + uncommitted changes (pass N, since your last review)` directly under the Summary line; only new changes reviewed.
**Why human:** Report rendering and the post-persist record step are model-performed.

### Gaps summary

No gaps. Every roadmap success criterion and both requirements are met on offline evidence at `5b875d22`, and the CR-01 / WR-01 fixes are enforced in the helper and proven by tests whose mutants fail.

What remains is not a code gap:

1. Live evidence is pending (three checks above; Phase 71).
2. The post-fix full-suite result for `5b875d22` was not available to this verification.
3. Two items need an owner ruling rather than a fix decision from the verifier: SA-01 (allowlist for range text) and SA-02 (other carried state fields). WR-02 and IN-01/02/04 are backlog candidates.

---

_Verified: 2026-11-20T22:33:27Z_
_Verifier: Claude (bm-verifier)_

---
phase: 70-submission-packaging-and-truthful-claims
verified: 2026-12-01T11:52:28Z
status: passed
score: 5/5 roadmap success criteria verified (SC-5 minor gap closed by record update 2026-12-01; see "Gap closure" at end)
has_blocking_gaps: false
overrides_applied: 0
verified_commit: 6413f3a9adaf11ae33aacc069c78e61e9cff2226
verified_plugin_tree: 14ebdd7adabbaf8128187a9654292f980850d1f5
gaps:
  - truth: "A record for the exact candidate lists installation and portal checks as performed or still pending, and the affected offline compatibility checks pass (SC-5, PKG-05)"
    status: partial
    severity: minor
    reason: "The record is complete and honest, and every offline check passes on the branch head (re-run by the verifier). But 70-CANDIDATE-CHECKS.md and 70-REPLAY.md name candidate commit 6c62ced5 and plugin tree 0177b934. Commit 6413f3a9 (review WR-01) came after the record and changed README.md and two test files under plugins/vibe-check/scripts, so the branch head is commit 6413f3a9 with plugin tree 14ebdd7a. The record no longer identifies the exact candidate. This is a record refresh, not a product defect."
    artifacts:
      - path: ".planning/phases/70-submission-packaging-and-truthful-claims/70-CANDIDATE-CHECKS.md"
        issue: "Header candidate commit, plugin tree id and CI run (46581958134 on 0352eb53) predate 6413f3a9; rows 1, 5 and 11 were run on the older tree"
      - path: ".planning/phases/70-submission-packaging-and-truthful-claims/70-REPLAY.md"
        issue: "Same stale candidate ids and CI run; intended-difference row 1 and CONTEXT D-13 still describe the old symptom as the collect fence printing __CODEX_UNTRANSLATABLE__, which review WR-01 showed is not what a user saw (the kickoff gate program failed first, so Codex was skipped before launch)"
    missing:
      - "Update both records to candidate 6413f3a9adaf11ae33aacc069c78e61e9cff2226, plugin tree 14ebdd7adabbaf8128187a9654292f980850d1f5"
      - "Replace the CI reference with run 46635865496 (success on 6413f3a9, Python 3.11 and 3.14, each 5561 passed / 2 skipped / 5 deselected, skip guard matched)"
      - "Re-state rows 1, 5 and 11 for the new tree (verifier results below can be copied: validator exit 0 with the same one icon warning; no tracked file over 262,144 bytes; replay 170 compared / 0 differing; stdlib gate 37 files, none)"
      - "Correct intended-difference row 1 wording to match the README (below 3.14 the Codex pass was skipped before launch)"
human_verification:
  - test: "Owner ruling on review item SA-01: every failed Codex line ends `(code: timeout)`, including crash and unreadable-output cases"
    expected: "Accept as is (follows D-09: no new reason code), or drop the `(code: ...)` suffix from the printed line"
    why_human: "Product wording decision; the current text follows the owner's D-09 rule but can read as self-contradictory to a user"
  - test: "Owner ruling on review item SA-02: hook script path if Claude Code ever leaves `${CLAUDE_PLUGIN_ROOT}` unexpanded"
    expected: "Accept (rely on Claude Code expanding it), or add an absolute-path check to the hook program"
    why_human: "Depends on Claude Code runtime behavior that offline tests cannot see; unchanged from Phase 69"
  - test: "Confirm the plugin README's one-step install line (`/plugin install vibe-check --marketplace thejuran/marketplace`, 'Claude Code 2.1.275 or later') on a real install"
    expected: "The command installs the plugin on Claude Code 2.1.275+"
    why_human: "The only source is the local validator's advice text; a real marketplace install is a Phase 71 pending check"
---

# Phase 70: Submission packaging and truthful claims — Verification Report

**Phase Goal:** The submitted `plugins/vibe-check` folder meets the portal's documented README and license requirements, and every public setup, model-label, efficacy and cost statement is truthful for the candidate.
**Verified:** 2026-12-01T11:52:28Z
**Verified at:** branch `feat/v2.16-phase-70`, commit `6413f3a9`, plugin tree `14ebdd7a` (pushed; local equals `origin`)
**Status:** gaps_found (one minor, non-blocking gap: the candidate record names an older commit)
**Re-verification:** No — initial verification

## Goal Achievement

The product side of the goal is met. Every claim was checked against the files, not against the SUMMARYs, and the locks used as evidence were mutation-tested in a scratch clone (38 mutations, results below). The one gap is in the planning record, not in the shipped folder.

### Observable Truths (roadmap success criteria)

| # | Truth | Status | Evidence |
|---|---|---|---|
| 1 | Standalone plugin README, at least 40 prose words, valid links, `license: MIT`; link check and word count recorded | VERIFIED | `plugins/vibe-check/README.md` (58 lines) covers purpose, install, both commands, required and optional setup, what it runs/sends/fetches, the Phase 69 safety note, MIT. Verifier's own count: 583 prose words with code excluded (record says 585). Three links, all absolute https; the linked results file exists on `main` and the repository is public with issues on. `plugin.json` has `"license": "MIT"`. `claude plugin validate --profile directory` on a clean export of `6413f3a9`: exit 0, "Validation passed", one icon warning. Record rows 2-4 hold the count and the dated link check. |
| 2 | Docs state Python prerequisites, supported versions (incl. TOML fallback below 3.11) and optional Codex setup (Node, sign-in, watchdog) | VERIFIED | Identical setup section in both READMEs (parity lock trips on a one-word drift). Names Python 3.11 and 3.14 as tested, which is exactly the CI matrix. The below-3.11 sentence was tested on real interpreters: on Python 3.10.21 and 3.9.6 `config.py` ignores a `.vibe-check.toml`, returns defaults and emits one warning; on 3.11.14 it reads the file. Codex setup names the plugin, CLI sign-in, Node.js 18.18+, `timeout`/`gtimeout`. |
| 3 | Codex lane labelled "Codex (configured default)"; joined, skipped and failed reported accurately (fixtures) | VERIFIED (offline) | No current runtime, contract or README text names a fixed Codex model (only historical efficacy records and test mutants do). No `--model` in the launch or `codex_gate.py`. `30-codex-collect.md` sets `CODEX_FAIL` only in fixed `case` arms and prints one of four `✗ Codex failed: ...` lines; skipped stays `⊘ Codex skipped: <slug>`. Fixtures run the real fences. Live rendering is a properly recorded Phase 71 pending item. |
| 4 | 12/15 beside 15/15, MISS kept, no-current-measurement disclosure, cost statement says what it includes, sizes never presented as savings | VERIFIED | README line 112: lead sentence and Result both carry "(12/15 under a stricter reading of one diff's titles)" with the MISS attributed to false alarms. Line 77 carries the owner's size disclaimer word for word. "What drives usage (not measured)" paragraph has no dollar figure and says Codex usage is excluded. No dollar amount in any shipped command, phase or architecture text; `--all` estimate shows counts and a time band only. |
| 5 | A record for the exact candidate lists installation and portal checks as performed or pending; affected offline checks pass | PARTIAL (minor gap) | Record exists, is honest (nine items listed as pending, none written as passed; the hook's portal-rule conflict is a KNOWN RISK row, not a pass). All offline checks pass on the branch head. But the record names commit `6c62ced5` / tree `0177b934`, and the head is `6413f3a9` / tree `14ebdd7a`. See Gaps Summary. |

**Score:** 4/5 verified, 1 partial (minor)

### Plan-level must-haves (merged, spot-verified)

| Plan | Key truth | Status | Evidence |
|---|---|---|---|
| 70-01 | No test lost in the split; size lock | VERIFIED | Verifier collected ids at phase base `db5bbb28` and at head: 687 `Class::method` ids before, 687 after, zero difference, zero duplicates. Largest tracked plugin file is 217,071 bytes. Adding a tracked 262,145-byte file trips `test_package_limits`. |
| 70-02 | Three inline programs run on 3.11-3.14 | VERIFIED | Removing `if 1:` from either file trips `test_codex_fence_python`. CI green on 3.11.18 and 3.14.10. |
| 70-03 | Label, failed vs skipped, no model override | VERIFIED | Mutations 22-25 and 28 all trip. |
| 70-04 | Hook decided by measurement; FALLBACK; four cases block; description qualified | VERIFIED | Verifier ran the live `hooks.json` entry directly: valid script exit 0; script missing, 0 bytes, a directory, plugin root empty and plugin folder removed all exit 2 with the reinstall line. Removing the size test, or making the refusal exit 0, trips the locks. "Never fires" description trips `test_gitguard`. |
| 70-05 / 70-09 | CI on 3.11 and 3.14, per-version skip set recorded from a real run | VERIFIED | Workflow matrix `['3.11', '3.14']`, `fail-fast: false`. 3.14 skip set identical to `main`. 3.11 set carries run URL and commit. Dropping 3.11, setting fail-fast true, or resetting the 3.11 set to `None` each trip a lock. |
| 70-06 / 70-07 | No dollar claims; README claims truthful | VERIFIED | Mutations 15-21 trip. |
| 70-08 | Standalone README; shared setup; hook wording qualified | VERIFIED | Mutations 1-8, 10, 33, 34 trip. |
| 70-10 | Gate on the exact candidate; record | PARTIAL | Gate results reproduce on the head; record ids are stale (the gap). |

Not an artifact gap: `scripts/gitguard_entry.py` is listed in 70-04's `files_modified` but was only needed under the COMPLIANT outcome; the outcome was FALLBACK and it is not a declared artifact.

### Owner decisions (70-CONTEXT.md) honored

D-01, D-02 (standalone README, one shared setup section) — yes. D-03, D-04 (split with identity proof) — yes, re-proved. D-05, D-07, D-13 (3.11 minimum, 3.11 + 3.14 in CI, docs name tested versions, no wider range) — yes. D-06 (below-3.11 fallback truthful) — yes, measured on 3.10 and 3.9. D-08, D-09 (label; failed vs skipped; no new reason code) — yes. D-10 (both readings, MISS attributed to false alarms) — yes, owner's sentence used. D-11, D-12 (dollar ranges removed; size disclaimer verbatim) — yes. D-14a/b (FALLBACK with the non-empty test; four cases; wording limited to those cases) — yes. D-14c (python3-missing limit stated in both READMEs and the record) — yes. D-14d (description qualified, no "never fires") — yes. D-14 itself (portal-rule-compliant hook entry) — not achieved, by the owner's own fallback rule; recorded as an unresolved known risk for portal Validate.

### Key Link Verification

| From | To | Via | Status |
|---|---|---|---|
| `test_readme_setup.py` | `.github/workflows/offline-suite.yml` | README tested versions must equal the matrix | WIRED (changing the README to 3.10, or the matrix to 3.14 only, trips) |
| Plugin README setup section | Root README setup section | whitespace-collapsed equality | WIRED |
| `30-codex-collect.md` step 2 `case` | step 5 outcome line | printed `CODEX_COLLECT` / `CODEX_FAIL` | WIRED |
| `test_codex_collect.py` | live fences | fences extracted and run against a stub | WIRED |
| `hooks.json` entry | `scripts/gitguard.py hook` | `sh -c` guard then `exec python3 -E -s -X utf8` | WIRED (run directly) |
| `left_out_guard.py` 3.11 set | CI run 46578455989 | provenance comment | WIRED |
| `70-CANDIDATE-CHECKS.md` | the candidate commit | commit + tree id in header | STALE (names `6c62ced5`, head is `6413f3a9`) |

### Behavioral Spot-Checks (run by the verifier on `6413f3a9`)

| Behavior | Result | Status |
|---|---|---|
| CI `offline-suite` on the head, run 46635865496 | success; 3.11 and 3.14 each `5561 passed, 2 skipped, 5 deselected`; skip guard matched for both | PASS |
| Local suite, bare `pytest -p no:cacheprovider -q -rs` from the repository root (run once) | `7493 passed, 3 skipped`, exit 0. Wider than the gate's three paths because it was run from the root; the three skips are the same macOS filesystem skips as the record | PASS |
| Scorer replay vs 2.15.0 (`d5acc19`) | 170 compared, 0 differing; `score.py` hash identical | PASS |
| Stdlib gate | 37 shipped .py files, no third-party imports | PASS |
| Directory validator on a clean export of the head | exit 0, passed, one icon warning, `network.hosts` advice | PASS |
| Live hook entry, six failure/valid cases | exit 0 valid; exit 2 for all five failure cases | PASS |
| Config reader on Python 3.10.21 / 3.9.6 / 3.11.14 with a settings file | ignored + one warning / ignored + one warning / read | PASS |
| WR-01 claim: 2.15.0 kickoff gate program on 3.11.14 and 3.13.12 | `IndentationError`, so the gate gets empty input and exits 1 (a skip); works on 3.14.5. The corrected README sentence is accurate | PASS |

### Mutation tests of the locks relied on

Run in a scratch clone of `6413f3a9`; the working tree was not touched. 33 of 38 mutations tripped a lock. Five did not (the two 12/15 cases share one row):

| Mutation that no test caught | Effect | Severity |
|---|---|---|
| `"license": "MIT"` removed from `plugin.json` (full 675-test lock set still passed) | SC-1 names this field; nothing permanent guards it. The field is present today. | Warning |
| "the Codex CLI installed and signed in ..." removed from both READMEs | SC-2 names authentication; the sentence is present today but unguarded | Warning |
| "the current release has not been measured" removed from the plugin README | The root README's disclosure is locked; the plugin README's is not | Info |
| One of the two "12/15" mentions removed (lead only, or Result only) | By design: the lock is per paragraph. Removing both trips two tests. | Info |

None of these is a present defect; each is a statement that is true today and could be deleted later without a test noticing.

### Requirements Coverage

| Requirement | Plans | Status | Evidence |
|---|---|---|---|
| PKG-01 | 70-01, 70-08, 70-10 | SATISFIED | Truth 1 |
| PKG-02 | 70-02, 70-05, 70-08, 70-09 | SATISFIED | Truth 2 |
| PKG-03 | 70-03, 70-07 | SATISFIED (offline; live rendering pending Phase 71) | Truth 3 |
| PKG-04 | 70-06, 70-07 | SATISFIED | Truth 4 |
| PKG-05 | 70-01, 70-04, 70-09, 70-10 | PARTIAL | Truth 5: record ids stale |

All five ids appear in plan frontmatter; none is orphaned. `REQUIREMENTS.md` still shows PKG-01..05 unchecked and "Pending" in the traceability table (bookkeeping for the orchestrator).

### Anti-Patterns

No `TBD`, `FIXME` or `XXX` marker in any file the phase changed. No stub or placeholder found. Code review items IN-01..IN-05 stand as info (not re-litigated here); WR-01 is fixed in `6413f3a9` and the fix was confirmed by reproduction.

### Execution facts accounted for

- **Candidate ids predate the last commit.** The record names `6c62ced5` / `0177b934` and CI run 46581958134 on `0352eb53`. `git diff --stat 6c62ced5 HEAD` outside `.planning/`: `README.md` (1 line), `test_codex_fence_python.py`, `test_readme_setup.py`. Plugin tree is now `14ebdd7a`.
- **CI for `6413f3a9`:** completed, success, both versions (run 46635865496). It was still running when verification began and was watched to completion.
- **70-09 deviation:** `FROZEN_BASE` re-pinned to `ff91927d` in `a9044a3e`; `main` stays red until this branch merges. Recorded in 70-REPLAY section 2.
- **Pending items:** portal Validate, name availability, security scan, marketplace install, live `/review` and `/deep-review`, in-session hook checks, python3-off-PATH observation, real Codex launch — all listed as pending for Phase 71 or owner authorization. None is written as passed. Not counted as gaps.

### Deferred Items

None. Phase 71's success criteria cover the suite and replay on the release candidate and the separation of offline and live evidence, but do not clearly restate the installation and portal check record, so the stale-record gap is kept as a gap rather than deferred.

### Human Verification / Owner Decisions

1. **SA-01** — failed Codex lines all end `(code: timeout)`. Accept, or drop the suffix from the printed line.
2. **SA-02** — hook path if `${CLAUDE_PLUGIN_ROOT}` is ever left unexpanded. Accept, or add an absolute-path check.
3. **One-step install line** in the plugin README (Claude Code 2.1.275+). Sourced from validator advice only; confirm at the Phase 71 marketplace install.
4. Already recorded and still open: the hook entry breaks the portal's documented hook rule (D-14, known risk), the missing icon (can only be set once), and the `network.hosts` advice.

### Gaps Summary

One minor gap. The candidate record and the replay record describe commit `6c62ced5`. One more commit landed afterwards (`6413f3a9`, the review fix), which changed one README sentence and two test files inside the plugin folder. The verifier re-ran the affected checks on the new head and they all pass, and CI is green on it for both Python versions, so nothing is wrong with the folder. What is missing is the paperwork: the record should name the commit and tree that will actually merge, and cite the CI run for it. While editing, the replay record's description of the old Codex defect should be brought in line with the corrected README. This is a short record edit with no code change.

---

_Verified: 2026-12-01T11:52:28Z_
_Verifier: Claude (bm-verifier)_

## Gap closure (orchestrator, 2026-12-01)

The single minor gap (candidate record named 6c62ced5 / tree 0177b934) is closed: 70-CANDIDATE-CHECKS.md and 70-REPLAY.md now carry a re-recorded header for the final candidate `6413f3a9` / tree `14ebdd7adabbaf8128187a9654292f980850d1f5`, citing CI run 46635865496 (green on 3.11 and 3.14) and this report's re-runs on the head (suite, replay 170/0, stdlib, validator, hook entry). The older rows stay as labelled history. 70-REPLAY.md intended-difference row 1 now states the real 2.15.0 symptom (kickoff crash, Codex skipped before start). No code changed. Open owner decisions SA-01, SA-02 and the unlocked-statement warnings (license, Codex sign-in sentence) are carried, not gaps.

### Post-verification owner rulings applied (70-11, 2026-12-01)

SA-01 and SA-02 were ruled by the owner after this verification (recommended option on both) and applied as plan 70-11, test-first: 8b5b983a (RED, 23 assertion failures in the touched files), 7f39e843 (SA-01: printed `✗ Codex failed: <what happened>` without the `(code: timeout)` suffix; saved entry still status `skipped`, reason `timeout`), e9f0007b (SA-02: the hook's `sh -c` guard now first requires `$1` to start with `/`; relative or unexpanded script paths block with the same reinstall line). Evidence on e9f0007b / tree c3f560640813d853874ceeaee393580caa6763f1: CI https://github.com/thejuran/vibe-check/actions/runs/46672710147 success on 3.11 and 3.14 (5572 passed, 2 skipped, 5 deselected each, skip guard matched); local full suite 5576 passed, 3 skipped, exit 0; replay 170 / 0 differing; stdlib gate 37 files, none; directory validator exit 0 (one icon warning); hook before/after rows measured on 3.11.14 and 3.14.5 (70-04-HOOK-DECISION.md). The two SA items in human_verification above are resolved by these rulings. The candidate records (70-CANDIDATE-CHECKS.md, 70-REPLAY.md) carry a new re-recorded header for e9f0007b; 6413f3a9 is history. This note does not re-run the verifier.

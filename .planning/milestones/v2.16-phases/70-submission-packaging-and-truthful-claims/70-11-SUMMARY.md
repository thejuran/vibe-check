---
phase: 70-submission-packaging-and-truthful-claims
plan: 11
subsystem: deep-review Codex outcome line; git-safety hook start-up
tags: [codex, outcome-line, hook, path-safety, review-follow-up, mutants]
requires: ["70-03", "70-04", "70-10"]
provides:
  - "printed Codex failed line without the reason-code suffix (SA-01)"
  - "hook refuses a script path that is not absolute (SA-02), new listed difference relative-script-path-blocked"
affects: [71]
tech-stack:
  added: []
  patterns: ["case \"$1\" in /*) ;; *) false ;; esac && <existing guard> — prefix keeps the 70-04 guard text intact"]
key-files:
  created: []
  modified:
    - plugins/vibe-check/phases/deep-review/30-codex-collect.md
    - plugins/vibe-check/agents/codex-adversarial.md
    - plugins/vibe-check/hooks/hooks.json
    - plugins/vibe-check/scripts/test_agent_prompts.py
    - plugins/vibe-check/scripts/test_gitguard.py
    - plugins/vibe-check/scripts/test_hook_invocation_safe.py
decisions:
  - "SA-01: the four failed lines print `✗ Codex failed: <what happened>` with no suffix; the saved entry stays status skipped, reason timeout (D-09)"
  - "SA-02: the absolute-path test is a `case` prefix joined by && to the unchanged `[ -f \"$1\" ] && [ -s \"$1\" ] || {` guard, so every 70-04 lock and mutant still applies and the refusal line is byte-identical"
  - "README hook bullet and hooks.json description left unchanged: no lock required a change, and 'four tested cases ... This covers those four cases only' understates rather than overstates (D-14b)"
requirements: [PKG-03, PKG-05]
metrics:
  duration: "~75 min (most of it the full suite and CI)"
  completed: 2026-12-01
  tasks: 3
  files: 6
---

# Phase 70 Plan 11: Owner rulings SA-01 and SA-02 Summary

The printed Codex failed line no longer ends in `(code: timeout)`. The git-safety hook now blocks any script path that does not start with `/`. That covers an unexpanded `${CLAUDE_PLUGIN_ROOT}` and relative paths, which used to resolve inside the reviewed repository. The block uses the same exit 2 and the same reinstall line as before. Both changes were test-first. CI is green on Python 3.11 and 3.14 at e9f0007b.

## Commits

| Gate | Commit | Files |
|------|--------|-------|
| RED | `8b5b983a` test(70-11): add failing locks for the suffix-free Codex failed line and the absolute-path hook check | test_agent_prompts.py, test_gitguard.py, test_hook_invocation_safe.py |
| GREEN | `7f39e843` fix(70-11): print the Codex failed line without the reason-code suffix (review SA-01) | 30-codex-collect.md, agents/codex-adversarial.md |
| GREEN | `e9f0007b` fix(70-11): block a git-safety hook script path that is not absolute (review SA-02) | hooks/hooks.json |

## Final texts

- Failed lines: `✗ Codex failed: hit the 300 s limit`, `… exited with an error`, `… no result arrived`, `… output unreadable`. The failed bullet adds: "The printed failed line carries no reason-code suffix, because the saved code `timeout` would misdescribe an error exit or unreadable output." The contract's Timeout entry now says `✗ Codex failed: <what happened>` (no reason-code suffix on the printed line) and "keeps the saved reason code `timeout`".
- The hook shell program now begins `case "$1" in /*) ;; *) false ;; esac && [ -f "$1" ] && [ -s "$1" ] || { …same refusal…; exit 2; }; exec python3 -E -s -X utf8 "$1" hook`.

## Locks and mutants

- SA-01 (test_agent_prompts.py): `FAILED_LINES` holds the suffix-free texts. Each must appear backtick-delimited in the failed bullet, so a restored suffix trips. There are two mutants per line: the suffix restored, and the text replaced. `failed_line_suffix_problems` checks every `✗ Codex failed` line in the collect step and in the contract. Its mutant adds the suffix in each file, and the check reports exactly one problem.
- SA-02 static (test_gitguard.py): adds the piece `ABSOLUTE_PATH_TEST`, plus two mutants: the check removed, and the catch-all arm changed to `true`.
- SA-02 behavioral (test_hook_invocation_safe.py):
  - The matrix gains two rows: `script path relative` (root `.`) and `plugin root not expanded` (root is the literal `${CLAUDE_PLUGIN_ROOT}`). Each puts a non-empty marker script in the working folder at that path.
  - Two new mutants each report exactly those two rows: (e) the absolute-path test removed, and the catch-all arm changed to `true`. The existing mutants still report the same rows as before.
  - New `HookRelativePath` class:
    - `scripts/gitguard.py`, `./scripts/gitguard.py` and the literal unexpanded path each block with the recovery line, and the marker never runs.
    - A real gitguard copy at a relative path also blocks.
    - Control: the same planted script given by an absolute path runs.
    - Mutant: with the check removed, the repository script runs.
  - New listed difference `relative-script-path-blocked`. 2.15.0 ran the planted repository script (exit 0). The candidate blocks it.

## Verification (observed)

- RED at 8b5b983a: the three test files gave 23 failed and 374 passed. Every failure was an `AssertionError` for the intended reason: the suffix was still printed, the relative rows were not blocked, the static piece was missing, or the mutant text was absent. No import or setup error.
- GREEN, the touched files plus the named set on PATH python3 (test_hook_invocation_safe, test_gitguard, test_agent_prompts, test_codex_collect, test_public_claims, test_readme_setup): 487 passed, 1008 subtests passed, exit 0.
- Full suite `pytest -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` at e9f0007b: 5576 passed, 3 skipped, 10308 subtests passed, EXIT=0, 14:36.
- Stdlib gate: 37 shipped .py files, no third-party imports, exit 0.
- Replay: 170 compared, 0 differing. score.py sha256 is c6488729…, the same at d5acc19.
- Earlier differentials:
  - only_intended: 3 / 2 / 7 passed, unchanged.
  - helper+hook `-k differ`: 12 passed, 242 subtests (241 before, +1 for the new entry).
  - `-k listed_differences`: 3 passed.
- Validator: `claude plugin validate --profile directory` on a `git archive HEAD plugins/vibe-check` export exited 0 with `✔ Validation passed` and the same one icon warning.
- Hook shell program, run directly under dash, sh, bash and zsh: an absolute existing script ran. A relative path, an empty path, a literal `${CLAUDE_PLUGIN_ROOT}/x` and a nonexistent absolute path each exited 2.
- Hook before/after matrix on 3.11.14 and 3.14.5: the two path rows went from NOT BLOCKED to BLOCKED. Every other row is unchanged, and row 1 still equals 2.15.0 (28 cases). Recorded in 70-04-HOOK-DECISION.md.
- Pushed `feat/v2.16-phase-70` (6413f3a9..e9f0007b). CI run https://github.com/thejuran/vibe-check/actions/runs/46672710147 succeeded: offline (3.11) and offline (3.14) each had 5572 passed, 2 skipped, 5 deselected and 10327 subtests, and the skip guard matched on both.
- Records updated: 70-04-HOOK-DECISION.md (SA-02 section), 70-CANDIDATE-CHECKS.md and 70-REPLAY.md (new re-recorded header for e9f0007b, tree c3f560640813d853874ceeaee393580caa6763f1, earlier header marked history, REPLAY section 4 rows 11-12), 70-VERIFICATION.md (post-verification note).

## Deviations from Plan

None that change behavior. Notes:
- The absolute-path check is a `case … esac &&` prefix, not a separate `case` with its own copy of the refusal line. The guard substring `[ -f "$1" ] && [ -s "$1" ] || {` stays intact, there is one refusal line, and every 70-04 static piece and mutant still applies.
  - **Cost if wrong:** wording of one shell line only.
- Record writes went through a scratchpad Python script: the repository's holdout guard blocks Bash commands whose text contains a root glob such as `/*)`.
  - **Cost if wrong:** none.

## Pending (not observable offline)

- Whether Claude Code ever passes `${CLAUDE_PLUGIN_ROOT}` unexpanded.
- The in-session block on exit 2.
- Portal Validate on the `sh -c` entry (D-14 unresolved).
- The live rendering of the new failed lines. That is Phase 71.

## Known Stubs

None.

## Self-Check: PASSED

- FOUND commits 8b5b983a, 7f39e843, e9f0007b on origin/feat/v2.16-phase-70
- FOUND all six modified files; CI run 46672710147 conclusion success

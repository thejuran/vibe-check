# Phase 71 release candidate
candidate: 1a3cf2bfac682e2c2f62dd1b8b82dabf9d4e0f79
parent: cb67fa46 (test(71-10) prhead RED), on top of fc82a735
version: 2.16.0
plugins/vibe-check tree: 7b4db5a88da53137b9602734461bc49919f38eba
suite_on_candidate: 5686 passed, 0 failed, 3 skipped (same command, run in two parts: plugins/vibe-check/scripts + .github/scripts 5329 passed / 3 skipped, docs/design/lean-v2.15/tools 357 passed; 71-REPLAY.md section 2d)
ci: https://github.com/thejuran/vibe-check/actions/runs/47722611138 — offline (3.11) success, offline (3.14) success

Later gates read C from the `candidate:` line above (`sed -n 's/^candidate: //p'`). After C only `.planning` files may change.

## C (71-10 PR-CARRY-FIX and PR-CARRY-SCOPE rulings)

`1a3cf2bfac682e2c2f62dd1b8b82dabf9d4e0f79` fix(71-10): a PR review runs only on the PR's head commit (prhead.py in the PR-head fence, every pass, fail closed). Two commits on top of `fc82a735`: `cb67fa46` test (`test_prhead.py` + `fixtures/prcarry/` from the live reproduction, RED: 26 failed, 3 passed) and `1a3cf2bf` fix (new `scripts/prhead.py`; `phases/review/00-scope.md` PR-head fence runs it before `worktree_snap.py take`; root README bullet; locks moved). Spec 71-PRCARRY-FIX.md; fix diff reviewed in 71-CANDIDATE-REVIEW.md fix round 7; offline gates in 71-REPLAY.md section 2d. The owner authorized this candidate's offline gates, CI and the affected live re-runs including R6's PR rows (71-LIVE-PLAN.md, rulings PR-CARRY-FIX and PR-CARRY-SCOPE). Verdicts from earlier sessions are carried forward where the changed step (PR mode, Phase 0) is not a dependency; the R6 PR rows are re-run.

## Superseded: fc82a735 (71-09 L69-3-G ruling)

`fc82a7356eba05294848fa7eef078677cfe0ac1c` fix(71-09): path validation and the three HEAD reads behind one helper (headblob.py) at all four sites. Two commits on top of `b8a09096`: `f44d26b5` test (`test_headblob.py`, RED) and `fc82a735` fix (new `scripts/headblob.py`; `phases/review/05-state.md`, `20-dispatch.md`, `30-collect-score.md`, `50-fix-loop.md` call it; locks moved). Spec 71-GUARD-FIX.md; fix diff reviewed in 71-CANDIDATE-REVIEW.md fix round 6; offline gates in 71-REPLAY.md section 2c. The owner authorized this candidate's offline gates, CI, install recheck and the live L69-3 observation in R2 (71-LIVE-PLAN.md, ruling L69-3-G). R1 verdicts carried forward from `b8a09096` where the changed step is not a dependency: L69-SA01, L70-2 review-codex-line, L66-2.

## Superseded: b8a09096 (71-09 IN-07 ruling)

`b8a09096ee50c1aee2810eb25fd3c4f5671de67c` fix(71-09): plugin README install section states the 2.1.328 minimum, not 2.1.275 (IN-07 ruling). Two commits on top of `cf3f66d7`: `9500f76c` test (`install_version_problems`: the install section must state `vibe-check needs Claude Code 2.1.328 or later.`, name no other Claude Code version and not say "any version"; three mutants) and the fix (plugin README install section: `vibe-check needs Claude Code 2.1.328 or later. Install it in one step:` and `Or add the marketplace first, then install:`). Shipped change: two lines of the plugin README; no script, hook or manifest byte changed, and the root README is unchanged. The owner chose "Fix now, new candidate" (offline gates and CI) and then authorized the S0 install recheck (71-LIVE-PLAN.md, rulings IN-07 and S0-b8). Offline gates in 71-REPLAY.md section 2b; fix diff reviewed in 71-CANDIDATE-REVIEW.md fix round 5.

## Superseded: cf3f66d7 (71-08 SA-01 ruling)

`cf3f66d70046ddd943f019cb9edb44b5f856120e` fix(71-08): both setup sections state the plugin-wide minimum, Claude Code 2.1.328 or later (SA-01 ruling). Two commits on top of `0842472a`: `7471a1ae` test (the Required list must name the minimum; removed and lowered mutants) and `cf3f66d7` fix (both READMEs: `- Claude Code 2.1.328 or later, installed and signed in.`). Shipped change: one line in each README; no script, hook or manifest byte changed. The owner authorized this candidate's offline gates, CI and the install recheck (71-LIVE-PLAN.md, ruling SA-01). Fix diff reviewed in 71-CANDIDATE-REVIEW.md fix round 4.

## Superseded: 0842472a (71-07 fix rounds)

`0842472a0def816c8be22111e2c178e24b7ac088` test(71-07): deep-payload hook tests also use compact JSON (fix round 2 review WR-01). It is the last of six 71-07 commits on top of the first candidate: `e357848b` test, `f2731562` fix (WR-01, replaced), `cedbe2c9` test, `ce3c5d7f` fix (WR-02 README version sentence), `134a7cfd` test, `af9cb328` fix (WR-01 top-level reader), `0842472a` test. Every fix diff was reviewed for code and security before this record (71-CANDIDATE-REVIEW.md, fix rounds 1 to 3).

CI run 46813688655 on head C:

| Job | Python | Offline suite | Skip guard |
|---|---|---|---|
| offline (3.11) | 3.11.18 | 5638 passed, 2 skipped, 5 deselected, 2 warnings, 10427 subtests passed in 417.73s (0:06:57) | skipped set matches the recorded 2 for Python 3.11 |
| offline (3.14) | 3.14.10 | 5638 passed, 2 skipped, 5 deselected, 2 warnings, 10427 subtests passed in 518.43s (0:08:38) | skipped set matches the recorded 2 for Python 3.14 |

Local full suite on C (71-07 G1): `5642 passed, 3 skipped, 2 warnings, 10408 subtests passed in 983.89s (0:16:23)`; the 3 skips are the recorded macOS non-UTF-8-folder skips.

## First candidate (71-06)

`git show --stat --format=%H%n%s 6a50a02ba0534d29130dfa617a79a1d50e5e27e0`:

```
6a50a02ba0534d29130dfa617a79a1d50e5e27e0
docs(71-06): README for release 2.16.0 with known limits (D-16)

 README.md                                          |  21 +++-
 .../scripts/test_helper_invocation_safe.py         |   2 +-
 plugins/vibe-check/scripts/test_public_claims.py   |  37 +++++-
 plugins/vibe-check/scripts/test_readme_setup.py    | 128 ++++++++++++++++++++-
 .../vibe-check/scripts/test_scope_bind_prose.py    |   2 +-
 5 files changed, 179 insertions(+), 11 deletions(-)
```

Local suite on the edited tree (before the commit that is C): `5635 passed, 3 skipped, 2 warnings, 10396 subtests passed in 1125.64s (0:18:45)`. The 3 skips are the recorded macOS non-UTF-8-folder skips:
- test_closeout_fresh.py:1630, test_closeout_fresh.py:1638, test_scope_trust.py:1204 — "this filesystem refuses a non-UTF-8 folder name (OSError)"

CI run 46807035300 on head C:

| Job | Python | Offline suite | Skip guard |
|---|---|---|---|
| offline (3.11) | 3.11.18 | 5631 passed, 2 skipped, 5 deselected, 2 warnings, 10415 subtests passed in 687.03s | skipped set matches the recorded 2 for Python 3.11 |
| offline (3.14) | 3.14.10 | 5631 passed, 2 skipped, 5 deselected, 2 warnings, 10415 subtests passed in 493.91s | skipped set matches the recorded 2 for Python 3.14 |

## Dependabot (before the bump)

Run 2026-12-01 in the main checkout before C was committed (HEAD `05fd394f7f32aca97c8194dd969e0aecd583fb0c`; plugin.json was already 2.16.0 from 71-05).

| Command | Exit | Output |
|---|---|---|
| `gh api repos/thejuran/vibe-check/dependabot/alerts` | 1 | `{"message":"Dependabot alerts are disabled for this repository.", … "status":"403"}` / `gh: Dependabot alerts are disabled for this repository. (HTTP 403)` (the CLI also notes it lacks the `admin:repo_hook` scope) |
| `gh pr list --repo thejuran/vibe-check --author app/dependabot --state open` | 0 | (no output: no open Dependabot pull requests) |
| `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` | 0 | `38 shipped .py files; third-party imports: none` |

Dependabot is disabled for this repository; the shipped scripts use only Python's standard library; no setting was changed.

## Earlier candidates

- `0842472a0def816c8be22111e2c178e24b7ac088` (71-07), superseded by `cf3f66d7` on 2026-12-02 after the owner's SA-01 ruling (README minimum Claude Code version). Live sessions S0, H and P ran on it (71-LIVE.md).

- `6a50a02ba0534d29130dfa617a79a1d50e5e27e0` (plugins tree `d3489e922b221c1b2e90b44cee6d24658ba31659`, CI run 46807035300 green): superseded 2026-12-02 by 71-07 review fixes WR-01 (a review agent's deeply nested hook input was allowed; now read by its top-level fields) and WR-02 (hook texts name Claude Code 2.1.295 for the timeout and missing-Python rows). No live session ran on it.

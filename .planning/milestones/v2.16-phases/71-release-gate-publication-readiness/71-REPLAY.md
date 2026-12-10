# Phase 71: Offline release gates and GATE-07 evidence vs 2.15.0

- **candidate: 36a937fd0bf91826d11e284237384a1ad7f55042** (36a937fd, branch `feat/v2.16-phase-71`; the `candidate:` line of 71-CANDIDATE.md). Sections 1 to 7 below were first recorded on `0842472a`; sections 2a to 2g record the re-run of every gate on each later candidate (`cf3f66d7`, `b8a09096`, `fc82a735`, `1a3cf2bf`, `902b1758`, `afb79956`, `36a937fd`). Rows 71.14 to 71.16, run R71f and the Phase 71 additions to section 5 were added on 2026-12-07 (71-12, after the phase verification found them missing; owner choice "Correct the records").
- **plugins/vibe-check tree:** `c042f64405591f764d917890ba5317bedbd3742d` at `36a937fd` (`c9ef65fb…` at `afb79956`, `52ed5756…` at `902b1758`) (was `30650ede10526ae9625a0e9cf54e431fc532943a` at `0842472a`, `d62c8c386b50146cde8134f444a4488bbc834e14` at `cf3f66d7`)
- **Base:** `d5acc19` (`d5acc1993a66400db7b0770670973edf97fbae65`, 2.15.0, tag v2.15)
- **Earlier candidate:** `6a50a02b` (71-06), superseded by the 71-07 review fixes (71-CANDIDATE-REVIEW.md, fix rounds 1 to 3)
- **Date:** 2026-12-02
- **Evidence class: OFFLINE.** No model session of the plugin, no Codex launch or sign-in, no marketplace install and no portal action. Every number below comes from a local run in the main checkout (`/Users/julianamacbook/turingmind-code-review`) whose shipped tree equals the candidate (`git diff --quiet "$C" HEAD -- . ':(exclude).planning'` held before every run), or from GitHub's offline CI run on the candidate. This file says nothing about live behaviour.
- **Interpreters:** bare `pytest` is pytest 9.0.3 on Python 3.12.12 (pipx venv); test subprocesses use the `python3` on PATH, Homebrew Python 3.14.5. G7's 3.11 run uses a uv-built Python 3.11.14 venv with pytest 9.0.3, put first on PATH so the hook subprocesses run on 3.11 too.

## 1. Scorer replay

Command (G4): `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/diff.md`, `<scratch>` a `mktemp -d` folder outside the repository. Exit 0.

- runs compared: **170**
- runs differing: **0** (runs differing (allowed): 0)
- diff.md sha256: `a738ab3380acb38b2ad9a020f5772e30ccc7cd60f0a11010190c0601369a7663`
- score.py sha256 is the same at d5acc19 and at the candidate: `c648872979e9bf3fd5e5f56f64f229de783c8e47258e45651cb5a06742f5e725` (as in 70-REPLAY section 1)

## 2. Offline suite, stdlib gate and CI

| # | Gate | Command | Result on C | Verdict |
|---|---|---|---|---|
| G1 | full offline suite | `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` | 5642 passed, 3 skipped (the 3 recorded macOS skips), 0 failed, exit 0 | PASS |
| G2 | tests CI leaves out, run locally | `pytest -q -p no:cacheprovider` on the 5 ids in `.github/ci-left-out-tests.txt` | 5 passed, 10 subtests | PASS |
| G3 | phase differentials | see section 3 | every phase at or above its recorded passed count | PASS |
| G4 | scorer replay | section 1 | 170 compared, 0 differing | PASS |
| G5 | stdlib gate | `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` | `38 shipped .py files; third-party imports: none`, exit 0 | PASS |
| G6 | validator, clean exports | `git archive <rev> plugins/vibe-check`, then `claude plugin validate --profile directory .` (plain and `--json`) in the export's plugin folder | v2.15: success false (README_MISSING, owner-ruled known 2.15.0 gap in 71-05), ICON_MISSING present, hosts not declared; C: success true, no finding, hosts declared, named `api.github.com` | PASS |
| G7 | hook matrix | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_hook_invocation_safe.py plugins/vibe-check/scripts/test_gitguard.py -k "Hook or HooksJson"` on 3.14 and on the 3.11 venv | 104 passed on both, failing-ID sets equal and empty | PASS |
| G12 | CI on C | read from 71-CANDIDATE.md | run 46813688655: offline (3.11) success, offline (3.14) success | PASS |

### Raw output

```
== G1 (candidate tree, TREE_OK)
SKIPPED [1] plugins/vibe-check/scripts/test_closeout_fresh.py:1638: this filesystem refuses a non-UTF-8 folder name (OSError)
SKIPPED [1] plugins/vibe-check/scripts/test_closeout_fresh.py:1630: this filesystem refuses a non-UTF-8 folder name (OSError)
SKIPPED [1] plugins/vibe-check/scripts/test_scope_trust.py:1204: this filesystem refuses a non-UTF-8 folder name (OSError)
5642 passed, 3 skipped, 2 warnings, 10408 subtests passed in 983.89s (0:16:23)
== G2 left-out tests
5 passed, 10 subtests passed in 0.23s
== G4 replay
replay rc 0
- runs compared: 170
- runs differing: 0
- runs differing (allowed): 0
diff.md sha256 a738ab3380acb38b2ad9a020f5772e30ccc7cd60f0a11010190c0601369a7663
score.py sha256 d5acc19 c648872979e9bf3fd5e5f56f64f229de783c8e47258e45651cb5a06742f5e725 C c648872979e9bf3fd5e5f56f64f229de783c8e47258e45651cb5a06742f5e725
== G5 stdlib
38 shipped .py files; third-party imports: none
stdlib rc 0
== G6 validator, v2.15 export (plain)
Hosts not read for: hooks (1), commands (2)
Hosts not declared: list what these parts reach under "network.hosts" in plugin.json
✘ Found 1 problem the plugin directory refuses a submission for:
  ❯ README.md: README missing (README_MISSING). ...
⚠ Found 1 plugin directory warning:
  ❯ .claude-plugin/plugin.json icon: No icon (ICON_MISSING). ...
✘ Validation failed (--profile directory: the plugin directory would refuse a submission of this plugin)
exit 1
== G6 validator, v2.15 export (--json fields)
/success false
/directory/findings[0]/code "README_MISSING"
/directory/findings[1]/code "ICON_MISSING"
/hosts/declared {"plugin": false, "servers": []}
== G6 validator, C export (plain)
  ❯ hooks: PreToolUse Bash|Agent|Task|Write|Edit|MultiEdit|NotebookEdit|EnterWorktree|ExitWorktree command python3 ["-E","-s","-X","utf8","${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py","hook"]
  ❯ hooks: PreToolUse Bash|Agent|Task|Write|Edit|MultiEdit|NotebookEdit|EnterWorktree|ExitWorktree command python3 ["-E","-s","-X","utf8","${CLAUDE_PLUGIN_ROOT}/scripts/gitguard_entry.py","check"]
Hosts: api.github.com (declared)
Hosts not read for: hooks (1), commands (2)
✔ These checks found nothing to report
✔ Validation passed
exit 0
== G6 validator, C export (--json fields)
/success true
/hosts/declared {"plugin": true, "servers": []}
/hosts/named[0]/host "api.github.com"
== G7 hook matrix 3.14
104 passed, 115 deselected, 162 subtests passed in 57.83s
== G7 hook matrix 3.11
Python 3.11.14
104 passed, 115 deselected, 162 subtests passed in 50.35s
== G12 CI run 46813688655 (from 71-CANDIDATE.md)
offline (3.11), CPython 3.11.18: 5638 passed, 2 skipped, 5 deselected, 2 warnings, 10427 subtests passed in 417.73s (0:06:57); skipped set matches the recorded 2 for Python 3.11
offline (3.14), CPython 3.14.10: 5638 passed, 2 skipped, 5 deselected, 2 warnings, 10427 subtests passed in 518.43s (0:08:38); skipped set matches the recorded 2 for Python 3.14
```

G1 against the first candidate (71-CANDIDATE.md `6a50a02b`: 5635 passed, 3 skipped): +7, the tests 71-07 added (fix rounds 1 to 3). Same three skips. G7: both summary lines are pass-only, so the failing-ID sets are equal and empty.

## 2a. Gates re-run on cf3f66d7 (71-08, 2026-12-02)

The only shipped change since `0842472a` is one README line in each README (`- Claude Code 2.1.328 or later, installed and signed in.`) plus its lock in `test_readme_setup.py` (`7471a1ae` RED, `cf3f66d7` fix). `git diff --quiet cf3f66d7 HEAD -- . ':(exclude).planning'` held before every run. G1 ran alone; nothing else wrote into the repository while it ran.

| # | Gate | Result on cf3f66d7 | Verdict |
|---|---|---|---|
| G1 | full offline suite (same command) | `5644 passed, 3 skipped, 2 warnings, 10412 subtests passed in 930.98s` — skips: `test_closeout_fresh.py:1638`, `test_closeout_fresh.py:1630`, `test_scope_trust.py:1204` (the 3 recorded macOS non-UTF-8-folder skips); +2 passed = the two new mutants | PASS |
| G2 | the 5 CI-left-out ids | `5 passed, 10 subtests passed` | PASS |
| G3 | 66 `-k "DifferentialV215 or only_intended"` | `21 passed, 5129 deselected, 438 subtests passed` | PASS |
| G3 | 66 `test_closeout_fresh.py` | `90 passed, 2 skipped, 613 subtests passed` | PASS |
| G3 | 66 Finalize `-k only_intended` | `3 passed, 89 deselected, 397 subtests passed` | PASS |
| G3 | 67 | `18 passed, 161 deselected, 9 subtests passed` | PASS |
| G3 | 68 | `24 passed, 150 deselected, 25 subtests passed` | PASS |
| G3 | 69 | `24 passed, 41 deselected, 285 subtests passed` | PASS |
| G3 | 69 + hook `differ` | `13 passed, 100 deselected, 231 subtests passed` | PASS |
| G3 | 70 `listed_differences` | `3 passed, 110 deselected, 102 subtests passed` | PASS |
| G3 | 70 locks | `539 passed, 500 subtests passed` (537 at `0842472a`; +2 = the new mutants in `test_readme_setup.py`) | PASS |
| G4 | scorer replay vs d5acc19 | runs compared 170, runs differing 0, runs differing (allowed) 0 | PASS |
| G5 | stdlib gate | `38 shipped .py files; third-party imports: none` | PASS |
| G6 | validator, clean exports of `v2.15` and `cf3f66d7` | v2.15: `✘ Validation failed`, ICON_MISSING, hosts not declared (as before); cf3f66d7: `✔ These checks found nothing to report`, `✔ Validation passed`, hosts declared, named `api.github.com` | PASS |
| G7 | hook matrix | Python 3.14.5: `104 passed, 115 deselected, 162 subtests passed`; Python 3.11.14 venv first on PATH: `104 passed, 115 deselected, 162 subtests passed`; failing-ID sets equal and empty | PASS |
| G12 | CI on cf3f66d7 | run 47005514284: offline (3.11) success, offline (3.14) success (each `5640 passed, 2 skipped, 5 deselected, 10431 subtests passed`; skip guard matches the recorded 2 for each version; left-out list matches the recorded five) | PASS |

## 2b. Gates re-run on b8a09096 (71-09, 2026-12-06)

The only shipped change since `cf3f66d7` is the plugin README's install section (`Claude Code 2.1.275 or later can install it in one step:` → `vibe-check needs Claude Code 2.1.328 or later. Install it in one step:`; `On any version you can add the marketplace first, then install:` → `Or add the marketplace first, then install:`) plus its lock in `test_readme_setup.py` (`9500f76c` RED, `b8a09096` fix; owner ruling IN-07). `git diff --quiet b8a09096 HEAD -- . ':(exclude).planning'` held before every run (`TREE_OK`). G1 ran alone; nothing else wrote into the repository while it ran.

| # | Gate | Result on b8a09096 | Verdict |
|---|---|---|---|
| G1 | full offline suite (same command) | `5647 passed, 3 skipped, 2 warnings, 10412 subtests passed in 1043.28s` — skips: `test_closeout_fresh.py:1638`, `test_closeout_fresh.py:1630`, `test_scope_trust.py:1204` (the 3 recorded macOS skips); +3 passed = the three new install-section mutants | PASS |
| G2 | the 5 CI-left-out ids | `5 passed, 10 subtests passed` | PASS |
| G3 | 66 `-k "DifferentialV215 or only_intended"` | `21 passed, 5132 deselected, 438 subtests passed` | PASS |
| G3 | 66 `test_closeout_fresh.py` | `90 passed, 2 skipped, 613 subtests passed` | PASS |
| G3 | 66 Finalize `-k only_intended` | `3 passed, 89 deselected, 397 subtests passed` | PASS |
| G3 | 67 | `18 passed, 161 deselected, 9 subtests passed` | PASS |
| G3 | 68 | `24 passed, 150 deselected, 25 subtests passed` | PASS |
| G3 | 69 | `24 passed, 41 deselected, 285 subtests passed` | PASS |
| G3 | 69 + hook `differ` | `13 passed, 100 deselected, 231 subtests passed` | PASS |
| G3 | 70 `listed_differences` | `3 passed, 110 deselected, 102 subtests passed` | PASS |
| G3 | 70 locks | `542 passed, 500 subtests passed` (539 at `cf3f66d7`; +3 = the new mutants in `test_readme_setup.py`) | PASS |
| G4 | scorer replay vs d5acc19 | exit 0; runs compared 170, runs differing 0, runs differing (allowed) 0 | PASS |
| G5 | stdlib gate | `38 shipped .py files; third-party imports: none`, exit 0 | PASS |
| G6 | validator, clean exports of `v2.15` and `b8a09096` | v2.15: `✘ Validation failed`, README_MISSING, ICON_MISSING, hosts not declared (as before); b8a09096: `Hosts: api.github.com (declared)`, `✔ These checks found nothing to report`, `✔ Validation passed` | PASS |
| G7 | hook matrix | Python 3.14.5: `104 passed, 115 deselected, 162 subtests passed`; Python 3.11.14 venv (uv, pytest 9.0.3) first on PATH: `104 passed, 115 deselected, 162 subtests passed`; failing-ID sets equal and empty | PASS |
| G12 | CI on b8a09096 (superseded by section 2c) | run 47686321163: offline (3.11) success, offline (3.14) success (each `5643 passed, 2 skipped, 5 deselected, 2 warnings, 10431 subtests passed`; skip guard matches the recorded 2 for each version; left-out list matches the recorded five) | PASS |

## 2c. Gates re-run on fc82a735 (71-09, 2026-12-06; owner ruling L69-3-G)

The shipped change since `b8a09096`: new helper `scripts/headblob.py` (path validation, then the HEAD blob and two cleanliness reads), and the four instruction sites that read a file's HEAD blob (`phases/review/05-state.md`, `20-dispatch.md`, `30-collect-score.md`, `50-fix-loop.md`) now call it instead of composing `guard.py` and the three git reads by hand; locks moved in `test_helper_invocation_safe.py`, `test_helper_consumers.py`, `test_carry_state.py`, `.github/scripts/test_stdlib_only.py`; new `test_headblob.py` (`f44d26b5` RED, `fc82a735` fix; spec 71-GUARD-FIX.md). `git diff --quiet fc82a735 HEAD -- . ':(exclude).planning'` held before every run (`TREE_OK`). G1 ran alone.

| # | Gate | Result on fc82a735 | Verdict |
|---|---|---|---|
| G1 | full offline suite (same command) | `5667 passed, 3 skipped, 2 warnings, 10439 subtests passed in 1522.32s` — the 3 recorded macOS skips (`test_closeout_fresh.py:1638`, `:1630`, `test_scope_trust.py:1204`); +20 passed = `test_headblob.py` | PASS |
| G2 | the 5 CI-left-out ids | `5 passed, 10 subtests passed` | PASS |
| G3 | 66 `-k "DifferentialV215 or only_intended"` | `21 passed, 5152 deselected, 438 subtests passed` | PASS |
| G3 | 66 `test_closeout_fresh.py` | `90 passed, 2 skipped, 613 subtests passed` | PASS |
| G3 | 66 Finalize `-k only_intended` | `3 passed, 89 deselected, 397 subtests passed` | PASS |
| G3 | 67 | `18 passed, 161 deselected, 9 subtests passed` | PASS |
| G3 | 68 | `24 passed, 150 deselected, 25 subtests passed` | PASS |
| G3 | 69 | `24 passed, 41 deselected, 261 subtests passed` (subtests 285 → 261: two prose guard commands removed, so the per-site candidate-side subtests shrink; passed count unchanged) | PASS |
| G3 | 69 + hook `differ` | `13 passed, 100 deselected, 207 subtests passed` (231 → 207, same reason) | PASS |
| G3 | 70 `listed_differences` | `3 passed, 110 deselected, 86 subtests passed` (102 → 86, same reason) | PASS |
| G3 | 70 locks | `542 passed, 500 subtests passed` | PASS |
| G4 | scorer replay vs d5acc19 | exit 0; runs compared 170, runs differing 0, runs differing (allowed) 0 | PASS |
| G5 | stdlib gate | `39 shipped .py files; third-party imports: none`, exit 0 (+1: `headblob.py`) | PASS |
| G6 | validator, clean exports of `v2.15` and `fc82a735` | v2.15: `✘ Validation failed`, README_MISSING, ICON_MISSING, hosts not declared (as before); fc82a735: `Hosts: api.github.com (declared)`, `✔ These checks found nothing to report`, `✔ Validation passed` | PASS |
| G7 | hook matrix | Python 3.14.5: `104 passed, 115 deselected, 162 subtests passed`; Python 3.11.14 venv first on PATH: `104 passed, 115 deselected, 162 subtests passed`; failing-ID sets equal and empty | PASS |
| G12 | CI on fc82a735 | run 47697525277: offline (3.11) success, offline (3.14) success (each `5663 passed, 2 skipped, 5 deselected, 2 warnings, 10458 subtests passed`; skip guard matches the recorded 2 for each version; left-out list matches the recorded five) | PASS |

Intended behaviour change (not a 2.15.0 differential row): the four HEAD-blob read sites call `headblob.py`, which validates the name before any git read, instead of instructing the model to compose `guard.py` and three git reads; valid names give the same answers as before (row 71.14; 2.15.0 text reproduction in R71f).

## 2d. Gates re-run on 1a3cf2bf (71-10, 2026-12-06; owner rulings PR-CARRY-FIX and PR-CARRY-SCOPE)

Candidate `1a3cf2bfac682e2c2f62dd1b8b82dabf9d4e0f79`, plugins tree `7b4db5a8`. Same commands as section 2; G1 ran in two parts (the plugin and `.github` folders, then `docs/design/lean-v2.15/tools`).

| # | Gate | Result on 1a3cf2bf | Verdict |
|---|---|---|---|
| G1 | full offline suite | `5329 passed, 3 skipped, 2 warnings, 10289 subtests passed in 1283.81s` (plugin + `.github`) and `357 passed, 202 subtests passed` (tools) = 5686 passed, 3 skipped — the 3 recorded macOS skips; +19 passed = `test_prhead.py` | PASS |
| G2 | the 5 CI-left-out ids | `5 passed, 10 subtests passed` | PASS |
| G3 | 66 `-k "DifferentialV215 or only_intended"` | `21 passed, 5171 deselected, 438 subtests passed` | PASS |
| G3 | 66 `test_closeout_fresh.py` | `90 passed, 2 skipped, 613 subtests passed` | PASS |
| G3 | 66 Finalize `-k only_intended` | `3 passed, 89 deselected, 397 subtests passed` | PASS |
| G3 | 67 | `18 passed, 161 deselected, 9 subtests passed` | PASS |
| G3 | 68 | `24 passed, 150 deselected, 25 subtests passed` | PASS |
| G3 | 69 | `24 passed, 41 deselected, 261 subtests passed` | PASS |
| G3 | 69 + hook `differ` | `13 passed, 100 deselected, 207 subtests passed` | PASS |
| G3 | 70 `listed_differences` | `3 passed, 110 deselected, 86 subtests passed` | PASS |
| G3 | 70 locks | `542 passed, 500 subtests passed` | PASS |
| G4 | scorer replay vs d5acc19 | exit 0; runs compared 170, runs differing 0, runs differing (allowed) 0 | PASS |
| G5 | stdlib gate | `40 shipped .py files; third-party imports: none`, exit 0 (+1: `prhead.py`) | PASS |
| G6 | validator, clean export of `1a3cf2bf` | `Hosts: api.github.com (declared)`, `✔ These checks found nothing to report`, `✔ Validation passed`; `--json` success true, no error, warning or finding | PASS |
| G7 | hook matrix | Python 3.14.5: `104 passed, 115 deselected, 162 subtests passed`; Python 3.11.14 venv (uv, pytest 9.0.3) first on PATH: `104 passed, 115 deselected, 162 subtests passed`; failing-ID sets equal and empty | PASS |
| G12 | CI on 1a3cf2bf | run 47722611138: offline (3.11) success, offline (3.14) success (each `5682 passed, 2 skipped, 5 deselected, 2 warnings, 10510 subtests passed`; skip guard matches the recorded 2 for each version) | PASS |

Intended behaviour change (not a 2.15.0 differential row): a PR review now stops in Phase 0 unless HEAD is the PR head commit; three `test_worktree_snap.py` PR tests that assumed a foreign or unreadable PR head let the pass continue now assert that stop (71-CANDIDATE-REVIEW.md fix round 7).

## 2e. Gates re-run on 902b1758 (71-10, 2026-12-06; owner ruling X-LINE)

Candidate `902b17588699c70d9ae4f923546aa25ec7257c8e`, plugins tree `52ed5756`. Same commands as section 2 (wrapper printed `TREE_OK`); G1 ran in one part this time.

| # | Gate | Result on 902b1758 | Verdict |
|---|---|---|---|
| G1 | full offline suite | `5702 passed, 3 skipped, 2 warnings, 10523 subtests passed in 2111.93s` — the 3 recorded macOS skips; +16 passed against 1a3cf2bf = `test_codex_line.py` (15) + the `codex-line` safety test in `test_helper_consumers.py` (1) | PASS |
| G2 | the 5 CI-left-out ids | `5 passed, 10 subtests passed` | PASS |
| G3 | 66 `-k "DifferentialV215 or only_intended"` | `21 passed, 5187 deselected, 438 subtests passed` | PASS |
| G3 | 66 `test_closeout_fresh.py` | `90 passed, 2 skipped, 613 subtests passed` | PASS |
| G3 | 66 Finalize `-k only_intended` | `3 passed, 89 deselected, 397 subtests passed` | PASS |
| G3 | 67 | `18 passed, 161 deselected, 9 subtests passed` | PASS |
| G3 | 68 | `24 passed, 150 deselected, 25 subtests passed` | PASS |
| G3 | 69 | `24 passed, 41 deselected, 261 subtests passed` | PASS |
| G3 | 69 + hook `differ` | `13 passed, 100 deselected, 207 subtests passed` | PASS |
| G3 | 70 `listed_differences` | `3 passed, 110 deselected, 86 subtests passed` | PASS |
| G3 | 70 locks | `542 passed, 500 subtests passed` | PASS |
| G4 | scorer replay vs d5acc19 | exit 0; runs compared 170, runs differing 0, runs differing (allowed) 0, runs with unallowed differences 0 | PASS |
| G5 | stdlib gate | `41 shipped .py files; third-party imports: none`, exit 0 (+1: `codex_line.py`) | PASS |
| G6 | validator, clean export of `902b1758` | `Hosts: api.github.com (declared)`, `✔ These checks found nothing to report`, `✔ Validation passed`; `--json` success true, 0 errors, 0 warnings | PASS |
| G7 | hook matrix | Python 3.14.5: `104 passed, 115 deselected, 162 subtests passed`; Python 3.11.14 venv first on PATH: `104 passed, 115 deselected, 162 subtests passed`; failing-ID sets equal and empty. Also `test_codex_line.py` on the 3.11 venv: `15 passed, 18 subtests passed` | PASS |
| G12 | CI on 902b1758 | run 47730304767: offline (3.11) success, offline (3.14) success (3.14: `5698 passed, 2 skipped, 5 deselected, 2 warnings, 10542 subtests passed`; skip guard matches the recorded set) | PASS |

Intended behaviour change (not a 2.15.0 differential row): a `/deep-review` report shows the Codex outcome line generated by `codex_line.py` under the range line; `/review` output is unchanged (empty `CODEX_LINE=`). The 69-04 bound-variable differential compares the score fence's `$SCORE_PY` call only (the Codex-line block is cut from the live side; 71-CANDIDATE-REVIEW.md fix round 8).

## 2f. Gates re-run on afb79956 (71-12, 2026-12-07; owner ruling REV-678)

Candidate `afb7995633f8d9a92e0d12c9c94fe8067c5a6e2f`, plugins tree `c9ef65fb`. Shipped change since `902b1758`: `codex_line.py` counts only this pass's Codex findings (reads the scorer envelope via `--envelope /dev/fd/3`); the score fence passes the envelope; stale wording in `30-codex-collect.md`, `30-collect-score.md`, `00-scope.md`; tests `test_codex_line.py` (pass-2 rows from score.py, refusals, carried-member mutant, stale-wording locks; fixtures regenerated from session X2's real rows) and `test_prhead.py` (STOP-sentence lock). Same commands as section 2; wrapper printed `TREE_OK`; G1 ran alone; pytest 9.0.3, `python3` 3.14.5; the 3.11 venv is a fresh uv venv (Python 3.11.14, pytest 9.0.3) in the session scratchpad.

| # | Gate | Result on afb79956 | Verdict |
|---|---|---|---|
| G1 | full offline suite | `5706 passed, 3 skipped, 2 warnings, 10527 subtests passed in 990.55s` — the 3 recorded macOS skips; +4 against 902b1758 = two pass-2 helper tests, the carried-member mutant and the STOP-sentence mutant | PASS |
| G2 | the 5 CI-left-out ids | `5 passed, 10 subtests passed` | PASS |
| G3 | 66 `-k "DifferentialV215 or only_intended"` | `21 passed, 5191 deselected, 438 subtests passed` | PASS |
| G3 | 66 `test_closeout_fresh.py` | `90 passed, 2 skipped, 613 subtests passed` | PASS |
| G3 | 66 Finalize `-k only_intended` | `3 passed, 89 deselected, 397 subtests passed` | PASS |
| G3 | 67 | `18 passed, 161 deselected, 9 subtests passed` | PASS |
| G3 | 68 | `24 passed, 150 deselected, 25 subtests passed` | PASS |
| G3 | 69 | `24 passed, 41 deselected, 261 subtests passed` | PASS |
| G3 | 69 + hook `differ` | `13 passed, 100 deselected, 207 subtests passed` | PASS |
| G3 | 70 `listed_differences` | `3 passed, 110 deselected, 86 subtests passed` | PASS |
| G3 | 70 locks | `542 passed, 500 subtests passed` | PASS |
| G4 | scorer replay vs d5acc19 | exit 0; runs compared 170, runs differing 0, runs differing (allowed) 0, runs with unallowed differences 0 | PASS |
| G5 | stdlib gate | `41 shipped .py files; third-party imports: none`, exit 0 | PASS |
| G6 | validator, clean export of `afb79956` | `✔ These checks found nothing to report`, `✔ Validation passed`; `--json` success true, 0 errors, 0 warnings | PASS |
| G7 | hook matrix | Python 3.14.5: `104 passed, 115 deselected, 162 subtests passed`; Python 3.11.14 venv first on PATH: `104 passed, 115 deselected, 162 subtests passed`. Also `test_codex_line.py` on the 3.11 venv: `18 passed, 20 subtests passed` | PASS |
| G12 | CI on afb79956 | run 47892199618: offline (3.11) success, offline (3.14) success | PASS |

Intended behaviour change (refines row 71.16; not a 2.15.0 differential row): the joined counts of the generated Codex line include only this pass's Codex findings; a Codex finding carried from an earlier pass no longer counts (71-FIX8-REVIEW.md WR-01).

## 2g. Gates re-run on 36a937fd (71-12, 2026-12-09; owner rulings REV-9, REV-10)

Candidate `36a937fd0bf91826d11e284237384a1ad7f55042`, plugins tree `c042f644`. Shipped change since `afb79956`: `codex_line.py` matches a fresh Codex member on agent, file, line and title (score.py's `_member_ref` projection) instead of the whole record, accepts the envelope inputs the scorer accepts; one wording line in `30-codex-collect.md`; tests in `test_codex_line.py` and `test_prhead.py`. Same commands as section 2; `TREE_OK` before every run. G1 first ran in parallel with an independent reviewer whose temporary mutant file in `scripts/` vanished mid-copy (`FileNotFoundError: …/codex_line_mutant_10g1pn03.py`, 1 failed, 5708 passed): an interference, not a candidate failure; G1 was then re-run alone (below). G2–G7 ran after the reviewer finished.

| # | Gate | Result on 36a937fd | Verdict |
|---|---|---|---|
| G1 | full offline suite, run alone | `5709 passed, 3 skipped, 2 warnings, 10537 subtests passed in 1545.18s` — the 3 recorded macOS skips; +3 against afb79956 = `test_needs_verification_codex_counts`, `test_pass2_reported_again_counts`, `test_whole_record_match_trips` | PASS |
| G2 | the 5 CI-left-out ids | `5 passed, 10 subtests passed` | PASS |
| G3 | 66 `-k "DifferentialV215 or only_intended"` | `21 passed, 5194 deselected, 438 subtests passed` | PASS |
| G3 | 66 `test_closeout_fresh.py` | `90 passed, 2 skipped, 613 subtests passed` | PASS |
| G3 | 66 Finalize `-k only_intended` | `3 passed, 89 deselected, 397 subtests passed` | PASS |
| G3 | 67 | `18 passed, 161 deselected, 9 subtests passed` | PASS |
| G3 | 68 | `24 passed, 150 deselected, 25 subtests passed` | PASS |
| G3 | 69 | `24 passed, 41 deselected, 261 subtests passed` | PASS |
| G3 | 69 + hook `differ` | `13 passed, 100 deselected, 207 subtests passed` | PASS |
| G3 | 70 `listed_differences` | `3 passed, 110 deselected, 86 subtests passed` | PASS |
| G3 | 70 locks | `542 passed, 500 subtests passed` | PASS |
| G4 | scorer replay vs d5acc19 | exit 0; runs compared 170, runs differing 0, runs differing (allowed) 0, runs with unallowed differences 0 | PASS |
| G5 | stdlib gate | `41 shipped .py files; third-party imports: none`, exit 0 | PASS |
| G6 | validator, clean export of `36a937fd` | `✔ Validation passed`; `--json` success true, 0 errors, 0 warnings | PASS |
| G7 | hook matrix | Python 3.14.5 and the Python 3.11.14 venv: `104 passed, 115 deselected, 162 subtests passed` each. Also `test_codex_line.py` on the 3.11 venv: `21 passed, 28 subtests passed` | PASS |
| G12 | CI on 36a937fd | run 48463146808: offline (3.11) success, offline (3.14) success | PASS |

Intended behaviour change (refines row 71.16): fresh Codex identity is agent, file, line and title; known limit (REV-10): rare pass-2+ miscounts of the Codex line (71-FIX10-REVIEW.md WR-01).

## 3. Earlier differentials unchanged (Phases 66 to 70)

Run from `plugins/vibe-check/scripts` on C.

| Phase | Command | Result on C | Earlier record | Verdict |
|---|---|---|---|---|
| 66 | `pytest -q -p no:cacheprovider -k "DifferentialV215 or only_intended"` (whole folder) | `21 passed, 5127 deselected, 438 subtests passed` | 12 passed, 428 subtests (66-REPLAY, cb2da984); later phases added `only_intended` tests to their own files | PASS |
| 66 | `pytest -q -p no:cacheprovider test_closeout_fresh.py` | `90 passed, 2 skipped, 613 subtests passed` (2 skips: the macOS non-UTF-8 folder tests, both in G1's list) | — | PASS |
| 66 Finalize | `pytest -q -p no:cacheprovider test_closeout_fresh.py -k only_intended` | `3 passed, 89 deselected, 397 subtests passed` | same (67-, 68-, 70-REPLAY) | PASS |
| 67 | `pytest -q -p no:cacheprovider test_scope_trust.py test_scope_trust_prose.py -k "repro_999_27 or ancestor or only_intended"` | `18 passed, 161 deselected, 9 subtests passed` | 16 (`repro_999_27 or ancestor`) + 2 (`only_intended`) = 18 (67-REPLAY) | PASS |
| 68 | `pytest -q -p no:cacheprovider test_scope_bind_prose.py -k "repro_ or only_intended"` | `24 passed, 150 deselected, 25 subtests passed` | 17 (`repro_`, 68-REPLAY) + 7 (`only_intended`, 70-REPLAY) = 24 | PASS |
| 69 | `pytest -q -p no:cacheprovider test_helper_invocation_safe.py -k "Repro999_43 or InterpreterFacts or differ"` | `24 passed, 41 deselected, 285 subtests passed` | 15 (`Repro999_43 or InterpreterFacts`, 69-REPLAY) + 9 helper `differ` tests | PASS |
| 69 + hook | `pytest -q -p no:cacheprovider test_helper_invocation_safe.py test_hook_invocation_safe.py -k differ` | `13 passed, 100 deselected, 231 subtests passed` | 12 passed, 241 subtests (70-REPLAY) | PASS (see note) |
| 70 | `pytest -q -p no:cacheprovider test_helper_invocation_safe.py test_hook_invocation_safe.py -k listed_differences` | `3 passed, 110 deselected, 102 subtests passed` | 3 passed (70-REPLAY) | PASS |
| 70 locks | `pytest -q -p no:cacheprovider test_codex_fence_python.py test_codex_collect.py test_agent_prompts.py test_hook_invocation_safe.py test_public_claims.py test_readme_setup.py test_package_limits.py ../../../.github/scripts` | `537 passed, 496 subtests passed` | 456 passed, 409 subtests (70-REPLAY section 5); Phase 71 added hook, README and manifest locks to these files | PASS |

Note on the "69 + hook" row: one more passed test than at Phase 70. In `5853734d` (71-03) `HookDifferential` gained `test_mutant_always_block_entry_1_is_caught` and `test_target_does_not_differ_from_2_15_0`, and `test_listed_difference_non_utf8_locale` (present at the Phase 70 candidate e9f0007b) is now the `non-utf8-locale` subtest of `test_listed_differences_and_no_others`; net +1. Split on C: helper file `9 passed, 207 subtests`, hook file `4 passed, 24 subtests`. The subtest total moved with 71-03's re-baselined hook differential (two-entry form, listed names changed, section 5); subtests are not a pass count and are not compared.

**Stop rules checked:** no failed test; no skip outside the 3 recorded ones; replay 0 differing; no phase differential below its recorded passed count; validator results as expected (the v2.15 README_MISSING result is the owner-ruled 71-05 record). No `Gate failures` section.

## 4. Repairs: reproduction on 2.15.0 and regression on the candidate

Every run below was made on 2026-12-02 from `plugins/vibe-check/scripts` in the main checkout. Before each run, a wrapper checked `git diff --quiet "$C" -- . ':(exclude).planning'` (C read from 71-CANDIDATE.md) and printed `TREE_OK`. The run ids (R66 ... R71e) point to `### Runs`, which holds each command and its summary line as printed. One run covers every row of its phase: a grouped run passes only when every test it selects passes. Each old-side test materializes its files from `d5acc19` inside the test, so a passing old-side test means the 2.15.0 defect was reproduced.

Column meanings:
- **Reproduction:** the test whose 2.15.0 side shows the defect or the difference.
- **Regression:** the test that holds the repaired behaviour on C.
- **Control:** a case that must give the same result on 2.15.0 and on C.

Cell markers:
- **"old-text mutant":** the reproduction puts the 2.15.0 wording or rule back into the candidate text in memory and shows the lock trips. It does not execute d5acc19 files.
- **"n/a (...)":** the row is not a repair of 2.15.0 behaviour, for the reason given. These rows are listed in the reply that came with this draft.

### Phase 66 (Close out freshness)

| # | Repair | Id | Reproduction (fails on 2.15.0) | Regression (passes on C) | Control (passes on both) | Result line |
|---|---|---|---|---|---|---|
| 66.1 | Close out refuses a deferred or dismissed decision whose line, or a line next to it, was edited after the review. 2.15.0 wrote the card. | 999.40, FRESH-02 | `test_closeout_fresh.py::TestRepro999_40::test_repro_999_40_old_helper_writes_on_exact_and_nearby_edit`; the 2.15.0 side of `TestOnlyIntendedDifferences` (76 intended refusals) | `TestRepro999_40::test_repro_999_40_candidate_refuses_on_exact_and_nearby_edit`; `TestOnlyIntendedDifferences::test_only_intended_differences` | `TestOnlyIntendedDifferences` unchanged-variant runs byte-identical; `test_only_intended_scorer_byte_identical_to_d5acc19_or_listed` | R66: `52 passed, 2 skipped, 244 deselected, 519 subtests passed in 71.39s (0:01:11)` |
| 66.2 | Shape 1: a decision whose text moved after a deletion is re-asked, not kept. | 999.44 shape 1 | `test_decision_continuity.py::TestShape1DifferentialV215` (2.15.0 `relocate_decided` from d5acc19 is `current`/write on `shape1_kept`, `shape1_edited`, `no_evidence_shape1`, `no_evidence_shift`); `test_closeout_fresh.py::TestShape1Clearable::test_shape1_old_review_procedure_writes` | `TestShape1Clearable::test_shape1_refuse_review_reask_redecide_write`; `test_worktree_snap.py` `TestShape1ThroughFences*` | other `TestShape1DifferentialV215` scenarios byte-identical; `TestCollectDifferentialV215` (first two collect lines identical on 13 states) | R66 (as above) |
| 66.3 | Shape 2: the newest covering decision wins. | 999.44 shape 2 | `TestOnlyIntendedDifferences` `REPAIRED` entry `shape2:older_first:both` (2.15.0 side) | same entry (candidate side); `test_decision_continuity.py` `test_shape2_*_covering_order` | `test_shape2_single_cover_control_covering_order` | R66 (as above) |
| 66.4 | Non-ASCII file names are listed under their real names in the since-review ranges. 2.15.0 left them out. Owner: keep. | 66 review CR-01 (e3888c9c) | `test_worktree_snap.py::TestQuotedNamesDifferentialV215::test_non_ascii_name_intended_second_line_difference` (2.15.0 `{"src/a.py":[[2,3]]}`) | same test (candidate adds `café.py`); `TestQuotedNamesCR01` | `TestQuotedNamesDifferentialV215::test_still_quoted_name_first_two_lines_identical_third_empty` | R66 (as above) |
| 66.5 | Neighbour re-ask: a deferred or dismissed decision within 5 lines of a force-re-asked one is also re-asked. | 66 review WR-01 (owner-accepted) | n/a (not a repair: an owner-accepted over-ask, 66-REPLAY §6.4; on 2.15.0 the neighbour is kept, which is not a defect) | `test_decision_continuity.py::TestShape1DeletedOriginal::test_wr01_neighbour_of_forced_reask_is_reasked_owner_accepted`; mutants `test_mutant_moved_record_only_trips_the_neighbour_lock`, `test_mutant_a_never_forces_trips_the_neighbour_lock` | same lock: a decision 20 lines away is kept | R66 (as above) |
| 66.6 | Linux folder whose name is not valid UTF-8: Close out decodes git output with `os.fsdecode`, so it stays clearable. | 66 Linux CI fix (07df668d) | n/a (the defect was in Phase 66's new `closeout_fresh.py`, which is absent at d5acc19: `git cat-file -e d5acc19:plugins/vibe-check/scripts/closeout_fresh.py` fails) | `test_closeout_fresh.py::TestClearableNonUtf8Folder::test_non_utf8_folder_refuse_review_write`. It skips on macOS (R66, `:1638`). It ran on Linux in CI run 46813688655 on C, where the skip set equals the recorded 2 (section 2, G12). | `TestClearableNonUtf8Folder::test_non_utf8_folder_unchanged_writes` (skips on macOS `:1630`; ran in the same CI run) | R66 (as above); G12 |

### Phase 67 (trusted incremental scope; 67-REPLAY §5 items 1 to 9 and addendum item 10)

| # | Repair | Id | Reproduction (fails on 2.15.0) | Regression (passes on C) | Control (passes on both) | Result line |
|---|---|---|---|---|---|---|
| 67.1 | When no private copy is found, the step-2 bind does not trust the saved commit. It asks, or stops when the run is not interactive. | 999.27 | `test_scope_trust.py::Repro999_27::test_repro_999_27_old_head`, `::test_repro_999_27_old_committed_state` (literal d5acc19 binds the crafted sha and drops the committed change); `TestOnlyIntendedDifferences67` "no private copy" | `Repro999_27::test_repro_999_27_candidate_*`; `test_scope_trust_prose.py::Repro999_27Fences::*`; `StateProseLocks` prompt / no_wider locks; `Mutants`, `WiderMutants` | `Cr01Control` (`test_cr01_control_*`: every CR-01 bad value and the refusal reasons equal 2.15.0); `test_ancestor_check_accepts_the_crafted_value` | R67: `119 passed, 60 deselected, 117 subtests passed in 28.12s` |
| 67.2 | On a trusted resume the output gains one `SCOPE_BASIS=trusted` line; the bound sha and ranges are equal to 2.15.0. | 999.27 | `TestOnlyIntendedDifferences67` "trusted resume" (2.15.0 side, no extra line) | same entry; `LegitResume` (`legit_resume`), `LegitResumeChain` (`rerun_silent`) | ranges compared against the literal 2.15.0 range source (same entry) | R67 (as above) |
| 67.3 | Missing state file at the bind: same exit code and halt line; only the first stderr line differs. | 999.27 | `TestOnlyIntendedDifferences67` "missing state file" (2.15.0 side) | same entry | `Cr01Control::test_cr01_control_missing_state_file_halts_on_both_sides` | R67 (as above) |
| 67.4 | PR and range modes, pass 2 or later: no narrowing from saved state. | 999.27 | old-text mutant: `StateProseLocks::test_pr_range_not_narrowed_mutant` | `StateProseLocks` pr_range lock | `TestOnlyIntendedDifferences67` MUST NOT DIFFER cases | R67 (as above) |
| 67.5 | Every report shows one `Reviewed: ...` line; the step-4 stop names the compared range. | 999.27 | old-text mutant: `RenderRangeLine` mutants (`test_render_lock_mutant_*`); `StateProseLocks::test_range_line_stop_mutant*` | `RenderRangeLine`; `RangeLine` (`-k range_line`) | `TestOnlyIntendedDifferences67` MUST NOT DIFFER cases | R67 (as above) |
| 67.6 | Phase 4.5 runs `scope_trust.py record`, which writes only the private store. | 999.27 | old-text mutant: `PersistRecordFence::test_persist_record_mutant_fence_deleted` (the 2.15.0 form, no record fence) | `PersistRecordFence`; `WriteContract`; `WritesOnlyTheStore` (`contract`) | `WriteContract` spines | R67 (as above) |
| 67.7 | `diff_range` holds the canonical effective range; the schema is unchanged. | 999.27 | old-text mutant: `PersistDiffRange` mutants (`test_diff_range_mutant_*`) | `PersistDiffRange` | `PersistDiffRange::test_diff_range_schema_unchanged` (pass entry byte-identical to a2f86b71) | R67 (as above) |
| 67.8 | Existing tests whose expectation changed (67-REPLAY §5 item 8 table). | — | n/a (not a behaviour difference: test bookkeeping, each row named with its reason in 67-REPLAY) | — | — | — |
| 67.9 | Unchanged code (scorer, Finalize, CR-01 refusals, `FINALIZE_MODE=1` binds). | — | n/a (control row) | — | `TestOnlyIntendedDifferences67` MUST NOT DIFFER; `Cr01Control`; scorer replay 170/0 (section 1) | R67 (as above) |
| 67.10 | `scope_trust.py record --mode --expect`: records only after a default or GSD pass whose saved head is still HEAD. | 67 review CR-01, WR-01 | n/a (the defect was in Phase 67's new `scope_trust.py`, which is absent at d5acc19) | `TrustCore::test_record_refuses_missing_or_unknown_mode`, `::test_record_refuses_expect_other_than_saved`, `::test_record_refuses_bad_or_missing_expect`; `Mutants::test_mutant_r2_record_ignores_expect_breaks_expect_refusal`; `PersistRecordRoutes` | `LegitResume` (a legitimate default pass still records and resumes) | R67 (as above) |

### Phase 68 (phase and scope binding; 68-REPLAY §6 items 1 to 11)

| # | Repair | Id | Reproduction (fails on 2.15.0) | Regression (passes on C) | Control (passes on both) | Result line |
|---|---|---|---|---|---|---|
| 68.1 | GSD lookup stops on a duplicate name, an ambiguous prefix, a container name or not-found, instead of picking one silently. | 999.39 R1-R3 | `test_scope_bind_prose.py::Repro999_39::test_repro_sa01_duplicate_exact_old_picks_one`, `_container_ids_old_accepts`, `_container_prefix_old_resolves`, `_ambiguous_prefix_old_prints_no_list`; `OnlyIntendedLookup` 11 LISTED (2.15.0 side) | `LookupFence` (`fence_refuses`, `fence_lists`); `test_scope_bind.py -k "duplicate or prefix or container or not_found"` | `OnlyIntendedLookup` 8 MUST NOT DIFFER | R68: `239 passed, 472 deselected, 821 subtests passed in 123.54s (0:02:03)` |
| 68.2 | Typed text reaches a Bash call only through a quoted here-document. Line breaks stop the review. A silent check fence is a STOP. | 999.39 typed id, OQ-1 | `Repro999_39::test_repro_sa01_typed_id_payload_old_runs_it`; `TypedArguments::test_repro_typed_args_old_normalizer_runs_payload`, `::test_repro_typed_args_old_config_fence_runs_payload` | `-k typed_id`, `typed_args`, `line_break`, `heredoc_fence_lines`, `silent_fence` | `test_typed_args_parity_with_2_15_0` (61 rows x bash and zsh) | R68 (as above) |
| 68.3 | Range text is checked against an allowlist before any command. | 999.48 | `Repro999_48::test_repro_999_48_old_range_fence_runs_payload`, `::test_repro_999_48_old_collect_row_runs_payload` | `-k "range_allowlist or range_allowlist_fence or range_sites"` | `-k range_accepted` (an accepted range's diff unchanged) | R68 (as above) |
| 68.4 | The PR reference must be a number or a pull-request address. A number and the same repository's address are one target. | OQ-2 | `Repro999_48::test_repro_pr_ref_old_fences_run_payload` | `-k pr_ref` (both files); `test_refusal_never_fires_across_pr_forms` | accepted number and address rows in `-k pr_ref` | R68 (as above) |
| 68.5 | Saved progress carries its owner. Another target's progress is archived on review and refused at Close out. | 999.45 shapes 2-3, R9, wrong Close out | `ReproSharedState::test_repro_branch_collision_old_one_state_file`, `::test_repro_target_kinds_old_one_state_file`, `::test_repro_target_kinds_old_repo_branch_equals_phase_key`, `::test_repro_target_kinds_old_close_out_writes_from_another_reviews_state` | `-k "branch_collision or target_kinds or refusal_clears or refusal_names or test_target_ or write_site"`; `test_review_archive.py -k supersede` | same branch resumes (in `branch_collision`); `OnlyIntendedStateBinding` MUST NOT DIFFER (default, PR, range, GSD keys) | R68 (as above) |
| 68.6 | Saved progress with no recorded owner: a GSD phase file resumes; other kinds are archived or refused. | 999.45 | the same `ReproSharedState` old-side tests (2.15.0 resumes or closes any file at the key) | `-k legacy` (`LegacyState`, `AllNarrowCloseOut` legacy rows) | GSD file with a proven identity resumes (`LegacyState`) | R68 (as above) |
| 68.7 | Narrowed `--all`: each narrow has its own state file and selection. | 999.45 shape 1 | `ReproAllNarrow::test_repro_all_narrow_old_fresh_shell_one_key`, `::test_repro_all_narrow_old_selection_selects_whole_tree` | `-k all_narrow`; `OnlyIntendedStateBinding` "all narrowed" | `ReproAllNarrow::test_repro_all_narrow_old_same_shell_control_three_keys` | R68 (as above) |
| 68.7a | The whole-tree `--all` key uses `:whole-tree`, which no narrow can equal. | 68 review WR-03 | `OnlyIntendedStateBinding` "all whole tree" (2.15.0 hashes `whole-tree`, the same key a narrow named `whole-tree` binds) | `WholeTreeKey`; `AllNarrow::test_all_narrow_whole_tree_key_differs_from_2_15_0_as_listed`; token-line mutant | `WholeTreeKey::test_old_whole_tree_file_at_the_old_key_is_never_resumed` | R68 (as above) |
| 68.7b | Phase lookup refuses an unprintable unique match. | 68 review WR-04 | n/a (the defect was in Phase 68's new `scope_bind.py`, which is absent at d5acc19) | `test_scope_bind.py::PhaseUnprintable` (`unprintable`); `Mutants::test_mutant_unprintable_match_returned_trips`; `LookupFence::test_trailing_line_break_folder_refused_through_the_fence` | `OnlyIntendedLookup` MUST NOT DIFFER (printable unique matches) | R68 (as above) |
| 68.8 | Wording: isolation sentence, typed-line re-entry (WR-01), README branch and upgrade notes (WR-02, IN-03). | 68 review WR-01, WR-02, IN-03, IN-07 | old-text mutant: `test_mutant_wr01_old_sentence_restored_trips`; `ReadmeChangesBlock` mutants | `Wr01Lock`; `TypedArgumentsReentry`; `ReadmeChangesBlock` (`-k "Wr01 or Reentry or Readme"`) | — (text) | R68 (as above) |
| 68.9 | Schema: `future-schema.json` accepts the optional root key `target`. | 999.45 | n/a (additive schema key; no 2.15.0 defect) | `test_state_shape.py`, `test_carry_state.py -k "target or phase68"` | `archive-compat-schema.json` byte-identical (68-REPLAY §1); `PersistDiffRange::test_diff_range_schema_unchanged` (R67) | R68 (as above) |
| 68.10 | Existing tests whose needle, runner or pin changed. | — | n/a (test bookkeeping, 68-REPLAY §6 item 10) | — | — | — |
| 68.11 | Unchanged code (scorer, Finalize, Phase 67 bind, default/PR/range/GSD keys, unique lookups, `SCOPE_ARGS` parity, accepted range diff). | — | n/a (control row) | — | the MUST NOT DIFFER cells named above; section 3 Phase 66/67 rows | R68 (as above) |

### Phase 69 (safe helper invocation; 69-REPLAY §7 entries 1 to 10)

| # | Repair | Id | Reproduction (fails on 2.15.0) | Regression (passes on C) | Control (passes on both) | Result line |
|---|---|---|---|---|---|---|
| 69.1 | Helpers and the hook ignore `PYTHON*` startup variables and the user site folder. | 999.43 R1, R4, D-01 | `test_helper_invocation_safe.py::Repro999_43::test_repro_r1_statepath_fence_runs_sitecustomize`, `::test_user_site_marker_is_reachable_on_this_interpreter`, `::test_repro_r4_hook_argv_runs_sitecustomize`; `CleanEnvDifferential` ids `planted-pythonpath-sitecustomize`, `fake-home-user-site`; `HookDifferential` `startup-code` | `Planted`, `EveryCallCarriesFlags`, `FlagMutants`, `HookPlanted`, `HookFlags` | `Repro999_43::test_control_c1_statepath_fence_with_flags_runs_nothing`, `test_control_c1_hook_argv_with_flags_runs_nothing`; `CleanEnvDifferential::test_must_not_differ_from_2_15_0` | R69: `105 passed, 197 deselected, 1555 subtests passed in 143.21s (0:02:23)`; R70b: `5 passed, 60 deselected, 79 subtests passed in 55.68s` |
| 69.2 | A `$VC_ROOT` call with an empty or stale root gets Python's refusal with no repository startup code first. | 999.43, HELP-02 | `CleanEnvDifferential` id `empty-root-sitecustomize-before-refusal` (2.15.0 side) | `TierA::test_empty_root_refuses_in_the_same_call`, `::test_stale_root_refuses_in_the_same_call`, `::test_selector_is_the_table` | `CleanEnvDifferential::test_must_not_differ_from_2_15_0` | R69, R70b (as above) |
| 69.3 | The five prose guard commands refuse an unusable `$GUARD_PY`. | 999.43 R3 | `Repro999_43::test_repro_r3_empty_guard_path_approves`; `BoundVarDifferential` `guard-prose-*` | `BoundVarBehavior`; `BoundVarMutants` | `BoundVarDifferential::test_must_not_differ_from_2_15_0` (usable paths, 11 sites) | R69 (as above) |
| 69.4 | Guard fences refuse a directory or missing `$GUARD_PY`. | 999.43 R3b | `Repro999_43::test_repro_r3b_directory_guard_path_passes_the_dash_n_check`; `guard-fence-*` | `BoundVarMutants::test_dash_n_mutant_lets_a_directory_run`; `BoundVarBehavior` | `fix.md` step-0 fence must-not-differ cells (see section 6) | R69 (as above) |
| 69.5 | The scorer halts inside the invocation on an unusable `$SCORE_PY`. | 999.43 R2 | `Repro999_43::test_repro_r2_empty_score_path_runs_main`; `score-*` | `BoundVarBehavior` (score rows) | `BoundVarDifferential::test_must_not_differ_from_2_15_0` | R69 (as above) |
| 69.6 | Config: an unusable `$CONFIG_PY` gives one notice and defaults. | 999.43, D-05 | `Repro999_43::test_old_config_empty_arm_prints_nothing`; `config-*` | `BoundVarBehavior` (config rows); `ConfigProse` | `BoundVarDifferential::test_must_not_differ_from_2_15_0` | R69 (as above) |
| 69.7 | Hook with a missing script prints the vibe-check recovery line. | 999.43 R5 | `Repro999_43::test_repro_r5_hook_missing_script_message_is_pythons`; `HookDifferential` `missing-script-message` (old rc 2, Python's line) | `test_hook_invocation_safe.py::HookMissing::test_one_broken_script_blocks_with_recovery`, `::test_plugin_root_empty_or_absent_blocks` | `HookDifferential::test_must_not_differ_from_2_15_0` (28 cases) | R69; R71a: `51 passed, 168 deselected, 105 subtests passed in 73.82s (0:01:13)` |
| 69.8 | Hook with `python3` missing: Phase 69 notice. | 69 entry 8 | superseded in Phase 71 by `python3-missing-blocked` (row 71.4) | — | — | see 71.4 |
| 69.9 | Sentences added for helper fences that print nothing. | 69-05, D-06 | old-text mutant: `test_helper_consumers.py::D06NoBranch::test_mutant_removing_each_sentence_trips` | `D06NoBranch::test_every_silent_fence_has_its_stated_outcome`, `::test_stop_line_sentence_triggers_on_the_result_line_only` | `D06Branching::test_a_helper_that_cannot_run_is_never_reported_done`; `D06Safety` | R69 (as above) |
| 69.10 | The hook runs in Python UTF-8 mode (`-X utf8`). | 69 review CR-01 | `HookDifferential` subtest `non-utf8-locale` (2.15.0 under `ja_JP.eucJP` allows a review agent's non-ASCII `git stash pop`, rc 0). The locale is installed here: R71a and R69 list no skip. | `HookLocale::test_review_agent_non_ascii_mutation_is_blocked`, `::test_mutant_without_utf8_mode_allows`; `TestHooksJson` static checks | `HookLocale::test_controls` | R69, R71a (as above) |

### Phase 70 (submission packaging and truthful claims; 70-REPLAY §4 rows 1 to 12)

| # | Repair | Id | Reproduction (fails on 2.15.0) | Regression (passes on C) | Control (passes on both) | Result line |
|---|---|---|---|---|---|---|
| 70.1 | Codex collect fence translates a valid payload below Python 3.14. | 70-02 | `CleanEnvDifferential::test_listed_differences_and_no_others` id `codex-fence-indent-below-3.14` (2.15.0 prints `__CODEX_UNTRANSLATABLE__` below 3.14). The difference appears only below 3.14. Locally (3.14.5) the test runs its 3.14 equal arm. The below-3.14 arm ran in CI `offline (3.11)` on C (G12). | `test_codex_fence_python.py::FencePrograms::test_every_program_compiles_in_both_copy_forms`, `FenceRuns::test_collect_fence_translates_on_the_path_interpreter`, `test_mutant_without_the_guard_line` | `CleanEnvDifferential::test_must_not_differ_from_2_15_0` (version-aware) | R70a: `537 passed, 496 subtests passed in 99.50s (0:01:39)`; R70b (as above); G12 |
| 70.2 | Codex label "Codex (configured default)", no `--model`. | 70-03 | old-text mutant: `test_agent_prompts.py` `test_label_regressions_trip` (GPT-5-codex restored), `test_model_override_regressions_trip` | `test_label_is_configured_default`, `test_no_model_override` | — (text) | R70a (as above) |
| 70.3 + 70.11 | A launched but unusable Codex pass prints `✗ Codex failed: <what happened>` with no reason-code suffix (SA-01). `⊘ Codex skipped` is kept for passes never launched. Saved entry unchanged. | 70-03, 70-11 SA-01 | old-text mutant: `test_outcome_regressions_trip`, `test_failed_line_code_suffix_trips` | `test_codex_collect.py::TestCodexCollectExecutable::test_abnormal_exit_is_a_failed_pass`; `test_outcome_forms_hold`, `test_failed_line_has_no_code_suffix` | saved entry status `skipped`, reason `timeout` (same tests) | R70a (as above) |
| 70.4 | A 0-byte `gitguard.py` blocks the call. | 70-04 D-14b | `HookDifferential` subtest `empty-script-blocked` (literal d5acc19, rc 0) | same subtest (candidate blocked, recovery line); `HookFailClosed::test_live_hook_blocks_every_case_but_one` | `HookDifferential::test_must_not_differ_from_2_15_0` | R71a (as above) |
| 70.5 | `hooks.json` description qualified. Rewritten again in Phase 71 (`DESCRIPTION_CANNOT_START`). | 70-04 D-14d, 71-03 | old-text mutant: `test_gitguard.py::TestHooksJson::test_phase70_text_is_rejected`, `::test_description_mutants_trip` | `TestHooksJson::test_description_scopes_the_hook` | — (text) | R71a (as above) |
| 70.6 | No dollar figures in the `--all` estimate, cost notes or architecture doc. | 70-06 | old-text mutant: `test_public_claims.py` `TestEstimateGate::test_rough_cost_restored`, `TestMoneyMutants::test_each_mutant_is_reported` | `TestEstimateGate::test_live_gate`, `TestCostNote::test_live_cost_note`, `TestShippedText::test_no_money_claims` | — (text) | R70a (as above) |
| 70.7 | Root README claims (v2.11 readings, size disclaimer, usage, Codex label, model families). | 70-07 | old-text mutant: `TestReadmeClaims::test_dollar_range_restored_in_usage_paragraph` and the per-clause mutants | `TestReadmeClaims::test_live_readme_holds_every_claim` | — (text) | R70a (as above) |
| 70.8 | Standalone plugin README and the shared setup section. | 70-08 | Validator on the `v2.15` export: `README.md: README missing (README_MISSING)` (section 2, G6) | `test_readme_setup.py` (`Parity`, `PluginReadme`, `PythonMissing`, `TestedVersions`, ...); validator on C: no finding (G6) | `Parity::test_live_setup_sections_are_identical` | R70a (as above); G6 |
| 70.9 | Test-file split and size lock. | 70-01 | n/a (no behaviour change: node-ID compare in 70-01-SUMMARY) | `test_package_limits.py` | — | R70a (as above) |
| 70.10 | CI matrix 3.11 + 3.14 with a skip set per version. | 70-05, 70-09 | n/a (CI structure, not plugin behaviour) | `.github/scripts/test_workflow_shape.py::TestWorkflowText::test_matrix`; `test_left_out_guard.py::TestPerVersionSkipList`, `TestPinnedSkipList311` | — | R70a (as above); G12 |
| 70.12 | The hook refused a relative script path (SA-02). | 70-11 SA-02 | superseded under D-20: removed in Phase 71; the relative path now equals 2.15.0 (row 71.7) | — | — | see 71.7 |

### Phase 71 (release gate)

| # | Repair | Id | Reproduction (fails on 2.15.0) | Regression (passes on C) | Control (passes on both) | Result line |
|---|---|---|---|---|---|---|
| 71.1 | Hook form passes the portal's static rule (two exec-form entries, no inline program). | D-15 | The Phase 70 entry on main (`3400e72c`) reports `['extra variable', 'inline program', 'wildcard']` (R71e); `test_gitguard.py::TestHooksJson::test_portal_rule_on_known_forms` | the same test (target clean); `TestHooksJson::test_live_file_is_the_target_text`; R71e `live hooks.json == TARGET_HOOKS_JSON: True`, `portal_rule_problems(live hooks.json): []`; `test_portal_rule_mutants` | `portal_rule_problems(d5acc19 hooks.json): []` (R71e and the same test) | R71a (as above); R71e |
| 71.2 | A script replaced by a directory blocks the call. | D-19 (`directory-blocked`) | `HookDifferential` subtest `directory-blocked` (literal d5acc19: exit 1, not blocked) | same subtest (candidate exits `[1, 2]`, blocked); `HookFailClosed::test_live_hook_blocks_every_case_but_one` | `HookDifferential::test_must_not_differ_from_2_15_0` | R71a (as above) |
| 71.3 | Hook timeout (10 s) blocks the call. Offline model of `onFailure`; observed live in session H. | D-19 (`timeout-blocked`) | `HookDifferential` subtest `timeout-blocked` (2.15.0 timed out, not blocked) | same subtest (both candidate entries time out and block under the field) | `HookHarness::test_start_outcome_reports_a_timeout`, `::test_control_always_allow_stays_fail_open` | R71a (as above) |
| 71.4 | `python3` missing blocks every matched call. Offline model of `onFailure`; observed live in session P. | D-19 (`python3-missing-blocked`) | `HookDifferential` subtest `python3-missing-blocked` (2.15.0 cannot start, not blocked) | same subtest; `HookResidual::test_python3_missing_blocks` | `HookHarness::test_exit_two_blocks_and_exit_zero_never_does` | R71a (as above) |
| 71.5 | A 0-byte script blocks the call under the two-entry form. | D-14b carried, D-19 (`empty-script-blocked`) | `HookDifferential` subtest `empty-script-blocked` (literal d5acc19 rc 0, allowed) | same subtest; `HookMissing::test_one_broken_script_blocks_with_recovery`; `HookEntryCheck` | `HookFailClosed::test_live_all_empty_is_the_one_known_limit` (both scripts 0 bytes: not blocked, the recorded limit) | R71a (as above) |
| 71.6 | With the scripts present, the 28 valid-script cases equal 2.15.0. | D-15 | n/a (control row) | `HookValidScript::test_live_hook_runs_a_valid_script` | `HookDifferential::test_must_not_differ_from_2_15_0`, `::test_target_does_not_differ_from_2_15_0`; mutant `test_mutant_always_block_entry_1_is_caught` | R71a (as above) |
| 71.7 | Relative or unexpanded plugin root runs the planted repository script, as in 2.15.0. This reverses SA-02. | D-20 | n/a (not a repair: equal to 2.15.0 by owner ruling) | `HookRelativePath::test_planted_script_runs_as_in_2_15_0` | `HookRelativePath::test_nothing_planted_blocks_on_both_sides` | R71a (as above) |
| 71.8 | `network.hosts` declares `api.github.com`. | D-13 | G6 v2.15 export: `/hosts/declared {"plugin": false, "servers": []}`, `Hosts not declared: list what these parts reach under "network.hosts" in plugin.json` | G6 C export: `/hosts/declared {"plugin": true, "servers": []}`, `/hosts/named[0]/host "api.github.com"`; `test_package_limits.py::TestLiveManifest::test_live_manifest_has_no_problems`; `test_readme_setup.py::Hosts` | `Hosts not read for: hooks (1), commands (2)` printed for both exports (G6) | G6 (section 2); R71d: `50 passed, 58 deselected, 50 subtests passed in 0.13s` |
| 71.9 | Listing icon added (1024 x 1024 PNG). | D-14 | G6 v2.15 export: `/directory/findings[1]/code "ICON_MISSING"` | G6 C export: `✔ These checks found nothing to report`; `TestLiveManifest::test_live_icon_is_a_valid_png`; `TestPng` | — (validator profile identical) | G6; R71d (as above) |
| 71.10 | Both READMEs name every tested hook case and the one unblocked case. The Phase 70 wording is gone. | D-12 | old-text mutant: `test_readme_setup.py::TestedCases::test_phase70_sentence_restored_mutant` (Phase 70 sentence back gives `tested case not named: 10 seconds`, `both-empty limit not stated`, `Phase 70 wording present: ...`) | `TestedCases::test_tested_cases_live_readmes_name_every_case`; `HookDoc::test_hook_doc_live_readme_matches_live_hooks_json`; `KnownLimits` | `Parity::test_live_setup_sections_are_identical` | R71d (as above) |
| 71.11 | Version 2.16.0. | release | R71e: `d5acc19 plugin.json version: 2.15.0` | R71e: `0842472a... plugin.json version: 2.16.0`; `TestManifest::test_version_not_2_16_0`, `TestLiveManifest::test_live_manifest_has_no_problems` | — | R71e; R71d (as above) |
| 71.12 | A review agent's call whose hook input is too deeply nested is judged by its top-level fields and blocked. Before the fix it was an explicit allow. | 71-07 WR-01 | `HookDifferential::test_listed_differences_and_no_others` subtest "review agent push, deep nesting" (literal d5acc19 exits 1, non-blocking); `HookExitCodes::test_old_hook_exit_1_set_is_listed` | `HookExitCodes::test_review_agent_deep_payload_blocked` (spaced and compact JSON), `::test_deep_top_level_field_keeps_the_normal_verdict`, `::test_brackets_in_strings_inside_the_deep_value`, `::test_odd_payloads_exit_0_or_2`; mutants `test_mutant_shallow_read_removed_allows`, `test_mutant_string_skip_removed`, `test_mutant_recursion_guard_removed` | `HookExitCodes::test_deep_payloads_not_from_review_agents_allowed` (C allows main session, `agent_id` null, fix agent, other plugin. On 2.15.0 a too-deep payload exits 1, a non-blocking allow, per `test_old_hook_exit_1_set_is_listed`.) | R71b: `10 passed, 38 deselected, 26 subtests passed in 11.27s` |
| 71.13 | Both hook texts say the timeout and missing-Python rows need Claude Code 2.1.295 or later. | 71-07 WR-02 | n/a on 2.15.0: 2.15.0 makes no hook-timeout claim (R71e `d5acc19 README.md HOOK_VERSION_SENTENCE count: 0`; no plugin README). Shown on the pre-fix candidate instead: R71e `6a50a02b README.md HOOK_VERSION_SENTENCE count: 0`, `6a50a02b plugins/vibe-check/README.md HOOK_VERSION_SENTENCE count: 0` | `test_readme_setup.py::TestedCases::test_hook_version_sentence_in_both_readmes`; R71e `0842472a README.md HOOK_VERSION_SENTENCE count: 1`, `0842472a plugins/vibe-check/README.md HOOK_VERSION_SENTENCE count: 1` | R71e on 6a50a02b and C: `parity_problems: [] \| older_version_problems(root, plugin): [] []` | R71c: `1 passed, 87 deselected, 2 subtests passed in 0.01s`; R71e |
| 71.14 | A file's HEAD blob and its two cleanliness checks are read by one helper (`headblob.py`) that validates the name before any git read; the four instruction sites call it with a fail-closed fallback instead of telling the model to compose `guard.py` and three git reads. | 71-09 L69-3-G | old-text: `test_headblob.py::site_problems` run on the four d5acc19 site texts (R71f): `05-state.md` and `50-fix-loop.md` still hold `"$GUARD_PY"`, `rev-parse "HEAD:`, `git diff --quiet HEAD --`, `git diff --cached --quiet --`; `20-dispatch.md` holds `rev-parse "HEAD:`; all four have 0 helper fences. The live miss (guard skipped, reads run) was observed on candidate `b8a09096`, whose four site texts carry the same composed reads as 2.15.0 (Phase 69 only prefixed `python3 -E -s`). | `test_headblob.py` (`ValidPath`, `RejectedNames`, `BadInput`, `MissingHelper`, `SiteProse`); `site_problems` on C: `[]` for all four sites (R71f); mutants `Mutants::test_each_mutant_trips_the_rejected_name_lock`, `SiteProse::test_prose_mutants` | `SubfolderParity::test_same_answers_as_finalize_inputs` (valid names give the same blob and cleanliness answers as the 2.15.0 composed reads) | R71f: `54 passed, 111 subtests passed` (three files); `9 passed, 11 deselected, 41 subtests passed` (`SiteProse or RejectedNames or MissingHelper`) |
| 71.15 | A PR review runs only on the PR's head commit: `prhead.py` in the PR-head fence stops every pass (pass 1 included) before the snapshot unless HEAD equals the PR head; saved progress unchanged. | 71-10 PR-CARRY-FIX, PR-CARRY-SCOPE | executed on 2.15.0 (R71f): the PR-CARRY pass-2 envelopes (`~/.b3/live71-prcarry-repro-1796255807/inputs/`, built by 30-collect-score.md step 0, whose text is identical in d5acc19) through d5acc19's `score.py`: HEAD read from `main` gives `findings: []`, `fixed_since_last: 5` (the real path traversal leaves the open list); from the PR head `notes.py:13 persisted`; both outputs byte-identical to the candidate run in 71-LIVE.md `### PR-CARRY offline reproduction`. d5acc19 `00-scope.md` has no PR-head check (`prhead.py` absent). Pre-existing since `e8950612` (v2.10 Phase 40). | `test_prhead.py` (`Helper`, `Mutants`, `Fence`, `Reproduced`, `Prose`); `Reproduced` stops from `main` on pass 1 and pass 2 with the state byte-identical, and passes on the PR head with the finding `persisted`; `test_worktree_snap.py` PR route `assert_p0_stops` | `Fence` matching-head case prints `PR_HEAD_CHECK=match` and the snapshot line; R71f: the PR-head envelope scores the same on d5acc19 and C | R71f: `54 passed, 111 subtests passed` (three files); `3 passed, 16 deselected, 4 subtests passed` (`Reproduced`) |
| 71.16 | The Codex outcome line is generated by `codex_line.py` inside the score fence and rendered as `{{CODEX_LINE}}` under the range line; the model never composes it. | 71-10 X-LINE | old-text: `test_codex_line.py` `fence_problems` / `render_problems` / `collect_problems` on the d5acc19 texts (R71f): `0 fences call codex_line.py`, `{{CODEX_LINE}} not under every {{RANGE_LINE}} (0 of 0)`, collect prose lacks `codex_line.py` and `Never print or compose it by hand`, spine still prints the off line by hand. In 2.15.0 the line is prose the model composes (`30-codex-collect.md` step 5). The missing line itself was observed live on candidate `1a3cf2bf` (session X); 2.15.0 has the same prose-only mechanism, but the miss was not observed on 2.15.0. The four `✗ Codex failed:` texts are Phase 70 additions (row 70.3), not 2.15.0 text. | `test_codex_line.py` (`Helper` pinned answers and session X rows, `Mutants`, `Fence`, `Prose`); the three problem functions give `[]` on C (R71f); `test_helper_consumers.py::D06Safety::test_missing_codex_line_keeps_the_scorer_result` | `/review` prints `CODEX_LINE=` (empty) and no line, as on 2.15.0 (`Fence::test_other_outcomes_and_review`; live L70-2 review-codex-line); scorer output unchanged (G4 replay 170/0 on 902b1758) | R71f: `54 passed, 111 subtests passed` (three files); `9 passed, 6 deselected, 6 subtests passed` (`Prose or Helper`) |

### Runs

Each command ran from `plugins/vibe-check/scripts` (R71e partly from the repository root). R66 to R68 ran at the same time, and so did R69, R70a, R70b and R71a; their wall times overlap. Every run printed `TREE_OK` first and ended `rc 0`.

```
== R66
pytest -q -p no:cacheprovider -rs test_closeout_fresh.py test_decision_continuity.py test_worktree_snap.py -k "Repro999_40 or only_intended or DifferentialV215 or Shape1 or wr01 or QuotedNames or NonUtf8Folder or Shape3Untracked or shape2"
SKIPPED [1] test_closeout_fresh.py:1638: this filesystem refuses a non-UTF-8 folder name (OSError)
SKIPPED [1] test_closeout_fresh.py:1630: this filesystem refuses a non-UTF-8 folder name (OSError)
52 passed, 2 skipped, 244 deselected, 519 subtests passed in 71.39s (0:01:11)

== R67
pytest -q -p no:cacheprovider -rs test_scope_trust.py test_scope_trust_prose.py -k "repro_999_27 or ancestor or only_intended or cr01_control or legit_resume or rerun_silent or StateProseLocks or RenderRangeLine or range_line or PersistRecordFence or PersistRecordRoutes or WriteContract or PersistDiffRange or record_refuses or Mutants or no_wider"
119 passed, 60 deselected, 117 subtests passed in 28.12s

== R68
pytest -q -p no:cacheprovider -rs test_scope_bind.py test_scope_bind_prose.py test_review_archive.py test_state_shape.py test_carry_state.py -k "repro_ or only_intended or fence_refuses or fence_lists or container or prefix or not_found or duplicate or typed_id or range_allowlist or range_accepted or range_sites or typed_args or line_break or pr_ref or all_narrow or branch_collision or target_kinds or legacy or refusal_clears or refusal_names or refusal_never or WholeTreeKey or unprintable or heredoc_fence_lines or silent_fence or Wr01 or Reentry or Readme or supersede or test_target_ or write_site or phase68"
239 passed, 472 deselected, 821 subtests passed in 123.54s (0:02:03)

== R69
pytest -q -p no:cacheprovider -rs test_helper_invocation_safe.py test_hook_invocation_safe.py test_helper_consumers.py test_gitguard.py -k "Repro999_43 or InterpreterFacts or differ or Planted or EveryCallCarriesFlags or FlagMutants or TierA or BoundVar or ConfigProse or HookMissing or HookLocale or HookFlags or D06 or Inventory or HooksJson or Readme"
105 passed, 197 deselected, 1555 subtests passed in 143.21s (0:02:23)

== R70a (the 70-REPLAY section 5 lock run, as in section 3 "70 locks")
pytest -q -p no:cacheprovider -rs test_codex_fence_python.py test_codex_collect.py test_agent_prompts.py test_hook_invocation_safe.py test_public_claims.py test_readme_setup.py test_package_limits.py ../../../.github/scripts
537 passed, 496 subtests passed in 99.50s (0:01:39)

== R70b
pytest -q -p no:cacheprovider -rs test_helper_invocation_safe.py -k "CleanEnvDifferential"
5 passed, 60 deselected, 79 subtests passed in 55.68s

== R71a
pytest -q -p no:cacheprovider -rs test_hook_invocation_safe.py test_gitguard.py -k "HookDifferential or HookExitCodes or HookFailClosed or HookValidScript or HookRelativePath or HookResidual or HookMissing or HookEntryCheck or HookHarness or portal_rule or HooksJson"
51 passed, 168 deselected, 105 subtests passed in 73.82s (0:01:13)

== R71b (WR-01)
pytest -q -p no:cacheprovider -rs test_hook_invocation_safe.py -k "test_listed_differences_and_no_others or test_old_hook_exit_1_set_is_listed or test_odd_payloads_exit_0_or_2 or deep_payload or deep_top_level or brackets_in_strings or mutant_shallow or mutant_string_skip or mutant_recursion"
10 passed, 38 deselected, 26 subtests passed in 11.27s

== R71c (WR-02)
pytest -q -p no:cacheprovider -rs test_readme_setup.py -k hook_version_sentence
1 passed, 87 deselected, 2 subtests passed in 0.01s

== R71d (manifest, icon, README)
pytest -q -p no:cacheprovider -rs test_package_limits.py test_readme_setup.py -k "Manifest or TestedCases or HookDoc or KnownLimits or host or OlderVersions or Png or Parity"
50 passed, 58 deselected, 50 subtests passed in 0.13s

== R71e (three commands: plugin.json version via git show + python3 -I; portal_rule_problems, HOOK_VERSION_SENTENCE counts, parity_problems and older_version_problems via the test modules under python3 -I on git show texts; git cat-file -e per file at d5acc19)
d5acc19 plugin.json version: 2.15.0 | icon: None | network: None
0842472a0def816c8be22111e2c178e24b7ac088 plugin.json version: 2.16.0 | icon: ./.claude-plugin/icon.png | network: {'hosts': ['api.github.com']}
portal_rule_problems(d5acc19 hooks.json): []
portal_rule_problems(3400e72c hooks.json): ['extra variable', 'inline program', 'wildcard']
portal_rule_problems(TARGET_HOOKS_JSON): []
live hooks.json == TARGET_HOOKS_JSON: True
portal_rule_problems(live hooks.json): []
d5acc19 README.md HOOK_VERSION_SENTENCE count: 0
d5acc19 plugins/vibe-check/README.md absent
6a50a02b README.md HOOK_VERSION_SENTENCE count: 0
6a50a02b plugins/vibe-check/README.md HOOK_VERSION_SENTENCE count: 0
0842472a README.md HOOK_VERSION_SENTENCE count: 1
0842472a plugins/vibe-check/README.md HOOK_VERSION_SENTENCE count: 1
HOOK_VERSION_SENTENCE = 'Blocking when the hook takes longer than 10 seconds or Python 3 is missing needs Claude Code 2.1.295 or later.'
6a50a02b parity_problems: [] | older_version_problems(root, plugin): [] []
0842472a parity_problems: [] | older_version_problems(root, plugin): [] []
scope_trust.py at d5acc19: absent
scope_bind.py at d5acc19: absent
gitguard_entry.py at d5acc19: absent
fatal: path 'plugins/vibe-check/scripts/closeout_fresh.py' exists on disk, but not in 'd5acc19'
```

The validator lines cited in rows 70.8, 71.8 and 71.9 are the G6 raw lines in section 2; they were not re-run for this section.

R71f ran on 2026-12-07 (71-12) in the main checkout on `feat/v2.16-phase-71`, tree equal to the then candidate `902b1758` (`TREE_OK`), pytest 9.0.3, `python3` 3.14.5. On `afb79956` the same three files give `58 passed, 115 subtests passed` (the four REV-678 tests added). The 2.15.0 side reads d5acc19 with `git show` / `git archive`; nothing of 2.15.0 is installed.

```
== R71f (from plugins/vibe-check/scripts)
pytest -q test_headblob.py test_prhead.py test_codex_line.py
54 passed, 111 subtests passed in 21.18s
pytest -q test_headblob.py -k "SiteProse or RejectedNames or MissingHelper"
9 passed, 11 deselected, 41 subtests passed in 2.62s
pytest -q test_prhead.py -k "Reproduced"
3 passed, 16 deselected, 4 subtests passed in 1.03s
pytest -q test_codex_line.py -k "Prose or Helper"
9 passed, 6 deselected, 6 subtests passed in 2.10s
# the tests' own problem functions applied to the d5acc19 texts (git show d5acc19:plugins/vibe-check/<rel>) and to C
2.15.0 phases/review/05-state.md -> ['0 helper fences (want 1)', 'still holds \'"$GUARD_PY"\'', 'still holds \'rev-parse "HEAD:\'', "still holds 'git diff --quiet HEAD --'", "still holds 'git diff --cached --quiet --'", 'does not name headblob.py']
2.15.0 phases/review/20-dispatch.md -> ['0 helper fences (want 1)', 'still holds \'rev-parse "HEAD:\'', 'does not name headblob.py']
2.15.0 phases/review/30-collect-score.md -> ['0 helper fences (want 1)', 'does not name headblob.py']
2.15.0 phases/review/50-fix-loop.md -> ['0 helper fences (want 1)', 'still holds \'"$GUARD_PY"\'', 'still holds \'rev-parse "HEAD:\'', "still holds 'git diff --quiet HEAD --'", "still holds 'git diff --cached --quiet --'", 'does not name headblob.py']
C (all four sites) -> []
2.15.0 codex fence -> ['0 fences call codex_line.py (want 1)']
2.15.0 codex render -> ['{{CODEX_LINE}} not under every {{RANGE_LINE}} (0 of 0)', "render prose lacks 'CODEX_LINE='", "render prose lacks 'Codex: status line could not be generated'", "render prose lacks 'never compose'"]
2.15.0 codex collect -> ["collect prose lacks 'codex_line.py'", "collect prose lacks 'CODEX_LINE='", "collect prose lacks 'Never print or compose it by hand'", (four Phase 70 failed texts absent), 'spine still prints the off line by hand', 'spine does not name codex_line.py']
C fence / render / collect -> [] [] []
# PR-CARRY envelopes through d5acc19 score.py (git archive d5acc19 plugins/vibe-check/scripts; python3 -E -s -I score.py < envelope)
2.15.0 main findings: [] fixed_since_last: 5
   equal to candidate output: True
2.15.0 prhead findings: [('notes.py', 13, 'persisted', 'high')] fixed_since_last: 0
   equal to candidate output: True
```

## 5. Intended differences from 2.15.0 (complete list)

This is the union of the intended-difference lists of Phases 66 to 70, as changed by Phase 71. Each list is enforced in both directions by its test: a listed case that stops differing fails, and an unlisted case that starts differing fails. Every one of those tests passed on C (section 3; section 4 runs).

### Hook (`test_hook_invocation_safe.py`)

`LISTED_DIFFERENCES` is built in two steps:
1. A base tuple of seven names.
2. `LISTED_DIFFERENCES += ODD_PAYLOAD_DIFFERENCES`, where `ODD_PAYLOAD_DIFFERENCES = ("deep nesting", "review agent push, deep nesting")`.

`HookDifferential::test_listed_differences_and_no_others` asserts the full tuple and runs one two-sided subtest per name. The resulting tuple, as printed by `python3 -I -c "import test_hook_invocation_safe as t; print(t.LISTED_DIFFERENCES)"` on C:

```
('startup-code', 'missing-script-message', 'non-utf8-locale', 'empty-script-blocked', 'directory-blocked', 'python3-missing-blocked', 'timeout-blocked', 'deep nesting', 'review agent push, deep nesting')
```

Source text (lines 95-116 on C):

```python
LISTED_DIFFERENCES = (
    "startup-code",
    "missing-script-message",
    "non-utf8-locale",
    "empty-script-blocked",
    "directory-blocked",
    "python3-missing-blocked",
    "timeout-blocked",
)
...
ODD_PAYLOAD_DIFFERENCES = ("deep nesting", "review agent push, deep nesting")
ODD_PAYLOAD_LIVE_RC = {"deep nesting": 0,
                       "review agent push, deep nesting": 2}
LISTED_DIFFERENCES += ODD_PAYLOAD_DIFFERENCES
```

Phase 70 tuple (on `origin/main`, 3400e72c): `startup-code`, `missing-script-message`, `python3-missing-notice`, `non-utf8-locale`, `empty-script-blocked`, `relative-script-path-blocked`.

Removed since Phase 70:
- `python3-missing-notice`: replaced by `python3-missing-blocked` under D-19. The hook entries carry `"onFailure": "block"`, so a `python3` that cannot start now blocks every matched call instead of being a non-blocking error.
- `relative-script-path-blocked`: removed because under the compliant exec form the relative-path / unexpanded-root case equals 2.15.0 again. The owner accepted this under D-20. It is pinned two-sided in `HookRelativePath` (row 71.7) and is not in the user-facing release notes.

Added since Phase 70:
- `directory-blocked` (D-19): a script replaced by a directory exits 1 on both sides; under `onFailure` the candidate blocks.
- `python3-missing-blocked` (D-19): replaces the notice; offline model, observed live in session P.
- `timeout-blocked` (D-19): offline model, observed live in session H.
- `deep nesting` (71-02): a payload too deep for `json.loads` that is not a review agent's call. 2.15.0 exits 1 (non-blocking). The candidate exits 0 (allowed), because under `onFailure` an exit 1 would block every such call.
- `review agent push, deep nesting` (71-07 WR-01): a review agent's `git push` with a too-deep `tool_input`. 2.15.0 exits 1 (non-blocking, allowed). The candidate blocks (exit 2).

Five names were added, not the three the 71-07 plan's interfaces block anticipates. The two odd-payload names were reproduced on literal 2.15.0 (section 6, last item).

Unchanged from Phase 69/70: `startup-code`, `missing-script-message`, `non-utf8-locale`, `empty-script-blocked`. Under the two-entry form, `missing-script-message` and `empty-script-blocked` are carried by entry B (`gitguard_entry.py check`) printing the reinstall line.

### Helpers (`test_helper_invocation_safe.py`)

- `CleanEnvDifferential` `LISTED_DIFFERENCES` (line 1523): `"planted-pythonpath-sitecustomize"`, `"fake-home-user-site"`, `"empty-root-sitecustomize-before-refusal"`, `CODEX_INDENT_DIFFERENCE` (= `"codex-fence-indent-below-3.14"`, Phase 70 row 1; differs only below Python 3.14). Unchanged in Phase 71.
- `BoundVarDifferential` `BOUND_LISTED_DIFFERENCES` (line 1955): `guard-prose-empty`, `guard-prose-missing`, `guard-prose-directory`, `guard-fence-missing`, `guard-fence-directory`, `score-empty`, `score-missing`, `score-directory`, `config-empty-notice`, `config-missing`, `config-directory`. Unchanged in Phase 71.

### Other phases' lists (unchanged in Phase 71; where they are pinned)

- **Phase 66:**
  - `test_closeout_fresh.py`: `INTENDED` (line 1988; 76 intended refusals) and `REPAIRED` (line 2012; shape 2), checked by `TestOnlyIntendedDifferences`.
  - `test_finalize_parity_grid.py`: `FRESHNESS_REFUSALS` (line 498; includes the 7 Linux-only non-UTF-8 grid rows).
  - `test_decision_continuity.py`: `SHAPE1_INTENDED` (line 2755: `shape1_kept`, `shape1_edited`, `no_evidence_shape1`, `no_evidence_shift`), checked by `TestShape1DifferentialV215`.
  - `test_worktree_snap.py`: `TestCollectDifferentialV215` (third collect line added) and `TestQuotedNamesDifferentialV215` (non-ASCII second line).
  - The owner-accepted neighbour re-ask, locked by `TestShape1DeletedOriginal::test_wr01_neighbour_of_forced_reask_is_reasked_owner_accepted`.
- **Phase 67:** `test_scope_trust_prose.py` `LISTED_DIFFERENCES` (line 715: "trusted resume", "no private copy", "missing state file"), checked by `TestOnlyIntendedDifferences67`. Prose items 4 to 7 and addendum item 10 are pinned by the locks in rows 67.4 to 67.10.
- **Phase 68:** `test_scope_bind_prose.py` `LISTED_LOOKUP` / `MUST_NOT_DIFFER` (lines 576 / 566, `OnlyIntendedLookup`) and `LISTED_STATE` / `MUST_NOT_DIFFER_STATE` (lines 4655 / 4653, `OnlyIntendedStateBinding`: "all narrowed", "all whole tree"). Items 2 to 9 are pinned by the locks in rows 68.2 to 68.9.
- **Phase 69:** the hook ids above (as changed) and the two helper lists above. Entry 9 (silent-fence sentences) is pinned by `D06NoBranch`.
- **Phase 70:** rows 1 to 11 as in section 4 (row 3's printed form superseded by row 11; row 5's description rewritten by 71-03/71-04). Row 12 was removed under D-20 (above).
- **Phase 71 (not differentials):**
  - hook form: two exec-form entries with `onFailure` (`test_gitguard.py::TestHooksJson`);
  - `network.hosts` and icon in `plugin.json` (`test_package_limits.py::TestLiveManifest`; G6);
  - README hook text, minimum-version sentence and "Known limits in 2.16.0" (`test_readme_setup.py`);
  - release labels (`test_public_claims.py`);
  - version 2.16.0;
  - the HEAD-blob read through `headblob.py` at four sites (row 71.14; `test_headblob.py`, `test_helper_invocation_safe.py` `LIVE_PROSE_GUARD_FILES`, `test_helper_consumers.py` headblob rows);
  - a PR review stops in Phase 0 unless HEAD is the PR head commit (row 71.15; `test_prhead.py`, `test_worktree_snap.py` PR route `assert_p0_stops`);
  - the generated Codex outcome line under the range line (row 71.16; `test_codex_line.py`, `test_helper_consumers.py` `codex-line` ruling).

  These three are behaviour changes added after `0842472a`; none has a 2.15.0 differential row (sections 2c to 2e). Each is pinned two-sided by its own locks: the 2.15.0 text or result fails the lock (R71f) and C passes it.

### Pin moves

- **Stdlib count 37 to 38**, pinned in `.github/scripts/test_stdlib_only.py` (`test_real_tree_is_clean_with_independent_count`: `assertEqual(expected, 38)`, and the printed line `38 shipped .py files; third-party imports: none`). It also asserts that `scripts/gitguard_entry.py` is in the list. Cause: the new shipped file `plugins/vibe-check/scripts/gitguard_entry.py` (71-02, `c200187e` / `a27ebfa2`). G5 prints `38 shipped .py files; third-party imports: none`.
- **README heading constants** (71-06, `6a50a02b`): "Also after 2.15.0 (not yet released)" became "Also in v2.16.0" everywhere:
  - `test_readme_setup.py` `HELPER_HEADING`: `**Also after 2.15.0 (not yet released) — helper and hook safety.**` → `**Also in v2.16.0 — helper and hook safety.**`
  - `test_readme_setup.py` `PACKAGING_HEADING`: `... — packaging and wording.**` → `**Also in v2.16.0 — packaging and wording.**`
  - `test_helper_invocation_safe.py` `ROOT_README_HELPER_HEADING`: same move as `HELPER_HEADING`.
  - `test_scope_bind_prose.py` `README_BLOCK_HEADING`: `**Also after 2.15.0 (not yet released) — which phase and which saved progress a review binds to.**` → `**Also in v2.16.0 — which phase and which saved progress a review binds to.**`
  - `test_public_claims.py` `V215_LEAD`: `**v2.15.0 (this release)` → `**v2.15.0 (previous release)`.
  - New constants: `V216_LEAD` (`**v2.16.0 (this release)`), `V216_LIMITS_LEAD`, `V216_NOT_MEASURED`, `THIS_RELEASE`. In `test_readme_setup.py`: `KNOWN_LIMITS_HEADING` (`**Known limits in 2.16.0**`), `KNOWN_LIMIT_TERMS`, `KNOWN_LIMITS_FORBIDDEN`, `UNRELEASED_LABEL`.
- **Hook entry count 1 to 2:**
  - `test_hook_invocation_safe.py` `LIVE_ENTRY_COUNT` (new);
  - `test_helper_invocation_safe.py` `Inventory::test_live_hook_carries_the_hook_options` (now `assertEqual(len(calls), 2, "want exactly two hook entries")`, flags checked per entry);
  - `test_gitguard.py` `HOOK_ENTRIES` and `TARGET_HOOKS_JSON`.
  - Cause: D-15/D-19 two-entry form (71-03 `5853734d`, 71-04 `3dec1f8c`).
- **Plugin script names in `test_gitguard.py`:** `gitguard_entry.py` was added (`test_gitguard_entry_is_refused_like_other_plugin_scripts`). Cause: the new script (71-02).
- **`LISTED_DIFFERENCES` (hook):** 6 names to 9 (two removed, five added), as above.
- **Hook locks replaced, not loosened** (71-03-SUMMARY "Locks removed and added"):
  - The shell-form constants and mutants were removed: `HOOK_SHELL_PIECES`, `ABSOLUTE_PATH_TEST`, `DESCRIPTION_MISSING_SCRIPT`, the 13 shell-text static mutants, the `HookFailClosed` shell mutants and `NAMED_FAILURE_ROWS`.
  - They were replaced by the two-entry locks and 13 + 6 target mutants.
  - `HookResidual::test_python3_missing_is_non_blocking` became `test_python3_missing_blocks`.
  - `HookHarness::test_live_entry_rows_unchanged` became `test_phase70_entry_rows_unchanged` (it reads the blob-checked 3400e72c text).
- **Counts in this record** (section 3 notes): the earlier records' passed counts are lower because Phase 71 added tests:
  - Phase 66 differential selection: 21 vs 12;
  - 69 + hook `differ`: 13 vs 12;
  - 70 locks: 537 vs 456;
  - full suite: 5642 vs 5576 at Phase 70's e9f0007b and 5635 at 6a50a02b.
- No `test_footprint.py` size pin moved (the file is not in `git diff --name-only origin/main 0842472a`).
- Other numeric expectations removed from the hook tests belong to the 71-03 re-baseline above, not to count pins. Examples: `new == 127` and `start_outcome(...) == 127` for `python3` missing, and the single-entry `len(args) == 4` shape. Checked with `git diff origin/main 0842472a -- '*.py'` over the 17 Phase 71 commits `66e459b6` to `0842472a` (`git log origin/main..HEAD -- . ':(exclude).planning'`).

- **README minimum Claude Code version (71-08, SA-01 owner ruling):** both setup sections' first Required item now reads `- Claude Code 2.1.328 or later, installed and signed in.` (2.15.0: `- Claude Code, installed and signed in.`). Pinned by `MIN_SUPPORTED_ITEM` in `required_optional_problems` with the removed and lowered mutants (`test_readme_setup.py::RequiredOptional`).
- **Stdlib count 38 to 41** (`.github/scripts/test_stdlib_only.py` `assertEqual(expected, 41)`): `headblob.py` (71-09), `prhead.py` (71-10), `codex_line.py` (71-10). G5 on 902b1758 prints `41 shipped .py files; third-party imports: none`.
- **Helper-call pins** (`test_helper_invocation_safe.py`): `EXPECTED_COUNTS` `00-scope.md` 7 → 8, `20-dispatch.md` new 1, `30-collect-score.md` 8 → 10, `VC_ROOT` 79 → 85, `GUARD_PY` 9 → 7; `EXPECTED_PROSE_CALLS` loses the `05-state.md` and `50-fix-loop.md` `$GUARD_PY` entries; new `LIVE_PROSE_GUARD_FILES` (the 2.15.0 reproductions still run all five old commands); `RUNNABLE_BOUND_SITES` 11 → 9 and the bound-call count 12 → 10. The 69-04 `BoundVarDifferential` compares the score fence's `$SCORE_PY` call only: the Codex-line block (from `if [ "$SCORE_EXIT" -eq 0 ]; then` to its `fi`) is cut from the live side, since 2.15.0 has none.
- **Helper-consumer pins** (`test_helper_consumers.py`): classes `if` 51 → 56, `bound` 12 → 10, `none` 12 → 13 (thirteen calls in twelve fences); new branch rows for `prhead.py` (00-scope.md) and `headblob.py` (four sites); new no-branch fence and `codex-line` degrade ruling with safety test `test_missing_codex_line_keeps_the_scorer_result`.
- **Other moved locks:** `test_carry_state.py::TestPhase45EndToEnd` reads `scripts/headblob.py` and its printed `clean` instead of the two `git diff` commands; `test_scope_bind_prose.py::PrFenceMutants` asserts the payload ran (the trip) instead of exactly one refusal, because `prhead.py` now also refuses the unchecked reference after it ran; three `test_worktree_snap.py` PR tests (`test_head_not_local_stops_at_phase_0` and two PR-route cases) now assert the Phase 0 stop (71-CANDIDATE-REVIEW.md fix round 7).

unexplained differences: none

## 6. Investigation-only leads closed without a forced failure

| Lead | How it closes | Evidence |
|---|---|---|
| 999.44 shape 3 (untracked file under a decision) | Safely refused: Close out refuses with `stop-review-again` and its cause where 2.15.0 wrote. It is not a repair claim. | `test_closeout_fresh.py::TestShape3Untracked`; the 2 shape-3 entries in `INTENDED` checked by `TestOnlyIntendedDifferences` (66-REPLAY.md §2: "6 for 999.40, 2 for shape 3"). R66: `52 passed, 2 skipped, 244 deselected, 519 subtests passed in 71.39s (0:01:11)` |
| Phase 69 `agents/fix.md` step-0 fence | Already refused on 2.15.0 through its own `[ -f ]` rebind; a must-not-differ cell, not a difference. | `test_helper_invocation_safe.py::Repro999_43::test_fix_step0_fence_rebinds_guard_with_dash_f`; `BoundVarDifferential::test_must_not_differ_from_2_15_0` (`guard-fence-rebind` cells; `None` for empty, missing and directory in `_LISTED_BY_CLASS`). R69: `105 passed, 197 deselected, 1555 subtests passed in 143.21s (0:02:23)` |
| 69-05 degrade rulings | No row moved to STOP: each helper that cannot run either stops through its own fence or degrades as ruled. | 69-REPLAY.md line 181 ("No row moved from its planned ruling."); `test_helper_consumers.py` `D06Safety` (5 tests), `D06Branching::test_a_helper_that_cannot_run_is_never_reported_done`, `D06NoBranch`. R69 (as above) |
| 999.32 (fix loop stops instead of Rerun after a typed defer) | Did not reproduce in the Phase 65 live smoke on 2.15.0; no code change was made for it. | `.planning/milestones/v2.15-phases/65-release-gate-orchestration-equivalence-and-useful-savings/65-LIVE-SMOKE.md` line 42 ("The fix loop took its Rerun: pass 2 ran in the same session on an unchanged tree (999.32 did not reproduce).") and line 115 (K1: "Related to 999.32 ..., which itself did not reproduce: the Rerun ran."). The related K1 empty-card stop stays a 2.15.0 known limit (ROADMAP.md 999.32 entry). |
| 999.50 SA-01 (`/review 12` in a GSD project routes to PR mode, as in 2.15.0) | decided by the live batch, see 71-LIVE.md | ROADMAP.md 999.50: "Also on the Phase 71 live list." Already a user-facing known limit (71-06-SUMMARY known-limit bullet 4). |
| 999.51 SA-01 (`06-config.md` fence never prints `CONFIG_JSON`/`CONFIG_EXIT`; custom settings may be ignored, as in 2.15.0) | decided by the live batch, see 71-LIVE.md | ROADMAP.md 999.51: "On the Phase 71 live list: check whether custom settings take effect; fix only if it reproduces." |
| 71-02 odd-payload guard | Not closed by non-reproduction: `ODD_PAYLOAD_DIFFERENCES` is **not empty**. It lists `"deep nesting"` and `"review agent push, deep nesting"`, and both reproduced on literal 2.15.0, which exits 1 on exactly these two payloads. Both are therefore listed differences (section 5) and repairs (row 71.12 and the 71-02 recursion guard), not open leads. The lead's original hypothesis, that the attribution lines could raise, did not reproduce and was dropped without a forced failure. | `HookExitCodes::test_old_hook_exit_1_set_is_listed` (observed exit-1 set on d5acc19 equals `ODD_PAYLOAD_DIFFERENCES`); `HookExitCodes::test_odd_payloads_exit_0_or_2`. R71b: `10 passed, 38 deselected, 26 subtests passed in 11.27s`. Attribution lines: 71-02-SUMMARY.md key-decisions ("Attribution guard dropped: not reproduced (the _is_subagent_call / agent_type lines only call dict.get on a dict and cannot raise)"). |

## 7. Residuals and carried items

### Review findings carried (71-CANDIDATE-REVIEW.md, dispositions table and fix rounds 1 to 3)

To backlog 999.52 (written at close; test quality or wording; nothing changes in the shipped tree):
- Candidate review:
  - IN-01: nothing compares the two scripts' recovery lines; the texts are equal today.
  - IN-02: `gitguard.py`'s relative-path clause has no mutant.
  - IN-03: two tautological harness tests.
  - IN-04: lock improvement only. The `hosts` lock is a constant.
  - IN-06: the size check exempts `.svg`; no SVG ships.
  - Security-review note: unparseable or non-object hook input is allowed, which could later be tightened.
- Fix round 1 IN-02: `hook_main` docstring and `hooks.json` description wording about unreadable input.
- Fix round 2:
  - IN-01: four benign mutants are not caught, and no assertion checks that a deep deny writes the block record.
  - IN-02: the `_shallow_object` docstring overstates its structure checking.
- Fix round 3:
  - IN-01: compact mode strips separators inside other string fields.
  - IN-02: only one of the two tests asserts its payload is compact.

To the 71-08 D-22 owner rulings:
- Candidate SA-01: what Claude Code versions before 2.1.295 / 2.1.328 do with `icon`, `network` and `onFailure`.
- Fix round 1 SA-01: the same question for the hook form.
- Fix round 2 SA-01: the deep-value skip takes about 0.2 s at depth 10^6 and about 1.4 s at 10^7. On Claude Code before 2.1.295 a timeout lets the call through.
- IN-05: the plugin README omits "or the plugin is disabled"; the timeout remedy wording; worktree tools unnamed. Re-decided with the "10 seconds" timeout ruling.

To the live batch (71-LIVE.md):
- WR-02 (1): the timeout and `python3`-missing rows rest on the offline model of `onFailure`. Sessions H and P observe them. `TESTED_CASE_TERMS` keeps "10 seconds" only if observed.

To the 71-11 release notes:
- IN-04: the declared host covers `api.github.com` only. A GitHub Enterprise host the plugin README names cannot be declared, so it is recorded as a known limit.

No change, owner-ruled:
- SA-02: `python3` not on PATH blocks every session (D-19; in both READMEs and the known-limits list).
- SA-03: an unexpanded plugin root runs a repository script, as in 2.15.0 (D-20; pinned in `HookRelativePath`).

Open owner stops from the review: 0 (71-CANDIDATE-REVIEW.md last line).

### Hook rows that are an offline model until observed live (71-HOOK-DECISION.md)

71-HOOK-DECISION.md lines 267-276 ("Offline model, not observed") list four verdicts that rest on Claude Code's documented `onFailure` handling, or on its handling of several entries under one matcher. The harness models these but does not observe them:
- `python3` off PATH → BLOCKED (cannot start counts as failure). Header line 4 of 71-HOOK-DECISION.md records this row as BLOCKED by the offline model of documented `onFailure` behaviour, with live session P observing it. Pinned offline by the `python3-missing-blocked` subtest and `HookResidual::test_python3_missing_blocks`. To be observed in live sessions H and P.
- All scripts are directories → BLOCKED (exit 1/1 counts as failure). Pinned offline by `directory-blocked` (one directory) and `HookFailClosed` (both directories). To be observed in sessions H and P.
- Hook timeout → BLOCKED (timeout counts as failure). Pinned offline by `timeout-blocked`. To be observed in sessions H and P.
- One exit-2 entry among several blocks the call. Matching hooks run in parallel; the docs say exit 2 blocks, and "any one" is inferred. This underlies every two-entry BLOCKED row, including one script missing, 0 bytes or a directory. To be observed in sessions H and P.

Measured and not model-dependent, carried as the known limit:
- All scripts 0 bytes → NOT BLOCKED (header line 6 `UNBLOCKED-CASE: all scripts 0 bytes`). Pinned by `HookFailClosed::test_live_all_empty_is_the_one_known_limit`. In both READMEs and the "Known limits in 2.16.0" list.

### Earlier-phase residuals, as changed by Phase 71

- **70-REPLAY §6:**
  - The D-14c limit ("`python3` missing → not blocked") is replaced by D-19 (blocked; model, above).
  - The portal hook-rule conflict is resolved by D-15 (row 71.1).
  - The validator's `network.hosts` advice and `ICON_MISSING` warning are resolved (rows 71.8, 71.9).
- **69-REPLAY §9:** residuals 1 to 9 stand unchanged. They are Windows outside Git Bash, `PYTHONPATH` in fix-flow children, interpreter selection, trusted git/node configuration, helper stdio under a non-UTF-8 locale with `PYTHONUTF8`, two stop arms naming the wrong cause, 999.38 R2-WR-03, the `agents/fix.md` sibling fence, and an empty `$VC_ROOT` with a top-level `/scripts`.
- **68-REPLAY §8:** residuals 1 to 4 stand unchanged.
- The live-pending items of Phases 67 to 70 (67-REPLAY §7, 68-REPLAY §7, 69-REPLAY §12, 70-REPLAY §7) are carried to the live batch and are not reported as passed here.

## 8. Live evidence: none in this file

This record is offline evidence only; every live check of release 2.16.0, including the hook rows listed in section 7, is recorded in 71-LIVE.md.

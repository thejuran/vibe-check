---
phase: 68-unambiguous-phase-and-scope-binding
plan: 03
subsystem: review-scope
tags: [range-allowlist, pr-ref-allowlist, 999.48, input-validation]
requires: ["68-01"]
provides:
  - "scope_bind.py range --text: D-10 allowlist, RANGE=<text> unchanged, fixed HALT_RANGE"
  - "scope_bind.py pr --text --remote: PR_REF (number or address cut at /pull/<n>) and PR_TARGET (number for a number or same-repository address, else lower-case <host>[:<port>]/<owner>/<repo>#<n>), fixed HALT_PR; --remote required"
  - "exports: range_text, pr_ref, valid_range, valid_pr_ref, valid_pr_target, parse_pr_address, parse_remote, same_repository, pr_identity, HALT_RANGE, HALT_PR"
affects: [68-05, 68-06, 68-08, 68-10]
tech-stack:
  added: []
  patterns:
    - "typed text validated by fullmatch-only anchored patterns (no ^/$ in the compiled text, so the fullmatch->match mutant really trips)"
    - "trimming a tab address is a regex group taken in Python; the discarded tail is validated by the same pattern"
    - "same-repository decided by parsing the origin remote text passed as an argument; no git, no gh, no network"
key-files:
  created: []
  modified:
    - plugins/vibe-check/scripts/scope_bind.py
    - plugins/vibe-check/scripts/test_scope_bind.py
decisions:
  - "Range endpoint class compiled with `*` (not `+`) so the empty-endpoint rule is its own statement with its own mutant"
  - "pr_ref re-checks its own output with valid_pr_ref and valid_pr_target before printing (defense in depth; mutants still trip)"
  - "scp-form remotes without user info (host:owner/repo) parse; a remote with three path segments, a local path or any character outside the classes is unparseable (distinct identity)"
metrics:
  duration: "~35 min (incl. full suite)"
  completed: 2026-11-29
  tasks: 2
  files: 2
---

# Phase 68 Plan 03: Range-text and PR-reference allowlists Summary

`scope_bind.py range` and `scope_bind.py pr` now replace the not-implemented stubs. A typed range is accepted only as two allowlisted endpoints joined by `..` or `...` and printed back byte for byte. A PR reference is accepted only as a number or a pull-request web address that matches one anchored pattern, with tab, query and fragment tails validated and then trimmed in Python. The PR identity is the bare number for a number or a same-repository address (host, owner and repo compared ignoring case; a port doubt stays distinct). Any other repository, or an unparseable remote, gets a distinct lower-case `<host>[:<port>]/<owner>/<repo>#<n>` identity. Neither function opens a file, lists a directory or runs a program, and ten one-anchor mutants each break their named scenario.

## Commits

| Task | Commit | Subject |
|------|--------|---------|
| 1 (RED) | 0286254a | test(68-03): RED range and PR-reference allowlist grids |
| 2 (GREEN) | d3617118 | feat(68-03): range-text and PR-reference allowlists |

## RED evidence (Task 1)

On 0286254a, `-k "range_allowlist or pr_ref or double_quote_safe"` exited 1: 89 failed (counting subtests), 0 import/name/syntax/type/key/attribute errors, 178 `AssertionError` lines. Every failure is an assertion: both subcommands answered `REASON_NOT_IMPLEMENTED`, and the missing constants were read through `getattr(..., None)`. The 68-01 subset (`-k "test_phase_ or before_state or usage"`) gave 33 passed. `git diff --stat HEAD~1 -- scope_bind.py` was empty.

## Range grid as tested

**ACCEPT** (rc 0, stdout `RANGE=<text>\n`, stderr empty): `main..feat`, `origin/main...HEAD`, `main~3..main`, `HEAD^..HEAD`, `a1b2c3d..e4f5a6b`, `v1.2.3..v1.3.0`, `feat/x_y-z..release/1.2`, `HEAD~2^..HEAD`, `a.b..c.d`, `a...b.c`. Also `main..feat\n` prints `RANGE=main..feat` (one trailing newline stripped).

**REFUSE** (rc 1, stdout empty, stderr == HALT_RANGE), 29 rows: `""`, `main`, `main..`, `..feat`, `...`, `main....feat`, `a..b..c`, `a...b..c`, `-x..main`, `main..-x`, `--output=x..main`, `HEAD@{1}..HEAD`, `main..@{upstream}`, `main..@`, `HEAD:path..HEAD`, `main.. feat`, ` main..feat`, `main..feat `, `main..feat;id`, `main..$(touch PWNED)`, ``main..`touch PWNED` ``, `main.."; touch PWNED; "`, `main..fe\at`, `main..feat\ntouch PWNED`, `main..feat\r`, `main..feat\n\n`, `main..féat`, `main..fe\x01at`, `main..fe\x7fat`. In process: `a..b\x00` and `None` are refused.

Identity: `main..feat` and `main...feat` print different values, and repeated calls print the same value. The consumer test feeds every accepted RANGE= value to `scope_trust._range_ends`, with `_range_end` mocked to return its input so that no git call runs. It gets two non-empty ends, and neither starts with `-`.

## PR grid as tested

**PR_REF / PR_TARGET for each remote form.** Each row is the same-repository case, with case varied on both sides.

| Remote form | Address | Remote | PR_TARGET |
|-------------|---------|--------|-----------|
| https | `https://GitHub.com/owner/repo/pull/13` | `https://github.com/OWNER/repo` | 13 |
| https .git | `https://github.com/Owner/repo/pull/13` | `https://GITHUB.com/owner/Repo.git` | 13 |
| scp | `https://github.com/owner/REPO/pull/13` | `git@github.com:owner/repo.git` | 13 |
| ssh:// | `.../owner/repo/pull/13` | `ssh://git@GitHub.com/owner/repo` | 13 |
| ssh:// port | same | `ssh://git@github.com:22/OWNER/repo.git` | 13 |
| git:// | same | `git://github.com/owner/REPO` | 13 |
| https userinfo | same | `https://user:tok@github.com/owner/repo` | 13 |

**Other rows:**
- Numbers: `13`, `1`, `13` with an empty remote, and `13\n` each give PR_REF = PR_TARGET = the number.
- Case: `GitHub.com/OWNER`, `owner/Repo` and `owner/REPO/.../files` against `https://github.com/Owner/repo.git` give 13. An address against `git@github.com:owner/Repo.git`, `https://github.com/Owner/REPO` or `git@github.com:owner/rEpO` also gives 13.
- Tabs: `/`, `/files`, `/commits`, `/commits/a1b2c3d`, `?diff=split`, `/files#diff-0a1b` and `/files?w=1#r1` all give `PR_REF=https://github.com/owner/repo/pull/13` and `PR_TARGET=13`.
- Other repository: `other/repo`, `GitHub.com/Other/repo` and `Other/Repo` give `github.com/other/repo#13`. `owner/repo2` gives `github.com/owner/repo2#13`.
- Unparseable remote, giving `github.com/owner/repo#13`: `""`, `/srv/git/repo.git`, `https://gitlab.com/group/sub/repo.git`, `git@github.com:owner/repo.git; touch PWNED`, `https://github.com/owner/$(touch PWNED)`, `https://github.com/owner/repo/extra.git`, `owner/repo`, `github.com/owner/repo`.
- Port: `http://ghe.example.com:8443/o-1/r.2_x/pull/7` against `http://ghe.example.com:8443/o-1/r.2_x.git` gives 7. Against `https://ghe.example.com/o-1/r.2_x.git` or `git@ghe.example.com:o-1/r.2_x.git` it gives `ghe.example.com:8443/o-1/r.2_x#7`. `GH_13` against `https://github.com:8443/owner/repo.git` is distinct.

**REFUSE** (rc 1, stdout empty, stderr == HALT_PR; each row tested against 3 remotes), 31 rows:
- Numbers and short forms: `""`, `0`, `013`, `-13`, `13a`, `13 `, `#13`, `owner/repo#13`, `/pull/13`, and `github.com/owner/repo/pull/13` (no scheme).
- Malformed addresses: `.../pull/`, `owner/pull/13`, `ftp://...`, `https://user@...`, `/pull/1/../2`, `/pull/1/./files` and `/pull/1//files`.
- Payloads: `/pull/1; touch PWNED`, `?x=a b`, `?x='y'`, a line break, `13\n\n`, `13\r`, a trailing `"`, a trailing backtick, a trailing `\`, and `\x01`.
- The four tail payloads: `/files$(touch PWNED)`, `?x=$(touch PWNED)`, a backtick payload in the `#` fragment, and `/o/$(touch PWNED)/pull/1`.

None of these leaves a marker file. In process, a `None` text and `13\x00` are refused, and a `None` remote is treated as unparseable.

Remote never echoed: a remote holding shell text and a remote with a token in its userinfo each leave no trace in stdout or stderr on accepted and refused calls, and create no marker. `--remote` is required: a missing, repeated or unknown option exits 2 with REASON_ARGS.

Double-quote safety: every RANGE=, PR_REF= and PR_TARGET= value printed by an accept row is a subset of `[A-Za-z0-9._/~^:#-]`.

## Mutant table

Each anchor appears exactly once in scope_bind.py (`mutated_helper` asserts this). `test_mutant_range_pr_scenarios_hold_on_the_real_helper` proves that all ten scenarios hold unmutated. I also ran each mutant by hand: every one fails by a wrong acceptance or a wrong identity, never by a crash.

| Mutant test | Anchor → replacement | Scenario broken (observed) |
|-------------|----------------------|----------------------------|
| test_mutant_at_sign_accepted_trips | `_ENDPOINT = re.compile(r"[A-Za-z0-9._/~^-]*")` → class gains `@` | `main..@` printed `RANGE=main..@` |
| test_mutant_leading_dash_accepted_trips | `if left.startswith("-") or right.startswith("-"):` → `if False:` | `-x..main` accepted |
| test_mutant_one_sided_range_accepted_trips | `if not left or not right:` → `if False:` | `main..` accepted |
| test_mutant_pr_address_unanchored_trips | `m = _PR_ADDRESS.fullmatch(text)` → `.match(text)` | `.../pull/1; touch PWNED` accepted as `.../pull/1` |
| test_mutant_pr_tail_unvalidated_trips | `_PR_TAIL = r"[A-Za-z0-9._~=&%+-]*"` → `r".*"` | `?x=$(touch PWNED)` accepted |
| test_mutant_pr_host_compared_case_sensitively_trips | `same_host = a_host.lower() == r_host.lower()` → no lower | `GitHub.com` vs `github.com` gave the distinct identity |
| test_mutant_pr_owner_compared_case_sensitively_trips | `same_owner = ...lower()...` → no lower | `OWNER` vs `Owner` gave the distinct identity |
| test_mutant_pr_repo_compared_case_sensitively_trips | `same_repo = ...lower()...` → no lower | `Repo` vs `repo` gave the distinct identity |
| test_mutant_pr_port_rule_dropped_trips | `same_port = a_port == r_port if r_is_http else a_port == ""` → `True` | `:8443` address vs https / scp origin gave `PR_TARGET=7` |
| test_mutant_pr_same_repo_check_skipped_trips | `return same_host and same_owner and same_repo and same_port` → `return True` | `other/repo` gave `PR_TARGET=13` |

The other locks are listed below. Each has a test that proves it can trip:
- `test_mutant_pr_unanchored_trips_on_the_semicolon_row`: the acceptance row.
- `test_compiled_patterns_carry_no_anchor_of_their_own`: an AST check over all 9 `re.compile` calls; none begins with `^` or ends with `$`.
- `test_range_and_pr_touch_no_file`: an AST reachability lock from the 9 entry points. It bans `open` and `os`/`io` `open`/`read`/`scandir`/`listdir`/`stat`/`lstat`/`walk`/`system`/`popen`/`exec*`/`spawn*`. Five planted snippets trip it, including one where the banned call sits in a helper reached through `pr_identity`. A vacuity check reports all 9 roots when they are missing.
- `test_range_and_pr_in_process_list_nothing`: patches `os.scandir` so any call raises.

## Verification run

- Task 2 verify: `stdlib_only.py` printed `37 shipped .py files; third-party imports: none`. `pytest test_scope_bind.py test_stdlib_only.py` gave 106 passed, 395 subtests, 0 skipped.
- `-k "range_allowlist or pr_ref or mutant"` gave 43 passed, 249 subtests. The acceptance bar is ≥32, of which 10 are this plan's mutants.
- CLI acceptance rows:
  - `range --text 'HEAD@{1}..HEAD'`: HALT_RANGE, rc 1.
  - `range --text 'origin/main...HEAD'`: `RANGE=origin/main...HEAD`.
  - `.../pull/13/files?w=1` with remote `git@GitHub.com:O/r.git`: `PR_REF=https://github.com/o/r/pull/13` and `PR_TARGET=13`.
  - The same address with remote `https://github.com/o/R.git`: `PR_TARGET=13`.
  - With remote `https://github.com/other/r.git` or `''`: `PR_TARGET=github.com/o/r#13`.
  - With no `--remote`: rc 2.
  - The query payload: HALT_PR, rc 1, and the temp cwd was still empty.
- Greps:
  - subprocess import count: 0.
  - `re.compile` lines: none starts with `"^` or ends with `$")`.
  - `main~3..main` in scope_bind.py: 1.
  - `git diff --stat` on `plugins/vibe-check/phases`: empty.
- Plan verification: `test_scope_trust.py -k range_line` gave 17 passed, so scope_trust.py is unchanged. `test_scope_bind_prose.py`, `test_pasted_name_guard.py` and `test_cross_call_vars.py` gave 114 passed.
- Wave-end full suite: exit 0, 5106 passed, 3 skipped (see "Full suite" below).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Test bug] Refusal-text assertion was over-broad**
- **Found during:** Task 2 (GREEN)
- **Issue:** The RED test asserted that HALT_RANGE holds none of the refused rows. The plan's verbatim HALT_RANGE teaches `main..feat` and `origin/main...HEAD`, so it necessarily contains the refused fragments `main`, `main..`, `..feat`, `...` and ` main..feat`.
- **Fix:** Rows that are space-trimmed fragments of a taught example are skipped. The other 20 rows (payloads, reflog rows, control-character rows) must still be absent. The message text is unchanged.
- **Cost if wrong:** low. The message is a constant and never interpolates input, which the equality refusals already prove.
- **Files modified:** test_scope_bind.py. **Commit:** d3617118

**2. [Rule 3 - Mutant anchor] Endpoint class compiled with `*`, not `+`**
- **Found during:** Task 2
- **Issue:** With `+`, the character-class check also refused empty endpoints. Neutralizing the empty-endpoint statement then changed nothing, so the one-sided mutant could not trip.
- **Fix:** `_ENDPOINT` matches `[A-Za-z0-9._/~^-]*`. Emptiness is checked only by `if not left or not right:`.
- **Cost if wrong:** none. The accept and refuse grids are unchanged, and the empty rows are refused by the empty-endpoint check.
- **Commit:** d3617118

**3. [Rule 3 - Scenario row] Added `main..@` to RANGE_REFUSE and to scenario_reflog_refused**
- **Issue:** The planned @ mutant adds only `@` to the class. `HEAD@{1}` and `@{upstream}` stay refused because of `{`, so without a bare-`@` row the mutant could not trip.
- **Cost if wrong:** none. `@` alone is git shorthand for HEAD and lies outside the D-10 allowlist.

**4. [Rule 3 - 68-01 test superseded] `test_other_subcommands_not_implemented`**
- The range and pr rows were removed from this test because both subcommands are now implemented. Their bad-argument rows moved to `test_cli_usage_refusals` and expect REASON_ARGS. The target-check and target-stamp rows remain, plus a bare `["target-check"]`.
- `run()` now answers not-implemented only for target-check and target-stamp.
- **Cost if wrong:** none. 68-05 removes the remaining line.

### Interpretations recorded
- Test runner: I reused 68-01's existing `run_cli(root, argv, helper)` instead of adding the plan's `run_cli(args, cwd=None, helper=...)` signature, which would have clashed with it. `run_range` and `run_pr` wrap it with a fresh temp cwd. The marker name is the file's existing `MARKER = "PWNED"`, which equals `test_pasted_name_guard.MARKER`.
- Existing-consumer test: the plan bars running git. The test runs the helper first, then feeds the printed value to `scope_trust._range_ends` with `_range_end` mocked to identity, so the split is tested without resolving refs. Feeding the helper's output also makes this test fail in RED.
- Extra rows and tests beyond the feature block:
  - Range rows `main..feat\n` (accept) and `main..feat\n\n`, `\x01`, `\x7f` (refuse).
  - PR rows `13\n` (accept) and `13\n\n`, `13\r`, `\x01` (refuse).
  - Unparseable remotes with three segments or no scheme.
  - A port-on-remote-only row.
  - In-process bad-type tests.
  - A compiled-pattern anchor check.
  - An in-process `os.scandir` trap.

## Assumption Drift (advisory)

None material.

## Known Stubs

- `scope_bind.py` `target-check` and `target-stamp` still answer `refused: scope_bind subcommand not implemented` (exit 2) by design. 68-05 implements them.
- The range and pr helpers are not wired into the prose yet. 68-06 does that.

## Threat Flags

None beyond the register.
- T-68-10, T-68-11, T-68-12, T-68-12b, T-68-12c and T-68-13 are each mitigated by the tests and mutants named above.
- T-68-12d (a fork origin while `gh` resolves the parent) is accepted per the plan and is not tested here.

## TDD Gate Compliance

RED `test(68-03)` 0286254a precedes GREEN `feat(68-03)` d3617118. There is no refactor commit.

## Full suite

Wave-end gate on d3617118. Both wave-2 plans (68-02 and 68-03) are committed. Command: `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools`.

Result: exit 0, 5106 passed, 3 skipped, 8012 subtests, in 636.53s.
- The 3 skips are the baseline macOS non-UTF-8 folder-name skips: test_closeout_fresh.py:1630, test_closeout_fresh.py:1638 and test_scope_trust.py:1204. No new skip.
- The 2 warnings are the existing GridSummary lines.
- The baseline after 68-02 was 5066 passed / 3 skipped. This plan adds 40 tests.

## Self-Check: PASSED

These files are present: scope_bind.py, test_scope_bind.py and 68-03-SUMMARY.md. Commits 0286254a and d3617118 are present. Neither commit deletes a file.

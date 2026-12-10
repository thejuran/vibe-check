# 71 PR-CARRY fix — a PR review runs only on the PR's head commit (rulings PR-CARRY-FIX, PR-CARRY-SCOPE)

Owner ruling PR-CARRY-FIX (71-LIVE-PLAN.md, 2026-12-06), verbatim: "Fix now: fail closed. This prevents the confirmed finding loss with the smallest change. Its age doesn't remove the blocker. On PR pass 2+, verify local HEAD matches the resolved PR head commit before carry processing, state changes, or reviewers. If it differs—or verification fails—stop with clear checkout guidance using the resolved PR identity, including fork cases. Preserve saved findings unchanged. Test mismatched, matching, and unverifiable heads, including the reproduced finding-loss case. Authorize the new candidate's offline gates, CI, and affected live reruns, including R6's PR rows. Keep release acceptance blocked until they pass. Backlog reading directly from the PR head as a later usability improvement."

Owner ruling PR-CARRY-SCOPE (2026-12-06, at the fix design), verbatim: "1. Every PR pass. Preventing an unusable paid first pass justifies expanding the check. Require local HEAD to match the resolved PR head on every PR review pass, before reviewers or state changes. On mismatch or failed verification, stop with checkout guidance and preserve existing progress. Keep --finalize unchanged. Test both first-pass and resumed-review cases, and include this behavior in the affected live reruns. One wording correction: matching commits does not guarantee the checkout is on the PR's branch. Describe this as requiring the PR-head commit; saved progress remains tied to the current branch."

## The defect (reproduced, 71-LIVE.md `### PR-CARRY offline reproduction`)

PR mode reviews `gh pr diff`, but every later read of "HEAD" (30-collect-score.md step 0's carried-line content, `headblob.py`, `$TOUCHED_PATHS`) reads the local checkout. From a checkout that is not the PR head, pass 2+ marks a carried finding `fixed since last pass`; with no fresh report it leaves the open list. Pre-existing since `e8950612` (v2.10 Phase 40).

## The fix

1. **New helper `scripts/prhead.py`** (stdlib only, one shipped file more: 40):
   `python3 prhead.py --root <repo top> --pr-head <text> --ref <PR_REF literal> --target <PR_TARGET literal>`
   - `--ref` must pass `scope_bind.valid_pr_ref`, `--target` `scope_bind.valid_pr_target`; otherwise exit 2, one line, nothing echoed.
   - `--pr-head` must be a 40- or 64-hex lowercase commit id; empty or anything else = unverifiable (exit 1).
   - local HEAD = `git rev-parse --verify HEAD^{commit}` (argv list, no shell, timeout) in `--root`; failure = unverifiable (exit 1).
   - equal → stdout `PR_HEAD_CHECK=match`, exit 0. Different → exit 1. Every exit 1 prints one `Review halted — …` paragraph on stderr naming the PR (`scope_bind.display`), the two short commit ids when known, "Nothing was reviewed or written; saved review progress is unchanged", and the way forward: check out the pull request's head commit, for example `gh pr checkout "<ref>"` (works for a pull request from a fork too), then run the same review command again; saved progress stays tied to the branch it was saved on. The wording says "head commit", never "the PR's branch".
2. **Prose (00-scope.md, PR mode)**: the existing PR-head fence (own Bash call, skipped on `--finalize`) runs the check after binding `PR_HEAD` and BEFORE `worktree_snap.py take`, with `|| exit 1`; prose: on a non-zero exit print the message and STOP (no snapshot, no diff, no Phase 0.5, no state read or write, no reviewer); a fence that prints no `PR_HEAD_CHECK=match` line has not passed. Runs on every PR review pass (pass 1 included, ruling PR-CARRY-SCOPE); `--finalize` unchanged. A missing helper or empty `$VC_ROOT` exits non-zero → stops (fail closed).
3. Pass 2+ re-reads at 30-collect-score.md keep working unchanged: the checkout now equals the reviewed head.

## Tests (RED first)

`scripts/test_prhead.py`: helper — match, mismatch, empty/garbage/short/uppercase head, git failure (not a repo), bad `--ref`/`--target` refused before git runs; message names the PR (number and fork identity), both short ids, `gh pr checkout "<ref>"`, never "branch" as the requirement. Fence — the exact 00-scope.md PR-head fence under bash and zsh with a fake `gh`: mismatched head stops with no `REVIEWED_SNAPSHOT=` line and no snapshot written; matching prints both lines; `gh` failing / printing garbage stops; helper removed and empty `$VC_ROOT` stop. Reproduced case — fixtures from `~/.b3/live71-prcarry-repro-1796255807/` (pass-1 state, notes.py on main and on the PR head): from main the fence stops on pass 1 and on pass 2 with the state file byte-identical; from the PR head it passes and the carried finding is `persisted` through the candidate's `score.py` (from main the same envelope would report it fixed — the hazard the stop prevents). Prose locks — the check sits before `take`, inside the fence skipped on `--finalize`, with mutants (check removed; check moved after `take`; `|| exit 1` dropped).

## Done when

RED commit `test(71-10): …`, fix commit `fix(71-10): …`; full suite, stdlib gate 40, replay and the G-gates green on the new candidate; CI green; S0 recheck; R6 PR rows re-run (owner go), including a pass-1 and a resumed pass from a mismatched checkout.

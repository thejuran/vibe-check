# Phase 71 close runbook — vibe-check 2.16.0

**Run from the main session only, in the main checkout `/Users/julianamacbook/turingmind-code-review`, never in a worktree.** Executor agents never push, merge, tag or release; a relayed approval does not count. Every owner answer below is the owner's own AskUserQuestion selection in the main session and is never auto-selected.

This runbook keeps the 2.15.0 order. Everything that has to be on `origin/main` (the milestone archive, the final STATE.md and ROADMAP.md, and the release record with the not-submitted statement) is committed on the phase branch in step 1e, before the release pull request, so the squash merge carries it. Nothing written after the merge is needed for `origin/main` to be truthful.

Claude developer-portal submission is not part of this runbook (GATE-09). It needs separate owner authorization, and the release record says so: "Claude developer-portal submission was not performed. It needs separate owner authorization."

Each step stops on failure with a line ending `— STOPPING`. Run every fence through `bash -s <<'BASH' … BASH`, because the shell here is zsh. The candidate C is read from 71-CANDIDATE.md in every fence that needs it, never retyped (at the time of writing `902b17588699c70d9ae4f923546aa25ec7257c8e`; since 2026-12-09 `36a937fd0bf91826d11e284237384a1ad7f55042`, rulings REV-678, REV-9, REV-10). complete-milestone moves the phase folder under `.planning/milestones/v2.16-phases/`, so each lookup checks both places and tolerates the missing one (`|| true`; under `set -o pipefail` a failing `ls` otherwise aborts the fence silently).

Fence rules: every "must not be there" check is written `if <command>; then echo "… — STOPPING"; exit 1; fi`, never as a bare negated command, which cannot fail under `set -e`. Command output that a check searches is read into a variable first and then searched, because under `pipefail` a writer piped into `grep -q` can be killed at the first match.

Names: tag `v2.16`; release title `v2.16 — Publication readiness`; tag message `vibe-check 2.16.0 — publication readiness`; release pull request title `release: vibe-check 2.16.0 — publication readiness`; branch `feat/v2.16-phase-71`; required checks `offline (3.11)` and `offline (3.14)`.

## Common preamble

Repeated at the top of each fence that needs C or the phase folder:

```bash
cd /Users/julianamacbook/turingmind-code-review
D=$( { ls -d .planning/phases/71-release-gate-publication-readiness \
          .planning/milestones/v2.16-phases/71-release-gate-publication-readiness 2>/dev/null || true; } | head -1)
test -n "$D" || { echo "PHASE 71 FOLDER NOT FOUND — STOPPING"; exit 1; }
test -f "$D/71-CANDIDATE.md" || { echo "71-CANDIDATE.md NOT FOUND — STOPPING"; exit 1; }
C=$(sed -n 's/^candidate: //p' "$D/71-CANDIDATE.md")
[[ "$C" =~ ^[0-9a-f]{40}$ ]] || { echo "CANDIDATE SHA INVALID — STOPPING"; exit 1; }
git rev-parse -q --verify "$C^{commit}" >/dev/null || { echo "CANDIDATE IS NOT A COMMIT — STOPPING"; exit 1; }
```

## 1a. Entry gate

On `feat/v2.16-phase-71`, before any pull request. Per D-07 the release is held while any required live check is pending or failed; this fence recomputes the live verdict from the `## Checks` table of 71-LIVE.md with the same script as 71-10 Task 3's verify.

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
test "$(git rev-parse --show-toplevel)" = /Users/julianamacbook/turingmind-code-review || { echo "NOT THE MAIN CHECKOUT — STOPPING"; exit 1; }
test "$(git rev-parse --git-dir)" = .git || { echo "IN A WORKTREE, NOT THE MAIN CHECKOUT — STOPPING"; exit 1; }
test "$(git branch --show-current)" = "feat/v2.16-phase-71" || { echo "WRONG BRANCH — STOPPING"; exit 1; }
D=$( { ls -d .planning/phases/71-release-gate-publication-readiness \
          .planning/milestones/v2.16-phases/71-release-gate-publication-readiness 2>/dev/null || true; } | head -1)
test -n "$D" || { echo "PHASE 71 FOLDER NOT FOUND — STOPPING"; exit 1; }
C=$(sed -n 's/^candidate: //p' "$D/71-CANDIDATE.md")
[[ "$C" =~ ^[0-9a-f]{40}$ ]] || { echo "CANDIDATE SHA INVALID — STOPPING"; exit 1; }
# live verdict, recomputed from the checks table (71-10 Task 3 script)
python3 -I - "$D/71-LIVE.md" "$D/71-LIVE-PLAN.md" <<'PY' || { echo "LIVE VERDICT DOES NOT READ pending 0; failed 0 OR DISAGREES WITH THE TABLE — STOPPING"; exit 1; }
import re, sys
IDS = ("L66-1 L66-2 L67-1 L67-2 L67-3 L68-1 L68-2 L68-3 L68-4 L68-5 L68-6 L68-7 L68-8 "
       "L69-SA01 L69-1 L69-2 L69-3 L69-4 L69-5 L70-1 L70-2 L70-3 L70-4 L70-5 PRC-1").split()
RULED = re.compile(r"^(OFFLINE-ONLY|NOT-REQUIRED) \(owner ruling \d{4}-\d{2}-\d{2}\)$")
def rows(path, heading):
    text = open(path, encoding="utf-8").read()
    m = re.search(r"^## %s[^\n]*\n(.*?)(?=^## |\Z)" % re.escape(heading), text, re.S | re.M)
    if not m:
        sys.exit("%s: no '## %s' section" % (path, heading))
    out = []
    for line in m.group(1).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("|") and cells and re.fullmatch(r"(?:L\d\d|PRC)-[A-Z0-9]+", cells[0]):
            out.append(cells)
    return text, out
live_text, live = rows(sys.argv[1], "Checks")
_, plan = rows(sys.argv[2], "Required checks")
bad = []
keys = [(r[0], r[1]) for r in live]
if len(set(keys)) != len(keys):
    bad.append("duplicate check/sub-row in 71-LIVE.md")
if set(keys) != {(r[0], r[1]) for r in plan}:
    bad.append("check/sub-row set differs from 71-LIVE-PLAN.md: %s" % sorted(set(keys) ^ {(r[0], r[1]) for r in plan}))
for i in IDS:
    if i not in {k[0] for k in keys}:
        bad.append("no row for %s" % i)
n = {"PASS": 0, "FAIL": 0, "PENDING": 0}
ruled = []
for r in live:
    v = r[-1]
    if v in n:
        n[v] += 1
    elif RULED.match(v):
        ruled.append("%s/%s" % (r[0], r[1]))
    else:
        bad.append("%s/%s: verdict %r is not PASS, FAIL, PENDING or an owner-ruled status" % (r[0], r[1], v))
total = sum(n.values())
want = "REQUIRED: %d of %d PASS; pending %d; failed %d" % (n["PASS"], total, n["PENDING"], n["FAIL"])
got = re.findall(r"^REQUIRED: .*$", live_text, re.M)
if got != [want]:
    bad.append("verdict line %r does not match the table, which gives %r" % (got, want))
if n["PENDING"] or n["FAIL"]:
    bad.append("required rows not PASS: pending %d, failed %d — the release is held (D-07)" % (n["PENDING"], n["FAIL"]))
print(want, "| owner-ruled, not counted:", ", ".join(ruled) or "none")
sys.exit("\n".join(bad) if bad else 0)
PY
LIVE=$(cat "$D/71-LIVE.md")
grep -Eq '^REQUIRED: [0-9]+ of [0-9]+ PASS; pending 0; failed 0$' <<<"$LIVE" || { echo "LIVE VERDICT LINE IS NOT pending 0; failed 0 — STOPPING"; exit 1; }
test "$(tail -n 1 "$D/71-CANDIDATE-REVIEW.md")" = "Open owner stops: 0" || { echo "71-CANDIDATE-REVIEW.md DOES NOT END 'Open owner stops: 0' — STOPPING"; exit 1; }
REPLAY=$(cat "$D/71-REPLAY.md")
grep -q '^unexplained differences: none$' <<<"$REPLAY" || { echo "71-REPLAY.md LACKS 'unexplained differences: none' — STOPPING"; exit 1; }
if grep -q '^## Gate failures' <<<"$REPLAY"; then echo "71-REPLAY.md HAS A GATE FAILURES SECTION — STOPPING"; exit 1; fi
if ! git diff --quiet "$C" HEAD -- . ':(exclude).planning'; then
  echo "TREE CHANGED SINCE CANDIDATE — STOPPING"
  git diff --name-only "$C" HEAD -- . ':(exclude).planning'
  exit 1
fi
if git rev-parse -q --verify refs/tags/v2.16 >/dev/null; then echo "LOCAL TAG v2.16 EXISTS — STOPPING"; exit 1; fi
if [ -n "$(git ls-remote --tags origin refs/tags/v2.16)" ]; then echo "REMOTE TAG v2.16 EXISTS — STOPPING"; exit 1; fi
NPR=$(gh pr list --repo thejuran/vibe-check --head feat/v2.16-phase-71 --state all --json number --jq length)
test "$NPR" = 0 || { echo "A PULL REQUEST ALREADY EXISTS FOR feat/v2.16-phase-71 — STOPPING"; exit 1; }
echo "entry gate passed: main checkout, feat/v2.16-phase-71, live verdict pending 0; failed 0, review stops 0, replay clean, tree equals C, no tag, no pull request"
BASH
```

If the live verdict fails, the release is held (D-07). The phase's success criterion 3 treats a pending required check as blocking the readiness claim; the only ways forward are a fix in this phase (a new candidate) or the owner reclassifying that check as not required.

## 1b. Phase verification

On the branch, no pull request yet. Run, in this order:

1. The phase-goal verification that execute-phase runs at the end of a phase: the `bm-verifier` agent on Phase 71, writing `71-VERIFICATION.md`. Expected front matter: `status: passed` with `publish_status: pending close`; the publish clause of success criterion 4 is reported as prepared and not performed (as the 2.15.0 phase verification did).
2. `/bm:secure-phase 71` (security enforcement is on by default and verify-work requires its result). Expected: `71-SECURITY.md` with `threats_open: 0`.
3. `/bm:verify-work 71`.

Gaps or open threats are a stop for the owner. When verify-work reaches its transition step (it offers to complete the phase, or prompts "Phase 71 has incomplete plans"), answer `Continue current phase` and do not run transition.md: phase completion happens once, in step 1e, after the owner decision.

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
test "$(git branch --show-current)" = "feat/v2.16-phase-71" || { echo "WRONG BRANCH — STOPPING"; exit 1; }
D=$( { ls -d .planning/phases/71-release-gate-publication-readiness \
          .planning/milestones/v2.16-phases/71-release-gate-publication-readiness 2>/dev/null || true; } | head -1)
test -n "$D" || { echo "PHASE 71 FOLDER NOT FOUND — STOPPING"; exit 1; }
V="$D/71-VERIFICATION.md"; S="$D/71-SECURITY.md"
test -f "$V" || { echo "71-VERIFICATION.md MISSING — STOPPING"; exit 1; }
grep -q '^status: passed' "$V" || { echo "71-VERIFICATION.md IS NOT status: passed — STOPPING"; exit 1; }
if grep -q '^has_blocking_gaps: true' "$V"; then echo "71-VERIFICATION.md HAS BLOCKING GAPS — STOPPING"; exit 1; fi
test -f "$S" || { echo "71-SECURITY.md MISSING — STOPPING"; exit 1; }
grep -Eq '^threats_open: 0$' "$S" || { echo "71-SECURITY.md DOES NOT HOLD threats_open: 0 — STOPPING"; exit 1; }
git diff --quiet HEAD -- .planning/STATE.md .planning/ROADMAP.md .planning/REQUIREMENTS.md .planning/PROJECT.md || { echo "COMPLETION STATE WRITTEN BEFORE STEP 1e — STOPPING"; exit 1; }
echo "phase verification passed, threats_open: 0, no completion state written"
BASH
```

## 1c. Milestone audit

Run `/bm:audit-milestone v2.16` on the branch. The fence stops on the report's status line only (the word alone also appears in a passing report's prose).

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
test "$(git branch --show-current)" = "feat/v2.16-phase-71" || { echo "WRONG BRANCH — STOPPING"; exit 1; }
A=$( { ls .planning/v2.16-MILESTONE-AUDIT.md .planning/milestones/v2.16-MILESTONE-AUDIT.md 2>/dev/null || true; } | head -1)
test -n "$A" || { echo "v2.16 AUDIT REPORT NOT FOUND — STOPPING"; exit 1; }
if grep -q '^status: gaps_found' "$A"; then echo "MILESTONE AUDIT FOUND GAPS — STOPPING"; exit 1; fi
sed -n 's/^status: //p' "$A" | head -1
echo "milestone audit has no gaps_found status"
BASH
```

## 1d. Owner decision

71-12 Task 1 fills the verification and audit lines of 71-SIGNOFF.md with the results of steps 1b and 1c; 71-12 Task 2 asks the owner for go or no-go (AskUserQuestion, main session) and writes `Status: SIGNED OFF (owner, YYYY-MM-DD)` or `Status: NO-GO (owner, YYYY-MM-DD)`. This comes after the live batch, the verification and the audit, and before any tag (D-07, D-08).

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
D=$( { ls -d .planning/phases/71-release-gate-publication-readiness \
          .planning/milestones/v2.16-phases/71-release-gate-publication-readiness 2>/dev/null || true; } | head -1)
test -n "$D" || { echo "PHASE 71 FOLDER NOT FOUND — STOPPING"; exit 1; }
test -f "$D/71-SIGNOFF.md" || { echo "71-SIGNOFF.md NOT FOUND — STOPPING"; exit 1; }
grep -q '^Status: SIGNED OFF (owner, ' "$D/71-SIGNOFF.md" || { echo "NOT SIGNED OFF — STOPPING"; exit 1; }
if grep -q '^Phase verification: pending' "$D/71-SIGNOFF.md"; then echo "SIGN-OFF PAGE STILL SHOWS VERIFICATION PENDING — STOPPING"; exit 1; fi
if grep -q '^Milestone audit: pending' "$D/71-SIGNOFF.md"; then echo "SIGN-OFF PAGE STILL SHOWS AUDIT PENDING — STOPPING"; exit 1; fi
echo "signed off by the owner"
BASH
```

On no-go the runbook ends here: nothing is archived or published.

## 1e. Milestone archive on the branch (skip its tag)

Still on `feat/v2.16-phase-71`, before any pull request. In this order:

1. Planning updates that must reach `origin/main`: in ROADMAP.md, a new backlog entry **999.56** for the carried review items listed in 71-RELEASE-RECORD.md `## Carried` (999.52 was taken by the live batch's CLEAN-TREE ruling), and the live outcome notes under 999.50 (`/review 12` observed in R4; the L68-4 archive notice came late and lacked the re-review advice) and 999.51 (SA-01: custom settings took effect live, L69-SA01; WR-03: the hook with its script present ran in a live session, L70-3 normal-session). In 71-RELEASE-RECORD.md, set `## Publish status` to `signed off (owner, YYYY-MM-DD); release pull request, tag and GitHub release pending (runbook steps 4 to 7)`.
2. Write `71-12-SUMMARY.md` with its publish section marked pending.
3. Close plan 71-12 and Phase 71 in the planning files, in this order, in the forms execute-phase.md and execute-plan.md use. These three commands stand in for execute-plan's closing steps, which are not run for 71-12:
   - `bm-sdk query roadmap.update-plan-progress 71 71-12 complete`
   - `bm-sdk query requirements.mark-complete GATE-07 GATE-08 GATE-09`
   - `bm-sdk query phase.complete 71`

   A line a command left unchanged is edited by hand to the result the fence below asserts, and nothing else.

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
test "$(git branch --show-current)" = "feat/v2.16-phase-71" || { echo "WRONG BRANCH — STOPPING"; exit 1; }
RM=$(cat .planning/ROADMAP.md); RQ=$(cat .planning/REQUIREMENTS.md); ST=$(cat .planning/STATE.md)
grep -qF -- '- [x] 71-12-PLAN.md' <<<"$RM" || { echo "ROADMAP: 71-12 NOT TICKED — STOPPING"; exit 1; }
if grep -q '^- \[ \] 71-' <<<"$RM"; then echo "ROADMAP: AN UNTICKED 71- PLAN REMAINS — STOPPING"; exit 1; fi
grep -q '^- \[x\] \*\*Phase 71:' <<<"$RM" || { echo "ROADMAP: PHASE 71 LINE NOT TICKED — STOPPING"; exit 1; }
for g in GATE-07 GATE-08 GATE-09; do
  grep -q "^- \[x\] \*\*$g\*\*" <<<"$RQ" || { echo "REQUIREMENTS: $g NOT TICKED — STOPPING"; exit 1; }
done
if grep -Eq '\| GATE-0[789] \| Phase 71 \| Pending \|' <<<"$RQ"; then echo "REQUIREMENTS: A GATE ROW STILL READS Pending — STOPPING"; exit 1; fi
grep -q '^  completed_phases: 6$' <<<"$ST" || { echo "STATE: completed_phases IS NOT 6 — STOPPING"; exit 1; }
echo "plan 71-12, GATE-07..09 and Phase 71 closed in the planning files"
BASH
```

4. Run `/bm:complete-milestone v2.16` on the branch. **Decline its tag step and its tag push** (this project's `git.create_tag` is on, so the workflow will offer the tag): that tag would sit on the branch tip, which a squash merge leaves off main. The tag is made in step 6, on `origin/main`, after the tree-identity check. Confirm that no tag was made:

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
test "$(git branch --show-current)" = "feat/v2.16-phase-71" || { echo "WRONG BRANCH — STOPPING"; exit 1; }
if git rev-parse -q --verify refs/tags/v2.16 >/dev/null; then echo "LOCAL TAG v2.16 EXISTS (complete-milestone tagged the branch) — delete it with 'git tag -d v2.16' before continuing — STOPPING"; exit 1; fi
if [ -n "$(git ls-remote --tags origin refs/tags/v2.16)" ]; then echo "REMOTE TAG v2.16 ALREADY EXISTS — STOPPING"; exit 1; fi
echo "no v2.16 tag yet — OK"
BASH
```

5. PLANNING-FORMAT.md check (`/Users/julianamacbook/Documents/Codex/planning/PLANNING-FORMAT.md`): STATE.md is truthful with a fresh `last_updated`; ROADMAP.md shows v2.16 shipped with the merge date (the date of this step; the steps run in one sitting, so it is expected to equal the merge date — if the merge lands on a later day, the step 10 record commit corrects it) and no active milestone.

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
RM=$(cat .planning/ROADMAP.md); ST=$(cat .planning/STATE.md)
grep -q '^- ✅ v2\.16 Publication readiness' <<<"$RM" || { echo "ROADMAP DOES NOT SHOW v2.16 SHIPPED — STOPPING"; exit 1; }
if grep -q '^- 🚧 ' <<<"$RM"; then echo "ROADMAP STILL HAS AN ACTIVE MILESTONE — STOPPING"; exit 1; fi
TODAY=$(date -u +%Y-%m-%d)
grep -q "^last_updated: \"$TODAY" <<<"$ST" || { echo "STATE last_updated IS NOT TODAY ($TODAY) — STOPPING"; exit 1; }
test -d .planning/milestones/v2.16-phases/71-release-gate-publication-readiness || { echo "PHASE FOLDER NOT ARCHIVED — STOPPING"; exit 1; }
echo "planning files: v2.16 shipped, no active milestone, STATE fresh"
BASH
```

6. Commit with `git add -f` (new `.planning` files) and `git add -u`, and push the branch: `git push -u origin feat/v2.16-phase-71`.

Consequence: these files say "shipped" on the branch only. They become public, and true, at the merge in step 4. If the runbook stops between 1e and the merge, the branch stays unmerged and `origin/main` says nothing false. If a new candidate is then needed, `git revert` the step 1e commits first so the phase folder is back in place.

## 2. Freshness

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
D=$( { ls -d .planning/phases/71-release-gate-publication-readiness \
          .planning/milestones/v2.16-phases/71-release-gate-publication-readiness 2>/dev/null || true; } | head -1)
test -n "$D" || { echo "PHASE 71 FOLDER NOT FOUND — STOPPING"; exit 1; }
C=$(sed -n 's/^candidate: //p' "$D/71-CANDIDATE.md")
[[ "$C" =~ ^[0-9a-f]{40}$ ]] || { echo "CANDIDATE SHA INVALID — STOPPING"; exit 1; }
if ! git diff --quiet "$C" HEAD -- . ':(exclude).planning'; then
  echo "TREE CHANGED SINCE CANDIDATE — STOPPING"
  git diff --name-only "$C" HEAD -- . ':(exclude).planning'
  exit 1
fi
test -z "$(git status --porcelain -- plugins README.md docs .github)" || { echo "UNCOMMITTED CHANGES UNDER SHIPPED PATHS — STOPPING"; exit 1; }
echo "HEAD equals C outside .planning — OK"
BASH
```

If it fails: a shipped file changed after the gates ran. That is a new candidate: rebuild 71-CANDIDATE.md, re-run the offline gates and the affected live checks on it (D-08), and the owner signs off again.

## 3. Dependency re-check

No action (D-11): the three commands of 71-06.

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
echo "== open Dependabot alerts"
gh api repos/thejuran/vibe-check/dependabot/alerts --jq '[.[] | select(.state=="open")] | length' 2>&1 || echo "(exit $?)"
echo "== open Dependabot pull requests"
gh pr list --repo thejuran/vibe-check --author app/dependabot --state open 2>&1 || echo "(exit $?)"
echo "== shipped runtime"
python3 -I .github/scripts/stdlib_only.py plugins/vibe-check
BASH
```

Expected: alerts HTTP 403 "Dependabot alerts are disabled for this repository"; no open Dependabot pull request; `41 shipped .py files; third-party imports: none` (71-06 printed 38; the three helpers added later, `headblob.py`, `prhead.py` and `codex_line.py`, make 41, as G5 on C recorded). No repository or account setting is changed. If an open Dependabot pull request or a readable open alert appears, surface it to the owner before step 4 (a runtime dependency fix would be a new candidate).

## 4. Release pull request

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
D=$( { ls -d .planning/phases/71-release-gate-publication-readiness \
          .planning/milestones/v2.16-phases/71-release-gate-publication-readiness 2>/dev/null || true; } | head -1)
test -n "$D" || { echo "PHASE 71 FOLDER NOT FOUND — STOPPING"; exit 1; }
C=$(sed -n 's/^candidate: //p' "$D/71-CANDIDATE.md")
[[ "$C" =~ ^[0-9a-f]{40}$ ]] || { echo "CANDIDATE SHA INVALID — STOPPING"; exit 1; }
test "$(git branch --show-current)" = "feat/v2.16-phase-71" || { echo "WRONG BRANCH — STOPPING"; exit 1; }
BODY=$(mktemp "${TMPDIR:-/tmp}/pr71.XXXXXX")
{
  printf 'vibe-check 2.16.0 — publication readiness (Phases 66 to 71).\n'
  printf '\n## Release gates (candidate %s)\n\n' "${C:0:8}"
  printf -- '- Full offline suite on the candidate: 5709 passed, 3 recorded macOS skips, 0 failed\n'
  printf -- '- Scorer replay against 2.15.0: 170 runs, 0 differences; score.py unchanged\n'
  printf -- '- Every repair reproduced on 2.15.0 and held by a regression test; every difference from 2.15.0 is on the intended list (unexplained differences: none)\n'
  printf -- '- Hook matrix on Python 3.11 and 3.14: 104 passed on both; local plugin validation passes with api.github.com declared\n'
  printf -- '- Live batch on the candidate: 50 of 50 required checks PASS; pending 0; failed 0 (2 rows offline-only by owner ruling)\n'
  printf -- '- Standard-library-only runtime; Dependabot alerts disabled for this repository, no open Dependabot pull request\n'
  printf -- '- Owner sign-off after phase verification and the milestone audit\n'
  printf '\nClaude developer-portal submission was not performed. It needs separate owner authorization.\n'
  printf '\n🤖 Generated with [Claude Code](https://claude.com/claude-code)\n'
} > "$BODY"
git push -u origin feat/v2.16-phase-71
gh pr create --repo thejuran/vibe-check --base main --head feat/v2.16-phase-71 --title "release: vibe-check 2.16.0 — publication readiness" --body-file "$BODY"
rm -f "$BODY"
BASH
```

Wait for CI, then run the check fence. A pull request that was pushed and then opened has each job twice (a push run and a pull_request run), so the fence never counts passing rows: the unique names among rows that start `offline (` must be exactly `offline (3.11)` and `offline (3.14)`, and no `offline (` row may be outside the pass bucket.

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
PR=$(gh pr view feat/v2.16-phase-71 --repo thejuran/vibe-check --json number --jq .number)
test -n "$PR" || { echo "NO PULL REQUEST FOUND — STOPPING"; exit 1; }
HEAD_SHA=$(gh pr view "$PR" --repo thejuran/vibe-check --json headRefOid --jq .headRefOid)
test "$HEAD_SHA" = "$(git rev-parse HEAD)" || { echo "PULL REQUEST HEAD $HEAD_SHA IS NOT LOCAL HEAD — STOPPING"; exit 1; }
gh pr checks "$PR" --repo thejuran/vibe-check --watch || true
ROWS=$(gh pr checks "$PR" --repo thejuran/vibe-check --json name,bucket) || true
test -n "$ROWS" || { echo "NO CHECK ROWS READ — STOPPING"; exit 1; }
NAMES=$(jq -c '[.[] | select(.name | startswith("offline (")) | .name] | unique' <<<"$ROWS")
test "$NAMES" = '["offline (3.11)","offline (3.14)"]' || { echo "REQUIRED CHECK NAMES ARE $NAMES, NOT offline (3.11) AND offline (3.14) — STOPPING"; exit 1; }
NOTPASS=$(jq '[.[] | select((.name | startswith("offline (")) and .bucket != "pass")] | length' <<<"$ROWS")
test "$NOTPASS" = 0 || { echo "$NOTPASS offline ROW(S) NOT IN THE PASS BUCKET — STOPPING"; exit 1; }
gh run list --repo thejuran/vibe-check --commit "$HEAD_SHA" --workflow offline-suite.yml --json event,conclusion,url \
  --jq '.[] | "\(.event) \(.conclusion) \(.url)"'
echo "G12 PASS: offline (3.11) and offline (3.14) green on pull request #$PR head $HEAD_SHA"
BASH
```

Record G12 in 71-RELEASE-RECORD.md (the G12 row: the run URL, the summary line from the log, and PASS) in the step 10 record commit, not on the branch, so no commit is pushed between this check and the merge. If any commit is pushed after the check, run the check fence again on the new head. If the check is red, stop: a qualifying failure is a new candidate and needs the owner's go.

Then squash merge, as the owner's sign-off selection allows: with `Merge: when green` merge now; with `Merge: ask first` show the pull request and the check result and ask the owner again (AskUserQuestion in the main session) before merging.

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
PR=$(gh pr view feat/v2.16-phase-71 --repo thejuran/vibe-check --json number --jq .number)
test -n "$PR" || { echo "NO PULL REQUEST FOUND — STOPPING"; exit 1; }
HEAD_SHA=$(gh pr view "$PR" --repo thejuran/vibe-check --json headRefOid --jq .headRefOid)
test "$HEAD_SHA" = "$(git rev-parse HEAD)" || { echo "PULL REQUEST HEAD MOVED SINCE THE CHECK — re-run the check fence — STOPPING"; exit 1; }
gh pr merge "$PR" --repo thejuran/vibe-check --squash
BASH
```

## 5. Tree identity

`origin/main` must ship C byte for byte outside `.planning`.

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
D=$( { ls -d .planning/phases/71-release-gate-publication-readiness \
          .planning/milestones/v2.16-phases/71-release-gate-publication-readiness 2>/dev/null || true; } | head -1)
test -n "$D" || { echo "PHASE 71 FOLDER NOT FOUND — STOPPING"; exit 1; }
C=$(sed -n 's/^candidate: //p' "$D/71-CANDIDATE.md")
[[ "$C" =~ ^[0-9a-f]{40}$ ]] || { echo "CANDIDATE SHA INVALID — STOPPING"; exit 1; }
git fetch origin
if ! git diff --quiet "$C" origin/main -- . ':(exclude).planning'; then
  echo "origin/main DIFFERS FROM THE CANDIDATE:"
  git diff --name-only "$C" origin/main -- . ':(exclude).planning'
  echo "TREE IDENTITY FAILED — STOPPING"
  exit 1
fi
echo "origin/main ships the gated candidate byte for byte"
BASH
```

Do not tag if this fails. Treat whatever differs as a new candidate.

## 6. Tag origin/main

Never the branch tip.

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
git fetch origin
if git rev-parse -q --verify refs/tags/v2.16 >/dev/null; then echo "LOCAL TAG v2.16 EXISTS — STOPPING"; exit 1; fi
if [ -n "$(git ls-remote --tags origin refs/tags/v2.16)" ]; then echo "REMOTE TAG v2.16 EXISTS — STOPPING"; exit 1; fi
git tag -a v2.16 origin/main -m "vibe-check 2.16.0 — publication readiness"
test "$(git rev-parse 'v2.16^{commit}')" = "$(git rev-parse origin/main)" || { echo "TAG NOT ON origin/main — STOPPING"; exit 1; }
git push origin v2.16
BASH
```

## 7. GitHub release

Do not skip: the tag alone leaves the release page on 2.15.0.

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
NOTES=$( { ls .planning/phases/71-release-gate-publication-readiness/71-RELEASE-NOTES.md \
           .planning/milestones/v2.16-phases/71-release-gate-publication-readiness/71-RELEASE-NOTES.md 2>/dev/null || true; } | head -1)
test -n "$NOTES" || { echo "71-RELEASE-NOTES.md NOT FOUND — STOPPING"; exit 1; }
gh release create v2.16 --repo thejuran/vibe-check --verify-tag --latest --title "v2.16 — Publication readiness" --notes-file "$NOTES"
BASH
```

Use the notes file exactly as signed off.

## 8. Remote verification

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
git fetch origin --tags
PJ=$(git show origin/main:plugins/vibe-check/.claude-plugin/plugin.json)
grep -qF '"version": "2.16.0"' <<<"$PJ" || { echo "origin/main plugin.json IS NOT 2.16.0 — STOPPING"; exit 1; }
test -n "$(git ls-remote --tags origin refs/tags/v2.16)" || { echo "TAG v2.16 NOT ON THE REMOTE — STOPPING"; exit 1; }
test "$(git rev-parse 'v2.16^{commit}')" = "$(git rev-parse origin/main)" || { echo "TAG v2.16 DOES NOT POINT AT origin/main — STOPPING"; exit 1; }
gh release view v2.16 --repo thejuran/vibe-check >/dev/null || { echo "GITHUB RELEASE v2.16 MISSING — STOPPING"; exit 1; }
LATEST=$(gh release list --repo thejuran/vibe-check --exclude-drafts --limit 20 --json tagName,isLatest --jq '.[] | select(.isLatest) | .tagName')
test "$LATEST" = "v2.16" || { echo "LATEST RELEASE IS '$LATEST', NOT v2.16 — STOPPING"; exit 1; }
RM=$(git show origin/main:.planning/ROADMAP.md)
grep -q '^- ✅ v2\.16 Publication readiness' <<<"$RM" || { echo "origin/main ROADMAP DOES NOT SHOW v2.16 SHIPPED — STOPPING"; exit 1; }
if grep -q '^- 🚧 ' <<<"$RM"; then echo "origin/main ROADMAP STILL HAS AN ACTIVE MILESTONE — STOPPING"; exit 1; fi
REC=.planning/milestones/v2.16-phases/71-release-gate-publication-readiness/71-RELEASE-RECORD.md
RECTXT=$(git show "origin/main:$REC") || { echo "RELEASE RECORD NOT ON origin/main AT $REC — STOPPING"; exit 1; }
grep -qF 'Claude developer-portal submission was not performed. It needs separate owner authorization.' <<<"$RECTXT" || { echo "RELEASE RECORD ON origin/main LACKS THE NOT-SUBMITTED STATEMENT — STOPPING"; exit 1; }
echo "remote: main 2.16.0, tag v2.16 on origin/main, release v2.16 (Latest), roadmap shipped, not-submitted statement on main — OK"
BASH
```

## 9. Update the installed plugin

```bash
bash -s <<'BASH'
set -euo pipefail
claude plugin update vibe-check@thejuran
BASH
```

Then check the installed record:

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
git fetch origin
MAIN=$(git rev-parse origin/main)
python3 -I - "$MAIN" <<'PY'
import json, os, sys
main = sys.argv[1]
d = json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")))
entries = d.get("plugins", d).get("vibe-check@thejuran", [])
if not entries:
    sys.exit("vibe-check@thejuran NOT INSTALLED — STOPPING")
e = entries[0]
ok = e.get("version") == "2.16.0" and e.get("gitCommitSha") == main
print("installed", e.get("version"), e.get("gitCommitSha"), "origin/main", main)
sys.exit(0 if ok else "INSTALLED PLUGIN NOT 2.16.0 AT origin/main — STOPPING")
PY
BASH
```

If the version is still 2.15.0 or the commit lags, the registry is stale: `claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran`, then check again. A full relaunch of Claude Code is the owner's step (a same-process reload does not pick up a new plugin version).

## 10. Clean up and record

Realign local `main` only after asserting it is an ancestor of the merged branch, and never with a hard reset.

```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
git fetch origin
git merge-base --is-ancestor main feat/v2.16-phase-71 || { echo "LOCAL main HAS COMMITS NOT IN feat/v2.16-phase-71 — STOPPING"; exit 1; }
git switch main
git reset --keep origin/main
test "$(git rev-parse main)" = "$(git rev-parse origin/main)" || { echo "main NOT AT origin/main — STOPPING"; exit 1; }
git branch -D feat/v2.16-phase-71
if [ -n "$(git ls-remote --heads origin feat/v2.16-phase-71)" ]; then
  git push origin --delete feat/v2.16-phase-71
fi
git fetch --prune
BR=$(git branch -a)
if grep -q 'feat/v2.16-phase-71' <<<"$BR"; then echo "BRANCH STILL PRESENT — STOPPING"; exit 1; fi
echo "branch removed locally and on GitHub; main realigned to origin/main"
BASH
```

Then one commit on local `main` records the publish result, in the archived phase folder `.planning/milestones/v2.16-phases/71-release-gate-publication-readiness/`: the release record's `## Publish status` (pull request number, squash commit, tag, release, installed version) and its G12 row (run URL, summary line, PASS); the GATE-09 row of 71-VALIDATION.md; the publish section of 71-12-SUMMARY.md; and the shipped date in ROADMAP.md and STATE.md if the merge landed on a later day than step 1e. Commit with `git add -f`.

Path of that commit to `origin/main`: protected `main` takes no direct push, so this commit stays on local `main` and reaches `origin/main` inside the first branch cut from local `main` for the next milestone, through that branch's pull request. Precedent for a merge record reaching `origin/main` through a later pull request: `67e2e4ec`, the Phase 70 merge record, which was committed on this phase's branch and travels in this release pull request. The ancestor assert in the next close protects the new commit. Until then GitHub itself (the pull request, the tag, the release) is the public record, and `origin/main` already states that 2.16.0 shipped and that portal submission was not performed.

Last item, after that commit and after every other planning edit: the Roadmaps page check. Open http://localhost:8088 if it is reachable and confirm there is no "Planning files disagree" box. If it is not reachable, record that instead of claiming the page was checked.

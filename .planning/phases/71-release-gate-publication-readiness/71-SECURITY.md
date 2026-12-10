---
phase: 71
slug: release-gate-publication-readiness
status: verified
threats_open: 0
asvs_level: 1
created: 2026-12-09
candidate: 36a937fd0bf91826d11e284237384a1ad7f55042
register_authored_at_plan_time: true
publish_status: not run (runbook steps 1d to 10 pending); fence-type mitigations are present, not exercised
---

# Phase 71 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.
> Audited before the release (plan 71-12 Task 1, runbook step 1b). HEAD `0863fb5f` equals C `36a937fd` outside `.planning` (`git diff --quiet "$C" HEAD -- . ':(exclude).planning'` exit 0); shipped paths clean; `origin/main` is still `3400e72c`; no `v2.16` tag locally or on origin; no pull request for `feat/v2.16-phase-71`.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| reviewed repository → hook start-up | a repository may plant files where a relative script path resolves (D-20) | planted script files |
| hook payload (stdin) → hook scripts | untrusted JSON from any tool call in any session | tool-call JSON |
| Claude Code hook runtime → plugin scripts | exec form, no shell; exit code and `onFailure` decide allow or block | exit status, one stderr line |
| plugin install folder → hook scripts | a damaged install must block, not silently allow | script presence/size |
| plugin → network | `gh` calls from the plugin's review steps; Codex traffic through the owner's own account | PR diffs (api.github.com), reviewed diff (OpenAI, opt-in) |
| README / release notes → users and portal reviewers | text must not overclaim protection or mention the portal | user-facing claims |
| lock tests / gate records → release decision | the owner decides on records, not on code | test results, hashes |
| GitHub branch → installed test plugin | candidate fetched from a sha-pinned ref | plugin tree |
| live session output → tracked records | transcripts may hold tokens or private paths | hashes and short quotes only |
| local branch → protected main → public tag/release | the one-way publish path; marketplace `ref: main` feeds users' installs | published plugin tree |

---

## Threat Register

76 rows: 64 distinct T-71 ids plus the per-plan supply-chain row T-71-SC (one per plan, 12). "Fence" = mitigation present as written in 71-CLOSE-RUNBOOK.md / 71-12-PLAN.md, **not yet exercised** (the publish has not run).

| Threat ID | Category | Component | Disposition | Mitigation / evidence | Status |
|-----------|----------|-----------|-------------|-----------------------|--------|
| T-71-01 | Elevation of privilege | relative/unexpanded plugin root runs a planted script | accept | AR-71-01 (D-20); pinned two-sided in `test_hook_invocation_safe.py::HookRelativePath` (literal d5acc19 vs live, planted → runs on both) | closed |
| T-71-02 | Tampering | decorative harness | mitigate | `test_hook_invocation_safe.py::HookHarness` (`test_control_always_allow_stays_fail_open`, `test_mutant_field_ignored_is_caught`) and `HookFailClosed::test_mutant_always_allow`; always-allow control row CTRL in 71-HOOK-DECISION.md:90; targeted run passed | closed |
| T-71-03 | Repudiation | modelled onFailure rows claimed as observed | mitigate | `## Offline model, not observed` at 71-HOOK-DECISION.md:267; observed counterparts in 71-LIVE.md `## Offline-model rows now observed` (:378), e.g. hook timeout observed in H (10.04 s) | closed |
| T-71-04 | Denial of service | exit 1 under onFailure blocks every session | mitigate | `gitguard_entry.py:69-87` `except BaseException` → REFUSE 2; `gitguard.py:1232-1245` `classify` never raises, `hook_main` fail-closed `except Exception` (:1471); `HookExitCodes::test_odd_payloads_exit_0_or_2` + deep-payload mutants; passed | closed |
| T-71-05 | Tampering | one script emptied/replaced | mitigate | `gitguard_entry.py:45-56` `script_problem` (abs, isfile, size 0, OSError); `gitguard.py:1609-1626` `_entry_script_problem` before reading stdin; `ENTRY_MUTANTS` (one per clause) + cross-check-removed mutant in `HookEntryCheck`; passed | closed |
| T-71-06 | Elevation of privilege | review agent runs/edits `gitguard_entry.py` | mitigate | `test_gitguard.py:1899` `test_gitguard_entry_is_refused_like_other_plugin_scripts`; edits by review agents denied via `DENY_TOOLS` in `hook_main`; passed | closed |
| T-71-07 | Information disclosure | traceback/stdin in block message | mitigate | fixed `RECOVERY_LINE` / `MISSING_SCRIPT_LINE` naming only the path; `assert_recovery_line` asserts one line and `assertNotIn("Traceback")` (`test_hook_invocation_safe.py:260-270`) | closed |
| T-71-08 | Tampering | lock that cannot fail | mitigate | per-clause mutants: `test_portal_rule_mutants`, `ENTRY_MUTANTS`, `HookFailClosed` mutants, `fail_open_rows` control; passed | closed |
| T-71-09 | Repudiation | "same as 2.15.0" one-sided | mitigate | `HookDifferential`, `HookRelativePath`, `HookExitCodes::test_old_hook_exit_1_set_is_listed` run literal d5acc19 via `thi.materialize_v215`; blob identity `test_helper_invocation_safe.py::test_materializer_is_literal_d5acc19` | closed |
| T-71-10 | Elevation of privilege | relative-path protection lost without record | accept | AR-71-02; recorded in 71-RELEASE-RECORD.md:97 (D-20) | closed |
| T-71-11 | Spoofing | before-side pinned to unreachable commit | mitigate | `test_gitguard.py:1540-1561` `OLD_HOOKS_BLOBS` + `hooks_json_at` blob-id assertion; `git merge-base --is-ancestor 3400e72c origin/main` re-run by auditor: exit 0 | closed |
| T-71-12 | Tampering | hook silently off | mitigate | `hooks/hooks.json`: two exec-form entries, each `"onFailure": "block"`, mutual checks; `HookFailClosed` green | closed |
| T-71-13 | Tampering | both scripts emptied: not blocked | accept | AR-71-03; stated in README.md:56,70, plugin README:40, 71-RELEASE-NOTES.md:20 | closed |
| T-71-14 | Denial of service | Python missing blocks every session | accept | AR-71-04; README.md:56, plugin README:40, notes:19 give the way out | closed |
| T-71-15 | Spoofing | README overclaims | mitigate | `test_readme_setup.py` `TESTED_CASE_TERMS` (:179), `test_fail_closed_overclaim_mutant_each_readme` (:1324); passed | closed |
| T-71-16 | Elevation of privilege | shell injection through hook command | mitigate | `command: "python3"`, fixed `args`, no shell; `portal_rule_problems` clean on live file (`TestHooksJson`); passed | closed |
| T-71-17 | Information disclosure | undeclared network destination | mitigate | `plugin.json` `network.hosts: ["api.github.com"]`; plugin README:42 names it; `test_readme_setup.py::test_live_readme_names_every_declared_host` + host-removed mutant | closed |
| T-71-18 | Spoofing | over/under-declared hosts | mitigate | `test_package_limits.py::manifest_problems` exact list; `test_hosts_not_exact`, `test_openai_host_added_mutant`; passed | closed |
| T-71-19 | Tampering | polyglot/oversized icon | mitigate | `test_package_limits.py::png_problems` (signature, IHDR, size, square), `test_live_icon_is_a_valid_png`; passed | closed |
| T-71-20 | Repudiation | icon committed without owner | mitigate | 71-ICON-SELECTION.md (verbatim AskUserQuestion selection, 2026-12-01, sha256 `427c72d7…`) committed `7996e87c` before icon commit `39ab6905`; shipped `icon.png` sha256 matches | closed |
| T-71-21 | Repudiation | gates on another tree | mitigate | C recorded once in 71-CANDIDATE.md; `git diff --quiet "$C" HEAD -- . ':(exclude).planning'` in runbook 1a/2 fences; holds now | closed |
| T-71-22 | Spoofing | README claims unmeasured live check | mitigate | `KNOWN_LIMITS_FORBIDDEN` (`test_readme_setup.py:210`), `test_public_claims.py` `V216_NOT_MEASURED` lock; passed (34) | closed |
| T-71-23 | Information disclosure | secrets pushed with branch | mitigate | phase branch only; token-shape `git grep` over the phase folder, plugin and README: no hits; records carry hashes | closed |
| T-71-24 | Tampering | vulnerable runtime dependency | accept | AR-71-05; `stdlib_only.py`: "41 shipped .py files; third-party imports: none" (re-run); Dependabot 403 stated in 71-RELEASE-RECORD.md:103 | closed |
| T-71-25 | Elevation of privilege | push to main/merge/tag without owner | mitigate | process rule; `origin/main` still `3400e72c`, no tag, no PR (checked) | closed |
| T-71-26 | Repudiation | gates on non-candidate tree | mitigate | tree-identity assert in every runbook fence; candidate id in 71-GATES-36a937fd.txt header | closed |
| T-71-27 | Spoofing | typed number in record | mitigate | raw output in 71-GATES-36a937fd.txt / 71-REPLAY.md; auditor re-ran stdlib gate (41, matches runbook step 3 expectation) | closed |
| T-71-28 | Tampering | unexplained difference waved through | mitigate | 71-REPLAY.md:609 `unexplained differences: none`; no `## Gate failures`; runbook 1a asserts both | closed |
| T-71-29 | Tampering | scope creep via review | mitigate | every fix round tied to a dated owner ruling (SA-01, IN-07, L69-3-G, PR-CARRY-*, X-LINE, REV-678, REV-9, REV-10 in 71-LIVE-PLAN.md) | closed |
| T-71-29b | Tampering | fix diff becomes candidate unreviewed | mitigate | Rounds 1–8: code + `Security review:` lines in 71-CANDIDATE-REVIEW.md:253–387. **Rounds 9 (`902b1758..afb79956`) and 10 (`afb79956..36a937fd`, the shipped C): code review only (71-FIX9/71-FIX10-REVIEW.md); no security review recorded.** | Rounds 1–8: code + `Security review:` lines in 71-CANDIDATE-REVIEW.md. Rounds 9 (`902b1758..afb79956`) and 10 (`afb79956..36a937fd`): independent code reviews 71-FIX9-REVIEW.md and 71-FIX10-REVIEW.md, and the security review 71-FIX9-10-SECURITY-REVIEW.md (2026-12-09: no exploitable vulnerability; two info notes, fail safe, carried), recorded as `Security review (round 9 …)` and `Security review (round 10 …)` lines in 71-CANDIDATE-REVIEW.md | closed 
| T-71-30 | Information disclosure | review output quoting secrets | accept | AR-71-06 | closed |
| T-71-31 | Tampering | installing non-candidate | mitigate | sha-pinned `git-subdir` marketplace; S0 recheck on 36a937fd: `gitCommitSha` = C, `diff -r` vs `git archive C` empty (71-LIVE.md:335) | closed |
| T-71-32 | Information disclosure | tokens committed with evidence | mitigate | only `.md` + two gate `.txt` tracked in the phase folder; no `.jsonl`; token-shape grep clean | closed |
| T-71-33 | Tampering | user install/cache altered | mitigate | local-scope installs; before/after user-scope listing equal (71-LIVE.md `## Cache restored`) | closed |
| T-71-34 | Repudiation | failed/unrun check reported passed | mitigate | verdict table states; auditor recomputed: `REQUIRED: 50 of 50 PASS; pending 0; failed 0` | closed |
| T-71-35 | Elevation of privilege | sessions in bypass mode | mitigate | launch lines `--permission-mode manual --allowedTools …` (71-LIVE.md Setup) | closed |
| T-71-36 | Spoofing | outward artefacts / reclassification without owner | mitigate | 71-LIVE-PLAN.md `## Owner rulings (D-22)`: AskUserQuestion, change-nothing option first, verbatim selections | closed |
| T-71-36b | Spoofing | modelled hook case listed as tested | mitigate | hook timeout observed in H: L70-3 hook-timeout PASS (71-LIVE.md:440) | closed |
| T-71-37 | Repudiation | failed/unrun check reported passed | mitigate | as T-71-34 | closed |
| T-71-38 | Tampering | session on a still-broken cache | mitigate | restore + `diff -r` vs `git archive` after each break (71-LIVE.md Setup/Evidence) | closed |
| T-71-39 | Information disclosure | secrets in evidence | mitigate | as T-71-32 | closed |
| T-71-40 | Tampering | carry-over via auto-memory | mitigate | memory folders asserted absent/empty before each launch (71-LIVE.md Setup, S0 recheck) | closed |
| T-71-41 | Spoofing | outward artefacts beyond owner's choice | mitigate | only D-22 item (a) repo created; deleted, `gh repo view` → not found (71-LIVE.md `## Cache restored`) | closed |
| T-71-42 | Information disclosure | Codex/GitHub credentials in records | mitigate | readiness by status line only (71-LIVE.md `### X`); 71-10 verify token-shape grep; auditor grep clean | closed |
| T-71-43 | Information disclosure | private code sent to OpenAI | mitigate | session X on throwaway repo A under `~/.b3/` with synthetic change | closed |
| T-71-44 | Repudiation | verdict line overstating table | mitigate | recompute script in runbook 1a; auditor ran it: exit 0, matches `REQUIRED:` line | closed |
| T-71-45 | Tampering | test install left active | mitigate | auditor read `installed_plugins.json`: no `vc-rc71` key; `vibe-check@thejuran` 2.15.0 user; `known_marketplaces.json` no `vc-rc71` | closed |
| T-71-46 | Spoofing | notes/record claim unrun check | mitigate | hold rule; record lists portal rows not run (71-RELEASE-RECORD.md:76-89); notes greps for portal/submission/ids/`$` clean (see Observation 1) | closed |
| T-71-47 | Information disclosure | portal status/internal ids in notes | mitigate | 71-11 Task 1 forbidden-term greps pass on 71-RELEASE-NOTES.md | closed |
| T-71-48 | Elevation of privilege | publishing on relayed/auto/stale approval | mitigate | runbook 1d fence (`^Status: SIGNED OFF (owner, `, no pending lines); 71-12 Task 2 human-action stop — fence, not yet exercised (71-SIGNOFF.md reads `Status: AWAITING OWNER`) | closed |
| T-71-49 | Tampering | releasing with a pending check | mitigate | runbook 1a verdict recompute — fence, not yet exercised as a run of step 1a (auditor ran its Python block read-only: pass) | closed |
| T-71-49b | Tampering | check count inflated by push+PR runs | mitigate | runbook step 4 `jq … unique` names + pass-bucket fence; 71-12 Task 3 verify — fence, not yet exercised | closed |
| T-71-49c | Repudiation | planning records reach main early or never | mitigate | runbook 1e commits on branch before PR; revert rule — fence, not yet exercised | closed |
| T-71-50 | Tampering | destructive git in runbook | mitigate | runbook:486-488 `is-ancestor` then `reset --keep`; no `reset --hard` / force-push in runbook; 71-11 Task 2 verify passes | closed |
| T-71-51 | Elevation of privilege | publish without owner / auto-selected | mitigate | 71-12 Task 2 `checkpoint:human-action` with `no-go` first, auto-advance excluded; runbook 1d fence — fence, not yet exercised | closed |
| T-71-52 | Tampering | main ships non-candidate | mitigate | runbook step 2 freshness, step 5 `git diff --quiet "$C" origin/main …`, 71-12 Task 3 verify — fence, not yet exercised | closed |
| T-71-53 | Tampering | tag not on main | mitigate | runbook 1e declines complete-milestone tag + no-tag fence; step 6 tags `origin/main`, asserts `v2.16^{commit}` = `origin/main`; step 8 — fence, not yet exercised | closed |
| T-71-54 | Tampering | required checks bypassed/stale/inflated | mitigate | step 4 unique-names fence, head = local HEAD before merge — fence, not yet exercised | closed |
| T-71-55 | Repudiation | publish claimed / portal implied | mitigate | 71-VERIFICATION.md `publish_status: pending close — nothing published`; step 8 + Task 3 verify read GitHub, `origin/main`, installed record; exact not-submitted sentence (71-RELEASE-RECORD.md:89) — fence, not yet exercised | closed |
| T-71-56 | Tampering | clean-up loses local commits | mitigate | step 10 `is-ancestor` then `reset --keep`; 71-12 process rule "never `--hard`, never force-push" — fence, not yet exercised | closed |
| T-71-57 | Information disclosure | secrets in PR body/notes | accept | AR-71-07 | closed |
| T-71-58 | Repudiation | sign-off on unchecked records | mitigate | 71-VERIFICATION.md `status: passed`; runbook 1d fence rejects `Phase verification: pending` / `Milestone audit: pending` — fence, not yet exercised (audit not run) | closed |
| T-71-59 | Repudiation | final state stranded locally | mitigate | runbook 1e + steps 5/8 (`origin/main` ROADMAP shipped, record sentence) — fence, not yet exercised | closed |
| T-71-60 | Tampering | closing step rewrites STATE/ROADMAP after publish | mitigate | 71-12 process rule waives execute-plan closing steps; runbook 1b `git diff --quiet HEAD -- .planning/STATE.md …` and 1e assert fence — fence, not yet exercised | closed |
| T-71-SC (×12, plans 01–12) | Tampering | npm/pip/cargo installs | accept | AR-71-08 | closed |

*Status: open · closed*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

Targeted test runs by the auditor on HEAD (= C outside `.planning`): `test_hook_invocation_safe.py -k "HookExitCodes or HookEntryCheck or HookHarness or HookFailClosed or HookRelativePath or HookResidual"` 34 passed / 42 subtests; `test_gitguard.py -k "TestHooksJson or entry_is_refused"` 10 passed / 24 subtests; `test_package_limits.py test_readme_setup.py` 113 passed / 104 subtests; `test_public_claims.py` 34 passed / 18 subtests.

---

## Open Threats

None. T-71-29b, open at the first audit (2026-12-09: rounds 9 and 10 lacked a security review on record), closed by 71-FIX9-10-SECURITY-REVIEW.md the same day.

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-71-01 | T-71-01 | Relative/unexpanded plugin root: the exec form returns to 2.15.0 behaviour; pinned two-sided (`HookRelativePath`); kept out of user text | owner ruling D-20 (71-HOOK-DECISION.md:221), verified by bm-security-auditor | 2026-12-09 |
| AR-71-02 | T-71-10 | Same as AR-71-01, carried to the internal release record (71-RELEASE-RECORD.md:97) | owner ruling D-20 | 2026-12-09 |
| AR-71-03 | T-71-13 | Both scripts 0 bytes is not blocked: measured limit of every compliant form; stated in both READMEs and the notes | D-15/D-16/D-19 (71-04-PLAN) | 2026-12-09 |
| AR-71-04 | T-71-14 | Python missing blocks every matched call; way out (install Python / reinstall / disable) stated in both READMEs and the notes | owner ruling D-19 | 2026-12-09 |
| AR-71-05 | T-71-24 | Stdlib-only runtime (gate: 41 files, no third-party imports); Dependabot disabled is stated, not changed | D-11 (71-06-PLAN) | 2026-12-09 |
| AR-71-06 | T-71-30 | Review records quote code from a public repository that holds no secret | plan-time disposition (71-07-PLAN) | 2026-12-09 |
| AR-71-07 | T-71-57 | PR body and notes are built from committed public files holding no secret (token-shape grep clean) | plan-time disposition (71-12-PLAN) | 2026-12-09 |
| AR-71-08 | T-71-SC (×12) | No package installed by the plugin; CI installs only the pinned `pytest==9.0.3` (`offline-suite.yml:42`), actions pinned by commit sha | plan-time disposition (every plan) | 2026-12-09 |

*Accepted risks do not resurface in future audit runs.*

---

## Unregistered Flags

No SUMMARY (71-01..71-11) has a `## Threat Flags` section; 71-12 has no SUMMARY yet (expected).

WARNING (non-blocking): three shipped helpers added by fix rounds after the plans were written have no T-71 register entry: `scripts/headblob.py` (round 6, L69-3-G), `scripts/prhead.py` (round 7, PR-CARRY-FIX), `scripts/codex_line.py` (rounds 8–10). Rounds 6–8 recorded security reviews of them (71-CANDIDATE-REVIEW.md:347, :365, :387); rounds 9–10 did not (T-71-29b).

Informational: 71-07-SUMMARY.md:93 notes a hook payload that is not one JSON object is still allowed (pre-existing, same as 2.15.0; maps to the hook's documented fail-open rule for non-review callers).

## Observations (not threats)

1. The 71-11 Task 1 verify as written now exits 1 on its exact-sentence check (`Each fix was reproduced on 2.15.0 and verified …`): 71-RELEASE-NOTES.md:35 was later reworded to a narrower claim ("Each fix has a reproduction against 2.15.0 … the Codex outcome line's counting rule on later passes is verified by offline tests only"). Every security-relevant grep in that verify (portal, submission, internal ids, relative-path item, `$` amounts, older versions) passes.
2. 71-12-PLAN Task 3 names backlog entry `999.52` and its verify greps `^### 999.52: `, while the runbook (step 1e) and 71-VERIFICATION.md use `999.56` because 999.52 is taken. The verify will pass on the existing 999.52 entry, so it does not check that the carried-items entry was added.
3. As in 2.15.0, tracked `.planning/` records hold absolute home-directory paths and ride the release PR to public `main`; no credential, token or email found.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-09 | 76 | 75 | 1 (T-71-29b) | bm-security-auditor (pre-release, runbook step 1b; candidate 36a937fd) |
| 2026-12-09 | 76 | 76 | 0 | main session: T-71-29b closed by the security review of rounds 9 and 10 (71-FIX9-10-SECURITY-REVIEW.md); its two info notes carried to the Phase 71 backlog entry |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed (T-71-29b closed 2026-12-09)
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-09 (pre-release; publish fences present, not yet exercised)

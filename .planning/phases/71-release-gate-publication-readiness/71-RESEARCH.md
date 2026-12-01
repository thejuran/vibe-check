# Phase 71: Release gate — publication readiness - Research

**Researched:** 2026-12-01
**Domain:** Release gating (offline replay and differentials against 2.15.0, live Claude Code sessions via tmux, close-and-publish workflow) plus four portal-prep changes (README hook text, `network.hosts`, icon, hook form)
**Confidence:** HIGH for workflow, evidence inventory and doc-verified Claude Code behaviour; MEDIUM for the live-batch run grouping and the `onFailure` behaviour in a real session (documented, not yet observed)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Live checks (GATE-08)
- **D-01:** The owner APPROVED running the whole queued live batch in this phase (2026-12-01). All checks draw from one usage pool, so there is no free/paid split. This message is the owner-approved bounded proposal GATE-08 requires.
- **D-02:** Bound: run each queued check **once**, minimal runs. One review run may cover several checks where it legitimately can. **Stop and ask** before any re-run, a retry after a failure, or any check not on the queued list. Record what each run used (count and kind of runs, plus usage where it can be read).
- **D-03:** **Every queued non-portal check is REQUIRED** for the publication-readiness claim. The queued list, which the planner must compile exactly from the sources below, is:
  - 66: live shape-1 journey; live Close out refusal (66-VERIFICATION.md Deferred Items)
  - 67: 3 checks (67-HUMAN-UAT.md)
  - 68: 8 checks, including SA-01 digits-only args in a GSD project (999.50) and WR-01 fix-loop re-entries (68-HUMAN-UAT.md)
  - 69: SA-01, the 06-config fence never prints CONFIG_JSON (69-HUMAN-UAT.md, ROADMAP 999.51)
  - 70: the non-portal Pending rows of 70-CANDIDATE-CHECKS.md: marketplace install of the exact candidate plus relaunch; live `/review` and `/deep-review` Codex lines and the `--all` estimate; in-session hook blocking cases plus a normal session still working; `python3` off PATH observation; a real Codex launch after sign-in
- **D-04:** Portal checks (portal Validate including its hook-path check, name availability, safety scan and policy review) go on a **separate "needs portal authorization" list** that does NOT block the claim. The claim is worded as **"ready to submit; portal checks not yet run"**, never as portal-validated.
- **D-05:** Claude drives the live sessions through **tmux** (the Phase 41–43 pattern) and captures the output as evidence. The owner steps in only for what Claude cannot do, such as the Codex sign-in. Park the clone's auto-memory before measurement-style sessions (see memory note phase40-batch1-validation-findings).
- **D-06:** If a live check fails: **stop, show the owner what it printed**, state whether it falls under one of the four fix-worthy classes (reproduced gate failure, data loss, silent finding loss, broken required workflow), and recommend fix-now or known-limit. **The owner rules before anything changes.** A failed required check blocks the claim until it is fixed.

#### Release gating (GATE-07, GATE-09)
- **D-07:** **Hold the release** until every required check has passed. 2.16.0 is not tagged or released while any required check is pending or failed. Consequence: recording a required-check failure as a known limit holds the release indefinitely, so the only ways forward are a fix in this phase or an explicit owner reclassification of that check as not required.
- **D-08:** Order: build the candidate (including D-12..D-16 changes), then run offline gates and replay on the exact candidate commit, then install the exact candidate and run the live batch, then record the results, and only then tag and release. Live checks run **before** tagging. If any code changes after a live check (a fix under D-06), the offline gates and the affected live checks re-run on the new candidate. Each re-run counts as a re-run under D-02, so ask first.
- **D-09:** Publishing otherwise follows the standing directive and the existing workflow: release PR, tree-identity check, tag on `origin/main`, `gh release create`, plugin update and relaunch. This holds once D-07 allows it. The internal release record states that Claude developer-portal submission was **not performed** and needs separate owner authorization (GATE-09).
- **D-10:** GATE-07 evidence: one reproduction per implemented repair that fails on 2.15.0 and a regression that passes on the candidate. Unchanged-code controls pass on both. Investigation-only leads close with documented non-reproduction, with no artificial failure. The full applicable offline suite and the replay against 2.15.0 run on the exact candidate commit. Every difference maps to an intended repair, and any unexplained difference blocks. Reuse the per-phase REPLAY.md and VERIFICATION evidence where the code is unchanged. The new D-12..D-16 changes need their own repro and regression.
- **D-11:** Release-time dependency review per the global rule: Dependabot is disabled for vibe-check (alerts API 403). State that, plus the stdlib-only runtime, in the release decision. Change no setting.

#### Portal-prep leftovers (owner pulled all four into this phase)
- **D-12:** Fix the README hook text that says **"four tested cases"** (root README line ~55, and the matching text in the plugin README or shared setup section) so it truthfully lists every tested case after the hook decision in D-15. Update its wording-lock tests.
- **D-13:** Declare **`network.hosts`** in `plugin.json` accurately for what the plugin's hooks and commands reach, which clears the validator's "Hosts not declared" advice. Claude decides exactly what to declare, from evidence. Codex reaches OpenAI through the separate Codex plugin, and the declaration must not overclaim or underclaim.
- **D-14:** Add a listing **icon: a simple single-colour checkmark mark** that reads well at small sizes, made to the portal's documented size and format rules. **Show it to the owner before committing.** The portal uses the icon file only once, at the first save, so this is the listing icon.
- **D-15:** Revisit the **hook `sh -c` form** (70-04 FALLBACK / D-14 conflict). **Portal compliance wins**: if research again finds no compliant form that blocks every failure case, switch to the compliant two-entry form (C5 from 70-04, or a better compliant form if research finds one). The cases it cannot block (from 70-04: all scripts 0 bytes, all scripts are directories) become documented user-facing limits in both READMEs and the release notes. This reverses Phase 70 D-14a. This hook change needs a 2.15.0/candidate repro and regression under D-10, and the in-session hook checks (D-03) run on the new form.

#### Release notes wording
- **D-16:** Known limits: list in plain language **every limit a user could actually hit**, for example `python3` off PATH means the hook can't run, the D-15 hook cases, and any user-visible carried items. Internal code-review leftovers (999.46–999.51 internals) stay in the backlog and out of the notes.
- **D-17:** The release notes **do not mention** the Claude plugin directory or portal. The "not submitted" statement lives only in the internal release record (D-09).
- **D-18:** The verification line in the notes is a **single short line**, such as "Each fix was reproduced on 2.15.0 and verified on 2.16.0 by offline tests and in a real Claude Code session". It must be true when written: no live claim unless the live batch passed. Details stay in the release record.

### Claude's Discretion
- Exact `network.hosts` contents (D-13)
- Run grouping, meaning which review run covers which checks (D-02)
- Release-record file layout, keeping offline and live in separate sections and the portal list separate
- Mechanics of installing the exact candidate before tagging (marketplace pins `ref: main`, so use a local or branch install that is tree-identical to the candidate)
- Version bump to 2.16.0 (plugin.json is still 2.15.0)

### Deferred Ideas (OUT OF SCOPE)
- Portal submission, portal Validate, name availability, safety scan and policy review: need separate owner authorization (GATE-09 / D-04)
- Internal code-review leftovers 999.46–999.51: stay in the backlog
- Reviewer efficiency milestone: conditional, its own gate
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| GATE-07 | Each implemented repair has a reproduction failing on 2.15.0 and a regression passing on the candidate; unchanged-code controls pass on both; investigation-only leads close with documented non-reproduction; full applicable offline suite and replay against 2.15.0 run on the exact candidate; every difference accounted; unexplained difference blocks | §"GATE-07 repair inventory" (per-phase repro/differential selectors already in the tree, literal-d5acc19 materializers), §"New repairs D-12..D-15: repro design", §"Offline gate set (G-rows)" |
| GATE-08 | Offline and live evidence recorded separately; live checks only under approved bounded proposal; pending required checks block the readiness claim | §"Compiled live-check list", §"Live batch run grouping", §"Exact-candidate install", §"Release record layout" |
| GATE-09 | Ships through the existing close-and-publish workflow; portal submission not authorized | §"Close-and-publish runbook (adapted from 65-CLOSE-RUNBOOK.md)", §"Portal list" |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

No `./CLAUDE.md` in the repo; no `.claude/skills` or `.agents/skills`. The owner's global `~/.claude/CLAUDE.md` binds:

- **Security (absolute):** no hardcoded secrets; never log tokens or auth headers (relevant when capturing tmux panes and transcripts: redact any token lines, never commit transcripts); never pass user input to a shell without an allowlist.
- **Releases:** before the version bump or tag, review open Dependabot alerts and PRs and surface them in plain terms. For vibe-check the alerts API returns 403 (verified this session: `"Dependabot alerts are disabled for this repository."`); state that plus the stdlib-only runtime (D-11). Change no setting.
- **Division of labour:** technical decisions are Claude's; product decisions (scope, what correct behaviour looks like) are the owner's. "Looks good" is not code review. Two findings below change user-facing behaviour and must go to the owner as plain-language decisions (see Open Questions 1 and 2).
- **Planning format:** follow `/Users/julianamacbook/Documents/Codex/planning/PLANNING-FORMAT.md`; refresh STATE.md `last_updated`; at ship, ROADMAP shows v2.16 shipped and no active milestone.
- **NAS / docker rules:** not applicable.

Standing memory directives that act as constraints here: milestone close always publishes (merge, tag on origin/main, push, `gh release create`); run test, security and deep review on the release commits **before** the publish plan; one branch/PR per phase (`feat/v2.16-phase-71`, delete after merge); executors never push, merge, tag or release, and a relayed approval does not count (publish from the main session); run every shell fence as `bash -s <<'BASH' … BASH` (the Bash tool here runs zsh); mutation-test every new lock; "same as version X" claims need a two-sided differential against the literal old procedure; verify installed vibe-check version equals the repo before any live run, and a resync needs a full relaunch; park `~/.claude/projects/<slug>/memory` before each measurement session; check the phase success criteria before offering any known-limit waiver.

## Summary

Phase 71 is mostly assembly, not invention. Every repair from Phases 66–70 already has a reproduction against the **literal** 2.15.0 procedure (helpers, fences and hooks materialized byte-for-byte from `d5acc19` inside the tests) and a closed list of intended differences in each phase's REPLAY.md. GATE-07 becomes: re-run those selectors, the full suite and the scorer replay on one exact candidate commit, and write one consolidated table that maps every difference to a named repair. The only genuinely new GATE-07 work is the repro/regression pairs for the D-12..D-15 changes.

The most consequential research finding is for D-15. The current Claude Code hooks reference documents an **`"onFailure": "block"`** field on command hooks (Claude Code v2.1.295+; this machine runs 2.1.333). With it, a hook that cannot start, exits with any code other than 0 or 2, or times out **blocks** the tool call. Combined with the compliant two-entry C5 form, it closes the "all scripts are directories" case and the `python3`-off-PATH case. It leaves only "every script is a 0-byte file". The local validator accepts the field and rejects a bogus value, which shows the field is schema-checked. This is a "better compliant form" in D-15's own terms. But it flips the accepted D-14c limit: with `python3` missing, every Bash, edit and agent call in every session would be **blocked** instead of allowed. It also gives up one Phase 70 protection, the SA-02 relative-path check. Both are user-facing behaviour changes, so the owner must decide before the hook is rewritten (Open Questions 1 and 2).

The rest is settled. The validator accepts `"network": {"hosts": ["api.github.com"]}`, which clears the "Hosts not declared" advice; `gh` was observed contacting only `api.github.com` for `pr view` and `pr diff`. The icon must be a square PNG or JPEG, 512–2048 px, under 2 MB, with no SVG or WebP; a stdlib-generated PNG at `.claude-plugin/icon.png` clears `ICON_MISSING`. The exact candidate can be installed through the real marketplace code path, before tagging, from a temporary local marketplace whose `git-subdir` source pins `sha: <C>`. The v2.15 close runbook (`65-CLOSE-RUNBOOK.md`) is a working, step-by-step template; it needs only renaming, the 3.11/3.14 required checks, and the live-batch precondition.

**Primary recommendation:** Build one candidate C with D-12..D-16 plus the 2.16.0 bump, gated on an owner ruling for the hook form (recommend C5 + `onFailure: "block"`). Run code review and security review on C **before** the live batch. Run the offline G-gates on C. Install C through a temporary `git-subdir`+`sha` marketplace at local scope in throwaway repos. Run the live batch in about 9 tmux sessions grouped as below. Record offline, live and portal sections separately. Then reuse 65-CLOSE-RUNBOOK.md steps 2–10 with the v2.16 names.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Git-safety hook decision (allow/block) | Claude Code hook runtime (exec-form PreToolUse) | Plugin script `gitguard.py` | Claude Code spawns the entry, so its exit and `onFailure` semantics decide fail-open versus fail-closed. The script decides only when it runs |
| Hook-file integrity check (missing/0-byte/dir) | Second hook entry (`gitguard_entry.py check`) | `gitguard.py` prefix check | No inline program is allowed, so each entry can only check the *other* file |
| Network disclosure | `plugin.json` `network.hosts` | README "What it runs, sends and fetches" | The field is a disclosure only ("doesn't allow or block any host") |
| Listing icon | `plugin.json` `icon` + `.claude-plugin/icon.png` | — | Read by the directory only; Claude Code ignores it at load |
| Repro/regression evidence | Offline pytest suite (literal-d5acc19 materializers) | `replay.py diff` | Tests already encode the two-sided differentials |
| Live behaviour evidence | Real Claude Code sessions in tmux on the installed candidate | Transcript JSONL + provenance check | Model-obeys-prose behaviour is unobservable offline |
| Release | GitHub (PR, required checks, tag, release) driven from the main session | Marketplace `ref: main` | Branch protection requires `offline (3.11)` + `offline (3.14)` |

## Standard Stack

No new packages. Everything is already in the repo or on the machine.

### Core
| Tool | Version (verified) | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pytest | 9.0.3 (local and CI pin) | Offline suite, differentials, locks | Existing CI pin `python -m pip install pytest==9.0.3` |
| Python | 3.14.5 local; 3.11 via `uv python find 3.11` | Suite on both supported versions | CI matrix `['3.11', '3.14']` |
| Claude Code CLI | 2.1.333 | `claude plugin validate`, live sessions, marketplace install | `onFailure` needs ≥ 2.1.295, `network` needs ≥ 2.1.328 [CITED: code.claude.com/docs/en/hooks; /plugins/manifest-reference] |
| gh | 2.86.0 | PR, checks, release, branch-protection reads | Existing runbook |
| tmux / caffeinate | present | Drive live sessions; keep machine awake | Phase 41–43/65 pattern |
| `replay.py` | in repo | Scorer replay vs `rev:d5acc19` | Phase 65–70 precedent |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Temp marketplace install of C | `--plugin-dir <snapshot>` (Phase 65 method) | `--plugin-dir` does not exercise the marketplace install, cache path or relaunch, so it cannot satisfy the 70 row "marketplace install of the exact candidate" |
| Stdlib PNG writer for the icon | ImageMagick/PIL | Adds a tool or a package; stdlib `zlib`+`struct` writes a valid PNG (verified: the validator accepted a 512×512 RGBA PNG) |

**Installation:** none.

## Package Legitimacy Audit

No external packages are installed by this phase. slopcheck was not run (nothing to check). pytest 9.0.3 is the existing CI pin.

**Packages removed:** none. **Packages flagged:** none.

## Architecture Patterns

### System Architecture Diagram

```
 D-12..D-16 edits + 2.16.0 bump ──► candidate C (40-hex, recorded in 71-CANDIDATE.md)
          │                                   │
          │ (owner ruling on hook form first) │
          ▼                                   ▼
 code review + security review on C ──fix?──► new C (loop; each loop re-runs below)
          │ clean
          ▼
 OFFLINE GATES on C (main checkout, tree == C outside .planning)
   G1 full suite (3 roots) ─ G2 left-out Mac tests ─ G3 phase differentials 66..70
   G4 replay diff vs rev:d5acc19 + candidate guardrail ─ G5 stdlib-only
   G6 validator on git-archive export (icon, hosts) ─ G7 D-15 hook matrix ─ CI 3.11+3.14
          │ all PASS, no unexplained difference
          ▼
 EXACT-CANDIDATE INSTALL  (temp marketplace: git-subdir url=vibe-check.git path=plugins/vibe-check
                           ref=feat/v2.16-phase-71 sha=C; install --scope local in throwaway repos;
                           vibe-check@thejuran disabled at the same local scope)
          │ provenance: cache tree == git archive C ; installed_plugins gitCommitSha == C
          ▼
 LIVE BATCH (tmux, fresh process per session, memory parked, manual permission mode)
   H hook session ─ P python3-off-PATH ─ R1..R6 review sessions ─ X Codex session
          │ any FAIL ──► stop, show owner, classify (4 classes), owner rules (D-06) ─► fix ⇒ new C
          │ all REQUIRED PASS
          ▼
 RELEASE RECORD (Offline | Live | Portal-needs-authorization | Not submitted) + RELEASE NOTES
          ▼
 runbook: freshness assert ─ Dependabot note ─ release PR ─ required checks green ─ owner OK ─
          squash ─ tree identity (plugins/vibe-check, README.md) ─ tag v2.16 on origin/main ─
          gh release create --latest ─ remote verify ─ claude plugin update + relaunch ─ cleanup
```

### Recommended record layout (Claude's discretion)

```
.planning/phases/71-release-gate-publication-readiness/
├── 71-CANDIDATE.md          # `candidate: <40-hex>`, plugins tree id, Dependabot/stdlib note, version
├── 71-HOOK-DECISION.md      # D-15 measured table (C5 vs C5+onFailure vs F1 vs 2.15.0), owner ruling
├── 71-REPLAY.md             # OFFLINE: G-gates, consolidated GATE-07 repair table, unexplained = none
├── 71-LIVE-PLAN.md          # compiled queued list (exact source rows) + run grouping + stop rules
├── 71-LIVE.md               # LIVE: per-session setup, evidence, verdict per check; usage per run
├── 71-RELEASE-RECORD.md     # sections: Offline | Live | Portal (needs authorization) | Not submitted | Publish status
├── 71-RELEASE-NOTES.md      # user-facing; no portal mention; one verification line
└── 71-CLOSE-RUNBOOK.md      # adapted 65 runbook
```

Phase 65's records are the template: `65-RELEASE-RECORD.md` (gate table + raw output + accepted differences + live smoke + waivers + publish status), `65-LIVE-SMOKE.md` (setup, sessions, evidence E1–E7, carried K-items, verdict, cache restored), and `65-CLOSE-RUNBOOK.md`.

### GATE-07 repair inventory (reuse; re-run on C)

Every old side is materialized from `d5acc19` inside the tests (`test_materializer_is_literal_d5acc19`-style checks), so no worktree at `v2.15` is needed to "fail on 2.15.0". Selectors, verified from each REPLAY.md:

| Phase | Repairs (closed intended-difference list) | Repro on literal 2.15.0 | Differential "only intended" on C |
|---|---|---|---|
| 66 | 999.40 Close out refusal (exact/nearby line); 999.44 shape 1 repaired, shape 2 repaired, shape 3 safely refused; non-ASCII names (owner-kept); WR-01 neighbour re-ask (owner-accepted); Linux non-UTF-8 folder decode | `test_closeout_fresh.py`, `test_decision_continuity*.py` Shape1 | `cd plugins/vibe-check/scripts && pytest -q -p no:cacheprovider -k "DifferentialV215 or only_intended"` (66 record: 12 passed) |
| 67 | 999.27 scope trust: 10 listed differences (67-REPLAY §5 + addendum item 10) | `pytest … test_scope_trust.py test_scope_trust_prose.py -k "repro_999_27 or ancestor"` | `… test_scope_trust_prose.py -k only_intended` |
| 68 | 999.39 R1–R3 + typed id; 999.48 range; OQ-1 typed args; OQ-2 PR ref; 999.45 shapes 1–3; R9; wrong Close out; WR-03 whole-tree key; WR-04 unprintable (68-REPLAY §6 items 1–11) | `… test_scope_bind_prose.py -k repro_` (17 passed) | `… test_scope_bind_prose.py -k only_intended` |
| 69 | 10 entries: startup code (helpers+hook), Tier A refusal, guard/score/config arms, missing-script message, python3-missing notice, silent-fence sentences, `-X utf8` | `… test_helper_invocation_safe.py -k "Repro999_43 or InterpreterFacts"` | `… test_helper_invocation_safe.py test_hook_invocation_safe.py -k differ` |
| 70 | 12 rows (70-REPLAY §4): fence indent <3.14, Codex label, failed line, empty-script-blocked, description, dollar removal, README claims, plugin README, test split, CI matrix, SA-01, SA-02 | 70-REPLAY §5 locks | `-k listed_differences` in helper+hook files |

**Investigation-only leads that close by documented non-reproduction or safe refusal** (no artificial failure, D-10): 999.44 shape 3 (refused); 69 `fix.md` step 0 (already refused on 2.15.0, must-not-differ cell); 69-05 degrade rulings (no row moved to STOP); 999.32 (did not reproduce in the 65 live smoke); 999.51 SA-01 and 999.50 SA-01 (live checks: "fix only if it reproduces"). The consolidated table in 71-REPLAY.md must name each with its evidence.

**Hook listed differences under D-15 change.** `HookDifferential.LISTED_DIFFERENCES` is currently `startup-code, missing-script-message, python3-missing-notice, non-utf8-locale, empty-script-blocked, relative-script-path-blocked`. Under C5 (+/- onFailure) expect: `startup-code` and `non-utf8-locale` kept (same flags); `empty-script-blocked` kept (entry B catches a 0-byte gitguard.py); `missing-script-message` kept only if entry B prints the reinstall line; `python3-missing-notice` changes meaning (blocked with onFailure, otherwise "cannot start" like 2.15.0); **`relative-script-path-blocked` is lost** (see Pitfall 3); new listed differences: `directory-blocked` (onFailure), `python3-missing-blocked` (onFailure), `timeout-blocked` (onFailure). Each must be pinned two-sided.

### New repairs D-12..D-15: repro/regression design

| Change | Fails on 2.15.0 (and on the Phase 70 entry where relevant) | Passes on C | Control on both |
|---|---|---|---|
| D-15 hook form | Static portal-rule check on Phase 70 entry (`3400e72c`, on main) reports inline program/extra variable/wildcard; on `d5acc19` hook rows "directory" (exit 1), "0 bytes" (exit 0), "python3 missing" (cannot start) are NOT BLOCKED | Static check clean; rows blocked per the chosen form; row 1 (28 valid-script cases) equal to 2.15.0 | 28-case valid-script differential equal on both; main-session `git status` allowed |
| D-13 `network.hosts` | `claude plugin validate --profile directory --json` on `git archive v2.15 plugins/vibe-check`: `hosts.declared.plugin == false`, "Hosts not declared" line present | `declared.plugin == true`, `named == [api.github.com]` | `success == true` on both |
| D-14 icon | Same validator run: `ICON_MISSING` warning present | Warning absent; PNG square, 512–2048 px, < 2 MB (parse IHDR in a test) | Validation passed on both |
| D-12 README text | The new lock fails on the Phase 70 sentence ("four tested cases … This covers those four cases only") restored as a mutant | New sentence names every tested case for the chosen form and each D-15 limit | Parity lock (shared setup section identical) holds |
| 2.16.0 bump | — | plugin.json `"version": "2.16.0"`; remote-verify step greps it | — |

The validator is a local CLI; wrap it in a release-record gate (G6), not a unit test (CI has no `claude` binary). The PNG-shape and manifest-field checks can be unit tests (stdlib only).

### D-15 hook form: measured facts and recommendation

Facts (the hooks reference [CITED: code.claude.com/docs/en/hooks], plus 70-04-HOOK-DECISION.md measurements):
- Exec form: with `args`, `command` is spawned with no shell; `${CLAUDE_PLUGIN_ROOT}` is substituted into `command` and each arg as plain text; `CLAUDE_PLUGIN_ROOT` is also exported as an env var.
- Matching hooks run **in parallel**. The doc says exit 2 on PreToolUse "blocks the tool call". That *any one* exit-2 entry blocks is an inference, not a stated rule; the in-session hook check must observe it.
- `onFailure: "block"` (v2.1.295+): counts as failure: can't start, exit other than 0/2, timeout, invalid JSON output. With "block", a PreToolUse failure blocks the call. Message: `PreToolUse:<Tool> hook error: [<cmd>]: failed; blocking because onFailure is "block"` followed by the program's stderr.
- Python exit codes (70-04, 3.11.14 and 3.14.5): missing file → 2; 0-byte file → 0; directory without `__main__.py` → 1; `python3` absent → cannot start.
- Portal checklist [CITED: claude.com/docs/plugins/pre-submission-checklist]: an inline program, another variable, command substitution or wildcard in a hook command **Blocks** ("Command path can't be followed"). A hook that runs a non-shell file from the plugin is **held for a reviewer** ("Scripts the validator couldn't follow"). This also applied to 2.15.0's form and does not block.
- Local validator (2.1.333) on a scratch export with C5 + `onFailure: "block"` on both entries: `✔ Validation passed`. The same with `onFailure: "bogus"`: `✘ Validation failed`, so the field is recognised and schema-checked [VERIFIED: local run this session].

Coverage per form (rows from 70-04; onFailure rows derived from documented semantics, to be measured in Wave 0):

| Row | F1 (Phase 70, non-compliant) | C5 (compliant) | C5 + onFailure block (compliant) |
|---|---|---|---|
| script missing | BLOCKED | BLOCKED | BLOCKED |
| one script 0 bytes | BLOCKED | BLOCKED (other entry exits 2) | BLOCKED |
| one script is a directory | BLOCKED | BLOCKED | BLOCKED |
| plugin root empty/absent, folder empty | BLOCKED | BLOCKED | BLOCKED |
| **all scripts 0 bytes** | BLOCKED | NOT BLOCKED | **NOT BLOCKED** (both exit 0) |
| **all scripts are directories** | BLOCKED | NOT BLOCKED | BLOCKED (exit 1 = failure) |
| **python3 off PATH** | NOT BLOCKED (127) | NOT BLOCKED | **BLOCKED** (can't start) |
| hook timeout (10 s) | NOT BLOCKED | NOT BLOCKED | BLOCKED |
| relative / unexpanded root with a planted repo script | BLOCKED (SA-02) | **runs repo script (as 2.15.0)** | **runs repo script (as 2.15.0)** |
| Claude Code < 2.1.295 | — | — | behaves as C5 [ASSUMED: unknown field ignored] |

**Recommendation:** C5 + `"onFailure": "block"` on both entries, with `gitguard_entry.py check` printing the existing reinstall line when `gitguard.py` is missing, empty, not a regular file or not absolute, so `missing-script-message` survives. The reasons: it is portal-compliant, it is strictly safer than plain C5, and it matches the owner's D-14a "no fail-open" intent. It needs the owner's ruling first, because it turns the accepted D-14c limit (`python3` missing → calls allowed) into "`python3` missing → every Bash, edit and agent call in every session is blocked until Python is installed or the plugin is disabled". If the owner prefers the documented D-15 default (plain C5), the limits are exactly D-15's two cases plus the python3 one. Either way the SA-02 reversal must be shown to the owner (Pitfall 3).

### Exact-candidate install (Claude's discretion; recommended mechanics)

The marketplace `thejuran` (repo `thejuran/marketplace`) lists vibe-check as `git-subdir` with `ref: main`, so it cannot serve C before merge. Use a temporary local marketplace [CITED: code.claude.com/docs/en/plugins/marketplace-reference — `git-subdir` takes `url, path, ref, sha`; with both set, Claude Code checks out `sha`]:

```json
{ "name": "vc-rc71", "owner": {"name": "thejuran"},
  "plugins": [{ "name": "vibe-check",
    "source": { "source": "git-subdir", "url": "https://github.com/thejuran/vibe-check.git",
                "path": "plugins/vibe-check", "ref": "feat/v2.16-phase-71", "sha": "<C>" } }] }
```

Steps: push C first (CI needs it anyway). Write the file at `<scratch>/vc-rc71/.claude-plugin/marketplace.json`. In each throwaway project run `claude plugin marketplace add <scratch>/vc-rc71 --scope local`, `claude plugin disable vibe-check@thejuran --scope local`, `claude plugin install vibe-check@vc-rc71 --scope local`, then a fresh `claude` process. This follows the real marketplace path (download, cache under `~/.claude/plugins/cache/vc-rc71/vibe-check/2.16.0`, relaunch) and does not touch the user-scope 2.15.0 install. Provenance gate: `diff -r` of the cache dir against `git archive C plugins/vibe-check` must be empty (excluding `.in_use`, `__pycache__`). The installed record must show `version 2.16.0` and `gitCommitSha == C`. Every `plugins/vibe-check/` path in each transcript must sit under that cache path (65 E6 method). Clean up after the batch: uninstall at local scope, remove the marketplace, re-enable thejuran. [ASSUMED: `--scope local` disable/install works per project as documented; verify in the H session before any review run.]

### Compiled live-check list (D-03; compile verbatim into 71-LIVE-PLAN.md)

| ID | Source row | Check |
|---|---|---|
| L66-1 | 66-VERIFICATION Deferred #1 | Live shape-1 journey: deferred decision whose line is deleted and the identical text reappears elsewhere is re-asked at pass 2, not kept |
| L66-2 | 66-VERIFICATION Deferred #2 | Live Close out refusal: after an exact/nearby edit to deferred code, `--finalize` refuses, asks for a fresh review, starts no reviewer, writes nothing |
| L67-1..3 | 67-HUMAN-UAT 1–3 | Unconfirmed start asks first (3 options); `TURINGMIND_NONINTERACTIVE=1` stops; normal resume silent with `Reviewed:` line |
| L68-1..8 | 68-HUMAN-UAT 1–8 | Typed-text placement; printed literals reused (`RANGE=`/`PR_REF=`/`NARROW=`/`PHASE_ID=`, owner = `PR_TARGET=`); owner check/record on every route; archive notice + Close out refusal wording; quoted `--all` narrow; `/review 01` and `/review 12` in a GSD project; PR by number then by web address (+ fork-clone outcome); fix-loop re-entries carry `--finalize` / `--close-out-after-rerun` (Phase 0 and 0.6, default with all fixes committed and GSD) |
| L69-SA01 | 69-HUMAN-UAT 3; 999.51 | With a `.vibe-check.toml` setting, observe whether `CONFIG_JSON` reaches the model and the setting takes effect |
| L70-1 | 70-CANDIDATE-CHECKS Pending | Marketplace install of the exact candidate + relaunch |
| L70-2 | same | `/review` and `/deep-review` Codex lines (disclosure, `✗ Codex failed`, quiet/prominent rendering) and the `--all` estimate with no dollar bracket |
| L70-3 | same | In-session hook blocking: script missing, 0 bytes, a directory, plugin folder removed (and "plugin root empty", see Pitfall 6); a correctly installed plugin still lets the main session work |
| L70-4 | same | `python3` off PATH observation |
| L70-5 | same | A real Codex launch after sign-in (owner signs in) |

**Discrepancy the planner must raise with the owner before the batch (D-02 "stop and ask before any check not on the queued list"):** 69-VERIFICATION.md "Deferred Items" lists **five** Phase 69 live checks: (1) hook message with the script missing, (2) config notice shown, (3) guard commands and scorer stop run as written, (4) silent-fence sentences obeyed, (5) WR-03, where a review agent's `git stash pop` is blocked and its `git status` allowed with the script present. ROADMAP 999.51 also says "WR-03 … On the Phase 71 live list". D-03 names only SA-01 for 69. Items 1 and 5 overlap L70-3 and can be observed at no extra run cost. Items 2–4 need fault injection (an empty `CONFIG_PY`/`GUARD_PY`). Recommend one AskUserQuestion: "add 69 items 1 and 5 (no extra runs) / add all five / keep D-03 as written".

### Live batch run grouping (Claude's discretion; minimise reviewer dispatches)

| Session | Kind | Covers | Reviewer runs |
|---|---|---|---|
| S0 | install (no model) | L70-1 install, provenance, relaunch | 0 |
| H | main session, no review | L70-3 normal session works; ask Claude to `ls`, edit a file; Agent tool `vibe-check:bugs` runs `git status` (allowed) and `git stash pop` (blocked, 69 #5 if added); orchestrator breaks the cache script between prompts (rename → missing; truncate → 0 bytes; replace with directory; move plugin folder away), each followed by one `ls`, restore and re-check provenance | 0 (one cheap subagent) |
| P | fresh process, PATH without `python3` | L70-4 | 0 |
| R1 | default `/review` in repo A (planted defect, `.vibe-check.toml` with a visible setting such as `min_confidence`) → defer → commit an edit → `--finalize` | L69-SA01; L66-2 (refusal, no reviewer started); L68-3/4 partial | 1 review |
| R2 | in repo A: delete deferred line, paste identical text elsewhere → `/review` pass 2 | L66-1; L67-3 (silent resume, `Reviewed:` line); L68-3 resume no archive notice | 1 review |
| R3 | repo A clone without the private scope-trust copy: `/review` (answer "stop"), then a `TURINGMIND_NONINTERACTIVE=1` process | L67-1, L67-2 | 0 (stops before reviewers) |
| R4 | GSD repo: `/review 01`, `/review 12` (stop at PR check), `/review 01-setup` → fix-loop: commit fixes → Close out from card; Rerun-with-close-out | L68-6, L68-8 (GSD), L68-1/2 (`PHASE_ID=`) | 1–2 reviews |
| R5 | range + quoted `--all 'src/**/*.py'` (answer the four-way `--all` gate "stop" after reading the estimate) + colliding-branch archive notice | L68-1/2 (`RANGE=`, `NARROW=`), L68-5, L68-4, L70-2 `--all` estimate | 1 review (range) |
| R6 | PR by number then by web address on a small PR; fork-clone variant | L68-7, L68-2 (`PR_REF=`/`PR_TARGET=`) | 1–2 reviews |
| X | `/deep-review` after owner Codex sign-in | L70-2 Codex lines, L70-5 real launch | 1 deep review |

That is about 7–9 reviewer dispatches. R6 needs a real small PR (Open Question 4). `✗ Codex failed` only appears on a launched-but-unusable pass, so in X record what actually printed and do not force a failure without asking (D-02). L68-8's "default review with every fix committed" can ride in R1 if the fix loop is used there.

Per session, record: launch line, Claude Code version, tmux session name, transcript sha256 (main + subagents), provenance count, memory-park path, and usage from the transcript JSONL `usage` fields where present (D-02 "usage where it can be read").

### Close-and-publish runbook (adapt 65-CLOSE-RUNBOOK.md)

Copy steps 1–10 with these substitutions: `feat/v2.16-phase-71`; `71-CANDIDATE.md`; tag `v2.16`, title `v2.16 — Publication readiness`, tag message `vibe-check 2.16.0 — publication readiness`; G12 must require **both** required checks (`offline (3.11)`, `offline (3.14)`; branch protection read this session: `strict: false`, no required reviews, `enforce_admins: false`). Remote-verify greps `"version": "2.16.0"`. The entry gate adds "71-LIVE.md: every REQUIRED row PASS, none pending" (D-07). Keep: skip complete-milestone's in-branch tag; freshness assert `git diff --quiet "$C" HEAD -- . ':(exclude).planning'`; tree identity for `plugins/vibe-check` and `README.md` on `origin/main`; tag `origin/main`, never the branch tip; `gh release create v2.16 --verify-tag --latest --notes-file 71-RELEASE-NOTES.md`; `claude plugin update vibe-check@thejuran` + full relaunch + `installed_plugins.json` check (`version 2.16.0`, `gitCommitSha == origin/main`); delete the branch locally and on GitHub; realign `main` with `reset --keep` after the ancestry assert.

### Anti-Patterns to Avoid
- **Running the live batch before code review/security review on C.** A review fix after the batch creates a new candidate and forces re-runs that need owner approval (D-02/D-08). Review first.
- **Pinning any new test to a phase-branch commit** (e9f0007b and the 70 branch are gone after squash). Use `d5acc19` for 2.15.0 and `3400e72c` (main) for the Phase 70 hook.
- **Counting `--plugin-dir` as the marketplace install** (L70-1).
- **Writing "ready to submit" or any live claim before the batch passes** (D-04, D-18).
- **Mentioning the portal or directory in release notes** (D-17).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| 2.15.0 old side | A `git worktree` at v2.15 per test | Existing `materialize_v215` / literal-d5acc19 materializers | Already blob-checked; reachable from main |
| Hook matrix | New harness | `test_hook_invocation_safe.py` `matrix_rows`/`fail_open_rows`/`valid_script_problems` (already multi-entry; measured C5) | Extend the block rule for `onFailure` entries (any rc ∉ {0,2} or cannot-start blocks) |
| Install the candidate | Hand-copying into the cache (Phase 65 rsync) | Temp marketplace `git-subdir` + `sha` | Exercises the real install path |
| Release steps | New scripts | 65-CLOSE-RUNBOOK.md fences | Proven; each stops on failure |
| Hosts list | Guessing | `claude plugin validate --json` `.hosts` + `GH_DEBUG=api gh …` | Observed, not assumed |
| PNG | Image packages | stdlib `zlib`+`struct` with supersampled anti-aliasing | No dependency; validator-accepted |

## Common Pitfalls

### Pitfall 1: Same-candidate drift between offline gates and live batch
**What goes wrong:** a planning-only or test-only commit lands after the gates, and the record cites a different C.
**How to avoid:** record C once in 71-CANDIDATE.md and read it with `sed -n 's/^candidate: //p'` in every fence. Gate on `git diff --quiet "$C" HEAD -- . ':(exclude).planning'`. Check the cache tree against `git archive C` before each live session.

### Pitfall 2: Modelling `onFailure` offline is not observing it
**What goes wrong:** the harness asserts "exit 1 blocks", but Claude Code treats it differently.
**How to avoid:** the H session must observe the directory case and P must observe the python3 case. Until then the record says "offline model of documented behaviour". The hook docstring's "HOW THE HOOK IS RUN HERE" must be updated to the new block rule.

### Pitfall 3: SA-02 protection silently lost under C5
**What goes wrong:** with no `sh` wrapper, nothing refuses a non-absolute script path. If `${CLAUDE_PLUGIN_ROOT}` were ever left unexpanded, Python would open `${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py` relative to the reviewed repo and run a planted file. This was 2.15.0's behaviour, and the Phase 70 owner ruling (SA-02) closed it.
**How to avoid:** list `relative-script-path-blocked` as a reversed difference (C equals 2.15.0 on that row) and pin it two-sided. Tell the owner in plain terms. Cite the docs that the placeholder is substituted in exec form. The H session's working hook is live evidence of substitution.

### Pitfall 4: A crashing `gitguard.py` now blocks everything (onFailure)
**What goes wrong:** today an uncaught exception (exit 1) fails open for all sessions. With `onFailure: "block"` it blocks the main session too. `hook_main` returns only 0 or 2 for parsed input, but `_is_subagent_call` sits outside its try.
**How to avoid:** add a regression that a malformed or odd payload still exits 0 or 2. Record this as an intended difference.

### Pitfall 5: Stdlib/file-count pins move when a script is added
`gitguard_entry.py` changes `.github/scripts/test_stdlib_only.py` (37 → 38 shipped `.py`), the 69 hook inventory (`Inventory::test_live_hook_carries_the_hook_options`), `test_gitguard.py::TestHooksJson` static contract and mutants, and `HookDoc`/`FailClosed` README locks (`FOUR_CASE_TERMS`, "This covers those four cases only"). It also adds a name to `gitguard._plugin_script_names()`; check that `classify` treats it like the other plugin scripts. Pin moves must be explicit (named in 71-REPLAY), never loosened.

### Pitfall 6: "Plugin root empty" cannot be produced live
Claude Code sets the root itself. Record that row as offline-only in L70-3 (honest partial) and do not mark it live-passed. Ask the owner whether that sub-row is required (it is in the 70 Pending wording).

### Pitfall 7: Cache restore and plugin registry staleness
Breaking the installed cache in the H session must be restored and re-verified before R-sessions. After the batch, re-enable `vibe-check@thejuran` and confirm the user scope still loads 2.15.0 until release. After release, `claude plugin update` can lag. Uninstall and reinstall, then relaunch (memory: install chronically stale).

### Pitfall 8: Auto-memory carry-over between sessions
Park `~/.claude/projects/-Users-julianamacbook--b3-<repo>/memory` before every session (65 E7 method). Assert it is absent at launch.

### Pitfall 9: Required checks and the PR head move
Every `.planning` record commit pushed to the branch moves the PR head. Re-run the both-versions check fence on the final head before asking for the merge OK.

### Pitfall 10: Older Claude Code versions
`onFailure` needs v2.1.295+ and `network` v2.1.328+. Older behaviour with unknown keys is undocumented here [ASSUMED]. The plugin README states the one-step install needs 2.1.275+. Decide whether the README should state the version needed for fail-closed hook behaviour (user-facing note, D-16).

## Code Examples

### Hook entry (recommended C5 + onFailure; owner ruling required)
```json
// Source: code.claude.com/docs/en/hooks (exec form, onFailure); 70-04 C5 shape
{ "type": "command", "command": "python3",
  "args": ["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"],
  "timeout": 10, "onFailure": "block" },
{ "type": "command", "command": "python3",
  "args": ["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard_entry.py", "check"],
  "timeout": 10, "onFailure": "block" }
```

### Manifest additions
```json
// Source: code.claude.com/docs/en/plugins/manifest-reference; validator ICON_MISSING fix text
"version": "2.16.0",
"icon": "./.claude-plugin/icon.png",
"network": { "hosts": ["api.github.com"] }
```
Evidence for the host list: `GH_DEBUG=api gh pr view 17 --json headRefOid` → `Request to https://api.github.com/graphql`; `gh pr diff 17` → `https://api.github.com/repos/thejuran/vibe-check/pulls/17` [VERIFIED: this session]. Codex/OpenAI traffic is made by the separate Codex plugin's CLI and is disclosed in the README, not in vibe-check's `network.hosts` (D-13: no overclaim). For GitHub Enterprise remotes, `gh` reaches that enterprise host instead. Mention it in the README sentence if you want to be exact; do not list unknown hosts.

### Validator gate on a clean export (G6)
```bash
bash -s <<'BASH'
set -euo pipefail
cd /Users/julianamacbook/turingmind-code-review
C=$(sed -n 's/^candidate: //p' .planning/phases/71-release-gate-publication-readiness/71-CANDIDATE.md)
for REV in v2.15 "$C"; do
  OUT=$(mktemp -d); git archive "$REV" plugins/vibe-check | tar -x -C "$OUT"
  claude plugin validate --profile directory --json "$OUT/plugins/vibe-check" > "$OUT/v.json"
  python3 -I -c 'import json,sys; d=json.load(open(sys.argv[1])); h=d.get("hosts") or {}; print(sys.argv[2], "success", d["success"], "declared", (h.get("declared") or {}).get("plugin"), "named", [n["host"] for n in h.get("named",[])])' "$OUT/v.json" "$REV"
  claude plugin validate --profile directory "$OUT/plugins/vibe-check" 2>&1 | grep -c ICON_MISSING || true
done
BASH
```

### Icon generator (stdlib; keep outside the plugin folder)
```python
# Square RGBA PNG, single-colour check, 4x supersampled; run with python3 -I.
import struct, zlib
def png(path, size=1024, rgb=(0x1F, 0x8A, 0x4C), ss=4):
    S = size * ss
    def inside(x, y):            # thick polyline check mark in unit coords
        u, v = x / S, y / S
        def seg(ax, ay, bx, by, w=0.085):
            dx, dy = bx-ax, by-ay; t = max(0, min(1, ((u-ax)*dx+(v-ay)*dy)/(dx*dx+dy*dy)))
            return (u-ax-t*dx)**2 + (v-ay-t*dy)**2 <= w*w
        return seg(0.20, 0.53, 0.42, 0.74) or seg(0.42, 0.74, 0.82, 0.28)
    rows = []
    for y in range(size):
        row = bytearray(b"\x00")
        for x in range(size):
            a = sum(inside(x*ss+i, y*ss+j) for i in range(ss) for j in range(ss)) * 255 // (ss*ss)
            row += bytes(rgb) + bytes([a])
        rows.append(bytes(row))
    c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
                           + c(b"IDAT", zlib.compress(b"".join(rows), 9)) + c(b"IEND", b""))
```
At 1024 px with 4× supersampling the loop is slow in pure Python (about 16 M samples). Use `size=512, ss=4` or vectorise per row. Show the owner the rendered PNG and a 32 px downscale before committing (D-14). Whether the background is transparent or a filled square is the owner's call, because a single-colour mark on transparent can disappear on a dark listing background.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `sh -c` wrapper to fail closed on a missing script | Exec-form entries + `onFailure: "block"` | Claude Code v2.1.295 | A compliant way to block "can't start / exit 1 / timeout" |
| Hosts undeclared (validator advice) | `network.hosts` disclosure field | v2.1.328 | Clears advice; does not allow or block traffic |
| ICON_MISSING warning | `icon` + square PNG 512–2048 px < 2 MB | validator text, 2.1.333 | Listing icon fixed at first portal save |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Claude Code < 2.1.295 ignores `onFailure` (and < 2.1.328 ignores `network`) rather than rejecting the plugin | Pitfall 10, D-15 table | Older users could fail to load hooks; check the changelog or test an older CLI, or state a minimum version |
| A2 | One exit-2 entry among parallel matching entries blocks the call | D-15 facts | C5 coverage claims would be wrong; observed in the H session |
| A3 | `claude plugin install/disable --scope local` isolates the candidate to the throwaway project | Exact-candidate install | Could alter the user-scope install; verify in S0 before any review |
| A4 | `gh` reaches only `api.github.com` for every vibe-check PR call on github.com remotes (observed for `pr view --json`, `pr diff`) | D-13 | Under-declaration; other `gh` subcommands are not used by the plugin (grep-verified) |
| A5 | A transparent single-colour icon is acceptable to the owner | Icon | Owner may want a filled tile; show both |
| A6 | 7–9 reviewer dispatches cover the batch | Run grouping | More runs need owner approval under D-02 |

## Open Questions (RESOLVED)

1. **Hook form: plain C5 or C5 + `onFailure: "block"`?** (owner product decision, before any hook edit) (RESOLVED: D-19 — C5 + onFailure block)
   - Known: both are portal-compliant. onFailure additionally blocks on "all scripts are directories", timeouts and `python3` missing.
   - Unclear: whether the owner wants "Python missing → every Bash/edit/agent call blocked in every session until fixed" over the current accepted "Python missing → guard silently off".
   - Recommendation: C5 + onFailure (closes two fail-open cases; consistent with D-14a). Plain terms for the owner: "If Python disappears, Claude Code stops running commands until you reinstall Python or turn the plugin off, instead of quietly running them unguarded."
2. **SA-02 reversal.** Any compliant exec form loses the Phase 70 relative-path refusal; behaviour returns to 2.15.0 on that row. Recommendation: accept, because the placeholder is documented to be substituted and the live H session confirms it. The owner must be told and rule, since it reverses an owner ruling from 2026-12-01. (RESOLVED: D-20 — accepted, internal record only)
3. **Phase 69 deferred live items 1–5 vs D-03's "SA-01 only".** Recommendation: ask once; add items 1 and 5 at no extra runs. (RESOLVED: D-21 — all five required)
4. **L68-7 needs a real small PR, plus a fork-clone variant.** The existing vibe-check PRs (#13–#17) are large and costly to review. Options: a throwaway GitHub repo with a tiny PR (creates an external repo, so it needs owner OK), or a small new PR on vibe-check. Fork clone: simulate `origin` pointing at another repo while `gh repo set-default` names the parent, and record the outcome. (RESOLVED: D-22 — owner checkpoint at execution)
5. **L70-3 "plugin root empty" sub-row** cannot be produced live (Pitfall 6). Recommendation: the owner marks that sub-row offline-only. (RESOLVED: D-22 — owner checkpoint at execution)
6. **README minimum Claude Code version** for the fail-closed hook (A1). Recommendation: one sentence in the shared setup section if onFailure is adopted. (RESOLVED: D-19 — README states minimum version)

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Claude Code CLI | validator, live batch, install | ✓ | 2.1.333 | — |
| Python 3.14 / 3.11 | suite on both versions | ✓ | 3.14.5 / uv 3.11 | — |
| pytest | suite | ✓ | 9.0.3 | — |
| gh (authenticated) | PR, checks, release, PR-mode live checks | ✓ | 2.86.0 | — |
| tmux, caffeinate | live batch | ✓ | — | — |
| codex CLI + Codex plugin | L70-2/L70-5 | ✓ | codex-cli 0.153.4, plugin 1.0.4 | Owner signs in (D-05) |
| Dependabot API | D-11 | ✗ (403, disabled) | — | State it; no setting change |
| `ja_JP.eucJP` locale | hook locale tests | ✓ local; CI installs it | — | — |

**Missing with no fallback:** none. **Owner-only steps:** Codex sign-in; merge OK; rulings in Open Questions 1–5.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.3 (unittest-style classes) |
| Config file | none (CI flags in `.github/workflows/offline-suite.yml`) |
| Quick run command | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_hook_invocation_safe.py plugins/vibe-check/scripts/test_gitguard.py -k "HooksJson or Hook" plugins/vibe-check/scripts/test_readme_setup.py` |
| Full suite command | `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` (~15–27 min; expect only the 3 macOS non-UTF-8-folder skips) |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| GATE-07 | 66–70 repros fail on literal d5acc19, pass on C | differential | selectors in "GATE-07 repair inventory" | ✅ |
| GATE-07 | D-15 hook rows per chosen form; 28 valid-script cases equal 2.15.0; reversed SA-02 row pinned | differential + mutants | `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_hook_invocation_safe.py` | ✅ (re-baseline) |
| GATE-07 | `gitguard_entry.py check` refuses missing/0-byte/dir/relative gitguard.py with the reinstall line | unit + mutants | `pytest … test_hook_invocation_safe.py -k Entry` | ❌ Wave 0 |
| GATE-07 | manifest has version 2.16.0, `network.hosts == ["api.github.com"]`, icon path exists; PNG square 512–2048, < 2 MB | unit | `pytest … test_package_limits.py -k "Manifest or Icon"` | ❌ Wave 0 |
| GATE-07 | README hook text names every tested case + each D-15 limit; Phase 70 sentence restored trips | lock + mutants | `pytest … test_readme_setup.py -k "FailClosed or HookDoc"` | ✅ (re-baseline) |
| GATE-07 | stdlib-only runtime, shipped `.py` count | unit | `pytest .github/scripts/test_stdlib_only.py` | ✅ (pin 37→38 if C5) |
| GATE-07 | scorer replay vs 2.15.0 | tool | `python3 plugins/vibe-check/scripts/replay.py diff --base rev:d5acc19 --scorer path:$PWD/plugins/vibe-check/scripts/score.py --out <scratch>/diff.md` (expect 170/0, sha256 c6488729…) | ✅ |
| GATE-07 | validator: ICON_MISSING and "Hosts not declared" on v2.15 export, absent on C | manual-gate (CLI) | G6 fence above | n/a (record gate) |
| GATE-08 | every required live row PASS; offline/live/portal separate | manual (live) | 71-LIVE.md verdicts; entry-gate grep in runbook | n/a |
| GATE-09 | tag on origin/main, release Latest, plugin.json 2.16.0 on main, installed sha == origin/main | tool | runbook steps 5–9 fences | n/a |

### Sampling Rate
- **Per task commit:** the touched test files only (quick command).
- **Per wave merge:** full suite + replay diff.
- **Phase gate:** full suite on C (local) + CI green on 3.11 and 3.14 at C and at the final PR head, before `/bm:verify-work 71`.

### Wave 0 Gaps
- [ ] Extend `fail_open_rows`/`start_outcome` in `test_hook_invocation_safe.py` with the `onFailure` block rule (any rc ∉ {0,2} or cannot-start or timeout blocks for entries carrying `"onFailure": "block"`), plus a control proving the harness still reports a fail-open form.
- [ ] Measurement script (scratchpad) producing 71-HOOK-DECISION.md tables for F1 / C5 / C5+onFailure on 3.11 and 3.14, before any shipped edit.
- [ ] `gitguard_entry.py` tests (if C5), manifest/icon tests.
- [ ] Before-side for the hook repro pinned to `3400e72c` (main), never a phase-branch commit.

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no (Codex/gh auth is the user's own) | never capture tokens in transcripts or panes |
| V4 Access Control | yes | PreToolUse hook confines review agents to read-only git; fail-closed behaviour is the control under change |
| V5 Input Validation | yes | Typed text via quoted here-documents, allowlists (68); unchanged in this phase |
| V10 Malicious code / V14 Config | yes | `python3 -E -s -X utf8` startup isolation (69); hook script path integrity (D-15); supply chain = install from pinned `sha` |
| V6 Cryptography | no | — |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Reviewed repo plants code where the hook resolves a relative path | Elevation | Documented `${CLAUDE_PLUGIN_ROOT}` substitution in exec form; SA-02 row recorded as equal to 2.15.0 under C5 |
| Hook silently off (fail-open) when script/python broken | Tampering / DoS of control | C5 cross-checks + `onFailure: "block"` |
| Undisclosed network destination (portal security scan) | Information disclosure | `network.hosts` + README "What it runs, sends and fetches" |
| Candidate install from a moving ref | Tampering | `git-subdir` with `sha: C`; cache tree diff against `git archive C` |
| Secrets in evidence | Information disclosure | Never commit transcripts; record hashes only (65 practice) |

## Sources

### Primary (HIGH confidence)
- https://code.claude.com/docs/en/hooks (fetched 2026-12-01): exec form, `${CLAUDE_PLUGIN_ROOT}` substitution and env export, parallel hooks, exit-code table, "Block the action when a hook fails" (`onFailure`, v2.1.295, failure list, message text)
- https://claude.com/docs/plugins/pre-submission-checklist (fetched 2026-12-01): "Command path can't be followed" (Blocks), "Scripts the validator couldn't follow" (held), file and README rules
- https://code.claude.com/docs/en/plugins/manifest-reference: `icon`, `network` (v2.1.328, disclosure only)
- https://code.claude.com/docs/en/plugins/cli-reference: `plugin validate --json` `hosts`, `plugin install --scope`, `marketplace add --scope`
- https://code.claude.com/docs/en/plugins/marketplace-reference: `git-subdir` `url/path/ref/sha`
- Local runs this session: validator on HEAD export (ICON_MISSING text with size rules, hosts advice); scratch export with hosts+icon (advice cleared); C5+onFailure accepted, bogus value rejected; `GH_DEBUG=api gh` host observation; branch protection and Dependabot 403
- Repo records: 65-CLOSE-RUNBOOK.md, 65-RELEASE-RECORD.md, 65-LIVE-SMOKE(-PROPOSAL).md; 66–70 REPLAY/VERIFICATION/HUMAN-UAT; 70-04-HOOK-DECISION.md; 70-CANDIDATE-CHECKS.md; ROADMAP 999.50/999.51

### Secondary (MEDIUM)
- Run grouping estimates (derived from the 65 smoke: ~3 sessions in 20 minutes)

### Tertiary (LOW)
- Older-CLI handling of unknown hook/manifest keys (A1)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH (no new packages; versions observed)
- Architecture/workflow: HIGH (65 runbook proven; protection read live)
- D-15 hook form: MEDIUM-HIGH (documented and validator-accepted; in-session behaviour pending the H/P sessions)
- Live grouping: MEDIUM (depends on owner answers to Open Questions 3–5)

**Research date:** 2026-12-01
**Valid until:** 2026-12-15 (Claude Code hook and validator behaviour moves fast; re-check `claude --version` and the hooks doc before measuring)

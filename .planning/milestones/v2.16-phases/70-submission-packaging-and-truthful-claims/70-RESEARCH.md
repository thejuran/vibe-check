# Phase 70: Submission packaging and truthful claims - Research

**Researched:** 2026-11-30
**Domain:** Plugin packaging for the Claude plugin directory, public documentation accuracy, Codex outcome wording, Python version support, test-file splitting, CI matrix
**Confidence:** HIGH for the repo facts, portal rules and the Python results (all measured or read in this session); MEDIUM for whether the portal Blocks the Phase 69 hook command (only the real portal check can confirm that)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Plugin-folder README (PKG-01)
- **D-01:** `plugins/vibe-check/README.md` is a standalone document covering: what vibe-check does, installation, both commands (`/review`, `/deep-review`), Python and Codex prerequisites, the Phase 69 safety boundary (D-10 text, unchanged), and the license (MIT). It clearly separates **required** setup from **optional** features, and links to the main README for full details. 300–600 words is a target, not a quota. Link check and prose word count are recorded (SC-1).
- **D-02:** One concise setup section appears in **both** READMEs with identical wording, guarded by a focused parity test (same pattern as Phase 69's locked D-10 note). Required Python setup is clearly distinguished from optional Codex setup. Extended troubleshooting stays in the main README only.

#### Oversized test files (portal 256 KiB reviewer-hold risk)
- **D-03:** Split `scripts/test_score.py` (403 KB) and `scripts/test_decision_continuity.py` (278 KB) along existing test classes / feature groups, each resulting file comfortably below 256 KiB. Preserve test bodies, fixtures and discovery behavior.
- **D-04:** Verification is by **test identity, not just counts**: every original test node ID (collected before the split) must still be collected after it, mapped to its new file, and the passed/skipped counts must match — counts alone could hide a missing test replaced by a duplicate. Any other tracked text file in `plugins/vibe-check` over 256 KiB is handled the same way or recorded.

#### Python version promise (PKG-02)
- **D-05:** Run the offline suite on the proposed minimum Python and on 3.14. Document the **exact versions verified**. Claim a supported **range** only if CI covers that range — if the docs promise intervening versions, those go in the CI matrix too. Otherwise the docs name the tested versions, not a range.
- **D-06:** If the supported minimum is below 3.11: verify (fixture/CI) and document that `.vibe-check.toml` is ignored, defaults apply, and a **visible notice** explains it (`config.py` already emits `config: tomllib unavailable (Python < 3.11) — using defaults`; confirm it reaches the user). If validation on the proposed minimum fails, do **not** lower the minimum — pick a higher one that passes.
- **D-07:** CI runs the offline suite on the oldest supported version and 3.14 on **every PR** (plus any intervening versions the docs promise), including the below-3.11 settings-fallback check when applicable. Docs call these "tested versions".

#### Codex label (PKG-03)
- **D-08:** Wherever no explicit model is passed, current runtime output and current docs/contract text say **"Codex (configured default)"**. Remove the hardcoded "GPT-5-codex" from current text (`phases/deep-review/2c-codex-kickoff.md` kickoff line, `agents/codex-adversarial.md`, README "What runs where", config table, file tree comment, etc.). Do **not** read Codex settings files to guess the model. Show a specific model only if the run itself reliably reports it. Historical release/efficacy records keep their original wording. The launch continues to pass no model override (verify).

#### Codex outcomes (PKG-03)
- **D-09:** Keep `⊘ Codex skipped: <reason>` for passes **never attempted** (off excluded — it keeps its own line; not-installed, unauthenticated, unrepresentable scope, etc.). Use `✗ Codex failed: <reason>` for passes that were attempted but did not finish usably: **timeouts, crashes, unreadable output**. Preserve existing reason codes (`codex_gate.py` `SLUGS`) and statuses — no new status system. Fixtures test both wording paths. A skipped or failed pass is never described as a clean Codex review.

#### Efficacy claims (PKG-04)
- **D-10:** Wherever the v2.11 headline result appears in public docs, both readings are visible and the MISS is attributed to false alarms. Owner's wording model: "v2.11 caught 15/15 issues (12/15 under a stricter reading of one diff's titles), but received a MISS verdict due to false alarms." Keep the "current release not measured" disclosure and the link to the detailed results (`docs/efficacy/RESULTS-v2.11.md`).

#### Cost claims (PKG-04)
- **D-11:** Keep dollar ranges **only** if they can be recalculated from the plugin's current models, current pricing and **documented** usage assumptions. Otherwise remove them until there is a defensible estimate. Any estimate kept is labelled unmeasured and states what it includes. Codex usage is described as **excluded and subject to the user's plan or billing arrangement** — not necessarily a separate charge. (Note: 999.12 was a NO-GO on accounting, so documented usage assumptions may not exist — removal is the likely outcome; the researcher must show the basis if ranges are kept.)
- **D-12:** Add one disclaimer where the bytes/steps figures first appear: "These figures measure instruction-text size and step counts, not actual token usage or billing. Smaller numbers do not guarantee lower costs." Remove any unsupported monetary-savings claims elsewhere in the docs. Do not rewrite every historical entry.

### Claude's Discretion
- Exact README structure, headings and prose (within D-01/D-02).
- The proposed Python minimum to try first (evidence-driven; D-05/D-06 bind the outcome) and the CI matrix mechanics.
- Split boundaries and new test file names (D-03), and the node-ID mapping mechanism (D-04).
- Which `SLUGS` map to "failed" vs "skipped" (guide: `timeout` and collection/translation failures → failed; probe/representability/availability gates → skipped), the rendering mechanism, and how the outcome reaches the line.
- Candidate check record (SC-5/PKG-05): location and format, e.g. `70-CANDIDATE-CHECKS.md` in the phase dir; lists each installation and portal check (`claude plugin validate`, README word count + link check, license field, file-size scan, tracked `.DS_Store` scan, marketplace install of the exact candidate, portal name validation) as **performed (with evidence) or pending** — live/portal items stay pending for Phase 71 / owner authorization, never marked passed. Includes the dated Codex companion offline compatibility check (version tested; discovery, readiness JSON, invocation args, translation, failure handling via local fixtures), static only.

### Carried forward (locked, not re-asked)
- Phase 69 D-10 note text stays verbatim in both READMEs; Phase 70 must not contradict it.
- Codex: keep the optional `codex@openai-codex` plugin + companion; no bundling, no direct adapter, no model pin, no credential handling; `off`/`auto`/`on` behavior and native-only continuation preserved (MAINTENANCE.md dependency decision).
- Reproduce first where a behavior change is claimed (the outcome-wording gap and stale label are demonstrated in source); two-sided checks; mutation-test every new lock (no decorative guards).
- Offline only; paid/live checks and portal submission need separate owner approval.
- Scope discipline: new work only for the 4 classes; carry the rest.

### Deferred Ideas (OUT OF SCOPE)
- Showing the concrete Codex model by reading Codex settings files — rejected for now (maintenance + misidentification risk); revisit only if the run itself reports the model.
- Moving all tests out of the plugin folder — out of scope (large restructure).
- Defensible dollar-cost estimate based on measured usage — would need accounting work (999.12 NO-GO); not this phase.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PKG-01 | Standalone plugin-folder README (≥40 prose words, valid links) meeting the portal's README/license rules | Portal rules read this session (§Portal facts); `claude plugin validate --profile directory` passes today on a clean export and gives a README install-line advice; Phase 69 README locks forbid the literal `python3` in the plugin README (§Pitfall 1); relative links must become absolute (§Pitfall 6) |
| PKG-02 | Python prerequisites, supported versions incl. TOML fallback below 3.11; optional Codex setup (Node, auth, watchdog) | Measured suite runs on 3.9 / 3.10 / 3.11 and targeted 3.12 / 3.13 — only 3.14 passes today (§Python support evidence); pytest 9.0.3 needs ≥3.10; skip-guard and workflow-shape locks constrain the CI matrix (§Pitfalls 3-4); Codex plugin README gives Node ≥18.18, `/codex:setup`, `codex login`; `timeout`/`gtimeout` from coreutils is the watchdog |
| PKG-03 | "Codex (configured default)" labels; accurate joined/skipped/failed outcomes | Companion 1.0.4 payload carries no model field (so "configured default" is the only reliable label); the launch passes no `--model`; the collect `case` maps every non-zero exit and an unreadable payload to the `timeout` slug and the line says "skipped" (demonstrated by `test_codex_collect.py::test_abnormal_exit_is_a_timeout_skip`) |
| PKG-04 | 12/15 beside 15/15, MISS kept, not-measured kept, cost inclusions explained, bytes/steps not billing | Every public occurrence located (§Claims inventory); dollar figures rest on stale model names and prices that differ by provider and do not apply to subscription users (§Cost evidence) |
| PKG-05 | Candidate check record (performed vs pending); offline compatibility checks pass | Commands and their current outputs recorded in §Candidate checks; portal-only items and a hook-command risk identified |
</phase_requirements>

## Summary

The plugin folder already passes the local directory validator on a clean committed export (`claude plugin validate --profile directory` → `✔ Validation passed`, one warning: no icon). The license requirement is met by `"license": "MIT"` in `plugin.json`. The README requirement is technically met today (the 71-word README is over 40 words), so PKG-01 work is about a useful standalone document, valid absolute links, and the recorded word count and link check. Two tracked test files exceed 256 KiB (`test_score.py` 403,253 B, `test_decision_continuity.py` 277,721 B); nothing else does, there is no tracked `.DS_Store`, no `.gitattributes`, 186 tracked files (limit 512), and no symlinks or submodules.

Four findings change the plan beyond what CONTEXT.md anticipated. (0) Full-suite runs on Python 3.9, 3.10 and 3.11 (plus targeted runs on 3.12 and 3.13) show that **only 3.14 passes today**: 3.10 fails 62 TOML-dependent tests, and every version below 3.14 fails because three inline `python3 -I -c` programs in the Codex fences are indented inside list items, which only 3.14 tolerates. Under D-06 the honest minimum is 3.14 unless those fences are fixed (owner choice, Open Question 4). (1) The Phase 69 hook command is `sh -c '<inline program>' … "$1"`. The portal checklist says a hook command with "another variable, a command substitution, a wildcard, or an inline program such as `python3 -c`" **Blocks** ("Command path can't be followed"). The local validator does not run this check. The 2.15.0 hook (`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py hook`) would only have been held. This is outside Phase 70's requirements but must be recorded in the candidate record and raised with the owner. (2) Python below 3.10 cannot run the CI suite with the pinned pytest 9.0.3, and the CI skip guard is pinned to one recorded skip set from Python 3.14.10, so adding a matrix entry needs an owner-ruled change to the D-20 skip guard and to the workflow-shape locks. (3) The README's model names (Opus 5, Sonnet 5, Haiku 4.5, Fable 5.1) and the dollar figures computed from them are stale: Claude Code's `opus`/`sonnet`/`haiku`/`fable` aliases now resolve to Opus 5.5, Sonnet 5.5, Haiku 5.5 and Fable 5.2 on the Anthropic API, and to other versions on other providers. Recalculating dollar ranges "from current models and current pricing" is therefore not well defined, which supports D-11's removal outcome.

**Primary recommendation:** Do the work in independent streams (README + parity lock; Codex label + failed wording; claims cleanup; test split with node-ID proof; Python version docs), then write the candidate record last against the final commit. Document Python 3.14 as the tested version (Option A) unless the owner chooses to fix the indented Codex fences and test 3.11+ (Option B, which adds the matrix and skip-guard work). Remove all dollar ranges from public docs while keeping dispatch counts and time bands.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Plugin README / root README content | Docs (repo files) | Tests (parity lock) | Text shown by the portal listing and GitHub; correctness held by a text lock |
| Codex kickoff label | Instruction prose (`2c-codex-kickoff.md`) | Tests (`test_agent_prompts.py` static locks) | Claude prints the line it reads; the prose is the runtime |
| Codex outcome line (joined / skipped / failed / off) | Instruction prose (`30-codex-collect.md`, `2c-codex-kickoff.md`, spine) | Collect fence (`case` on rc) + `codex_gate.py` `SLUGS` | Decision data already exists (rc, slug); only rendering changes; persisted `codex.status` stays `joined|skipped|off` |
| TOML fallback notice | `config.py` (warning) → Phase 4 config-health render | Tests (`test_config.py`) | Warning already produced; visibility is through the existing render block |
| Python version support | CI workflow matrix | `left_out_guard.py` skip lists, `test_workflow_shape.py` locks | The promise is only as wide as CI |
| Test-file split | Test suite layout | Node-ID map artifact | No product code changes |
| Candidate record | Phase artifact (`70-CANDIDATE-CHECKS.md`) | — | Evidence document, not code |

## Portal facts (read 2026-11-30)

Source: https://claude.com/docs/plugins/pre-submission-checklist `[CITED]`

| Rule | Result if broken | vibe-check today |
|------|------------------|------------------|
| README ≥ 40 words in the plugin folder; **words inside code blocks don't count** | Blocks | 71-word README exists; replace with D-01 document |
| `LICENSE` file in plugin folder **or** `license` in `plugin.json` | Blocks | `"license": "MIT"` present `[VERIFIED: plugin.json]` |
| Non-image file > 256 KiB (262,144 B) | Held for a reviewer | `test_score.py` 403,253 B; `test_decision_continuity.py` 277,721 B; next largest `test_scope_bind_prose.py` 217,071 B (under) `[VERIFIED: git ls-files + stat]` |
| More than 512 files | Held | 186 tracked files `[VERIFIED]` |
| `.DS_Store` / `Thumbs.db` / `__MACOSX` | Blocks | None tracked. An **untracked** `plugins/vibe-check/.DS_Store` exists on disk; the local validator flags it when run on the working folder, not on a clean export `[VERIFIED]` |
| Hook command: each path in full from `${CLAUDE_PLUGIN_ROOT}`, **no other variable, command substitution, wildcard, or inline program such as `python3 -c`** | **Blocks** ("Command path can't be followed") | Hook is `"command": "sh", "args": ["-c", "<inline program using $1>", "vibe-check-gitguard", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"]` (Phase 69). **At risk.** 2.15.0 used `python3` + `${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py hook` |
| Hook runs a non-shell file | Held ("Scripts the validator couldn't follow") | Expected hold for `gitguard.py` (already known in 999.41) |
| `name` lowercase/digits/hyphens; not taken; no fork reusing upstream name | Blocks / held | `vibe-check`; upstream is `turingmind-code-review` (different). Name availability is portal-only |
| Front matter in agents/commands parses, `description` is text | Blocks | Local validator lists all 23 agents and 2 commands without error; `agents/index.md` is loaded as an agent named "Agent Router" (pre-existing, not a validation error) |
| `.gitattributes` with `export-ignore`/`filter` | Validation stops | None in repo `[VERIFIED]` |
| Icon | Warning (local validator `ICON_MISSING`) | No icon. The validator says the icon "may become the listing icon only once: the first time the plugin is saved or submitted" — a product decision for the owner before any portal save, not this phase |
| Describe in the README everything the plugin runs, sends or fetches | Security scan (rejection on first failure) | README must say: runs local Python helpers and git; `/deep-review` may run the optional Codex companion (sends the diff to OpenAI through the user's Codex account); PR reviews call the GitHub CLI (`gh pr view` / `gh pr diff` etc., 9 call sites in `phases/` and `commands/`). The root README's Requirements section lists only Claude Code and a git repo today, so `gh` (PR reviews only) is an undocumented prerequisite — add it to the shared setup block as optional. `[CITED: checklist §Prepare for the security scan]` `[VERIFIED: grep]` |

Local validator facts `[VERIFIED: claude 2.1.333]`:
- `claude plugin validate --profile directory <dir>` exits 0 on a `git archive HEAD` export; `--strict` exits 1 (icon warning).
- Advice line: "This README has no line that installs "vibe-check" from a marketplace… `/plugin install vibe-check --marketplace <owner>/<repo>`" (works on Claude Code 2.1.275+). Include it in the plugin README; keep the two-step form too for older Claude Code.
- "Hosts not declared: list what these parts reach under "network.hosts" in plugin.json" — informational; adding `network.hosts` is not required by any PKG item. Record, do not act.

## Standard Stack

No new packages. Everything is stdlib Python, existing pytest, bash, git, and the Claude Code CLI.

| Tool | Version (verified) | Purpose |
|------|--------------------|---------|
| pytest | 9.0.3 (CI pin, locked by `test_workflow_shape.py::tools_pinned_hold`); `requires_python >=3.10` `[VERIFIED: pypi.org/pypi/pytest/9.0.3/json]` | Suite runner |
| Claude Code CLI | 2.1.333 local | `claude plugin validate --profile directory` |
| actions/setup-python | pinned SHA `6d4fd22b…` (v7.1.0) | Matrix Python install |
| Codex companion | 1.0.4 installed at `~/.claude/plugins/cache/openai-codex/codex/1.0.4` | Offline compatibility record |
| node | v25.9.0 local; Codex plugin requires **18.18+** `[CITED: openai-codex marketplace README, local clone]` | Codex probe/launch |
| timeout / gtimeout | `/opt/homebrew/bin/timeout`, `gtimeout` (GNU coreutils) | Codex watchdog |

## Package Legitimacy Audit

No external packages are installed by this phase. The CI matrix reuses the already-pinned `pytest==9.0.3`. If the owner chooses a minimum below 3.10, a second pytest pin (8.x) would be needed; that is not recommended (see §Python support evidence) and would need its own legitimacy check.

**Packages removed due to slopcheck [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Python support evidence

**Static facts** `[VERIFIED this session]`:
- All non-test plugin scripts compile on 3.8.20, 3.9.6, 3.11.14 and 3.12.12 (syntax only).
- Grep of non-test scripts for version-sensitive APIs (`removeprefix`, `zip(strict=)`, `datetime.UTC`, `fromisoformat`, `itertools.pairwise/batched`, `match`, PEP 604 runtime annotations, `functools.cache`, `hashlib.file_digest`): no real uses. `tomllib` (3.11+) is the only version-gated import, already wrapped in `try/except ImportError` in `config.py` (L373-379).
- On Python < 3.11 the `tomllib` warning is emitted **before** the absent-file check (`config.py` L375-379 runs before L381), so **every** review on 3.10 shows `⚠ config: tomllib unavailable (Python < 3.11) — using defaults` on the config-health line, even with no `.vibe-check.toml`. The root README's claim "a repo with no `.vibe-check.toml` runs exactly as before, with no warning" is false below 3.11 and must be qualified. Flags (`--codex`, `--min-confidence`) still apply (`_apply_flags`).
- macOS ships `/usr/bin/python3` = 3.9.6 (Xcode Command Line Tools). The git-safety hook runs whatever `python3` is first on PATH. A 3.10 minimum excludes Macs without Homebrew/pyenv Python; the docs should say how to check (`python3 --version` in the root README only, see Pitfall 1).

**Measured runs** (full offline suite, detached worktree at `db5bbb28`, macOS arm64, `PATH` led by the venv so helper subprocesses use the same version):

| Python | pytest | Result (full suite) | Failures that are really about the version |
|--------|--------|---------------------|---------------------------------------------|
| 3.9.6 (macOS system) | 8.4.2 (9.0.3 cannot install) | 85 failed / 5,333 passed / 4 skipped (41 min) | Not analysed further: below pytest 9's floor, so CI cannot pin it |
| 3.10.21 | 9.0.3 | 100 failed / 5,352 passed / 4 skipped (32 min) | **62 in `test_config.py`** (every class that parses TOML or expects an empty `warnings` list: `TestIdiomFloorValidation` 11, `TestMinConfidenceValidation` 10, `TestPrecedence` 10, `TestCodexValidation` 8, `TestDegradeNotAbort` 7, `TestFailSafe` 5, …) + `test_cross_call_vars.py::TestRepro63::test_x5_config_repo_root`, all because `tomllib` is missing; **plus** the inline-`-c` failure below |
| 3.11.14 | 9.0.3 | 35 failed / 5,417 passed / 4 skipped (32 min) | **4 subtests** — the inline-`-c` failure below. The other 31 also fail on a 3.14 venv under identical conditions (see note) |
| 3.12.12, 3.13.14 | 9.0.3 | Only the four files that failed on 3.11 were run: 35 failed each | Same 4 subtests as 3.11 (diffed by id against 3.14) |
| 3.14.5 (venv, same worktree) | 9.0.3 | Same four files: 31 failed | Baseline for the comparison |

**Note on the 31 shared failures:** they fail identically on 3.14 in the same setup, so they are artifacts of the measurement method, not of the Python version: a venv disables the user site-packages folder (so `InterpreterFacts`/`Planted`-style tests that expect a planted `usercustomize` marker on a plain interpreter see none), and a detached worktree lacks the local-only recordings (`test_replay.py::TestPhase53SameLineRegressionCases` — three of these are on CI's left-out list). The owner's normal run (`pytest` in the main checkout on Homebrew 3.14) is 5,410 passed / 3 skipped. Re-running under load also showed one timing flake (`test_codex_collect.py::test_late_launch_finishing_near_the_cap_joins` failed once with three suites running in parallel, then passed 12/12 alone).

**The version-specific defect found (all Python below 3.14):** three multi-line inline programs are written inside numbered-list fences, so every body line carries the list's 3-space indent: `phases/deep-review/30-codex-collect.md` L41-56 (payload → translate input), `phases/deep-review/2c-codex-kickoff.md` L37-… (probe facts) and L80-… (gate input). Python 3.14 dedents a `-c` program; 3.13 and earlier raise `IndentationError: unexpected indent` (reproduced directly on 3.12.12 and 3.13.14 this session). In the test harness, which runs the fence text as written, the collect fence prints `__CODEX_UNTRANSLATABLE__` on 3.11–3.13 (`test_helper_invocation_safe.py::Sibling::test_real_fences_still_work[codex_translate]` and `CleanEnvDifferential::test_must_not_differ_from_2_15_0[30-codex-collect.md/codex_translate.py]`, bash and zsh). In a live session the outcome depends on whether Claude keeps the list indentation when it copies the command; if it does, on Python ≤ 3.13 the probe and gate fences fail closed (Codex reported as skipped, e.g. `unavailable`) and the collect fence turns a finished Codex review into a skip — Codex findings are dropped with a misleading reason. This predates Phase 70 (the 2.15.0 side shows the same) and is invisible on CI because CI runs only 3.14. `phases/deep-review/01d-coverage.md` L59 has the same `-c` form at column 0 and is unaffected.

**What this means for D-05/D-06:** the proposed minimum 3.10 fails validation (62 TOML-dependent tests plus the inline-`-c` defect), and so do 3.11, 3.12 and 3.13 (the inline-`-c` defect). Under D-06 ("do not lower the minimum — pick a higher one that passes"), the only version that passes today is **3.14**. Two honest outcomes, for the owner to choose at plan review (Open Question 4):
- **A — claim 3.14 only (no code change).** Docs: "Tested on Python 3.14. Earlier versions are not tested; on Python 3.10 and earlier `.vibe-check.toml` is ignored and every review shows a one-line notice." CI keeps its single 3.14 job, so the skip guard and workflow locks need no matrix change. SC-2 is still met (it asks the docs to state the expectations, including the fallback). Cost: users on macOS system Python 3.9 or distro Python 3.11–3.13 are outside the tested set.
- **B — fix the three indented `-c` programs and support 3.11–3.14.** Move each program body to column 0 inside the fence (or replace with a small sibling script run as `python3 -E -s "$VC_ROOT/scripts/…"`), prove the fix fails on 3.13 before and passes after (two-sided), then add a 3.11 + 3.14 matrix (and 3.12/3.13 if the docs say "3.11 or later") with the D-20 skip-guard extension. 3.11 avoids the TOML fallback entirely (no 62-test adaptation). This is new work under the scope rule's "broken required workflow" class only if the owner treats ≤ 3.13 as a version users run today; otherwise it is a carry.
- Not recommended: 3.10 — needs version-conditional expectations or skips in ~63 tests plus new approved skip reasons, for a version where settings are ignored anyway.

**Recommendation:** A for Phase 70 (truthful with no new work), and record B as a carried item with the reproduction above; switch to B only if the owner wants a wider promise before Phase 71.

## Claims inventory (PKG-03 / PKG-04)

Every current public occurrence found by grep of tracked files outside `.planning/`, `docs/design/` and historical efficacy records:

| Claim | Location | Action |
|-------|----------|--------|
| `GPT-5-codex` | `README.md` L167 (What runs where), L201 (config table), L364 (file tree) | → "Codex (configured default)" |
| `GPT-5-codex` | `plugins/vibe-check/phases/deep-review/2c-codex-kickoff.md` L103 (disclosure line), L120 (watchdog comment "`codex`/GPT-5-codex child") | → configured default; L120 is explanatory prose, reword to "the spawned `codex` child" |
| `GPT-5-codex` | `plugins/vibe-check/agents/codex-adversarial.md` L3 (front-matter description), L8 | → configured default (front matter must stay valid YAML text) |
| `GPT-5-codex` | `docs/efficacy/RESULTS-v2.2.md` | Historical — keep |
| `gpt-5` | `scripts/test_config.py` L88/251/635 | Test data for an invalid `top_model` value — not a label; leave |
| v2.11 headline `catches 15/15 — a MISS` | `README.md` L103 | Add 12/15 beside it, attribute MISS to false alarms (D-10 sentence) |
| v2.10 14/15 / 12/15 basis note | `README.md` L111 | Already discloses the stricter reading for v2.10; no change needed |
| `~$2–5` deep, `~$0.25–$0.60` review | `README.md` L169 | Remove (D-11) |
| `~$2–5`, per-MTok prices "verified 2026-09-08" | `plugins/vibe-check/commands/deep-review.md` L190-192 (Cost note) | Remove dollar range; see Open Question 2 |
| `~$0.25–$0.60`, "$2/MTok" | `plugins/vibe-check/phases/review/20-dispatch.md` L42 | Remove dollar range |
| `--all` estimate gate `~$lo–$hi` bracket + price anchors | `plugins/vibe-check/phases/review/03-estimate-gate.md` L32-42, L59 | Runtime output — see Open Question 2 |
| Pointer to "current dollar figures" | `plugins/vibe-check/docs/architecture.md` L47-49 | Reword if the Cost note loses its figures |
| bytes/steps "What changed in size" | `README.md` L68 (first and only appearance) | Add D-12 disclaimer there |
| "Sonnet 5", "Opus 5", "Haiku 4.5", "Fable 5.1" as what runs | `README.md` L136-139, L164, L167, L226, L355-365; `20-dispatch.md` L42 | Not in CONTEXT.md decisions, but stale for the goal "every public … model-label … statement is truthful" — see Open Question 3 |
| "Codex adversarial pass when installed" | `README.md` L139, L167, L226 | Fine as long as the outcome line explains skips; add "when installed, signed in and the diff can be represented" in the shared setup section |
| Outcome summary "(joined / skipped: reason / off via config)" | `README.md` L201 | Add "failed: reason" |

No "savings", "cheaper", "lower cost" claims were found in the READMEs or plugin docs (`grep` this session). D-12's "remove unsupported monetary-savings claims elsewhere" therefore reduces to the cost paragraph and command/phase cost notes above.

## Cost evidence (D-11)

- The dollar ranges cite "Opus 5 $5/$25", "Sonnet 5 $2/$10", "Haiku 4.5 $1/$5", "Fable 5.1 $10/$50" (verified 2026-09-08). Those first-party prices are still listed `[VERIFIED: claude-api skill model table, cached 2026-11-03]`.
- But the plugin dispatches by alias (`model: sonnet` ×16, `opus` ×4, `haiku` ×1 in `agents/*.md`; `<TOP>` = `opus|fable`). Claude Code's aliases resolve to **Opus 5.5 ($4/$20), Sonnet 5.5 ($2/$10, cache read $0.10), Haiku 5.5 ($0.10/$0.50 up to 100K), Fable 5.2 ($8/$40)** on the Anthropic API, and to other versions on Bedrock/Vertex/Foundry/AWS; admin `availableModels` can pin older ones `[CITED: code.claude.com/docs/en/model-config]` `[VERIFIED: claude-api skill]`.
- Most Claude Code users are on subscription plans, where per-token dollars are not what they are billed (`[ASSUMED]` — plan billing is not documented in this repo).
- There are no documented usage assumptions (token counts per pass): 999.12 was NO-GO; the `--all` gate's arithmetic uses a byte proxy, not measured usage.

Conclusion: the ranges cannot be recalculated from "current models, current pricing and documented usage assumptions" → D-11 says remove them. Replace with a short, labelled statement of what drives cost: which models each command uses (by family), that `/deep-review` uses more and stronger agents than `/review`, that `--all` shows dispatch counts before it starts, that actual cost/usage depends on the user's plan or API pricing and provider, and that **Codex usage is excluded and subject to the user's plan or billing arrangement** (wording from CONTEXT.md).

## Architecture Patterns

### System flow touched by this phase

```
/deep-review
  Phase 2c kickoff ── codex_gate.py decision ──┬─ skip (slug) ──► "⊘ Codex skipped: <slug>"            [never attempted]
                                               └─ run ──► disclosure line "▶ Running Codex (configured default) …"
                                                          └─ background launch (timeout -k 10 300 node companion adversarial-review --json …)
  Phase 3 collect ── wait for rc ──┬─ rc 0 ──► translate payload ──┬─ ok ──► join ──► "✓ Codex joined — N findings (M cross-confirmed)"
                                   │                              └─ untranslatable ──► "✗ Codex failed: <reason>"   [attempted]
                                   ├─ rc 124 / no rc ─────────────► "✗ Codex failed: timeout"                         [attempted]
                                   ├─ rc other non-zero ──────────► "✗ Codex failed: <reason>"                        [attempted]
                                   └─ rc focus-missing ───────────► "⊘ Codex skipped: focus-unreadable"               [never launched]
  spine (off) ──────────────────────────────────────────────────────► "⊘ Codex off via [noise] codex=off"
  Phase 4.5 persist: codex.status ∈ {joined, skipped, off}; reason = slug   (UNCHANGED)
```

### Pattern 1: Outcome rendering without a new status system (D-09)

**What:** Split the existing "skipped" bullet in `30-codex-collect.md` step 5 into two rendering bullets keyed on *where* the slug was decided, not on a new status.
**Recommended mapping (Claude's discretion, guide followed):**

| Slug | Decided at | Line |
|------|-----------|------|
| `not-installed`, `unauthenticated`, `unavailable` (gate or collection-dir check), `whole-repo-non-representable`, `phase-diff-has-uncommitted-tail`, `range-not-identical`, `head-not-at-target`, `no-timeout-binary`, `focus-unreadable` | Phase 2c gate / dir check / launch backstop (nothing launched) | `⊘ Codex skipped: <slug>` |
| `timeout` | Phase 3 collect (launched) — rc 124, any other non-zero rc, missing rc after the wait, or `__CODEX_UNTRANSLATABLE__` | `✗ Codex failed: <reason>` |

`focus-unreadable` from the launch backstop (`rc` = `focus-missing`) stays "skipped": the backstop runs before `node` starts, so nothing was attempted.

**Reason text accuracy:** today a crash (rc 3) and an unreadable payload both produce the slug `timeout` (locked `CASE_ARMS` in `test_agent_prompts.py` L546; behavior proven by `test_codex_collect.py::test_abnormal_exit_is_a_timeout_skip`). Printing `✗ Codex failed: timeout` for a crash is still inaccurate. Recommended: keep the persisted slug `timeout` (D-09: preserve reason codes), and have the collect fence also echo a plain kind derived from the same strict `case` (e.g. `CODEX_FAIL=cap|exit|no-result`), matched as data, never `eval`'d; the line then reads `✗ Codex failed: timeout (300 s limit)` / `✗ Codex failed: timeout (Codex exited with an error)` / `✗ Codex failed: timeout (no result)`, and the untranslatable path reads `✗ Codex failed: timeout (output unreadable)`. Exact phrases are discretion; the rule is "the slug is the code, the parenthetical is what happened." The `CASE_ARMS` lock and its eval/lenient mutants (`test_agent_prompts.py` L546-594, L2147-2151) must move in step.

**Prominence:** under `codex = on` the failed line uses the same PROMINENT style as skip/off (D-12 of v2.8 prose, `30-codex-collect.md` L74).

### Pattern 2: README parity lock (D-02), reusing Phase 69's shape

Phase 69's lock (`test_helper_invocation_safe.py` L2518-2640) is: one constant string, `_collapse()` whitespace, `readme_note_problems(sites)` returns one problem per site lacking it, drop and reword mutants per site, one-paragraph check. For D-02 the shared setup section is several paragraphs/bullets, so lock it as a **delimited block**: identical text between two fixed heading lines in both files, compared after whitespace collapse; mutants: drop the block in each copy, change one word in one copy, remove the "required"/"optional" distinction. Put the new lock in its own file (e.g. `scripts/test_readme_setup.py`) so it is not tied to the helper-safety module.

### Pattern 3: Node-ID-preserving test split (D-03/D-04)

1. Before any edit: `pytest --collect-only -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools > before.ids` and the full run's junit XML (pass/skip per id).
2. Move **whole `TestCase` classes** only. Keep every module-level helper, constant and fixture in the original module (`test_score.py`, `test_decision_continuity.py` stay as the helper hosts and keep some classes).
3. New files import the helpers by explicit name (`from test_decision_continuity import F, run_pass, …`) — **never** `import *` and never import `TestCase` classes (pytest would collect them twice).
4. After: collect again; transform ids by a committed mapping `old_id → new_id` (only the file part changes; class and method names identical); assert set equality and per-id outcome equality (passed/skipped) against the before junit.
5. Store the map and both id lists as phase artifacts; one mutation check: drop one id from the after-list (or add a duplicate) and show the comparison fails.

### Anti-Patterns to Avoid
- **Moving a class that patches `sys.modules[__name__]`:** `test_decision_continuity.py` L4948-5081 mutation tests patch helpers on *their own module* (`forced_reask_pairs`, `stamp_map_with_pairs`, `next_cf`). If such a class moves, the patch lands on the new module while the helpers still read the old module's globals; the mutant no longer trips. Keep those classes in `test_decision_continuity.py`, or change the target to the helper module explicitly and prove the mutant still trips.
- **Assuming each constant has one value:** `TITLE_B` (L718 "Different concern B", L1277 "Unchecked return at B") and `TITLE_C` (L721 "SQL injection at C", L1305 "Unchecked return at C") are rebound in `test_decision_continuity.py`. At test time every function sees the **last** binding. Splitting must not separate the scenario functions from the module that holds the final binding, or tests silently change meaning while still passing.
- **Editing `ci-left-out-tests.txt` or `RECORDED_SKIPS` by hand to follow moved ids:** none of the five left-out ids or two recorded skips live in the split files today (they are in `test_replay.py`, `test_footprint.py`, `test_lanearchive.py`), so the split should not touch those lists. If a split ever moves one, that list is owner-pinned ("a later difference is a stop").
- **Relative links in the plugin README:** the installed plugin folder and the portal listing do not contain the repo root; `../../README.md` breaks. Use absolute `https://github.com/thejuran/vibe-check` URLs.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Portal-style plugin checks | Custom validator | `claude plugin validate --profile directory` on a `git archive HEAD` export | Official subset; matches committed content, avoids untracked `.DS_Store` false alarm |
| Collected-test inventory | Parsing test files with regex | `pytest --collect-only -q` + `--junitxml` | Exact node ids and outcomes as pytest sees them |
| TOML-fallback fixture on 3.10 | Faking `tomllib` absence only | Existing `test_config.py::test_no_tomllib_degrades` (forces `sys.modules["tomllib"]=None`) **plus** the real 3.10 CI job | D-06 asks for the real version, the forced test covers 3.11+ runners |
| Word count | Manual count | Small stdlib script: strip fenced code blocks (and inline code, conservatively), count `\b\w+\b` tokens | Portal excludes code-block words |
| Link check | — | Offline: every relative link resolves inside the plugin folder (should be none); online (recorded with date): `curl -s -o /dev/null -w '%{http_code}' -L <url>` per absolute URL | Network checks belong in the record, not in the offline suite |

## Common Pitfalls

### Pitfall 1: Phase 69 locks constrain the plugin README
**What goes wrong:** writing "check with `python3 --version`" in the plugin README fails `test_helper_invocation_safe.py::Readme::test_plugin_readme_holds_no_helper_invocation` (`assertNotIn("python3", text)`), and any helper-call-shaped text fails `helper_calls(text) == []`. `test_readmes_claim_no_sandbox` scans the **whole** plugin README for "sandboxes your"/"isolates your interpreter"; `test_note_is_one_paragraph_in_every_copy` requires the D-10 note to stay its own paragraph.
**How to avoid:** name the tested version(s) in prose ("tested on Python 3.14"); put the `python3 --version` check in the root README only, or omit it. If the shared D-02 block appears in both READMEs, it must also contain no `python3` literal. Run `pytest -q plugins/vibe-check/scripts/test_helper_invocation_safe.py -k Readme` after every README edit.

### Pitfall 2: The hook command may Block at portal Validate
**What goes wrong:** the portal rejects the submission form with "Command path can't be followed" because `hooks.json` runs `sh -c '<program>'` with `$1`.
**Why:** Phase 69 replaced the 2.15.0 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py hook` with an `sh -c` wrapper to refuse a missing script. The local validator (a subset) does not check this.
**How to avoid in this phase:** record it in the candidate record as a known risk for the pending portal Validate, and raise it with the owner. Do not change the hook in Phase 70 without an owner decision (Phase 69 locks: `test_gitguard.py -k HooksJson`, `test_hook_invocation_safe.py`).

### Pitfall 3: The CI skip guard is pinned to one Python
**What goes wrong:** a 3.10 matrix job produces different skips (or none of the recorded two) and `left_out_guard.py check-skips` fails; the file's own rule says "Pinned once: a later difference is a stop, never an edit to this list" (L60-64), and `APPROVED_SKIP_REASONS` allows only two reasons.
**How to avoid:** the plan needs an explicit owner checkpoint to extend D-20 to a per-version recorded skip set (keyed by the job's Python version), with its own mutants in `test_left_out_guard.py`, and a recording run on the runner for the new version before it can be called green (same procedure as 2026-11-14). Any test that must skip on 3.10 (for example a tomllib-parsing test) needs a new approved skip reason.

### Pitfall 4: The workflow-shape locks reject a matrix as written today
**What goes wrong:** `test_workflow_shape.py` pins one `runs-on` value (`ubuntu-24.04`), exactly one pytest line, the setup-python SHA and the `pytest==9.0.3` pin. A `strategy.matrix` with `python-version: ${{ matrix.python }}` passes `no_secrets_holds` (that clause only rejects `${{ … github.event/head_ref … }}` expansions), and **no** clause requires `python-version: '3.14'` today, so neither the current single version nor a future matrix is locked. D-07 needs new clauses, each with a mutant: "the matrix lists exactly the documented tested versions", "every job runs the same pytest line and guards", "`fail-fast: false`" (a failure on the minimum must not cancel the 3.14 job, or vice versa); and `TestEveryClauseHasAMutant` must cover them.
**Warning signs:** a new clause without a mutant fails `TestEveryClauseHasAMutant`.

### Pitfall 5: pytest 9.0.3 cannot run on 3.9
**What goes wrong:** a 3.9 CI job cannot install the pinned `pytest==9.0.3` (`requires_python >=3.10`); `tools_pinned_hold` requires that exact pin.
**How to avoid:** do not propose a minimum below 3.10 unless the owner accepts a second pytest pin and the matching lock change.

### Pitfall 6: Outcome-line wording locks are prose-only today
**What goes wrong:** nothing currently tests the rendered `⊘ Codex skipped:` / `✓ Codex joined` text; a change could silently drop the "exactly one line" rule.
**How to avoid:** add static locks on `30-codex-collect.md` step 5 (the four bullets exist, the failed bullet names `timeout`, the skipped bullet excludes it, the "never zero, never two" sentence stays) with one mutant each; and a fixture that runs the real collect fence for rc 0 / 124 / 3 / missing rc / focus-missing and asserts the line-selection data (`CODEX_COLLECT` + new kind), extending `test_codex_collect.py`.

### Pitfall 7: Kickoff label is referenced by a static lock
`test_agent_prompts.py` L451 `DISCLOSURE_HEAD = "2. **Disclosure line"` and the ordering check (focus-fact line before the disclosure line, L464-465) depend on the step-2 heading, not on the model text, so changing `(GPT-5-codex, …)` to `(Codex (configured default), …)` should not break them. Add a lock that the disclosure line contains "configured default" and no `GPT-` token, with a mutant that restores `GPT-5-codex`.

### Pitfall 8: Historical records must not be relabelled
`docs/efficacy/RESULTS-v2.*.md`, `docs/design/**`, ROADMAP history and GitHub release notes keep "GPT-5-codex" and old numbers. A repo-wide `sed` would violate D-08/D-12. Scope edits by file list.

## Code Examples

### Prose word count (portal rule: code-block words excluded)
```python
# stdlib only; run as: python3 -I wordcount.py plugins/vibe-check/README.md
import re, sys
text = open(sys.argv[1], encoding="utf-8").read()
text = re.sub(r"```.*?```", " ", text, flags=re.S)   # fenced blocks
text = re.sub(r"`[^`]*`", " ", text)                  # inline code (conservative)
text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # keep link text, drop URLs
print(len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’-]*", text)))
```

### Clean-export validation (what the portal reads is the commit)
```bash
bash -s <<'BASH'
set -e
OUT=$(mktemp -d)
git archive HEAD plugins/vibe-check | tar -x -C "$OUT"
claude plugin validate --profile directory "$OUT/plugins/vibe-check"; echo "exit=$?"
git ls-files plugins/vibe-check | grep -iE '\.DS_Store|Thumbs\.db|desktop\.ini|__MACOSX' || echo "no OS metadata tracked"
git ls-files -z plugins/vibe-check | xargs -0 stat -f '%z %N' | awk '$1>262144'   # macOS stat; Linux: stat -c '%s %n'
git ls-files plugins/vibe-check | wc -l
BASH
```

### Node-ID comparison skeleton (D-04)
```bash
bash -s <<'BASH'
pytest --collect-only -q -p no:cacheprovider plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools \
  | grep '::' | sort > "$PHASE_DIR/70-ids-before.txt"
pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools \
  --junitxml="$PHASE_DIR/70-before.xml"
BASH
```
Then a stdlib script maps each before-id through the committed `old file → new file` table for moved classes and compares sets and per-id outcomes with the after-run XML.

## State of the Art

| Old | Current | When | Impact |
|-----|---------|------|--------|
| Two-step marketplace install (`/plugin marketplace add` + `/plugin install name@marketplace`) | One-step `/plugin install vibe-check --marketplace thejuran/marketplace` | Claude Code 2.1.275 `[CITED: local validator advice]` | Show both in README |
| Aliases → Opus 5 / Sonnet 5 / Haiku 4.5 / Fable 5.1 | Aliases → Opus 5.5 / Sonnet 5.5 / Haiku 5.5 / Fable 5.2 on the Anthropic API; provider-dependent | 2026 `[CITED: code.claude.com/docs/en/model-config]` | README model names and prices stale |
| Hook `python3 ${CLAUDE_PLUGIN_ROOT}/…` | `sh -c` wrapper (Phase 69) | 2026-11-30 | Portal "inline program" Block risk |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Most Claude Code users are billed by plan, not per token | Cost evidence | Low — only strengthens the removal recommendation |
| A2 | The portal treats `sh -c '<program>'` with `$1` as an "inline program" / "another variable" and Blocks | Portal facts, Pitfall 2 | High if wrong in the other direction: submission blocked at Phase 71 / owner time. Only portal Validate settles it |
| A3 | The Codex plugin's Node ≥ 18.18 requirement (from the local marketplace clone README) still holds for companion 1.0.4 | Standard Stack | Low; verify against github.com/openai/codex-plugin-cc when writing the docs |
| A4 | GitHub-hosted ubuntu-24.04 offers Python 3.10 through setup-python | Python matrix | Low |

## Open Questions (RESOLVED)

1. **Hook command vs portal "inline program" rule (owner decision).**
   - RESOLVED: owner chose to change the hook in this phase — 70-CONTEXT.md D-14, amended by D-14a (no fail-open case; fallback keeps the Phase 69 hook and records the conflict).
   - Known: portal doc says Blocks; Phase 69 introduced `sh -c`; local validator silent.
   - Unclear: whether the portal actually flags this shape.
   - Recommendation: record as "pending portal Validate — known Block risk" in the candidate record and surface to the owner at the plan checkpoint. Not in PKG-01..05; any hook change is a separate owner-approved item (it would reopen Phase 69's locks).
2. **The `--all` estimate gate's dollar bracket (runtime output).**
   - RESOLVED: remove the dollar bracket from docs and `--all` output — 70-CONTEXT.md "Settled without a question (follows D-11)".
   - Known: `03-estimate-gate.md` computes `~$lo–$hi` from a byte proxy and hard-coded 2026-09-08 prices; no test locks the dollar text; README says "`--all` prints its own estimate".
   - Unclear: D-11 names "dollar ranges" in docs; the gate is behavior.
   - Recommendation: apply D-11 consistently — keep exact dispatch counts and the time band, drop the dollar bracket and price anchors from the gate and from the `deep-review.md`/`20-dispatch.md` cost notes, keep the caveat line reworded ("actual usage depends on your plan or API pricing"). Confirm with the owner at plan review because it changes what users see before an `--all` run.
3. **Claude model names in public docs.**
   - RESOLVED: family names in sections this phase edits — 70-CONTEXT.md "Settled without a question".
   - Known: README names Sonnet 5 / Opus 5 / Haiku 4.5 / Fable 5.1; aliases now resolve to newer, provider-dependent versions.
   - Recommendation: in the sections Phase 70 already edits (What runs where, Quick Start comments, file tree, config/model table), name families ("Sonnet", "Opus", "Haiku", "Fable — whatever Claude Code's alias resolves to for your account") rather than versions. Leave measured-run records ("a Fable 5.1 session") untouched — they are historical. Small, same files, same truthfulness goal; flag at plan review as within SC-4's "every public statement is truthful" rather than a new item.
4. **Python minimum (owner decision at plan review).**
   - RESOLVED: Option B — fix the three fences, minimum 3.11, CI 3.11 + 3.14 — 70-CONTEXT.md D-13.
   - Known: 3.10 fails 62 TOML-dependent tests; 3.11–3.13 fail the inline-`-c` indentation defect in the Codex fences; 3.14 passes (§Python support evidence).
   - Recommendation: Option A (document 3.14 as the tested version, describe the older-version and TOML behaviour, no matrix change), carry Option B (fix the three fences, then test 3.11+). If the owner picks B, the plan adds: a two-sided reproduction of the fence defect on 3.13, the fence fix with its locks and mutants, the matrix clauses (Pitfall 4) and the per-version skip set (Pitfall 3, owner checkpoint).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.14 | Suite, CI parity | ✓ | 3.14.5 (Homebrew) | — |
| Python 3.10 | Proposed minimum run | ✓ (installed via `uv python install 3.10` this session) | 3.10.21 | CI job |
| Python 3.11 / 3.9 / 3.8 | Evidence runs | ✓ | 3.11.14 / 3.9.6 (system) / 3.8.20 (uv) | — |
| pytest | Suite | ✓ | 9.0.3 (8.4.2 in the 3.9 scratch venv) | — |
| Claude Code CLI | `claude plugin validate` | ✓ | 2.1.333 | — |
| Codex companion | Offline compatibility record | ✓ | 1.0.4 | — |
| node | Codex | ✓ | 25.9.0 | — |
| timeout / gtimeout | Codex watchdog | ✓ | GNU coreutils | — |
| Network (GitHub) | Online link check, CI | ✓ | `github.com/thejuran/vibe-check` and `/marketplace` return 200 | Record as pending if offline |
| Portal Validate, marketplace install of the candidate, name validation | PKG-05 | ✗ (not authorized) | — | Record as **pending** |

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.3 running unittest-style classes (stdlib only in plugin code) |
| Config file | none (locked: `no_config_file_holds` forbids pytest.ini/pyproject/conftest) |
| Quick run command | `pytest -q -p no:cacheprovider <touched test files>` |
| Full suite command | `pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools` (bare `pytest`, not `python3 -m pytest`) |
| Stdlib gate | `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` |
| Baseline | 5,410 passed / 3 skipped at Phase 69 gate (bd6b532c); re-record at `db5bbb28` before any edit |

### Phase Requirements → Test Map
| Req / SC | Behavior | Test Type | Automated Command | File Exists? |
|----------|----------|-----------|-------------------|-------------|
| PKG-01 / SC-1 | Plugin README ≥40 prose words, D-10 note verbatim, no `python3`, absolute links only, required vs optional sections present | static lock + mutants | `pytest -q plugins/vibe-check/scripts/test_readme_setup.py plugins/vibe-check/scripts/test_helper_invocation_safe.py -k "Readme or readme"` | ❌ Wave 0 (`test_readme_setup.py`) |
| PKG-01 / D-02 | Shared setup block identical in both READMEs | static lock + drop/reword mutants per copy | same file | ❌ Wave 0 |
| PKG-01 / SC-1 | Directory validator passes on clean export; word count and link check recorded | manual-recorded command | clean-export fence above | record in `70-CANDIDATE-CHECKS.md` |
| D-03/D-04 | Every original node id collected after split, same outcomes; no file > 256 KiB in plugin folder | script + mutation | id-compare script; `git ls-files -z plugins/vibe-check \| xargs -0 stat …` | ❌ Wave 0 (compare script + before lists) |
| PKG-02 / D-05 | Docs name exactly the CI-tested version(s); CI runs that set | static lock (README text ↔ workflow `python-version` values) + mutant | `pytest -q plugins/vibe-check/scripts/test_readme_setup.py -k python .github/scripts/test_workflow_shape.py` | ❌ Wave 0 |
| PKG-02 / D-06 | TOML behaviour below 3.11 stated (ignored, defaults, notice on every review); notice reaches the config-health line | unit (forced, existing) | `pytest -q plugins/vibe-check/scripts/test_config.py -k tomllib` | ✅ existing (`test_no_tomllib_degrades`) |
| PKG-02 (Option B only) | Indented-`-c` fences fail on 3.13 before the fix, pass after; matrix locked; per-version skip set | two-sided fixture + CI + mutants | real-fence fixture on a 3.13 interpreter; `pytest -q .github/scripts/test_workflow_shape.py .github/scripts/test_left_out_guard.py` | ❌ only if B chosen (owner checkpoint) |
| PKG-03 / D-08 | No `GPT-5` token in current runtime/contract/README text; disclosure says configured default; launch has no `--model` | static lock + mutants | `pytest -q plugins/vibe-check/scripts/test_agent_prompts.py -k "codex and (label or disclosure or model)"` | extend existing |
| PKG-03 / D-09 | rc 0 → joined; 124 / other non-zero / missing rc / untranslatable → failed; gate slugs and focus-missing → skipped; off line unchanged; exactly one line | fixture (real fences) + static | `pytest -q plugins/vibe-check/scripts/test_codex_collect.py plugins/vibe-check/scripts/test_agent_prompts.py -k "collect or outcome"` | extend existing |
| PKG-04 | README has 12/15 beside 15/15, MISS + false alarms, not-measured line, link to RESULTS-v2.11; no `$` amounts in README/commands/phases cost text; D-12 disclaimer at the size paragraph; Codex billing sentence | static lock + mutants | `pytest -q plugins/vibe-check/scripts/test_readme_setup.py -k claims` | ❌ Wave 0 |
| PKG-05 / SC-5 | Candidate record lists each check performed (with evidence) or pending; companion 1.0.4 offline checks pass | existing fixtures + record | `pytest -q plugins/vibe-check/scripts/test_codex_gate.py plugins/vibe-check/scripts/test_codex_translate.py plugins/vibe-check/scripts/test_codex_collect.py` (136 passed on 3.14 this session; the collect timing test can flake under heavy load — re-run alone) | ✅ existing |
| Regression | Full suite, stdlib gate, replay 170/0 vs 2.15.0 unchanged | full | full suite command + replay as in 69-06 | ✅ |

### Sampling Rate
- **Per task commit:** quick run of touched test files
- **Per wave merge:** full suite command + stdlib gate
- **Phase gate:** full suite green on 3.14 locally and on the minimum (local venv), CI green on the pushed branch for every matrix job, replay unchanged, before `/bm:verify-work`

### Wave 0 Gaps
- [ ] `plugins/vibe-check/scripts/test_readme_setup.py` — D-02 parity, PKG-01 content checks, PKG-02 tested-version text, PKG-04 claims locks (each with a mutant)
- [ ] Node-id before-lists and junit baseline at `db5bbb28` (before the split) + compare script
- [ ] Only if Option B: owner checkpoint for a per-version skip set in `left_out_guard.py` (D-20 extension) and a 3.13 interpreter for the two-sided fence fixture

## Candidate checks (PKG-05) — what can be performed offline vs pending

| Check | How | Status at research time |
|-------|-----|-------------------------|
| `claude plugin validate --profile directory` on `git archive HEAD` export | fence in Code Examples | Performed on `db5bbb28`: passed, 1 warning (no icon) — redo on the final candidate |
| README prose word count (code blocks excluded) | word-count script | Redo on final README (today 71) |
| Link check | offline relative-link resolution + dated `curl` status per absolute URL | `github.com/thejuran/vibe-check` and `/marketplace` → 200 today |
| `license` field | read `plugin.json` | `"MIT"` present |
| Files > 256 KiB / file count / OS metadata / symlinks / `.gitattributes` | `git ls-files` scans | 2 oversized test files (to be split); 186 files; none of the rest |
| Codex companion offline compatibility (dated, version 1.0.4) | static read of `codex-companion.mjs` + existing fixtures | `setup --json` → `ready = node && codex && loggedIn` (L200), `.codex.available`, `.auth.loggedIn` match the probe; `adversarial-review` accepts `--base`, `--scope`, `--json` and joins positionals into the focus (L683-695); `--model` is optional and the vibe-check launch passes none (no `--model` in `codex_gate.py` or `phases/deep-review/*.md`); payload has `result`, `parseError`, `codex.status` and **no model field** (L419-437). Not authenticated or launched |
| Hook command vs portal "inline program" rule | portal Validate only | **Pending — known Block risk** (Pitfall 2) |
| Marketplace install of the exact candidate | live | Pending (Phase 71 / owner) |
| Portal Validate, name availability, security scan | portal | Pending (owner authorization; submission not authorized) |
| Icon | product decision | Pending (first portal save may fix the listing icon permanently) |

## Security Domain

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Codex auth stays with the Codex CLI; docs only |
| V5 Input Validation | yes (collect fence) | rc matched by a strict `case` as data, never `eval`; any new kind variable follows the same rule (existing mutant pattern L2147) |
| V14 Configuration | yes (CI) | Workflow keeps read-only token, no secrets, pinned actions; matrix must not add `${{ github.event… }}` |

| Threat | STRIDE | Mitigation |
|--------|--------|-----------|
| Undisclosed data flow flagged by the portal security scan | Information disclosure | README states Codex sends the diff to the user's Codex/OpenAI account when it runs, and that `gh` fetches PR diffs |
| Payload text reaching the outcome line | Tampering | The failed reason comes from rc/slug only; never from `payload.json` or stderr |

## Sources

### Primary (HIGH)
- https://claude.com/docs/plugins/pre-submission-checklist — README/license/file/hook rules, results (fetched 2026-11-30)
- https://code.claude.com/docs/en/model-config — alias resolution table by provider (fetched 2026-11-30)
- https://pypi.org/pypi/pytest/9.0.3/json — `requires_python >=3.10`
- claude-api skill model/pricing table (cached 2026-11-03)
- Local: `claude plugin validate --profile directory` (Claude Code 2.1.333) on a `git archive HEAD` export
- Repo files read: `plugin.json`, `hooks/hooks.json` (and `d5acc19` version), `2c-codex-kickoff.md`, `30-codex-collect.md`, `45-persist.md`, `06-config.md`, `config.py`, `codex_gate.py`, `03-estimate-gate.md`, `20-dispatch.md`, `commands/deep-review.md`, `docs/architecture.md`, `RESULTS-v2.11.md`, `README.md`, `.github/workflows/offline-suite.yml`, `.github/scripts/test_workflow_shape.py`, `.github/scripts/left_out_guard.py`, `test_helper_invocation_safe.py` (Readme locks), `test_codex_collect.py`, `test_agent_prompts.py`, `test_decision_continuity.py`, `test_score.py` and their importers
- Codex companion 1.0.4 source (`codex-companion.mjs` payload shape, no model field) and the openai-codex marketplace README (local clone)

### Secondary (MEDIUM)
- None used beyond the above.

## Metadata

**Confidence breakdown:**
- Portal and packaging facts: HIGH — official checklist + local validator run this session
- Codex label/outcome: HIGH — source and existing tests read; companion payload inspected
- Claims inventory: HIGH — grep of tracked files
- Python range: HIGH that 3.10–3.13 fail today (measured, diffed against a same-condition 3.14 run); 3.12/3.13 were run on the four affected files only
- Hook Block risk: MEDIUM — documented rule, untested against the real portal

**Research date:** 2026-11-30
**Valid until:** 2026-12-30 (portal checklist and model aliases move quickly; re-check both before Phase 71)

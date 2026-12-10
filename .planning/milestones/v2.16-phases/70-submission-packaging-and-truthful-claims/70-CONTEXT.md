# Phase 70: Submission packaging and truthful claims - Context

**Gathered:** 2026-11-30
**Status:** Ready for planning
**Branch:** `feat/v2.16-phase-70` (cut from `main` at `90019f7b`, Phase 69 merged)

<domain>
## Phase Boundary

The submitted `plugins/vibe-check` folder meets the Claude developer portal's documented README and license requirements, and every public setup, model-label, efficacy and cost statement is truthful for the candidate (PKG-01..05, backlog 999.41). Documentation, labels, an outcome-wording fix, a test-file split, a Python CI matrix and a candidate check record. No portal submission, no live/paid runs (Phase 71 owns live evidence), no Codex adapter redesign, no new status system, no scorer/reviewer change.

</domain>

<decisions>
## Implementation Decisions

### Plugin-folder README (PKG-01)
- **D-01:** `plugins/vibe-check/README.md` is a standalone document covering: what vibe-check does, installation, both commands (`/review`, `/deep-review`), Python and Codex prerequisites, the Phase 69 safety boundary (D-10 text, unchanged), and the license (MIT). It clearly separates **required** setup from **optional** features, and links to the main README for full details. 300–600 words is a target, not a quota. Link check and prose word count are recorded (SC-1).
- **D-02:** One concise setup section appears in **both** READMEs with identical wording, guarded by a focused parity test (same pattern as Phase 69's locked D-10 note). Required Python setup is clearly distinguished from optional Codex setup. Extended troubleshooting stays in the main README only.

### Oversized test files (portal 256 KiB reviewer-hold risk)
- **D-03:** Split `scripts/test_score.py` (403 KB) and `scripts/test_decision_continuity.py` (278 KB) along existing test classes / feature groups, each resulting file comfortably below 256 KiB. Preserve test bodies, fixtures and discovery behavior.
- **D-04:** Verification is by **test identity, not just counts**: every original test node ID (collected before the split) must still be collected after it, mapped to its new file, and the passed/skipped counts must match — counts alone could hide a missing test replaced by a duplicate. Any other tracked text file in `plugins/vibe-check` over 256 KiB is handled the same way or recorded.

### Python version promise (PKG-02)
- **D-05:** Run the offline suite on the proposed minimum Python and on 3.14. Document the **exact versions verified**. Claim a supported **range** only if CI covers that range — if the docs promise intervening versions, those go in the CI matrix too. Otherwise the docs name the tested versions, not a range.
- **D-06:** If the supported minimum is below 3.11: verify (fixture/CI) and document that `.vibe-check.toml` is ignored, defaults apply, and a **visible notice** explains it (`config.py` already emits `config: tomllib unavailable (Python < 3.11) — using defaults`; confirm it reaches the user). If validation on the proposed minimum fails, do **not** lower the minimum — pick a higher one that passes.
- **D-07:** CI runs the offline suite on the oldest supported version and 3.14 on **every PR** (plus any intervening versions the docs promise), including the below-3.11 settings-fallback check when applicable. Docs call these "tested versions".

### Codex label (PKG-03)
- **D-08:** Wherever no explicit model is passed, current runtime output and current docs/contract text say **"Codex (configured default)"**. Remove the hardcoded "GPT-5-codex" from current text (`phases/deep-review/2c-codex-kickoff.md` kickoff line, `agents/codex-adversarial.md`, README "What runs where", config table, file tree comment, etc.). Do **not** read Codex settings files to guess the model. Show a specific model only if the run itself reliably reports it. Historical release/efficacy records keep their original wording. The launch continues to pass no model override (verify).

### Codex outcomes (PKG-03)
- **D-09:** Keep `⊘ Codex skipped: <reason>` for passes **never attempted** (off excluded — it keeps its own line; not-installed, unauthenticated, unrepresentable scope, etc.). Use `✗ Codex failed: <reason>` for passes that were attempted but did not finish usably: **timeouts, crashes, unreadable output**. Preserve existing reason codes (`codex_gate.py` `SLUGS`) and statuses — no new status system. Fixtures test both wording paths. A skipped or failed pass is never described as a clean Codex review.

### Efficacy claims (PKG-04)
- **D-10:** Wherever the v2.11 headline result appears in public docs, both readings are visible and the MISS is attributed to false alarms. Owner's wording model: "v2.11 caught 15/15 issues (12/15 under a stricter reading of one diff's titles), but received a MISS verdict due to false alarms." Keep the "current release not measured" disclosure and the link to the detailed results (`docs/efficacy/RESULTS-v2.11.md`).

### Cost claims (PKG-04)
- **D-11:** Keep dollar ranges **only** if they can be recalculated from the plugin's current models, current pricing and **documented** usage assumptions. Otherwise remove them until there is a defensible estimate. Any estimate kept is labelled unmeasured and states what it includes. Codex usage is described as **excluded and subject to the user's plan or billing arrangement** — not necessarily a separate charge. (Note: 999.12 was a NO-GO on accounting, so documented usage assumptions may not exist — removal is the likely outcome; the researcher must show the basis if ranges are kept.)
- **D-12:** Add one disclaimer where the bytes/steps figures first appear: "These figures measure instruction-text size and step counts, not actual token usage or billing. Smaller numbers do not guarantee lower costs." Remove any unsupported monetary-savings claims elsewhere in the docs. Do not rewrite every historical entry.

### Claude's Discretion
- Exact README structure, headings and prose (within D-01/D-02).
- The proposed Python minimum to try first (evidence-driven; D-05/D-06 bind the outcome) and the CI matrix mechanics.
- Split boundaries and new test file names (D-03), and the node-ID mapping mechanism (D-04).
- Which `SLUGS` map to "failed" vs "skipped" (guide: `timeout` and collection/translation failures → failed; probe/representability/availability gates → skipped), the rendering mechanism, and how the outcome reaches the line.
- Candidate check record (SC-5/PKG-05): location and format, e.g. `70-CANDIDATE-CHECKS.md` in the phase dir; lists each installation and portal check (`claude plugin validate`, README word count + link check, license field, file-size scan, tracked `.DS_Store` scan, marketplace install of the exact candidate, portal name validation) as **performed (with evidence) or pending** — live/portal items stay pending for Phase 71 / owner authorization, never marked passed. Includes the dated Codex companion offline compatibility check (version tested; discovery, readiness JSON, invocation args, translation, failure handling via local fixtures), static only.

### Owner decisions at plan-phase (2026-11-30, after research)
- **D-13 (Python minimum — research Option B):** Fix the three indented inline `python3 -I -c` programs in the Codex fences (they raise `IndentationError` below 3.14, so a finished Codex review reads as unreadable on 3.12/3.13). Reproduce two-sided first (fails on a pre-3.14 interpreter before the fix, passes after). Then the supported minimum is **3.11**; CI runs the offline suite on **3.11 and 3.14 on every PR** (D-05/D-07). The owner authorizes the needed per-version skip-set extension to the D-20 left-out guard and the workflow-shape lock updates. Docs name 3.11 and 3.14 as the tested versions (no wider range unless CI covers it). D-06's below-3.11 TOML fallback becomes N/A for the supported range; docs may still note that older Pythons are unsupported.
- **D-14 (Hook command — portal risk):** Add a plan in this phase to change the Phase 69 git-safety hook so `hooks/hooks.json` no longer uses an inline `sh -c '<program>'` with `$1`. Target: every command path written in full from `${CLAUDE_PLUGIN_ROOT}`, with no other variable, command substitution, wildcard or inline program (portal pre-submission checklist hook rule), while **keeping Phase 69's safety behavior** (refuse/fail safe when the script is missing; no unsafe interpreter lookup). Update the Phase 69 locks (`test_gitguard.py -k HooksJson`, `test_hook_invocation_safe.py`) in step, mutation-test the new lock, and keep the Phase 69 D-10 README note truthful. The candidate record still lists portal Validate as pending.
- **D-14a (owner amendment, 2026-11-30, after plan-check):** The owner **accepts** Python's generic missing-file error (e.g. `can't open file`) in place of Phase 69's own reinstall message (amends Phase 69 D-07/D-08), provided the reinstall instructions stay in the README. The owner does **not** accept any fail-open case. The D-14 invocation must **block** (hook exit 2 / blocking outcome) when the script path is **missing**, **empty** (0-byte file and empty/absent plugin root), or a **directory**, and when the **whole plugin folder is removed**. Investigate a portal-compliant invocation that achieves this and test every case (two-sided, mutation-tested). **Fallback:** if no D-14-compliant invocation blocks all of these, keep the existing Phase 69 fail-closed hook unchanged and record the D-14 portal-rule conflict in the candidate record as a known risk for portal Validate.
- **D-14b (owner amendment, 2026-11-30, after revision 1 measured the Phase 69 hook):** The owner's earlier assumption that the Phase 69 hook blocks every case was wrong: a 0-byte `gitguard.py` passes `[ -f "$1" ]` and Python exits 0 (allow). **FALLBACK now fixes this:** the Phase 69 hook must require the script to be a **regular, non-empty file** (keep the regular-file test and add a non-empty test, e.g. `[ -f "$1" ] && [ -s "$1" ]`), and keep the existing empty-plugin-root and directory-path blocking. Test all four failure cases (missing script, directory, empty plugin root, 0-byte script) two-sided and mutation-tested, **and** verify a valid script still runs normally. Record the unresolved D-14 portal-rule conflict in the candidate record. **Wording limit:** describe this as covering those four failure cases, never as protection against every corrupted or invalid script.
- **D-14c (owner, 2026-11-30):** `python3` missing from PATH is an **accepted known limit** (Python is a documented prerequisite; replacing the launcher is out of scope). Record the measured behavior explicitly — "if `python3` is unavailable on PATH, the safety hook cannot run and tool calls are not blocked" — in the README prerequisites and the candidate record. Every fail-closed claim is limited to the tested script-path cases **when Python is available**.
- **D-14d (owner, 2026-11-30, at the plan-check escalation):** Qualify the `hooks/hooks.json` description in 70-04 and update its Phase 69 description test in step. Meaning: the guard normally leaves main-session calls unaffected, but a missing safety script blocks calls until the plugin is reinstalled, provided Python is available. Do **not** say "never fires": the hook runs before tool calls; whether it **blocks** them is the distinction that matters.
- **Settled without a question (follows D-11):** remove dollar ranges from public docs **and** the `--all` estimate output; keep agent counts and time bands. README model references use family names ("Sonnet", "Opus") in sections this phase edits.

### Carried forward (locked, not re-asked)
- Phase 69 D-10 note text stays verbatim in both READMEs; Phase 70 must not contradict it.
- Codex: keep the optional `codex@openai-codex` plugin + companion; no bundling, no direct adapter, no model pin, no credential handling; `off`/`auto`/`on` behavior and native-only continuation preserved (MAINTENANCE.md dependency decision).
- Reproduce first where a behavior change is claimed (the outcome-wording gap and stale label are demonstrated in source); two-sided checks; mutation-test every new lock (no decorative guards).
- Offline only; paid/live checks and portal submission need separate owner approval.
- Scope discipline: new work only for the 4 classes; carry the rest.

</decisions>

<specifics>
## Specific Ideas

- Efficacy sentence model (owner): "v2.11 caught 15/15 issues (12/15 under a stricter reading of one diff's titles), but received a MISS verdict due to false alarms."
- Bytes/steps disclaimer (owner): "These figures measure instruction-text size and step counts, not actual token usage or billing. Smaller numbers do not guarantee lower costs."
- Codex billing phrasing: "excluded and subject to the user's plan or billing arrangement" — do not assert a separate charge.
- Test-split proof: counts alone are insufficient — compare collected node IDs before vs after.

</specifics>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Scope and requirements
- `.planning/ROADMAP.md` §"Phase 70" — goal + 5 success criteria; §"999.41" — packaging/prerequisite/disclosure scope and portal findings
- `.planning/REQUIREMENTS.md` — PKG-01..PKG-05
- `.planning/backlog/MAINTENANCE.md` §"Codex dependency, setup and model disclosure" — required label behavior, dependency decision, bounded follow-up, companion compatibility record; also its line-11 note on stale "+10 at the same site" prose in `2c-codex-kickoff.md` (fix only if touched and in scope)
- Portal pre-submission checklist: https://claude.com/docs/plugins/pre-submission-checklist (40 prose words, license, >256 KiB text files → possible hold, Python hooks → possible hold)

### Prior decisions
- `.planning/phases/69-safe-helper-invocation/69-CONTEXT.md` D-10 — README safety note wording (must stay)
- `.planning/ROADMAP.md` 999.34 WR-06 — minimum-Python disclosure belongs here

### Files to change / check
- `plugins/vibe-check/README.md` (exists, 71 words) and root `README.md` (cost §~L169, What runs where ~L167, v2.11 result ~L103, bytes/steps ~L68, config table ~L201, file tree ~L364)
- `plugins/vibe-check/.claude-plugin/plugin.json` (`license: MIT` present)
- `plugins/vibe-check/phases/deep-review/2c-codex-kickoff.md` (L103 kickoff label), `phases/deep-review/30-codex-collect.md` (L69–71 outcome line), `agents/codex-adversarial.md`, `agents/index.md`
- `plugins/vibe-check/scripts/codex_gate.py` (`SLUGS`), `scripts/config.py` (tomllib fallback ~L374)
- `plugins/vibe-check/docs/efficacy/RESULTS-v2.11.md` §limitations item 6 (12/15 source)
- `plugins/vibe-check/scripts/test_score.py`, `scripts/test_decision_continuity.py` (split targets)
- `.github/workflows/*.yml` (CI currently `python-version: '3.14'` only)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- Phase 69's README-note lock (one constant shared by both READMEs) — reuse for the D-02 setup-section parity test.
- `codex_gate.py` `SLUGS` (not-installed, unauthenticated, unavailable, whole-repo-non-representable, phase-diff-has-uncommitted-tail, range-not-identical, head-not-at-target, no-timeout-binary, focus-unreadable, timeout) — existing reason codes to reuse for skipped vs failed.
- `config.py` already degrades without `tomllib` and appends a warning — check it surfaces visibly.

### Established Patterns
- Stdlib-only Python helpers, pytest suite under `plugins/vibe-check/scripts/` (~5,410 passed / 3 skipped at Phase 69 gate); stdlib pin test.
- Exactly-one Codex outcome line per `/deep-review` (LEGIBLE-01, D-11 in 30-codex-collect.md); prose-pinned clauses have locks that must move in step.
- Historical release notes / efficacy records are preserved as written.

### Integration Points
- Prose instruction files (kickoff/collect) are what Claude executes at runtime — wording changes there are behavior changes and need fixture/lock coverage.
- CI workflow matrix; replay (170 runs) and phase differentials must stay unchanged except listed intended differences.

</code_context>

<deferred>
## Deferred Ideas

- Showing the concrete Codex model by reading Codex settings files — rejected for now (maintenance + misidentification risk); revisit only if the run itself reports the model.
- Moving all tests out of the plugin folder — out of scope (large restructure).
- Defensible dollar-cost estimate based on measured usage — would need accounting work (999.12 NO-GO); not this phase.

</deferred>

---

*Phase: 70-submission-packaging-and-truthful-claims*
*Context gathered: 2026-11-30*

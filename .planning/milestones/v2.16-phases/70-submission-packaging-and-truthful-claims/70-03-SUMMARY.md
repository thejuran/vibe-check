---
phase: 70-submission-packaging-and-truthful-claims
plan: 03
subsystem: deep-review Codex outcome reporting
tags: [codex, labels, outcomes, fixtures, mutants]
requires: ["70-02"]
provides:
  - "collect case printing CODEX_FAIL (cap / exit / no-result / none) beside CODEX_COLLECT"
  - "step-5 four-way outcome line: joined / skipped (never launched) / failed (launched, not usable) / off"
  - "Codex (configured default) label in the disclosure line and the contract"
  - "real-fence fixtures and static locks with mutants for all of the above"
affects: [70-07, 70-08, 71]
tech-stack:
  added: []
  patterns: ["second printed value from the same strict case arms instead of a new slug"]
key-files:
  created: []
  modified:
    - plugins/vibe-check/phases/deep-review/30-codex-collect.md
    - plugins/vibe-check/phases/deep-review/2c-codex-kickoff.md
    - plugins/vibe-check/agents/codex-adversarial.md
    - plugins/vibe-check/scripts/test_codex_collect.py
    - plugins/vibe-check/scripts/test_agent_prompts.py
decisions:
  - "The failure kind is a second value printed by the same strict case (CODEX_FAIL); no new slug, codex_gate.py SLUGS and the saved entry (status skipped, reason timeout) are unchanged"
  - "Under auto both the ⊘ and ✗ forms render quiet; under on the skip, failed and off forms render prominent"
requirements: [PKG-03]
metrics:
  duration: "~25 min"
  completed: 2026-12-01
  tasks: 2
  files: 5
---

# Phase 70 Plan 03: Codex configured-default label and failed-pass outcome Summary

/deep-review now labels Codex as "Codex (configured default)" because vibe-check passes no model. A Codex pass that was launched but did not finish usably now prints `✗ Codex failed: <what happened> (code: timeout)`. `⊘ Codex skipped:` is kept for passes that were never launched. The kind comes only from the collect fence's strict `case`, and nothing in the saved state changes.

## Commits

| Task | Gate | Commit | Files |
|------|------|--------|-------|
| 1 | RED | `441acf76` test(70-03): add failing locks for Codex failed-pass outcome and configured-default label | test_codex_collect.py, test_agent_prompts.py |
| 2 | GREEN | `1acd7e3b` feat(70-03): report a launched-but-unusable Codex pass as failed and label Codex by its configured default | 30-codex-collect.md, 2c-codex-kickoff.md, agents/codex-adversarial.md |

## Final texts

- Disclosure line: `▶ Running Codex (configured default) adversarial review in parallel (~1–3 min, deep-review only)…`
- Failed lines:
  - `✗ Codex failed: hit the 300 s limit (code: timeout)` (`CODEX_FAIL=cap`, rc 124)
  - `✗ Codex failed: exited with an error (code: timeout)` (`CODEX_FAIL=exit`, any other rc)
  - `✗ Codex failed: no result arrived (code: timeout)` (`CODEX_FAIL=no-result`, no rc by the end of the wait)
  - `✗ Codex failed: output unreadable (code: timeout)` (step 3 printed `__CODEX_UNTRANSLATABLE__`)
- Collect case arms (in order): `0) …join; CODEX_FAIL=none`, `124) …timeout; CODEX_FAIL=cap`, `focus-missing) …focus-unreadable; CODEX_FAIL=none`, `'') …timeout; CODEX_FAIL=no-result`, `*) …timeout; CODEX_FAIL=exit`. Two echoes follow them.
- Contract: the front-matter description says "Codex (configured default) adversarial review". The body says Codex uses whatever model the user's Codex is configured to use, and that vibe-check passes no model and does not read Codex settings. The "Timeout (failed pass)" entry covers the cap, an error exit, no result and unreadable output, and names the `✗ Codex failed` line with code `timeout`.

## Renamed test ID

`test_codex_collect.py::TestCodexCollectExecutable::test_abnormal_exit_is_a_timeout_skip` -> `test_codex_collect.py::TestCodexCollectExecutable::test_abnormal_exit_is_a_failed_pass`

## Fixtures (test_codex_collect.py, real fences, stub companion)

- joined (`ok`) -> `join`/`none`. Late launch (`slow`) -> `join`/`none`.
- hang -> rc 124 -> `timeout`/`cap`. Exit 3 -> `timeout`/`exit`.
- focus backstop -> `focus-unreadable`/`none`.
- no rc (bounded-wait test and the no-rename test) -> `timeout`/`no-result`.
- new `garbage` stub mode: collect prints `join`/`none`, then the real step-3 fence (extracted by the `CODEX_OUT="$CODEX_DIR/payload.json"` line, run in a fresh git repo with `VC_ROOT` set to the plugin) prints `__CODEX_UNTRANSLATABLE__`.
- control: the same step-3 fence translates the `ok` payload into the `codex-adversarial` object, so the unreadable case is not a vacuous pass.
- hostile rc: `$(touch PWNED)` and `0; touch PWNED` written to the rc file -> `timeout`/`exit`, and no PWNED file appears in the working folder or the collection folder.

## Static locks and mutants (test_agent_prompts.py)

- `CASE_ARMS` (five arms) and `COLLECT_ECHOES`. `collect_wait_is_bounded` also requires the two echoes right after `esac`. The existing mutants are kept: unwrapped wait, Bash timeout, `eval "CODEX_COLLECT=$RC"`, lenient `*)` (now on `CASE_ARMS[4]`), kickoff-timed, unchecked and late launch time. New mutants: `'')` arm removed; `CODEX_FAIL=cap` changed to `none` on the 124 arm; `eval "CODEX_FAIL=$RC"` inserted; `CODEX_FAIL` echo removed.
- `codex_outcome_problems`, one mutant per clause:
  - exactly-one-line rule
  - joined bullet
  - skipped bullet
  - skipped bullet without the no-`timeout` sentence
  - skipped bullet re-offering "step 2's collection"
  - failed bullet
  - each of the four failed texts (four subtests)
  - CODEX_FAIL-only source sentence
  - off bullet
  - "Do NOT invent new slugs"
  - saved entry `status \`skipped\`, reason \`timeout\``
  - never-a-clean-review sentence
  - Prominence paragraph naming `✗ Codex failed`
- `collect_failure_prose_problems`: the timeout branch re-described as a skip-and-note line trips, and the untranslatable paragraph re-described as "a skip" trips.
- `codex_label_problems`: restoring GPT-5-codex in the disclosure line trips both the line check and the fixed-model check. Deleting "(configured default)" from the disclosure line trips. Restoring GPT-5-codex in the contract description trips both checks. Removing "passes no model" from the contract trips.
- `no_model_override_problems`: this is a guard, not a RED item. It already passed at RED because the launch passes no model today. Mutants: `--model x` appended to the ARGS line trips, and `--model` planted in the codex_gate.py source trips.

## Verification (observed)

- RED (at 441acf76): the plan's selection exited 1. It had 18 failures, all AssertionError, and no import, name or syntax error. Failures included the missing `CODEX_FAIL` in the collect output, the `CASE_ARMS` mismatch, `no failed bullet`, and GPT-5-codex in the disclosure line and the contract description. `-k "not (collect or outcome or label)"`: 157 passed, exit 0. No phase or agent file was changed in that commit.
- GREEN (at 1acd7e3b): the plan's nine-file verify gave 457 passed and 1741 subtests passed, exit 0. `codex_gate.py`, `codex_translate.py`, `score.py` and `45-persist.md` are unchanged since db5bbb28 ("protected unchanged"). `grep -rn GPT-5` over `.md`, `.txt` and `.json` in plugins/vibe-check, excluding docs/efficacy and docs/design, printed nothing.
- `test_late_launch_finishing_near_the_cap_joins` run alone: 1 passed.
- Python 3.11 / 3.14 (scratch venvs, pytest 9.0.3, venv bin first on PATH), test_agent_prompts.py + test_codex_collect.py: 3.11.14 gave 196 passed, 167 subtests, exit 0. 3.14.5 gave 196 passed, 167 subtests, exit 0. Both failing-ID sets are empty and equal.
- Full plugin suite (main checkout, at 1acd7e3b): `pytest -q -p no:cacheprovider plugins/vibe-check/scripts` gave 4986 passed, 3 skipped, 9933 subtests passed, exit 0 (15:51). The finalize parity grid reported 0 unexpected.
- Plugin validator on a `git archive HEAD plugins/vibe-check` export (`claude plugin validate --profile directory .`):

```
⚠ Found 1 plugin directory warning:
  ❯ .claude-plugin/plugin.json icon: No icon (ICON_MISSING). ...
ℹ Advice (does not change the verdict):
  ❯ .../README.md: This README has no line that installs "vibe-check" from a marketplace. ...
✔ Validation passed
```

The icon warning and the README advice are outside this plan; the README is 70-08's work. The agent front matter parses.

## Deviations from Plan

**1. [Rule 3 - Blocking] Step-3 fence needle**
- **Found during:** Task 1
- **Issue:** The plan named the needle `scripts/codex_translate.py"`. `fenced_block_with` matches a whole stripped line, and no line in the step-3 fence equals that text.
- **Fix:** The fixture extracts the fence by its `CODEX_OUT="$CODEX_DIR/payload.json"` line, which is a whole line inside the same fence. `<the Phase-0 range arguments>` is rendered as `--cached` inside a fresh git repo.
- **Cost if wrong:** none; the fence is still read from the file, never retyped.
- **Commit:** 441acf76

**2. [Rule 2 - Completeness] Added a translate control test and two extra mutants**
- **Found during:** Task 1
- **Issue:** On its own, the unreadable-output fixture could pass for the wrong reason, for example if the fence failed for an environment reason.
- **Fix:** Added `test_translate_control_joins_a_clean_payload`, a "contract says passes no model" clause with a mutant, and a "CODEX_FAIL echo removed" mutant.
- **Cost if wrong:** a few extra seconds of test time.
- **Commit:** 441acf76

**3. [Rule 2] Quiet style under auto names both glyphs**
- **Found during:** Task 2
- **Fix:** The Prominence paragraph now says "render the `⊘` and `✗` forms QUIET" under auto/off, so a failed line under auto is a plain one-liner, as the plan decided.
- **Cost if wrong:** wording only.
- **Commit:** 1acd7e3b

## Known Stubs

None.

## Pending live check (Phase 71)

These lines have not yet been seen in a live /deep-review:
- the new disclosure line
- each `✗ Codex failed` line
- the quiet versus prominent rendering under auto and on

Every check above is offline, with a stub companion. No real Codex launch, authentication or network was used.

## Self-Check: PASSED

- FOUND: 30-codex-collect.md, 2c-codex-kickoff.md, codex-adversarial.md, test_codex_collect.py, test_agent_prompts.py
- FOUND commits: 441acf76, 1acd7e3b

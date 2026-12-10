# Phase 70: Submission packaging and truthful claims - Pattern Map

**Mapped:** 2026-11-30
**Files analyzed:** 24 (new + modified, incl. 2 phase artifacts)
**Analogs found:** 22 / 24

Scope reflects CONTEXT.md D-01..D-14 (D-13 = Option B: fix the three indented `-c` fences, test 3.11 + 3.14 in CI; D-14 = hook command without an inline `sh -c` program) plus the settled "remove dollar ranges, incl. the `--all` estimate output".

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `plugins/vibe-check/README.md` (rewrite) | doc | static text | root `README.md` + Phase 69 `Readme` locks | role-match |
| `README.md` (root; cost §~L169, What runs where L167, v2.11 L103, size L68, config table L201, tree L364) | doc | static text | itself (Phase 69 helper block) | exact |
| `plugins/vibe-check/scripts/test_readme_setup.py` (new) | test (static lock + mutants) | transform (text -> problem list) | `test_helper_invocation_safe.py` `Readme` L2518-2638 | exact |
| `scripts/test_score_*.py` (new split files) | test | n/a | `test_hook_invocation_safe.py` L42-47 (imports helpers from a sibling test module) + `test_confirmed_fix.py` L50 | exact |
| `scripts/test_decision_continuity_*.py` (new split files) | test | n/a | same | exact |
| `scripts/test_score.py`, `scripts/test_decision_continuity.py` (shrink; stay helper hosts) | test | n/a | — (keep in place) | — |
| node-ID compare script + before/after id lists (phase artifacts) | utility | batch (junit XML -> set diff) | `.github/scripts/left_out_guard.py` `observed_skips` / `skip_differences` L184-270 | role-match |
| `phases/deep-review/30-codex-collect.md` (step 2 case, step 3 fence, step 5 bullets) | instruction prose (runtime) | request-response (rc -> outcome line) | itself | exact |
| `phases/deep-review/2c-codex-kickoff.md` (L37-50, L80-84 fences; L103 label; L120 prose) | instruction prose (runtime) | request-response | itself | exact |
| `agents/codex-adversarial.md` (L3 front matter, L8) | contract doc | static text | itself | exact |
| `scripts/test_agent_prompts.py` (CASE_ARMS L546, collect regressions L2137-2165, disclosure lock near L451) | test (static lock) | transform | itself | exact |
| `scripts/test_codex_collect.py` (new outcome fixtures) | test (dynamic, real fences) | event-driven (bg launch + fg collect) | itself L134-310 | exact |
| fence-indent two-sided lock (new class; host `test_helper_invocation_safe.py` or `test_codex_collect.py`) | test | transform + subprocess | `test_helper_invocation_safe.py` `Sibling` L1264-1322 + `test_hook_invocation_safe.py` `sh_only_path` L153-160 | role-match |
| `.github/workflows/offline-suite.yml` (3.11 + 3.14 matrix) | config (CI) | batch | itself | exact |
| `.github/scripts/test_workflow_shape.py` (new clauses + mutants) | test (lock table) | transform | itself `CLAUSES`/`MUTANTS` L436-600, `runner_holds` L273 | exact |
| `.github/scripts/left_out_guard.py` (per-version `RECORDED_SKIPS`) | utility (CI guard) | batch | itself L55-80, `cmd_check_skips` L279-304 | exact |
| `.github/scripts/test_left_out_guard.py` | test | transform | itself `TestPinnedSkipList` L313-390 | exact |
| `plugins/vibe-check/hooks/hooks.json` (D-14) | config (hook) | event-driven (PreToolUse) | itself + 2.15.0 form (`d5acc19`) | exact |
| `plugins/vibe-check/hooks/<gitguard wrapper>.sh` (new, D-14 likely target) | utility (shell launcher) | event-driven | the current inline `sh -c` text in `hooks.json` | partial (no tracked runnable `.sh` exists) |
| `scripts/test_gitguard.py` (`HOOK_SHELL_PIECES`, `_hooks_json_problems` L1479-1536, `TestHooksJson` L1835-1897) | test (static lock) | transform | itself | exact |
| `scripts/test_hook_invocation_safe.py` + `test_helper_invocation_safe.py` (`hook_argv` L317, `hook_python_call` L741, `wrapper_hooks_json` L928) | test (behavior) | event-driven | itself | exact |
| `commands/deep-review.md` Cost note (L190+), `phases/review/20-dispatch.md` L42, `phases/review/03-estimate-gate.md` L32-59, `docs/architecture.md` L47-49 | instruction prose / doc | static text | itself | exact |
| `70-CANDIDATE-CHECKS.md` (phase artifact) | evidence record | — | none in repo | no analog |
| node-ID mapping table artifact | evidence record | — | none | no analog |

## Pattern Assignments

### `plugins/vibe-check/scripts/test_readme_setup.py` (new; D-02 parity, PKG-01 content, PKG-02 tested versions, PKG-04 claims)

**Analog:** `plugins/vibe-check/scripts/test_helper_invocation_safe.py` L2518-2638 (Phase 69 D-10 lock).

**Constants + site list** (L2521-2536) — copy the shape; resolve paths from the plugin root, not CWD:
```python
HELPER_SAFETY_NOTE = (
    "vibe-check prevents reviewed repositories from injecting Python startup "
    ...
    "sandbox those prerequisites.")
PLUGIN_README = os.path.join(tccv.PLUGIN_ROOT, "README.md")
ROOT_README = os.path.join(tccv.REPO_ROOT, "README.md")
README_SITES = (PLUGIN_README, ROOT_README)
```
For the new file, do not import `tccv`; compute `PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))` and `REPO_ROOT = dirname(dirname(PLUGIN_ROOT))` (same as `test_cross_call_vars.py` L278-279).

**Problem-list checker + whitespace collapse** (L2539-2553):
```python
def _collapse(text):
    return " ".join(text.split())

def readme_note_problems(sites):
    return ["%s lacks the helper safety note" % path
            for path, text in sites
            if HELPER_SAFETY_NOTE not in _collapse(text)]
```
D-02 adaptation (RESEARCH Pattern 2): the setup section is multi-paragraph, so extract a **delimited block** per site (fixed start heading line through the next heading of equal level, like `root_readme_helper_block` L2556-2563) and compare `_collapse(block_plugin) == _collapse(block_root)`; return one named problem per failing site.

**Per-copy mutant harness** (L2584-2609) — reuse verbatim shape:
```python
def _mutant_each_copy(self, mutate):
    sites = self.sites()
    for index, (path, text) in enumerate(sites):
        with self.subTest(path=path):
            mutated = mutate(text)
            self.assertNotEqual(mutated, text)
            mutant_sites = list(sites)
            mutant_sites[index] = (path, mutated)
            self.assertEqual(readme_note_problems(mutant_sites),
                             ["%s lacks the helper safety note" % path])
```
Mutants to provide (VALIDATION map): drop the block per copy; reword one word in one copy; remove the required/optional distinction; restore `GPT-5-codex`; re-add a `$` amount; drop "12/15"; drop the D-12 disclaimer; change the named Python version so README and workflow disagree.

**Constraint from existing Phase 69 locks that the new README must keep passing** (L2611-2638):
- `test_note_is_one_paragraph_in_every_copy` — D-10 note stays its own paragraph.
- `test_readmes_claim_no_sandbox` — no "sandboxes your" / "isolates your interpreter" anywhere in the plugin README.
- `test_plugin_readme_holds_no_helper_invocation` — `assertNotIn("python3", text)` on the **whole** plugin README, so the shared D-02 block must not contain the literal `python3` (name "Python 3.11 and 3.14" in prose).
- `test_root_readme_names_what_users_notice` — root heading `**Also after 2.15.0 (not yet released) — helper and hook safety.**` must stay with its phrases (L2530-2535); if D-14 changes the hook, keep the recovery-command phrases truthful.

**README <-> workflow version lock (PKG-02):** read `python-version` values from `.github/workflows/offline-suite.yml` with the same `_lines`/regex approach as `test_workflow_shape.runner_holds` L273-284 and assert the README's tested-version sentence names exactly that set.

---

### Split test files (`test_score.py` 403,253 B; `test_decision_continuity.py` 277,721 B -> each < 262,144 B)

**Analog for the new file header:** `plugins/vibe-check/scripts/test_hook_invocation_safe.py` L35-47:
```python
import json
import os
...
import unittest

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import test_gitguard as tgg  # noqa: E402  (hook cases, payloads, blocks)
import test_helper_invocation_safe as thi  # noqa: E402  (old side, spawner)
```
and explicit-name import form, `test_confirmed_fix.py` L50:
```python
from test_score import _nv, _nv_cf, _nv_env, _nv_rows  # noqa: E402
```
Rules (RESEARCH Pattern 3 + repo convention `py-wildcard-import: explicit 100%`): never `import *`; never import a `TestCase` class from the host module (pytest would collect it twice). Each new file also needs `sys.path.insert(0, dirname(__file__))` before sibling imports, as `test_score.py` L27-31 does for `import score`.

**Hosts must keep every helper — 11 other test files import them:**
`test_carry_state.py:3348 import test_score as ts`, `test_verified_fixes.py:48 from test_score import GOLDEN_DIGEST, _verdict_rejections, make_finding`, `test_confirmed_fix.py:50`, `test_carry_writers.py:376`, `test_decision_continuity.py:70 from test_score import GOLDEN_DIGEST`; `import test_decision_continuity as tdc` in `test_closeout_fresh.py:71`, `test_diff_ranges.py:61`, `test_helper_consumers.py:76`, `test_scope_bind_prose.py:47`, `test_worktree_snap.py:43`, `test_batch_card.py:236/308`. Move **classes only**.

**Do not move** (RESEARCH anti-patterns): the mutation classes in `test_decision_continuity.py` L4948-5081 that patch `sys.modules[__name__]` (`forced_reask_pairs`, `stamp_map_with_pairs`, `next_cf`) — moved, the patch lands on the wrong module and the mutant stops tripping. `TITLE_B`/`TITLE_C` are rebound (L718/L1277, L721/L1305): classes that read them must stay with the module holding the final binding, or import the final value explicitly and prove the same.

**Name references to leave alone:** `test_workflow_shape.py` L478-479/554/556 and `test_left_out_guard.py` L190/547/574 use `test_score.py` only as planted mutant strings; `test_verified_fixes.py` L858 is a filename-pairing fixture. None of the CI left-out ids or `RECORDED_SKIPS` live in the split files.

---

### Node-ID compare script (phase artifact, D-04)

**Analog:** `.github/scripts/left_out_guard.py` — junit parsing to `(test id, outcome)` and set differences.
- `_test_id(classname, name)` L184 and `observed_skips(xml_path)` L194-222: convert junit `classname` (`plugins.vibe-check.scripts.test_x.TestY`) back to a node id using `PLUGIN_CLASSNAME_PREFIX`/`PLUGIN_PATH_PREFIX` (L83-84).
- `skip_differences(observed, recorded)` L262 -> `(unexpected, missing)`; reuse that two-list report for `before (mapped) vs after`.
- Output style: `_stop(message, details)` L96-99 ("... — STOPPING" on stderr, exit 1).
Run stdlib-only with `python3 -I`. Mutation check: drop one id / duplicate one id from the after list and show both are reported.

---

### `phases/deep-review/30-codex-collect.md` (D-09 outcome wording; D-13 fence fix)

**Current case block** (L19-25) — the decision data; persisted slug stays `timeout`:
```bash
case "$RC" in
  0) CODEX_COLLECT=join ;;
  124) CODEX_COLLECT=timeout ;;
  focus-missing) CODEX_COLLECT=focus-unreadable ;;
  *) CODEX_COLLECT=timeout ;;
esac
echo "CODEX_COLLECT=$CODEX_COLLECT"
```
If a plain failure kind is added (RESEARCH Pattern 1: e.g. `CODEX_FAIL=cap|exit|no-result`), set it inside the same strict `case` arms and echo it as a second `KEY=value` line; never `eval`, never from `payload.json`/stderr (L27 sentence must stay true).

**Step 5 bullets** (L69-74): split the "skipped" bullet into `⊘ Codex skipped: <slug>` (gate / dir check / launch backstop `focus-unreadable` — nothing launched) and a new `✗ Codex failed: <reason>` bullet (collect-time `timeout`: rc 124, other non-zero, missing rc, `__CODEX_UNTRANSLATABLE__`). Keep "EXACTLY ONE Codex-status line — never zero, never two", "Do NOT invent new slugs", the off bullet verbatim, and the D-12 Prominence paragraph (extend it to name the failed form under `on`). Step 2 L29 and step 3 L61 currently say "print the skip-and-note line" for these paths — reword to the failed line.

**D-13 fence fix target** (L41-53): the `python3 -I -c '` program body lines carry the list's 3-space indent. Fix = program body at column 0 inside the fence (or a sibling script run as `python3 -E -s "$VC_ROOT/scripts/…"`, matching the existing L54 call form). `phases/deep-review/01d-coverage.md` L59 is the already-correct column-0 analog.

---

### `phases/deep-review/2c-codex-kickoff.md` (D-08 label; D-13 fences)

- L37-50 (`PROBE_FACTS=… python3 -I -c '` probe-facts program) and L80-84 (`CODEX_DECISION=$(python3 -I -c '` envelope program): same indentation defect and same fix as above.
- L103 disclosure line: `▶ Running Codex adversarial review in parallel (GPT-5-codex, ~1–3 min, deep-review only)…` -> "Codex (configured default)".
- L120: "`codex`/GPT-5-codex child" -> "the spawned `codex` child".
- L96 skip line form `⊘ Codex skipped: <slug> — native review continues` (and L116 `unavailable`) stays "skipped" (never attempted).
Locks that read this file and must keep passing: `test_agent_prompts.py` `kickoff_gates_focus` L454-475 (keys on `DISCLOSURE_HEAD = "2. **Disclosure line"` L451, not model text), `kickoff_rc_is_atomic` L494-513, `kickoff_records_launch_time` L521-535; `test_codex_collect.py` `ARGS_LINE` L38 (launch fence extraction).

---

### `scripts/test_agent_prompts.py` (static locks for D-08/D-09)

**Analog:** itself. Static check functions return `False` on any deviation; regressions are asserted in a test with one `replace` mutant each.

Collect lock (L546-594):
```python
CASE_ARMS = ("0) CODEX_COLLECT=join ;;", "124) CODEX_COLLECT=timeout ;;",
             "focus-missing) CODEX_COLLECT=focus-unreadable ;;", "*) CODEX_COLLECT=timeout ;;")
...
    return list(block[case_at + 1:esac]) == list(CASE_ARMS)
```
Mutant pattern (L2137-2153):
```python
evaled = c[:case_at] + 'eval "CODEX_COLLECT=$RC"' + c[esac_end:]
self.assertIs(collect_wait_is_bounded(evaled), False)
lenient = c.replace(CASE_ARMS[3], "*) CODEX_COLLECT=join ;;")
self.assertNotEqual(lenient, c)
self.assertIs(collect_wait_is_bounded(lenient), False)
```
If the case arms change (fail kind), update `CASE_ARMS` and keep the eval + lenient mutants. Add: (a) a step-5 outcome lock (four bullets present, failed bullet names `timeout`, skipped bullet excludes it, "never zero, never two" kept) with one mutant per clause; (b) a label lock: disclosure line holds "configured default" and no `GPT-` token across the current-text file list (kickoff, codex-adversarial.md, root README sections), mutant restores `GPT-5-codex`; (c) "launch passes no `--model`" — assert `--model` absent from `ARGS_LINE_TEXT` (L450) and `codex_gate.py`.

---

### `scripts/test_codex_collect.py` (dynamic fixtures for joined / skipped / failed)

**Analog:** itself. Real fences extracted, never retyped (`fenced_block_with` L80-99 dedents by the fence's own indent; `render` L105-130 substitutes only placeholders). Stub modes via `STUB_MODE` (L51-68: `ok`, `slow`, `hang`, other -> exit 3).

Existing per-outcome tests to extend with the new kind/line data:
```python
def test_abnormal_exit_is_a_timeout_skip(self):      # L280 — rc "3" -> CODEX_COLLECT=timeout
def test_hang_hits_the_cap_without_hanging_collect(self):  # L274 — rc "124"
def test_focus_backstop_reaches_collect_through_rc(self):  # L287 — focus-unreadable (stays "skipped")
def test_wait_is_bounded_when_rc_never_appears(self):      # L295 — missing rc
def test_joined(self):                                      # L254 — rc "0"
```
Rename `test_abnormal_exit_is_a_timeout_skip` only with care: RESEARCH and the node-ID proof reference it; if renamed, record it as an intended id change. Untranslatable payload path: add a stub mode writing invalid JSON with exit 0 and run the step-3 fence (extract with the `scripts/codex_translate.py"` needle, as `Sibling` does) to assert `__CODEX_UNTRANSLATABLE__`. Known flake: `test_late_launch_finishing_near_the_cap_joins` under heavy parallel load — re-run alone.

---

### Fence-indent two-sided lock (D-13)

**Analog A — run a real fence through real shells:** `test_helper_invocation_safe.py` `Sibling.test_real_fences_still_work` L1284-1322:
```python
codex = tccv.substitute(
    self._live_fence("phases/deep-review/30-codex-collect.md",
                     'scripts/codex_translate.py"'),
    [("<printed in Phase 2c step 3>", codex_dir),
     ("<the Phase-0 range arguments>", "HEAD~1 HEAD")])
for shell in SHELLS:
    with self.subTest(fence="codex_translate", shell=shell):
        rc, out, err = run_in(shell, codex, repo, env)
        self.assertEqual(rc, 0, err)
        self.assertNotIn("__CODEX_UNTRANSLATABLE__", out)
```
`tccv.bash_fences` (`test_cross_call_vars.py` L43-66) returns the body **as written** (indent kept) — this is what reproduces the defect on 3.11-3.13 and what CI's 3.11 job will exercise.

**Analog B — pin a specific interpreter on PATH:** `test_hook_invocation_safe.py` `sh_only_path` L153-160 (temp folder with a symlink named after the tool). For the local two-sided reproduction, a folder with `python3 -> python3.13` prepended to PATH.

**Version-independent static clause (recommended addition):** extract each `python3 … -c '` program text from the three fences as written and `compile(text, "<-c>", "exec")` — `compile()` does not dedent on any version, so the indented form raises `IndentationError` on 3.14 too. Mutant: re-indent one fixed program and show the clause trips. Keeps the lock meaningful on the 3.14 job.

---

### `.github/workflows/offline-suite.yml` (3.11 + 3.14 matrix)

**Current single-version setup** (L15-29):
```yaml
jobs:
  offline:
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    steps:
      ...
      - name: Setup Python
        uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0  # v7.1.0
        with:
          python-version: '3.14'
```
Add `strategy: { fail-fast: false, matrix: { python: ['3.11', '3.14'] } }` and `python-version: ${{ matrix.python }}`. Keep every other step byte-identical (pytest line L56, guards L41/44/60/66, `pytest==9.0.3` L38, `runs-on: ubuntu-24.04` exactly once). `no_secrets_holds` only rejects `${{ … github.event/head_ref … }}`; a `matrix.` expansion passes. The skip guard step must hand the job's Python version to `check-skips` (e.g. an extra arg) only via a constant-shaped token the shape lock pins.

---

### `.github/scripts/test_workflow_shape.py` (new clauses)

**Analog:** itself. Check function returns `["<clause-id>: message", ...]` (`runner_holds` L273-284):
```python
def runner_holds(text):
    runs = re.findall(r"^\s*runs-on:\s*(.+?)\s*$", "\n".join(_lines(text)), re.M)
    problems = []
    if runs != ["ubuntu-24.04"]:
        problems.append(f"ubuntu-24-04: runs-on values are {runs!r}, expected ['ubuntu-24.04']")
```
Register in `CLAUSES` (L438-476) and add one `MUTANTS` row per clause (L496-605; row shape `(check, clause, label, "replace", old, new)`), e.g.:
```python
("runner_holds", "ubuntu-24-04", "ubuntu-latest",
 "replace", "runs-on: ubuntu-24.04\n", "runs-on: ubuntu-latest\n"),
```
Add a `test_<name>` in `TestWorkflowText` calling `self._run("<name>_holds")` (L673-698). Meta-locks that will fail if a clause lacks a mutant or a `*_holds` function is not in `CLAUSES`: `TestEveryClauseHasAMutant` (`clauses_without_mutant`, `mutants_on_unknown_clauses`, `checks_missing_from_clauses`). Imports must stay within `ALLOWED_IMPORTS = {"os","re","shutil","sys","tempfile","unittest"}` (L31). New clauses (RESEARCH Pitfall 4): matrix lists exactly the documented versions; `fail-fast: false`; one pytest line shared by every job; setup-python reads the matrix value.

---

### `.github/scripts/left_out_guard.py` + `test_left_out_guard.py` (per-version skip set, owner-authorized in D-13)

**Analog:** itself. Pinned tuple + approved reasons (L60-80):
```python
# Recorded from the runner's first complete run (ubuntu-24.04, Python 3.14.10),
# https://github.com/thejuran/vibe-check/actions/runs/43566043041 on commit
# 385cbab..., 2026-11-14. ... Pinned once: a later difference is a stop, never an edit to this list.
RECORDED_SKIPS = (
    ("plugins/vibe-check/scripts/test_lanearchive.py::TestSandboxTempRoot::test_real_sandbox_root_tmp_and_private_tmp_forms",
     "no sandbox temp root on this machine"),
    ("plugins/vibe-check/scripts/test_replay.py::TestReconstruction::test_transcript_recovery_covers_survivor_agents",
     "Phase-40 transcripts are local-only (gitignored); a linked worktree has none to recover from"),
)
```
Recording-run semantics (`cmd_check_skips` L279-304): `None` -> prints `OBSERVED-SKIP` lines and exits 1 ("THIS IS A RECORDING RUN, NOT A GREEN RUN"). Extend to a mapping keyed by Python minor version where the 3.14 entry is the existing tuple unchanged and the 3.11 entry starts `None` until recorded from the runner (same 2026-11-14 procedure, cite run URL + commit in the comment). Unknown version -> stop.

Test analog `TestPinnedSkipList` L313-390 — patches with `mock.patch.object(log_guard, "RECORDED_SKIPS", recorded)` (L287/339), asserts each pinned id exists via `ast` (L342-354), and break-mutants: back-to-None, one pair removed, one pair added, reason changed. Repeat per version key; add a mutant for "3.11 job checked against the 3.14 set".

---

### `plugins/vibe-check/hooks/hooks.json` + new wrapper script (D-14)

**Current command** (`hooks.json` L10-12):
```json
"command": "sh",
"args": ["-c", "[ -f \"$1\" ] || { printf '%s\\n' \"vibe-check: the git-safety hook script is missing ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code.\" >&2; exit 2; }; exec python3 -E -s -X utf8 \"$1\" hook", "vibe-check-gitguard", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"],
"timeout": 10
```
The inline text is the behavior spec to preserve (missing-script refusal with exit 2 + one recovery line; `exec python3 -E -s -X utf8 <script> hook`). A shell-script target (e.g. `"command": "${CLAUDE_PLUGIN_ROOT}/hooks/<name>.sh"` with args holding only `${CLAUDE_PLUGIN_ROOT}/…` paths) would move that text into a tracked file. Notes for the planner:
- No tracked runnable `.sh` exists in the plugin today (`scripts/fixtures/finalize_step1_2141.sh` is mode 100644 and never run). A script run directly needs git mode 100755 (`git update-index --chmod=+x`), or be invoked as `"command": "sh"` + `args: ["${CLAUDE_PLUGIN_ROOT}/hooks/<name>.sh", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"]` — verify which form the portal rule accepts ("each path in full from `${CLAUDE_PLUGIN_ROOT}`, no other variable…").
- If the wrapper script itself is missing, Claude Code cannot start the command -> non-blocking error (fails open). That is a new residual relative to Phase 69's refusal; it mirrors the existing `HookResidual` treatment of "python3 missing" (`test_hook_invocation_safe.py` L418-426) and must be named as a listed difference or designed out.
- Keep `hooks.json` `description` phrases (`FIX-03`, `999.20`, `main session`, `fix agent`) and the `BOUNDARY_SENTENCE` (`TestBoundaryDecision`, `test_gitguard.py` L1904-1930).

**Locks to move in step:**
- `test_gitguard.py` `HOOK_SHELL_PIECES` L1482-1491 + `_hooks_json_problems` L1494-1536 (pins `command == "sh"`, four args, `args[0] == "-c"`, `args[3] == "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"`, "plugin root spliced into the shell text"). Rewrite to: no `-c`; command/args are only `${CLAUDE_PLUGIN_ROOT}/…` paths; no `$` other than `${CLAUDE_PLUGIN_ROOT}`; no `$(`/backtick/`*`/`?`; the pieces check moves to the wrapper file text.
- `TestHooksJson` mutants L1851-1897 use the `_mutant(old, new, problem)` helper:
```python
def _mutant(self, old, new, problem):
    text = self._text()
    mutated = text.replace(old, new, 1)
    self.assertNotEqual(mutated, text)
    self.assertIn(problem, _hooks_json_problems(mutated))
```
  Add mutants: re-introduce `sh -c '<program>'`; add a second variable; add `$(…)`; add a wildcard.
- `test_helper_invocation_safe.py` `hook_argv` L317-324 replaces `${CLAUDE_PLUGIN_ROOT}` in **args only** — extend to `command` as well. `hook_python_call` L741-770 recognises exec-form interpreter or `sh -c`; add a third form (script file: read the wrapper text and scan it). `wrapper_hooks_json` L928-933 builds the `sh -c` fixture for flag mutants (L1039-1072) — update to the new shape.
- `test_hook_invocation_safe.py` behavior classes run the live hooks.json through `live_argv()` (L83-84) and must stay green unchanged in intent: `HookFlags` L196-202 (options exactly `-E -s -X utf8`), `HookMissing` L264-286 (empty/missing/stale/dir script -> `assert_recovery_line` L172-182, `argv[-1]` is the script path), `HookPathSafety` L377-415 (odd plugin-root names are data), `HookDifferential` vs 2.15.0 (`LISTED_DIFFERENCES` L64-69), `HookLocale` mutant L250-261. `copy_scripts` L145-150 copies only `scripts/*.py` — a wrapper under `hooks/` must also be copied in the odd-root fixtures.

---

### Cost / claims prose (`commands/deep-review.md`, `20-dispatch.md`, `03-estimate-gate.md`, `docs/architecture.md`)

- `03-estimate-gate.md` L32 ("Cost bracket … `~$lo-$hi` … verified 2026-09-08 …"), L34 caveat ("dollar and time figures are ranges"), example block L41 ("Rough cost: **~$2–$6**"), L44 anti-pattern "single precise dollar", L58 question template "rough cost ~${{lo}}–${{hi}}". Keep the dispatch counts, time band and the `ESTIMATE_GATE_PIN` sentence (`test_pause_batching.py` L363-367 pins "Non-interactive mode — the estimate gate cannot prompt for approval. … Nothing was dispatched." — must still occur exactly once).
- `commands/deep-review.md`: the Cost note is `## Cost note` at L190. `test_pause_batching.py` `SKIP_SHA256` L355-360 hashes `### Skip conditions` (L173) **up to the next H2** — i.e. L173-189. Edit only below L190; do not touch the Skip conditions section or the H2 line itself.
- `test_footprint.py` word pins (L196-212) read `PRE_PHASE_REV`, not the worktree — unaffected.

## Shared Patterns

### Lock + mutant (no decorative guards)
**Source:** `test_helper_invocation_safe.py` L2548-2609; `test_workflow_shape.py` L438-605 + `TestEveryClauseHasAMutant`; `test_gitguard.py` L1857-1861.
**Apply to:** every new lock (README parity, claims, label, outcome lines, fence indent, matrix, skip set, hook shape). Pattern: a pure `*_problems(text) -> list[str]` (or `*_holds -> list`) checker; the live file yields `[]`; each mutant asserts `mutated != text` first, then that the specific named problem appears.

### Real-fence execution, never retyped
**Source:** `test_codex_collect.py` `fenced_block_with` L80-99 + `render` L105-130; `test_cross_call_vars.py` `bash_fences` L43-66 + `substitute` L947.
**Apply to:** collect outcome fixtures, the D-13 two-sided reproduction.

### Untrusted-data rule in shell
**Source:** `30-codex-collect.md` L27 ("matched as data by the strict `case` … never passed to `eval`").
**Apply to:** any new failure-kind variable; outcome reason text comes from rc/slug only.

### Module header for test files
**Source:** `test_score.py` L16-34, `test_hook_invocation_safe.py` L35-47: stdlib imports, `sys.path.insert(0, dirname(abspath(__file__)))`, sibling imports with `# noqa: E402  (<why>)` comments, unittest classes, `if __name__ == "__main__": unittest.main()`.
**Apply to:** `test_readme_setup.py` and every split file.

### Historical records untouched
**Apply to:** all label/claims edits — scope by explicit file list; never repo-wide `sed`. Leave `docs/efficacy/RESULTS-v2.*.md`, `docs/design/**`, `test_config.py` `gpt-5` test data (L88/251/635).

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `70-CANDIDATE-CHECKS.md` | evidence record | — | No prior candidate record; use RESEARCH §Candidate checks table (performed-with-evidence vs pending; portal items never "passed") |
| node-ID `old -> new` mapping table | evidence record | — | No prior test split; use RESEARCH Pattern 3 |
| hook wrapper `.sh` (if chosen) | shell launcher | event-driven | No tracked executable shell script in the plugin; spec = current `hooks.json` inline text |

## Conventions

| Axis | Dominant | Share | Entropy | Status |
|---|---|---|---|---|
| file-name casing | snake | 92% | 0.259 | named contract |
| identifier casing | Pascal | 88% | 0.358 | named contract |
| export style | — | — | — | insufficient data (Python repo) |
| import style | — | — | — | insufficient data; Python axes: wildcard imports 0% (explicit 100%), relative imports 0% (absolute 100%) — named contracts |

New test files: `test_<snake>.py`, `TestPascal` classes, explicit absolute imports only.

**Contested hotspots (author's choice):** the prototype intentional split is the CJS<->SDK dual resolver (`bin/lib/**` CJS `module.exports`/`require`; `sdk/src/**` ESM `export`/`import`) — internally consistent per directory, contested only repo-wide. That split is not present in this repo; here, match the local directory style (`.github/scripts/` uses f-strings and an import allowlist; `plugins/vibe-check/scripts/` uses `%` formatting in most Phase 69 code).

## Metadata

**Analog search scope:** `plugins/vibe-check/{scripts,phases,hooks,agents,commands}`, `.github/{workflows,scripts}`, root `README.md`
**Files scanned:** ~30 (targeted reads; large test files read by grep-located ranges)
**Pattern extraction date:** 2026-11-30

# Phase 69: Safe helper invocation - Pattern Map

**Mapped:** 2026-11-30
**Files analyzed:** 9 groups (1 new test file, 1 new README, hooks.json, its static contract test, the instruction-file prose sweep, 06-config / 30-collect-score consumer arms, gitguard.py docstring, test_inline_python_isolated.py, about 16 needle test files)
**Analogs found:** 9 / 9 (the README note is a partial match: no plugin README exists yet, so the analog is the sentence-lock pattern, not a file)

All paths are relative to `plugins/vibe-check/` unless they start with `.planning/` or `README.md` (repo root). `.planning/` is gitignored and is never committed.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `scripts/test_helper_invocation_safe.py` (NEW) | test (tree-wide lock + repro + differential + mutants) | batch scan + subprocess request-response | `scripts/test_inline_python_isolated.py` (scan, counts, planted marker) + `scripts/test_scope_bind_prose.py` (d5acc19 materializer, bash/zsh runner) + `scripts/test_pasted_name_guard.py` (`run_bash`, `markers`, `printed`) + `scripts/test_gitguard.py` (`HOOK_CASES`, `_payload`, `_hooks_json_problems`) | exact (composite) |
| `scripts/test_hook_invocation_safe.py` (NEW, 69-03) | test (hook flags, missing-script block, path safety, differential vs d5acc19) | subprocess request-response (hook argv + stdin payload) | `scripts/test_gitguard.py` (`HOOK_CASES`, `_payload`, `_hooks_json_problems`) + `scripts/test_helper_invocation_safe.py` (materializer, `PlantedRepo`) by import | role-match |
| `scripts/test_helper_consumers.py` (NEW, 69-05) | test (D-06 consumer classifier, branching-fence table, no-branch walk, degrade-safety fixtures, sentence lock + mutants) | batch scan + subprocess request-response | `scripts/test_scope_bind_prose.py` (`SILENT_FENCE_SITES`, `silent_fence_problems`) + `scripts/test_closeout_fresh.py` / `scripts/test_decision_continuity.py` fixture builders by import | role-match |
| `hooks/hooks.json` | config (hook exec form) | event-driven (PreToolUse) | itself (current exec form, lines 9-12) | exact |
| `scripts/test_gitguard.py` (`_hooks_json_problems`, `TestHooksJson`) | test (static contract) | transform | itself, lines 1477-1506, 1805-1826 | exact |
| `scripts/gitguard.py` (docstring residuals only) | utility doc | n/a | itself, lines 128-139 | exact |
| `phases/**/*.md`, `agents/fix.md`, `agents/codex-adversarial.md` (`-E -s` on 91 sites) | instruction prose / Bash fences | request-response (fence -> helper -> exit code) | existing fence forms, e.g. `phases/review/30-collect-score.md:82` | exact |
| `phases/review/30-collect-score.md` (same-call `[ -f "$SCORE_PY" ]`) | instruction fence | request-response, fail-closed | itself lines 116-119 (separate-fence guard) + `phases/review/00-scope.md:130-133` (same-call guard shape) | exact |
| `phases/review/06-config.md` (`[ -f "$CONFIG_PY" ]` + visible notice; CONFIG-01 prose lines 60-62) | instruction fence | request-response, degrade | itself lines 43-49, 60-63 | exact |
| `phases/review/00-scope.md:131`, `00-scope-all.md:45`, `agents/fix.md:30,46` (`[ -n` -> `[ -f`) and the 5 prose GUARD sites | instruction fence / prose | request-response, fail-closed | `phases/review/00-scope.md:130-133` | exact |
| `README.md` under `plugins/vibe-check/` (NEW, D-10 note) | docs | n/a | sentence-lock pattern `gitguard.BOUNDARY_SENTENCE` + `test_gitguard.TestBoundaryDecision` (lines 1828-1880) | partial (pattern match, no file analog) |
| `scripts/test_inline_python_isolated.py` (docstring, scan self-test case, `test_a_shipped_script…`) | test | scan | itself | exact |
| Needle tests (about 16 files, list below) | test | static needle | themselves | exact (lockstep edit) |

## Pattern Assignments

### `scripts/test_helper_invocation_safe.py` (test, NEW)

Build this file from four existing test modules. Import their helpers; do not re-type them.

**Analog 1: `scripts/test_inline_python_isolated.py`** (the closest single match; the file is 253 lines)

Module header and imports (lines 16-32). Copy this shape, including the sibling `sys.path.insert` and the `PLANTED` marker module:
```python
import json, os, re, shutil, subprocess, sys, tempfile, textwrap, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_cross_call_vars import PLUGIN_ROOT, bash_fences, read_rel  # noqa: E402

BASH = "/bin/bash"
MARKER = "PLANTED_RAN"
PLANTED = ("import os\nopen(os.path.join(os.path.dirname(os.path.abspath("
           "__file__)), %r), 'w').close()\n" % MARKER)
```
For Phase 69, plant three marker modules (`sitecustomize.py`, `usercustomize.py`, `__main__.py`), each writing its own marker name, so a test can tell which startup path ran.

Command-word regex (lines 34-38). The new script-call regex should extend this command-word prefix. Keep the `(?<![\w.$-])` lookbehind and the `python(?:3(?:\.\d+)?)?` word. Replace the inline tail with a script-operand tail (`"$VC_ROOT/scripts/…py"`, `"$GUARD_PY"`, `"$CONFIG_PY"`, `"$SCORE_PY"`, any `scripts/…py`, or `"$1"` in hooks.json). Allow options with values (`-X utf8`, `-W ignore`), combined short options (`-Es`) and `\`-newline continuations:
```python
_PY = re.compile(
    r"(?<![\w.$-])(python(?:3(?:\.\d+)?)?)((?:[ \t]+-[A-Za-z]+)*?)"
    r"[ \t]+(-c\b|-m\b|-(?=[ \t]|$))", re.M)
```

Pinned per-file counts plus the file walker (lines 43-69). Copy `instruction_files()` verbatim (or import it from `test_inline_python_isolated`). It already includes `hooks/hooks.json` and skips `scripts/`. Pin a new `EXPECTED_COUNTS` dict. Regenerate the counts with the lock's own regex, as RESEARCH §Per-file counts says; do not copy them:
```python
EXPECTED_COUNTS = {
    "phases/deep-review/01d-coverage.md": 1,
    ...
}

def instruction_files():
    """Every shipped non-Python file under the plugin root, by relative path.
    `scripts/` holds the helpers and their tests, not instructions."""
    found = []
    for dirpath, dirnames, filenames in os.walk(PLUGIN_ROOT):
        rel_dir = os.path.relpath(dirpath, PLUGIN_ROOT).replace(os.sep, "/")
        if rel_dir == "scripts" or rel_dir.startswith("scripts/"):
            dirnames[:] = []
            continue
        ...
```

A missing-flag finder in the same shape as `missing_isolation` (lines 77-84). The new check fails when `-E` or `-s` is missing from the options (accept `-Es`/`-sE`), and fails for any relative script operand:
```python
def missing_isolation(texts):
    bad = []
    for rel, text in sorted(texts.items()):
        for opts, kind in inline_invocations(text):
            if "-I" not in opts.split():
                bad.append((rel, ("python3%s %s" % (opts, kind)).strip()))
    return bad
```

Three-test lock structure (lines 139-169). Copy all three: the counts test, the every-site test, and the scan self-test with a `cases` dict of text -> expected count:
```python
class TestEveryInlineInvocationIsIsolated(unittest.TestCase):
    def test_the_scan_sees_the_known_invocations(self):
        texts = all_texts()
        self.assertIn("commands/review.md", texts)
        self.assertIn("hooks/hooks.json", texts)
        counts = {rel: len(inline_invocations(t)) for rel, t in texts.items()
                  if inline_invocations(t)}
        self.assertEqual(counts, EXPECTED_COUNTS)
    ...
    def test_the_scan_catches_each_form(self):
        cases = {
            "python3 -c 'import json'": 1,
            ...
            'python3 "$VC_ROOT/scripts/score.py"': 0,
        }
        for text, want in cases.items():
            with self.subTest(text):
                self.assertEqual(len(missing_isolation({"f": text})), want)
```

Planted-directory fixture (lines 108-136). Extend it with a fake `HOME` whose user site (`site.getusersitepackages()`, computed by the same interpreter under that HOME) holds `usercustomize.py`. That catches the `-s` mutant. `PYTHONPATH=.` catches the `-E` mutant:
```python
class Planted(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        with open(os.path.join(self.tmp, "json.py"), "w") as fh:
            fh.write(PLANTED)

    def marker(self):
        return os.path.exists(os.path.join(self.tmp, MARKER))
    ...
    def reset(self):
        ...

def _sh_quote(word):
    return "'" + word.replace("'", "'\\''") + "'"
```

Mutant pattern: drop the flag and the marker must appear (lines 207-215):
```python
    def test_without_dash_capital_i_the_planted_module_runs(self):
        for rel in (FINALIZE_REL, FIX_LOOP_REL):
            for options, program in programs(rel):
                with self.subTest(rel=rel, program=program):
                    self.reset()
                    bare = [o for o in options if o != "-I"]
                    self.run_inline(bare, program, json.dumps(PARSE))
                    self.assertTrue(self.marker(), "the mutant was not caught")
```
For Phase 69 the mutants are: drop `-E` (PYTHONPATH marker appears), drop `-s` (user-site marker appears), and `-I` in place of `-E -s` (sibling-import ModuleNotFoundError in `codex_translate.py` / `worktree_snap.py`).

Behavioral run of a real shipped script (lines 237-249). This is the model for the Sibling and Planted cases. Run it with `python3 -E -s`:
```python
    def test_a_shipped_script_puts_its_own_folder_first_not_the_cwd(self):
        script = os.path.join(PLUGIN_ROOT, "scripts", "statepath.py")
        proc = subprocess.run(
            [BASH, "-c", "python3 %s" % _sh_quote(script)],
            input=json.dumps({"mode": "all", "repo": "r", "branch": "b",
                              "narrow": ""}),
            cwd=self.tmp, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
            capture_output=True, text=True, timeout=30)
        self.assertFalse(self.marker(), "planted json.py ran")
```

**Analog 2: `scripts/test_scope_bind_prose.py`** (the literal-d5acc19 old side and the bash/zsh runner)

Imports-as-modules convention (lines 39-49). Import sibling test modules under short aliases:
```python
SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import gitfixture  # noqa: E402  (shared temp-repo helper)
import test_cross_call_vars as tccv  # noqa: E402  (fence extraction)
import test_pasted_name_guard as tpng  # noqa: E402  (bash runner, markers)
```

Materializer (lines 51-64, 77-132). You can import `materialize_v215_scope`, `old_fence`, `clean_env` and `_temp_dir`, but `V215_FILES` is a module constant. Phase 69 needs a **different file list**, so write a local `V215_FILES` tuple plus a local materializer that uses the same `_git_show` and raw-bytes write. The list should hold the phase files that have sites, plus `scripts/statepath.py`, `score.py`, `guard.py`, `config.py`, `gitguard.py`, `gitsnap.py`, `codex_translate.py`, `worktree_snap.py`, `diff_ranges.py` and their sibling imports, and `hooks/hooks.json`:
```python
V215_COMMIT = "d5acc19"
V215_PREFIX = "plugins/vibe-check/"

def clean_env():
    env = gitfixture.helper_env()
    for key in list(env):
        if key.startswith("GIT_") and key not in ("GIT_CONFIG_GLOBAL",
                                                  "GIT_CONFIG_NOSYSTEM"):
            del env[key]
    return env

def materialize_v215_scope(case):
    root = _temp_dir(case, "v215-scope-")
    for rel in V215_FILES:
        data = _git_show(V215_COMMIT + ":" + V215_PREFIX + rel)
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
    return root

def old_fence(root, rel, needle):
    bodies = [b for _, b in tccv.bash_fences(old_text(root, rel))
              if needle in b]
    if len(bodies) != 1:
        raise AssertionError(...)
    return bodies[0]
```

Blob-identity proof (lines 164-179). Copy this verbatim as `test_materializer_is_literal_d5acc19`:
```python
    def test_materializer_is_literal_d5acc19(self):
        env = clean_env()
        for rel in V215_FILES:
            with self.subTest(rel=rel):
                old = subprocess.run(
                    ["git", "rev-parse", V215_COMMIT + ":" + V215_PREFIX + rel], ...)
                now = subprocess.run(
                    ["git", "hash-object", "--no-filters",
                     os.path.join(self.old_root, rel)], ...)
                self.assertEqual(now.stdout.strip(), old.stdout.strip())
```

Repro class shape (lines 150-162, docstring). Old side only; it passes before and after the repair. Name it `Repro999_43`:
```python
class Repro999_39(unittest.TestCase):
    """999.39 SA-01 on the literal 2.15.0 lookup fence. These run only old
    code, so they pass before and after the repair."""

    def setUp(self):
        self.old_root = materialize_v215_scope(self)
        self.fence = old_fence(self.old_root, "phases/review/00-scope.md",
                               OLD_LOOKUP_NEEDLE)
```
Keep the old-side needles as frozen `OLD_*` constants (lines 66-71). The live prose moves on; the old side never does.

Shell runner for both bash and zsh (lines 242, 273-286). Every behavioral fence test runs under both shells (Pitfall 5):
```python
ZSH = "/bin/zsh"

def run_shell(shell, script, cwd, extra_env=None):
    tmpdir = tempfile.mkdtemp(dir=os.path.dirname(os.path.dirname(cwd)))
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
           "VC_ROOT": tccv.PLUGIN_ROOT, "TMPDIR": tmpdir,
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    env.update(extra_env or {})
    argv = [shell, "-f", "-s"] if shell == ZSH else [shell, "-s"]
    proc = subprocess.run(argv, input=(script + "\n").encode(), cwd=cwd,
                          env=env, capture_output=True, timeout=CALL_TIMEOUT)
```
Note: `cwd` must sit two levels below a case-owned temp dir (see `planning_layout`, lines 135-147: `work = os.path.join(_temp_dir(...), "c")`, `make_repo(work)`), because the runner puts TMPDIR at `dirname(dirname(cwd))`.

"Prints nothing -> STOP" house pattern for the D-06 no-branch sites (lines 361-391). Reuse `silent_fence_problems` with a new `SILENT_FENCE_SITES`-style list, or extend it, for each no-branch site that gains a STOP sentence:
```python
SILENT_FENCE_SITES = [
    (SCOPE_REL, "PHASE_DIR="),
    (SCOPE_REL, "FINALIZE_MODE="),
    ("phases/review/06-config.md", "ARGS_READ=1"),
    ...
]

def silent_fence_problems(texts, sites=SILENT_FENCE_SITES):
    ...
        phrase = "neither a `%s` line nor" % literal
        if not any(phrase in s and "STOP" in s for s in _sentences(text)):
```

**Analog 3: `scripts/test_pasted_name_guard.py`** (bash runner and output helpers)

`run_bash` (lines 117-129) sets `VC_ROOT` and `GUARD_PY` to the live plugin. Override them per test with `extra_env`: `{"GUARD_PY": ""}`, `{"VC_ROOT": ""}`, `{"VC_ROOT": old_root}` for the old side, and add `PYTHONPATH="."` and `HOME=<fake>` for the planted cases:
```python
def run_bash(script, cwd, extra_env=None):
    tmpdir = tempfile.mkdtemp(dir=os.path.dirname(os.path.dirname(cwd)))
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
           "VC_ROOT": PLUGIN_ROOT, "TMPDIR": tmpdir,
           "GUARD_PY": os.path.join(PLUGIN_ROOT, "scripts", "guard.py"),
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    env.update(extra_env or {})
    proc = subprocess.run([BASH, "-s"], input=(script + "\n").encode(),
                          cwd=cwd, env=env, capture_output=True, timeout=60)
```
Use `printed(out, name)` (lines 132-135) for `NAME=` lines, `markers(root)` (lines 138-144) for marker discovery (it skips `.git`), and `without_line(body, needle)` (lines 40-47) to build mutants that delete the `[ -f ]` guard line:
```python
def without_line(body, needle):
    lines = body.split("\n")
    kept = [l for l in lines if needle not in l]
    if len(kept) != len(lines) - 1:
        raise AssertionError(...)
    return "\n".join(kept)
```

**Analog 4: `scripts/test_cross_call_vars.py`** (fence extraction)

`fence_holding(relpath, needle)` (lines 938-944) gets the one live fence holding a needle. `substitute(body, literals)` (lines 947-954) fills placeholders, and every token must be present. `PLUGIN_ROOT` (line 278), `read_rel` (line 672) and `bash_fences` (line 43):
```python
def fence_holding(relpath, needle):
    bodies = [b for _, b in bash_fences(read_rel(relpath)) if needle in b]
    if len(bodies) != 1:
        raise AssertionError(...)
    return bodies[0]

def substitute(body, literals):
    for token, literal in literals:
        if token not in body:
            raise AssertionError("token %r absent from the fence" % token)
        body = body.replace(token, literal)
    return body
```
Prose (non-fence) GUARD sites (90-finalize:293, 01d-coverage:28, 05-state:132, 50-fix-loop:263, agents/codex-adversarial:114) are not fenced. Extract the backticked command text with a regex over `read_rel(...)`, then run it as a script.

**Analog 5: `scripts/test_gitguard.py`** (hook cases and payloads)

Import with `import test_gitguard as tgg` and reuse `tgg.HOOK_CASES` (lines 1381-1394), `tgg._payload` (lines 1434-1446) and `tgg.HOOKS_JSON` (line 1375). Do NOT use `_run_hook` (lines 1449-1456): it spawns `sys.executable GITGUARD_PY hook`, which bypasses the flags. Instead, spawn the literal hooks.json argv (RESEARCH §Code Examples):
```python
HOOK_CASES = (  # (agent_type, command, expected rc)
    (None, "git stash pop", 0),
    ("vibe-check:fix", "git commit -F m", 0),
    ...
    ("vibe-check:compliance", "git stash pop", 2),
    ...
)

def _payload(agent, tool="Bash", command=None, cwd=None, tool_input=None):
    data = {"session_id": "s", "hook_event_name": "PreToolUse",
            "tool_name": tool, "cwd": cwd}
    ...
```
```python
hook = json.load(open(HOOKS_JSON))["hooks"]["PreToolUse"][0]["hooks"][0]
argv = [hook["command"]] + [a.replace("${CLAUDE_PLUGIN_ROOT}", root) for a in hook["args"]]
proc = subprocess.run(argv, input=payload.encode(), cwd=repo, env=env, capture_output=True, timeout=10)
```
HookDifferential: run that over `HOOK_CASES` against the materialized d5acc19 `hooks/hooks.json` + `scripts/gitguard.py` (old root) and against the live ones (new root). Compare rc, stdout and stderr byte for byte. Use a clean env with no `PYTHONPATH`. Note that `gitguard.py` imports siblings, so the materializer must copy the whole d5acc19 `scripts/` set that gitguard needs.

**Temp git repos: `scripts/gitfixture.py`** (lines 23-69). Use `make_repo(tmp)` (it creates `<tmp>/repo` on branch main), `write(repo, rel, data)` and `git(repo, *args)`. Correction to RESEARCH §Don't Hand-Roll: `gitfixture` has `helper_env()`, not `clean_env()`. `clean_env()` lives in `test_scope_bind_prose.py:77`.

---

### `hooks/hooks.json` (config, event-driven)

**Analog:** itself (lines 1-18). Today:
```json
        "hooks": [
          {
            "type": "command",
            "command": "python3",
            "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"],
            "timeout": 10
          }
        ]
```
Keep `description`, `matcher`, `type` and `timeout` byte-identical. The `description` holds `gitguard.BOUNDARY_SENTENCE` and is locked by `TestBoundaryDecision` (test_gitguard.py:1838-1880) and by `test_description_scopes_the_hook` (lines 1813-1819). Change only `command` and `args`, to the `sh` exec form in RESEARCH §Hook. The path stays a positional `$1`: never splice text into shell code (Security rule).

---

### `scripts/test_gitguard.py` `_hooks_json_problems` + `TestHooksJson` (test, static contract)

**Analog:** itself, lines 1477-1506 and 1805-1826. Change these two pins in lockstep:
```python
    if hook.get("command") != "python3":
        problems.append("command is not python3")
    if hook.get("args") != ["${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py",
                            "hook"]:
        problems.append("args are not the exec-form gitguard hook")
```
Pin the new form: `command == "sh"`, `args[0] == "-c"`, a script containing `[ -f "$1" ]`, `exit 2`, `exec python3 -E -s "$1" hook`, `vibe-check@thejuran` and `separate terminal`, `args[1] == "vibe-check-gitguard"`, and `args[2] == "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"`. Keep the matcher mutant (lines 1821-1825) and add a mutant per new pin, in the same shape:
```python
    def test_static_mutant_matcher_without_agent(self):
        text = self._text()
        mutated = text.replace("Agent|", "", 1)
        self.assertNotEqual(mutated, text)
        self.assertIn("matcher misses Agent", _hooks_json_problems(mutated))
```
Gitguard trusted-script recognition is unaffected. `_references_trusted_script` (gitguard.py:606-628) matches script basenames on any token after stripping quotes, so `python3 -E -s x/fixstage.py` is still denied with `REASON_TRUSTED_SCRIPT` for review agents. Optionally add one `-E -s` row to `TRUSTED_BYPASS_DENY` (test_gitguard.py:125-142) to pin this.

---

### `scripts/gitguard.py` (docstring only)

**Analog:** the residuals list in the module docstring (lines 128-139):
```
Residuals (what this deterministic rule cannot see, and the belt for each):
  - a binary already on PATH under an allowlisted name that a non-agent process
    replaced
  - another plugin's hook overriding this deny
  - python3 missing, so the hook cannot run (the hook fails open)
  - WebFetch and MCP tools (a scope boundary, not a gap):
WebFetch and MCP are outside ... (BOUNDARY_SENTENCE, locked; do not touch)
```
Add "script missing: the hook wrapper blocks with reinstall instructions (fails closed, D-07)". Reword the python3-missing residual to mention `sh` exit 127, which is still non-blocking. Do not edit the `BOUNDARY_SENTENCE` line, because `TestBoundaryDecision` checks the docstring for it.

---

### Instruction-file sweep: `-E -s` on every script call (Tier A, 79 `$VC_ROOT` sites)

**Analog:** the existing fence form. For example, `phases/review/30-collect-score.md:80-88`:
```bash
set -o pipefail
if RANGES_JSON=$(<range source> | python3 "$VC_ROOT/scripts/diff_ranges.py"); then
  printf '%s\n' "$RANGES_JSON"
else
  echo "Review halted — the changed lines could not be read from the diff; nothing was scored." >&2
  exit 1
fi
```
This is a mechanical change: `python3 "$VC_ROOT/scripts/` becomes `python3 -E -s "$VC_ROOT/scripts/`. Do not touch control flow. `$VC_ROOT` itself is bound by `phases/shared/01-bootstrap.md:20-25` (the TRUST-01 resolver, unchanged):
```bash
VC_ROOT="${VIBE_CHECK_PLUGIN_ROOT_SUBST:-}"
[ -z "$VC_ROOT" ] && VC_ROOT="${VIBE_CHECK_PLUGIN_ROOT:-}"
GUARD_PY="";  [ -n "$VC_ROOT" ] && [ -f "$VC_ROOT/scripts/guard.py" ]  && GUARD_PY="$VC_ROOT/scripts/guard.py"
CONFIG_PY=""; [ -n "$VC_ROOT" ] && [ -f "$VC_ROOT/scripts/config.py" ] && CONFIG_PY="$VC_ROOT/scripts/config.py"
SCORE_PY="";  [ -n "$VC_ROOT" ] && [ -f "$VC_ROOT/scripts/score.py" ]  && SCORE_PY="$VC_ROOT/scripts/score.py"
```
`agents/fix.md:22-23` has its own resolver twin, which is also unchanged.

No-branch sites (D-06, Pitfall 4). Example: `phases/review/05-state.md:164-167`. The `scope_trust.py range-line --form stop` fence has no rc branch, and the prose says "print the literal it printed after `STOP_LINE=` … and stop". A missing script prints no `STOP_LINE=`. Add the house sentence after the fence: "If the fence prints neither a `STOP_LINE=` line nor …, STOP". Lock it with `silent_fence_problems`. Apply the same treatment at `worktree_snap.py take` (00-scope:47,73,95; 00-scope-all:104), `worktree_snap.py collect` (30-collect-score:95,100,106), `40-render.md:73`, `45-persist.md:81` and the `gitguard notices` arms (30-collect-score:16-17).

---

### `phases/review/30-collect-score.md` (`$SCORE_PY`, fail-closed)

**Analog A (today's separate-fence guard), lines 116-119:**
```bash
# (4) FAIL CLOSED — none resolved.
[ -n "$SCORE_PY" ] || { echo "score.py not found under the trusted plugin root (\$VC_ROOT='$VC_ROOT') — scoring cannot run, review HALTED." >&2; exit 1; }
```
**The invocation it does NOT protect today, lines 133-137 (R2):**
```bash
# $SCORE_PY is the dev-safe-resolved path, always ending in scripts/score.py (step 3).
SCORED=$(printf '%s' "$FINDINGS_ENVELOPE_JSON" | python3 "$SCORE_PY")   # python3 … scripts/score.py
SCORE_EXIT=$?
```
**Analog B (the same-call guard shape to copy):** `phases/review/00-scope.md:130-133`:
```bash
[ -n "$GUARD_PY" ] && python3 "$GUARD_PY" --root "$PWD/.planning" --path "$PWD/$PHASE_DIR" \
  || { echo "Phase resolution escaped .planning/ — refusing."; exit 1; }
```
Put `[ -f "$SCORE_PY" ] || { echo "…review HALTED." >&2; exit 1; }` in the same fence, directly before the `SCORED=` line, using `-f` rather than `-n`. Step 5's first bullet (line 141) should keep referencing it.

---

### `phases/review/06-config.md` (`$CONFIG_PY`, degrade)

**Analog:** itself, lines 43-49:
```bash
if [ -n "$CONFIG_PY" ]; then
  CONFIG_JSON=$(REPO_ROOT="$CONFIG_REPO_ROOT" MIN_CONFIDENCE_FLAG="$MIN_CONFIDENCE_FLAG_VAL" CODEX_FLAG="$CODEX_FLAG_VAL" python3 "$CONFIG_PY")
  CONFIG_EXIT=$?
else
  CONFIG_JSON=""
  CONFIG_EXIT=0
fi
```
Change `-n` to `-f`, add `-E -s`, and add one stderr notice line in the `else` arm. Also update the prose bullet at line 62 ("`$CONFIG_PY` is EMPTY … NO warning is emitted. This is zero-config silence (CONFIG-01)"). It must now say a notice line is printed: this is the intended D-05 difference, named in the replay. Keep the `ARGS_READ=1` line and its STOP sentence (line 52), which `SILENT_FENCE_SITES` already locks. `test_cross_call_vars.py:786` splits on the literal `"\nif [ -n \"$CONFIG_PY\" ]"` and must change in lockstep.

---

### GUARD sites (`$GUARD_PY`, fail-closed)

**Fence analogs (4):** `phases/review/00-scope.md:130-133` (above), `phases/review/00-scope-all.md:45`:
```bash
      elif [ -n "$GUARD_PY" ] && python3 "$GUARD_PY" --root "$ROOT" --path "$LITERAL_PREFIX"; then
        CONTAINED=1
      else
        CONTAINED=0                            # escaped repo, OR $GUARD_PY unresolved (fail closed)
```
and `agents/fix.md:30` and `:46`:
```bash
if [ -n "$GUARD_PY" ] && python3 "$GUARD_PY" --root "$GREPO" --path "<path-1>" --path "<path-2>"; then
  : # every known path is contained — step 1 (Read) may now proceed for this finding
else
  echo "step 0 refused — recording errored; no file was read or edited for this finding" >&2
fi
```
At each, change `[ -n "$GUARD_PY" ]` to `[ -f "$GUARD_PY" ]` and add `-E -s`. The existing else/`||` arm already prints the one refusal line.

**Prose analogs (5):** for example `phases/shared/90-finalize.md:293`, which reads "`python3 "$GUARD_PY" --root "$(git rev-parse --show-toplevel)" --path "<file>"` exits 0 (… an unresolved/empty `$GUARD_PY` refuses)". The prose already claims refusal, but the command text does not enforce it (R3: `__main__.py` runs and exits 0). Replace the command with the inline `{ [ -f "$GUARD_PY" ] || { echo … >&2; false; }; } && python3 -E -s "$GUARD_PY" …` form from RESEARCH §Same-Call Guard.

---

### `README.md` under `plugins/vibe-check/` (docs, NEW) + its lock

**Analog (lock pattern):** `gitguard.BOUNDARY_SENTENCE` (gitguard.py:150-154) together with `test_gitguard.TestBoundaryDecision` (test_gitguard.py:1828-1880):
```python
def boundary_sentence_holds(text):
    return isinstance(text, str) and gitguard.BOUNDARY_SENTENCE in text

class TestBoundaryDecision(unittest.TestCase):
    def _sites(self):
        ...
        return {"docstring": gitguard.__doc__, "hooks.json": desc,
                "README.md": readme}

    def test_every_site_carries_the_sentence(self): ...
    def test_mutant_dropping_the_sentence_trips(self): ...
    def test_mutant_rewording_the_sentence_trips(self): ...
```
Define a module constant for the D-10 sentence in `test_helper_invocation_safe.py`, and check it with a `_sites()` dict covering every README copy, with drop and reword mutants. The root `README.md` already holds the boundary sentence (README_MD at test_gitguard.py:1828-1829). Its "⚠️ Limitations" section (line 373) is the natural spot if the note is also duplicated at the root.

---

### `scripts/test_inline_python_isolated.py` (lockstep edits)

- Docstring lines 9-10: `python3 "$VC_ROOT/scripts/x.py"` becomes the `-E -s` form.
- Line 161: the scan self-test case `'python3 "$VC_ROOT/scripts/score.py"': 0`. Add `'python3 -E -s "$VC_ROOT/scripts/score.py"': 0`. Checked: the `_PY` tail `-(?=[ \t]|$)` does not match `-s`, so this case stays 0.
- Line 242: `"python3 %s" % _sh_quote(script)` becomes `"python3 -E -s %s"`.
- `EXPECTED_COUNTS` (lines 44-51) is unaffected by the `sh` wrapper (`exec python3 -E -s "$1" hook` is not inline). Verify this by running the test.

---

### Needle tests that pin today's exact command text (lockstep, same commit as the prose)

Files that contain `python3 "$VC_ROOT|$GUARD_PY|$CONFIG_PY|$SCORE_PY` needles (found by grep, with occurrence counts): test_carry_writers (3: lines 271, 274, 284), test_cross_call_vars (3, plus the `[ -n "$CONFIG_PY" ]` split at line 786), test_diff_ranges (1), test_finalize_archive_prose (5), test_finalize_card (3), test_finalize_inputs (3), test_fix_loop_card (3), test_fixcommit (1), test_git_safety_prose (1: line 303), test_inline_python_isolated (3), test_lane_gating (1), test_pasted_name_guard (1), test_resolver (3: lines 388-389 `FIXSTAGE_INV`/`FIXCHECK_INV`, line 574 counts `'python3 "$GUARD_PY" --root "$GREPO"'` == 2), test_scope_bind_prose (1), test_scope_trust_prose (1), test_statepath (1: line 455). `test_gitguard.py:41` `FIXSTAGE_BYPASS` is a **hook-input corpus string**, not a prose needle. Leave it as is, or add a `-E -s` twin row.

Frozen-old intent check: `test_scope_bind_prose.py` `OLD_*` constants (lines 66-71) describe d5acc19 and must NOT change. Before editing each needle, check whether it pins live prose or old text.

## Shared Patterns

### Reproduce-first on literal d5acc19
**Source:** `scripts/test_scope_bind_prose.py:51-132, 150-179`
**Apply to:** Repro999_43, HookDifferential and the normal-call Differential cases in the new test.
Materialize with `git show d5acc19:plugins/vibe-check/<rel>` as raw bytes, prove blob identity, extract old fences by frozen needle, and never re-type old code.

### Planted-marker behavioral check + flag-removal mutant
**Source:** `scripts/test_inline_python_isolated.py:108-136, 207-215`
**Apply to:** every HELP-01 behavioral case (helpers and hook).

### Fence execution under bash and zsh
**Source:** `scripts/test_scope_bind_prose.py:273-286` (`run_shell`), `scripts/test_pasted_name_guard.py:117-129` (`run_bash`)
**Apply to:** every Tier A, Tier B and D-06 consumer case. No Linux skips: CI installs zsh.

### Fail-closed same-call guard
**Source:** `phases/review/00-scope.md:130-133`
**Apply to:** all 12 bound-variable sites. Use `[ -f ]`, not `[ -n ]`, and keep each consumer's existing arm.

### "Prints nothing -> STOP" sentence + lock
**Source:** `phases/review/06-config.md:52`, `phases/review/00-scope.md:127`; lock `test_scope_bind_prose.silent_fence_problems` (lines 361-391)
**Apply to:** the 11 no-branch consumer sites (D-06).

### Exact-sentence lock with drop/reword mutants
**Source:** `scripts/test_gitguard.py:1828-1880`
**Apply to:** the D-10 README note and the D-07/D-08 hook message keywords.

### Temp dirs and cleanup
**Source:** `test_scope_bind_prose._temp_dir` (lines 99-102), `Planted.setUp` (`addCleanup(shutil.rmtree, …)`)
**Apply to:** all new fixtures (resources released on every path).

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `plugins/vibe-check/README.md` (file itself) | docs | n/a | No plugin-level README exists yet. Phase 70 expands it. Only the lock pattern has an analog (above). |
| `sh -c` exec-form hook wrapper | config | event-driven | No existing wrapper. Use the RESEARCH §Hook prototype verbatim, path as `$1`. |

## Conventions

Convention derivation was skipped (`no-app-files`; scope `plugins/vibe-check/scripts` is Python-only and the derive module counts JS/TS app files). Observed local conventions, consistent across the analogs:

| Axis | Dominant (observed) | Status |
|---|---|---|
| File-name casing | `snake_case.py`; tests are `test_<subject>.py`; support module `gitfixture.py` is deliberately not `test_*` | named contract |
| Identifier casing | `snake_case` functions, `UPPER_SNAKE` module constants (`V215_COMMIT`, `EXPECTED_COUNTS`), `CamelCase` test classes (`Repro999_39`, `TestHooksJson`) | named contract |
| Export style | plain module-level defs; sibling tests import each other (`import test_cross_call_vars as tccv`) | named contract |
| Import style | stdlib first, then `sys.path.insert(0, dirname(abspath(__file__)))`, then sibling imports with `# noqa: E402  (<why>)` | named contract |

Contested hotspots (author's choice): the CJS<->SDK dual-resolver split (`bin/lib/**` CJS vs `sdk/src/**` ESM) does not exist in this repo. In this repo the per-directory split is `scripts/` (Python, stdlib-only, gated by `.github/scripts/stdlib_only.py`) vs `phases/`/`agents/` (Markdown with Bash fences). Match each directory's local style.

## Metadata

**Analog search scope:** `plugins/vibe-check/scripts/test_*.py`, `scripts/gitfixture.py`, `scripts/gitguard.py`, `hooks/hooks.json`, `phases/review/{00-scope,00-scope-all,05-state,06-config,30-collect-score}.md`, `phases/shared/{01-bootstrap,90-finalize}.md`, `agents/{fix,codex-adversarial}.md`, root `README.md`
**Files scanned:** about 20 read or excerpted, plus grep across all `scripts/test_*.py`
**Pattern extraction date:** 2026-11-30

# Phase 68: Unambiguous phase and scope binding - Pattern Map

**Mapped:** 2026-11-29
**Files analyzed:** 20 (4 new, 16 modified)
**Analogs found:** 19 / 20 (the quoted-heredoc hand-off has no in-repo analog)

All paths are relative to the repo root; plugin files live under `plugins/vibe-check/`.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `scripts/scope_bind.py` (NEW: `phase`, `range`, `pr`, `target-check`, `target-stamp`) | utility (CLI helper) | request-response / transform; one atomic file write (`target-stamp`) | `scripts/scope_trust.py` (CLI shape, refusal lines, atomic write) + `scripts/statepath.py` (fixed REASONS, no-filesystem rule) | exact |
| `scripts/review_archive.py` (MOD: `supersede` subcommand) | utility | file-I/O (no-clobber move) | its own `state` subcommand (lines 261-263, 299-310) + `archive()` (145-168) | exact (self) |
| `scripts/fixtures/future-schema.json` (MOD: root_optional `target`, `_rollback.phase68_added`) | config (schema) | n/a | its own `fix999_28_added` / `phase56_added` entries (lines 5, 37-41) | exact (self) |
| `scripts/test_scope_bind.py` (NEW) | test (unit + AST locks + mutants) | n/a | `scripts/test_scope_trust.py` (`HelperLocks`, `Mutants`, `mutated_helper`, `import_problems`, `write_site_problems`) | exact |
| `scripts/test_scope_bind_prose.py` (NEW) | test (fence journeys, d5acc19 repro, differentials) | n/a | `test_scope_trust.py::materialize_v215_review` + `test_pasted_name_guard.py` (`GuardCase`, `run_bash`, `printed`, `markers`, `paste`) + `test_cross_call_vars.py` (`fence_holding`, `substitute`, `printed_literal`, `ShellRun`) | exact |
| `scripts/test_review_archive.py` (MOD: supersede rows) | test | n/a | its own `TestArchive.test_state_archive_two_same_day_both_preserved` (101-111), `TestCLI.test_state_archive_two_same_day_cli` (707-718), `TestMigrate` row writing `.archived-` (496) | exact (self) |
| `scripts/test_state_shape.py`, `scripts/test_carry_state.py` (MOD: `target` accepted; `record-decisions` keeps it) | test | n/a | existing schema rows in those files (not re-read here; follow their `phase56_added` / `fix999_28_added` rows) | role-match |
| `phases/review/00-scope.md` (MOD: mode 2/3/4 fences call `scope_bind.py`; `<range>`/`<ref>` quoted) | prose fence (Phase 0) | request-response | its own mode-4 fence (84-97) and the PR head guard (53-56) | exact (self) |
| `phases/review/00-scope-all.md` (MOD: print `NARROW=`) | prose fence | request-response | `00-scope.md:94` `printf 'PHASE_DIR=%s\n'` print pattern; its own step-b guard (16-28) | exact |
| `phases/review/05-state.md` (MOD: target-check fence; WR-01 wording line 16) | prose fence (Phase 0.5) | request-response | its own migrate fence (34-43) and `scope_trust.py check` fence (61-74) | exact (self) |
| `phases/review/05-state-all.md` (MOD: `"<narrow>"` literal; target-check) | prose fence | request-response | its own statepath fence (13-30); `05-state.md:34` substitution sentence | exact (self) |
| `phases/review/45-persist.md` (MOD: target-stamp fence; root-key sentences 52, 63, 65) | prose fence (Phase 4.5) | file-I/O | its own `scope_trust.py record` fence + paragraph (69-75) | exact (self) |
| `phases/shared/90-finalize.md` (MOD: "reached only after target-check match/adopt") | prose | n/a | its own line 11 (`$STATE_FILE` binding sentence) | exact (self) |
| `phases/review/10-triage.md:28`, `phases/review/30-collect-score.md:73,74,100,105`, `phases/review/40-render.md:83` (MOD: quoted printed literal) | prose fence | request-response | `30-collect-score.md:97-100` and `40-render.md:83` (already `"<range>"` + "the same literal" sentence) | exact |
| `phases/deep-review/2c-codex-kickoff.md:20` (MOD, only if OQ-2 is taken) | prose | request-response | `00-scope.md:53-56` PR head guard | role-match |
| `.github/scripts/test_stdlib_only.py` (MOD: 36 -> 37, lines 81 and 97, + assertIn) | test (gate pin) | n/a | its own lines 79-97 (Phase 67 added `scope_trust.py` the same way) | exact (self) |
| `scripts/test_pasted_name_guard.py`, `scripts/test_cross_call_vars.py`, `scripts/test_scope_args.py` (MOD: needle updates only) | test | n/a | themselves (Pitfall 10) | exact (self) |
| `README.md` (MOD: line 43 parenthetical + "Changes after 2.15.0" bullet) | docs | n/a | existing "Changes after 2.15.0" bullets | role-match |
| Quoted-heredoc hand-off (`<<'VC_TYPED_RANGE_…'`) inside the new range/PR/normalizer fences | prose fence | request-response | none: no `<<'` heredoc exists anywhere under `phases/` or `commands/` | **no analog** |

## Pattern Assignments

### `scripts/scope_bind.py` (utility, request-response + one atomic write)

**Analog A:** `plugins/vibe-check/scripts/scope_trust.py`. Copy its docstring layout, CLI parser and `run()` dispatch, refusal-line style, and atomic write.

**Docstring contract style** (lines 1-30): one block per subcommand, each listing its exit codes and the exact stdout/stderr lines:
```
check --root R --state S
    The state refusals run first ...: stdout empty,
    ONE reason line on stderr, exit 2:
        state file missing or unreadable          refused: last pass head_sha is not a commit sha
    Trusted, exit 0:
        LAST_REVIEWED_SHA=<sha>
        SCOPE_BASIS=trusted
    Unconfirmed, exit 3 (never a LAST_REVIEWED_SHA= line):
```
End the docstring with the exact import set (line 94: `I/O: stdlib imports exactly {hashlib, json, os, subprocess, sys, tempfile} plus the sibling carry_state`). `test_scope_bind.py` locks that set.

**Imports + sibling import** (lines 97-106):
```python
import hashlib
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import carry_state  # noqa: E402  (state parse, CR-01 sha rule, refusal lines)
```
`scope_bind.py` probably needs only `{json, os, re, sys, tempfile}` plus `review_archive` (for `archive()`) and, optionally, `carry_state` (for `load_json_text`). Do not import `subprocess`: the phase lookup never runs git. `phase` must contain no `open(`; this is AST-locked (Pitfall 2).

**Constants + fixed reason lines** (lines 108-133):
```python
EXIT_OK, EXIT_REFUSED, EXIT_UNCONFIRMED = 0, 2, 3
MODES = ("default", "gsd", "range", "pr", "all")
REASON_ARGS = "refused: scope_trust arguments\n"
REASON_CHANGED = "refused: saved starting point changed or is not available\n"
```
Note the exit-code split. Helper refusals here use exit 2 (`EXIT_REFUSED`). The prose halts use exit 1 (`echo "Review halted — …; nothing was scored." >&2; exit 1`). Pick one convention for `scope_bind.py` and write it down. The RESEARCH output contract says exit 1 with the "Review halted — …" text printed by the helper itself. If the helper uses exit 2, the fence must map it. Whichever is chosen, reasons are fixed strings that never echo untrusted values (statepath rule, below).

**Option table + strict parser** (lines 135-143, 597-614): copy this instead of argparse. It rejects unknown, repeated or valueless options, and the result is easy to lock:
```python
_OPTIONS = {
    "check": ("--root", "--state"),
    "record": ("--root", "--state", "--mode", "--expect"),
    ...
}

def _parse(argv):
    """(subcommand, {option: value}) or None."""
    if not argv or argv[0] not in _OPTIONS:
        return None
    cmd = argv[0]
    known = _OPTIONS[cmd]
    opts = {}
    rest = argv[1:]
    while rest:
        if rest[0] in known and rest[0] not in opts and len(rest) >= 2:
            opts[rest[0]] = rest[1]
            rest = rest[2:]
        else:
            return None
```
`range` and `pr` read typed text from **stdin** (the quoted heredoc), not from argv. Give them an empty option tuple and read `sys.stdin` inside the subcommand.

**`run()` returns (code, out, err) and writes once** (lines 617-655):
```python
def run(argv):
    """CLI body: writes stdout/stderr itself, returns the exit code."""
    parsed = _parse(argv)
    if parsed is None:
        sys.stderr.write(REASON_ARGS)
        return EXIT_REFUSED
    cmd, opts = parsed
    ...
    if out:
        sys.stdout.write(out)
    if err:
        sys.stderr.write(err)
    return code

if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
```
Each subcommand function returns `(code, stdout_text, stderr_text)`, as `check()` (262) and `range_line()` (528) do. This makes the unit tests in-process and the mutants subprocess-based.

**Reading untrusted state JSON (for `target-check`)** (lines 146-174, `read_state`): the single place the file is read. It handles missing file, non-UTF-8 and non-JSON separately, and uses `carry_state.load_json_text`:
```python
    try:
        if not os.path.isfile(state_path):
            return None, carry_state.REASON_HEAD_SHA
        with open(state_path, "rb") as fh:
            data = fh.read()
    except (OSError, TypeError, ValueError):
        return None, carry_state.REASON_HEAD_SHA
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None, carry_state.REASON_STATE_JSON
    try:
        state = carry_state.load_json_text(text)
    except (ValueError, RecursionError):
        return None, carry_state.REASON_STATE_JSON
```
For `target-check`, a missing file means `TARGET=new` (not a refusal). Unreadable or invalid JSON should be refused, with the review halted, rather than set aside.

**Atomic single write site (for `target-stamp`)** (lines 234-259, `write_record`): copy this shape. Use temp file + fsync + `os.replace`, release the temp file in `finally`, and return a bool, never raise:
```python
    tmp = None
    try:
        os.makedirs(store, mode=0o700, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=store, prefix=".tmp-")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"v": RECORD_VERSION, "head_sha": sha}))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        tmp = None
        return True
    except (OSError, ValueError):
        return False
    finally:
        if tmp is not None:
            try:
                os.remove(tmp)
            except OSError:
                pass
```
For `target-stamp`, create the temp file in `os.path.dirname(state_path)` so `os.replace` stays on one filesystem. Name the write function once (for example `write_target`) and AST-lock "no write outside it" (see test pattern below). Preserve every other root key: `json.loads(json.dumps(state))` copy, then set `new["target"]`, as `carry_state.record_decisions` does at line 1299.

**Range-end handling to align with / supersede** (lines 501-520): `scope_trust._range_ends` today accepts an empty end as HEAD and prefers `...` if it appears anywhere. D-10 refuses one-sided ranges. The new allowlist (RESEARCH Pattern 2) is stricter, so `range-line` keeps working on any text `scope_bind.py range` accepted. Its refusal of a leading `-` (line 505) and `--end-of-options` (507) are the option-injection precedents to cite:
```python
    end = end or "HEAD"
    if end.startswith("-"):
        return None
    out = _git(root, ["rev-parse", "--verify", "--quiet", "--end-of-options",
                      end + "^{commit}"])
```

**Analog B:** `plugins/vibe-check/scripts/statepath.py`. Copy its fixed-REASONS tuple and its unsafe-component rule for the stored-owner validation.

**Fixed REASONS tuple, never echoing the value** (lines 105-117):
```python
REASON_OK = "resolved"
REASON_UNKNOWN_MODE = "unknown mode"
REASON_MISSING_COMPONENT = "a required path component is missing"
...
REASONS = (
    REASON_OK,
    REASON_UNKNOWN_MODE,
    ...
)
```
The docstring states the rule at lines 62-65: "Reasons are drawn from the module-level REASONS tuple and NEVER echo the offending value." Apply this to `scope_bind.py` phase, range and target refusals. The candidate path list (D-01/D-02) is the one exception, and it must mask unprintable names (RESEARCH Pattern 1).

**Control-character / unsafe check** (lines 127-152, `_safe_component`): reuse this logic for validating a stored `default` target value (no char < 0x20 or 127, plus no `$`, backtick, `"`, `\`):
```python
    return not any(ord(ch) < 32 or ord(ch) == 127 for ch in value)
```

**"No filesystem access" docstring claim + test** (lines 44-46, 216): "`os` is still forbidden and a test asserts it". `scope_bind.py phase` needs the same kind of statement: it lists directories but opens no file.

**Analog C (phase-id charset):** `review_archive.py:53-65` `PHASE_CHARS` / `safe_phase` matches the `^[A-Za-z0-9._-]+$` sandbox. Reuse it or mirror it for gsd target validation.

---

### `scripts/review_archive.py` (MOD: `supersede`)

**Analog:** the same file's `state` subcommand.

**Subparser** (lines 261-263): add a sibling with the same arguments:
```python
    p_s = sub.add_parser("state")
    p_s.add_argument("--state-file", required=True)
    p_s.add_argument("--date", type=_date_arg, default=None)
```

**Dispatch + no-clobber move + error line** (lines 299-310): copy this and change only the suffix word:
```python
    else:
        src = args.state_file
        dir_ = os.path.dirname(src) or "."
        base, suffix = "%s.archived-%s" % (os.path.basename(src), date), ""
    try:
        target = archive(src, dir_, base, suffix)
    except OSError as exc:
        sys.stderr.write("review_archive: could not archive %s: %s; %s was left "
                         "in place\n" % (src, exc, src))
        return 1
    sys.stdout.write(target + "\n")
    return 0
```
For supersede: `base = "%s.superseded-%s" % (os.path.basename(src), date)`. Add a module constant next to `MIGRATED_SUFFIX` (line 58), for example `SUPERSEDED_INFIX = ".superseded-"`, and update the CLI list in the module docstring (lines 37-45).

**The trap to avoid** (lines 180-189): `_closed_under_current` matches the prefix `<basename>.archived-`. `.superseded-` must not start with `.archived-`, and a test must prove that a superseded file leaves `_closed_under_current` False:
```python
    prefix = os.path.basename(current) + ".archived-"
    ...
    return any(n.startswith(prefix) for n in names)
```
If `scope_bind.py target-check` performs the set-aside itself (RESEARCH Pattern 3), it imports `review_archive` and calls `archive(src, dir_, base, "")`. It must not re-implement the move.

---

### `scripts/fixtures/future-schema.json` (MOD)

**Analog:** the same file.
- Line 5: `"root_optional": ["decisions", "fix_verdicts"],` -> append `"target"`.
- Lines 38-41: add a sibling entry in the same one-line form:
```json
    "fix999_28_added": {"pass": ["reviewed_tree"]},
```
-> `"phase68_added": {"root": ["target"]},`
- Line 37 `procedure`: append one sentence in the style of its last sentence ("For a state written by 2.14.1 or later, also remove the pass key listed in `fix999_28_added` from every pass (a dropped reviewed tree only means …)").
- Line 2 `_purpose`: append one "v2.16 Phase 68 (D-04) added the optional root key `target` …" clause, in the style of the "v2.16 Phase 66 (D-12)" clause that ends it.
- Do not touch `archive-compat-schema.json` (descriptive only; must never be tightened).

---

### `scripts/test_scope_bind.py` (NEW: unit + AST locks + mutants)

**Analog:** `plugins/vibe-check/scripts/test_scope_trust.py`.

**Header imports** (lines 32-56):
```python
import ast
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import carry_state  # noqa: E402  (names the expected refusal constants only)
import gitfixture  # noqa: E402  (shared temp-repo helper)
import scope_trust  # noqa: E402  (in-process record_path / read_record rows)
```

**Env + temp dir helpers** (lines 81-108): `clean_env()` strips inherited `GIT_*`; `_temp_dir(case, prefix)` uses `mkdtemp` + `addCleanup(shutil.rmtree, …)` + `realpath`.

**Mutant builder** (lines 526-540): an anchor that must appear exactly once, copied into a temp `scripts/` together with its sibling imports:
```python
def mutated_helper(case, old, new):
    with open(SCOPE_TRUST_PY, encoding="utf-8") as fh:
        source = fh.read()
    case.assertEqual(source.count(old), 1,
                     "mutant anchor not found exactly once: %r" % old)
    scripts = os.path.join(_temp_dir(case, "scope-mutant-"), "scripts")
    os.makedirs(scripts)
    shutil.copyfile(os.path.join(SCRIPTS_DIR, "carry_state.py"),
                    os.path.join(scripts, "carry_state.py"))
    path = os.path.join(scripts, "scope_trust.py")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(source.replace(old, new, 1))
    return path
```
For `scope_bind.py`, copy `review_archive.py` (and `carry_state.py` if imported) beside the mutant.

**Named scenarios return a problem list** (line 543 on: `def scenario_legit_resume(case, helper=SCOPE_TRUST_PY): ... problems = []`). Each mutant test asserts that the scenario's list is non-empty:
```python
class Mutants(unittest.TestCase):
    def _breaks(self, scenario, old, new):
        helper = mutated_helper(self, old, new)
        self.assertNotEqual(scenario(self, helper=helper), [],
                            "mutant %r -> %r did not break %s"
                            % (old, new, scenario.__name__))
```
(lines 1314-1330). The RESEARCH mutant list maps one-to-one: drop duplicate count, drop container rule, drop prefix ambiguity, accept `@`, drop leading-`-`, compare slug not branch, ignore kind, `.archived-` instead of `.superseded-`, skip check on finalize.

**AST locks taking source text -> problems** (lines 668-800): copy `_imported`, `import_problems` (exact import set plus ban on `__import__`/`eval`/`exec`/`compile`), `_write_call` and `write_site_problems` (the "no write outside `write_record`" rule plus "no `os.replace` means the lock is vacuous"):
```python
def write_site_problems(source):
    problems = []
    replaces = []

    def visit(node, owner):
        for child in ast.iter_child_nodes(node):
            inner = owner
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                inner = child.name
            if isinstance(child, ast.Call):
                what = _write_call(child)
                if what is not None and inner != "write_record":
                    problems.append(...)
                if what == "os.replace" and inner == "write_record":
                    replaces.append(child.lineno)
            visit(child, inner)

    visit(ast.parse(source), "<module>")
    if not replaces:
        problems.append("no os.replace in write_record (lock is vacuous)")
    return problems
```
Add one new lock in the same shape: there is no `open` call (read or write) inside the `phase` code path, and no `.turingmind` string literal in the module (Pitfall 2).

**Proving every lock can trip** (lines 1281-1311, `HelperLocks._trips`): append a snippet that must make the lock report something new:
```python
    def _trips(self, lock, snippet):
        source = _helper_source()
        new = set(lock(source + snippet)) - set(lock(source))
        self.assertTrue(new, "%s did not trip on %r" % (lock.__name__,
                                                        snippet))
```

---

### `scripts/test_scope_bind_prose.py` (NEW: real fences, d5acc19 repro, journeys)

**Analog 1, materializer:** `test_scope_trust.py:57-63, 94-130, 287-300`. Copy it, extending `V215_FILES` to the RESEARCH Wave-0 list (`phases/review/00-scope.md`, `00-scope-all.md`, `05-state.md`, `05-state-all.md`, `45-persist.md`, `scripts/statepath.py`, `scripts/review_archive.py`):
```python
V215_COMMIT = "d5acc19"
V215_PREFIX = "plugins/vibe-check/"
V215_FILES = ("phases/review/05-state.md", ...)

def _git_show(spec):
    proc = subprocess.run(
        ["git", "show", spec], cwd=SCRIPTS_DIR, env=clean_env(),
        stdin=subprocess.DEVNULL, capture_output=True, timeout=CALL_TIMEOUT)
    if proc.returncode != 0:
        raise AssertionError("cannot read %s at %s (needs full history): %s" ...)
    return proc.stdout
```
A blob-identity test is required (`test_materializer_is_literal_d5acc19`, lines 287-300): `git rev-parse d5acc19:<rel>` == `git hash-object --no-filters <materialized>`. Freeze the old needles as module constants (lines 65-75, "Frozen copies of the 2.15.0 needles: the live constants … follow the working-tree prose, which moves on"). For example, `OLD_LOOKUP_NEEDLE = "PHASE_DIR=$(find"` and `OLD_NARROW_ARG = '"${NARROW:-}"'`.

**Analog 2, fence runner and marker harness:** `test_pasted_name_guard.py`.
- `run_bash(script, cwd, extra_env)` (88-102) runs `/bin/bash -s` in bytes mode with env `{PATH, VC_ROOT, TMPDIR, GUARD_PY, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM=1}`. For the old side, point `VC_ROOT` at the materialized root.
- `printed(out, name)` (105-108), `markers(root)` (111-117), `paste(readers, names, out)` (120-129) paste the printed literals into later fences the way the model would.
- Payload constants (132-137): `DOLLAR = "x$(touch${IFS}%s)" % MARKER`, `BACKTICK`, `QUOTE`. Reuse them for the 999.48 range payloads.
- `GuardCase` (141-182): `repo()` fixture; `run_case`; `assert_refused(first, names, found, label)` checks rc != 0, no `NAME=` line, `"Review halted"` on stderr, and no marker. Use `assert_mutant_trips` for the mutant side.
- `TestPhaseDirGuard` (185-257) is the template for the phase-lookup journeys: `setter(arg, mutant)` = `substitute(fence_holding(SCOPE_REL, …), [("<arg>", arg)])`, a `phase_repo(rel)` fixture, BAD/GOOD tables of `(label, rel, arg)`. Extend it with layout tables for flat, nested, duplicate, container, prefix-ambiguous and subfolder-in-phase layouts.

**Analog 3, live-fence extraction:** `test_cross_call_vars.py`.
- `fence_holding(relpath, needle)` (938-944): exactly one fence must hold the needle.
- `substitute(body, literals)` (947-954): every token must be present.
- `printed_literal(out, name)` (957-964): exactly one `NAME=` line.
- `ShellRun` (979-1012): a fresh process per fence vs one combined process (the control). This is the harness that reproduces R6 (`${NARROW:-}` empty in a fresh shell, set in the control). `classify()` (1015) uses the outcomes `stop`, `wrong-file`, `ignored-setting` and `harmless`.
- `seed_scope_record(repo, state_rel, head_sha)` (913-935): use it in journeys that need step 2 to trust a pass.
- Constants: `SCOPE_REL = "phases/review/00-scope.md"` (1059), `STATE_REL = "phases/review/05-state.md"` (668), `ALL_STATE_REL = "phases/review/05-state-all.md"` (1060), `FINALIZE_REL` (667).

**Pitfall 1 (readdir order):** on the old side, assert "exactly one `PHASE_DIR=` line naming one of the two candidates" (see the RESEARCH Code Examples snippet). Never assert which one.

---

### `scripts/test_review_archive.py` (MOD)

**Analog:** the same file.
- In-process row: copy `TestArchive.test_state_archive_two_same_day_both_preserved` (101-111) with base `"feat.json.superseded-" + DATE`.
- CLI row: copy `TestCLI.test_state_archive_two_same_day_cli` (707-718) with `["supersede", "--state-file", state, "--date", DATE]` and expected names `feat.json.superseded-<DATE>`, `…-2`.
- Closed-key row: `TestMigrate` already plants `self.current + ".archived-" + DATE` (line 496) to make the key "closed". Add the inverse: plant `.superseded-` and assert `review_archive._closed_under_current(current)` is False, so `migrate` still brings the legacy file forward.
- `TestImportSet` (802) pins the import set. Leave it unchanged unless the subcommand adds an import (it should not).

---

### `phases/review/00-scope.md` (MOD: modes 2, 3, 4)

**Analog for mode 4 (GSD lookup), self, lines 84-97.** Keep these two lines verbatim so `TestPhaseDirGuard`, `TestEachCharacterAtEachSite` and `test_x1_phase_dir_print_removed_trips` keep their meaning (Pitfall 10):
```bash
   case "$PHASE_DIR" in *[\$\`\"\\$'\n\r']*) echo "Review halted — the phase folder path holds \$, \`, \", \\ or a line break; nothing was scored." >&2; exit 1;; esac
   printf 'PHASE_DIR=%s\n' "$PHASE_DIR"
   PHASE_ID=$(basename "$PHASE_DIR")
   printf 'PHASE_ID=%s\n' "$PHASE_ID"
```
Replace only the `find … | head -1` and `MATCHES=` lines (86-92) with a call to the helper that binds `PHASE_DIR` from the helper's output, failing closed:
```bash
   if PHASE_DIR=$(python3 "$VC_ROOT/scripts/scope_bind.py" phase --planning .planning --id "<arg>"); then :; else exit 1; fi
```
(Exact option names are the planner's choice. The helper prints the candidate list and the "Review halted — …" line to stderr.) Rewrite the three outcome bullets (98-100) to describe D-01, D-02 and D-03. Change the anchor needle `"PHASE_DIR=$(find"` in `test_pasted_name_guard.py` (191, 407, 450) in the **same commit**.

**Analog for mode 2 (PR ref), self, lines 53-56.** This is the existing in-repo shape for "a value from outside is validated where it is bound and dropped if wrong":
```bash
   PR_HEAD=$(gh pr view <ref> --json headRefOid --jq .headRefOid) || PR_HEAD=
   case "$PR_HEAD" in *[!0-9a-f]*) PR_HEAD= ;; esac
   [ "${#PR_HEAD}" -eq 40 ] || [ "${#PR_HEAD}" -eq 64 ] || PR_HEAD=
```
Keep that guard. If OQ-2 is taken, `<ref>` becomes `"<pr-ref>"` (the literal printed after `PR_REF=`) at 54, 61, 62, 64 and in `30-collect-score.md:74,105`.

**Analog for mode 3 (range), self, lines 67-75.** Line 70 already quotes (`--range "<range>"`), but line 74 does not (`git diff <range>`). The new first fence prints `RANGE=` (no analog for the quoted heredoc, see "No Analog Found"). After it, every site reads: `"<range>"`, "the literal printed after `RANGE=` — substitute it; a shell variable does not survive into a separate Bash call". That sentence is used throughout the file, for example at line 102 for `PHASE_DIR=`.

**Printed-literal carry sentence (copy verbatim style), line 102:**
> `$PHASE_DIR` here is the literal printed after `PHASE_DIR=` — substitute it; a shell variable does not survive into a separate Bash call.

---

### `phases/review/00-scope-all.md` (MOD: print `NARROW=`)

**Analog:** `00-scope.md:94` (`printf 'PHASE_DIR=%s\n' "$PHASE_DIR"`) for the print, and this file's own step-b guard (lines 16-28) for where it goes. Print once, after stage (ii) passes, and print `NARROW=` with an empty value for the whole tree:
```bash
      printf '%s' "$NARROW" | grep -Eq '^[A-Za-z0-9._*/-]+$' || { echo "Invalid --all path/glob (allowed: letters digits . _ * / -) — refusing."; exit 1; }
```
-> follow with `printf 'NARROW=%s\n' "$NARROW"`. The same fresh-shell hazard applies to the later fences that read `$NARROW` (lines 16, 27, 35, 59-63): each must assign `NARROW='<narrow>'`, or substitute `"<narrow>"`, from the printed literal (RESEARCH Pattern 4 / OQ-4). State "the most recent `NARROW=` line wins" for the Phase 0.3 Narrow re-entry (Pitfall 6). `test_cross_call_vars.py` will flag `NARROW` once a fence sets it and a later fence reads it, so keep the print and run that lock.

---

### `phases/review/05-state.md` (MOD: target-check fence; WR-01)

**Analog for the new fence, self, migrate fence (lines 34-43).** The target-check fence goes **after** this fence and before step 1 (Pitfall 4). Copy its if/else, its stderr stop message and the "On a non-zero exit … STOP" sentence after it:
```bash
if python3 "$VC_ROOT/scripts/review_archive.py" migrate --legacy "$LEGACY_STATE_FILE" --current "$STATE_FILE"; then
  :
else
  echo "Review stopped — the previous-format state could not be moved out of the old location (the line above says why). Both files are kept unchanged; re-run the review once the cause is fixed." >&2
  exit 1
fi
```

**Analog for the finalize-aware branch, self, step-2 bind fence (lines 61-74).** The model substitutes `FINALIZE_MODE` as a printed literal, and the helper's exit code is dispatched with `case $?`:
```bash
     if [ "$FINALIZE_MODE" = "1" ]; then
       :  # Finalize reads the state file, not the diff; ...
     else
       python3 "$VC_ROOT/scripts/scope_trust.py" check --root "$(git rev-parse --show-toplevel)" --state "$STATE_FILE"
       case $? in
         0|3) ;;
         *)
           echo "Review halted — ...; nothing was scored. ..." >&2
           exit 1
           ;;
       esac
     fi
```
Then add the paragraph that lists each printed answer (lines 76-77 style: "- `LAST_REVIEWED_SHA=` with `SCOPE_BASIS=trusted` — …"). Map it to `TARGET=new|match|adopt|set-aside` plus `SUPERSEDED=` and `OWNER=`.

**WR-01, line 16.** Replace the clause "An empty id stops the review here, so two GSD phases never share one state file." (RESEARCH Pitfall 7 gives the replacement text). The existing lock constants in `test_pasted_name_guard.py:54-57` (`EMPTY_ID_STOP`, `EMPTY_ID_NEEDLE`) key on "the phase id is empty", which stays. Add a prose lock that the old sentence is gone, and a mutant that restores it.

**Placeholder substitution sentence (reuse), line 34:**
> In this and every later fence of this file, `"$LEGACY_STATE_FILE"` and `"$STATE_FILE"` are the literals printed after `LEGACY_STATE_FILE=` and `STATE_FILE=` above — substitute them; a shell variable does not survive into a separate Bash call.

---

### `phases/review/05-state-all.md` (MOD)

**Analog:** self, lines 17-21. Replace only the third argv element:
```bash
       python3 -I -c 'import json,sys; print(json.dumps({"mode":"all","repo":sys.argv[1],"branch":sys.argv[2],"narrow":sys.argv[3]}))' \
         "$REPO" "$BRANCH" "${NARROW:-}" \
```
-> `"<narrow>"`, plus a sentence like the one in `05-state.md:34`. The argv-to-JSON hand-off is already the safe structured-argument pattern, so keep it. The target-check call goes after the `printf 'STATE_FILE=%s\n'` (line 24), in its own fence. `--all` has no migration, so the call follows `STATE_FILE=` directly. Paragraph (ii) (line 34, "PROCEEDS to write its state file … append") should say that a mismatched or legacy file is set aside first.

---

### `phases/review/45-persist.md` (MOD: target-stamp)

**Analog:** self, lines 69-75 (`scope_trust.py record`, run "after the state write and never before it", in its own Bash call, with every placeholder a printed literal):
```bash
python3 "$VC_ROOT/scripts/scope_trust.py" record --root "$(git rev-parse --show-toplevel)" --state "$STATE_FILE" --mode "<default|gsd>" --expect "<head-sha>"
```
Add `scope_bind.py target-stamp --state "$STATE_FILE" --kind "<kind>" --value "<value>"` in the same position. Unlike `record`, it runs on **every** route, and a non-zero exit halts, because a different target present at this point means there is a bug. Copy the paragraph structure at line 75: what each placeholder is, what the helper writes, and "Do not write, edit or delete … by hand".

**Root-key sentences to update:** line 52 ("no other root key is allowed"), line 63 ("The root may LATER gain `decisions` … and `fix_verdicts` …"; add `target`, written only by `scope_bind.py target-stamp`), and line 65 ("Keep every root key it already has … `decisions` or `fix_verdicts`"; add `target`). The single-writer wording comes from `carry_state.py:26-30`:
```
  record-decisions     The ONLY write path for the root `decisions` family
  record-fix-verdicts  The ONLY write path for the root `fix_verdicts` family
```
Line 36 (`diff_range` row: "Range: the range text as the user gave it") must become "the literal printed after `RANGE=`".

---

### `phases/shared/90-finalize.md` (MOD)

**Analog:** self, line 11 (the `$STATE_FILE` binding sentence). Add one sentence: Finalize is reached only after Phase 0.5's target-check printed `TARGET=match` or `TARGET=adopt`, and a refusal there writes no REPORT and moves nothing. The refusal-message convention (D-08, Phase 66 D-03) matches line 38: one plain sentence saying nothing was written or archived. The "use the command the run was invoked as" rule already exists at 90-finalize.md:70 (per RESEARCH).

---

### Range sites in `10-triage.md:28`, `30-collect-score.md:73,74,100,105`, `40-render.md:83`

**Analog:** `30-collect-score.md:97-100` and `40-render.md:83`, which already quote and name the shared literal:
```bash
     Range route (substitute the same `<range>` literal the range row used):
     python3 "$VC_ROOT/scripts/worktree_snap.py" collect ... --range "<range>"
```
```
| range | `--mode range --pass <pass-number> --range "<range>"` (the same `<range>` literal the range row of Phase 3 used) |
```
Make every remaining site `"<range>"` and point it at "the literal printed after `RANGE=`". Add a lock that every `<range>` in `phases/` is either `"<range>"` or names the printed literal, plus a mutant that unquotes one site (Pitfall 5).

---

### `.github/scripts/test_stdlib_only.py` (MOD)

**Analog:** self, lines 79-97. Change `self.assertEqual(expected, 36)` (81) and the CLI string `"36 shipped .py files; third-party imports: none"` (97) to 37. Add `self.assertIn(os.path.join("scripts", "scope_bind.py"), files)` next to the `scope_trust.py` line (87). `git add` the new helper before running it (Pitfall 9).

---

## Shared Patterns

### Printed-literal hand-off across Bash calls
**Source:** `00-scope.md:94-96, 102`; `05-state.md:13-16, 34`; `00-scope.md:42` ("carry that printed literal … (a shell variable does not survive into a separate Bash call)").
**Apply to:** `RANGE=`, `PR_REF=`/`PR_TARGET=`, `NARROW=`, `TARGET=`, `SUPERSEDED=`, `OWNER=`.
Every value is printed once as `NAME=<value>` by the fence that validated it, and every later fence substitutes it inside double quotes. Keep the substitution sentence identical in wording so the `test_cross_call_vars.py` lock and readers stay meaningful.

### Pasted-name guard before any print
**Source:** `00-scope.md:93`, `05-state.md:12,25`, `05-state-all.md:23`:
```bash
case "$X" in *[\$\`\"\\$'\n\r']*) echo "Review halted — ... holds \$, \`, \", \\ or a line break; nothing was scored." >&2; exit 1;; esac
```
**Apply to:** any new fence that prints a name derived from repo content, such as an `OWNER=` display. If a helper allowlist already excludes these characters (range, PR, narrow), the case guard is defence in depth, and `TestEachCharacterAtEachSite` may be extended to the new sites.

### Refusal wording and stop position
**Source:** `05-state.md:9` (`echo "Review halted — the phase id is empty; nothing was scored." >&2; exit 1`), `05-state.md:39-43` ("Review stopped — …; re-run …" + "STOP the review: do not continue to step 1"), `90-finalize.md:38` (one-sentence Finalize stop).
**Apply to:** the D-01/D-02/D-03 lookup refusals, the D-10/D-11 range refusal, and the D-08 finalize mismatch. Refusals go to stderr, exit non-zero, print no `NAME=` line, and happen before any state read.

### Fixed reasons that never echo untrusted values
**Source:** `statepath.py:62-65, 105-117`; `scope_trust.py:125-133`; `review_archive.safe_phase` (61-65, maps a bad id to `unknown`).
**Apply to:** every `scope_bind.py` refusal. The only list `scope_bind.py` prints is the D-01/D-02 candidate path list, masked when unprintable.

### Single writer of a root family
**Source:** `carry_state.py:26-30` and `record_decisions` (1274-1300: deep-copy via `json.loads(json.dumps(state))`, mutate one key); `scope_trust.write_record` (234-259: atomic `os.replace`).
**Apply to:** `scope_bind.py target-stamp` (the only writer of root `target`). The AST lock comes from `test_scope_trust.write_site_problems`.

### No-clobber archive
**Source:** `review_archive.archive()` (145-168), `archive_name()` (68-75).
**Apply to:** `supersede`. Never write a new move routine.

### Two-sided proof against the literal 2.15.0 procedure
**Source:** `test_scope_trust.py:57-130, 287-300`; `.planning/phases/67-trusted-incremental-scope/67-01-PLAN.md` lines 17-22 and 224-227 (old side materialized with `git show d5acc19:`, with a blob-identity test; old side green, candidate RED until the repair). `test_closeout_fresh.py:84-135` (`V215_COMMIT`, `V215_MODULES`, `materialize_v215`) is a second instance for script-only old sides.
**Apply to:** every BIND-01/02/03 and 999.48 reproduction. Never re-type an old fence.

### Mutation-test every lock
**Source:** `test_scope_trust.py` `HelperLocks._trips` (1295-1299) and `Mutants._breaks` (1317-1321); `test_pasted_name_guard.py` `unguarded`/`drop_member` (47-81) and `test_the_mutant_check_cannot_pass_vacuously` (522).
**Apply to:** every new guard (lookup, range, PR, target, supersede suffix, `NARROW=` print, WR-01 sentence, range-site quoting).

## No Analog Found

| File / construct | Role | Data Flow | Reason |
|---|---|---|---|
| Quoted-heredoc typed-text hand-off (`python3 … scope_bind.py range <<'VC_TYPED_RANGE_…'`) in `00-scope.md` mode 3 (and mode 2 / normalizer if OQ-1/OQ-2 are taken) | prose fence | request-response | `grep "<<'"` over `phases/` and `commands/` finds no heredoc. Use RESEARCH Pattern 2 (an unguessable delimiter; the helper refuses multi-line input). The closest structural relative is `05-state-all.md:17-19`, which hands values to Python through argv (`sys.argv[1..3]`) rather than through string-building. |

## Conventions

Convention derivation skipped (`no-app-files`): `gsd-tools verify conventions --derive --scope plugins/vibe-check/scripts` found no files it classifies (this tree is Python plus Markdown). Observed local conventions, by direct reading:

| Axis | Dominant (this tree) | Status |
|---|---|---|
| File-name casing | `snake_case.py`; tests `test_<module>.py`, prose tests `test_<module>_prose.py` | named contract |
| Identifier casing | `snake_case` functions, `UPPER_SNAKE` constants, `_leading_underscore` private helpers | named contract |
| Export style | module-level functions + `run(argv)`/`main(argv)` + `if __name__ == "__main__": sys.exit(...)` | named contract |
| Import style | stdlib only (gate: `.github/scripts/stdlib_only.py`); sibling helpers via `sys.path.insert(0, dirname(__file__))` + `import x  # noqa: E402  (reason)` | named contract |

Contested hotspots (author's choice): CLI parsing is split. `review_archive.py` uses `argparse` with a `_Parser.error -> exit 2` override, while `scope_trust.py` uses a hand-rolled `_OPTIONS` table. Match the file being edited: argparse for `review_archive.py supersede`, and the `_OPTIONS` style for the new `scope_bind.py`, which is the closest sibling. The repo-wide CJS<->SDK dual-resolver split (`bin/lib/**` CJS vs `sdk/src/**` ESM) does not apply in this repo.

## Metadata

**Analog search scope:** `plugins/vibe-check/scripts/` (helpers + tests), `plugins/vibe-check/phases/review/`, `phases/shared/90-finalize.md`, `phases/deep-review/2c-codex-kickoff.md`, `.github/scripts/test_stdlib_only.py`, `.planning/phases/67-trusted-incremental-scope/67-01-PLAN.md`
**Files scanned:** 22
**Pattern extraction date:** 2026-11-29

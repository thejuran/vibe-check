# Phase 67: Trusted incremental scope - Pattern Map

**Mapped:** 2026-11-19
**Files analyzed:** 17 (2 new, 15 modified)
**Analogs found:** 17 / 17 (all paths relative to `plugins/vibe-check/` unless rooted)

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `scripts/scope_trust.py` (NEW) | utility (CLI helper) | file-I/O + git request-response | `scripts/worktree_snap.py` (git argv, `--git-path`, atomic replace, `run(argv)` CLI) + `scripts/closeout_fresh.py` (sys.path import of `carry_state`) | exact (composite) |
| `scripts/test_scope_trust.py` (NEW) | test | real-git fixture + d5acc19 differential + AST locks | `scripts/test_closeout_fresh.py` (materializer, non-UTF-8), `scripts/test_diff_ranges.py` (bind-fence runner), `scripts/test_carry_state.py` (AST locks) | exact |
| `phases/review/05-state.md` (step 2 fence + prompt; step 3/4 route-explicit; step-4 message) | orchestrator prose / fence | request-response (bind literal) | itself `:58-71` (current bind fence) + `03-estimate-gate.md:55` (non-interactive fail-closed) | exact |
| `phases/review/45-persist.md` (record fence; `diff_range` value) | orchestrator prose | file-I/O (persist) | itself `:66` + `:13-16`; record fence shaped like `05-state.md:83-90` | exact |
| `phases/review/40-render.md` (range line) | orchestrator prose / template | transform (render) | itself `:72-80`, `:106-112` | exact |
| `templates/output-format.md` (`:14`, `:188`) | template | transform | `40-render.md:72-80` | exact |
| `phases/shared/00-contract.md` (`:9` write rule) | config / contract prose | — | itself `:9` | exact |
| `commands/review.md:12`, `commands/deep-review.md:12` | spine prose | — | each other (identical one-liner) | exact |
| `README.md` (2.16 note) | docs | — | existing 2.14.1 / 2.15 notes in README | role-match |
| `scripts/test_diff_ranges.py` (R8 updates) | test | real-git fence | itself `:1599-1608`, `:1634-1653`, `:1729-1775` | exact |
| `scripts/test_cross_call_vars.py::test_x3_state_file` (`:1313-1356`) | test | fence | `test_diff_ranges.run_bind_fence` | exact |
| `scripts/test_pasted_name_guard.py` (`:354-372`) | test | fence | same | exact |
| `scripts/test_worktree_snap.py::_Chain` (`:250-270`) | test harness | chain | itself | exact |
| `scripts/test_closeout_fresh.py:1381` | test | chain (inherits `_Chain`) | — | exact |
| `scripts/test_decision_continuity.py:5502-5603` | prose lock test | — | itself | exact |

## Pattern Assignments

### `scripts/scope_trust.py` (utility, file-I/O + git)

**Analog A — sibling import of `carry_state`:** `scripts/closeout_fresh.py:86-94`
```python
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import carry_state  # noqa: E402  (which records are decision-closed, read-only)
```
Docstring convention (`closeout_fresh.py:82`): "Every `subprocess.run` is an argv list with `timeout=GIT_TIMEOUT` and no ..." — state the same invariant in the new module docstring. `worktree_snap.py:1-30` shows the house docstring shape (Why + per-subcommand contract + exact printed lines).

**Analog B — git call wrapper:** `scripts/worktree_snap.py:122, 141-160`
```python
GIT_TIMEOUT = 120

def _git(root, args, env=None, stdin=None):
    try:
        proc = subprocess.run(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
            cwd=root, env=env, input=stdin, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SnapUnavailable("git %s could not run (%s)" % (args[0], type(exc).__name__))
    if proc.returncode != 0:
        raise SnapUnavailable("git %s failed (exit %d)" % (args[0], proc.returncode))
    return proc.stdout.decode("utf-8", "replace")

def _git_path(root, name):
    out = _git(root, ["rev-parse", "--git-path", name]).strip()
    if not out:
        raise SnapUnavailable("git rev-parse --git-path gave nothing")
    return os.path.join(root, out)
```
**Deviation required (Phase 66 Linux lesson, RESEARCH Pitfall 5):** do NOT copy the `.decode("utf-8", "replace")` line. Use `os.fsdecode(proc.stdout.rstrip(b"\n"))` for `--git-path` output; `os.fsencode(state_path)` before `hashlib.sha256`. Use `--no-ext-diff --no-textconv` and `-z` on any `git diff --name-only` (count NULs).

**Analog C — atomic same-dir write:** `scripts/worktree_snap.py:428-447`
```python
            os.makedirs(os.path.dirname(target), exist_ok=True)
            # Copy to a temporary name in the same directory, then rename:
            # an interrupted copy never leaves a truncated object under its
            # final name in the shared store.
            tmp = "%s.tmp-%d-%s" % (target, os.getpid(), secrets.token_hex(4))
            try:
                shutil.copyfile(os.path.join(d, f), tmp)
                os.replace(tmp, target)
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
```
For `record`/`confirm`: `os.makedirs(store, mode=0o700, exist_ok=True)`, `tempfile.mkstemp(dir=store, prefix=".tmp-")`, write `{"v": 1, "head_sha": ...}`, `os.fsync`, `os.replace`, remove tmp in `finally`. `record` is advisory: on failure print one note to stderr and exit 0 (RESEARCH Pattern 3).

**Analog D — CLI shape (`run(argv)` + fixed option parse + `KEY=value` stdout):** `scripts/worktree_snap.py:523-564`
```python
def run(argv):
    if not argv or argv[0] not in ("take", "collect"):
        sys.stderr.write(USAGE)
        return 2
    cmd = argv[0]
    opts = {}
    rest = argv[1:]
    known = ("--root", "--state", "--range", "--pr-head", "--before")
    while rest:
        if rest[0] in known and len(rest) >= 2:
            opts[rest[0]] = rest[1]
            rest = rest[2:]
        else:
            sys.stderr.write(USAGE)
            return 2
    ...
        sys.stdout.write("REVIEWED_SNAPSHOT=%s\n" % nonce)
        return 0
...
if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
```
Subcommands `check | wider | confirm | record | range-line`; only slugs and hex on argv (`--basis`, `--wider-label`, `--mode` are closed slug sets).

**Analog E — CR-01 check reused unchanged (D-03):** `scripts/carry_state.py`
- `:212` `REASON_HEAD_SHA = "refused: last pass head_sha is not a commit sha\n"`
- `:1193-1199` `_commit_sha(value)` (40/64 lowercase hex, `_HEX` at `:1232`)
- `:1202-1216` `last_head_sha(state)` -> sha or None
- `:1494-1502` `read_json_file(path)` -> None on missing/invalid
- `:1505-1507` refusal shape:
```python
def _refuse(reason):
    sys.stderr.write(reason)
    return 2
```
- old CLI branch to mirror byte-for-byte on refusal, `:1537-1542`:
```python
    elif sub == "last-head-sha":
        sha = last_head_sha(state)
        if sha is None:
            return _refuse(REASON_HEAD_SHA), ""
        return 0, sha + "\n"
```
`check` must emit the same stderr line + exit 2 on refusal (the `test_injection_payload_halts_without_executing` stderr assertion expects exactly `["refused: last pass head_sha is not a commit sha", HEAD_SHA_HALT]`). Re-validate every git-produced sha (`WIDER_START`) with `carry_state._commit_sha` before printing.

**Do NOT modify** `carry_state.py` or `worktree_snap.py` (locks: `test_carry_state.py:1008-1090` `ALLOWED = {"json","os","sys"}`, no write path; `test_worktree_snap.py:720` "writes nothing to `.git`"). Both must stay byte-identical to `d5acc19` per RESEARCH intended-difference #5.

---

### `scripts/test_scope_trust.py` (test)

**Imports / harness:** copy `test_closeout_fresh.py:84-160` (constants + materializer).
```python
V215_COMMIT = "d5acc19"
V215_REL = "plugins/vibe-check/scripts/"

def clean_env():
    env = gitfixture.helper_env()
    for key in list(env):
        if key.startswith("GIT_") and key not in ("GIT_CONFIG_GLOBAL",
                                                  "GIT_CONFIG_NOSYSTEM"):
            del env[key]
    return env

def _git_show(spec):
    proc = subprocess.run(
        ["git", "show", spec], cwd=SCRIPTS_DIR, env=clean_env(),
        stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    ...

def materialize_v215(case):
    tmp = tempfile.mkdtemp(prefix="v215-")
    case.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
    for name in V215_MODULES:
        data = _git_show(V215_COMMIT + ":" + V215_REL + name)
        ...
```
Phase 67 variant: materialize `phases/review/05-state.md` AND `scripts/carry_state.py` into `<tmp>/phases/review/` + `<tmp>/scripts/` and set `VC_ROOT=<tmp>`; extract the old fence with `test_diff_ranges._fence_holding(text, HEAD_SHA_CALL)` (old needle `'carry_state.py" last-head-sha < "$STATE_FILE"'`, keep a frozen copy in the new test since the live constant will change).

**Blob-identity proof:** copy `test_closeout_fresh.py:292-308` (`test_differential_materializer_is_literal_d5acc19`: `git rev-parse <commit>:<path>` vs `git hash-object --no-filters <tmp file>`).

**Real-git repos:** `scripts/gitfixture.py:23-56`
```python
def helper_env():
    env = dict(os.environ)
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    return env

def make_repo(tmp):
    """Init `<tmp>/repo` on branch main with local identity; return its realpath."""
    git(repo, "init", "-q", "-b", "main")
```
plus `gitfixture.git(repo, *args)` and `gitfixture.write(repo, rel, data)`. Build `refs/remotes/origin/HEAD` via `git symbolic-ref` inside the fixture (Pitfall 7: no Linux skips). Linked worktree via `git worktree add`.

**Fence runner (fresh `bash -s`):** `test_diff_ranges.py:1634-1653`
```python
def _write_state(tmp, head):
    path = os.path.join(tmp, "state.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"passes": [{"pass_number": 1, "head_sha": head,
                               "findings": []}]}, fh)
    return path

def run_bind_fence(fence, repo, state_path, env_extra=None):
    env = gitfixture.helper_env()
    env["VC_ROOT"] = PLUGIN_ROOT
    env["STATE_FILE"] = state_path
    env.pop("LAST_REVIEWED_SHA", None)
    env.update(env_extra or {})
    return subprocess.run(["bash", "-s"], input=fence, cwd=repo, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, timeout=60)
```
Import these from `test_diff_ranges` (as `tdr`) rather than re-typing; ranges via `tdr.prose_range_source(text, "default or GSD")` (see `test_worktree_snap.py:241-249`).

**Old-vs-new differential rule** (`test_closeout_fresh.py:131-150`): both sides subprocess, same argv/cwd/env, `stdin=DEVNULL`, compare `(returncode, stdout bytes)`.

**AST locks:** copy `test_carry_state.py:1008-1040` structure.
```python
class TestImportSet(unittest.TestCase):
    ALLOWED = {"json", "os", "sys"}
    def test_import_set_is_exactly_allowed(self):
        imported = set()
        for node in ast.walk(self._tree()):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertEqual(imported, self.ALLOWED)
```
For scope_trust: `ALLOWED = {"carry_state", "hashlib", "json", "os", "subprocess", "sys", "tempfile"}` (planner fixes the exact set). No existing AST lock checks `subprocess.run(... timeout=...)` (grep found none); write a new one (`ast.Call` on `subprocess.run` -> first arg is `ast.List`, a `timeout` keyword present). Argv-recording precedent: `test_closeout_fresh.py:913-939` `TestArgvHygiene` (`rec.calls`, `rec.argv_text()`).

**Non-UTF-8 (Linux-run, macOS-skip):** copy `test_closeout_fresh.py:1598-1631` `TestClearableNonUtf8Folder`:
```python
    FOLDER = os.fsdecode(b"repo\xff")

    def setUp(self):
        probe = tempfile.TemporaryDirectory()
        self.addCleanup(probe.cleanup)
        try:
            os.makedirs(os.path.join(probe.name, self.FOLDER))
        except OSError as exc:
            self.skipTest("this filesystem refuses a non-UTF-8 folder "
                          "name (%s)" % type(exc).__name__)
```
Only skip shape allowed (CI `left_out_guard.py` `RECORDED_SKIPS` is pinned).

**Mutants:** RESEARCH "Mutants that must each fail a named test" 1-6; prose-mutant precedent `test_diff_ranges.py:1882-1898` (`text.replace(anchor, anchor + " " + OLD, 1)` then assert the lock fails).

---

### `phases/review/05-state.md` (orchestrator prose, bind fence)

**Analog (self), current fence `:61-70`:**
```bash
if [ "$FINALIZE_MODE" = "1" ]; then
  :  # Finalize reads the state file, not the diff; LAST_REVIEWED_SHA is never consumed on this run.
elif LAST_REVIEWED_SHA=$(python3 "$VC_ROOT/scripts/carry_state.py" last-head-sha < "$STATE_FILE"); then
  printf 'LAST_REVIEWED_SHA=%s\n' "$LAST_REVIEWED_SHA"
else
  echo "Review halted — the state file's last-pass head_sha is not a commit sha; nothing was scored. Set that pass's head_sha to the full 40-hex sha of the last reviewed commit (or restore the state file from git) and re-run; --finalize does not read this value and still works." >&2
  exit 1
fi
```
Keep: the `FINALIZE_MODE=1` arm (D-07), the halt sentence byte-identical (pinned as `HEAD_SHA_HALT`, `test_diff_ranges.py:1601-1607`), `exit 1`. Replace the `elif` call with `scope_trust.py check` and an exit-code `case` (RESEARCH Pattern 1). The `:71` paragraph's "ONLY the literal printed after `LAST_REVIEWED_SHA=`" sentence must survive (locked by `SUBSTITUTED_VALUE_SENTENCE` / `HEAD_SHA_NEEDLES`, `test_diff_ranges.py:1612-1627`). The halt text "Set that pass's head_sha …" now leads to the prompt on re-run (D-02) — wording may stay.

**Secondary fence shape (exit-code branch, halt-never-bind-empty):** `05-state.md:83-90` (`decided` fence) — copy for the second `wider`/`confirm` fence.

**Non-interactive stop (D-11):** `03-estimate-gate.md:55`: "If `$TURINGMIND_NONINTERACTIVE` is set to a truthy value, print the FULL estimate block … and then STOP — do NOT call `AskUserQuestion` … and do NOT dispatch any agent … or write any state. Print the guidance line: … Nothing was dispatched." Mirror for the unconfirmed-base case; evaluated before `AskUserQuestion`.

**Interactive prompt:** `03-estimate-gate.md:57-60` (one question restating the facts, fixed options) — three options (a)/(b)/(c); drop (b) when `SAVED_PRESENT=0`; drop (a) when `WIDER_LABEL=none` (RESEARCH Pattern 5).

**Step 3/4 (`:104-107`) route-explicit (D-12):** add "default and GSD only"; PR and range use the fixed route diff (`30-collect-score.md:68-77` table) and never take the step-4 stop. Step-4 message gains the compared range (D-09).

**Wider start inputs:** GSD `PHASE_START=` literal (`00-scope.md:113-122`, hex-checked at `:114`); PR head in-place validation pattern `00-scope.md:54-56` (only relevant if PR ever needs a base; D-12 says no prompt).

---

### `phases/review/45-persist.md` (prose, persist)

**Hook point `:66`:** "Append to `state.passes`, write to state file. Create parent dirs as needed …" -> add a following bash fence `python3 "$VC_ROOT/scripts/scope_trust.py" record --root "$(git rev-parse --show-toplevel)" --state "$STATE_FILE"` (advisory; never fails persist). Fence prose style: copy `05-state.md:83-91` (fence + one-paragraph "Any non-zero exit …" explanation), but inverted: failure notes and continues.
**`diff_range` canonical value:** add to the "Field values" list at `:30+` (`"<effective-base-sha>..<head_sha>"` default/GSD; range text; `pr:<ref>`). No new pass key — `:47` "Nothing else goes into the pass entry" and `:8` schema-wins rule (`scripts/fixtures/future-schema.json`) stand.

---

### `phases/review/40-render.md` + `templates/output-format.md` (render)

**Insertion sites (self):** `40-render.md:72-80`
```
## Code Review

**Summary:** Reviewed {{N}} files, {{L}} lines changed
```
-> add `{{RANGE_LINE}}` (the literal printed after `RANGE_LINE=` by `scope_trust.py range-line`) directly below Summary; also in the zero-findings block `:106-112` (`✅ No significant issues found.`). Mirror in `templates/output-format.md:14` and `:188`. Short-sha length 7 (existing convention `40-render.md:41`, `head_sha[:7]`).

---

### `phases/shared/00-contract.md:9` + spines `commands/review.md:12`, `commands/deep-review.md:12`

Current text: "**WRITE only to `.turingmind/`** in the user's project. Specifically: …" and spine "- Write only to `.turingmind/`; never write to `.planning/`." Amend both with one named exception: `<git dir>/vibe-check/scope-trust/` written only by `scope_trust.py` (record/confirm), never a ref, object, index or config. Keep spines identical to each other.

---

### Existing tests (R8) — intended differences

| Test (file:line) | Pattern to apply |
|---|---|
| `test_diff_ranges.py:1599-1608` needles | Update `HEAD_SHA_CALL` to the new `scope_trust.py" check` call; keep `HEAD_SHA_HALT`, `HEAD_SHA_OLD` lock, `"$FINALIZE_MODE"` branch. `HEAD_SHA_PRINT` may move into the helper (adjust `head_sha_binding_holds` `:1660-1689`). |
| `test_diff_ranges.py:1755` `test_prints_the_validated_sha` | Becomes the SC-1 shape: unseeded HEAD -> no `LAST_REVIEWED_SHA=`, `SAVED_SHA=<HEAD>` (Pitfall 3: do not "fix" by seeding). Add a seeded twin for the trusted path. |
| `test_diff_ranges.py:1255` incremental route | Seed record via `scope_trust.py record` first. |
| `test_diff_ranges.py:1762+` CR-01 tests | Unchanged; must pass as-is (SC-2). |
| `test_cross_call_vars.py:1313-1356`, `test_pasted_name_guard.py:354-372` | Seed record (subject is name/var survival, not trust). |
| `test_worktree_snap.py:250-270` `_Chain.persist` / `last_reviewed_sha` | `persist()` also runs the 45-persist record fence (extract with `_fence_holding(text, 'scope_trust.py" record')`); `last_reviewed_sha()` then gets a trusted bind. `test_closeout_fresh.py:1381` inherits. |
| `test_decision_continuity.py:5502-5603` | Re-read prose needles after wording edits. |

## Shared Patterns

### Helper house rules (apply to `scope_trust.py`)
**Source:** `carry_state.py:1505-1507`, `worktree_snap.py:141-160, 523-564`
- stdlib only (CI `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check`); never raise on bad input; fixed refusal string on stderr + non-zero exit; stdout is only `KEY=value` lines.
- Every `subprocess.run`: argv list, `timeout=GIT_TIMEOUT`, `["git", "--no-optional-locks", "-c", "core.fsmonitor=false", ...]`.
- Git output paths via `os.fsdecode`, keys via `os.fsencode` (NOT worktree_snap's `"replace"` decode).

### Prose fence literal hand-off
**Source:** `05-state.md:71`, `00-scope.md:122`
Every fence `printf 'NAME=%s\n'`; later calls substitute the printed literal ("a shell variable does not survive into a separate Bash call"). New literals: `SAVED_SHA=`, `SCOPE_STATUS=`, `SCOPE_BASIS=`, `WIDER_START=`, `WIDER_LABEL=`, `SKIP_COMMITS=`, `SKIP_FILES=`, `SAVED_PRESENT=`, `RANGE_LINE=`. `LAST_REVIEWED_SHA=` stays the only base consumed by `30-collect-score.md:72`.

### Fail-closed non-interactive + AskUserQuestion
**Source:** `03-estimate-gate.md:55-60`. Apply to the D-04/D-08/D-11 prompt in 05-state step 2.

### Reproduce-on-2.15.0 differential
**Source:** `test_closeout_fresh.py:84-160, 292-308`. Apply to SC-1/SC-2 tests; tests run under `bash -s` (zsh word-split hazard).

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| (none fully) — `scope_trust.py wider` main-branch detection (`symbolic-ref refs/remotes/origin/HEAD` -> `main` -> `master` -> `merge-base`) | utility | git request-response | No existing helper detects the trunk; `2c-codex-kickoff.md:74` only does `git merge-base HEAD "$PR_BASE_REF"`. Use RESEARCH Pattern 5. |
| AST lock "every `subprocess.run` has argv list + `timeout`" | test | AST | No existing lock of this shape; build on the `TestImportSet` `ast.walk` skeleton. |

## Conventions

Convention derivation skipped (`no-app-files`: the derive tool targets JS/TS; this scope is Python + Markdown prose). Observed by reading instead:

| Axis | Dominant | Status |
|---|---|---|
| File-name casing | `snake_case.py`; tests `test_<module>.py` beside the module in `scripts/` | named contract |
| Identifier casing | `snake_case` functions, `UPPER_SNAKE` constants (`GIT_TIMEOUT`, `REASON_*`), private `_helper` | named contract |
| Export style | module functions + `run(argv)` + `if __name__ == "__main__": sys.exit(run(sys.argv[1:]))` | named contract |
| Import style | one stdlib `import x` per line, then `sys.path.insert(0, dirname(abspath(__file__)))` and sibling imports with `# noqa: E402  (reason)` | named contract |

Contested hotspots (author's choice): the CJS<->SDK dual resolver split (`bin/lib/**` CJS vs `sdk/src/**` ESM) does not exist in this repo. The local split that matters is git-output decoding: `worktree_snap.py` uses `"utf-8", "replace"` and Phase 66's fix uses `os.fsdecode`. New code follows `os.fsdecode`.

## Metadata

**Analog search scope:** `plugins/vibe-check/scripts/`, `plugins/vibe-check/phases/review/`, `phases/shared/`, `commands/`, `templates/`
**Files scanned:** 14
**Pattern extraction date:** 2026-11-19

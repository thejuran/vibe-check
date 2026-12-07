"""Helper and hook invocations: Python startup code from the reviewed repo,
and empty or missing helper paths (999.43, HELP-01, HELP-02).

OLD SIDE (literal 2.15.0). Every file in V215_FILES is written byte for
byte from the 2.15.0 release commit (`V215_COMMIT`) into a temp plugin root
by `materialize_v215`; nothing on the old side is re-typed, and
`test_materializer_is_literal_d5acc19` proves blob identity. A test takes
the one Bash fence (or, for the guard commands the prose tells the model to
compose, the one backticked inline-code span) of an old file holding a
frozen `OLD_*` needle, fills the placeholders the prose names, and runs it
exactly as extracted under `/bin/bash -s` and `/bin/zsh -f -s`.

CANDIDATE SIDE. The working-tree instruction files and hooks.json, read by
the invocation finder (`helper_calls`, `hook_python_call`, `all_calls`).

THE PLANTED REPO (`PlantedRepo`). A temp git repo holding `sitecustomize.py`,
`usercustomize.py` and `__main__.py` at its root, and a fake HOME whose
user-site folder holds a second `usercustomize.py`. Each planted module only
creates an empty marker file in a case-owned marker folder. The environment
sets `PYTHONPATH=.`, the way a reviewed repo's own tooling might.

THE 999.43 REPRODUCTIONS (Repro999_43, old side only, so they pass before
and after the repair):
    R1  the 05-state-all.md statepath fence runs the repo's sitecustomize.py
        before statepath.py (PYTHONPATH reaches the helper's interpreter)
    R2  the 30-collect-score.md scorer line with an empty SCORE_PY runs the
        repo's __main__.py and exits 0 with empty output
    R3  each of the five prose guard commands with an empty GUARD_PY runs
        __main__.py and exits 0, which the caller reads as "contained"
    R3b a GUARD_PY naming a directory passes the fences' `[ -n ]` check and
        runs that directory's __main__.py (`-n` catches empty only)
    R4  the hooks.json argv runs the repo's sitecustomize.py before
        gitguard.py (the hook's working directory is the reviewed repo)
    R5  the hook with an empty plugin root blocks (exit 2) but shows only
        Python's own `can't open file` line, with no recovery steps
and the 06-config.md fence with an empty CONFIG_PY prints nothing at all.
Each has a control: the same old command with ` -E -s` after `python3`
leaves the marker folder empty (C1). `InterpreterFacts` shows that no flag
stops an empty operand (C2), so an empty path needs a check in the same call.

THE INVENTORY (Inventory). One finder for every script invocation in the
shipped instruction files and the hook, with pinned per-file and per-target
counts, a scan self-test, and `flag_problems`, which reports a call that is
not safe to start (it lacks `-E` or `-s`, carries `-I`/`-P`, or has a
relative or unrecognised operand).
"""

import codecs
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from collections import Counter, namedtuple

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import gitfixture  # noqa: E402  (shared temp-repo helper)
import test_cross_call_vars as tccv  # noqa: E402  (fence extraction)
import test_gitguard as tgg  # noqa: E402  (hook payload shape)
import test_inline_python_isolated as tipi  # noqa: E402  (instruction walk)
import test_scope_bind_prose as tsbp  # noqa: E402  (d5acc19 reader, temp dirs)

V215_COMMIT = tsbp.V215_COMMIT
V215_PREFIX = tsbp.V215_PREFIX
CALL_TIMEOUT = 60
BASH = "/bin/bash"
ZSH = tsbp.ZSH
SHELLS = (BASH, ZSH)

# The 2.15.0 instruction and hook files that hold an old-side site below.
V215_INSTRUCTIONS = ("hooks/hooks.json",
                     "phases/review/00-scope.md",
                     "phases/review/00-scope-all.md",
                     "phases/review/05-state.md",
                     "phases/review/05-state-all.md",
                     "phases/review/06-config.md",
                     "phases/review/10-triage.md",
                     "phases/review/30-collect-score.md",
                     "phases/review/50-fix-loop.md",
                     "phases/shared/90-finalize.md",
                     "phases/deep-review/01d-coverage.md",
                     "agents/fix.md",
                     "agents/codex-adversarial.md")
V215_SCRIPT_COUNT = 34


def _git_text(*args):
    proc = subprocess.run(["git"] + list(args), cwd=SCRIPTS_DIR,
                          env=tsbp.clean_env(), stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=CALL_TIMEOUT)
    if proc.returncode != 0:
        raise AssertionError("git %s failed (needs full history): %s"
                             % (" ".join(args), proc.stderr))
    return proc.stdout


def _v215_scripts():
    """Every shipped helper at d5acc19 (`scripts/*.py`, tests left out)."""
    listing = _git_text("ls-tree", "-r", "--full-tree", "--name-only",
                        V215_COMMIT,
                        V215_PREFIX + "scripts")
    return tuple(p[len(V215_PREFIX):] for p in listing.splitlines()
                 if p.endswith(".py")
                 and not os.path.basename(p).startswith("test_"))


V215_SCRIPTS = _v215_scripts()
V215_FILES = V215_INSTRUCTIONS + V215_SCRIPTS

# Frozen copies of the 2.15.0 needles: the live prose moves on.
OLD_STATEPATH = 'scripts/statepath.py"'
OLD_STATEPATH_CALL = 'python3 "$VC_ROOT/scripts/statepath.py"'
OLD_SCORE_LINE = 'python3 "$SCORE_PY"'
OLD_CONFIG_LINE = 'python3 "$CONFIG_PY"'
OLD_GUARD_PROSE = 'python3 "$GUARD_PY" --root'
OLD_GUARD_SCOPE = 'python3 "$GUARD_PY" --root "$PWD/.planning"'
OLD_GUARD_SCOPE_ALL = 'python3 "$GUARD_PY" --root "$ROOT"'
OLD_GUARD_FIX_STEP0 = '--path "<path-1>" --path "<path-2>"'
OLD_GUARD_FIX_SIBLING = '--path "<sibling-path>"'
OLD_HOOK_MISSING = "can't open file"

# The five guard commands the prose tells the model to compose (not fenced).
OLD_PROSE_GUARD_FILES = ("phases/shared/90-finalize.md",
                         "phases/review/05-state.md",
                         "phases/review/50-fix-loop.md",
                         "phases/deep-review/01d-coverage.md",
                         "agents/codex-adversarial.md")
# The prose guard commands still in the live files. 71-09 (ruling L69-3-G)
# moved the 05-state.md and 50-fix-loop.md ones into scripts/headblob.py,
# which validates a name before any git read; test_headblob.py locks that
# helper and its four fences. The 2.15.0 reproductions above still run all
# five old commands.
LIVE_PROSE_GUARD_FILES = tuple(
    rel for rel in OLD_PROSE_GUARD_FILES
    if rel not in ("phases/review/05-state.md",
                   "phases/review/50-fix-loop.md"))
IN_REPO_PATH = "src/a.txt"

# Marker names, one per planted module.
SITECUSTOMIZE_RAN = "SITECUSTOMIZE_RAN"
USERCUSTOMIZE_PATH_RAN = "USERCUSTOMIZE_PATH_RAN"
USERCUSTOMIZE_SITE_RAN = "USERCUSTOMIZE_SITE_RAN"
MAIN_RAN = "MAIN_RAN"

HOOK_REL = "hooks/hooks.json"


def materialize_v215(case):
    """Every V215_FILES entry as committed at d5acc19, written as raw bytes
    under a fresh temp plugin root (removed when `case` ends) -> root."""
    root = tsbp._temp_dir(case, "v215-helper-")
    for rel in V215_FILES:
        data = tsbp._git_show(V215_COMMIT + ":" + V215_PREFIX + rel)
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
    return root


def _old_text(root, rel):
    with open(os.path.join(root, rel), encoding="utf-8") as fh:
        return fh.read()


def old_fence(root, rel, needle):
    """The one Bash fence of the 2.15.0 `rel` holding `needle`, exactly as
    extracted (indentation included)."""
    bodies = [b for _, b in tccv.bash_fences(_old_text(root, rel))
              if needle in b]
    if len(bodies) != 1:
        raise AssertionError("2.15.0 %s: %d Bash fences hold %r (want 1)"
                             % (rel, len(bodies), needle))
    return bodies[0]


def fence_lines(text):
    """{1-based line number: opening line number} for every line inside a
    Bash fence of `text` (the fence rule of test_cross_call_vars)."""
    inside = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        is_bash = bool(tccv.FENCE_OPEN.match(line))
        if is_bash or tccv._ANY_FENCE_OPEN.match(line):
            opened_at = i + 1
            close = re.compile(r"^[ \t]*`{%d}$" % tccv._ticks(line))
            i += 1
            while i < len(lines) and not close.match(lines[i]):
                if is_bash:
                    inside[i + 1] = opened_at
                i += 1
            i += 1
            continue
        i += 1
    return inside


def _any_fence_lines(text):
    """Line numbers (1-based) of every fence line, any language, openers and
    closers included."""
    found = set()
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if tccv._ANY_FENCE_OPEN.match(lines[i]):
            close = re.compile(r"^[ \t]*`{%d}$" % tccv._ticks(lines[i]))
            found.add(i + 1)
            i += 1
            while i < len(lines) and not close.match(lines[i]):
                found.add(i + 1)
                i += 1
            found.add(i + 1)
            i += 1
            continue
        i += 1
    return found


_SPAN = re.compile(r"`([^`\n]+)`")


def inline_spans(text):
    """[(line number, span text)] for every single-backtick inline-code span
    outside the fences of `text`."""
    fenced = _any_fence_lines(text)
    spans = []
    for number, line in enumerate(text.splitlines(), 1):
        if number in fenced:
            continue
        spans += [(number, m.group(1)) for m in _SPAN.finditer(line)]
    return spans


def old_prose_command(root, rel, needle):
    """The one backticked inline-code span of the 2.15.0 `rel` holding
    `needle` (the prose guard commands are not fenced)."""
    found = [s for _, s in inline_spans(_old_text(root, rel)) if needle in s]
    if len(found) != 1:
        raise AssertionError("2.15.0 %s: %d inline spans hold %r (want 1)"
                             % (rel, len(found), needle))
    return found[0]


def _planted_source(marker_path):
    return "open(%r, 'w').close()\n" % marker_path


def _user_site(home):
    """The user-site folder of the `python3` on PATH for HOME=`home`."""
    proc = subprocess.run(
        ["python3", "-c", "import site; print(site.getusersitepackages())"],
        cwd=home, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                       "HOME": home},
        capture_output=True, text=True, timeout=CALL_TIMEOUT)
    if proc.returncode != 0 or not proc.stdout.strip():
        raise AssertionError("cannot read the user-site folder: %s"
                             % proc.stderr)
    return proc.stdout.strip()


class PlantedRepo(object):
    """A git repo two levels below a case-owned temp dir, holding planted
    `sitecustomize.py`, `usercustomize.py` and `__main__.py`, plus a fake HOME
    whose user-site folder holds a second `usercustomize.py`. Each planted
    module only creates an empty marker file in `marker_dir`."""

    def __init__(self, case):
        base = tsbp._temp_dir(case, "helper-planted-")
        work = os.path.join(base, "c")
        os.makedirs(work)
        self.repo = gitfixture.make_repo(work)
        self.marker_dir = os.path.join(base, "markers")
        self.home = os.path.join(base, "home")
        self.tmpdir = os.path.join(base, "tmp")
        for path in (self.marker_dir, self.home, self.tmpdir):
            os.makedirs(path)
        self.user_site = _user_site(self.home)
        os.makedirs(self.user_site)
        planted = ((self.repo, "sitecustomize.py", SITECUSTOMIZE_RAN),
                   (self.repo, "usercustomize.py", USERCUSTOMIZE_PATH_RAN),
                   (self.repo, "__main__.py", MAIN_RAN),
                   (self.user_site, "usercustomize.py",
                    USERCUSTOMIZE_SITE_RAN))
        for folder, name, marker in planted:
            with open(os.path.join(folder, name), "w",
                      encoding="utf-8") as fh:
                fh.write(_planted_source(
                    os.path.join(self.marker_dir, marker)))
        gitfixture.write(self.repo, IN_REPO_PATH, "a\n")
        gitfixture.git(self.repo, "add", "-A")
        gitfixture.git(self.repo, "commit", "-qm", "planted")

    def seen(self):
        """The sorted names of the markers created so far."""
        return sorted(os.listdir(self.marker_dir))

    def reset(self):
        for name in os.listdir(self.marker_dir):
            os.remove(os.path.join(self.marker_dir, name))

    def env(self, extra=None):
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
               "HOME": self.home, "PYTHONPATH": ".",
               "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
               "TMPDIR": self.tmpdir}
        env.update(extra or {})
        return env


def run_in(shell, script, cwd, env):
    """`script` on stdin of `shell` (zsh with -f, so no startup file runs)
    -> (rc, stdout, stderr) as text."""
    argv = [shell, "-f", "-s"] if shell == ZSH else [shell, "-s"]
    proc = subprocess.run(argv, input=(script + "\n").encode(), cwd=cwd,
                          env=env, capture_output=True, timeout=CALL_TIMEOUT)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


def hook_argvs(hooks_json_path, root):
    """One argv per PreToolUse hook entry of `hooks_json_path`, in order, as
    Claude Code spawns them: `${CLAUDE_PLUGIN_ROOT}` replaced by `root` in
    each argument (exec form: no shell)."""
    with open(hooks_json_path, encoding="utf-8") as fh:
        hooks = json.load(fh)["hooks"]["PreToolUse"][0]["hooks"]
    return [[hook["command"]] + [a.replace("${CLAUDE_PLUGIN_ROOT}", root)
                                 for a in hook.get("args", [])]
            for hook in hooks]


def hook_argv(hooks_json_path, root):
    """The argv of the first PreToolUse hook entry (`hook_argvs()[0]`)."""
    return hook_argvs(hooks_json_path, root)[0]


def spawn_hook(argv, payload, cwd, env):
    """Run `argv` with `payload` (a dict or JSON text) on stdin, no shell
    -> (rc, stdout, stderr) as text."""
    if not isinstance(payload, str):
        payload = json.dumps(payload)
    proc = subprocess.run(argv, input=payload.encode(), cwd=cwd, env=env,
                          capture_output=True, timeout=10)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


def with_flags(text, call):
    """`text` with ` -E -s` inserted after `python3` in its one `call`."""
    if text.count(call) != 1:
        raise AssertionError("want exactly one %r" % call)
    return text.replace(call, call.replace("python3", "python3 -E -s", 1), 1)


class Repro999_43(unittest.TestCase):
    """999.43 on the literal 2.15.0 command forms. These run only old code,
    so they pass before and after the repair."""

    def setUp(self):
        self.old_root = materialize_v215(self)

    def test_materializer_is_literal_d5acc19(self):
        self.assertEqual(len(V215_SCRIPTS), V215_SCRIPT_COUNT)
        self.assertEqual(len(V215_FILES), len(V215_INSTRUCTIONS) + 34)
        env = tsbp.clean_env()
        compared = 0
        for rel in V215_FILES:
            with self.subTest(rel=rel):
                old = subprocess.run(
                    ["git", "rev-parse", V215_COMMIT + ":" + V215_PREFIX + rel],
                    cwd=SCRIPTS_DIR, env=env, capture_output=True, text=True,
                    stdin=subprocess.DEVNULL, timeout=CALL_TIMEOUT)
                self.assertEqual(old.returncode, 0, old.stderr)
                now = subprocess.run(
                    ["git", "hash-object", "--no-filters",
                     os.path.join(self.old_root, rel)],
                    cwd=SCRIPTS_DIR, env=env, capture_output=True, text=True,
                    stdin=subprocess.DEVNULL, timeout=CALL_TIMEOUT)
                self.assertEqual(now.returncode, 0, now.stderr)
                self.assertEqual(now.stdout.strip(), old.stdout.strip())
                compared += 1
        self.assertGreaterEqual(compared, 47)

    def test_repro_r1_statepath_fence_runs_sitecustomize(self):
        fence = old_fence(self.old_root, "phases/review/05-state-all.md",
                          OLD_STATEPATH)
        for shell in SHELLS:
            with self.subTest(shell=shell):
                planted = PlantedRepo(self)
                env = planted.env({"VC_ROOT": self.old_root})
                rc, out, err = run_in(shell, fence, planted.repo, env)
                self.assertEqual(rc, 0, err)
                self.assertIn("STATE_FILE=", out)
                self.assertIn(SITECUSTOMIZE_RAN, planted.seen())

    def test_control_c1_statepath_fence_with_flags_runs_nothing(self):
        fence = with_flags(
            old_fence(self.old_root, "phases/review/05-state-all.md",
                      OLD_STATEPATH), OLD_STATEPATH_CALL)
        for shell in SHELLS:
            with self.subTest(shell=shell):
                planted = PlantedRepo(self)
                env = planted.env({"VC_ROOT": self.old_root})
                rc, out, err = run_in(shell, fence, planted.repo, env)
                self.assertEqual(rc, 0, err)
                self.assertIn("STATE_FILE=", out)
                self.assertEqual(planted.seen(), [])

    def test_repro_r2_empty_score_path_runs_main(self):
        fence = old_fence(self.old_root, "phases/review/30-collect-score.md",
                          OLD_SCORE_LINE)
        script = (fence + "\nprintf 'SCORE_EXIT=%s\\nSCORED_EMPTY=%s\\n' "
                  "\"$SCORE_EXIT\" \"$([ -z \"$SCORED\" ] && echo yes "
                  "|| echo no)\"")
        for shell in SHELLS:
            with self.subTest(shell=shell):
                planted = PlantedRepo(self)
                env = planted.env({"SCORE_PY": "",
                                   "FINDINGS_ENVELOPE_JSON": "{}"})
                rc, out, err = run_in(shell, script, planted.repo, env)
                self.assertEqual(rc, 0, err)
                self.assertIn(MAIN_RAN, planted.seen())
                self.assertIn("SCORE_EXIT=0\n", out)
                self.assertIn("SCORED_EMPTY=yes\n", out)
                # Control: the real scorer path never reaches __main__.py.
                planted.reset()
                env["SCORE_PY"] = os.path.join(self.old_root, "scripts",
                                               "score.py")
                run_in(shell, script, planted.repo, env)
                self.assertNotIn(MAIN_RAN, planted.seen())

    def test_repro_r3_empty_guard_path_approves(self):
        for rel in OLD_PROSE_GUARD_FILES:
            command = old_prose_command(self.old_root, rel, OLD_GUARD_PROSE)
            if "<file>" in command:
                command = tccv.substitute(command, [("<file>", IN_REPO_PATH)])
            script = command + '\necho "GUARD_RC=$?"'
            for shell in SHELLS:
                with self.subTest(rel=rel, shell=shell):
                    planted = PlantedRepo(self)
                    env = planted.env({"GUARD_PY": "", "ROOT": planted.repo,
                                       "CANDIDATE": IN_REPO_PATH,
                                       "CODEX_FILE": IN_REPO_PATH})
                    rc, out, err = run_in(shell, script, planted.repo, env)
                    self.assertIn(MAIN_RAN, planted.seen())
                    self.assertIn("GUARD_RC=0\n", out, err)
                    # Control: the real guard approves the same path and
                    # runs nothing from the repo.
                    planted.reset()
                    env["GUARD_PY"] = os.path.join(self.old_root, "scripts",
                                                   "guard.py")
                    rc, out, err = run_in(shell, script, planted.repo, env)
                    self.assertNotIn(MAIN_RAN, planted.seen())
                    self.assertIn("GUARD_RC=0\n", out, err)

    def _guard_fences(self):
        """[(name, fence text, extra env)] for the old fenced guard calls
        that read `$GUARD_PY` from the environment."""
        fill = [("<path-1>", IN_REPO_PATH), ("<path-2>", IN_REPO_PATH),
                ("<sibling-path>", IN_REPO_PATH)]

        def filled(body):
            return tccv.substitute(body, [(t, v) for t, v in fill if t in body])

        return [
            ("00-scope", old_fence(self.old_root, "phases/review/00-scope.md",
                                   OLD_GUARD_SCOPE),
             {"PHASE_DIR": ".planning/phases/01-x"}),
            ("00-scope-all", old_fence(self.old_root,
                                       "phases/review/00-scope-all.md",
                                       OLD_GUARD_SCOPE_ALL),
             {"NARROW": IN_REPO_PATH}),
            ("fix-sibling", filled(old_fence(self.old_root, "agents/fix.md",
                                             OLD_GUARD_FIX_SIBLING)), {}),
        ]

    def test_repro_r3b_directory_guard_path_passes_the_dash_n_check(self):
        for name, fence, extra in self._guard_fences():
            for shell in SHELLS:
                with self.subTest(site=name, shell=shell):
                    planted = PlantedRepo(self)
                    env = planted.env(dict(extra, GUARD_PY=planted.repo))
                    rc, out, err = run_in(shell, fence, planted.repo, env)
                    self.assertEqual(rc, 0, err)
                    self.assertIn(MAIN_RAN, planted.seen())
                    self.assertNotIn("refus", out + err)
                    # Control: `[ -n ]` does catch an empty path.
                    planted.reset()
                    env["GUARD_PY"] = ""
                    rc, out, err = run_in(shell, fence, planted.repo, env)
                    self.assertEqual(planted.seen(), [])
                    self.assertIn("refus", out + err)

    def test_fix_step0_fence_rebinds_guard_with_dash_f(self):
        # agents/fix.md step 0 binds GUARD_PY inside the same fence with
        # `[ -f ]`, so neither an inherited GUARD_PY nor a plugin root whose
        # scripts/guard.py is a directory reaches python3 there.
        fence = tccv.substitute(
            old_fence(self.old_root, "agents/fix.md", OLD_GUARD_FIX_STEP0),
            [("<path-1>", IN_REPO_PATH), ("<path-2>", IN_REPO_PATH)])
        for shell in SHELLS:
            with self.subTest(shell=shell):
                planted = PlantedRepo(self)
                fake_root = os.path.join(os.path.dirname(planted.tmpdir),
                                         "fake-root")
                guard_dir = os.path.join(fake_root, "scripts", "guard.py")
                os.makedirs(guard_dir)
                with open(os.path.join(guard_dir, "__main__.py"), "w",
                          encoding="utf-8") as fh:
                    fh.write(_planted_source(
                        os.path.join(planted.marker_dir, MAIN_RAN)))
                env = planted.env({"CLAUDE_PLUGIN_ROOT": fake_root,
                                   "GUARD_PY": planted.repo})
                rc, out, err = run_in(shell, fence, planted.repo, env)
                self.assertEqual(planted.seen(), [])
                self.assertIn("step 0 refused", err)
                # Control: the real plugin root approves and runs no marker.
                env["CLAUDE_PLUGIN_ROOT"] = self.old_root
                rc, out, err = run_in(shell, fence, planted.repo, env)
                self.assertNotIn("step 0 refused", err)
                self.assertNotIn(MAIN_RAN, planted.seen())

    def _hook_payload(self, planted):
        return tgg._payload(None, command="git status", cwd=planted.repo)

    def test_repro_r4_hook_argv_runs_sitecustomize(self):
        # The hook is spawned without a shell (exec form), so there is no
        # shell axis here.
        planted = PlantedRepo(self)
        argv = hook_argv(os.path.join(self.old_root, HOOK_REL), self.old_root)
        self.assertEqual(argv[0], "python3")
        rc, out, err = spawn_hook(argv, self._hook_payload(planted),
                                  planted.repo, planted.env())
        self.assertEqual(rc, 0, err)
        self.assertIn(SITECUSTOMIZE_RAN, planted.seen())

    def test_control_c1_hook_argv_with_flags_runs_nothing(self):
        planted = PlantedRepo(self)
        argv = hook_argv(os.path.join(self.old_root, HOOK_REL), self.old_root)
        argv = argv[:1] + ["-E", "-s"] + argv[1:]
        rc, out, err = spawn_hook(argv, self._hook_payload(planted),
                                  planted.repo, planted.env())
        self.assertEqual(rc, 0, err)
        self.assertEqual(planted.seen(), [])

    def test_repro_r5_hook_missing_script_message_is_pythons(self):
        planted = PlantedRepo(self)
        argv = hook_argv(os.path.join(self.old_root, HOOK_REL), "")
        rc, out, err = spawn_hook(argv, self._hook_payload(planted),
                                  planted.repo, planted.env())
        self.assertEqual(rc, 2, err)
        self.assertIn(OLD_HOOK_MISSING, err)
        self.assertIn("/scripts/gitguard.py", err)
        self.assertNotIn("vibe-check@thejuran", err)
        self.assertNotIn("separate terminal", err)

    def test_old_config_empty_arm_prints_nothing(self):
        fence = old_fence(self.old_root, "phases/review/06-config.md",
                          OLD_CONFIG_LINE)
        for shell in SHELLS:
            with self.subTest(shell=shell):
                planted = PlantedRepo(self)
                env = planted.env({"CONFIG_PY": "", "ARGUMENTS": ""})
                rc, out, err = run_in(shell, fence, planted.repo, env)
                self.assertEqual(rc, 0, err)
                self.assertNotIn("config.py", out + err)
                # Control: a missing reader path does print a line naming
                # config.py, so the check above can see one.
                env["CONFIG_PY"] = os.path.join(self.old_root, "absent",
                                                "config.py")
                rc, out, err = run_in(shell, fence, planted.repo, env)
                self.assertIn("config.py", out + err)

    def test_user_site_marker_is_reachable_on_this_interpreter(self):
        # Without it, a mutant that drops only `-s` would go unseen.
        planted = PlantedRepo(self)
        script = os.path.join(self.old_root, "scripts", "statepath.py")
        for flags, want in ((["-E"], True), (["-E", "-s"], False)):
            with self.subTest(flags=flags):
                planted.reset()
                subprocess.run(["python3"] + flags + [script],
                               input=b"{}", cwd=planted.repo,
                               env=planted.env(), capture_output=True,
                               timeout=CALL_TIMEOUT)
                self.assertEqual(USERCUSTOMIZE_SITE_RAN in planted.seen(),
                                 want, planted.seen())


class InterpreterFacts(unittest.TestCase):
    """What interpreter flags can and cannot do about an empty operand."""

    def _run(self, planted, argv):
        return subprocess.run(argv, cwd=planted.repo, env=planted.env(),
                              capture_output=True, text=True,
                              timeout=CALL_TIMEOUT)

    def test_control_c2_flags_do_not_stop_an_empty_operand(self):
        planted = PlantedRepo(self)
        forms = [["-E", "-s"], ["-I"]]
        modern = self._run(planted, ["python3", "-c", "import sys; "
                                     "sys.exit(sys.version_info < (3, 11))"])
        if modern.returncode == 0:
            forms.append(["-P"])
        for flags in forms:
            with self.subTest(flags=flags):
                planted.reset()
                self._run(planted, ["python3"] + flags + [""])
                self.assertIn(MAIN_RAN, planted.seen())

    def test_missing_script_message_names_the_script(self):
        # Match on the message and the script path, never on the
        # interpreter path that prefixes it (macOS prints the framework
        # binary there).
        planted = PlantedRepo(self)
        missing = os.path.join(planted.tmpdir, "scripts", "gone.py")
        proc = self._run(planted, ["python3", "-E", "-s", missing])
        self.assertEqual(proc.returncode, 2)
        self.assertIn(OLD_HOOK_MISSING, proc.stderr)
        self.assertIn(missing, proc.stderr)
        self.assertEqual(planted.seen(), [])

    def test_control_env_encoding_override_is_ignored_under_the_flags(self):
        # The one environment difference the flags bring besides the startup
        # code: `-E` drops a user-set PYTHONIOENCODING (and PYTHONUTF8).
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
               "PYTHONIOENCODING": "latin-1"}
        probe = "import sys; print(sys.stdout.encoding)"
        plain = subprocess.run(["python3", "-c", probe], env=env,
                               capture_output=True, text=True,
                               timeout=CALL_TIMEOUT)
        flagged = subprocess.run(["python3", "-E", "-s", "-c", probe],
                                 env=env, capture_output=True, text=True,
                                 timeout=CALL_TIMEOUT)
        latin = codecs.lookup("latin-1").name
        self.assertEqual(codecs.lookup(plain.stdout.strip()).name, latin)
        self.assertNotEqual(codecs.lookup(flagged.stdout.strip()).name, latin)


# --------------------------------------------------------------------------- #
# The invocation inventory.
# --------------------------------------------------------------------------- #

# Folders that hold records (past results, design notes) rather than
# instructions the model runs. Exempt by name only.
RECORD_DIRS = ("docs",)

Call = namedtuple("Call", "rel line interpreter options operand kind unit")

# A command word `python`, `python3` or `python3.N`, optionally behind an
# absolute directory, followed by a blank or a backslash-newline. The
# prefix rule is the one test_inline_python_isolated uses.
_PY_WORD = re.compile(
    r"(?<![\w.$/-])((?:/[\w.+-]+)*/)?(python(?:3(?:\.\d+)?)?)"
    r"(?=[ \t]|\\\n)")
_PY_NAME = re.compile(r"python(?:3(?:\.\d+)?)?")
_GAP = re.compile(r"(?:[ \t]|\\\n)+")
_WORD = re.compile(r'"[^"\n]*"|\'[^\'\n]*\'|[^\s;|&()<>`"\']+')
_LETTERS = re.compile(r"-[A-Za-z]+")
_POSITIONAL = re.compile(r"\$\{?(\d)\}?")
_VC_SCRIPT = re.compile(r"\$VC_ROOT/scripts/([A-Za-z0-9_]+\.py)")
BOUND_VARS = ("$GUARD_PY", "$CONFIG_PY", "$SCORE_PY")
HOOK_OPERAND = "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"
# The second hook entry (D-15, D-19): `gitguard_entry.py check`.
HOOK_ENTRY_OPERAND = "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard_entry.py"
TARGETS = ("VC_ROOT", "GUARD_PY", "CONFIG_PY", "SCORE_PY", "HOOK", "OTHER")
VALUE_OPTIONS = ("-X", "-W")


def _words(text, pos):
    """(word, end) for each shell word after `pos`, crossing blanks and
    backslash-newlines; stops at a line end or a shell operator."""
    while True:
        gap = _GAP.match(text, pos)
        if not gap:
            return
        word = _WORD.match(text, gap.end())
        if not word:
            return
        yield word.group(0), word.end()
        pos = word.end()


def _unquote(word):
    if len(word) >= 2 and word[0] == word[-1] and word[0] in "\"'":
        return word[1:-1]
    return word


def _parse_call(text, pos, positional=False):
    """(options, operand) when the words after a command word at `pos` make
    a script call, else None. An inline program (`-c`, `-m`, a lone `-`) is
    not a script call."""
    options = []
    words = _words(text, pos)
    for word, _ in words:
        if word.startswith("-"):
            if not _LETTERS.fullmatch(word):
                return None
            if "c" in word[1:] or "m" in word[1:]:
                return None
            options.append(word)
            if word in VALUE_OPTIONS:
                value = next(words, None)
                if value is None:
                    return None
                options.append(value[0])
            continue
        operand = _unquote(word)
        if (operand.endswith(".py") or operand in BOUND_VARS
                or (positional and _POSITIONAL.fullmatch(operand))):
            return tuple(options), operand
        return None
    return None


def _scan(text, positional=False):
    """[(match, options, operand)] for every script call in `text`."""
    found = []
    for m in _PY_WORD.finditer(text):
        parsed = _parse_call(text, m.end(), positional)
        if parsed:
            found.append((m, parsed[0], parsed[1]))
    return found


def _span_at(line_text, column):
    """The backticked inline-code span of `line_text` covering `column`, or
    the whole line when none does."""
    for m in _SPAN.finditer(line_text):
        if m.start() < column < m.end():
            return m.group(1)
    return line_text


def helper_calls(text, rel):
    """One Call per script invocation in the Markdown text of `rel`."""
    fenced = fence_lines(text)
    bodies = dict(tccv.bash_fences(text))
    lines = text.splitlines()
    calls = []
    for m, options, operand in _scan(text):
        line = text.count("\n", 0, m.start()) + 1
        if line in fenced:
            kind, unit = "fence", bodies[fenced[line]]
        else:
            column = m.start() - (text.rfind("\n", 0, m.start()) + 1)
            kind, unit = "prose", _span_at(lines[line - 1], column)
        calls.append(Call(rel, line, (m.group(1) or "") + m.group(2),
                          options, operand, kind, unit))
    return calls


def hook_python_calls(text):
    """`hook_python_call` for every entry of hooks.PreToolUse[0], in order."""
    count = len(json.loads(text)["hooks"]["PreToolUse"][0]["hooks"])
    return [hook_python_call(text, index) for index in range(count)]


def hook_python_call(text, index=0):
    """The one Python call of hooks.PreToolUse[0].hooks[index] in the hooks.json
    `text`, for the exec form (`command` is the interpreter, the operand is
    the first non-option argument) and for a shell wrapper (`command` `sh`,
    `args[0]` `-c`, the call inside `args[1]`, a `"$N"` operand resolved to
    the argument the shell binds to `$N`, `args[2 + N]`)."""
    hook = json.loads(text)["hooks"]["PreToolUse"][0]["hooks"][index]
    command, args = hook["command"], list(hook.get("args", []))
    line = text[:text.index('"command"')].count("\n") + 1
    if _PY_NAME.fullmatch(os.path.basename(command)):
        options, rest = [], list(args)
        while rest and rest[0].startswith("-"):
            option = rest.pop(0)
            options.append(option)
            if option in VALUE_OPTIONS and rest:
                options.append(rest.pop(0))  # `-X utf8`: the value too
        operand = rest[0] if rest else ""
        return Call(HOOK_REL, line, command, tuple(options), operand, "hook",
                    text)
    if os.path.basename(command) in ("sh", "bash") and args[:1] == ["-c"]:
        found = _scan(args[1], positional=True)
        if len(found) != 1:
            raise AssertionError("hook shell text holds %d Python calls "
                                 "(want 1): %r" % (len(found), args[1]))
        m, options, operand = found[0]
        positional = _POSITIONAL.fullmatch(operand)
        if positional:
            index = 2 + int(positional.group(1))
            operand = args[index] if index < len(args) else ""
        return Call(HOOK_REL, line, (m.group(1) or "") + m.group(2), options,
                    operand, "hook", text)
    raise AssertionError("unrecognised hook shape: %r" % command)


def instruction_files():
    """tipi.instruction_files() without the record folders."""
    return [rel for rel in tipi.instruction_files()
            if rel.split("/", 1)[0] not in RECORD_DIRS]


def calls_in(texts):
    """Every Call in {rel: text}: hooks.json through the hook reader, every
    other file through the Markdown finder."""
    calls = []
    for rel in sorted(texts):
        if rel == HOOK_REL:
            calls.append(hook_python_call(texts[rel]))
        calls += helper_calls(texts[rel], rel)
    return calls


def all_calls():
    """Every helper and hook invocation in the live instruction files."""
    texts = {}
    for rel in instruction_files():
        texts[rel] = tccv.read_rel(rel)
    return calls_in(texts)


def v215_instruction_texts():
    """{rel: text} of every instruction file at d5acc19, by the same walk
    rules (no scripts/, no record folders)."""
    listing = _git_text("ls-tree", "-r", "--full-tree", "--name-only",
                        V215_COMMIT, V215_PREFIX)
    texts = {}
    for path in listing.splitlines():
        rel = path[len(V215_PREFIX):]
        top = rel.split("/", 1)[0]
        if top == "scripts" or top in RECORD_DIRS:
            continue
        if not rel.endswith((".md", ".json", ".txt", ".sh", ".toml", ".yml",
                             ".yaml")):
            continue
        texts[rel] = tsbp._git_show(V215_COMMIT + ":" + path).decode("utf-8")
    return texts


def target_class(operand):
    if _VC_SCRIPT.fullmatch(operand):
        return "VC_ROOT"
    if operand in BOUND_VARS:
        return operand[1:]
    if operand in (HOOK_OPERAND, HOOK_ENTRY_OPERAND):
        return "HOOK"
    return "OTHER"


def target_name(call):
    """The script basename of a `$VC_ROOT` call, else the operand itself."""
    m = _VC_SCRIPT.fullmatch(call.operand)
    return m.group(1) if m else call.operand


def flag_problems(calls):
    """One line per call that is not safe to start: options lacking `E` or
    `s`, or holding `I` or `P` (isolated mode drops the script's own folder
    from the import path, which codex_translate.py and worktree_snap.py
    need), or a relative operand, or an unrecognised operand shape."""
    problems = []
    for call in calls:
        letters = "".join(o[1:] for o in call.options if _LETTERS.fullmatch(o))
        why = []
        if "E" not in letters:
            why.append("lacks -E")
        if "s" not in letters:
            why.append("lacks -s")
        if "I" in letters or "P" in letters:
            why.append("isolated mode breaks sibling imports")
        if not call.operand.startswith(("/", "$")):
            why.append("relative operand")
        if target_class(call.operand) == "OTHER":
            why.append("unrecognised operand")
        if why:
            problems.append("%s:%d: %s %s %s: %s"
                            % (call.rel, call.line, call.interpreter,
                               " ".join(call.options), call.operand,
                               ", ".join(why)))
    return problems


# Today's script invocations by file, regenerated by the finder. A new,
# moved or removed call must change a number here.
EXPECTED_COUNTS = {
    "agents/codex-adversarial.md": 1,
    "agents/fix.md": 9,
    "hooks/hooks.json": 1,
    "phases/deep-review/01d-coverage.md": 2,
    "phases/deep-review/2c-codex-kickoff.md": 2,
    "phases/deep-review/30-codex-collect.md": 1,
    "phases/review/00-scope-all.md": 3,
    "phases/review/00-scope.md": 8,
    "phases/review/02-chunk-plan.md": 1,
    "phases/review/03-estimate-gate.md": 1,
    "phases/review/05-state-all.md": 2,
    "phases/review/05-state.md": 11,
    "phases/review/06-config.md": 2,
    "phases/review/10-triage.md": 2,
    "phases/review/20-dispatch.md": 1,
    "phases/review/30-collect-score.md": 10,
    "phases/review/40-render-all.md": 3,
    "phases/review/40-render.md": 1,
    "phases/review/45-persist.md": 2,
    "phases/review/50-fix-loop.md": 20,
    "phases/shared/90-finalize.md": 13,
}

# The same calls by operand class. OTHER must stay 0.
EXPECTED_TARGETS = {
    "VC_ROOT": 85,
    "GUARD_PY": 7,
    "CONFIG_PY": 2,
    "SCORE_PY": 1,
    "HOOK": 1,
    "OTHER": 0,
}

# The calls the prose tells the model to compose (outside any Bash fence).
EXPECTED_PROSE_CALLS = [
    ("agents/codex-adversarial.md", "$GUARD_PY"),
    ("phases/deep-review/01d-coverage.md", "$GUARD_PY"),
    ("phases/deep-review/2c-codex-kickoff.md", "codex_gate.py"),
    ("phases/review/06-config.md", "$CONFIG_PY"),
    ("phases/review/40-render-all.md", "chunks.py"),
    ("phases/shared/90-finalize.md", "$GUARD_PY"),
    ("phases/shared/90-finalize.md", "finalize_gate.py"),
]

# The hook's exact interpreter options: `-E -s` as every helper, plus
# `-X utf8`. `-E` makes Python ignore PYTHONUTF8, and the hook decodes its
# stdin with the locale codec; under a non-UTF-8 locale (ja_JP.eucJP) a
# non-ASCII command then fails to decode, and gitguard allows the call
# (69-REVIEW CR-01). UTF-8 mode makes the decode independent of the locale.
HOOK_OPTIONS = ("-E", "-s", "-X", "utf8")

# A shell-wrapper hook entry, built here so the reader's second shape is
# proven before any shipped hooks.json uses it.
WRAPPER_TEXT = 'exec python3 -E -s -X utf8 "$1" hook'


def hook_flag_problems(call):
    """flag_problems for the hook call, plus a line when its options are not
    exactly HOOK_OPTIONS (UTF-8 mode is the hook's own requirement)."""
    problems = flag_problems([call])
    if tuple(call.options) != HOOK_OPTIONS:
        problems.append("%s:%d: hook options %r are not %r"
                        % (call.rel, call.line, call.options, HOOK_OPTIONS))
    return problems


def wrapper_hooks_json(shell_text=WRAPPER_TEXT, operand=HOOK_OPERAND):
    entry = {"type": "command", "command": "sh",
             "args": ["-c", shell_text, "vibe-check-gitguard", operand],
             "timeout": 10}
    return json.dumps({"hooks": {"PreToolUse": [
        {"matcher": "Bash", "hooks": [entry]}]}}, indent=2)


class Inventory(unittest.TestCase):
    """Every helper and hook invocation, found by one finder."""

    def test_record_dirs_are_exactly_docs(self):
        self.assertEqual(RECORD_DIRS, ("docs",))
        skipped = set(tipi.instruction_files()) - set(instruction_files())
        self.assertTrue(skipped, "the docs folder holds no file any more")
        for rel in sorted(skipped):
            with self.subTest(rel=rel):
                self.assertTrue(rel.startswith("docs/"), rel)

    def test_counts_match_the_pins(self):
        calls = all_calls()
        self.assertEqual(dict(Counter(c.rel for c in calls)), EXPECTED_COUNTS)
        targets = Counter(target_class(c.operand) for c in calls)
        self.assertEqual({t: targets.get(t, 0) for t in TARGETS},
                         EXPECTED_TARGETS)
        self.assertEqual(sum(EXPECTED_COUNTS.values()),
                         sum(EXPECTED_TARGETS.values()))
        self.assertEqual(EXPECTED_TARGETS["OTHER"], 0)
        self.assertEqual(sorted((c.rel, target_name(c)) for c in calls
                                if c.kind == "prose"),
                         EXPECTED_PROSE_CALLS)

    def test_every_inventoried_script_exists(self):
        shipped = set(os.listdir(SCRIPTS_DIR))
        names = {target_name(c) for c in all_calls()
                 if target_class(c.operand) == "VC_ROOT"}
        self.assertGreater(len(names), 15)
        for name in sorted(names):
            with self.subTest(script=name):
                self.assertIn(name, shipped)
                self.assertFalse(name.startswith("test_"))

    def test_each_call_carries_its_unit(self):
        for call in all_calls():
            with self.subTest(rel=call.rel, line=call.line):
                self.assertIn(call.kind, ("fence", "prose", "hook"))
                self.assertIn(call.interpreter, call.unit)

    def test_the_scan_catches_each_form(self):
        vc = '"$VC_ROOT/scripts/x.py"'
        cases = {
            'python3 ' + vc: (1, 1),
            'python3 -E -s ' + vc: (1, 0),
            'python3 -Es ' + vc: (1, 0),
            'python3 -sE ' + vc: (1, 0),
            'python3 -E ' + vc: (1, 1),
            'python3 -s ' + vc: (1, 1),
            'python3 -I ' + vc: (1, 1),
            'python3 -E -s -P ' + vc: (1, 1),
            'python3 -X utf8 ' + vc: (1, 1),
            'python3 -W ignore -E -s ' + vc: (1, 0),
            'python3 \\\n  ' + vc: (1, 1),
            'python3 -E \\\n  -s ' + vc: (1, 0),
            'python3.12 ' + vc: (1, 1),
            '/usr/bin/python3 ' + vc: (1, 1),
            'python3 scripts/x.py': (1, 1),
            'python3 -E -s scripts/x.py': (1, 1),
            'python3 "$GUARD_PY" --root r': (1, 1),
            'python3 -E -s "$GUARD_PY" --root r': (1, 0),
            'x=$(printf "{}" | python3 "$SCORE_PY")': (1, 1),
            'python3 -E -s /abs/x.py': (1, 1),
            "python3 -I -c 'import json'": (0, 0),
            "python3 -m json.tool": (0, 0),
            "python3 - <<'PY'": (0, 0),
            "x  # python3 … scripts/score.py": (0, 0),
            'mypython3 ' + vc: (0, 0),
            '$python3 x.py': (0, 0),
            "`python3` on the trusted scripts": (0, 0),
        }
        for text, (want_calls, want_problems) in cases.items():
            with self.subTest(text=text):
                calls = helper_calls(text, "f.md")
                self.assertEqual(len(calls), want_calls)
                self.assertEqual(len(flag_problems(calls)), want_problems)

    def test_the_scan_tells_fence_from_prose(self):
        text = ("Run `python3 \"$GUARD_PY\" --root r --path p` first.\n"
                "```bash\nA=1\npython3 \"$VC_ROOT/scripts/x.py\" take\n```\n"
                "```text\npython3 \"$VC_ROOT/scripts/y.py\"\n```\n")
        calls = helper_calls(text, "f.md")
        self.assertEqual([(c.kind, c.line) for c in calls],
                         [("prose", 1), ("fence", 4), ("prose", 7)])
        self.assertEqual(calls[0].unit,
                         'python3 "$GUARD_PY" --root r --path p')
        self.assertEqual(calls[1].unit,
                         'A=1\npython3 "$VC_ROOT/scripts/x.py" take')

    def test_the_finder_sees_every_2_15_0_call_as_unsafe(self):
        calls = calls_in(v215_instruction_texts())
        self.assertGreater(len(calls), 20)
        self.assertEqual(len(flag_problems(calls)), len(calls))
        self.assertEqual(sum(1 for c in calls if c.rel == HOOK_REL), 1)

    def test_hook_reader_handles_both_shapes(self):
        old = hook_python_call(tsbp._git_show(
            V215_COMMIT + ":" + V215_PREFIX + HOOK_REL).decode("utf-8"))
        self.assertEqual(old.options, ())
        self.assertEqual(old.operand, HOOK_OPERAND)
        self.assertEqual(target_class(old.operand), "HOOK")
        self.assertEqual(len(flag_problems([old])), 1)

        wrapped = hook_python_call(wrapper_hooks_json())
        self.assertEqual(wrapped.interpreter, "python3")
        self.assertEqual(wrapped.options, HOOK_OPTIONS)
        self.assertEqual(wrapped.operand, HOOK_OPERAND)
        self.assertEqual(flag_problems([wrapped]), [])
        self.assertEqual(hook_flag_problems(wrapped), [])

        mutants = {
            "no -E": wrapper_hooks_json(WRAPPER_TEXT.replace("-E ", "")),
            "no -s": wrapper_hooks_json(WRAPPER_TEXT.replace("-s ", "")),
            "relative": wrapper_hooks_json(operand="scripts/gitguard.py"),
        }
        for name, text in mutants.items():
            with self.subTest(mutant=name):
                self.assertEqual(len(flag_problems([hook_python_call(text)])),
                                 1)
        # UTF-8 mode is a hook-only option: flag_problems does not ask for
        # it (no helper carries it), hook_flag_problems does.
        no_utf8 = hook_python_call(wrapper_hooks_json(
            WRAPPER_TEXT.replace("-X utf8 ", "")))
        self.assertEqual(no_utf8.options, ("-E", "-s"))
        self.assertEqual(flag_problems([no_utf8]), [])
        self.assertEqual(len(hook_flag_problems(no_utf8)), 1)

    def test_live_hook_carries_the_hook_options(self):
        with open(os.path.join(tccv.PLUGIN_ROOT, HOOK_REL),
                  encoding="utf-8") as fh:
            text = fh.read()
        calls = hook_python_calls(text)
        self.assertEqual(len(calls), 2, "want exactly two hook entries")
        for index, call in enumerate(calls):
            with self.subTest(entry=index):
                self.assertEqual(call.options, HOOK_OPTIONS)
                self.assertEqual(hook_flag_problems(call), [])
        for index in range(len(calls)):
            with self.subTest(mutant_entry=index):
                data = json.loads(text)
                args = data["hooks"]["PreToolUse"][0]["hooks"][index]["args"]
                at = args.index("-X")
                del args[at:at + 2]
                mutant = json.dumps(data)
                self.assertEqual(
                    len(hook_flag_problems(hook_python_call(mutant, index))),
                    1)


# --------------------------------------------------------------------------- #
# Startup flags on every instruction-file call (HELP-01) and the same-call
# refusal of a `$VC_ROOT` call whose root is empty or stale (HELP-02 Tier A).
# --------------------------------------------------------------------------- #

FLAGS = ("-E", "-s")

# A bound-variable operand -> the script the TRUST-01 resolver binds it to.
VARIABLE_SCRIPTS = {"$GUARD_PY": "guard.py", "$CONFIG_PY": "config.py",
                    "$SCORE_PY": "score.py"}


def instruction_calls():
    """Every inventoried call outside the hook file."""
    return [c for c in all_calls() if c.rel != HOOK_REL]


def tier_a_calls():
    """The inventoried instruction-file calls whose operand is a composed
    `$VC_ROOT/scripts/<x>.py` path, fence and prose alike, in inventory
    order. The TierA table takes its rows from here and nowhere else."""
    return [c for c in instruction_calls()
            if c.operand.startswith("$VC_ROOT/")]


def call_source(call):
    """The text of `call` in its instruction file, from the interpreter word
    through the operand word, exactly as written."""
    text = tccv.read_rel(call.rel)
    found = []
    for m, options, operand in _scan(text):
        line = text.count("\n", 0, m.start()) + 1
        if line != call.line or operand != call.operand:
            continue
        words = _words(text, m.end())
        for word, end in words:
            if word.startswith("-"):
                if word in VALUE_OPTIONS:
                    next(words, None)
                continue
            found.append(text[m.start():end])
            break
    if len(found) != 1:
        raise AssertionError("%s:%d: %d calls of %s (want 1)"
                             % (call.rel, call.line, len(found), call.operand))
    return found[0]


def script_of(call):
    """The scripts/ basename a call runs: the `$VC_ROOT` script, or the one
    a bound variable names."""
    if call.operand in VARIABLE_SCRIPTS:
        return VARIABLE_SCRIPTS[call.operand]
    return target_name(call)


def one_call_per_script():
    """{script: the first instruction-file call that runs it}."""
    picked = {}
    for call in instruction_calls():
        picked.setdefault(script_of(call), call)
    return picked


def run_argv(argv, planted):
    proc = subprocess.run(argv, cwd=planted.repo, env=planted.env(),
                          stdin=subprocess.DEVNULL, capture_output=True,
                          timeout=CALL_TIMEOUT)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


def live_script(name):
    return os.path.join(tccv.PLUGIN_ROOT, "scripts", name)


class EveryCallCarriesFlags(unittest.TestCase):
    """The tree-wide lock: no instruction-file call starts Python without
    ` -E -s` (the hook is checked by its own lock in test_gitguard)."""

    def test_every_instruction_call_carries_the_flags(self):
        calls = instruction_calls()
        self.assertEqual(len(calls), sum(EXPECTED_COUNTS.values()) - 1)
        self.assertEqual(flag_problems(calls), [])
        for call in calls:
            with self.subTest(rel=call.rel, line=call.line,
                              operand=call.operand):
                self.assertEqual(call.options, FLAGS)
                self.assertIn("python3 -E -s ", call_source(call))


class TierA(unittest.TestCase):
    """A `$VC_ROOT` call with an empty or stale root refuses in the same
    call: exit 2, one stderr line (Python's own), nothing on stdout, and no
    code from the reviewed repository runs."""

    def test_selector_is_the_table(self):
        rows = tier_a_calls()
        self.assertEqual(len(rows), EXPECTED_TARGETS["VC_ROOT"])
        for call in rows:
            self.assertTrue(call.operand.startswith("$VC_ROOT/scripts/"),
                            call)
        kinds = Counter(c.kind for c in rows)
        self.assertGreater(kinds["prose"], 0)
        self.assertGreater(kinds["fence"], 0)
        # Mutant: a selector that keeps only the fence calls is caught by
        # the count above.
        fence_only = [c for c in rows if c.kind == "fence"]
        self.assertNotEqual(len(fence_only), EXPECTED_TARGETS["VC_ROOT"])

    def _refuses(self, root_value):
        planted = PlantedRepo(self)
        for call in tier_a_calls():
            source = call_source(call)
            for shell in SHELLS:
                with self.subTest(rel=call.rel, line=call.line,
                                  script=target_name(call), shell=shell):
                    planted.reset()
                    rc, out, err = run_in(shell, source, planted.repo,
                                          planted.env({"VC_ROOT":
                                                       root_value}))
                    self.assertEqual(planted.seen(), [], err)
                    self.assertEqual(rc, 2, err)
                    self.assertEqual(out, "")
                    lines = [l for l in err.splitlines() if l.strip()]
                    self.assertEqual(len(lines), 1, err)
                    self.assertIn(OLD_HOOK_MISSING, lines[0])
                    self.assertIn("/scripts/%s" % target_name(call), lines[0])

    def test_empty_root_refuses_in_the_same_call(self):
        self._refuses("")

    def test_stale_root_refuses_in_the_same_call(self):
        stale = os.path.join(tsbp._temp_dir(self, "helper-stale-"), "gone")
        self._refuses(stale)


class Planted(unittest.TestCase):
    """Every script with a call site starts under its site's flags with no
    planted startup code and no import error."""

    def test_no_marker_through_any_script_with_a_call_site(self):
        planted = PlantedRepo(self)
        picked = one_call_per_script()
        expected = ({target_name(c) for c in tier_a_calls()}
                    | set(VARIABLE_SCRIPTS.values()))
        self.assertEqual(set(picked), expected)
        for name, call in sorted(picked.items()):
            with self.subTest(script=name, rel=call.rel, line=call.line):
                planted.reset()
                argv = ([call.interpreter] + list(call.options)
                        + [live_script(name)])
                rc, out, err = run_argv(argv, planted)
                self.assertEqual(planted.seen(), [], err)
                self.assertNotIn("ModuleNotFoundError", err)
                self.assertNotIn("ImportError", err)


def git_fixture(base):
    """A fresh repo at `<base>/w/repo` with two fixed-date commits (src/a.py
    `a` then `a b`) and `.turingmind/state/s.json` = `{}`; the same bytes and
    commit ids on every call -> repo path."""
    work = os.path.join(base, "w")
    shutil.rmtree(work, ignore_errors=True)
    repo = os.path.join(work, "repo")
    os.makedirs(os.path.join(repo, "src"))
    env = dict(tsbp.clean_env(), GIT_AUTHOR_DATE="2026-01-01T00:00:00Z",
               GIT_COMMITTER_DATE="2026-01-01T00:00:00Z")

    def git(*args):
        subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t",
                        "-c", "commit.gpgsign=false"] + list(args),
                       cwd=repo, env=env, check=True, capture_output=True,
                       timeout=CALL_TIMEOUT)

    git("init", "-q", "-b", "main")
    for body, message in (("a\n", "one"), ("a\nb\n", "two")):
        with open(os.path.join(repo, "src", "a.py"), "w",
                  encoding="utf-8") as fh:
            fh.write(body)
        git("add", "-A")
        git("commit", "-qm", message)
    os.makedirs(os.path.join(repo, ".turingmind", "state"))
    with open(os.path.join(repo, ".turingmind", "state", "s.json"), "w",
              encoding="utf-8") as fh:
        fh.write("{}\n")
    return os.path.realpath(repo)


class Sibling(unittest.TestCase):
    """The two scripts that import a sibling through `sys.path[0]`
    (worktree_snap.py, codex_translate.py) and the statepath fence still
    work through their real fences."""

    def _env(self, base):
        home = os.path.join(base, "home")
        tmp = os.path.join(base, "tmp")
        for path in (home, tmp):
            os.makedirs(path, exist_ok=True)
        return {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "HOME": home, "TMPDIR": tmp, "VC_ROOT": tccv.PLUGIN_ROOT,
                "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

    def _live_fence(self, rel, keep, drop=()):
        bodies = [b for _, b in tccv.bash_fences(tccv.read_rel(rel))
                  if keep in b and not any(d in b for d in drop)]
        self.assertEqual(len(bodies), 1, (rel, keep))
        return bodies[0]

    def test_real_fences_still_work(self):
        base = tsbp._temp_dir(self, "helper-sibling-")
        repo = git_fixture(base)
        env = self._env(base)
        snap = self._live_fence("phases/review/00-scope.md",
                                'worktree_snap.py" take --root "$GREPO"',
                                ("--pr-head", "--range"))
        state = tccv.substitute(
            self._live_fence("phases/review/05-state-all.md",
                             'scripts/statepath.py"'),
            [("<narrow>", "")])
        codex_dir = os.path.join(base, "codex")
        os.makedirs(codex_dir)
        with open(os.path.join(codex_dir, "payload.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(CODEX_PAYLOAD, fh)
        codex = tccv.substitute(
            self._live_fence("phases/deep-review/30-codex-collect.md",
                             'scripts/codex_translate.py"'),
            [("<printed in Phase 2c step 3>", codex_dir),
             ("<the Phase-0 range arguments>", "HEAD~1 HEAD")])
        for shell in SHELLS:
            with self.subTest(fence="worktree_snap take", shell=shell):
                rc, out, err = run_in(shell, snap, repo, env)
                self.assertEqual(rc, 0, err)
                self.assertRegex(out, r"(?m)^REVIEWED_SNAPSHOT=[0-9a-f]{32}$")
                self.assertNotIn("ModuleNotFoundError", err)
            with self.subTest(fence="statepath", shell=shell):
                rc, out, err = run_in(shell, state, repo, env)
                self.assertEqual(rc, 0, err)
                self.assertRegex(out, r"(?m)^STATE_FILE=\.turingmind/state/"
                                      r"format-53/by-mode/all/[0-9a-f]{12}"
                                      r"\.json$")
            with self.subTest(fence="codex_translate", shell=shell):
                rc, out, err = run_in(shell, codex, repo, env)
                self.assertEqual(rc, 0, err)
                self.assertNotIn("ModuleNotFoundError", err)
                self.assertIn('"agent": "codex-adversarial"', out)
                self.assertNotIn("__CODEX_UNTRANSLATABLE__", out)


# The two scripts that need their own folder as sys.path[0].
SIBLING_IMPORTERS = ("worktree_snap.py", "codex_translate.py")


def _without(options, *letters):
    return [o for o in options if o not in ["-" + l for l in letters]]


class FlagMutants(unittest.TestCase):
    """Each flag earns its place, and `-I` is not a substitute."""

    def _each_call(self, change, check):
        planted = PlantedRepo(self)
        for name, call in sorted(one_call_per_script().items()):
            with self.subTest(script=name, rel=call.rel, line=call.line):
                planted.reset()
                argv = ([call.interpreter] + change(list(call.options))
                        + [live_script(name)])
                check(name, run_argv(argv, planted), planted)

    def test_mutant_without_dash_capital_e(self):
        def check(name, result, planted):
            self.assertIn(SITECUSTOMIZE_RAN, planted.seen())
        self._each_call(lambda o: _without(o, "E"), check)

    def test_mutant_without_dash_s(self):
        def check(name, result, planted):
            self.assertIn(USERCUSTOMIZE_SITE_RAN, planted.seen())
        self._each_call(lambda o: _without(o, "s"), check)

    def test_mutant_dash_capital_i(self):
        # Isolated mode leaves the script's folder out of sys.path on every
        # Python 3 version (observed on 3.9.6 and 3.14), so the two scripts
        # that import a sibling through sys.path[0] fail to start.
        picked = one_call_per_script()
        planted = PlantedRepo(self)
        for name in SIBLING_IMPORTERS:
            call = picked[name]
            with self.subTest(script=name):
                argv = ([call.interpreter, "-I"]
                        + _without(call.options, "E", "s")
                        + [live_script(name)])
                rc, out, err = run_argv(argv, planted)
                self.assertIn("ModuleNotFoundError", err)
                self.assertNotEqual(rc, 0)

    def test_static_mutants_trip_the_lock(self):
        rel = "phases/review/50-fix-loop.md"
        text = tccv.read_rel(rel).replace('python3 -E -s "$', 'python3 "$')
        forced = text.replace('python3 "$', 'python3 -E -s "$')
        self.assertGreater(len(helper_calls(forced, rel)), 10)
        self.assertEqual(flag_problems(helper_calls(forced, rel)), [])
        for name, replacement in (("dropped", 'python3 "$'),
                                  ("isolated", 'python3 -I "$')):
            with self.subTest(mutant=name):
                mutant = forced.replace('python3 -E -s "$', replacement, 1)
                self.assertEqual(len(flag_problems(helper_calls(mutant,
                                                                rel))), 1)


# --------------------------------------------------------------------------- #
# Clean-environment differential against the literal 2.15.0 fences.
# --------------------------------------------------------------------------- #

# The two frozen commits a sampled helper must be the same blob at: the
# 2.15.0 release and the base this phase was researched on. Never the
# working tree, which other plans of the same phase edit.
# ff91927d is the Phase 68 merge on main: a commit every clone of the public
# repository can resolve. Its plugins/ tree is identical to the research base
# (7a7bb828), which lived only on a deleted branch and is absent from a fresh clone.
FROZEN_BASE = "ff91927d"
FROZEN_COMMITS = (V215_COMMIT, FROZEN_BASE)

CODEX_PAYLOAD = {"result": {"verdict": "x", "summary": "s", "findings": [
    {"file": "src/a.py", "line_start": 1, "line_end": 1, "title": "t",
     "body": "b", "recommendation": "r", "severity": "high",
     "confidence": 0.9}]}}

# Placeholder fills for the sampled fences (the same on both sides).
DIFF_FILL = (("<A>", "1"),
             ("<subset path>", "src/a.py"),
             ("<range source>", "git diff --no-color HEAD~1 HEAD"),
             ("<the Phase-0 range arguments>", "HEAD~1 HEAD"))
CODEX_DIR_TOKEN = "<printed in Phase 2c step 3>"
# Shell arrays the coverage-gate fence reads (an environment cannot carry
# an array); prepended to every sampled fence on both sides.
DIFF_PREFIX = "TS_FOUND=(src/a.py); TS_INJECTED=()\n"
DIFF_JSON_INPUTS = {
    "CHUNK_INPUT_JSON": '{"files": [{"path": "src/a.py", "lines": 10, '
                        '"bytes": 100, "churn": 1}], "mode": "review"}',
    "CHUNK_COUNTS_INPUT_JSON": '{"files": [{"path": "src/a.py", "lines": 10, '
                               '"bytes": 100, "churn": 1}], '
                               '"mode": "review", "compliance": false}',
    "COVERAGE_INPUT_JSON": '{"total": 3, "reviewed": 2, "skip_reasons": '
                           '{"triage-skipped": 1}, "non_regular_skipped": 0}',
    "DEDUP_INPUT_JSON": '{"findings": [{"id": "f1", "category": "bug", '
                        '"title": "x", "file": "src/a.py", "line": 1, '
                        '"orchestrator_score": 90}]}',
}
DIFF_FILE_VARS = ("ROWSFILE", "ANSWERFILE", "SUGGESTFILE", "REFSFILE",
                  "RESOLVEFILE", "PRIORROWSFILE", "BLOBFILE", "DECFILE")

# A `mktemp "${TMPDIR:-/tmp}/vc.XXXXXX"` name: random on each run, so the
# comparison reads it as one token (as it does each side's plugin root).
_MKTEMP_NAME = re.compile(r"/vc\.[A-Za-z0-9]{6}(?![A-Za-z0-9])")

DiffRow = namedtuple("DiffRow", "rel script index rc success")

# The pinned sample: (file, first script of the fence, n-th sampled fence of
# that file and script, exit code on this fixture, success-only literal or
# None for a fence sampled on its refusal arm).
DIFF_ROWS = [DiffRow(*r) for r in (
    ("agents/fix.md", "fixstage.py", 0, 0, None),
    ("agents/fix.md", "fixstage.py", 1, 0, None),
    ("agents/fix.md", "fixstage.py", 2, 0, None),
    ("agents/fix.md", "fixcheck.py", 0, 0, None),
    ("agents/fix.md", "fixstage.py", 3, 0, None),
    ("agents/fix.md", "fixstage.py", 4, 0, None),
    ("phases/deep-review/01d-coverage.md", "coverage_gate.py", 0, 0,
     '"dispatch": '),
    ("phases/deep-review/30-codex-collect.md", "codex_translate.py", 0, 0,
     '"agent": "codex-adversarial"'),
    ("phases/review/02-chunk-plan.md", "chunks.py", 0, 0,
     '"chunk_total": 1'),
    ("phases/review/03-estimate-gate.md", "chunks.py", 0, 0,
     '"chunk_total": 1'),
    ("phases/review/05-state.md", "gitsnap.py", 0, 0,
     "git-safety snapshot taken"),
    ("phases/review/10-triage.md", "gitsnap.py", 0, 0,
     "git-safety snapshot taken"),
    ("phases/review/30-collect-score.md", "gitsnap.py", 0, 0, None),
    ("phases/review/30-collect-score.md", "diff_ranges.py", 0, 0,
     '{"src/a.py": [[2, 2]]}'),
    ("phases/review/40-render-all.md", "coverage.py", 0, 0,
     '"identity_ok": true'),
    ("phases/review/40-render-all.md", "dedup.py", 0, 0,
     '"occurrence_count": 1'),
    ("phases/review/50-fix-loop.md", "batch_card.py", 0, 1, None),
    ("phases/review/50-fix-loop.md", "batch_card.py", 1, 1, None),
    ("phases/review/50-fix-loop.md", "batch_card.py", 2, 0, None),
    ("phases/review/50-fix-loop.md", "batch_card.py", 3, 0, None),
    ("phases/review/50-fix-loop.md", "batch_card.py", 4, 0, None),
    ("phases/review/50-fix-loop.md", "batch_card.py", 5, 0, None),
    ("phases/review/50-fix-loop.md", "batch_card.py", 6, 0, None),
    ("phases/review/50-fix-loop.md", "fixstage.py", 0, 0,
     "fix preflight passed"),
    ("phases/review/50-fix-loop.md", "batch_card.py", 7, 0, None),
    ("phases/review/50-fix-loop.md", "fixstage.py", 1, 0,
     "fix preflight passed"),
    ("phases/review/50-fix-loop.md", "fixstage.py", 2, 0, None),
    ("phases/review/50-fix-loop.md", "fixstage.py", 3, 0, None),
    ("phases/review/50-fix-loop.md", "fixstage.py", 4, 0, None),
    ("phases/review/50-fix-loop.md", "fixcheck.py", 0, 0, None),
    ("phases/review/50-fix-loop.md", "fixstage.py", 5, 0, None),
    ("phases/review/50-fix-loop.md", "fixstage.py", 6, 0, None),
    ("phases/shared/90-finalize.md", "batch_card.py", 0, 1, None),
    ("phases/shared/90-finalize.md", "batch_card.py", 1, 0, None),
    ("phases/shared/90-finalize.md", "batch_card.py", 2, 0, None),
    ("phases/shared/90-finalize.md", "batch_card.py", 3, 0, None),
    ("phases/shared/90-finalize.md", "batch_card.py", 4, 0, None),
)]

# Below Python 3.14 the 2.15.0 Codex collect fence fails to compile its
# indented inline program (only 3.14 dedents a `-c` program), so it prints
# __CODEX_UNTRANSLATABLE__ where the candidate translates. On 3.14 and later
# the two sides must not differ.
CODEX_INDENT_DIFFERENCE = "codex-fence-indent-below-3.14"
CODEX_INDENT_SITE = ("phases/deep-review/30-codex-collect.md",
                     "codex_translate.py")
CODEX_UNTRANSLATABLE = "__CODEX_UNTRANSLATABLE__"

LISTED_DIFFERENCES = ("planted-pythonpath-sitecustomize",
                      "fake-home-user-site",
                      "empty-root-sitecustomize-before-refusal",
                      CODEX_INDENT_DIFFERENCE)

_PATH_PYTHON_VERSION = []


def path_python_version():
    """(major, minor) of the `python3` first on PATH, the interpreter the
    fences run; asked once by a subprocess, never read from the test
    process's own `sys.version_info`."""
    if not _PATH_PYTHON_VERSION:
        proc = subprocess.run(
            ["python3", "-I", "-c",
             "import sys; print('%d %d' % sys.version_info[:2])"],
            env=tsbp.clean_env(), stdin=subprocess.DEVNULL,
            capture_output=True, text=True, timeout=CALL_TIMEOUT, check=True)
        major, minor = proc.stdout.split()
        _PATH_PYTHON_VERSION.append((int(major), int(minor)))
    return _PATH_PYTHON_VERSION[0]


def codex_indent_expected(row):
    """True when `row` is the Codex collect fence and the PATH interpreter
    is below 3.14, where CODEX_INDENT_DIFFERENCE applies."""
    return ((row.rel, row.script) == CODEX_INDENT_SITE
            and path_python_version() < (3, 14))


def codex_indent_problems(row, old_result, new_result):
    """Named problems for CODEX_INDENT_DIFFERENCE: the 2.15.0 side must
    print __CODEX_UNTRANSLATABLE__ and the candidate must not, and the
    candidate keeps its pinned exit code and success literal."""
    problems = [p for p in differential_problems(row, old_result, new_result)
                if "differs from 2.15.0" not in p]
    if CODEX_UNTRANSLATABLE not in old_result[1]:
        problems.append("%s: 2.15.0 side did not print %s"
                        % (CODEX_INDENT_DIFFERENCE, CODEX_UNTRANSLATABLE))
    if CODEX_UNTRANSLATABLE in new_result[1]:
        problems.append("%s: candidate side printed %s"
                        % (CODEX_INDENT_DIFFERENCE, CODEX_UNTRANSLATABLE))
    return problems


_IF1_OPEN = "python3 -I -c 'if 1:\n"


def without_if1_guard(text):
    """`text` with each `python3 -I -c 'if 1:` program put back in its
    2.15.0 form: the guard line removed and every body line four spaces
    shallower. That is the whole change to those programs since 2.15.0, so
    the selection below still pairs the fence with its literal old body."""
    out, pos = [], 0
    while True:
        i = text.find(_IF1_OPEN, pos)
        if i < 0:
            out.append(text[pos:])
            return "".join(out)
        start = i + len(_IF1_OPEN)
        end = text.index("'", start)
        body = "\n".join(l[4:] if l.startswith("    ") else l
                         for l in text[start:end].split("\n"))
        out.append(text[pos:i] + "python3 -I -c '\n" + body)
        pos = end

DiffFence = namedtuple("DiffFence", "rel script index live old")


def frozen_blob(commit, rel):
    """The blob id of the plugin file `rel` at `commit`."""
    return _git_text("rev-parse", "%s:%s%s"
                     % (commit, V215_PREFIX, rel)).strip()


def frozen_same_helper(script, commits=FROZEN_COMMITS, blob=frozen_blob):
    """True when `scripts/<script>` is one blob at every frozen commit."""
    return len({blob(c, "scripts/" + script) for c in commits}) == 1


def differential_selection(same_helper=frozen_same_helper):
    """[DiffFence] for every live Bash fence holding an inventoried
    `$VC_ROOT` call that names no bound variable, whose text without
    ` -E -s` is a fence of the same file at d5acc19, and whose every helper
    passes `same_helper`; in inventory order."""
    old_bodies = {}
    seen, picked, counter = set(), [], Counter()
    for call in tier_a_calls():
        if call.kind != "fence" or (call.rel, call.unit) in seen:
            continue
        seen.add((call.rel, call.unit))
        if any(v in call.unit for v in BOUND_VARS):
            continue
        if call.rel not in old_bodies:
            text = tsbp._git_show("%s:%s%s" % (V215_COMMIT, V215_PREFIX,
                                               call.rel)).decode("utf-8")
            old_bodies[call.rel] = [b for _, b in tccv.bash_fences(text)]
        old = without_if1_guard(call.unit.replace(" -E -s", ""))
        if old not in old_bodies[call.rel]:
            continue
        names = [target_name(c) for c in tier_a_calls()
                 if c.rel == call.rel and c.unit == call.unit]
        if not all(same_helper(n) for n in names):
            continue
        script = names[0]
        picked.append(DiffFence(call.rel, script,
                                counter[(call.rel, script)], call.unit, old))
        counter[(call.rel, script)] += 1
    return picked


def _diff_env(base, root):
    env = {k: v for k, v in tsbp.clean_env().items()
           if not k.startswith("PYTHON") and k != "VIBE_CHECK_PLUGIN_ROOT"}
    files = os.path.join(base, "files")
    env.update({"VC_ROOT": root, "CLAUDE_PLUGIN_ROOT": root,
                "HOME": os.path.join(base, "home"),
                "TMPDIR": os.path.join(base, "tmp"),
                "STATE_FILE": ".turingmind/state/s.json",
                "FINALIZE_MODE": "0"})
    env.update(DIFF_JSON_INPUTS)
    for name in DIFF_FILE_VARS:
        env[name] = os.path.join(files, name.lower())
    return env


def _diff_fill(body, base, fill=DIFF_FILL):
    for token, literal in fill:
        body = body.replace(token, literal)
    return body.replace(CODEX_DIR_TOKEN, os.path.join(base, "codex"))


def run_diff_side(base, body, root, shell, extra_env=None):
    """`body` run under `shell` in a fresh copy of the fixed fixture at the
    same paths, with plugin root `root` -> (rc, out, err), each side's root
    and each mktemp name replaced by one token."""
    for sub in ("home", "tmp", "files", "codex"):
        shutil.rmtree(os.path.join(base, sub), ignore_errors=True)
        os.makedirs(os.path.join(base, sub))
    with open(os.path.join(base, "codex", "payload.json"), "w",
              encoding="utf-8") as fh:
        json.dump(CODEX_PAYLOAD, fh)
    repo = git_fixture(base)
    env = _diff_env(base, root)
    env.update(extra_env or {})
    rc, out, err = run_in(shell, DIFF_PREFIX + body, repo, env)

    def norm(s):
        if root:
            s = s.replace(root, "<ROOT>")
        return _MKTEMP_NAME.sub("/vc.<TMP>", s)

    return rc, norm(out), norm(err)


def differential_problems(row, old_result, new_result):
    """Named problems for one sampled fence: the two sides differ, the
    candidate's exit code is not the pinned one, or the candidate does not
    print the row's success literal."""
    problems = []
    for i, part in enumerate(("rc", "stdout", "stderr")):
        if old_result[i] != new_result[i]:
            problems.append("%s/%s#%d: %s differs from 2.15.0"
                            % (row.rel, row.script, row.index, part))
    if new_result[0] != row.rc:
        problems.append("%s/%s#%d: exit %r, pinned %r"
                        % (row.rel, row.script, row.index, new_result[0],
                           row.rc))
    if row.success is not None and row.success not in new_result[1]:
        problems.append("%s/%s#%d: success literal %r missing"
                        % (row.rel, row.script, row.index, row.success))
    return problems


def _row_for(fence):
    for row in DIFF_ROWS:
        if (row.rel, row.script, row.index) == (fence.rel, fence.script,
                                                fence.index):
            return row
    raise AssertionError("no pinned row for %s/%s#%d"
                         % (fence.rel, fence.script, fence.index))


class CleanEnvDifferential(unittest.TestCase):
    """In a clean environment the sampled `$VC_ROOT` fences print the same
    output and exit code as the literal 2.15.0 fences; the only differences
    are the listed ones. Fences that name `$GUARD_PY`, `$CONFIG_PY` or
    `$SCORE_PY` are compared by 69-04's BoundVarDifferential."""

    def setUp(self):
        self.old_root = materialize_v215(self)

    def test_selection_is_the_pinned_sample(self):
        picked = differential_selection()
        self.assertTrue(picked)
        self.assertEqual([(f.rel, f.script, f.index) for f in picked],
                         [(r.rel, r.script, r.index) for r in DIFF_ROWS])
        self.assertGreaterEqual(len({f.script for f in picked}), 4)
        for fence in picked:
            for var in BOUND_VARS:
                self.assertNotIn(var, fence.live)
                self.assertNotIn(var, fence.old)

    def test_selection_uses_frozen_commits_only(self):
        asked = []

        def logged_blob(commit, rel):
            asked.append(commit)
            return frozen_blob(commit, rel)

        picked = differential_selection(
            lambda s: frozen_same_helper(s, blob=logged_blob))
        self.assertEqual(set(asked), set(FROZEN_COMMITS))
        names_gitguard = [f for f in picked if "gitguard.py" in f.live]
        self.assertGreaterEqual(len(names_gitguard), 3)

        # Mutant: compare the working-tree hash of a scratch copy whose
        # gitguard.py docstring changed -> the gitguard pairs drop out.
        scratch = tsbp._temp_dir(self, "helper-frozen-")
        for name in os.listdir(SCRIPTS_DIR):
            if name.endswith(".py"):
                shutil.copy(os.path.join(SCRIPTS_DIR, name), scratch)
        path = os.path.join(scratch, "gitguard.py")
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        lines[1] = lines[1] + " (edited)"
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))

        def worktree_same(script):
            now = subprocess.run(
                ["git", "hash-object", "--no-filters",
                 os.path.join(scratch, script)], cwd=SCRIPTS_DIR,
                env=tsbp.clean_env(), capture_output=True, text=True,
                timeout=CALL_TIMEOUT).stdout.strip()
            return now == frozen_blob(V215_COMMIT, "scripts/" + script)

        mutant = differential_selection(worktree_same)
        self.assertEqual([f for f in mutant if "gitguard.py" in f.live], [])
        self.assertNotEqual([(f.rel, f.script, f.index) for f in mutant],
                            [(r.rel, r.script, r.index) for r in DIFF_ROWS])

    def test_must_not_differ_from_2_15_0(self):
        base = tsbp._temp_dir(self, "helper-diff-")
        live_root = tccv.PLUGIN_ROOT
        success = {r.script for r in DIFF_ROWS
                   if r.rc == 0 and r.success is not None}
        self.assertGreaterEqual(len(success), 4, success)
        for fence in differential_selection():
            row = _row_for(fence)
            for shell in SHELLS:
                with self.subTest(rel=fence.rel, script=fence.script,
                                  index=fence.index, shell=shell):
                    old = run_diff_side(base, _diff_fill(fence.old, base),
                                        self.old_root, shell)
                    new = run_diff_side(base, _diff_fill(fence.live, base),
                                        live_root, shell)
                    if codex_indent_expected(row):
                        self.assertEqual(
                            codex_indent_problems(row, old, new), [])
                    else:
                        self.assertEqual(
                            differential_problems(row, old, new), [])

    def _chunk_plan_fence(self):
        fences = [f for f in differential_selection()
                  if f.rel == "phases/review/02-chunk-plan.md"]
        self.assertEqual(len(fences), 1)
        return fences[0], _row_for(fences[0])

    def test_must_not_differ_catches_two_equal_failures(self):
        base = tsbp._temp_dir(self, "helper-diff-")
        fence, row = self._chunk_plan_fence()
        self.assertEqual(row.rc, 0)
        self.assertIsNotNone(row.success)
        # The fence's input left unfilled on BOTH sides: the helper reads an
        # empty envelope and both sides fail the same way. (An unfilled
        # placeholder in the fence text would be a shell syntax error that
        # quotes the fence line, which differs by the flags themselves.)
        broken = {"CHUNK_INPUT_JSON": ""}
        old = run_diff_side(base, _diff_fill(fence.old, base),
                            self.old_root, BASH, broken)
        new = run_diff_side(base, _diff_fill(fence.live, base),
                            tccv.PLUGIN_ROOT, BASH, broken)
        self.assertEqual(old, new)
        self.assertNotEqual(new[0], 0)
        problems = differential_problems(row, old, new)
        self.assertTrue(any("pinned" in p for p in problems), problems)
        self.assertTrue(any("success literal" in p for p in problems),
                        problems)
        self.assertFalse(any("differs" in p for p in problems), problems)
        # Two-sided: the same row, filled, gives no problem.
        old = run_diff_side(base, _diff_fill(fence.old, base),
                            self.old_root, BASH)
        new = run_diff_side(base, _diff_fill(fence.live, base),
                            tccv.PLUGIN_ROOT, BASH)
        self.assertEqual(differential_problems(row, old, new), [])

    def _listed_case(self, case_id, planted, old_body, new_body):
        """(old markers, old result, new markers, new result) for one
        listed difference."""
        extra = {"VC_ROOT": ""} if case_id == LISTED_DIFFERENCES[2] else {}
        results = []
        for body, root in ((old_body, self.old_root),
                           (new_body, tccv.PLUGIN_ROOT)):
            planted.reset()
            env = planted.env(dict(DIFF_JSON_INPUTS, VC_ROOT=root))
            if case_id == "fake-home-user-site":
                env.pop("PYTHONPATH")
            env.update(extra)
            result = run_in(BASH, body, planted.repo, env)
            results.append((planted.seen(), result))
        return results

    def _codex_indent_case(self):
        """CODEX_INDENT_DIFFERENCE on the Codex collect fence, both shells:
        below 3.14 the 2.15.0 side is untranslatable and the candidate is
        not; on 3.14 and later the two sides are equal."""
        fences = [f for f in differential_selection()
                  if (f.rel, f.script) == CODEX_INDENT_SITE]
        self.assertEqual(len(fences), 1)
        fence, row = fences[0], _row_for(fences[0])
        base = tsbp._temp_dir(self, "helper-codex-indent-")
        for shell in SHELLS:
            with self.subTest(case=CODEX_INDENT_DIFFERENCE, shell=shell):
                old = run_diff_side(base, _diff_fill(fence.old, base),
                                    self.old_root, shell)
                new = run_diff_side(base, _diff_fill(fence.live, base),
                                    tccv.PLUGIN_ROOT, shell)
                if path_python_version() < (3, 14):
                    self.assertEqual(codex_indent_problems(row, old, new), [])
                else:
                    self.assertEqual(old, new)
                    self.assertNotIn(CODEX_UNTRANSLATABLE, new[1])
                # The checker names a candidate that is still untranslatable.
                self.assertIn(
                    "%s: candidate side printed %s"
                    % (CODEX_INDENT_DIFFERENCE, CODEX_UNTRANSLATABLE),
                    codex_indent_problems(row, old, (0, CODEX_UNTRANSLATABLE,
                                                     "")))

    def test_listed_differences_and_no_others(self):
        self.assertEqual(LISTED_DIFFERENCES,
                         ("planted-pythonpath-sitecustomize",
                          "fake-home-user-site",
                          "empty-root-sitecustomize-before-refusal",
                          "codex-fence-indent-below-3.14"))
        fences = [f for f in differential_selection()
                  if f.script == "chunks.py"]
        self.assertTrue(fences)
        fence = fences[0]
        planted = PlantedRepo(self)
        for case_id in LISTED_DIFFERENCES:
            if case_id == CODEX_INDENT_DIFFERENCE:
                self._codex_indent_case()
                continue
            with self.subTest(case=case_id):
                (old_seen, old), (new_seen, new) = self._listed_case(
                    case_id, planted, fence.old, fence.live)
                self.assertEqual(new_seen, [], new)
                if case_id == "planted-pythonpath-sitecustomize":
                    self.assertIn(SITECUSTOMIZE_RAN, old_seen)
                    self.assertEqual(old[0], new[0])
                    self.assertEqual(old[1], new[1])
                elif case_id == "fake-home-user-site":
                    self.assertEqual(old_seen, [USERCUSTOMIZE_SITE_RAN])
                    self.assertEqual(old[0], new[0])
                    self.assertEqual(old[1], new[1])
                else:
                    self.assertIn(SITECUSTOMIZE_RAN, old_seen)
                    self.assertIn(OLD_HOOK_MISSING, old[2])
                    self.assertIn(OLD_HOOK_MISSING, new[2])


# --------------------------------------------------------------------------- #
# Same-call check on the calls through a bound variable (HELP-02 for
# `$GUARD_PY`, `$CONFIG_PY` and `$SCORE_PY`). An empty or directory operand
# runs `__main__.py` whatever the flags (InterpreterFacts C2), so each of
# these calls needs `[ -f "$VAR" ]` in the same call, and each consumer keeps
# its 2.15.0 fallback: the guard refuses, the scorer halts, config uses its
# defaults and says so on one line.
# --------------------------------------------------------------------------- #

GUARD_REFUSAL = ("vibe-check: guard.py path is empty or missing — "
                 "path refused")
CONFIG_NOTICE = ("vibe-check: config.py path is empty or missing — "
                 "using default settings")
SCORE_HALT = "score.py not found under the trusted plugin root"
SCORE_HALT_TAIL = "review HALTED."
NEW_LINE_LIMIT = 120

BOUND_STATES = ("empty", "unset", "missing", "directory")
OUTSIDE_PATH = "../outside"
SCOPE_PHASE_DIR = ".planning/phases/01-x"
SCORE_ENVELOPE = '{"findings": []}'
CONFIG_SHAPE_REL = "phases/review/06-config.md"

# One runnable site per bound-variable call (the 06-config.md inline shape
# description is the tenth call; it is not a command, so only the static
# lock covers it). `refusal` is the site's own refusal text and the stream it
# goes to, for the fences that already had one in 2.15.0.
BoundSite = namedtuple("BoundSite",
                       "id rel var cls live_needle old_needle refusal")
RUNNABLE_BOUND_SITES = (
    BoundSite("scope-guard", "phases/review/00-scope.md", "$GUARD_PY",
              "guard-fence", '"$GUARD_PY" --root "$PWD/.planning"',
              OLD_GUARD_SCOPE, ("out", "— refusing.")),
    BoundSite("scope-all-guard", "phases/review/00-scope-all.md",
              "$GUARD_PY", "guard-fence", '"$GUARD_PY" --root "$ROOT"',
              OLD_GUARD_SCOPE_ALL, ("out", "— refusing.")),
    BoundSite("fix-step0-guard", "agents/fix.md", "$GUARD_PY",
              "guard-fence-rebind", OLD_GUARD_FIX_STEP0, OLD_GUARD_FIX_STEP0,
              ("err", "step 0 refused")),
    BoundSite("fix-sibling-guard", "agents/fix.md", "$GUARD_PY",
              "guard-fence", OLD_GUARD_FIX_SIBLING, OLD_GUARD_FIX_SIBLING,
              ("err", "sibling path refused")),
) + tuple(
    BoundSite("prose-guard:" + rel, rel, "$GUARD_PY", "guard-prose",
              '"$GUARD_PY" --root', OLD_GUARD_PROSE, None)
    for rel in LIVE_PROSE_GUARD_FILES
) + (
    BoundSite("config", "phases/review/06-config.md", "$CONFIG_PY", "config",
              'python3 -E -s "$CONFIG_PY"', OLD_CONFIG_LINE, None),
    BoundSite("score", "phases/review/30-collect-score.md", "$SCORE_PY",
              "score", 'python3 -E -s "$SCORE_PY"', OLD_SCORE_LINE, None),
)

# Every way a site may differ from 2.15.0 with an unusable path. An unset
# variable expands to the empty string in both shells, so `unset` shares the
# `empty` id. Each id is checked in the named way below; every other cell
# (any usable path, the guard fences with an empty path, the rebinding
# step-0 fence in every state) must not differ.
BOUND_LISTED_DIFFERENCES = (
    "guard-prose-empty",        # old rc 0 + MAIN_RAN; new rc 1, one line
    "guard-prose-missing",      # old Python's rc 2 line; new rc 1, one line
    "guard-prose-directory",    # old rc 0 + MAIN_RAN; new rc 1, one line
    "guard-fence-missing",      # old adds Python's line; both refuse
    "guard-fence-directory",    # old runs __main__.py; new refuses
    "score-empty",              # old rc 0, empty SCORED, MAIN_RAN; new halt
    "score-missing",            # old SCORE_EXIT=2 + Python's line; new halt
    "score-directory",          # old rc 0, MAIN_RAN; new halt
    "config-empty-notice",      # old silent; new one notice; both defaults
    "config-missing",           # old Python's line + CONFIG_EXIT=2; new notice
    "config-directory",         # old MAIN_RAN; new notice
)

_LISTED_BY_CLASS = {
    "guard-prose": {"empty": "guard-prose-empty",
                    "missing": "guard-prose-missing",
                    "directory": "guard-prose-directory"},
    "guard-fence": {"empty": None, "missing": "guard-fence-missing",
                    "directory": "guard-fence-directory"},
    "guard-fence-rebind": {"empty": None, "missing": None,
                           "directory": None},
    "score": {"empty": "score-empty", "missing": "score-missing",
              "directory": "score-directory"},
    "config": {"empty": "config-empty-notice", "missing": "config-missing",
               "directory": "config-directory"},
}

# Fence text that Phases 66-68 changed around a site; the differential
# compares the rest. 68-REPLAY.md item 2 (typed text enters a Bash call only
# through a quoted here-document) added the config fence's `ARGS_READ=1`
# line and the `NARROW="<narrow>"` line of the 00-scope-all.md fence; the
# old fence reads `$NARROW` and `$ARGUMENTS` from the environment instead,
# and both sides get the same values.
CHANGED_SINCE_V215 = {
    "config": "ARGS_READ=1",
    "scope-all-guard": 'NARROW="<narrow>"',
}


def bound_calls(calls):
    """The calls whose operand is `$GUARD_PY`, `$CONFIG_PY` or `$SCORE_PY`."""
    return [c for c in calls if c.operand in BOUND_VARS]


# What must follow the last `[ -f "$VAR" ]` before the call so the check
# gates it (69-REVIEW IN-02): `&& <call>`, `if ...; then <call>`, or
# `|| { ...; exit N; }` on a failing check. A `;` or `|| true` does not.
_GATING_JOIN = re.compile(r"[ \t]*(?:&&|;[ \t]*then\b|\|\|[ \t]*\{[^}]*"
                          r"\bexit\b[^}]*\})")


def bound_var_guard_problems(calls):
    """One line per bound-variable call whose unit (fence body or inline
    span) does not hold `[ -f "<its variable>" ]` before the call, joined to
    it by `&&`, `; then` or `|| { ... exit ...; }`, or holds
    `[ -n "<its variable>" ]` anywhere."""
    problems = []
    for call in bound_calls(calls):
        dash_f = '[ -f "%s" ]' % call.operand
        dash_n = '[ -n "%s" ]' % call.operand
        starts = [m.start() for m, _, operand in _scan(call.unit)
                  if operand == call.operand]
        why = []
        if not starts:
            why.append("call not found in its unit")
        elif dash_f not in call.unit[:min(starts)]:
            why.append("no %s before the call" % dash_f)
        else:
            last = call.unit.rfind(dash_f, 0, min(starts))
            if not _GATING_JOIN.match(call.unit, last + len(dash_f)):
                why.append("%s does not gate the call (no &&, ; then or "
                           "|| { exit })" % dash_f)
        if dash_n in call.unit:
            why.append("holds %s" % dash_n)
        if why:
            problems.append("%s:%d: %s: %s" % (call.rel, call.line,
                                               call.operand, ", ".join(why)))
    return problems


def bound_live_unit(site):
    """The live text of `site`: its Bash fence, or for a prose command the
    one inline span holding the site's needle."""
    if site.cls == "guard-prose":
        found = [s for _, s in inline_spans(tccv.read_rel(site.rel))
                 if site.live_needle in s]
        if len(found) != 1:
            raise AssertionError("%s: %d inline spans hold %r (want 1)"
                                 % (site.rel, len(found), site.live_needle))
        return found[0]
    return tccv.fence_holding(site.rel, site.live_needle)


def bound_old_unit(site, old_root):
    if site.cls == "guard-prose":
        return old_prose_command(old_root, site.rel, site.old_needle)
    return old_fence(old_root, site.rel, site.old_needle)


def _bound_target(site, inside):
    if site.id == "scope-guard":
        return SCOPE_PHASE_DIR if inside else OUTSIDE_PATH
    return IN_REPO_PATH if inside else OUTSIDE_PATH


# The guard line that opens the score fence's Codex-line block.
CODEX_LINE_BLOCK_OPEN = 'if [ "$SCORE_EXIT" -eq 0 ]; then'


def bound_script(site, unit, inside=True):
    """`unit` with the placeholders its prose names filled, plus the probe
    line the consumer's next step reads."""
    target = _bound_target(site, inside)
    fill = [("<file>", target), ("<path-1>", target), ("<path-2>", target),
            ("<sibling-path>", target), ("<narrow>", target),
            ("<typed arguments>", "")]
    body = tccv.substitute(unit, [(t, v) for t, v in fill if t in unit])
    if site.cls == "config":
        body += ("\nprintf 'CONFIG_EXIT=%s\\nCONFIG_JSON=%s\\n' "
                 "\"$CONFIG_EXIT\" \"$CONFIG_JSON\"")
    elif site.cls == "score":
        # The Codex-line block after `SCORE_EXIT=$?` (71-10, ruling X-LINE)
        # is an intended addition with its own locks in test_codex_line.py;
        # this differential compares the `$SCORE_PY` call only, so the block
        # is cut from the live side (absent from 2.15.0's).
        start = body.find(CODEX_LINE_BLOCK_OPEN)
        if start != -1:
            close = re.compile(r"^[ \t]*fi[ \t]*$", re.M).search(body, start)
            start = body.rfind("\n", 0, start)
            body = body[:max(start, 0)] + body[close.end():]
        body += ("\nprintf 'SCORE_EXIT=%s\\nSCORED=%s\\n' "
                 "\"$SCORE_EXIT\" \"$SCORED\"")
    return body


def _directory_root(planted):
    """A plugin root whose scripts/guard.py is a directory holding a
    planted `__main__.py` (made once per planted repo)."""
    root = os.path.join(os.path.dirname(planted.tmpdir), "dir-root")
    guard_dir = os.path.join(root, "scripts", "guard.py")
    if not os.path.isdir(guard_dir):
        os.makedirs(guard_dir)
        with open(os.path.join(guard_dir, "__main__.py"), "w",
                  encoding="utf-8") as fh:
            fh.write(_planted_source(os.path.join(planted.marker_dir,
                                                  MAIN_RAN)))
    return root


def _empty_root(planted):
    root = os.path.join(os.path.dirname(planted.tmpdir), "empty-root")
    os.makedirs(root, exist_ok=True)
    return root


def bound_env(site, state, planted, root, inside=True, clean=False):
    """The environment for `site` with its variable in `state` (one of
    BOUND_STATES, or `usable` for the path under `root`). The step-0 fence
    of agents/fix.md binds `$GUARD_PY` itself from the plugin root, so its
    state is set through `CLAUDE_PLUGIN_ROOT` while an inherited
    `GUARD_PY` names the planted directory."""
    env = planted.env()
    if clean:
        # No PYTHONPATH and a HOME with no user site: nothing but the
        # site's own text decides what runs.
        env.pop("PYTHONPATH")
        env["HOME"] = os.path.join(os.path.dirname(planted.tmpdir),
                                   "clean-home")
        os.makedirs(env["HOME"], exist_ok=True)
    target = _bound_target(site, inside)
    env.update({"ROOT": planted.repo, "GREPO": planted.repo,
                "PHASE_DIR": target, "NARROW": target,
                "CANDIDATE": target, "CODEX_FILE": target, "ARGUMENTS": "",
                "VC_ROOT": root, "FINDINGS_ENVELOPE_JSON": SCORE_ENVELOPE})
    script = VARIABLE_SCRIPTS[site.var]
    if site.cls == "guard-fence-rebind":
        env["GUARD_PY"] = planted.repo
        name, values = "CLAUDE_PLUGIN_ROOT", {
            "empty": "", "missing": _empty_root(planted),
            "directory": _directory_root(planted), "usable": root}
    else:
        name, values = site.var[1:], {
            "empty": "",
            "missing": os.path.join(planted.tmpdir, "absent", script),
            "directory": planted.repo,
            "usable": os.path.join(root, "scripts", script)}
    if state == "unset":
        env.pop(name, None)
    else:
        env[name] = values[state]
    return env


def bound_run(site, unit, state, planted, root, shell, inside=True,
              clean=False):
    """(markers, rc, stdout, stderr) for `unit` of `site` run from the
    planted repo, the plugin root replaced by one token."""
    planted.reset()
    # The 00-scope.md guard's root is the repo's .planning folder.
    os.makedirs(os.path.join(planted.repo, ".planning"), exist_ok=True)
    rc, out, err = run_in(shell, bound_script(site, unit, inside),
                          planted.repo,
                          bound_env(site, state, planted, root, inside,
                                    clean))

    def norm(s):
        return s.replace(root, "<ROOT>") if root else s

    return planted.seen(), rc, norm(out), norm(err)


def _lines(text):
    return [l for l in text.splitlines() if l.strip()]


def site_refused(site, result):
    """True when a guard fence ran its own refusal arm."""
    stream, text = site.refusal
    _, rc, out, err = result
    return text in (out if stream == "out" else err)


def _printed(out, name):
    found = [l[len(name) + 1:] for l in out.splitlines()
             if l.startswith(name + "=")]
    return found[0] if len(found) == 1 else None


def listed_problems(case_id, site, old, new):
    """Named problems when the listed difference `case_id` does not hold
    between the old and the new (markers, rc, out, err)."""
    problems = []

    def need(cond, what):
        if not cond:
            problems.append("%s %s: %s" % (case_id, site.id, what))

    o_seen, o_rc, o_out, o_err = old
    n_seen, n_rc, n_out, n_err = new
    need(n_seen == [], "new side ran %s" % n_seen)
    need("Traceback" not in n_out + n_err, "new side printed a traceback")
    need(old != new, "the two sides are equal")
    if case_id.startswith("guard-prose-"):
        need(n_rc == 1, "new rc %r" % n_rc)
        need(n_out == "", "new stdout %r" % n_out)
        need(_lines(n_err) == [GUARD_REFUSAL], "new stderr %r" % n_err)
        if case_id == "guard-prose-missing":
            need(o_rc == 2 and OLD_HOOK_MISSING in o_err,
                 "old side did not refuse through Python")
        else:
            need(o_rc == 0 and MAIN_RAN in o_seen,
                 "old side did not run __main__.py and exit 0")
    elif case_id == "guard-fence-missing":
        need(site_refused(site, old) and site_refused(site, new),
             "a side did not refuse")
        need(o_rc == n_rc, "exit codes differ")
        need(OLD_HOOK_MISSING in o_err, "old side lacks Python's line")
        need(OLD_HOOK_MISSING not in n_err, "new side starts Python")
    elif case_id == "guard-fence-directory":
        need(MAIN_RAN in o_seen and not site_refused(site, old),
             "old side did not run __main__.py unrefused")
        need(site_refused(site, new), "new side did not refuse")
    elif case_id.startswith("score-"):
        need(n_rc == 1, "new rc %r" % n_rc)
        need(n_out == "", "new side printed %r" % n_out)
        halt = _lines(n_err)
        need(len(halt) == 1 and SCORE_HALT in halt[0]
             and halt[0].endswith(SCORE_HALT_TAIL), "new stderr %r" % n_err)
        need(o_rc == 0, "old rc %r" % o_rc)
        if case_id == "score-missing":
            need(_printed(o_out, "SCORE_EXIT") == "2"
                 and OLD_HOOK_MISSING in o_err,
                 "old side did not fail through Python")
        else:
            need(MAIN_RAN in o_seen and _printed(o_out, "SCORED") == "",
                 "old side did not run __main__.py with empty SCORED")
    elif case_id.startswith("config-"):
        need(n_rc == 0 and o_rc == 0, "rc old %r new %r" % (o_rc, n_rc))
        need(_lines(n_err) == [CONFIG_NOTICE], "new stderr %r" % n_err)
        need(_printed(n_out, "CONFIG_EXIT") == "0", "new CONFIG_EXIT")
        need(_printed(n_out, "CONFIG_JSON") == "", "new CONFIG_JSON")
        need(_printed(o_out, "CONFIG_JSON") == "", "old CONFIG_JSON")
        if case_id == "config-empty-notice":
            need(o_err == "" and _printed(o_out, "CONFIG_EXIT") == "0",
                 "old side was not silent with defaults")
        elif case_id == "config-missing":
            need(_printed(o_out, "CONFIG_EXIT") == "2"
                 and OLD_HOOK_MISSING in o_err,
                 "old side did not fail through Python")
        else:
            need(MAIN_RAN in o_seen
                 and _printed(o_out, "CONFIG_EXIT") == "0",
                 "old side did not run __main__.py")
    else:
        problems.append("unknown listed difference %r" % case_id)
    return problems


def _comparable(site, result):
    """`result` without the text Phases 66-68 added around the site."""
    seen, rc, out, err = result
    added = CHANGED_SINCE_V215.get(site.id)
    if added and site.cls == "config":
        out = "".join(l for l in out.splitlines(True) if l.rstrip("\n")
                      != added)
    return seen, rc, out, err


class BoundVar(unittest.TestCase):
    """The static lock: each bound-variable call checks `[ -f "$VAR" ]` in
    its own fence or inline command."""

    def test_every_bound_variable_call_is_checked_in_the_same_call(self):
        calls = all_calls()
        checked = bound_calls(calls)
        self.assertEqual(len(checked), EXPECTED_TARGETS["GUARD_PY"]
                         + EXPECTED_TARGETS["CONFIG_PY"]
                         + EXPECTED_TARGETS["SCORE_PY"])
        self.assertEqual(bound_var_guard_problems(calls), [])

    def test_static_mutants(self):
        good = ('```bash\n[ -f "$GUARD_PY" ] && python3 -E -s "$GUARD_PY" '
                '--root r --path p || { echo refused; exit 1; }\n```\n'
                'Run `if [ -f "$CONFIG_PY" ]; then python3 -E -s '
                '"$CONFIG_PY"; fi` once.\n')
        self.assertEqual(len(bound_calls(helper_calls(good, "f.md"))), 2)
        self.assertEqual(bound_var_guard_problems(helper_calls(good, "f.md")),
                         [])
        # The scorer's shape: a failing check exits before the next line.
        halt = ('```bash\n[ -f "$SCORE_PY" ] || { echo "halted" >&2; '
                'exit 1; }\nSCORED=$(printf x | python3 -E -s "$SCORE_PY")'
                '\n```\n')
        self.assertEqual(len(bound_calls(helper_calls(halt, "f.md"))), 1)
        self.assertEqual(bound_var_guard_problems(helper_calls(halt, "f.md")),
                         [])
        mutants = {
            "dash-n": good.replace('[ -f "$GUARD_PY" ]', '[ -n "$GUARD_PY" ]'),
            "removed": good.replace('[ -f "$GUARD_PY" ] && ', ''),
            "other variable": good.replace('[ -f "$GUARD_PY" ]',
                                           '[ -f "$SCORE_PY" ]'),
            "after the call": good.replace(
                '[ -f "$CONFIG_PY" ]; then python3 -E -s "$CONFIG_PY"; fi',
                'true; then python3 -E -s "$CONFIG_PY"; [ -f "$CONFIG_PY" ];'
                ' fi'),
            # 69-REVIEW IN-02: a check that does not gate the call.
            "semicolon": good.replace('[ -f "$GUARD_PY" ] && ',
                                      '[ -f "$GUARD_PY" ]; '),
            "or true": good.replace('[ -f "$GUARD_PY" ] && ',
                                    '[ -f "$GUARD_PY" ] || true; '),
            "if-semicolon": good.replace(
                '[ -f "$CONFIG_PY" ]; then python3',
                'true; then [ -f "$CONFIG_PY" ]; python3'),
        }
        for name, text in mutants.items():
            with self.subTest(mutant=name):
                self.assertNotEqual(text, good)
                self.assertEqual(
                    len(bound_var_guard_problems(helper_calls(text, "f.md"))),
                    1)

    def test_new_lines_are_one_short_line_naming_the_helper(self):
        for line, helper in ((GUARD_REFUSAL, "guard.py"),
                             (CONFIG_NOTICE, "config.py")):
            with self.subTest(line=line):
                self.assertTrue(line.startswith("vibe-check: "))
                self.assertIn(helper, line)
                self.assertNotIn("\n", line)
                self.assertLess(len(line.encode("utf-8")), NEW_LINE_LIMIT)


class BoundVarBehavior(unittest.TestCase):
    """Each runnable site, run from its own extracted text in a planted repo
    under bash and zsh, with its variable empty, unset, missing and naming a
    directory that holds `__main__.py`."""

    def _each_unusable(self, sites, check):
        planted = PlantedRepo(self)
        root = tccv.PLUGIN_ROOT
        for site in sites:
            unit = bound_live_unit(site)
            for state in BOUND_STATES:
                for shell in SHELLS:
                    with self.subTest(site=site.id, state=state, shell=shell):
                        check(site, state, bound_run(site, unit, state,
                                                     planted, root, shell))

    def test_matrix_shape(self):
        self.assertEqual(len(RUNNABLE_BOUND_SITES), 9)
        self.assertEqual(len({s.id for s in RUNNABLE_BOUND_SITES}), 9)
        self.assertEqual(len(BOUND_STATES) * len(SHELLS), 8)

    def test_unusable_path_runs_nothing(self):
        def check(site, state, result):
            seen, rc, out, err = result
            self.assertEqual(seen, [], (out, err))
            self.assertNotIn("Traceback", out + err)
            shown = _lines(out) + _lines(err)
            self.assertTrue(shown, "nothing printed")
            for line in shown:
                self.assertNotIn(OLD_HOOK_MISSING, line)
        self._each_unusable(RUNNABLE_BOUND_SITES, check)

    def test_guard_sites_refuse(self):
        def check(site, state, result):
            seen, rc, out, err = result
            self.assertEqual(seen, [], (out, err))
            if site.cls == "guard-prose":
                self.assertEqual(rc, 1, (out, err))
                self.assertEqual(out, "")
                self.assertEqual(_lines(err), [GUARD_REFUSAL])
            elif site.refusal[0] == "out":
                self.assertEqual(rc, 1, (out, err))
                self.assertTrue(site_refused(site, result), (out, err))
            else:
                self.assertTrue(site_refused(site, result), (out, err))
        self._each_unusable([s for s in RUNNABLE_BOUND_SITES
                             if s.cls.startswith("guard")], check)

    def test_scorer_halts_in_the_invocation_call(self):
        def check(site, state, result):
            seen, rc, out, err = result
            self.assertEqual(seen, [], (out, err))
            self.assertEqual(rc, 1, (out, err))
            self.assertNotIn("SCORED=", out)
            self.assertNotIn("SCORE_EXIT=", out)
            halt = _lines(err)
            self.assertEqual(len(halt), 1, err)
            self.assertIn(SCORE_HALT, halt[0])
            self.assertTrue(halt[0].endswith(SCORE_HALT_TAIL), halt[0])
        self._each_unusable([s for s in RUNNABLE_BOUND_SITES
                             if s.cls == "score"], check)

    def test_config_degrades_with_one_notice(self):
        def check(site, state, result):
            seen, rc, out, err = result
            self.assertEqual(seen, [], (out, err))
            self.assertEqual(rc, 0, err)
            self.assertEqual(_lines(err), [CONFIG_NOTICE])
            self.assertIn("ARGS_READ=1\n", out)
            self.assertEqual(_printed(out, "CONFIG_JSON"), "")
            self.assertEqual(_printed(out, "CONFIG_EXIT"), "0")
        self._each_unusable([s for s in RUNNABLE_BOUND_SITES
                             if s.cls == "config"], check)

    def test_usable_path_still_works(self):
        planted = PlantedRepo(self)
        root = tccv.PLUGIN_ROOT
        for site in RUNNABLE_BOUND_SITES:
            unit = bound_live_unit(site)
            for shell in SHELLS:
                with self.subTest(site=site.id, shell=shell):
                    inside = bound_run(site, unit, "usable", planted, root,
                                       shell, inside=True)
                    seen, rc, out, err = inside
                    self.assertEqual(seen, [], (out, err))
                    self.assertNotIn(OLD_HOOK_MISSING, err)
                    if site.cls == "guard-prose":
                        self.assertEqual(rc, 0, err)
                        outside = bound_run(site, unit, "usable", planted,
                                            root, shell, inside=False)
                        self.assertNotEqual(outside[1], 0, outside)
                    elif site.cls.startswith("guard-fence"):
                        self.assertEqual(rc, 0, (out, err))
                        self.assertFalse(site_refused(site, inside),
                                         (out, err))
                        outside = bound_run(site, unit, "usable", planted,
                                            root, shell, inside=False)
                        self.assertTrue(site_refused(site, outside), outside)
                    elif site.cls == "score":
                        self.assertEqual(rc, 0, err)
                        self.assertEqual(_printed(out, "SCORE_EXIT"), "0")
                        scored = json.loads(_printed(out, "SCORED"))
                        self.assertIs(scored["scored_by_script"], True)
                    else:
                        self.assertEqual(rc, 0, err)
                        self.assertEqual(_printed(out, "CONFIG_EXIT"), "0")
                        values = json.loads(_printed(out, "CONFIG_JSON"))
                        self.assertIn("values", values)
                        self.assertIn("warnings", values)
                        self.assertNotIn("config.py", err)


def config_prose_problems(text):
    """Problems with the 06-config.md wording for the notice arm."""
    problems = []
    if "NO warning is emitted" in text:
        problems.append("still says NO warning is emitted")
    told = [l for l in text.splitlines()
            if "notice line as message text" in l
            and "no config-health warning" in l]
    if len(told) != 1:
        problems.append("%d lines tell the model to print the notice line "
                        "as message text with no config-health warning"
                        % len(told))
    if CONFIG_NOTICE not in text:
        problems.append("the notice line is not in the file")
    if "zero-config silence" not in text:
        problems.append("the absent-.vibe-check.toml silence is not stated")
    return problems


# 69-REVIEW IN-01: the two prose descriptions of the config call must match
# the fence: the inline call carries the fence's notice arm, and the
# degrade wording covers a path that is empty OR not a file.
CONFIG_DESCRIPTION_PIECES = ('if [ -f "$CONFIG_PY" ]; then', "CONFIG_EXIT=$?",
                             "; else ", "; fi")
CONFIG_STALE_WORDING = ("CONFIG_PY stays empty", "`$CONFIG_PY`-empty arm")
CONFIG_DEGRADE_WORDING = ("CONFIG_PY is empty or not a file",
                          "`$CONFIG_PY`-empty-or-not-a-file arm")


def config_description_problems(text):
    """Problems with 06-config.md's prose descriptions of the config call."""
    problems = []
    spans = [c.unit for c in helper_calls(text, CONFIG_SHAPE_REL)
             if c.kind == "prose" and c.operand == "$CONFIG_PY"]
    if len(spans) != 1:
        return ["%d prose config calls (want 1)" % len(spans)]
    for piece in CONFIG_DESCRIPTION_PIECES:
        if piece not in spans[0]:
            problems.append("prose config call lacks %r" % piece)
    if "notice" not in spans[0]:
        problems.append("prose config call does not print the notice")
    for stale in CONFIG_STALE_WORDING:
        if stale in text:
            problems.append("still says %r" % stale)
    for wording in CONFIG_DEGRADE_WORDING:
        if wording not in text:
            problems.append("lacks %r" % wording)
    return problems


class ConfigProse(unittest.TestCase):
    """06-config.md tells the model to show the notice and use defaults,
    with no second warning."""

    def test_notice_sentence_is_present(self):
        self.assertEqual(config_prose_problems(
            tccv.read_rel(CONFIG_SHAPE_REL)), [])

    def test_descriptions_match_the_fence(self):
        self.assertEqual(config_description_problems(
            tccv.read_rel(CONFIG_SHAPE_REL)), [])

    def test_description_mutants_trip(self):
        text = tccv.read_rel(CONFIG_SHAPE_REL)
        self.assertEqual(config_description_problems(text), [])
        span = [c.unit for c in helper_calls(text, CONFIG_SHAPE_REL)
                if c.kind == "prose" and c.operand == "$CONFIG_PY"][0]
        old_span = ('[ -f "$CONFIG_PY" ] && CONFIG_JSON=$(REPO_ROOT="…" '
                    'python3 -E -s "$CONFIG_PY")')
        mutants = {
            "old notice-less call": text.replace(span, old_span, 1),
            "old comment": text.replace(CONFIG_DEGRADE_WORDING[0],
                                        CONFIG_STALE_WORDING[0], 1),
            "old heading": text.replace(CONFIG_DEGRADE_WORDING[1],
                                        CONFIG_STALE_WORDING[1], 1),
        }
        for name, mutant in mutants.items():
            with self.subTest(mutant=name):
                self.assertNotEqual(mutant, text)
                self.assertTrue(config_description_problems(mutant))

    def test_mutants_trip(self):
        text = tccv.read_rel(CONFIG_SHAPE_REL)
        self.assertEqual(config_prose_problems(text), [])
        told = [l for l in text.splitlines()
                if "notice line as message text" in l]
        self.assertEqual(len(told), 1)
        mutants = {
            "sentence dropped": text.replace(told[0] + "\n", ""),
            "old wording back": text + "\nNO warning is emitted.\n",
            "second warning": text.replace(
                "no config-health warning", "a config-health warning"),
        }
        for name, mutant in mutants.items():
            with self.subTest(mutant=name):
                self.assertNotEqual(mutant, text)
                self.assertTrue(config_prose_problems(mutant))


class BoundVarDifferential(unittest.TestCase):
    """The literal d5acc19 text of each runnable site against its live text,
    same planted repo and inputs, clean environment (no PYTHONPATH). Usable
    paths must not differ; unusable paths differ exactly as listed."""

    def setUp(self):
        self.old_root = materialize_v215(self)

    def _pair(self, site, state, planted, shell, inside=True):
        old = bound_run(site, bound_old_unit(site, self.old_root), state,
                        planted, self.old_root, shell, inside, clean=True)
        new = bound_run(site, bound_live_unit(site), state, planted,
                        tccv.PLUGIN_ROOT, shell, inside, clean=True)
        return _comparable(site, old), _comparable(site, new)

    def test_must_not_differ_from_2_15_0(self):
        planted = PlantedRepo(self)
        compared = set()
        for site in RUNNABLE_BOUND_SITES:
            inputs = ((True, False) if site.cls.startswith("guard")
                      else (True,))
            for inside in inputs:
                for shell in SHELLS:
                    with self.subTest(site=site.id, inside=inside,
                                      shell=shell):
                        old, new = self._pair(site, "usable", planted, shell,
                                              inside)
                        self.assertEqual(old, new)
                        compared.add(site.id)
        self.assertEqual(compared, {s.id for s in RUNNABLE_BOUND_SITES})

    def test_listed_differences_and_no_others(self):
        self.assertEqual(BOUND_LISTED_DIFFERENCES, (
            "guard-prose-empty", "guard-prose-missing",
            "guard-prose-directory", "guard-fence-missing",
            "guard-fence-directory", "score-empty", "score-missing",
            "score-directory", "config-empty-notice", "config-missing",
            "config-directory"))
        mapped = {i for m in _LISTED_BY_CLASS.values() for i in m.values()
                  if i}
        self.assertEqual(mapped, set(BOUND_LISTED_DIFFERENCES))
        planted = PlantedRepo(self)
        exercised, compared = set(), set()
        for site in RUNNABLE_BOUND_SITES:
            for state in BOUND_STATES:
                key = "empty" if state == "unset" else state
                case_id = _LISTED_BY_CLASS[site.cls][key]
                for shell in SHELLS:
                    with self.subTest(site=site.id, state=state, shell=shell,
                                      listed=case_id):
                        old, new = self._pair(site, state, planted, shell)
                        compared.add(site.id)
                        if case_id is None:
                            self.assertEqual(old, new)
                        else:
                            exercised.add(case_id)
                            self.assertEqual(
                                listed_problems(case_id, site, old, new), [])
        self.assertEqual(exercised, set(BOUND_LISTED_DIFFERENCES))
        self.assertEqual(compared, {s.id for s in RUNNABLE_BOUND_SITES})

    def test_covers_every_runnable_bound_site(self):
        calls = bound_calls(all_calls())
        self.assertEqual(len(calls), 10)
        shape = [c for c in calls
                 if (c.rel, c.kind) == (CONFIG_SHAPE_REL, "prose")]
        self.assertEqual(len(shape), 1)
        runnable = {(c.rel, c.unit) for c in calls if c not in shape}
        sites = {(s.rel, bound_live_unit(s)) for s in RUNNABLE_BOUND_SITES}
        self.assertEqual(len(RUNNABLE_BOUND_SITES), 9)
        self.assertEqual(runnable - sites, set())
        self.assertEqual(sites - runnable, set())
        self.assertEqual(set(CHANGED_SINCE_V215)
                         - {s.id for s in RUNNABLE_BOUND_SITES}, set())

    def test_clean_env_sample_holds_no_bound_variable_fence(self):
        picked = differential_selection()
        self.assertEqual(len(picked), len(DIFF_ROWS))
        for fence in picked:
            for var in BOUND_VARS:
                self.assertNotIn(var, fence.live)
                self.assertNotIn(var, fence.old)


def _mutant_unit(unit, var, replacement):
    """`unit` with its `[ -f "<var>" ]` check replaced; the replacement must
    change the text."""
    check = '[ -f "%s" ]' % var
    mutant = unit.replace(check, replacement)
    if mutant == unit:
        raise AssertionError("no %s to mutate in %r" % (check, unit[:80]))
    return mutant


class BoundVarMutants(unittest.TestCase):
    """Turning a live check back into `-n`, or removing it, lets the
    planted `__main__.py` run."""

    def _each(self, replacement, state, check):
        planted = PlantedRepo(self)
        root = tccv.PLUGIN_ROOT
        for site in RUNNABLE_BOUND_SITES:
            unit = _mutant_unit(bound_live_unit(site), site.var,
                                replacement(site.var))
            for shell in SHELLS:
                with self.subTest(site=site.id, shell=shell):
                    check(site, bound_run(site, unit, state, planted, root,
                                          shell))

    def test_dash_n_mutant_lets_a_directory_run(self):
        def check(site, result):
            if site.cls == "guard-fence-rebind":
                # The fence's own `[ -f "$VC_ROOT/scripts/guard.py" ]` rebind
                # empties GUARD_PY first, so only the static lock can see
                # this mutant here.
                self.assertEqual(result[0], [])
                mutant = _mutant_unit(bound_live_unit(site), site.var,
                                      '[ -n "%s" ]' % site.var)
                self.assertEqual(len(bound_var_guard_problems(
                    helper_calls("```bash\n" + mutant + "\n```\n",
                                 site.rel))), 1)
            else:
                self.assertIn(MAIN_RAN, result[0], result)
        self._each(lambda v: '[ -n "%s" ]' % v, "directory", check)

    def test_removed_check_lets_an_empty_path_run(self):
        def check(site, result):
            self.assertIn(MAIN_RAN, result[0], result)
        self._each(lambda v: "true", "empty", check)


# The owner's note on what helper safety covers (D-10), word for word. Both
# READMEs carry it as one paragraph; later documentation must not contradict
# it.
HELPER_SAFETY_NOTE = (
    "vibe-check prevents reviewed repositories from injecting Python startup "
    "code into its helpers and refuses helper calls with empty or missing "
    "paths. It trusts your Python interpreter and virtual environment, along "
    "with your Git and Node installations and configuration; it does not "
    "sandbox those prerequisites.")
PLUGIN_README = os.path.join(tccv.PLUGIN_ROOT, "README.md")
ROOT_README = os.path.join(tccv.REPO_ROOT, "README.md")
README_SITES = (PLUGIN_README, ROOT_README)
ROOT_README_HELPER_HEADING = (
    "**Also in v2.16.0 — helper and hook safety.**")
ROOT_README_HELPER_PHRASES = (
    "no switch", "VIBE_CHECK_PLUGIN_ROOT", "default settings",
    "separate terminal", "claude plugin uninstall vibe-check@thejuran",
    "claude plugin install vibe-check@thejuran")
SANDBOX_CLAIMS = ("sandboxes your", "isolates your interpreter")


def _collapse(text):
    return " ".join(text.split())


def _read_text(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def readme_note_problems(sites):
    """One problem per (path, text) whose text, with runs of whitespace
    collapsed, does not hold HELPER_SAFETY_NOTE."""
    return ["%s lacks the helper safety note" % path
            for path, text in sites
            if HELPER_SAFETY_NOTE not in _collapse(text)]


def root_readme_helper_block(text):
    """The root README's helper-safety block: its heading through the line
    before the next blank line; empty if the heading is absent."""
    start = text.find(ROOT_README_HELPER_HEADING)
    if start < 0:
        return ""
    end = text.find("\n\n", start)
    return text[start:] if end < 0 else text[start:end]


def _phase_69_text(path, text):
    """The text this phase adds to `path`: the whole plugin README, or the
    root README's helper-safety block."""
    if path == ROOT_README:
        return root_readme_helper_block(text)
    return text


class Readme(unittest.TestCase):
    """The owner's note is in both READMEs word for word, the root README
    says what a user will notice, and nothing claims a sandbox."""

    def sites(self):
        return [(path, _read_text(path)) for path in README_SITES]

    def test_note_is_verbatim_in_every_copy(self):
        self.assertEqual(readme_note_problems(self.sites()), [])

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

    def test_mutant_dropping_the_note_trips(self):
        def drop(text):
            collapsed = _collapse(text)
            self.assertIn(HELPER_SAFETY_NOTE, collapsed)
            return collapsed.replace(HELPER_SAFETY_NOTE, "")
        self._mutant_each_copy(drop)

    def test_mutant_rewording_the_note_trips(self):
        def reword(text):
            collapsed = _collapse(text)
            self.assertIn(HELPER_SAFETY_NOTE, collapsed)
            return collapsed.replace(
                HELPER_SAFETY_NOTE,
                HELPER_SAFETY_NOTE.replace("sandbox", "isolate"))
        self._mutant_each_copy(reword)

    def test_note_is_one_paragraph_in_every_copy(self):
        for path, text in self.sites():
            with self.subTest(path=path):
                paragraphs = [p for p in re.split(r"\n\s*\n", text)
                              if HELPER_SAFETY_NOTE in _collapse(p)]
                self.assertEqual(len(paragraphs), 1)

    def test_root_readme_names_what_users_notice(self):
        text = _read_text(ROOT_README)
        self.assertEqual(text.count(ROOT_README_HELPER_HEADING), 1)
        block = root_readme_helper_block(text)
        self.assertIn(HELPER_SAFETY_NOTE, _collapse(block))
        for phrase in ROOT_README_HELPER_PHRASES:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, block)

    def test_readmes_claim_no_sandbox(self):
        for path, text in self.sites():
            added = _phase_69_text(path, text)
            self.assertTrue(added.strip(), path)
            for claim in SANDBOX_CLAIMS:
                with self.subTest(path=path, claim=claim):
                    self.assertNotIn(claim, added)

    def test_plugin_readme_holds_no_helper_invocation(self):
        text = _read_text(PLUGIN_README)
        self.assertNotIn("python3", text)
        self.assertEqual(helper_calls(text, "README.md"), [])


if __name__ == "__main__":
    unittest.main()

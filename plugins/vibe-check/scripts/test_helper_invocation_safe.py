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

import json
import os
import re
import subprocess
import sys
import unittest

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


def hook_argv(hooks_json_path, root):
    """The argv Claude Code spawns for the PreToolUse hook entry of
    `hooks_json_path`, with `${CLAUDE_PLUGIN_ROOT}` replaced by `root` in
    each argument (exec form: no shell)."""
    with open(hooks_json_path, encoding="utf-8") as fh:
        hook = json.load(fh)["hooks"]["PreToolUse"][0]["hooks"][0]
    return [hook["command"]] + [a.replace("${CLAUDE_PLUGIN_ROOT}", root)
                                for a in hook["args"]]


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


if __name__ == "__main__":
    unittest.main()

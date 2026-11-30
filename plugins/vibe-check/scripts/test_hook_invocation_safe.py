"""The git-safety hook's start-up: no repository startup code, a missing
script blocks with recovery steps, and every decision is the 2.15.0 decision
(999.43, HELP-01, HELP-02).

HOW THE HOOK IS RUN HERE. Exactly as Claude Code runs an exec-form hook: the
PreToolUse entry of a hooks.json is turned into an argv list by
`thi.hook_argv` (`${CLAUDE_PLUGIN_ROOT}` replaced per argument, as plain
text) and spawned with no shell by `thi.spawn_hook`. Exit 2 blocks and its
stderr is the block message; any other exit, or a command that cannot start,
is a non-blocking error.

OLD SIDE. The literal 2.15.0 hooks.json and scripts, written byte for byte
from d5acc19 by `thi.materialize_v215`.

CANDIDATE SIDE. The live hooks/hooks.json with the live plugin root.

    HookFlags         the hook's Python call carries exactly `-E -s -X utf8`
    HookLocale        under a non-UTF-8 locale (ja_JP.eucJP) a review
                      agent's mutating command holding non-ASCII text is
                      still blocked (69-REVIEW CR-01: `-E` drops
                      PYTHONUTF8, and a stdin decode error allowed the call)
    HookPlanted       a repo's sitecustomize/usercustomize/__main__ and a
                      user-site usercustomize never run through the hook
    HookMissing       an empty, missing, stale or directory script path blocks
                      with one recovery line and runs no Python
    HookDifferential  every present-script decision equals 2.15.0 (rc, stdout,
                      stderr, block records), and the listed differences are
                      the only ones
    HookPathSafety    a plugin root holding a space, quotes, a backtick or
                      `$(...)` is data, never shell code
    HookResidual      `python3` missing: `sh` exits 127, a non-blocking error
                      (fails open, as 2.15.0's hook did)
"""

import json
import os
import shutil
import subprocess
import sys
import unittest

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import test_gitguard as tgg  # noqa: E402  (hook cases, payloads, blocks)
import test_helper_invocation_safe as thi  # noqa: E402  (old side, spawner)
import test_scope_bind_prose as tsbp  # noqa: E402  (temp dirs, clean env)

LIVE_ROOT = os.path.dirname(SCRIPTS_DIR)
LIVE_HOOKS_JSON = tgg.HOOKS_JSON
SCRIPT_REL = os.path.join("scripts", "gitguard.py")

RECOVERY_PIECES = (
    "vibe-check",
    "git-safety hook",
    "missing",
    "claude plugin uninstall vibe-check@thejuran",
    "claude plugin install vibe-check@thejuran",
    "separate terminal",
    "relaunch",
)

# The only ways the hook may differ from 2.15.0.
LISTED_DIFFERENCES = (
    "startup-code",
    "missing-script-message",
    "python3-missing-notice",
    "non-utf8-locale",
)

# A non-UTF-8 locale whose codec rejects the UTF-8 bytes of NON_ASCII_COMMAND
# (69-REVIEW CR-01 reproduction).
NON_UTF8_LOCALE = "ja_JP.eucJP"
NON_ASCII_COMMAND = "git stash pop # \u00e9\u2026"

CANNOT_START = "cannot-start"
REVIEW_AGENT = "vibe-check:bugs"
REPO_TOKEN = "<REPO>"
ROOT_TOKEN = "<PLUGIN_ROOT>"
PWNED = "PWNED"


def live_argv(root=LIVE_ROOT):
    return thi.hook_argv(LIVE_HOOKS_JSON, root)


def old_argv(old_root, root=None):
    return thi.hook_argv(os.path.join(old_root, thi.HOOK_REL),
                         old_root if root is None else root)


def start_outcome(argv, payload, cwd, env):
    """The hook's exit code, or CANNOT_START when its command cannot be
    found on the PATH of `env` (the spawn raises FileNotFoundError)."""
    try:
        rc, _out, _err = thi.spawn_hook(argv, payload, cwd, env)
    except FileNotFoundError:
        return CANNOT_START
    return rc


def clean_hook_env():
    """os.environ without git config, `GIT_*` or any `PYTHON*` variable."""
    env = tsbp.clean_env()
    for key in list(env):
        if key.startswith("PYTHON"):
            del env[key]
    return env


def locale_env(name=NON_UTF8_LOCALE):
    """clean_hook_env() with every locale category set to `name`."""
    env = clean_hook_env()
    env["LC_ALL"] = name
    return env


def non_utf8_locale_available(name=NON_UTF8_LOCALE):
    """True when `python3` on PATH really runs with the EUC-JP codec under
    LC_ALL=`name` (the locale is installed on this machine)."""
    try:
        proc = subprocess.run(
            ["python3", "-I", "-c",
             "import locale, sys; "
             "sys.stdout.write(locale.getpreferredencoding(False))"],
            env=locale_env(name), capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return False
    codec = proc.stdout.strip().upper().replace("-", "").replace("_", "")
    return proc.returncode == 0 and codec == "EUCJP"


def raw_payload(agent, command, cwd):
    """The hook payload as JSON text with non-ASCII kept as UTF-8 bytes
    (json.dumps' default \\u escapes would hide the decode problem)."""
    return json.dumps(tgg._payload(agent, command=command, cwd=cwd),
                      ensure_ascii=False)


def shipped_scripts():
    return sorted(name for name in os.listdir(SCRIPTS_DIR)
                  if name.endswith(".py") and not name.startswith("test_"))


def copy_scripts(root):
    dest = os.path.join(root, "scripts")
    os.makedirs(dest)
    for name in shipped_scripts():
        shutil.copyfile(os.path.join(SCRIPTS_DIR, name),
                        os.path.join(dest, name))


def sh_only_path(case):
    """A PATH folder holding only a link named `sh` to the real sh."""
    folder = tsbp._temp_dir(case, "hook-sh-only-")
    sh = shutil.which("sh")
    if sh is None:
        raise AssertionError("no sh on PATH")
    os.symlink(os.path.realpath(sh), os.path.join(folder, "sh"))
    return folder


def blocks(repo):
    return tgg._read_blocks(repo) if os.path.exists(tgg._blocks_path(repo)) \
        else []


def normalized(text, repo, root):
    return text.replace(repo, REPO_TOKEN).replace(root, ROOT_TOKEN)


def assert_recovery_line(case, rc, out, err, path):
    """Assert the missing-script block shape for script path `path`."""
    case.assertEqual(rc, 2, err)
    case.assertEqual(out, "")
    case.assertTrue(err.endswith("\n"), repr(err))
    case.assertEqual(err.count("\n"), 1, repr(err))
    for piece in RECOVERY_PIECES:
        case.assertIn(piece, err)
    case.assertIn("(%s)" % path, err)
    case.assertNotIn("Traceback", err)
    case.assertNotIn(thi.OLD_HOOK_MISSING, err)


def differential_cases():
    """(label, agent, tool, command, expected rc) for HOOK_CASES and each
    non-Bash guarded tool for a review agent and the main session."""
    cases = [("case %d" % i, agent, "Bash", cmd, rc)
             for i, (agent, cmd, rc) in enumerate(tgg.HOOK_CASES)]
    for tool in tgg.DENIED_NON_BASH_TOOLS:
        cases.append(("review " + tool, REVIEW_AGENT, tool, None, 2))
        cases.append(("main " + tool, None, tool, None, 0))
    return cases


class HookFlags(unittest.TestCase):
    def test_hook_call_carries_the_flags(self):
        with open(LIVE_HOOKS_JSON, encoding="utf-8") as fh:
            call = thi.hook_python_call(fh.read())
        self.assertEqual(thi.flag_problems([call]), [])
        self.assertEqual(thi.hook_flag_problems(call), [])
        self.assertEqual(call.options, ("-E", "-s", "-X", "utf8"))


class HookPlanted(unittest.TestCase):
    def test_no_startup_code_through_the_hook(self):
        payloads = (("main session allow", None, "git status", 0),
                    ("review agent deny", "vibe-check:compliance",
                     "git stash pop", 2),
                    ("review agent allow", "vibe-check:compliance",
                     "git log --oneline -5", 0))
        for label, agent, command, expected in payloads:
            with self.subTest(label):
                planted = thi.PlantedRepo(self)
                rc, out, err = thi.spawn_hook(
                    live_argv(),
                    tgg._payload(agent, command=command, cwd=planted.repo),
                    planted.repo, planted.env())
                self.assertEqual(planted.seen(), [])
                self.assertEqual(rc, expected, err)


@unittest.skipUnless(non_utf8_locale_available(),
                     NON_UTF8_LOCALE + " locale is not installed")
class HookLocale(unittest.TestCase):
    """69-REVIEW CR-01: the hook decides on the command, not on whether the
    locale codec can decode it."""

    def _run(self, argv, agent, command):
        repo = tgg._make_repo(self)
        return thi.spawn_hook(argv, raw_payload(agent, command, repo), repo,
                              locale_env())

    def test_review_agent_non_ascii_mutation_is_blocked(self):
        rc, _out, err = self._run(live_argv(), REVIEW_AGENT,
                                  NON_ASCII_COMMAND)
        self.assertEqual(rc, 2, err)
        self.assertNotIn("Traceback", err)

    def test_controls(self):
        cases = (("ascii mutation", REVIEW_AGENT, "git stash pop", 2),
                 ("non-ascii read-only", REVIEW_AGENT,
                  "git log --oneline -1 # \u00e9\u2026", 0),
                 ("main session non-ascii", None, NON_ASCII_COMMAND, 0))
        for label, agent, command, expected in cases:
            with self.subTest(label):
                rc, _out, err = self._run(live_argv(), agent, command)
                self.assertEqual(rc, expected, err)

    def test_mutant_without_utf8_mode_allows(self):
        with open(LIVE_HOOKS_JSON, encoding="utf-8") as fh:
            text = fh.read()
        mutant = text.replace("-s -X utf8 ", "-s ", 1)
        self.assertNotEqual(mutant, text)
        folder = tsbp._temp_dir(self, "hook-no-utf8-")
        path = os.path.join(folder, "hooks.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(mutant)
        rc, _out, err = self._run(thi.hook_argv(path, LIVE_ROOT),
                                  REVIEW_AGENT, NON_ASCII_COMMAND)
        self.assertEqual(rc, 0, err)


class HookMissing(unittest.TestCase):
    def _cases(self):
        absent = os.path.join(tsbp._temp_dir(self, "hook-absent-"), "gone")
        stale = tsbp._temp_dir(self, "hook-dir-")
        os.makedirs(os.path.join(stale, SCRIPT_REL))
        empty_arg = live_argv()
        empty_arg[-1] = ""
        return (("empty plugin root", live_argv("")),
                ("missing plugin root", live_argv(absent)),
                ("script is a directory", live_argv(stale)),
                ("empty script argument", empty_arg))

    def test_missing_script_blocks_with_recovery(self):
        for label, argv in self._cases():
            with self.subTest(label):
                planted = thi.PlantedRepo(self)
                rc, out, err = thi.spawn_hook(
                    argv,
                    tgg._payload(None, command="git status",
                                 cwd=planted.repo),
                    planted.repo, planted.env())
                self.assertEqual(planted.seen(), [])
                assert_recovery_line(self, rc, out, err, argv[-1])


class HookDifferential(unittest.TestCase):
    def setUp(self):
        self.old_root = thi.materialize_v215(self)

    def _side(self, argv_for_root, root, agent, tool, command):
        repo = tgg._make_repo(self)
        payload = tgg._payload(agent, tool=tool, command=command, cwd=repo)
        rc, out, err = thi.spawn_hook(argv_for_root(root), payload, repo,
                                      clean_hook_env())
        records = normalized(json.dumps(blocks(repo), sort_keys=True), repo,
                             root)
        return (rc, normalized(out, repo, root), normalized(err, repo, root),
                records)

    def test_must_not_differ_from_2_15_0(self):
        ran = 0
        for label, agent, tool, command, expected in differential_cases():
            with self.subTest(label, agent=agent, tool=tool, command=command):
                old = self._side(lambda r: old_argv(self.old_root, r),
                                 self.old_root, agent, tool, command)
                new = self._side(live_argv, LIVE_ROOT, agent, tool, command)
                self.assertEqual(new, old)
                self.assertEqual(new[0], expected, new[2])
                ran += 1
        self.assertGreaterEqual(
            ran, len(tgg.HOOK_CASES) + 2 * len(tgg.DENIED_NON_BASH_TOOLS))

    def test_listed_differences_and_no_others(self):
        self.assertEqual(LISTED_DIFFERENCES, ("startup-code",
                                              "missing-script-message",
                                              "python3-missing-notice",
                                              "non-utf8-locale"))

        with self.subTest("startup-code"):
            planted = thi.PlantedRepo(self)
            payload = tgg._payload(None, command="git status",
                                   cwd=planted.repo)
            rc, _out, err = thi.spawn_hook(old_argv(self.old_root), payload,
                                           planted.repo, planted.env())
            self.assertEqual(rc, 0, err)
            self.assertIn(thi.SITECUSTOMIZE_RAN, planted.seen())
            planted.reset()
            rc, _out, err = thi.spawn_hook(live_argv(), payload,
                                           planted.repo, planted.env())
            self.assertEqual(rc, 0, err)
            self.assertEqual(planted.seen(), [])

        with self.subTest("missing-script-message"):
            repo = tgg._make_repo(self)
            payload = tgg._payload(None, command="git status", cwd=repo)
            rc_old, _out, err_old = thi.spawn_hook(
                old_argv(self.old_root, ""), payload, repo, clean_hook_env())
            self.assertEqual(rc_old, 2, err_old)
            self.assertIn(thi.OLD_HOOK_MISSING, err_old)
            argv = live_argv("")
            rc, out, err = thi.spawn_hook(argv, payload, repo,
                                          clean_hook_env())
            assert_recovery_line(self, rc, out, err, argv[-1])

        with self.subTest("python3-missing-notice"):
            repo = tgg._make_repo(self)
            payload = tgg._payload(None, command="git status", cwd=repo)
            env = {"PATH": sh_only_path(self), "HOME": repo}
            old = start_outcome(old_argv(self.old_root), payload, repo, env)
            new = start_outcome(live_argv(), payload, repo, env)
            self.assertEqual(old, CANNOT_START)
            self.assertEqual(new, 127)
            self.assertNotEqual(old, 2)
            self.assertNotEqual(new, 2)


    @unittest.skipUnless(non_utf8_locale_available(),
                         NON_UTF8_LOCALE + " locale is not installed")
    def test_listed_difference_non_utf8_locale(self):
        # 2.15.0 (no PYTHONUTF8 set) failed to decode the command under a
        # non-UTF-8 locale and allowed it; the candidate blocks it.
        for label, argv_for_root, root in (
                ("old", lambda r: old_argv(self.old_root, r), self.old_root),
                ("new", live_argv, LIVE_ROOT)):
            repo = tgg._make_repo(self)
            rc, _out, err = thi.spawn_hook(
                argv_for_root(root),
                raw_payload(REVIEW_AGENT, NON_ASCII_COMMAND, repo), repo,
                locale_env())
            with self.subTest(label):
                self.assertEqual(rc, 0 if label == "old" else 2, err)


class HookPathSafety(unittest.TestCase):
    ODD_NAMES = (("space", "plugin root"),
                 ("single quote", "plugin'root"),
                 ("double quote", 'plugin"root'),
                 ("backtick", "plugin`touch PWNED`root"),
                 ("substitution", "plugin$(touch PWNED)root"))
    SAMPLED = (0, 4, 5, 7)

    def _no_pwned(self, *folders):
        for folder in folders:
            self.assertFalse(os.path.exists(os.path.join(folder, PWNED)),
                             folder)

    def test_unusual_plugin_paths(self):
        for label, name in self.ODD_NAMES:
            with self.subTest(label):
                base = tsbp._temp_dir(self, "hook-odd-")
                root = os.path.join(base, name)
                os.makedirs(root)
                copy_scripts(root)
                for index in self.SAMPLED:
                    agent, command, expected = tgg.HOOK_CASES[index]
                    repo = tgg._make_repo(self)
                    rc, _out, err = thi.spawn_hook(
                        live_argv(root),
                        tgg._payload(agent, command=command, cwd=repo),
                        repo, clean_hook_env())
                    self.assertEqual(rc, expected, (command, err))
                    self._no_pwned(repo, root, base)

                bare = os.path.join(base, "bare-" + name)
                os.makedirs(bare)
                repo = tgg._make_repo(self)
                argv = live_argv(bare)
                rc, out, err = thi.spawn_hook(
                    argv, tgg._payload(None, command="git status", cwd=repo),
                    repo, clean_hook_env())
                assert_recovery_line(self, rc, out, err, argv[-1])
                self._no_pwned(repo, bare, base)


class HookResidual(unittest.TestCase):
    def test_python3_missing_is_non_blocking(self):
        old_root = thi.materialize_v215(self)
        repo = tgg._make_repo(self)
        payload = tgg._payload(None, command="git status", cwd=repo)
        env = {"PATH": sh_only_path(self), "HOME": repo}
        self.assertEqual(start_outcome(live_argv(), payload, repo, env), 127)
        self.assertEqual(start_outcome(old_argv(old_root), payload, repo, env),
                         CANNOT_START)


if __name__ == "__main__":
    unittest.main()

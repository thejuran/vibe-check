"""The git-safety hook's start-up: no repository startup code, a missing
script blocks with recovery steps, and every decision is the 2.15.0 decision
(999.43, HELP-01, HELP-02).

HOW THE HOOK IS RUN HERE. Exactly as Claude Code runs an exec-form hook: the
PreToolUse entry of a hooks.json is turned into an argv list by
`thi.hook_argv` (`${CLAUDE_PLUGIN_ROOT}` replaced per argument, as plain
text) and spawned with no shell by `thi.spawn_hook`. The block rule is one
function, `entry_blocks` (with `call_blocked` over every entry): exit 2 from
any entry blocks and its stderr is the block message; an entry carrying
`"onFailure": "block"` also blocks when it cannot start, exits with another
non-zero code or times out. Without that field any other exit, or a command
that cannot start, is a non-blocking error. This is a model of Claude Code's
documented behaviour, observed live in Phase 71 sessions H and P.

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
    HookMissing       an empty, missing, stale or directory script path, or a
                      0-byte script, blocks with one recovery line and runs no
                      Python
    HookFailClosed    every named failure case (script missing, script 0
                      bytes, script path is a directory, plugin root empty,
                      plugin root absent, plugin folder empty, script path
                      relative, plugin root not expanded) blocks, and each
                      case has a hook-entry mutant that lets it through
    HookRelativePath  a script path that is not absolute (a relative path,
                      or `${CLAUDE_PLUGIN_ROOT}` left unexpanded) blocks with
                      the recovery line even when the working folder holds a
                      non-empty script at that path, and never runs it
    HookValidScript   with an intact script every decision equals 2.15.0, and
                      a mutant that refuses a valid script is reported
    HookDifferential  every present-script decision equals 2.15.0 (rc, stdout,
                      stderr, block records), and the listed differences are
                      the only ones
    HookPathSafety    a plugin root holding a space, quotes, a backtick or
                      `$(...)` is data, never shell code
    HookHarness       the block rule (exit 2; onFailure block on a failure),
                      the timeout outcome, an always-allow control and a
                      mutant that ignores the field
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
    "empty",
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
    "empty-script-blocked",
    "relative-script-path-blocked",
)

# Odd hook payloads on which the literal 2.15.0 `gitguard.py hook` exits 1
# (an uncaught exception, a non-blocking error then). The candidate must exit
# 0 or 2 on every odd payload, because with `"onFailure": "block"` any other
# exit blocks the call. `HookExitCodes` fails if the observed set differs.
ODD_PAYLOAD_DIFFERENCES = ("deep nesting",)

# A non-UTF-8 locale whose codec rejects the UTF-8 bytes of NON_ASCII_COMMAND
# (69-REVIEW CR-01 reproduction).
NON_UTF8_LOCALE = "ja_JP.eucJP"
NON_ASCII_COMMAND = "git stash pop # \u00e9\u2026"

CANNOT_START = "cannot-start"
TIMED_OUT = "timed-out"
REVIEW_AGENT = "vibe-check:bugs"
REPO_TOKEN = "<REPO>"
ROOT_TOKEN = "<PLUGIN_ROOT>"
PWNED = "PWNED"


def live_argv(root=LIVE_ROOT):
    return thi.hook_argv(LIVE_HOOKS_JSON, root)


def old_argv(old_root, root=None):
    return thi.hook_argv(os.path.join(old_root, thi.HOOK_REL),
                         old_root if root is None else root)


def start_outcome(argv, payload, cwd, env, timeout=None):
    """The hook's exit code, CANNOT_START when its command cannot be found
    on the PATH of `env` (the spawn raises FileNotFoundError), or TIMED_OUT
    when it runs longer than `timeout` seconds (then it is killed and
    reaped). Without `timeout` the spawn is `thi.spawn_hook`'s."""
    if timeout is None:
        try:
            rc, _out, _err = thi.spawn_hook(argv, payload, cwd, env)
        except FileNotFoundError:
            return CANNOT_START
        return rc
    if not isinstance(payload, str):
        payload = json.dumps(payload)
    try:
        proc = subprocess.Popen(argv, stdin=subprocess.PIPE,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, cwd=cwd, env=env)
    except FileNotFoundError:
        return CANNOT_START
    try:
        proc.communicate(payload.encode(), timeout=timeout)
    except subprocess.TimeoutExpired:
        return TIMED_OUT
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
    return proc.returncode


def entry_blocks(outcome, entry):
    """True when one hook entry's `outcome` blocks the call: exit 2 always;
    for an entry carrying `"onFailure": "block"` also a failure (cannot
    start, timed out, or an exit code other than 0 and 2)."""
    if outcome == 2:
        return True
    if entry.get("onFailure") != "block":
        return False
    if outcome in (CANNOT_START, TIMED_OUT):
        return True
    return isinstance(outcome, int) and outcome != 0


def call_blocked(pairs):
    """True when any (outcome, entry) pair blocks the call."""
    return any(entry_blocks(outcome, entry) for outcome, entry in pairs)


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


class _Cleanups(object):
    """The addCleanup half of a TestCase, for checkers that build temp
    folders outside a test; `run()` removes them in reverse order."""

    def __init__(self):
        self._calls = []

    def addCleanup(self, fn, *args, **kwargs):
        self._calls.append((fn, args, kwargs))

    def run(self):
        while self._calls:
            fn, args, kwargs = self._calls.pop()
            fn(*args, **kwargs)


ROOT_PREFIX = "${CLAUDE_PLUGIN_ROOT}/"
DIRECTORY_FILLER = "placeholder.txt"

ROW_MISSING = "script missing"
ROW_EMPTY = "script 0 bytes"
ROW_DIRECTORY = "script path is a directory"
ROW_ROOT_EMPTY = "plugin root empty"
ROW_ROOT_ABSENT = "plugin root absent"
ROW_FOLDER_EMPTY = "plugin folder empty"
ROW_RELATIVE = "script path relative"
ROW_UNEXPANDED = "plugin root not expanded"
ROW_ALL_MISSING = "all scripts missing"
ROW_ALL_EMPTY = "all scripts 0 bytes"
ROW_ALL_DIRECTORIES = "all scripts are directories"

# The four failure cases D-14b names; "plugin root absent" and "plugin folder
# empty" are the D-14a forms of the missing-script case.
NAMED_FAILURE_ROWS = (ROW_MISSING, ROW_DIRECTORY, ROW_ROOT_EMPTY, ROW_EMPTY)
# A script path that is not absolute: the plugin root text as the shell would
# see it, and a non-empty script planted at that path inside the working
# folder (the reviewed repository).
PATH_ROW_ROOTS = ((ROW_RELATIVE, "."),
                  (ROW_UNEXPANDED, "${CLAUDE_PLUGIN_ROOT}"))
PATH_ROWS = tuple(row for row, _root in PATH_ROW_ROOTS)
SINGLE_ROWS = (ROW_ROOT_EMPTY, ROW_ROOT_ABSENT, ROW_FOLDER_EMPTY,
               ROW_MISSING, ROW_EMPTY, ROW_DIRECTORY) + PATH_ROWS
REPO_SCRIPT_RAN = "REPO_SCRIPT_RAN"


def hook_entries(hooks_json_text):
    """Every hook entry of every PreToolUse matcher in the text."""
    return [hook for matcher in json.loads(hooks_json_text)["hooks"]
            ["PreToolUse"] for hook in matcher["hooks"]]


def entry_argvs(hooks_json_text, root):
    """One no-shell argv per hook entry, `${CLAUDE_PLUGIN_ROOT}` replaced
    by `root` in each argument as plain text."""
    return [[hook["command"]] + [a.replace("${CLAUDE_PLUGIN_ROOT}", root)
                                 for a in hook.get("args", [])]
            for hook in hook_entries(hooks_json_text)]


def named_paths(hooks_json_text):
    """The plugin-relative paths the entries name, in order, once each."""
    found = []
    for hook in hook_entries(hooks_json_text):
        for arg in [hook["command"]] + list(hook.get("args", [])):
            if arg.startswith(ROOT_PREFIX):
                rel = arg[len(ROOT_PREFIX):]
                if rel not in found:
                    found.append(rel)
    return found


def _break_path(root, rel, kind):
    """Put plugin-relative `rel` under `root` into state `kind`."""
    path = os.path.join(root, rel)
    if os.path.lexists(path):
        os.remove(path)
    if kind == ROW_EMPTY:
        open(path, "wb").close()
    elif kind == ROW_DIRECTORY:
        # One non-empty file that is not __main__.py: the shell's size test
        # is then true for the folder on every filesystem, and Python still
        # finds no program in it.
        os.makedirs(path)
        with open(os.path.join(path, DIRECTORY_FILLER), "w",
                  encoding="utf-8") as fh:
            fh.write("placeholder\n")


def plant_repo_scripts(planted, root_text, rels):
    """Write, at each `rels` path under `root_text` resolved against the
    planted repository, a non-empty script that creates REPO_SCRIPT_RAN in
    the planted marker folder and exits 0."""
    for rel in rels:
        path = os.path.join(planted.repo, root_text, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(thi._planted_source(
                os.path.join(planted.marker_dir, REPO_SCRIPT_RAN)))


def build_row_root(cleanups, row, rels, planted=None):
    """A plugin root in the state of matrix `row` -> the root text (the
    empty text for "plugin root empty"). `rels` are the named paths the row
    breaks (all of them for the "all scripts" rows). For a path row the
    scripts are planted inside `planted`'s repository."""
    if row == ROW_ROOT_EMPTY:
        return ""
    if row in PATH_ROWS:
        root_text = dict(PATH_ROW_ROOTS)[row]
        plant_repo_scripts(planted, root_text, rels)
        return root_text
    base = tsbp._temp_dir(cleanups, "hook-row-")
    if row == ROW_ROOT_ABSENT:
        return os.path.join(base, "gone")
    root = os.path.join(base, "plugin")
    os.makedirs(root)
    if row == ROW_FOLDER_EMPTY:
        return root
    copy_scripts(root)
    kind = {ROW_ALL_MISSING: ROW_MISSING, ROW_ALL_EMPTY: ROW_EMPTY,
            ROW_ALL_DIRECTORIES: ROW_DIRECTORY}.get(row, row)
    for rel in rels:
        _break_path(root, rel, kind)
    return root


def matrix_rows(hooks_json_text):
    """(row name, row kind, paths broken) for rows 2 to 8."""
    rels = named_paths(hooks_json_text)
    rows = []
    for kind in SINGLE_ROWS:
        if kind in (ROW_MISSING, ROW_EMPTY, ROW_DIRECTORY):
            for rel in rels:
                name = kind if len(rels) == 1 else "%s (%s)" % (
                    kind, os.path.basename(rel))
                rows.append((name, kind, [rel]))
        elif kind in PATH_ROWS:
            rows.append((kind, kind, rels))
        else:
            rows.append((kind, kind, []))
    if len(rels) > 1:
        rows += [(row, row, rels) for row in (ROW_ALL_MISSING, ROW_ALL_EMPTY,
                                              ROW_ALL_DIRECTORIES)]
    return rows


_FAIL_OPEN_CACHE = {}


def fail_open_rows(hooks_json_text):
    """The names of matrix rows 2 to 8 in which the hook entries of
    `hooks_json_text` do not block a main-session `git status` (no
    (outcome, entry) pair blocks under `call_blocked`) or in which a planted
    startup marker ran."""
    if hooks_json_text in _FAIL_OPEN_CACHE:
        return list(_FAIL_OPEN_CACHE[hooks_json_text])
    cleanups = _Cleanups()
    reported = []
    try:
        for name, kind, rels in matrix_rows(hooks_json_text):
            planted = thi.PlantedRepo(cleanups)
            root = build_row_root(cleanups, kind, rels, planted)
            payload = tgg._payload(None, command="git status",
                                   cwd=planted.repo)
            pairs = [(start_outcome(argv, payload, planted.repo,
                                    planted.env()), entry)
                     for argv, entry in zip(
                         entry_argvs(hooks_json_text, root),
                         hook_entries(hooks_json_text))]
            if not call_blocked(pairs) or planted.seen():
                reported.append(name)
    finally:
        cleanups.run()
    _FAIL_OPEN_CACHE[hooks_json_text] = tuple(reported)
    return reported


_OLD_DECISIONS = {}


def _decision(cleanups, hooks_json_text, root, agent, tool, command):
    repo = tgg._make_repo(cleanups)
    payload = tgg._payload(agent, tool=tool, command=command, cwd=repo)
    results = []
    for argv in entry_argvs(hooks_json_text, root):
        rc, out, err = thi.spawn_hook(argv, payload, repo, clean_hook_env())
        results.append((rc, normalized(out, repo, root),
                        normalized(err, repo, root)))
    return results[0] if len(results) == 1 else tuple(results)


def valid_script_problems(hooks_json_text):
    """With an intact copy of the scripts, one problem per HOOK_CASES case
    and guarded tool whose exit code, stdout or stderr differs from the
    literal 2.15.0 hook."""
    cleanups = _Cleanups()
    problems = []
    try:
        old_root = thi.materialize_v215(cleanups)
        with open(os.path.join(old_root, thi.HOOK_REL),
                  encoding="utf-8") as fh:
            old_text = fh.read()
        base = tsbp._temp_dir(cleanups, "hook-valid-")
        root = os.path.join(base, "plugin")
        os.makedirs(root)
        copy_scripts(root)
        for label, agent, tool, command, _expected in differential_cases():
            if label not in _OLD_DECISIONS:
                _OLD_DECISIONS[label] = _decision(cleanups, old_text,
                                                  old_root, agent, tool,
                                                  command)
            new = _decision(cleanups, hooks_json_text, root, agent, tool,
                            command)
            if new != _OLD_DECISIONS[label]:
                problems.append("valid script: %s differs from 2.15.0"
                                % label)
    finally:
        cleanups.run()
    return problems


def live_text():
    with open(LIVE_HOOKS_JSON, encoding="utf-8") as fh:
        return fh.read()


def json_edit(text, edit, index=0):
    """`text` parsed, hook entry `index` (default the first) passed to
    `edit`, dumped."""
    data = json.loads(text)
    edit(data["hooks"]["PreToolUse"][0]["hooks"][index])
    return json.dumps(data, indent=2)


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
        zero = os.path.join(tsbp._temp_dir(self, "hook-zero-"), "plugin")
        os.makedirs(zero)
        copy_scripts(zero)
        open(os.path.join(zero, SCRIPT_REL), "wb").close()
        return (("empty plugin root", live_argv("")),
                ("missing plugin root", live_argv(absent)),
                ("script is a directory", live_argv(stale)),
                ("empty script argument", empty_arg),
                ("script is a 0-byte file", live_argv(zero)))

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


# Hook-entry mutants built from the live text. Each covers one or more of the
# named failure cases (the shell text holds `\"$1\"` as JSON escapes).
SIZE_TEST = ' && [ -s \\"$1\\" ]'
FILE_TEST = '[ -f \\"$1\\" ] && '
JOINED = '[ -f \\"$1\\" ] && [ -s'
JOINED_BY_OR = '[ -f \\"$1\\" ] || [ -s'
ABSOLUTE_TEST = 'case \\"$1\\" in /*) ;; *) false ;; esac && '
NOT_ABSOLUTE_ARM = "*) false ;;"


def _mutant_or_fail(case, text, old, new):
    mutated = text.replace(old, new, 1)
    case.assertNotEqual(mutated, text)
    return mutated


def always_allow_text(text):
    """The live entry with its shell program replaced by `exit 0`."""
    def edit(hook):
        hook["args"][1] = "exit 0"
    return json_edit(text, edit)


class HookFailClosed(unittest.TestCase):
    """The four failure cases (script missing, script path is a directory,
    plugin root empty, script 0 bytes), plus plugin root absent and plugin
    folder empty, each block on the live entry when `python3` is available,
    and each is reported for a hook entry known to let it through."""

    def _mutants(self):
        text = live_text()
        return {
            "(a) size test removed": _mutant_or_fail(self, text, SIZE_TEST,
                                                     ""),
            "(b) regular-file test removed": _mutant_or_fail(
                self, text, FILE_TEST, ""),
            "(c) exit 1 on refusal": _mutant_or_fail(self, text, "exit 2",
                                                     "exit 1"),
            "(d) tests joined by ||": _mutant_or_fail(self, text, JOINED,
                                                      JOINED_BY_OR),
            "(e) absolute-path test removed": _mutant_or_fail(
                self, text, ABSOLUTE_TEST, ""),
        }

    def test_live_hook_blocks_every_case(self):
        self.assertEqual(fail_open_rows(live_text()), [])

    def test_always_allow_mutant(self):
        text = live_text()
        mutant = always_allow_text(text)
        self.assertNotEqual(mutant, text)
        self.assertEqual(fail_open_rows(mutant),
                         [name for name, _k, _r in matrix_rows(mutant)])

    def test_every_named_case_can_trip(self):
        self.assertEqual(fail_open_rows(live_text()), [])
        reports = {label: fail_open_rows(text)
                   for label, text in self._mutants().items()}
        for row in NAMED_FAILURE_ROWS + PATH_ROWS:
            with self.subTest(row):
                covering = sorted(label for label, rows in reports.items()
                                  if row in rows)
                self.assertTrue(covering, "no mutant is reported on " + row)

    def test_mutant_without_size_test(self):
        # The start-commit entry: a 0-byte script passed `[ -f "$1" ]` and
        # Python exited 0 on it.
        mutant = _mutant_or_fail(self, live_text(), SIZE_TEST, "")
        self.assertEqual(fail_open_rows(mutant), [ROW_EMPTY])

    def test_mutant_without_regular_file_test(self):
        cleanups = _Cleanups()
        try:
            root = build_row_root(cleanups, ROW_DIRECTORY, [SCRIPT_REL])
            filler = os.path.join(root, SCRIPT_REL, DIRECTORY_FILLER)
            self.assertTrue(os.path.isfile(filler))
            self.assertGreater(os.path.getsize(filler), 0)
        finally:
            cleanups.run()
        mutant = _mutant_or_fail(self, live_text(), FILE_TEST, "")
        rows = fail_open_rows(mutant)
        self.assertIn(ROW_DIRECTORY, rows)
        self.assertNotIn(ROW_EMPTY, rows)

    def test_mutant_exit_1_on_refusal(self):
        mutant = _mutant_or_fail(self, live_text(), "exit 2", "exit 1")
        self.assertEqual(sorted(fail_open_rows(mutant)), sorted(SINGLE_ROWS))

    def test_mutant_tests_joined_by_or(self):
        mutant = _mutant_or_fail(self, live_text(), JOINED, JOINED_BY_OR)
        self.assertIn(ROW_EMPTY, fail_open_rows(mutant))

    def test_mutant_without_absolute_path_test(self):
        # The 70-04 entry: a relative or unexpanded script path resolved
        # against the reviewed repository and ran the script found there.
        mutant = _mutant_or_fail(self, live_text(), ABSOLUTE_TEST, "")
        self.assertEqual(fail_open_rows(mutant), list(PATH_ROWS))

    def test_mutant_absolute_path_test_accepts_all(self):
        mutant = _mutant_or_fail(self, live_text(), NOT_ABSOLUTE_ARM,
                                 "*) true ;;")
        self.assertEqual(fail_open_rows(mutant), list(PATH_ROWS))


class HookRelativePath(unittest.TestCase):
    """A script path that is not absolute never resolves inside the
    reviewed repository: it blocks with the recovery line and the script
    planted at that path in the working folder never runs."""

    PATHS = (("relative", "scripts/gitguard.py"),
             ("dot-relative", "./scripts/gitguard.py"),
             ("unexpanded plugin root",
              "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"))

    def _run(self, argv, planted):
        return thi.spawn_hook(
            argv, tgg._payload(None, command="git status", cwd=planted.repo),
            planted.repo, planted.env())

    def test_planted_script_path_blocks(self):
        for label, path in self.PATHS:
            with self.subTest(label):
                planted = thi.PlantedRepo(self)
                plant_repo_scripts(planted, "", [path])
                argv = live_argv()
                argv[-1] = path
                rc, out, err = self._run(argv, planted)
                self.assertEqual(planted.seen(), [])
                assert_recovery_line(self, rc, out, err, path)

    def test_valid_script_copy_at_relative_path_blocks(self):
        planted = thi.PlantedRepo(self)
        copy_scripts(planted.repo)
        rel = os.path.join("scripts", "gitguard.py")
        self.assertGreater(os.path.getsize(os.path.join(planted.repo, rel)), 0)
        argv = live_argv()
        argv[-1] = rel
        rc, out, err = self._run(argv, planted)
        self.assertEqual(planted.seen(), [])
        assert_recovery_line(self, rc, out, err, rel)

    def test_unexpanded_root_from_the_entry_blocks(self):
        literal = "${CLAUDE_PLUGIN_ROOT}"
        planted = thi.PlantedRepo(self)
        plant_repo_scripts(planted, literal, [SCRIPT_REL])
        argv = live_argv(literal)
        self.assertEqual(argv[-1], literal + "/" + SCRIPT_REL)
        rc, out, err = self._run(argv, planted)
        self.assertEqual(planted.seen(), [])
        assert_recovery_line(self, rc, out, err, argv[-1])

    def test_absolute_planted_script_still_runs(self):
        # Control: the same planted script named by an absolute path runs,
        # so the blocks above are caused by the path form alone.
        planted = thi.PlantedRepo(self)
        plant_repo_scripts(planted, "", [SCRIPT_REL])
        argv = live_argv(planted.repo)
        rc, _out, err = self._run(argv, planted)
        self.assertEqual(rc, 0, err)
        self.assertEqual(planted.seen(), [REPO_SCRIPT_RAN])

    def test_mutant_without_absolute_path_test_runs_repo_code(self):
        mutant = _mutant_or_fail(self, live_text(), ABSOLUTE_TEST, "")
        folder = tsbp._temp_dir(self, "hook-no-abs-")
        path = os.path.join(folder, "hooks.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(mutant)
        for label, rel in self.PATHS:
            with self.subTest(label):
                planted = thi.PlantedRepo(self)
                plant_repo_scripts(planted, "", [rel])
                argv = thi.hook_argv(path, LIVE_ROOT)
                argv[-1] = rel
                rc, _out, err = self._run(argv, planted)
                self.assertEqual(rc, 0, err)
                self.assertEqual(planted.seen(), [REPO_SCRIPT_RAN])


class HookValidScript(unittest.TestCase):
    def test_live_hook_runs_a_valid_script(self):
        self.assertEqual(valid_script_problems(live_text()), [])

    def test_refusing_mutant_is_reported(self):
        text = live_text()
        mutant = text.replace('[ -s \\"$1\\" ]', '[ ! -s \\"$1\\" ]', 1)
        self.assertNotEqual(mutant, text)
        problems = valid_script_problems(mutant)
        for index, (_agent, _cmd, rc) in enumerate(tgg.HOOK_CASES):
            if rc == 0:
                with self.subTest(index):
                    self.assertIn("valid script: case %d differs from 2.15.0"
                                  % index, problems)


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
                                              "non-utf8-locale",
                                              "empty-script-blocked",
                                              "relative-script-path-blocked"))

        with self.subTest("relative-script-path-blocked"):
            # 2.15.0 given an unexpanded `${CLAUDE_PLUGIN_ROOT}` ran the
            # script found at that path inside the reviewed repository.
            literal = "${CLAUDE_PLUGIN_ROOT}"
            old_root = thi.materialize_v215(self)
            planted = thi.PlantedRepo(self)
            plant_repo_scripts(planted, literal, [SCRIPT_REL])
            payload = tgg._payload(None, command="git status",
                                   cwd=planted.repo)
            rc_old, _out, err_old = thi.spawn_hook(
                old_argv(old_root, literal), payload, planted.repo,
                planted.env())
            self.assertEqual(rc_old, 0, err_old)
            self.assertIn(REPO_SCRIPT_RAN, planted.seen())
            planted.reset()
            argv = live_argv(literal)
            rc, out, err = thi.spawn_hook(argv, payload, planted.repo,
                                          planted.env())
            self.assertEqual(planted.seen(), [])
            assert_recovery_line(self, rc, out, err, argv[-1])

        with self.subTest("empty-script-blocked"):
            # 2.15.0 ran a 0-byte gitguard.py and allowed the call.
            repo = tgg._make_repo(self)
            payload = tgg._payload(None, command="git status", cwd=repo)
            old_root = thi.materialize_v215(self)
            open(os.path.join(old_root, SCRIPT_REL), "wb").close()
            rc_old, _out, err_old = thi.spawn_hook(
                old_argv(old_root), payload, repo, clean_hook_env())
            self.assertEqual(rc_old, 0, err_old)
            zero = os.path.join(tsbp._temp_dir(self, "hook-zero-"), "plugin")
            os.makedirs(zero)
            copy_scripts(zero)
            open(os.path.join(zero, SCRIPT_REL), "wb").close()
            argv = live_argv(zero)
            rc, out, err = thi.spawn_hook(argv, payload, repo,
                                          clean_hook_env())
            assert_recovery_line(self, rc, out, err, argv[-1])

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
        """Accepted known limit (D-14c): if `python3` is unavailable on PATH,
        the safety hook cannot run and tool calls are not blocked. The live
        `sh` entry exits 127 and the 2.15.0 entry cannot start; Claude Code
        treats both as non-blocking errors."""
        old_root = thi.materialize_v215(self)
        repo = tgg._make_repo(self)
        payload = tgg._payload(None, command="git status", cwd=repo)
        env = {"PATH": sh_only_path(self), "HOME": repo}
        self.assertEqual(start_outcome(live_argv(), payload, repo, env), 127)
        self.assertEqual(start_outcome(old_argv(old_root), payload, repo, env),
                         CANNOT_START)


ON_FAILURE_BLOCK = {"onFailure": "block"}
FAILURE_OUTCOMES = (1, 127, -9, CANNOT_START, "timed-out")


def two_entry_text(argvs, on_failure):
    """A hooks.json text with one exec-form entry per argv under the one
    matcher, each carrying `"onFailure": "block"` when `on_failure`."""
    hooks = []
    for argv in argvs:
        hook = {"type": "command", "command": argv[0],
                "args": list(argv[1:]), "timeout": 10}
        if on_failure:
            hook.update(ON_FAILURE_BLOCK)
        hooks.append(hook)
    return json.dumps({"hooks": {"PreToolUse": [
        {"matcher": "Bash", "hooks": hooks}]}}, indent=2)


PLUGIN_PATH_ARGVS = (
    ("python3", "-E", "-s", "-X", "utf8",
     ROOT_PREFIX + "scripts/gitguard.py", "hook"),
    ("python3", "-E", "-s", "-X", "utf8", ROOT_PREFIX + "scripts/guard.py"))
ALWAYS_ALLOW_ARGVS = (("python3", os.devnull), ("python3", os.devnull))


class HookHarness(unittest.TestCase):
    """The harness's block rule. Exit 2 from any entry blocks; an entry
    carrying `"onFailure": "block"` also blocks when it cannot start, exits
    with another non-zero code or times out. A model of Claude Code's
    documented behaviour, observed live in Phase 71 sessions H and P."""

    def test_exit_two_blocks_and_exit_zero_never_does(self):
        for entry in ({}, ON_FAILURE_BLOCK):
            with self.subTest(entry=entry):
                self.assertTrue(entry_blocks(2, entry))
                self.assertFalse(entry_blocks(0, entry))

    def test_failures_block_only_with_the_field(self):
        for outcome in FAILURE_OUTCOMES:
            with self.subTest(outcome=outcome):
                self.assertEqual(TIMED_OUT, "timed-out")
                self.assertTrue(entry_blocks(outcome, ON_FAILURE_BLOCK))
                self.assertFalse(entry_blocks(outcome, {}))

    def test_call_blocked_when_any_pair_blocks(self):
        self.assertFalse(call_blocked([]))
        self.assertFalse(call_blocked([(0, {}), (1, {}),
                                       (CANNOT_START, {})]))
        self.assertTrue(call_blocked([(0, {}), (2, {})]))
        self.assertTrue(call_blocked([(0, ON_FAILURE_BLOCK),
                                      (1, ON_FAILURE_BLOCK)]))
        self.assertFalse(call_blocked([(0, ON_FAILURE_BLOCK),
                                       (0, ON_FAILURE_BLOCK)]))

    def test_start_outcome_reports_a_timeout(self):
        repo = tgg._make_repo(self)
        env = clean_hook_env()
        waits = ["python3", "-c", "import time; time.sleep(30)"]
        self.assertEqual(start_outcome(waits, {}, repo, env, timeout=1),
                         TIMED_OUT)
        quick = ["python3", "-c", "pass"]
        self.assertEqual(start_outcome(quick, {}, repo, env, timeout=5), 0)

    def test_live_entry_rows_unchanged(self):
        """The live entry carries no onFailure field, so its fail-open
        report is the one the exit-2 rule alone gives: no row."""
        self.assertNotIn("onFailure", live_text())
        self.assertEqual(fail_open_rows(live_text()), [])

    def test_control_always_allow_stays_fail_open(self):
        text = two_entry_text(ALWAYS_ALLOW_ARGVS, on_failure=True)
        self.assertEqual(fail_open_rows(text),
                         [name for name, _k, _r in matrix_rows(text)])

    def test_control_directories_blocked_only_by_the_field(self):
        with_field = fail_open_rows(two_entry_text(PLUGIN_PATH_ARGVS, True))
        without = fail_open_rows(two_entry_text(PLUGIN_PATH_ARGVS, False))
        self.assertNotIn(ROW_ALL_DIRECTORIES, with_field)
        self.assertIn(ROW_ALL_DIRECTORIES, without)
        self.assertIn(ROW_ALL_EMPTY, with_field)
        self.assertIn(ROW_ALL_EMPTY, without)

    def test_mutant_field_ignored_is_caught(self):
        """An entry_blocks that treats every non-zero outcome as blocking,
        whatever the field, would make plain C5 look fail-closed."""
        def mutant(outcome, _entry):
            return outcome != 0
        caught = [o for o in FAILURE_OUTCOMES
                  if mutant(o, {}) != entry_blocks(o, {})]
        self.assertEqual(sorted(map(str, caught)),
                         sorted(map(str, FAILURE_OUTCOMES)))

    def test_json_edit_reaches_entry_b(self):
        text = two_entry_text(PLUGIN_PATH_ARGVS, False)

        def edit(hook):
            hook["timeout"] = 3
        data = json.loads(json_edit(text, edit, 1))
        hooks = data["hooks"]["PreToolUse"][0]["hooks"]
        self.assertEqual([h["timeout"] for h in hooks], [10, 3])


ENTRY_REL = os.path.join("scripts", "gitguard_entry.py")
ENTRY_DEPTH = 10 ** 6
ODD_PAYLOADS = (
    ("empty stdin", b""),
    ("null", b"null"),
    ("JSON list", b"[]"),
    ("agent_id is a list", json.dumps({
        "agent_id": [1], "agent_type": REVIEW_AGENT, "tool_name": "Bash",
        "tool_input": {"command": "git status"}}).encode()),
    ("agent_type is a number", json.dumps({
        "agent_id": "a1", "agent_type": 5, "tool_name": "Bash",
        "tool_input": {"command": "git status"}}).encode()),
    ("deep nesting", b"[" * ENTRY_DEPTH + b"]" * ENTRY_DEPTH),
    ("invalid UTF-8", b'{"agent_id": "\xff\xfe"}'),
    ("1 MB of spaces", b" " * (1 << 20)),
)
PY_FLAGS = ["python3", "-E", "-s", "-X", "utf8"]


def scratch_root(case):
    """A temp plugin root holding a copy of the shipped scripts."""
    base = tsbp._temp_dir(case, "hook-entry-")
    root = os.path.join(base, "plugin")
    os.makedirs(root)
    copy_scripts(root)
    return root


def spawn_bytes(argv, data, cwd, env):
    """`argv` with raw bytes `data` on stdin, no shell -> (rc, out, err)."""
    proc = subprocess.run(argv, input=data, cwd=cwd, env=env,
                          capture_output=True, timeout=60)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


def entry_check(root, cwd, rel=None, args=("check",), data=b""):
    """`gitguard_entry.py check` from `root` (or by the relative path
    `rel` from `cwd`) -> (rc, out, err)."""
    script = rel if rel is not None else os.path.join(root, ENTRY_REL)
    return spawn_bytes(PY_FLAGS + [script] + list(args), data, cwd,
                       clean_hook_env())


def guard_hook(root, cwd, data):
    return spawn_bytes(PY_FLAGS + [os.path.join(root, SCRIPT_REL), "hook"],
                       data, cwd, clean_hook_env())


def _source(rel):
    with open(os.path.join(LIVE_ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def _replace_once(case, text, old, new):
    case.assertIn(old, text)
    mutated = text.replace(old, new, 1)
    case.assertNotEqual(mutated, text)
    return mutated


def _write(root, rel, text):
    with open(os.path.join(root, rel), "w", encoding="utf-8") as fh:
        fh.write(text)


# Source-text mutants of gitguard_entry.py: (name, old, new, row it lets
# through). Each must turn a refusal into something other than exit 2.
ENTRY_MUTANTS = (
    ("size test removed",
     "        if os.path.getsize(path) == 0:\n            return True\n", "",
     ROW_EMPTY),
    ("regular-file test removed",
     "        if not os.path.isfile(path):\n            return True\n", "",
     ROW_DIRECTORY),
    ("absolute-path test removed",
     "        if not os.path.isabs(path):\n            return True\n", "",
     ROW_RELATIVE),
    ("refusal exit 1", "REFUSE = 2\n", "REFUSE = 1\n", ROW_MISSING),
)
CROSS_CHECK = "        if _entry_script_problem(entry):\n"
RECURSION_GUARD = "    except (TypeError, ValueError, RecursionError):\n"


class HookEntryCheck(unittest.TestCase):
    """`gitguard_entry.py check` allows only when `gitguard.py` beside it is
    an absolute, regular, non-empty file, and `gitguard.py hook` makes the
    same check of `gitguard_entry.py`; every refusal is the one recovery
    line naming the checked path (D-15, D-19)."""

    def setUp(self):
        self.repo = tgg._make_repo(self)

    def _row(self, root, row):
        """Put `gitguard.py` in `root` into `row`'s state and run the entry
        check -> (rc, out, err, path named)."""
        target = os.path.join(root, SCRIPT_REL)
        if row == ROW_RELATIVE:
            rel = os.path.join("scripts", "gitguard_entry.py")
            rc, out, err = entry_check(root, root, rel=rel)
            return rc, out, err, os.path.join("scripts", "gitguard.py")
        if row != "valid":
            _break_path(root, SCRIPT_REL, row)
        rc, out, err = entry_check(root, self.repo)
        return rc, out, err, target

    def test_valid_sibling_allows_silently(self):
        rc, out, err, _p = self._row(scratch_root(self), "valid")
        self.assertEqual((rc, out, err), (0, "", ""))

    def test_refusals_name_the_checked_path(self):
        for row in (ROW_MISSING, ROW_EMPTY, ROW_DIRECTORY, ROW_RELATIVE):
            with self.subTest(row):
                rc, out, err, path = self._row(scratch_root(self), row)
                assert_recovery_line(self, rc, out, err, path)

    def test_no_or_other_argument_is_a_usage_refusal(self):
        root = scratch_root(self)
        for args in ((), ("hook",), ("check", "extra")):
            with self.subTest(args=args):
                rc, out, err = entry_check(root, self.repo, args=args)
                self.assertEqual(rc, 2)
                self.assertEqual(out, "")
                self.assertEqual(err.count("\n"), 1, repr(err))
                self.assertNotIn("Traceback", err)

    def test_hook_refuses_when_entry_script_is_broken(self):
        for row in (ROW_MISSING, ROW_EMPTY, ROW_DIRECTORY):
            with self.subTest(row):
                root = scratch_root(self)
                _break_path(root, ENTRY_REL, row)
                payload = json.dumps(tgg._payload(
                    None, command="git status", cwd=self.repo)).encode()
                rc, out, err = guard_hook(root, self.repo, payload)
                assert_recovery_line(self, rc, out, err,
                                     os.path.join(root, ENTRY_REL))

    def test_hook_allows_main_session_with_entry_script_valid(self):
        root = scratch_root(self)
        payload = json.dumps(tgg._payload(
            None, command="git status", cwd=self.repo)).encode()
        self.assertEqual(guard_hook(root, self.repo, payload), (0, "", ""))

    def test_entry_mutants_are_caught(self):
        for name, old, new, row in ENTRY_MUTANTS:
            with self.subTest(name):
                root = scratch_root(self)
                _write(root, ENTRY_REL, _replace_once(
                    self, _source(ENTRY_REL), old, new))
                rc, _out, _err, _p = self._row(root, row)
                self.assertNotEqual(rc, 2, name + " was not caught")

    def test_cross_check_removed_mutant_is_caught(self):
        root = scratch_root(self)
        _write(root, SCRIPT_REL, _replace_once(
            self, _source(SCRIPT_REL), CROSS_CHECK,
            "        if False:\n"))
        _break_path(root, ENTRY_REL, ROW_MISSING)
        payload = json.dumps(tgg._payload(
            None, command="git status", cwd=self.repo)).encode()
        self.assertEqual(guard_hook(root, self.repo, payload)[0], 0)


class HookExitCodes(unittest.TestCase):
    """Both hook scripts exit only 0 or 2 on odd payloads, because under
    `"onFailure": "block"` any other exit blocks the call. Two-sided: the
    payloads on which the literal 2.15.0 hook exits 1 are exactly
    ODD_PAYLOAD_DIFFERENCES."""

    def setUp(self):
        self.repo = tgg._make_repo(self)

    def test_odd_payloads_exit_0_or_2(self):
        root = scratch_root(self)
        for name, data in ODD_PAYLOADS:
            with self.subTest(name):
                for label, result in (
                        ("gitguard.py hook",
                         guard_hook(root, self.repo, data)),
                        ("gitguard_entry.py check",
                         entry_check(root, self.repo, data=data))):
                    rc, _out, err = result
                    self.assertIn(rc, (0, 2), "%s exit %r: %s"
                                  % (label, rc, err[-200:]))
                    self.assertNotIn("Traceback", err)

    def test_old_hook_exit_1_set_is_listed(self):
        old_root = thi.materialize_v215(self)
        observed = []
        for name, data in ODD_PAYLOADS:
            rc, _out, _err = spawn_bytes(old_argv(old_root), data,
                                         self.repo, clean_hook_env())
            if rc == 1:
                observed.append(name)
        self.assertEqual(tuple(observed), ODD_PAYLOAD_DIFFERENCES)

    def test_mutant_recursion_guard_removed(self):
        """Without RecursionError in hook_main's parse guard, a deeply
        nested payload exits 1 (reproduced on 3.11.14 and 3.14.5)."""
        root = scratch_root(self)
        _write(root, SCRIPT_REL, _replace_once(
            self, _source(SCRIPT_REL), RECURSION_GUARD,
            "    except (TypeError, ValueError):\n"))
        data = dict(ODD_PAYLOADS)["deep nesting"]
        self.assertEqual(guard_hook(root, self.repo, data)[0], 1)


if __name__ == "__main__":
    unittest.main()

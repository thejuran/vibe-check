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

CANDIDATE SIDE. The live hooks/hooks.json with the live plugin root: two
exec-form entries, `gitguard.py hook` and `gitguard_entry.py check`, each
with `"onFailure": "block"` (D-15, D-19). Tests that need that form before
the live file holds it use `test_gitguard.TARGET_HOOKS_JSON`.

    HookFlags         every hook entry's Python call carries exactly
                      `-E -s -X utf8` (two entries)
    HookLocale        under a non-UTF-8 locale (ja_JP.eucJP) a review
                      agent's mutating command holding non-ASCII text is
                      still blocked (69-REVIEW CR-01: `-E` drops
                      PYTHONUTF8, and a stdin decode error allowed the call)
    HookPlanted       a repo's sitecustomize/usercustomize/__main__ and a
                      user-site usercustomize never run through the hook
    HookMissing       one broken script (missing, 0 bytes, a directory)
                      blocks with the recovery line from the other entry; an
                      empty or absent plugin root blocks (both exit 2); no
                      repository code runs
    HookFailClosed    every row of 71-HOOK-DECISION.md blocks except "all
                      scripts 0 bytes", the one known limit (D-15); entry
                      mutants (onFailure dropped, entry 1 dropped,
                      always-allow) each add the rows they let through
    HookRelativePath  D-20: a relative or unexpanded plugin root behaves
                      exactly as the literal 2.15.0 hook (two-sided)
    HookValidScript   with intact scripts entry 0 decides as 2.15.0 and
                      entry 1 allows silently; a refusing mutant is reported
    HookDifferential  every valid-script decision equals 2.15.0 (combined
                      verdict over both entries, entry 0's output, block
                      records), and the listed differences, each run on both
                      sides, are the only ones
    HookPathSafety    a plugin root holding a space, quotes, a backtick or
                      `$(...)` is data, never shell code
    HookResidual      D-19: `python3` missing: neither entry can start, and
                      with `"onFailure": "block"` the call is blocked (a
                      model of documented behaviour, observed live in
                      session P)
    HookHarness       the block rule (exit 2; onFailure block on a failure),
                      the timeout outcome, an always-allow control and a
                      mutant that ignores the field
    HookEntryCheck    `gitguard_entry.py check` and the mutual check
    HookExitCodes     both scripts exit only 0 or 2 on odd payloads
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
# Phase 71 (D-15, D-19, D-20): `python3-missing-notice` became
# `python3-missing-blocked`; `relative-script-path-blocked` was removed (the
# relative-path row equals 2.15.0 again, pinned in HookRelativePath). The
# odd-payload names come last (ODD_PAYLOAD_DIFFERENCES, below).
LISTED_DIFFERENCES = (
    "startup-code",
    "missing-script-message",
    "non-utf8-locale",
    "empty-script-blocked",
    "directory-blocked",
    "python3-missing-blocked",
    "timeout-blocked",
)

# Odd hook payloads on which the literal 2.15.0 `gitguard.py hook` exits 1
# (an uncaught exception, a non-blocking error then). The candidate must exit
# 0 or 2 on every odd payload, because with `"onFailure": "block"` any other
# exit blocks the call. `HookExitCodes` fails if the observed set differs.
# ODD_PAYLOAD_LIVE_RC is the candidate call's outcome for each (2 when any
# entry exits 2): a too-deeply-nested payload is read field by field at the
# top level, so a review agent's call is judged as usual and blocked (71-07
# WR-01); a payload that is not an object is allowed.
ODD_PAYLOAD_DIFFERENCES = ("deep nesting", "review agent push, deep nesting")
ODD_PAYLOAD_LIVE_RC = {"deep nesting": 0,
                       "review agent push, deep nesting": 2}
LISTED_DIFFERENCES += ODD_PAYLOAD_DIFFERENCES

# A non-UTF-8 locale whose codec rejects the UTF-8 bytes of NON_ASCII_COMMAND
# (69-REVIEW CR-01 reproduction).
NON_UTF8_LOCALE = "ja_JP.eucJP"
NON_ASCII_COMMAND = "git stash pop # \u00e9\u2026"

CANNOT_START = "cannot-start"
TIMED_OUT = "timed-out"
REVIEW_AGENT = "vibe-check:bugs"
DENY_REASON_NO_COMMAND = "Reason: refused: no command string (fail closed)."
DENY_REASON_PUSH = "Reason: refused: "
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

# A script path that is not absolute: the plugin root text as the shell would
# see it, and a non-empty script planted at that path inside the working
# folder (the reviewed repository).
PATH_ROW_ROOTS = ((ROW_RELATIVE, "."),
                  (ROW_UNEXPANDED, "${CLAUDE_PLUGIN_ROOT}"))
PATH_ROWS = tuple(row for row, _root in PATH_ROW_ROOTS)
# The fail-open matrix. The path rows are not in it: under D-20 they equal
# 2.15.0 (the planted repository script runs), pinned two-sided in
# HookRelativePath.
SINGLE_ROWS = (ROW_ROOT_EMPTY, ROW_ROOT_ABSENT, ROW_FOLDER_EMPTY,
               ROW_MISSING, ROW_EMPTY, ROW_DIRECTORY)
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
    return tuple(results)


def valid_script_problems(hooks_json_text):
    """With an intact copy of the scripts, one problem per HOOK_CASES case
    and guarded tool where entry 0's exit code, stdout or stderr differs from
    the literal 2.15.0 hook, or another entry does not exit 0 silently."""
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
            # Entry 0 decides exactly as 2.15.0; every other entry allows
            # silently.
            if new[:1] != _OLD_DECISIONS[label] or \
                    any(r != (0, "", "") for r in new[1:]):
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


TARGET_TEXT = tgg.TARGET_HOOKS_JSON
LIVE_ENTRY_COUNT = 2
HOLD_TIMEOUT = 2


def live_argvs(root=LIVE_ROOT):
    """One argv per live hook entry, in order (thi.hook_argvs)."""
    return thi.hook_argvs(LIVE_HOOKS_JSON, root)


def checked_live_argvs(case, root=LIVE_ROOT):
    """live_argvs(root), after asserting the live file holds the chosen
    two-entry form (it fails while the live entry is the Phase 70 one)."""
    argvs = live_argvs(root)
    case.assertEqual(len(argvs), LIVE_ENTRY_COUNT,
                     "live hooks.json is not the two-entry form")
    return argvs


def spawn_entries(argvs, payload, cwd, env):
    """Spawn every entry argv on `payload` -> [(outcome, out, err)], the
    outcome CANNOT_START when the command is not on the PATH."""
    results = []
    for argv in argvs:
        try:
            results.append(thi.spawn_hook(argv, payload, cwd, env))
        except FileNotFoundError:
            results.append((CANNOT_START, "", ""))
    return results


def verdict(results, entries):
    """call_blocked over spawn_entries() results paired with their entries."""
    return call_blocked([(result[0], entry)
                         for result, entry in zip(results, entries)])


def held_outcome(argv, cwd, env, timeout=HOLD_TIMEOUT):
    """Spawn `argv` with stdin left open and never written (the hook waits
    for its payload) -> its exit code, CANNOT_START, or TIMED_OUT after
    `timeout` seconds (the child is then killed and reaped)."""
    try:
        proc = subprocess.Popen(argv, stdin=subprocess.PIPE,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, cwd=cwd, env=env)
    except FileNotFoundError:
        return CANNOT_START
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        return TIMED_OUT
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        proc.stdin.close()
    return proc.returncode


def text_file(case, text):
    """`text` written to a temp hooks.json -> its path."""
    path = os.path.join(tsbp._temp_dir(case, "hook-text-"), "hooks.json")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def edited_target(edit):
    """TARGET_TEXT with `edit` applied to its matcher group, dumped."""
    data = json.loads(TARGET_TEXT)
    edit(data["hooks"]["PreToolUse"][0])
    return json.dumps(data, indent=2)


def old_entries(old_root):
    with open(os.path.join(old_root, thi.HOOK_REL), encoding="utf-8") as fh:
        return hook_entries(fh.read())


class HookFlags(unittest.TestCase):
    def test_hook_call_carries_the_flags(self):
        with open(LIVE_HOOKS_JSON, encoding="utf-8") as fh:
            calls = thi.hook_python_calls(fh.read())
        self.assertEqual(len(calls), LIVE_ENTRY_COUNT)
        for index, call in enumerate(calls):
            with self.subTest(entry=index):
                self.assertEqual(thi.flag_problems([call]), [])
                self.assertEqual(thi.hook_flag_problems(call), [])
                self.assertEqual(call.options, ("-E", "-s", "-X", "utf8"))


class HookPlanted(unittest.TestCase):
    def test_no_startup_code_through_the_hook(self):
        argvs = checked_live_argvs(self)
        payloads = (("main session allow", None, "git status", 0),
                    ("review agent deny", "vibe-check:compliance",
                     "git stash pop", 2),
                    ("review agent allow", "vibe-check:compliance",
                     "git log --oneline -5", 0))
        for label, agent, command, expected in payloads:
            with self.subTest(label):
                planted = thi.PlantedRepo(self)
                results = spawn_entries(
                    argvs,
                    tgg._payload(agent, command=command, cwd=planted.repo),
                    planted.repo, planted.env())
                self.assertEqual(planted.seen(), [])
                self.assertEqual(results[0][0], expected, results[0][2])
                self.assertEqual(results[1], (0, "", ""))


@unittest.skipUnless(non_utf8_locale_available(),
                     NON_UTF8_LOCALE + " locale is not installed")
class HookLocale(unittest.TestCase):
    """69-REVIEW CR-01: the hook decides on the command, not on whether the
    locale codec can decode it. Entry 0 (`gitguard.py hook`) decides."""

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
                  "git log --oneline -1 # é…", 0),
                 ("main session non-ascii", None, NON_ASCII_COMMAND, 0))
        for label, agent, command, expected in cases:
            with self.subTest(label):
                rc, _out, err = self._run(live_argv(), agent, command)
                self.assertEqual(rc, expected, err)

    def test_mutant_without_utf8_mode_allows(self):
        def edit(group):
            args = group["hooks"][0]["args"]
            at = args.index("-X")
            del args[at:at + 2]
        path = text_file(self, edited_target(edit))
        rc, _out, err = self._run(thi.hook_argv(path, LIVE_ROOT),
                                  REVIEW_AGENT, NON_ASCII_COMMAND)
        self.assertEqual(rc, 0, err)


class HookMissing(unittest.TestCase):
    """A damaged install blocks the call and runs no repository code. When
    one script is broken the other entry reports it with the one recovery
    line naming the broken path (entry 1 names gitguard.py, entry 0 names
    gitguard_entry.py); when the plugin root is empty or absent both entries
    fail to open their script and exit 2."""

    def _run(self, argvs):
        planted = thi.PlantedRepo(self)
        results = spawn_entries(
            argvs, tgg._payload(None, command="git status", cwd=planted.repo),
            planted.repo, planted.env())
        self.assertEqual(planted.seen(), [])
        return results

    def test_one_broken_script_blocks_with_recovery(self):
        entries = hook_entries(live_text())
        for rel, reporter in ((SCRIPT_REL, 1), (ENTRY_REL, 0)):
            for row in (ROW_MISSING, ROW_EMPTY, ROW_DIRECTORY):
                with self.subTest(script=rel, row=row):
                    root = scratch_root(self)
                    _break_path(root, rel, row)
                    argvs = checked_live_argvs(self, root)
                    results = self._run(argvs)
                    self.assertTrue(verdict(results, entries))
                    rc, out, err = results[reporter]
                    assert_recovery_line(self, rc, out, err,
                                         os.path.join(root, rel))

    def test_plugin_root_empty_or_absent_blocks(self):
        absent = os.path.join(tsbp._temp_dir(self, "hook-absent-"), "gone")
        for label, root in (("empty plugin root", ""),
                            ("missing plugin root", absent)):
            with self.subTest(label):
                results = self._run(checked_live_argvs(self, root))
                self.assertEqual([r[0] for r in results], [2, 2])
                for _rc, _out, err in results:
                    self.assertNotIn("Traceback", err)


def always_allow_target():
    """TARGET_TEXT with both entries replaced by the always-allow control
    (`python3 /dev/null`, onFailure kept)."""
    def edit(group):
        for hook in group["hooks"]:
            hook["args"] = [os.devnull]
    return edited_target(edit)


class HookFailClosed(unittest.TestCase):
    """Rows of 71-HOOK-DECISION.md (C5+onFailure): every failure row blocks
    except "all scripts 0 bytes" (both entries exit 0), the one known limit
    (D-15). "all scripts are directories" blocks only through
    `"onFailure": "block"` (exit 1/1): a model of documented behaviour,
    observed live in Phase 71 session H."""

    def test_live_hook_blocks_every_case_but_one(self):
        self.assertEqual(len(hook_entries(live_text())), LIVE_ENTRY_COUNT)
        self.assertEqual(fail_open_rows(live_text()), [ROW_ALL_EMPTY])

    def test_live_all_empty_is_the_one_known_limit(self):
        text = live_text()
        self.assertEqual(len(hook_entries(text)), LIVE_ENTRY_COUNT)
        cleanups = _Cleanups()
        try:
            planted = thi.PlantedRepo(cleanups)
            root = build_row_root(cleanups, ROW_ALL_EMPTY, named_paths(text))
            results = spawn_entries(
                entry_argvs(text, root),
                tgg._payload(None, command="git status", cwd=planted.repo),
                planted.repo, planted.env())
        finally:
            cleanups.run()
        self.assertEqual([r[0] for r in results], [0, 0])

    def test_target_rows(self):
        self.assertEqual(fail_open_rows(TARGET_TEXT), [ROW_ALL_EMPTY])

    def test_mutant_on_failure_dropped(self):
        def edit(group):
            for hook in group["hooks"]:
                hook.pop("onFailure")
        self.assertEqual(fail_open_rows(edited_target(edit)),
                         [ROW_ALL_EMPTY, ROW_ALL_DIRECTORIES])

    def test_mutant_entry_1_dropped(self):
        mutant = edited_target(lambda group: group["hooks"].pop(1))
        self.assertEqual(fail_open_rows(mutant), [ROW_EMPTY])

    def test_mutant_always_allow(self):
        mutant = always_allow_target()
        self.assertEqual(fail_open_rows(mutant),
                         [name for name, _k, _r in matrix_rows(mutant)])


class HookRelativePath(unittest.TestCase):
    """D-20: a script path that is not absolute (a relative plugin root, or
    `${CLAUDE_PLUGIN_ROOT}` left unexpanded) behaves exactly as in 2.15.0.
    Phase 70 blocked this case (SA-02); the owner accepted the return to
    2.15.0 behaviour for the portal-compliant exec form. Two-sided: the
    literal d5acc19 hook runs on the same planted repository."""

    ROOT_TEXTS = (("relative", "."),
                  ("unexpanded plugin root", "${CLAUDE_PLUGIN_ROOT}"))

    def _sides(self, root_text, plant):
        old_root = thi.materialize_v215(self)
        payload_for = (lambda repo: tgg._payload(None, command="git status",
                                                 cwd=repo))
        sides = []
        for argvs, entries, rels in (
                ([old_argv(old_root, root_text)], old_entries(old_root),
                 [SCRIPT_REL]),
                (checked_live_argvs(self, root_text),
                 hook_entries(live_text()), [SCRIPT_REL, ENTRY_REL])):
            planted = thi.PlantedRepo(self)
            if plant:
                plant_repo_scripts(planted, root_text, rels)
            results = spawn_entries(argvs, payload_for(planted.repo),
                                    planted.repo, planted.env())
            sides.append(([r[0] for r in results], verdict(results, entries),
                          REPO_SCRIPT_RAN in planted.seen()))
        return sides

    def test_planted_script_runs_as_in_2_15_0(self):
        for label, root_text in self.ROOT_TEXTS:
            with self.subTest(label):
                old, new = self._sides(root_text, plant=True)
                self.assertEqual(old, ([0], False, True))
                self.assertEqual(new, ([0, 0], False, True))

    def test_nothing_planted_blocks_on_both_sides(self):
        for label, root_text in self.ROOT_TEXTS:
            with self.subTest(label):
                old, new = self._sides(root_text, plant=False)
                self.assertEqual(old, ([2], True, False))
                self.assertEqual(new, ([2, 2], True, False))


def _results_at(text, root, agent, tool, command, cleanups):
    """Every entry of `text` with plugin root `root` on one fresh repo ->
    (combined verdict, [(rc, out, err) normalized], block records)."""
    repo = tgg._make_repo(cleanups)
    payload = tgg._payload(agent, tool=tool, command=command, cwd=repo)
    results = [(rc, normalized(out, repo, root), normalized(err, repo, root))
               for rc, out, err in spawn_entries(entry_argvs(text, root),
                                                 payload, repo,
                                                 clean_hook_env())]
    records = normalized(json.dumps(blocks(repo), sort_keys=True), repo, root)
    return verdict(results, hook_entries(text)), results, records


def differential_problems(text, root):
    """One problem per differential case whose combined verdict over every
    entry of `text`, entry 0's exit code / stdout / stderr, entry 1's
    silence, or the block records differ from the literal 2.15.0 hook."""
    cleanups = _Cleanups()
    problems = []
    try:
        old_root = thi.materialize_v215(cleanups)
        with open(os.path.join(old_root, thi.HOOK_REL),
                  encoding="utf-8") as fh:
            old_text = fh.read()
        for label, agent, tool, command, expected in differential_cases():
            old = _results_at(old_text, old_root, agent, tool, command,
                              cleanups)
            new = _results_at(text, root, agent, tool, command, cleanups)
            if new[0] != old[0]:
                problems.append("%s: verdict differs" % label)
            if new[1][0] != old[1][0] or new[1][0][0] != expected:
                problems.append("%s: entry 0 differs" % label)
            if any(r != (0, "", "") for r in new[1][1:]):
                problems.append("%s: entry 1 not silent exit 0" % label)
            if new[2] != old[2]:
                problems.append("%s: block records differ" % label)
    finally:
        cleanups.run()
    return problems


class HookValidScript(unittest.TestCase):
    def test_live_hook_runs_a_valid_script(self):
        self.assertEqual(len(hook_entries(live_text())), LIVE_ENTRY_COUNT)
        self.assertEqual(valid_script_problems(live_text()), [])

    def test_refusing_mutant_is_reported(self):
        def edit(group):
            group["hooks"][1]["args"][-1] = "hook"
        problems = valid_script_problems(edited_target(edit))
        for index, (_agent, _cmd, rc) in enumerate(tgg.HOOK_CASES):
            if rc == 0:
                with self.subTest(index):
                    self.assertIn("valid script: case %d differs from 2.15.0"
                                  % index, problems)


class HookDifferential(unittest.TestCase):
    """Every valid-script decision equals 2.15.0 (combined verdict over both
    entries, entry 0's output, entry 1 silent), and the listed differences
    are the only ones, each run on both sides."""

    def setUp(self):
        self.old_root = thi.materialize_v215(self)

    def test_must_not_differ_from_2_15_0(self):
        self.assertEqual(len(hook_entries(live_text())), LIVE_ENTRY_COUNT)
        self.assertEqual(differential_problems(live_text(), LIVE_ROOT), [])

    def test_target_does_not_differ_from_2_15_0(self):
        self.assertEqual(differential_problems(TARGET_TEXT, LIVE_ROOT), [])

    def test_mutant_always_block_entry_1_is_caught(self):
        root = scratch_root(self)
        _write(root, os.path.join("scripts", "always_block.py"),
               "import sys\nsys.exit(2)\n")

        def edit(group):
            group["hooks"][1]["args"][-2] = ROOT_PREFIX + \
                "scripts/always_block.py"
        problems = differential_problems(edited_target(edit), root)
        for label, _agent, _tool, _command, expected in differential_cases():
            if expected == 0:
                with self.subTest(label):
                    self.assertIn("%s: verdict differs" % label, problems)

    def _payload(self, repo):
        return tgg._payload(None, command="git status", cwd=repo)

    def _candidate(self, root, cwd, env):
        argvs = checked_live_argvs(self, root)
        results = spawn_entries(argvs, self._payload(cwd), cwd, env)
        return results, verdict(results, hook_entries(live_text()))

    def _old(self, root, cwd, env):
        results = spawn_entries([old_argv(self.old_root, root)],
                                self._payload(cwd), cwd, env)
        return results, verdict(results, old_entries(self.old_root))

    def test_listed_differences_and_no_others(self):
        self.assertEqual(LISTED_DIFFERENCES, (
            "startup-code", "missing-script-message", "non-utf8-locale",
            "empty-script-blocked", "directory-blocked",
            "python3-missing-blocked", "timeout-blocked")
            + ODD_PAYLOAD_DIFFERENCES)
        ran = []

        with self.subTest("startup-code"):
            ran.append("startup-code")
            planted = thi.PlantedRepo(self)
            results, blocked = self._old(self.old_root, planted.repo,
                                         planted.env())
            self.assertEqual((results[0][0], blocked), (0, False))
            self.assertIn(thi.SITECUSTOMIZE_RAN, planted.seen())
            planted.reset()
            results, blocked = self._candidate(LIVE_ROOT, planted.repo,
                                               planted.env())
            self.assertEqual(([r[0] for r in results], blocked),
                             ([0, 0], False))
            self.assertEqual(planted.seen(), [])

        with self.subTest("missing-script-message"):
            ran.append("missing-script-message")
            repo = tgg._make_repo(self)
            results, blocked = self._old("", repo, clean_hook_env())
            self.assertEqual(results[0][0], 2)
            self.assertIn(thi.OLD_HOOK_MISSING, results[0][2])
            root = scratch_root(self)
            _break_path(root, SCRIPT_REL, ROW_MISSING)
            results, blocked = self._candidate(root, repo, clean_hook_env())
            self.assertTrue(blocked)
            assert_recovery_line(self, *results[1],
                                 path=os.path.join(root, SCRIPT_REL))

        with self.subTest("non-utf8-locale"):
            ran.append("non-utf8-locale")
            if not non_utf8_locale_available():
                self.skipTest(NON_UTF8_LOCALE + " locale is not installed")
            # 2.15.0 (no PYTHONUTF8 set) failed to decode the command under
            # a non-UTF-8 locale and allowed it; the candidate blocks it.
            for label, argvs, entries in (
                    ("old", [old_argv(self.old_root)],
                     old_entries(self.old_root)),
                    ("new", checked_live_argvs(self),
                     hook_entries(live_text()))):
                repo = tgg._make_repo(self)
                results = spawn_entries(
                    argvs, raw_payload(REVIEW_AGENT, NON_ASCII_COMMAND, repo),
                    repo, locale_env())
                self.assertEqual(verdict(results, entries), label == "new",
                                 results)

        with self.subTest("empty-script-blocked"):
            ran.append("empty-script-blocked")
            repo = tgg._make_repo(self)
            old_root = thi.materialize_v215(self)
            open(os.path.join(old_root, SCRIPT_REL), "wb").close()
            results = spawn_entries([old_argv(old_root)], self._payload(repo),
                                    repo, clean_hook_env())
            self.assertEqual(results[0][0], 0)
            root = scratch_root(self)
            _break_path(root, SCRIPT_REL, ROW_EMPTY)
            results, blocked = self._candidate(root, repo, clean_hook_env())
            self.assertTrue(blocked)
            assert_recovery_line(self, *results[1],
                                 path=os.path.join(root, SCRIPT_REL))

        with self.subTest("directory-blocked"):
            ran.append("directory-blocked")
            repo = tgg._make_repo(self)
            old_root = thi.materialize_v215(self)
            _break_path(old_root, SCRIPT_REL, ROW_DIRECTORY)
            results = spawn_entries([old_argv(old_root)], self._payload(repo),
                                    repo, clean_hook_env())
            self.assertEqual(results[0][0], 1)
            self.assertFalse(verdict(results, old_entries(self.old_root)))
            root = scratch_root(self)
            _break_path(root, SCRIPT_REL, ROW_DIRECTORY)
            results, blocked = self._candidate(root, repo, clean_hook_env())
            self.assertEqual([r[0] for r in results], [1, 2])
            self.assertTrue(blocked)

        with self.subTest("python3-missing-blocked"):
            # Model of documented onFailure behaviour (cannot start counts
            # as a failure); observed live in Phase 71 session P.
            ran.append("python3-missing-blocked")
            repo = tgg._make_repo(self)
            env = {"PATH": sh_only_path(self), "HOME": repo}
            results, blocked = self._old(self.old_root, repo, env)
            self.assertEqual((results[0][0], blocked), (CANNOT_START, False))
            results, blocked = self._candidate(LIVE_ROOT, repo, env)
            self.assertEqual([r[0] for r in results],
                             [CANNOT_START, CANNOT_START])
            self.assertTrue(blocked)

        with self.subTest("timeout-blocked"):
            # Model of documented onFailure behaviour (a timeout counts as a
            # failure); observed live in Phase 71 session H.
            ran.append("timeout-blocked")
            repo = tgg._make_repo(self)
            old = held_outcome(old_argv(self.old_root), repo,
                               clean_hook_env())
            self.assertEqual(old, TIMED_OUT)
            self.assertFalse(entry_blocks(old, old_entries(self.old_root)[0]))
            argvs = checked_live_argvs(self)
            for argv, entry in zip(argvs, hook_entries(live_text())):
                outcome = held_outcome(argv, repo, clean_hook_env())
                self.assertEqual(outcome, TIMED_OUT)
                self.assertTrue(entry_blocks(outcome, entry))

        for name in ODD_PAYLOAD_DIFFERENCES:
            with self.subTest(name):
                ran.append(name)
                repo = tgg._make_repo(self)
                data = dict(ODD_PAYLOADS)[name]
                rc, _out, _err = spawn_bytes(old_argv(self.old_root), data,
                                             repo, clean_hook_env())
                self.assertEqual(rc, 1)
                # The call is blocked when any entry exits 2.
                rcs = []
                for argv in checked_live_argvs(self):
                    rc, _out, err = spawn_bytes(argv, data, repo,
                                                clean_hook_env())
                    self.assertIn(rc, (0, 2), err[-200:])
                    rcs.append(rc)
                self.assertEqual(max(rcs), ODD_PAYLOAD_LIVE_RC[name], rcs)

        self.assertEqual(tuple(ran), LISTED_DIFFERENCES)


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
                    results = spawn_entries(
                        checked_live_argvs(self, root),
                        tgg._payload(agent, command=command, cwd=repo),
                        repo, clean_hook_env())
                    self.assertEqual(results[0][0], expected,
                                     (command, results[0][2]))
                    self.assertEqual(results[1], (0, "", ""))
                    self._no_pwned(repo, root, base)

                bare = os.path.join(base, "bare-" + name)
                os.makedirs(bare)
                repo = tgg._make_repo(self)
                results = spawn_entries(
                    checked_live_argvs(self, bare),
                    tgg._payload(None, command="git status", cwd=repo),
                    repo, clean_hook_env())
                self.assertEqual([r[0] for r in results], [2, 2])
                self._no_pwned(repo, bare, base)


class HookResidual(unittest.TestCase):
    def test_python3_missing_blocks(self):
        """D-19: with `python3` off PATH neither entry can start, and with
        `"onFailure": "block"` Claude Code blocks the call (a model of
        documented behaviour, Claude Code 2.1.295+; observed live in Phase
        71 session P). The literal 2.15.0 entry cannot start either and has
        no onFailure field, so it does not block."""
        old_root = thi.materialize_v215(self)
        repo = tgg._make_repo(self)
        payload = tgg._payload(None, command="git status", cwd=repo)
        env = {"PATH": sh_only_path(self), "HOME": repo}
        results = spawn_entries(checked_live_argvs(self), payload, repo, env)
        self.assertEqual([r[0] for r in results],
                         [CANNOT_START, CANNOT_START])
        self.assertTrue(verdict(results, hook_entries(live_text())))
        old = start_outcome(old_argv(old_root), payload, repo, env)
        self.assertEqual(old, CANNOT_START)
        self.assertFalse(entry_blocks(old, old_entries(old_root)[0]))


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

    def test_phase70_entry_rows_unchanged(self):
        """The Phase 70 entry (3400e72c) carries no onFailure field, so its
        fail-open report is the one the exit-2 rule alone gives: no row."""
        text = tgg.hooks_json_at("3400e72c")
        self.assertNotIn("onFailure", text)
        self.assertEqual(fail_open_rows(text), [])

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


def deep_value(inner=""):
    """A JSON array nested ENTRY_DEPTH deep around `inner` (raw JSON text)."""
    return "[" * ENTRY_DEPTH + inner + "]" * ENTRY_DEPTH


def nested_agent_payload(agent_id='"a1"', command="git push origin main",
                         agent_type=REVIEW_AGENT, where="tool_input",
                         inner="", compact=False):
    """A Bash payload with one extra field nested ENTRY_DEPTH deep, so
    json.loads raises RecursionError (71-07 WR-01). `agent_id` is the raw
    JSON value of the key, or None to drop it (the main session, even one
    started with `claude --agent vibe-check:<x>`). `where` puts the deep
    field inside tool_input or at the top level. `compact=True` drops every
    space after `,` and `:` (the likely Claude Code form; fix round 2 review
    WR-01)."""
    deep = deep_value(inner)
    head = '{"agent_id": %s, ' % agent_id if agent_id is not None else "{"
    tool_input = '{"command": %s' % json.dumps(command)
    tool_input += (', "x": %s}' % deep) if where == "tool_input" else "}"
    text = (head + '"agent_type": %s, "tool_name": "Bash", "tool_input": %s'
            % (json.dumps(agent_type), tool_input))
    text += (', "x": %s}' % deep) if where == "top" else "}"
    if compact:
        head, _, rest = text.partition('"tool_input": ')
        head = head.replace(", ", ",").replace(": ", ":")
        cmd = json.dumps(command)
        rest = rest.replace(cmd, "\0", 1).replace(", ", ",").replace(
            ": ", ":").replace("\0", cmd, 1)
        text = head + '"tool_input":' + rest
    return text.encode()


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
    ("review agent push, deep nesting", nested_agent_payload()),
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
RECURSION_GUARD = "    except RecursionError:\n"
SHALLOW_READ = "        data = _shallow_object(stdin_text)\n"
SKIP_STRING_TEST = "            elif ch == '\"':\n                in_string = True\n"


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

    def test_review_agent_deep_payload_blocked(self):
        """A review agent's `git push` whose tool_input is too deeply nested
        to read is blocked: its command cannot be read (71-07 WR-01). The
        same payload without nesting is blocked too."""
        root = scratch_root(self)
        for compact in (False, True):
            with self.subTest(compact=compact):
                data = nested_agent_payload(compact=compact)
                if compact:
                    self.assertNotIn(b": ", data[:200])
                    self.assertNotIn(b", ", data[:200])
                rc, _out, err = guard_hook(root, self.repo, data)
                self.assertEqual(rc, 2, err[-200:])
                self.assertIn(DENY_REASON_NO_COMMAND, err)
                self.assertNotIn("Traceback", err)
        flat = json.dumps({
            "agent_id": "a1", "agent_type": REVIEW_AGENT, "tool_name": "Bash",
            "tool_input": {"command": "git push origin main"}}).encode()
        self.assertEqual(guard_hook(root, self.repo, flat)[0], 2)

    def test_deep_top_level_field_keeps_the_normal_verdict(self):
        """A deep extra top-level field leaves tool_input readable, so the
        normal verdict applies: `git push` blocked with its own reason,
        `git status` allowed (71-07 fix round 2)."""
        root = scratch_root(self)
        for compact in (False, True):
            with self.subTest(compact=compact):
                rc, _out, err = guard_hook(root, self.repo, nested_agent_payload(
                    where="top", compact=compact))
                self.assertEqual(rc, 2, err[-200:])
                self.assertIn(DENY_REASON_PUSH, err)
                self.assertNotIn(DENY_REASON_NO_COMMAND, err)
                rc, _out, err = guard_hook(root, self.repo, nested_agent_payload(
                    command="git status", where="top", compact=compact))
                self.assertEqual(rc, 0, err[-200:])

    def test_brackets_in_strings_inside_the_deep_value(self):
        """Brackets inside a JSON string in the deep value are skipped as
        text, so the payload is still read and the review agent's call is
        blocked."""
        root = scratch_root(self)
        rc, _out, err = guard_hook(root, self.repo, nested_agent_payload(
            inner='"]]}} \\" ]"'))
        self.assertEqual(rc, 2, err[-200:])

    def test_deep_payloads_not_from_review_agents_allowed(self):
        """Controls (71-07 fix round 1 review WR-01): with the payload too
        deep to read, the main session (no agent_id, or agent_id null), the
        exempt fix agent and another plugin's agent whose command mentions a
        review agent are all allowed, as without nesting."""
        root = scratch_root(self)
        cases = (
            ("no agent_id", nested_agent_payload(agent_id=None)),
            ("agent_id null", nested_agent_payload(agent_id="null")),
            ("fix agent", nested_agent_payload(agent_type="vibe-check:fix")),
            ("other plugin", nested_agent_payload(
                agent_type="other-plugin:helper",
                command="echo vibe-check:bugs \"agent_id\"")),
        )
        for name, data in cases:
            with self.subTest(name):
                rc, _out, err = guard_hook(root, self.repo, data)
                self.assertEqual(rc, 0, err[-200:])

    def test_mutant_shallow_read_removed_allows(self):
        """With the shallow read replaced by an allow (the first 71-02
        form), the review agent's deep `git push` is allowed."""
        root = scratch_root(self)
        _write(root, SCRIPT_REL, _replace_once(
            self, _source(SCRIPT_REL), SHALLOW_READ,
            "        data = None\n"))
        rc, _out, _err = guard_hook(root, self.repo, nested_agent_payload())
        self.assertEqual(rc, 0)

    def test_mutant_string_skip_removed(self):
        """Without string handling in the deep-value skip, brackets inside a
        string end the skip early, the payload reads as malformed and the
        review agent's deep `git push` is allowed."""
        root = scratch_root(self)
        _write(root, SCRIPT_REL, _replace_once(
            self, _source(SCRIPT_REL), SKIP_STRING_TEST,
            "            elif False:\n                in_string = True\n"))
        rc, _out, _err = guard_hook(root, self.repo, nested_agent_payload(
            inner='"]]}} \\" ]"'))
        self.assertEqual(rc, 0)

    def test_mutant_recursion_guard_removed(self):
        """Without the RecursionError branch in hook_main's parse guard, a
        deeply nested payload exits 1 (reproduced on 3.11.14 and 3.14.5)."""
        root = scratch_root(self)
        src = _source(SCRIPT_REL)
        start = src.index(RECURSION_GUARD)
        end = src.index("    if not isinstance(data, dict):\n", start)
        _write(root, SCRIPT_REL, src[:start] + src[end:])
        data = dict(ODD_PAYLOADS)["deep nesting"]
        self.assertEqual(guard_hook(root, self.repo, data)[0], 1)


if __name__ == "__main__":
    unittest.main()

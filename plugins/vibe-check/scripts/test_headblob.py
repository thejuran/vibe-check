"""headblob.py and its four call sites (ruling L69-3-G, 71-09).

The owner's ruling: "Put filename validation and the three Git reads behind
one helper invocation. Validation must succeed before any read; a missing
helper must run none. Test missing-helper and rejected-name cases, plus the
valid path."

WHAT IS PROVEN HERE.

  ValidPath        a clean committed file, an unstaged edit, a staged edit
                   and a file absent at HEAD give the pinned
                   valid/blob/clean/head_blob answers; names keep their list
                   order and are read once.
  RejectedNames    each hostile or escaping name is invalid with every field
                   null/false, and a RECORDING `git` shim first on PATH (it
                   logs every argv, then execs the real git) shows that no
                   git command named it; a name that fails the character or
                   shape check runs no git command at all.
  BadInput         an unreadable or malformed paths file exits non-zero with
                   nothing on stdout and no traceback.
  Mutants          a helper that reads before validating, one that skips the
                   guard command and one that skips the shape check each trip
                   the rejected-name lock.
  SubfolderParity  from a subfolder the helper's head_blob answers equal
                   `finalize_inputs.head_blobs` for the same names.
  MissingHelper    the exact helper fence of each of the four instruction
                   files, run under bash and zsh with headblob.py removed and
                   with an empty `$VC_ROOT`, runs no git command (the same
                   shim) and prints `HEAD_BLOBS={}`, so every name is
                   null/not clean; with the live root it binds the real blob.
  SiteProse        each of the four files names the helper in one fence and
                   no longer tells the model to compose the guard command or
                   run the three git reads itself (with removal/reinsertion
                   mutants).
"""

import importlib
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

import gitfixture  # noqa: E402  (temp repos with isolated git config)
import test_cross_call_vars as tccv  # noqa: E402  (fence extraction)

PLUGIN_ROOT = tccv.PLUGIN_ROOT
HEADBLOB = os.path.join(SCRIPTS_DIR, "headblob.py")
CALL_TIMEOUT = 60
BASH = "/bin/bash"
ZSH = "/bin/zsh"
SHELLS = (BASH, ZSH)

SITES = ("phases/review/05-state.md",
         "phases/review/20-dispatch.md",
         "phases/review/30-collect-score.md",
         "phases/review/50-fix-loop.md")
FENCE_NEEDLE = '"$VC_ROOT/scripts/headblob.py"'
HELPER_CALL = ('python3 -E -s "$VC_ROOT/scripts/headblob.py" '
               '--paths-file "<paths-file>"')
PATHS_TOKEN = "<paths-file>"
FALLBACK_LINE = "HEAD_BLOBS={}"
FAILED_LINE = "vibe-check: headblob.py failed"

# Text the four sites must no longer hold: the prose-composed guard command
# and every instruction to run one of the three git reads by hand.
FORBIDDEN = ('"$GUARD_PY"',
             'rev-parse "HEAD:',
             "git diff --quiet HEAD --",
             "git diff --cached --quiet --")

# The pre-fix sentences, for the reinsertion mutants.
OLD_GUARD_SENTENCE = (
    '`if [ -f "$GUARD_PY" ]; then python3 -E -s "$GUARD_PY" --root '
    '"$(git rev-parse --show-toplevel)" --path "<file>"; else echo '
    '"vibe-check: guard.py path is empty or missing — path refused" >&2; '
    'false; fi` must exit 0')
OLD_READ_SENTENCE = ('as the output of `git rev-parse "HEAD:<file>"`, and '
                     '`git diff --quiet HEAD -- <file>` exits non-zero')

INVALID = {"valid": False, "blob": None, "clean": False, "head_blob": None}

CLEAN = "src/a.py"
UNSTAGED = "src/b.py"
STAGED = "src/c.py"
ABSENT = "src/new.py"


def _temp_dir(case, prefix):
    tmp = tempfile.mkdtemp(prefix=prefix)
    case.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
    return os.path.realpath(tmp)


def clean_env():
    """os.environ with the developer's git config off and no inherited
    `GIT_*` or `PYTHON*` variable."""
    env = gitfixture.helper_env()
    for key in list(env):
        if key.startswith("PYTHON") or (
                key.startswith("GIT_") and key not in ("GIT_CONFIG_GLOBAL",
                                                       "GIT_CONFIG_NOSYSTEM")):
            del env[key]
    return env


def rev(repo, spec):
    return gitfixture.git(repo, "rev-parse", spec).stdout.strip()


def make_fixture(case):
    """A repo holding src/a.py (clean), src/b.py (unstaged edit), src/c.py
    (staged edit), a top-level a.py, and src/new.py on disk only.
    -> (base, repo)."""
    base = _temp_dir(case, "headblob-")
    repo = gitfixture.make_repo(base)
    for rel in (CLEAN, UNSTAGED, STAGED, "a.py"):
        gitfixture.write(repo, rel, "print(%r)\n" % rel)
    gitfixture.git(repo, "add", "-A")
    gitfixture.git(repo, "commit", "-qm", "fixture")
    gitfixture.write(repo, UNSTAGED, "print('edited')\n")
    gitfixture.write(repo, STAGED, "print('staged')\n")
    gitfixture.git(repo, "add", STAGED)
    gitfixture.write(repo, ABSENT, "print('new')\n")
    return base, repo


class GitShim(object):
    """A recording `git` first on PATH: it appends its argv to a log, then
    execs the real git with the same arguments."""

    def __init__(self, case):
        real = shutil.which("git", path=clean_env().get("PATH"))
        if not real:
            raise AssertionError("no git on PATH")
        self.dir = _temp_dir(case, "git-shim-")
        self.log = os.path.join(self.dir, "argv.log")
        path = os.path.join(self.dir, "git")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("#!/bin/sh\n"
                     "for vc_a in \"$@\"; do printf '%%s\\037' \"$vc_a\"; "
                     "done >> %s\n"
                     "printf '\\036' >> %s\n"
                     "exec %s \"$@\"\n"
                     % (_sh_quote(self.log), _sh_quote(self.log),
                        _sh_quote(real)))
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP
                 | stat.S_IXOTH)

    def env(self, extra=None):
        env = clean_env()
        env["PATH"] = self.dir + os.pathsep + env.get("PATH", "")
        env.update(extra or {})
        return env

    def reset(self):
        if os.path.exists(self.log):
            os.remove(self.log)

    def calls(self):
        """[argv list] for every git command run since the last reset."""
        if not os.path.exists(self.log):
            return []
        with open(self.log, "rb") as fh:
            data = fh.read().decode("utf-8", "surrogateescape")
        calls = []
        for record in data.split("\x1e"):
            if record:
                calls.append(record.split("\x1f")[:-1])
        return calls


def _sh_quote(text):
    return "'" + text.replace("'", "'\\''") + "'"


def write_list(case, names):
    folder = _temp_dir(case, "headblob-list-")
    path = os.path.join(folder, "paths.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(names, fh)
    return path


def run_helper(script, paths_file, cwd, env):
    proc = subprocess.run(
        [sys.executable, "-E", "-s", script, "--paths-file", paths_file],
        cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True,
        timeout=CALL_TIMEOUT)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


def mentions(argv, name):
    """True when a git argv names `name` (as a word, a `HEAD:` spec or a
    lifted pathspec)."""
    for arg in argv:
        if arg == name or arg.endswith(":" + name) or arg.endswith("/" + name):
            return True
    return False


ROOT_QUERY = ["rev-parse", "--show-toplevel"]


def rejected_names(base):
    """The hostile and escaping names the ruling requires, one absolute path
    outside the repo included."""
    return ("a b.py", "$(touch X).py", "-x", "../outside.py", "src/../a.py",
            os.path.join(base, "outside.py"))


# Names that fail the character or shape check: no git command at all.
NO_GIT_NAMES = ("a b.py", "$(touch X).py", "src/../a.py")


def rejected_name_problems(case, script):
    """Run `script` on each rejected name (alone, and mixed with a valid
    name) under a recording git shim -> one line per broken rule: the name
    not invalid, a git command naming it, or (for a character/shape
    failure) any git command at all; plus the valid name read wrongly in the
    mixed run."""
    base, repo = make_fixture(case)
    shim = GitShim(case)
    problems = []
    clean_blob = rev(repo, "HEAD:" + CLEAN)
    for name in rejected_names(base):
        shim.reset()
        rc, out, err = run_helper(script, write_list(case, [name]), repo,
                                  shim.env())
        try:
            result = json.loads(out)
        except ValueError:
            problems.append("%r: rc %d, output not JSON: %r %r"
                            % (name, rc, out, err))
            continue
        if rc != 0 or result != {name: INVALID}:
            problems.append("%r: rc %d, result %r" % (name, rc, result))
        calls = shim.calls()
        if any(mentions(c, name) for c in calls):
            problems.append("%r: a git command named it: %r" % (name, calls))
        extra = [c for c in calls if c != ROOT_QUERY]
        if extra:
            problems.append("%r: git ran beyond the root query: %r"
                            % (name, extra))
        if name in NO_GIT_NAMES and calls:
            problems.append("%r: git ran before the shape check: %r"
                            % (name, calls))
    shim.reset()
    names = list(rejected_names(base)) + [CLEAN]
    rc, out, err = run_helper(script, write_list(case, names), repo,
                              shim.env())
    try:
        result = json.loads(out)
    except ValueError:
        return problems + ["mixed: output not JSON: %r %r" % (out, err)]
    for name in rejected_names(base):
        if result.get(name) != INVALID:
            problems.append("mixed %r: %r" % (name, result.get(name)))
        if any(mentions(c, name) for c in shim.calls()):
            problems.append("mixed %r: a git command named it" % name)
    if result.get(CLEAN) != {"valid": True, "blob": clean_blob,
                             "clean": True, "head_blob": clean_blob}:
        problems.append("mixed %r: %r" % (CLEAN, result.get(CLEAN)))
    if not any(mentions(c, CLEAN) for c in shim.calls()):
        problems.append("the shim recorded no read of the valid name")
    if os.path.exists(os.path.join(repo, "X")):
        problems.append("a name ran a command substitution")
    return problems


def helper_source():
    with open(HEADBLOB, encoding="utf-8") as fh:
        return fh.read()


def mutant_root(case, replace_from, replace_to):
    """A copy of scripts/ (shipped modules only) whose headblob.py has
    `replace_from` replaced by `replace_to` -> the mutant script path."""
    root = _temp_dir(case, "headblob-mutant-")
    for name in os.listdir(SCRIPTS_DIR):
        if name.endswith(".py") and not name.startswith("test_"):
            shutil.copy(os.path.join(SCRIPTS_DIR, name), root)
    source = helper_source()
    if replace_from not in source:
        raise AssertionError("mutation anchor %r absent" % replace_from)
    mutated = source.replace(replace_from, replace_to)
    if mutated == source:
        raise AssertionError("mutation changed nothing")
    with open(os.path.join(root, "headblob.py"), "w", encoding="utf-8") as fh:
        fh.write(mutated)
    return os.path.join(root, "headblob.py")


def load_helper():
    """The headblob module, imported fresh from SCRIPTS_DIR."""
    sys.modules.pop("headblob", None)
    return importlib.import_module("headblob")


class ValidPath(unittest.TestCase):

    def setUp(self):
        self.base, self.repo = make_fixture(self)
        self.env = clean_env()

    def _run(self, names):
        rc, out, err = run_helper(HEADBLOB, write_list(self, names),
                                  self.repo, self.env)
        self.assertEqual(rc, 0, err)
        self.assertEqual(err, "")
        return json.loads(out)

    def test_clean_committed_file(self):
        blob = rev(self.repo, "HEAD:" + CLEAN)
        self.assertEqual(self._run([CLEAN]), {CLEAN: {
            "valid": True, "blob": blob, "clean": True, "head_blob": blob}})

    def test_unstaged_edit(self):
        blob = rev(self.repo, "HEAD:" + UNSTAGED)
        self.assertEqual(self._run([UNSTAGED]), {UNSTAGED: {
            "valid": True, "blob": blob, "clean": False, "head_blob": None}})

    def test_staged_edit(self):
        blob = rev(self.repo, "HEAD:" + STAGED)
        self.assertEqual(self._run([STAGED]), {STAGED: {
            "valid": True, "blob": blob, "clean": False, "head_blob": None}})

    def test_absent_at_head(self):
        self.assertEqual(self._run([ABSENT]), {ABSENT: {
            "valid": True, "blob": None, "clean": False, "head_blob": None}})

    def test_order_duplicates_and_empty(self):
        out = self._run([STAGED, CLEAN, STAGED, ABSENT])
        self.assertEqual(list(out), [STAGED, CLEAN, ABSENT])
        self.assertEqual(self._run([]), {})

    def test_dot_slash_name_reads_from_the_cwd(self):
        sub = os.path.join(self.repo, "src")
        rc, out, err = run_helper(HEADBLOB, write_list(self, ["./a.py"]),
                                  sub, self.env)
        self.assertEqual(rc, 0, err)
        blob = rev(self.repo, "HEAD:" + CLEAN)
        self.assertEqual(json.loads(out), {"./a.py": {
            "valid": True, "blob": blob, "clean": True, "head_blob": blob}})


class RejectedNames(unittest.TestCase):

    def test_rejected_names_run_no_git_command_for_the_name(self):
        self.assertEqual(rejected_name_problems(self, HEADBLOB), [])

    def test_the_shim_records_and_passes_through(self):
        base, repo = make_fixture(self)
        shim = GitShim(self)
        proc = subprocess.run(["git", "rev-parse", "HEAD:" + CLEAN],
                              cwd=repo, env=shim.env(), capture_output=True,
                              text=True, timeout=CALL_TIMEOUT)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), rev(repo, "HEAD:" + CLEAN))
        self.assertEqual(shim.calls(), [["rev-parse", "HEAD:" + CLEAN]])
        self.assertTrue(mentions(shim.calls()[0], CLEAN))


class BadInput(unittest.TestCase):

    def test_unreadable_or_malformed_list_exits_non_zero_silently(self):
        base, repo = make_fixture(self)
        folder = _temp_dir(self, "headblob-bad-")
        cases = {
            "missing": os.path.join(folder, "nope.json"),
            "directory": folder,
        }
        for name, data in (("not json", "[src/a.py"),
                           ("object", '{"src/a.py": 1}'),
                           ("string", '"src/a.py"'),
                           ("non-string entry", '["src/a.py", 3]'),
                           ("nested list", '[["src/a.py"]]'),
                           ("empty file", "")):
            path = os.path.join(folder, name.replace(" ", "-") + ".json")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(data)
            cases[name] = path
        shim = GitShim(self)
        for name, path in cases.items():
            with self.subTest(case=name):
                shim.reset()
                rc, out, err = run_helper(HEADBLOB, path, repo, shim.env())
                self.assertEqual(rc, 3, err)
                self.assertEqual(out, "")
                # The helper's own line, never a name or path.
                self.assertTrue(err.startswith("headblob.py: "), err)
                self.assertNotIn(path, err)
                self.assertNotIn("Traceback", err)
                self.assertEqual(len(err.splitlines()), 1, err)
                self.assertEqual(shim.calls(), [])

    def test_usage_error_exits_non_zero_silently(self):
        base, repo = make_fixture(self)
        for argv in ([], ["--paths"], ["--paths-file"]):
            with self.subTest(argv=argv):
                proc = subprocess.run(
                    [sys.executable, "-E", "-s", HEADBLOB] + argv, cwd=repo,
                    env=clean_env(), stdin=subprocess.DEVNULL,
                    capture_output=True, text=True, timeout=CALL_TIMEOUT)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, "")
                self.assertIn("usage: headblob.py", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)


class Mutants(unittest.TestCase):
    """Each lock above can fail: each mutant trips the rejected-name lock."""

    MUTANTS = {
        "reads before validating": (
            "    if not _valid(name, repo):\n",
            "    fi._git([\"rev-parse\", \"HEAD:\" + name], repo.cwd)\n"
            "    if not _valid(name, repo):\n"),
        "skips the guard command": (
            "return fi._guard_command_accepts(repo.root(), name)",
            "return True"),
        "skips the shape check": (
            "    if not _shape_ok(name):\n        return False\n", ""),
    }

    def test_each_mutant_trips_the_rejected_name_lock(self):
        for label, (old, new) in self.MUTANTS.items():
            with self.subTest(mutant=label):
                script = mutant_root(self, old, new)
                self.assertNotEqual(rejected_name_problems(self, script), [])

    def test_an_unmutated_copy_passes(self):
        script = mutant_root(self, "EXIT_OK = 0\n", "EXIT_OK = 0  # copy\n")
        self.assertEqual(rejected_name_problems(self, script), [])


class SubfolderParity(unittest.TestCase):
    """From a subfolder, head_blob answers equal finalize_inputs.head_blobs
    on a fix-verdict state naming the same files."""

    def test_same_answers_as_finalize_inputs(self):
        import finalize_inputs
        base, repo = make_fixture(self)
        gitfixture.write(repo, "src/d/x.py", "x\n")
        gitfixture.write(repo, "src/src/a.py", "shadow\n")
        gitfixture.git(repo, "add", "src/d/x.py", "src/src/a.py")
        gitfixture.git(repo, "commit", "-qm", "x", "--", "src/d/x.py",
                       "src/src/a.py")
        # A same-named file under the cwd is edited: a plain name must still
        # be checked against the file it reads from the top.
        gitfixture.write(repo, "src/src/a.py", "shadow edited\n")
        sub = os.path.join(repo, "src")
        names = [CLEAN, UNSTAGED, STAGED, ABSENT, "a.py", "./a.py",
                 "./b.py", "d/x.py", "./d/x.py", "./d/../a.py", "../a.py",
                 "src/../a.py", "../outside.py", "-x"]
        findings = [{"stable_hash": "h%02d" % i, "file": n}
                    for i, n in enumerate(names)]
        state = {"passes": [{"pass_number": 2, "findings": findings}],
                 "fix_verdicts": {f["stable_hash"]: {"verdict": "obsolete",
                                                     "at_pass": 2}
                                  for f in findings}}
        with mock.patch.dict(os.environ, clean_env(), clear=True):
            want = finalize_inputs.head_blobs(state, cwd=sub)
            got = load_helper().head_blob_map(names, cwd=sub)
        self.assertEqual(list(got), names)
        self.assertEqual({n: r["head_blob"] for n, r in got.items()
                          if r["head_blob"]}, want)
        # Not vacuous: plain and ./ names bound, dirty ones not.
        self.assertIn(CLEAN, want)
        self.assertIn("./a.py", want)
        self.assertIn("./d/x.py", want)
        self.assertNotIn("d/x.py", want)   # read from the top: no such file
        self.assertNotIn(UNSTAGED, want)
        self.assertNotIn(STAGED, want)


def site_fence(rel):
    return tccv.fence_holding(rel, FENCE_NEEDLE)


def run_fence(case, shell, body, cwd, env):
    folder = _temp_dir(case, "headblob-fence-")
    path = os.path.join(folder, "fence.sh")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body + "\n")
    argv = [shell, "-f", path] if shell == ZSH else [shell, path]
    proc = subprocess.run(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=CALL_TIMEOUT)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


def printed_blobs(out):
    """The object printed after the one `HEAD_BLOBS=` line."""
    return json.loads(tccv.printed_literal(out, "HEAD_BLOBS"))


def root_without_helper(case):
    """A plugin root whose scripts/ holds every shipped module but
    headblob.py."""
    root = _temp_dir(case, "headblob-root-")
    os.makedirs(os.path.join(root, "scripts"))
    for name in os.listdir(SCRIPTS_DIR):
        if (name.endswith(".py") and not name.startswith("test_")
                and name != "headblob.py"):
            shutil.copy(os.path.join(SCRIPTS_DIR, name),
                        os.path.join(root, "scripts"))
    return root


class MissingHelper(unittest.TestCase):

    def setUp(self):
        self.base, self.repo = make_fixture(self)
        self.shim = GitShim(self)
        self.names = [CLEAN, UNSTAGED, "../outside.py"]
        self.list_file = write_list(self, self.names)

    def _run_site(self, rel, root, shell):
        body = tccv.substitute(site_fence(rel), ((PATHS_TOKEN,
                                                  self.list_file),))
        self.shim.reset()
        return run_fence(self, shell, body, self.repo,
                         self.shim.env({"VC_ROOT": root}))

    def _fails_closed(self, root):
        for rel in SITES:
            for shell in SHELLS:
                with self.subTest(site=rel, shell=shell):
                    rc, out, err = self._run_site(rel, root, shell)
                    self.assertEqual(self.shim.calls(), [], err)
                    self.assertEqual(rc, 0, err)
                    self.assertEqual(printed_blobs(out), {}, out)
                    self.assertIn(FAILED_LINE, err)
                    # Every name is then read as invalid: null, not clean.
                    blobs = printed_blobs(out)
                    for name in self.names:
                        self.assertNotIn(name, blobs)

    def test_helper_removed(self):
        self._fails_closed(root_without_helper(self))

    def test_empty_vc_root(self):
        self._fails_closed("")

    def test_live_root_binds_the_real_blob(self):
        blob = rev(self.repo, "HEAD:" + CLEAN)
        for rel in SITES:
            for shell in SHELLS:
                with self.subTest(site=rel, shell=shell):
                    rc, out, err = self._run_site(rel, PLUGIN_ROOT, shell)
                    self.assertEqual(rc, 0, err)
                    self.assertNotIn(FAILED_LINE, err)
                    blobs = printed_blobs(out)
                    self.assertEqual(blobs[CLEAN]["head_blob"], blob)
                    self.assertIsNone(blobs[UNSTAGED]["head_blob"])
                    self.assertEqual(blobs["../outside.py"], INVALID)
                    self.assertTrue(any(mentions(c, CLEAN)
                                        for c in self.shim.calls()))
                    self.assertFalse(any(mentions(c, "../outside.py")
                                         for c in self.shim.calls()))

    def test_empty_helper_output_fails_closed(self):
        root = root_without_helper(self)
        with open(os.path.join(root, "scripts", "headblob.py"), "w",
                  encoding="utf-8") as fh:
            fh.write("")
        for rel in SITES:
            for shell in SHELLS:
                with self.subTest(site=rel, shell=shell):
                    rc, out, err = self._run_site(rel, root, shell)
                    self.assertEqual(self.shim.calls(), [])
                    self.assertEqual(printed_blobs(out), {})
                    self.assertIn(FAILED_LINE, err)


def _dedent(body):
    return "\n".join(line.strip() for line in body.splitlines())


def site_problems(text):
    """One line per rule the instruction text breaks: the helper fence is
    missing, lacks its call or its fallback, or the text still tells the
    model to compose the guard command or run a git read itself."""
    problems = []
    fences = [b for _, b in tccv.bash_fences(text) if FENCE_NEEDLE in b]
    if len(fences) != 1:
        problems.append("%d helper fences (want 1)" % len(fences))
    for body in fences:
        if HELPER_CALL not in body:
            problems.append("fence lacks the helper call")
        flat = _dedent(body)
        if "else\nprintf 'HEAD_BLOBS={}\\n'" not in flat:
            problems.append("fence lacks the HEAD_BLOBS={} fallback")
        if '&& [ -n "$HEAD_BLOBS" ]; then' not in body:
            problems.append("fence does not treat empty output as failure")
    for needle in FORBIDDEN:
        if needle in text:
            problems.append("still holds %r" % needle)
    if "headblob.py" not in text:
        problems.append("does not name headblob.py")
    return problems


class SiteProse(unittest.TestCase):

    def test_each_site_calls_the_helper_and_composes_no_read(self):
        for rel in SITES:
            with self.subTest(site=rel):
                self.assertEqual(site_problems(tccv.read_rel(rel)), [])

    def test_the_four_fences_are_one_text(self):
        bodies = {_dedent(site_fence(rel)) for rel in SITES}
        self.assertEqual(len(bodies), 1, bodies)

    def test_prose_mutants(self):
        text = tccv.read_rel(SITES[0])
        fence = site_fence(SITES[0])
        mutants = {
            "guard sentence back": text + "\n" + OLD_GUARD_SENTENCE + "\n",
            "git reads back": text + "\n" + OLD_READ_SENTENCE + "\n",
            "fence removed": text.replace(fence, "true"),
            "fallback removed": text.replace(
                "printf 'HEAD_BLOBS={}\\n'", "exit 1"),
            "empty output accepted": text.replace(
                ' && [ -n "$HEAD_BLOBS" ]', ""),
        }
        for label, mutant in mutants.items():
            with self.subTest(mutant=label):
                self.assertNotEqual(mutant, text)
                self.assertNotEqual(site_problems(mutant), [])


if __name__ == "__main__":
    unittest.main()

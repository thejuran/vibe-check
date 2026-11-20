"""Tests for scope_trust.py — may a saved starting point narrow an incremental
review (999.27)?

OLD SIDE (literal 2.15.0). Four files are written byte for byte from the
2.15.0 release commit (`V215_COMMIT`) into a temp plugin root:
`phases/review/05-state.md` (the step-2 bind fence is cut out of it),
`phases/review/30-collect-score.md` (the range fence and the "default or GSD,
pass >= 2" range source are cut out of it), `scripts/carry_state.py` (the
`last-head-sha` CLI the bind fence calls) and `scripts/diff_ranges.py` (the
helper the range fence pipes into). Nothing on the old side is re-typed;
`test_materializer_is_literal_d5acc19` proves blob identity.

CANDIDATE SIDE. The working-tree `scope_trust.py check`, run as a subprocess.

THE REPRODUCTION. A temp repo on branch feat/x cut from main at B0, with a
committed change on f.txt line 3 and an uncommitted edit on line 5, in two
shapes:
    head             the state file (not in the index) saves HEAD itself
    committed-state  a commit carries the state file, which saves the commit
                     before it
On 2.15.0 the bind fence prints the saved value after `LAST_REVIEWED_SHA=`,
and the pass >= 2 range source built from it no longer contains line 3,
while the same range source from B0 does; `git merge-base --is-ancestor`
accepts the saved value too, so ancestry cannot be the repair. The candidate
must call that state unconfirmed (exit 3, `SAVED_SHA=` + `SCOPE_STATUS=`,
never a `LAST_REVIEWED_SHA=` line).

CONTROLS (both sides must agree). The CR-01 refusal of anything that is not a
commit id, and the refusal reason line per bad state file, are the same on
the literal 2.15.0 CLI and on the candidate.
"""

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
import test_diff_ranges as tdr  # noqa: E402  (fence cutters, bind-fence runner)
from gitfixture import git, write  # noqa: E402

SCOPE_TRUST_PY = os.path.join(SCRIPTS_DIR, "scope_trust.py")

# The 2.15.0 release commit (PR #12 squash). The old side of every
# comparison here is exactly what was committed there.
V215_COMMIT = "d5acc19"
V215_PREFIX = "plugins/vibe-check/"
V215_FILES = ("phases/review/05-state.md",
              "phases/review/30-collect-score.md",
              "scripts/carry_state.py",
              "scripts/diff_ranges.py")

# Frozen copies of the 2.15.0 needles: the live constants in
# test_diff_ranges follow the working-tree prose, which moves on.
OLD_HEAD_SHA_CALL = 'carry_state.py" last-head-sha < "$STATE_FILE"'
OLD_HEAD_SHA_HALT = (
    "Review halted — the state file's last-pass head_sha is not a commit "
    "sha; nothing was scored. Set that pass's head_sha to the full 40-hex sha "
    "of the last reviewed commit (or restore the state file from git) and "
    "re-run; --finalize does not read this value and still works.")
OLD_INCR_PLACEHOLDER = '"<last-reviewed-sha>"'
OLD_INCR_ROW = "default or GSD"

LINES = ("one", "two", "three", "four", "five", "six")
STATE_REL = ".turingmind/state/format-53/repo-feat-x.json"
BAD_HEADS = (tdr.INJECTION_PAYLOAD, "HEAD", "", None, "A" * 40)
CALL_TIMEOUT = 60


def clean_env():
    """os.environ with the developer's git config off and no inherited
    `GIT_*` variable (a hook or a linked worktree may set GIT_DIR)."""
    env = gitfixture.helper_env()
    for key in list(env):
        if key.startswith("GIT_") and key not in ("GIT_CONFIG_GLOBAL",
                                                  "GIT_CONFIG_NOSYSTEM"):
            del env[key]
    return env


def _git_show(spec):
    proc = subprocess.run(
        ["git", "show", spec], cwd=SCRIPTS_DIR, env=clean_env(),
        stdin=subprocess.DEVNULL, capture_output=True, timeout=CALL_TIMEOUT)
    if proc.returncode != 0:
        raise AssertionError("cannot read %s at %s (needs full history): %s"
                             % (spec, V215_COMMIT,
                                proc.stderr.decode(errors="replace")))
    return proc.stdout


def _temp_dir(case, prefix):
    tmp = tempfile.mkdtemp(prefix=prefix)
    case.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
    return os.path.realpath(tmp)


def materialize_v215_review(case):
    """Write every V215_FILES entry as committed at d5acc19 under a fresh
    temp plugin root (removed when `case` ends) ->
    (old_root, old_bind_fence, old_collect_text)."""
    root = _temp_dir(case, "v215-review-")
    for rel in V215_FILES:
        data = _git_show(V215_COMMIT + ":" + V215_PREFIX + rel)
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
    with open(os.path.join(root, "phases", "review", "05-state.md"),
              encoding="utf-8") as fh:
        fence = tdr._fence_holding(fh.read(), OLD_HEAD_SHA_CALL)
    case.assertIsNotNone(fence, "2.15.0 bind fence not found")
    case.assertIn(OLD_HEAD_SHA_HALT, fence)
    with open(os.path.join(root, "phases", "review", "30-collect-score.md"),
              encoding="utf-8") as fh:
        collect = fh.read()
    return root, fence, collect


def _decode(data):
    return data.decode("utf-8", "surrogateescape")


def run_check(repo, state_path, helper=SCOPE_TRUST_PY, env_extra=None):
    """`<helper> check --root <repo> --state <state_path>` as a subprocess,
    stdout/stderr decoded. `helper` lets a mutant copy run the same rows."""
    env = clean_env()
    env["GIT_CEILING_DIRECTORIES"] = os.path.dirname(os.path.realpath(repo))
    env.update(env_extra or {})
    proc = subprocess.run(
        [sys.executable, helper, "check", "--root", repo,
         "--state", state_path],
        cwd=repo, env=env, stdin=subprocess.DEVNULL, capture_output=True,
        timeout=CALL_TIMEOUT)
    return subprocess.CompletedProcess(proc.args, proc.returncode,
                                       _decode(proc.stdout),
                                       _decode(proc.stderr))


def run_old_cli(old_root, state_bytes, cwd, env_extra=None):
    """The literal 2.15.0 `carry_state.py last-head-sha` with `state_bytes`
    on stdin -> (returncode, stdout, stderr) as text."""
    env = clean_env()
    env.update(env_extra or {})
    proc = subprocess.run(
        [sys.executable, os.path.join(old_root, "scripts", "carry_state.py"),
         "last-head-sha"],
        cwd=cwd, env=env, input=state_bytes, capture_output=True,
        timeout=CALL_TIMEOUT)
    return proc.returncode, _decode(proc.stdout), _decode(proc.stderr)


def run_old_bind(old_root, old_bind_fence, repo, state_path, env_extra=None):
    """The 2.15.0 step-2 bind fence in a fresh `bash -s`, VC_ROOT at the
    materialized root, FINALIZE_MODE=0 (a normal review)."""
    extra = {"VC_ROOT": old_root, "FINALIZE_MODE": "0"}
    extra.update(env_extra or {})
    return tdr.run_bind_fence(old_bind_fence, repo, state_path, extra)


def old_ranges(case, old_root, old_collect_text, repo, sha):
    """The 2.15.0 "default or GSD, pass >= 2" range source with `sha`
    substituted, run through the 2.15.0 range fence in a fresh `bash -s`
    -> the parsed changed_line_ranges."""
    source = tdr.prose_range_source(old_collect_text, OLD_INCR_ROW)
    case.assertEqual(source.count(OLD_INCR_PLACEHOLDER), 1, source)
    source = source.replace(OLD_INCR_PLACEHOLDER, '"%s"' % sha)
    fence = tdr.prose_range_fence(old_collect_text)
    case.assertIn("<range source>", fence)
    env = clean_env()
    env["VC_ROOT"] = old_root
    env.pop("PHASE_START", None)
    env.pop("LAST_REVIEWED_SHA", None)
    proc = subprocess.run(
        ["bash", "-s"], input=fence.replace("<range source>", source),
        cwd=repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, timeout=CALL_TIMEOUT)
    case.assertEqual(proc.returncode, 0, proc.stderr)
    return json.loads(proc.stdout)


def _state_text(head):
    return json.dumps({"passes": [{"pass_number": 1, "head_sha": head,
                                   "findings": []}]})


class ScopeRepo:
    """The 999.27 fixture. Every git precondition is made here: main from
    make_repo, B0 on main, feat/x cut from it, explicit commits."""

    def __init__(self, case, shape):
        self.tmp = _temp_dir(case, "scope-trust-")
        repo = self.repo = gitfixture.make_repo(self.tmp)
        lines = list(LINES)
        self._write_lines(lines)
        git(repo, "add", "f.txt")
        git(repo, "commit", "-q", "-m", "B0")
        self.base = self._rev("HEAD")
        git(repo, "checkout", "-q", "-b", "feat/x")
        lines[2] = "THREE"
        self._write_lines(lines)
        git(repo, "commit", "-q", "-a", "-m", "change line 3")
        changed = self._rev("HEAD")
        self.state_path = os.path.join(repo, STATE_REL)
        if shape == "head":
            self.saved = changed
            write(repo, STATE_REL, _state_text(self.saved))
        elif shape == "committed-state":
            self.saved = changed
            write(repo, STATE_REL, _state_text(self.saved))
            git(repo, "add", STATE_REL)
            git(repo, "commit", "-q", "-m", "commit the review state")
        else:
            raise AssertionError("unknown shape %r" % shape)
        lines[4] = "FIVE"
        self._write_lines(lines)
        self.head = self._rev("HEAD")
        if shape == "head":
            case.assertEqual(self.saved, self.head)
        else:
            case.assertNotEqual(self.saved, self.head)
        tracked = git(repo, "ls-files", "--", STATE_REL).stdout.strip()
        case.assertEqual(tracked, STATE_REL if shape == "committed-state"
                         else "")

    def _write_lines(self, lines):
        write(self.repo, "f.txt", "".join(ln + "\n" for ln in lines))

    def _rev(self, rev):
        return git(self.repo, "rev-parse", rev).stdout.strip()


def refusal_reason_problems(case, old_root, helper=SCOPE_TRUST_PY):
    """Each bad state file, as raw bytes, on the literal 2.15.0 CLI's stdin
    and as the candidate's --state file. [] when every row refuses with the
    same (returncode, stdout, stderr) on both sides, exit 2, empty stdout and
    the row's own carry_state reason, never the head_sha reason."""
    rows = (
        ("invalid JSON", b"not json", carry_state.REASON_STATE_JSON),
        ("non-UTF-8 bytes", b"\xff\xfe", carry_state.REASON_STATE_JSON),
        ("empty object", b"{}", carry_state.REASON_PASSES),
        ("empty passes", b'{"passes": []}', carry_state.REASON_PASSES),
    )
    problems = []
    for name, data, expected in rows:
        tmp = _temp_dir(case, "scope-reason-")
        path = os.path.join(tmp, "state.json")
        with open(path, "wb") as fh:
            fh.write(data)
        old = run_old_cli(old_root, data, tmp)
        proc = run_check(tmp, path, helper=helper)
        new = (proc.returncode, proc.stdout, proc.stderr)
        if old != new:
            problems.append("%s: old %r != candidate %r" % (name, old, new))
        if new[0] != 2 or new[1] != "":
            problems.append("%s: candidate did not refuse: %r" % (name, new))
        if new[2] != expected:
            problems.append("%s: candidate reason %r, expected %r"
                            % (name, new[2], expected))
        if new[2] == carry_state.REASON_HEAD_SHA:
            problems.append("%s: collapsed to the head_sha reason" % name)
    return problems


class Repro999_27(unittest.TestCase):
    """999.27 on the literal 2.15.0 procedure (old side, green) and the
    candidate's answer for the same state (RED until the trust check)."""

    SHAPES = ("head", "committed-state")

    def setUp(self):
        (self.old_root, self.old_fence,
         self.old_collect) = materialize_v215_review(self)

    def test_materializer_is_literal_d5acc19(self):
        env = clean_env()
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

    def _old_side(self, shape):
        fx = ScopeRepo(self, shape)
        proc = run_old_bind(self.old_root, self.old_fence, fx.repo,
                            fx.state_path)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, "LAST_REVIEWED_SHA=%s\n" % fx.saved)
        self.assertEqual(proc.stderr, "")
        printed = proc.stdout[len("LAST_REVIEWED_SHA="):].strip()
        # The bound literal hides the committed change on line 3 ...
        narrowed = old_ranges(self, self.old_root, self.old_collect,
                              fx.repo, printed)
        self.assertEqual(narrowed["f.txt"], [[5, 5]])
        # ... which the same range source from the original base shows.
        full = old_ranges(self, self.old_root, self.old_collect,
                          fx.repo, fx.base)
        self.assertEqual(full["f.txt"], [[3, 3], [5, 5]])

    def test_repro_999_27_old_head(self):
        self._old_side("head")

    def test_repro_999_27_old_committed_state(self):
        self._old_side("committed-state")

    def test_ancestor_check_accepts_the_crafted_value(self):
        for shape in self.SHAPES:
            with self.subTest(shape=shape):
                fx = ScopeRepo(self, shape)
                proc = git(fx.repo, "merge-base", "--is-ancestor", fx.saved,
                           "HEAD", check=False)
                self.assertEqual(proc.returncode, 0, proc.stderr)

    def _candidate(self, shape):
        fx = ScopeRepo(self, shape)
        proc = run_check(fx.repo, fx.state_path)
        self.assertEqual(proc.returncode, 3,
                         "saved starting point was not reported unconfirmed: "
                         "%r" % (proc.stdout,))
        self.assertEqual([ln for ln in proc.stdout.splitlines()
                          if ln.startswith("LAST_REVIEWED_SHA=")], [])
        self.assertEqual(proc.stdout, "SAVED_SHA=%s\nSCOPE_STATUS=no-record\n"
                         % fx.saved)

    def test_repro_999_27_candidate_head(self):
        self._candidate("head")

    def test_repro_999_27_candidate_committed_state(self):
        self._candidate("committed-state")


class Cr01Control(unittest.TestCase):
    """The Phase 60 CR-01 refusal and the refusal reason per bad state file
    are the same on the literal 2.15.0 side and on the candidate."""

    def setUp(self):
        (self.old_root, self.old_fence,
         _collect) = materialize_v215_review(self)
        self.fx = ScopeRepo(self, "head")

    def _state(self, head):
        tmp = _temp_dir(self, "scope-cr01-")
        return tdr._write_state(tmp, head)

    def test_cr01_control_non_sha_values_refuse_on_both_sides(self):
        for head in BAD_HEADS:
            with self.subTest(head=head):
                marker_dir = _temp_dir(self, "scope-marker-")
                extra = {"T": marker_dir}
                path = self._state(head)
                with open(path, "rb") as fh:
                    data = fh.read()
                old = run_old_cli(self.old_root, data, self.fx.repo, extra)
                self.assertEqual(old, (2, "", carry_state.REASON_HEAD_SHA))
                proc = run_check(self.fx.repo, path, env_extra=extra)
                self.assertEqual((proc.returncode, proc.stdout, proc.stderr),
                                 old)
                bind = run_old_bind(self.old_root, self.old_fence,
                                    self.fx.repo, path, extra)
                self.assertEqual(bind.returncode, 1)
                self.assertEqual(bind.stdout, "")
                self.assertFalse(os.path.exists(
                    os.path.join(marker_dir, "pwned")))

    def test_cr01_control_missing_state_file_halts_on_both_sides(self):
        path = os.path.join(_temp_dir(self, "scope-absent-"), "absent.json")
        bind = run_old_bind(self.old_root, self.old_fence, self.fx.repo,
                            path)
        self.assertEqual(bind.returncode, 1)
        self.assertEqual(bind.stdout, "")
        self.assertEqual(bind.stderr.strip().splitlines()[-1],
                         OLD_HEAD_SHA_HALT)
        proc = run_check(self.fx.repo, path)
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr),
                         (2, "", carry_state.REASON_HEAD_SHA))

    def test_cr01_control_refusal_reason_matches_2_15_0(self):
        self.assertEqual(refusal_reason_problems(self, self.old_root), [])

# ---------------------------------------------------------------------------
# Trust core: the private copy under the git directory, check / record /
# confirm --choice saved, the write boundary, the AST locks and the mutants.
# ---------------------------------------------------------------------------

TRUSTED = "LAST_REVIEWED_SHA=%s\nSCOPE_BASIS=trusted\n"
CONFIRMED = "LAST_REVIEWED_SHA=%s\nSCOPE_BASIS=confirmed\n"
UNCONFIRMED = "SAVED_SHA=%s\nSCOPE_STATUS=%s\n"
RECORD_WRITTEN = "SCOPE_RECORD=written\n"
RECORD_NOT_WRITTEN = "SCOPE_RECORD=not-written\n"
NOTE_NOT_WRITTEN = ("note: starting point not remembered (private copy could "
                    "not be written)\n")
NOTE_ROUTE = ("note: starting point not remembered (only a default or GSD "
              "pass reviews up to HEAD)\n")
NOTE_EXPECT = ("note: starting point not remembered (the saved pass is not "
               "this pass's commit at HEAD)\n")
STORE_REL = os.path.join("vibe-check", "scope-trust")
OTHER_STATE_REL = ".turingmind/state/format-53/repo-feat-y.json"
ABSENT_SHA = "a" * 40

# The helper's import set, exactly.
HELPER_IMPORTS = {"carry_state", "hashlib", "json", "os", "subprocess", "sys",
                  "tempfile"}

# Mutant anchors: each source line occurs exactly once in scope_trust.py.
MUTANT_RECORD_OLD = ("written = write_record(record_path(root, state_path), "
                     "sha)")
MUTANT_RECORD_NEW = "written = False"
MUTANT_COMPARE_OLD = "if recorded == saved:"
MUTANT_COMPARE_TRUE = "if True:"
MUTANT_COMPARE_ANCESTOR = ('if _git(root, ["merge-base", "--is-ancestor", '
                           'saved, "HEAD"]) is not None:')
MUTANT_CR01_OLD = "saved = carry_state.last_head_sha(state)"
MUTANT_CR01_NEW = 'saved = state["passes"][-1].get("head_sha")'
MUTANT_KEY_OLD = "hashlib.sha256(os.fsencode(state_path)).hexdigest()"
MUTANT_KEY_NEW = 'hashlib.sha256(b"one-key").hexdigest()'
MUTANT_CONFIRM_OLD = ("written = write_record(record_path(root, state_path), "
                      "saved)")
MUTANT_CONFIRM_NEW = "written = True"
# The record guards: only a default or GSD pass records, and only the commit
# it reviewed (the head_sha it wrote, which is still HEAD).
MUTANT_ROUTE_OLD = "if mode not in RECORD_MODES:"
MUTANT_EXPECT_OLD = "if sha != expect:"
MUTANT_HEAD_OLD = "if sha != head:"
MUTANT_GUARD_OFF = "if False:"
# Mutant R: every state refusal collapsed to the head_sha reason. Imported by
# the prose tests for the same mutant at fence level.
REASON_COLLAPSE_OLD = 'return EXIT_REFUSED, "", reason'
REASON_COLLAPSE_NEW = 'return EXIT_REFUSED, "", carry_state.REASON_HEAD_SHA'


def run_cli(args, repo, helper=SCOPE_TRUST_PY, env_extra=None):
    """`<helper> <args...>` as a subprocess in `repo`, same env rules as
    run_check, stdout/stderr decoded."""
    env = clean_env()
    env["GIT_CEILING_DIRECTORIES"] = os.path.dirname(os.path.realpath(repo))
    env.update(env_extra or {})
    proc = subprocess.run(
        [sys.executable, helper, *args], cwd=repo, env=env,
        stdin=subprocess.DEVNULL, capture_output=True, timeout=CALL_TIMEOUT)
    return subprocess.CompletedProcess(proc.args, proc.returncode,
                                       _decode(proc.stdout),
                                       _decode(proc.stderr))


def _triple(proc):
    return (proc.returncode, proc.stdout, proc.stderr)


def cli_check(root, state, helper=SCOPE_TRUST_PY, env_extra=None):
    return _triple(run_cli(["check", "--root", root, "--state", state], root,
                           helper, env_extra))


def state_head(state):
    """The last pass's head_sha in the state file, read here independently
    of the helper, or "" when there is no string to read."""
    try:
        with open(state, encoding="utf-8") as fh:
            head = json.load(fh)["passes"][-1]["head_sha"]
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return ""
    return head if isinstance(head, str) else ""


def cli_record(root, state, helper=SCOPE_TRUST_PY, mode="default",
               expect=None):
    """`record` as Phase 4.5 runs it after a `mode` pass. `expect` is the
    head_sha that pass wrote; by default the state's last one, which is
    what an honest pass just persisted."""
    if expect is None:
        expect = state_head(state)
    return _triple(run_cli(["record", "--root", root, "--state", state,
                            "--mode", mode, "--expect", expect], root,
                           helper))


def cli_confirm(root, state, saved, helper=SCOPE_TRUST_PY, choice="saved",
                mode="default"):
    return _triple(run_cli(["confirm", "--root", root, "--state", state,
                            "--choice", choice, "--saved", saved,
                            "--mode", mode, "--phase-start", ""], root,
                           helper))


def expected_record_path(git_dir, state_path):
    """Computed here, independently of the helper."""
    name = hashlib.sha256(os.fsencode(state_path)).hexdigest() + ".json"
    return os.path.join(git_dir, STORE_REL, name)


def plant_record(repo, state_path, data):
    path = expected_record_path(os.path.join(repo, ".git"), state_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data if isinstance(data, bytes) else data.encode("utf-8"))
    return path


def in_process_env(repo):
    env = clean_env()
    env["GIT_CEILING_DIRECTORIES"] = os.path.dirname(os.path.realpath(repo))
    return mock.patch.dict(os.environ, env, clear=True)


def mutated_helper(case, old, new):
    """scope_trust.py with `old` (present exactly once) replaced by `new`,
    written with carry_state.py into `<temp dir>/scripts/` -> its path."""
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


# --- named scenarios: each returns [] when it holds -------------------------

def scenario_legit_resume(case, helper=SCOPE_TRUST_PY):
    """Record at H1, commit on, check with the state still at H1 -> trusted."""
    fx = ScopeRepo(case, "head")
    problems = []
    rec = cli_record(fx.repo, fx.state_path, helper)
    if rec != (0, RECORD_WRITTEN, ""):
        problems.append("record: %r" % (rec,))
    git(fx.repo, "commit", "-q", "-a", "-m", "next change")
    got = cli_check(fx.repo, fx.state_path, helper)
    if got != (0, TRUSTED % fx.saved, ""):
        problems.append("check after record: %r" % (got,))
    return problems


def scenario_confirm_once(case, helper=SCOPE_TRUST_PY):
    """Unconfirmed, the owner confirms once, the next check is trusted."""
    fx = ScopeRepo(case, "head")
    problems = []
    first = cli_check(fx.repo, fx.state_path, helper)
    if first != (3, UNCONFIRMED % (fx.saved, "no-record"), ""):
        problems.append("first check: %r" % (first,))
    conf = cli_confirm(fx.repo, fx.state_path, fx.saved, helper)
    if conf != (0, CONFIRMED % fx.saved, ""):
        problems.append("confirm: %r" % (conf,))
    again = cli_check(fx.repo, fx.state_path, helper)
    if again != (0, TRUSTED % fx.saved, ""):
        problems.append("check after confirm asked again: %r" % (again,))
    return problems


def scenario_two_keys(case, helper=SCOPE_TRUST_PY):
    """A record for state A never vouches for state B, same sha."""
    fx = ScopeRepo(case, "head")
    other = os.path.join(fx.repo, OTHER_STATE_REL)
    write(fx.repo, OTHER_STATE_REL, _state_text(fx.saved))
    problems = []
    rec = cli_record(fx.repo, fx.state_path, helper)
    if rec != (0, RECORD_WRITTEN, ""):
        problems.append("record A: %r" % (rec,))
    got_a = cli_check(fx.repo, fx.state_path, helper)
    if got_a != (0, TRUSTED % fx.saved, ""):
        problems.append("check A: %r" % (got_a,))
    got_b = cli_check(fx.repo, other, helper)
    if got_b != (3, UNCONFIRMED % (fx.saved, "no-record"), ""):
        problems.append("check B trusted A's record: %r" % (got_b,))
    return problems


def _no_store(fx):
    return not os.path.exists(os.path.join(fx.repo, ".git", STORE_REL))


def scenario_record_route(case, helper=SCOPE_TRUST_PY):
    """A PR, range or --all pass never records, even when the state's
    head_sha is HEAD and is the value that pass wrote."""
    fx = ScopeRepo(case, "head")
    problems = []
    for mode in ("range", "pr", "all"):
        got = cli_record(fx.repo, fx.state_path, helper, mode=mode,
                         expect=fx.saved)
        if got != (0, RECORD_NOT_WRITTEN, NOTE_ROUTE):
            problems.append("record --mode %s: %r" % (mode, got))
        if not _no_store(fx):
            problems.append("record --mode %s wrote the store" % mode)
        after = cli_check(fx.repo, fx.state_path, helper)
        if after != (3, UNCONFIRMED % (fx.saved, "no-record"), ""):
            problems.append("check after --mode %s: %r" % (mode, after))
    return problems


def scenario_record_expect(case, helper=SCOPE_TRUST_PY):
    """The state's head_sha is HEAD, but it is not the commit this pass
    says it reviewed (the pass's own write did not land): nothing is
    recorded."""
    fx = ScopeRepo(case, "head")
    got = cli_record(fx.repo, fx.state_path, helper, expect=fx.base)
    problems = []
    if got != (0, RECORD_NOT_WRITTEN, NOTE_EXPECT):
        problems.append("record --expect <other commit>: %r" % (got,))
    if not _no_store(fx):
        problems.append("record --expect <other commit> wrote the store")
    return problems


def scenario_record_stale(case, helper=SCOPE_TRUST_PY):
    """The state's head_sha equals --expect but HEAD has moved on: the
    record is never older than the tree the pass ran on."""
    fx = ScopeRepo(case, "committed-state")
    got = cli_record(fx.repo, fx.state_path, helper, expect=fx.saved)
    problems = []
    if got != (0, RECORD_NOT_WRITTEN, NOTE_EXPECT):
        problems.append("record with HEAD moved on: %r" % (got,))
    if not _no_store(fx):
        problems.append("record with HEAD moved on wrote the store")
    return problems


def scenario_candidate(case, helper=SCOPE_TRUST_PY):
    """999.27: both shapes are unconfirmed, never bound."""
    problems = []
    for shape in Repro999_27.SHAPES:
        fx = ScopeRepo(case, shape)
        got = cli_check(fx.repo, fx.state_path, helper)
        if got != (3, UNCONFIRMED % (fx.saved, "no-record"), ""):
            problems.append("%s: %r" % (shape, got))
    return problems


def scenario_cr01(case, helper=SCOPE_TRUST_PY):
    """Every non-sha head_sha is refused with the head_sha reason."""
    fx = ScopeRepo(case, "head")
    problems = []
    for head in BAD_HEADS:
        marker_dir = _temp_dir(case, "scope-marker-")
        path = tdr._write_state(_temp_dir(case, "scope-cr01-"), head)
        got = cli_check(fx.repo, path, helper, {"T": marker_dir})
        if got != (2, "", carry_state.REASON_HEAD_SHA):
            problems.append("%r: %r" % (head, got))
        if os.path.exists(os.path.join(marker_dir, "pwned")):
            problems.append("%r: marker created" % (head,))
    return problems


# --- AST locks: each takes helper SOURCE TEXT -> list of problems ----------

def _imported(tree):
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "<relative>").split(".")[0])
    return names


def import_problems(source):
    tree = ast.parse(source)
    got = _imported(tree)
    problems = ["unexpected import %s" % n
                for n in sorted(got - HELPER_IMPORTS)]
    problems += ["missing import %s" % n for n in sorted(HELPER_IMPORTS - got)]
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in ("__import__", "eval", "exec", "compile")):
            problems.append("line %d: %s()" % (node.lineno, node.func.id))
    return problems


def _module_call(node, module):
    func = node.func
    if (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)
            and func.value.id == module):
        return func.attr
    return None


def subprocess_problems(source):
    problems = []
    runs = 0
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        attr = _module_call(node, "os")
        if attr in ("system", "popen") or (
                attr and attr.startswith(("exec", "spawn", "posix_spawn"))):
            problems.append("line %d: os.%s" % (node.lineno, attr))
        attr = _module_call(node, "subprocess")
        if attr is None:
            continue
        if attr != "run":
            problems.append("line %d: subprocess.%s" % (node.lineno, attr))
            continue
        runs += 1
        kws = [kw.arg for kw in node.keywords]
        if "shell" in kws:
            problems.append("line %d: shell= keyword" % node.lineno)
        if None in kws:
            problems.append("line %d: **kwargs" % node.lineno)
        if "timeout" not in kws:
            problems.append("line %d: no timeout" % node.lineno)
        argv = node.args[0] if node.args else None
        if not (isinstance(argv, ast.List) and argv.elts
                and isinstance(argv.elts[0], ast.Constant)
                and argv.elts[0].value == "git"):
            problems.append("line %d: argv is not a [\"git\", ...] list"
                            % node.lineno)
    if runs == 0:
        problems.append("no subprocess.run call (lock is vacuous)")
    return problems


_WRITE_OS = {"replace", "rename", "renames", "remove", "unlink", "makedirs",
             "mkdir", "rmdir", "removedirs", "chmod", "write", "truncate",
             "symlink", "link", "fdopen"}


def _mode_of(node, default="r"):
    mode = node.args[1] if len(node.args) > 1 else None
    for kw in node.keywords:
        if kw.arg == "mode":
            mode = kw.value
    if mode is None:
        return default
    if isinstance(mode, ast.Constant) and isinstance(mode.value, str):
        return mode.value
    return "?"


def _is_write_mode(mode):
    return mode == "?" or any(c in mode for c in "wax+")


def _write_call(node):
    """A description when `node` can write a file, else None."""
    attr = _module_call(node, "os")
    if attr == "fdopen":
        return "os.fdopen" if _is_write_mode(_mode_of(node)) else None
    if attr in _WRITE_OS:
        return "os." + attr
    attr = _module_call(node, "tempfile")
    if attr is not None:
        return "tempfile." + attr
    if isinstance(node.func, ast.Name) and node.func.id == "open":
        return "open" if _is_write_mode(_mode_of(node)) else None
    func = node.func
    if (isinstance(func, ast.Attribute) and func.attr in ("write", "dump")
            and not (isinstance(func.value, ast.Attribute)
                     and func.value.attr in ("stdout", "stderr")
                     and getattr(func.value.value, "id", None) == "sys")):
        return "." + func.attr
    return None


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
                    problems.append("line %d: %s outside write_record (in %s)"
                                    % (child.lineno, what, inner))
                if what == "os.replace" and inner == "write_record":
                    replaces.append(child.lineno)
            visit(child, inner)

    visit(ast.parse(source), "<module>")
    if not replaces:
        problems.append("no os.replace in write_record (lock is vacuous)")
    return problems


def _helper_source():
    with open(SCOPE_TRUST_PY, encoding="utf-8") as fh:
        return fh.read()


LOCK_TRIP_SHELL = ('\n\ndef _lock_trip_shell():\n'
                   '    return subprocess.run("git status", shell=True, '
                   'timeout=GIT_TIMEOUT)\n')
LOCK_TRIP_STRING_ARGV = ('\n\ndef _lock_trip_string_argv():\n'
                         '    return subprocess.run("git status")\n')
LOCK_TRIP_IMPORT = "\nimport shutil\n"
LOCK_TRIP_WRITE = ('\n\ndef _lock_trip_write(path):\n'
                   '    with open(path + ".x", "w") as fh:\n'
                   '        fh.write("x")\n'
                   '    os.replace(path + ".x", path)\n')


class _Api:
    def api(self, name):
        fn = getattr(scope_trust, name, None)
        self.assertTrue(callable(fn), "%s is not implemented" % name)
        return fn


class TrustCore(unittest.TestCase, _Api):
    """check / record / confirm --choice saved, row by row."""

    # record_path

    def test_record_path_main_worktree(self):
        fx = ScopeRepo(self, "head")
        with in_process_env(fx.repo):
            got = self.api("record_path")(fx.repo, fx.state_path)
        self.assertEqual(got, expected_record_path(
            os.path.join(fx.repo, ".git"), fx.state_path))

    def test_record_path_not_a_repo_is_none(self):
        tmp = _temp_dir(self, "scope-norepo-")
        plain = os.path.join(tmp, "plain")
        os.makedirs(plain)
        with in_process_env(plain):
            self.assertIsNone(self.api("record_path")(plain, "s.json"))

    def test_record_path_git_fails_or_times_out_is_none(self):
        fx = ScopeRepo(self, "head")
        fn = self.api("record_path")
        for exc in (subprocess.TimeoutExpired("git", 1), OSError("no git")):
            with self.subTest(exc=type(exc).__name__), \
                    mock.patch.object(scope_trust.subprocess, "run",
                                      side_effect=exc):
                self.assertIsNone(fn(fx.repo, fx.state_path))

    # check

    def test_check_trusted_when_record_equals_saved(self):
        fx = ScopeRepo(self, "head")
        plant_record(fx.repo, fx.state_path,
                     json.dumps({"v": 1, "head_sha": fx.saved}))
        self.assertEqual(cli_check(fx.repo, fx.state_path),
                         (0, TRUSTED % fx.saved, ""))

    def test_check_mismatch_when_record_holds_another_commit(self):
        fx = ScopeRepo(self, "head")
        plant_record(fx.repo, fx.state_path,
                     json.dumps({"v": 1, "head_sha": fx.base}))
        self.assertEqual(cli_check(fx.repo, fx.state_path),
                         (3, UNCONFIRMED % (fx.saved, "mismatch"), ""))

    def test_check_not_a_repo_is_no_record(self):
        tmp = _temp_dir(self, "scope-norepo-")
        path = tdr._write_state(tmp, ABSENT_SHA)
        self.assertEqual(cli_check(tmp, path),
                         (3, UNCONFIRMED % (ABSENT_SHA, "no-record"), ""))

    def test_check_refusal_makes_no_git_call(self):
        fx = ScopeRepo(self, "head")
        tmp = _temp_dir(self, "scope-nogit-")
        bindir = os.path.join(tmp, "bin")
        os.makedirs(bindir)
        fake = os.path.join(bindir, "git")
        with open(fake, "w", encoding="utf-8") as fh:
            fh.write('#!/bin/sh\n: > "$SCOPE_GIT_MARK"\nexit 1\n')
        os.chmod(fake, 0o755)
        marker = os.path.join(tmp, "git-called")
        extra = {"PATH": bindir, "SCOPE_GIT_MARK": marker}
        rows = [("non-sha", tdr._write_state(tmp, "HEAD"),
                 carry_state.REASON_HEAD_SHA),
                ("missing", os.path.join(tmp, "absent.json"),
                 carry_state.REASON_HEAD_SHA)]
        for name, data, reason in (("invalid", b"not json",
                                    carry_state.REASON_STATE_JSON),
                                   ("malformed", b"{}",
                                    carry_state.REASON_PASSES)):
            path = os.path.join(tmp, name + ".json")
            with open(path, "wb") as fh:
                fh.write(data)
            rows.append((name, path, reason))
        for name, path, reason in rows:
            with self.subTest(row=name):
                self.assertEqual(cli_check(fx.repo, path, env_extra=extra),
                                 (2, "", reason))
                self.assertFalse(os.path.exists(marker))
        # Control: the fake git is really on PATH for a valid state.
        got = cli_check(fx.repo, fx.state_path, env_extra=extra)
        self.assertEqual(got, (3, UNCONFIRMED % (fx.saved, "no-record"), ""))
        self.assertTrue(os.path.exists(marker))

    # record

    def test_record_writes_the_private_copy(self):
        fx = ScopeRepo(self, "head")
        self.assertEqual(cli_record(fx.repo, fx.state_path),
                         (0, RECORD_WRITTEN, ""))
        path = expected_record_path(os.path.join(fx.repo, ".git"),
                                    fx.state_path)
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), {"v": 1, "head_sha": fx.saved})

    def test_record_gsd_pass_writes_the_private_copy(self):
        fx = ScopeRepo(self, "head")
        self.assertEqual(cli_record(fx.repo, fx.state_path, mode="gsd"),
                         (0, RECORD_WRITTEN, ""))
        self.assertEqual(cli_check(fx.repo, fx.state_path),
                         (0, TRUSTED % fx.saved, ""))

    def test_record_refuses_pr_range_and_all_passes(self):
        self.assertEqual(scenario_record_route(self), [])

    def test_record_refuses_missing_or_unknown_mode(self):
        fx = ScopeRepo(self, "head")
        for mode in ("", "DEFAULT", "default ", "review"):
            with self.subTest(mode=mode):
                self.assertEqual(
                    cli_record(fx.repo, fx.state_path, mode=mode),
                    (0, RECORD_NOT_WRITTEN, NOTE_ROUTE))
        got = _triple(run_cli(["record", "--root", fx.repo, "--state",
                               fx.state_path, "--expect", fx.saved],
                              fx.repo))
        self.assertEqual(got, (0, RECORD_NOT_WRITTEN, NOTE_ROUTE))
        self.assertTrue(_no_store(fx))

    def test_record_refuses_expect_other_than_saved(self):
        self.assertEqual(scenario_record_expect(self), [])

    def test_record_refuses_bad_or_missing_expect(self):
        fx = ScopeRepo(self, "head")
        for expect in ("", "HEAD", fx.saved.upper(), fx.saved[:7],
                       fx.saved + "\n"):
            with self.subTest(expect=expect):
                self.assertEqual(
                    cli_record(fx.repo, fx.state_path, expect=expect),
                    (0, RECORD_NOT_WRITTEN, NOTE_EXPECT))
        got = _triple(run_cli(["record", "--root", fx.repo, "--state",
                               fx.state_path, "--mode", "default"],
                              fx.repo))
        self.assertEqual(got, (0, RECORD_NOT_WRITTEN, NOTE_EXPECT))
        self.assertTrue(_no_store(fx))

    def test_record_refuses_when_head_moved_on(self):
        self.assertEqual(scenario_record_stale(self), [])

    def test_record_refuses_when_this_pass_did_not_write_the_state(self):
        # The pass reviewed HEAD, but its state write did not land: the
        # state still holds an older commit, which is never vouched for.
        fx = ScopeRepo(self, "committed-state")
        self.assertNotEqual(fx.saved, fx.head)
        self.assertEqual(cli_record(fx.repo, fx.state_path, expect=fx.head),
                         (0, RECORD_NOT_WRITTEN, NOTE_EXPECT))
        self.assertTrue(_no_store(fx))
        self.assertEqual(cli_check(fx.repo, fx.state_path),
                         (3, UNCONFIRMED % (fx.saved, "no-record"), ""))

    def test_record_invalid_state_is_not_written_and_exits_0(self):
        fx = ScopeRepo(self, "head")
        tmp = _temp_dir(self, "scope-bad-")
        for name, data in (("invalid", b"not json"), ("malformed", b"{}"),
                           ("non-sha", _state_text("HEAD").encode())):
            with self.subTest(row=name):
                path = os.path.join(tmp, name + ".json")
                with open(path, "wb") as fh:
                    fh.write(data)
                self.assertEqual(cli_record(fx.repo, path),
                                 (0, RECORD_NOT_WRITTEN, NOTE_NOT_WRITTEN))
        self.assertFalse(os.path.exists(
            os.path.join(fx.repo, ".git", STORE_REL)))

    def test_record_store_not_writable_is_not_written_and_exits_0(self):
        fx = ScopeRepo(self, "head")
        os.makedirs(os.path.join(fx.repo, ".git", "vibe-check"))
        with open(os.path.join(fx.repo, ".git", STORE_REL), "w") as fh:
            fh.write("a file where the store directory should be")
        self.assertEqual(cli_record(fx.repo, fx.state_path),
                         (0, RECORD_NOT_WRITTEN, NOTE_NOT_WRITTEN))

    def test_record_outside_a_repo_is_not_written(self):
        tmp = _temp_dir(self, "scope-norepo-")
        path = tdr._write_state(tmp, ABSENT_SHA)
        self.assertEqual(cli_record(tmp, path),
                         (0, RECORD_NOT_WRITTEN, NOTE_NOT_WRITTEN))

    # confirm --choice saved

    def test_confirm_saved_writes_and_prints_confirmed(self):
        fx = ScopeRepo(self, "head")
        self.assertEqual(cli_confirm(fx.repo, fx.state_path, fx.saved),
                         (0, CONFIRMED % fx.saved, ""))
        path = expected_record_path(os.path.join(fx.repo, ".git"),
                                    fx.state_path)
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), {"v": 1, "head_sha": fx.saved})

    def test_confirm_saved_write_failure_still_confirms_with_note(self):
        fx = ScopeRepo(self, "head")
        os.makedirs(os.path.join(fx.repo, ".git", "vibe-check"))
        with open(os.path.join(fx.repo, ".git", STORE_REL), "w") as fh:
            fh.write("not a directory")
        self.assertEqual(cli_confirm(fx.repo, fx.state_path, fx.saved),
                         (0, CONFIRMED % fx.saved, NOTE_NOT_WRITTEN))

    def test_confirm_saved_refuses_changed_or_unavailable(self):
        fx = ScopeRepo(self, "committed-state")
        tmp = _temp_dir(self, "scope-conf-")
        absent_state = tdr._write_state(tmp, ABSENT_SHA)
        bad_state = os.path.join(tmp, "bad.json")
        with open(bad_state, "wb") as fh:
            fh.write(b"not json")
        rows = (("state changed since the prompt", fx.state_path, fx.head),
                ("saved not hex", fx.state_path, "HEAD"),
                ("saved uppercase", fx.state_path, fx.saved.upper()),
                ("commit absent", absent_state, ABSENT_SHA),
                ("state invalid", bad_state, fx.saved))
        for name, state, saved in rows:
            with self.subTest(row=name):
                self.assertEqual(cli_confirm(fx.repo, state, saved),
                                 (2, "", scope_trust.REASON_CHANGED))
        self.assertFalse(os.path.exists(
            os.path.join(fx.repo, ".git", STORE_REL)))

    def test_confirm_bad_arguments_refuse(self):
        fx = ScopeRepo(self, "head")
        rows = (("unknown choice", "both", "default"),
                ("mode range", "saved", "range"),
                ("mode pr", "saved", "pr"))
        for name, choice, mode in rows:
            with self.subTest(row=name):
                self.assertEqual(
                    cli_confirm(fx.repo, fx.state_path, fx.saved,
                                choice=choice, mode=mode),
                    (2, "", scope_trust.REASON_ARGS))
        got = _triple(run_cli(["confirm", "--root", fx.repo, "--state",
                               fx.state_path, "--choice", "saved",
                               "--mode", "default"], fx.repo))
        self.assertEqual(got, (2, "", scope_trust.REASON_ARGS))
        self.assertFalse(os.path.exists(
            os.path.join(fx.repo, ".git", STORE_REL)))


class LegitResume(unittest.TestCase):
    """A same-machine resume is silent; confirming once is enough; a record
    belongs to one state key."""

    def test_legit_resume_is_trusted(self):
        self.assertEqual(scenario_legit_resume(self), [])

    def test_confirm_once_then_trusted(self):
        self.assertEqual(scenario_confirm_once(self), [])

    def test_two_key_isolation(self):
        self.assertEqual(scenario_two_keys(self), [])


class NoRecord(unittest.TestCase):
    """Everything that is not a matching private copy is unconfirmed, and
    nothing trusts because the store is absent (D-02, D-08)."""

    def _no_record(self, fx):
        self.assertEqual(cli_check(fx.repo, fx.state_path),
                         (3, UNCONFIRMED % (fx.saved, "no-record"), ""))

    def test_no_record_wording_absent_store(self):
        fx = ScopeRepo(self, "head")
        self.assertFalse(os.path.exists(os.path.join(fx.repo, ".git",
                                                     "vibe-check")))
        self._no_record(fx)

    def test_no_record_wording_empty_store_directory(self):
        fx = ScopeRepo(self, "head")
        os.makedirs(os.path.join(fx.repo, ".git", STORE_REL))
        self._no_record(fx)

    def test_no_record_wording_unusable_record_files(self):
        fx = ScopeRepo(self, "head")
        rows = (("corrupt", b"{not json"),
                ("not UTF-8", b"\xff\xfe"),
                ("empty", b""),
                ("a list", json.dumps([1, fx.saved])),
                ("no version", json.dumps({"head_sha": fx.saved})),
                ("version true", json.dumps({"v": True,
                                             "head_sha": fx.saved})),
                ("version string", json.dumps({"v": "1",
                                               "head_sha": fx.saved})),
                ("head_sha not hex", json.dumps({"v": 1,
                                                 "head_sha": "HEAD"})),
                ("head_sha uppercase", json.dumps(
                    {"v": 1, "head_sha": fx.saved.upper()})))
        for name, data in rows:
            with self.subTest(row=name):
                plant_record(fx.repo, fx.state_path, data)
                self._no_record(fx)

    def test_no_record_wording_version_2_with_the_saved_sha(self):
        # The sha matches; only the version check makes this no-record.
        fx = ScopeRepo(self, "head")
        plant_record(fx.repo, fx.state_path,
                     json.dumps({"v": 2, "head_sha": fx.saved}))
        got = cli_check(fx.repo, fx.state_path)
        self.assertNotEqual(got[1], UNCONFIRMED % (fx.saved, "mismatch"))
        self._no_record(fx)

    def test_no_record_wording_no_trust_once_on_upgrade(self):
        # A review begun before the private copy existed asks every time
        # until confirmed: check never writes.
        fx = ScopeRepo(self, "head")
        self._no_record(fx)
        self._no_record(fx)
        self.assertFalse(os.path.exists(os.path.join(fx.repo, ".git",
                                                     "vibe-check")))

    def test_no_record_wording_fresh_clone(self):
        origin = ScopeRepo(self, "committed-state")
        # The origin's owner confirmed the saved commit: the private copy
        # exists there, and the clone still never carries it.
        self.assertEqual(cli_confirm(origin.repo, origin.state_path,
                                     origin.saved),
                         (0, CONFIRMED % origin.saved, ""))
        self.assertEqual(cli_check(origin.repo, origin.state_path),
                         (0, TRUSTED % origin.saved, ""))
        clone = os.path.join(origin.tmp, "clone")
        git(origin.tmp, "clone", "-q", origin.repo, clone)
        clone = os.path.realpath(clone)
        state = os.path.join(clone, STATE_REL)
        self.assertTrue(os.path.isfile(state))
        self.assertEqual(cli_check(clone, state),
                         (3, UNCONFIRMED % (origin.saved, "no-record"), ""))
        os.makedirs(os.path.join(clone, ".git", STORE_REL), exist_ok=True)
        self.assertEqual(cli_check(clone, state),
                         (3, UNCONFIRMED % (origin.saved, "no-record"), ""))


class Worktrees(unittest.TestCase, _Api):
    """The private copy is per worktree, under each one's own git dir."""

    def test_worktree_records_are_separate(self):
        fx = ScopeRepo(self, "head")
        w2 = os.path.join(fx.tmp, "w2")
        git(fx.repo, "worktree", "add", "-q", "-b", "w2", w2)
        w2 = os.path.realpath(w2)
        fn = self.api("record_path")
        with in_process_env(fx.repo):
            main_path = fn(fx.repo, fx.state_path)
            linked_path = fn(w2, fx.state_path)
        self.assertIsNotNone(main_path)
        self.assertIsNotNone(linked_path)
        self.assertNotEqual(os.path.realpath(main_path),
                            os.path.realpath(linked_path))
        self.assertEqual(os.path.realpath(main_path), expected_record_path(
            os.path.join(fx.repo, ".git"), fx.state_path))
        self.assertEqual(os.path.realpath(linked_path), expected_record_path(
            os.path.join(fx.repo, ".git", "worktrees", "w2"), fx.state_path))
        self.assertIn(os.sep + "worktrees" + os.sep, linked_path)
        # A record written in the main worktree is not seen in the linked one.
        self.assertEqual(cli_record(fx.repo, fx.state_path),
                         (0, RECORD_WRITTEN, ""))
        self.assertEqual(cli_check(fx.repo, fx.state_path),
                         (0, TRUSTED % fx.saved, ""))
        self.assertEqual(cli_check(w2, fx.state_path),
                         (3, UNCONFIRMED % (fx.saved, "no-record"), ""))
        self.assertTrue(os.path.isfile(main_path))
        self.assertFalse(os.path.exists(linked_path))
        self.assertEqual(cli_record(w2, fx.state_path),
                         (0, RECORD_WRITTEN, ""))
        self.assertTrue(os.path.isfile(linked_path))
        self.assertEqual(cli_check(w2, fx.state_path),
                         (0, TRUSTED % fx.saved, ""))


class NonUtf8(unittest.TestCase):
    """The repo folder's own name is not valid UTF-8 (Linux accepts
    `repo\\xff`; macOS refuses to create it, so the test can only run where
    the filesystem allows the name)."""

    FOLDER = os.fsdecode(b"repo\xff")

    def setUp(self):
        probe = tempfile.TemporaryDirectory()
        self.addCleanup(probe.cleanup)
        try:
            os.makedirs(os.path.join(probe.name, self.FOLDER))
        except OSError as exc:
            self.skipTest("this filesystem refuses a non-UTF-8 folder "
                          "name (%s)" % type(exc).__name__)

    def test_non_utf8_folder_record_then_trusted(self):
        tmp = _temp_dir(self, "scope-nonutf8-")
        parent = os.path.join(tmp, self.FOLDER)
        os.makedirs(parent)
        repo = gitfixture.make_repo(parent)
        self.assertIn(b"\xff", os.fsencode(repo))
        write(repo, "f.txt", "one\n")
        git(repo, "add", "f.txt")
        git(repo, "commit", "-q", "-m", "one")
        head = git(repo, "rev-parse", "HEAD").stdout.strip()
        write(repo, STATE_REL, _state_text(head))
        state = os.path.join(repo, STATE_REL)
        self.assertEqual(cli_check(repo, state),
                         (3, UNCONFIRMED % (head, "no-record"), ""))
        self.assertEqual(cli_record(repo, state), (0, RECORD_WRITTEN, ""))
        self.assertTrue(os.path.isfile(expected_record_path(
            os.path.join(repo, ".git"), state)))
        self.assertEqual(cli_check(repo, state), (0, TRUSTED % head, ""))


def _git_dir_snapshot(repo):
    gd = os.path.join(repo, ".git")
    paths = set()
    for d, _dirs, files in os.walk(gd):
        for f in files:
            paths.add(os.path.relpath(os.path.join(d, f), gd))
    with open(os.path.join(gd, "HEAD"), "rb") as fh:
        head = fh.read()
    with open(os.path.join(gd, "config"), "rb") as fh:
        config = fh.read()
    refs = git(repo, "for-each-ref").stdout
    status = subprocess.run(
        ["git", "status", "--porcelain=v1", "-z"], cwd=repo,
        env=clean_env(), stdin=subprocess.DEVNULL, capture_output=True,
        timeout=CALL_TIMEOUT).stdout
    return paths, {"HEAD": head, "config": config, "refs": refs,
                   "status": status}


class WritesOnlyTheStore(unittest.TestCase):
    """record and confirm write nothing but the private copy."""

    def test_contract_writes_only_the_store(self):
        fx = ScopeRepo(self, "head")
        before_paths, before = _git_dir_snapshot(fx.repo)
        self.assertEqual(cli_record(fx.repo, fx.state_path),
                         (0, RECORD_WRITTEN, ""))
        self.assertEqual(cli_confirm(fx.repo, fx.state_path, fx.saved),
                         (0, CONFIRMED % fx.saved, ""))
        self.assertEqual(cli_check(fx.repo, fx.state_path),
                         (0, TRUSTED % fx.saved, ""))
        after_paths, after = _git_dir_snapshot(fx.repo)
        self.assertEqual(after, before)
        self.assertEqual(before_paths - after_paths, set())
        added = after_paths - before_paths
        self.assertEqual(added, {os.path.relpath(expected_record_path(
            os.path.join(fx.repo, ".git"), fx.state_path),
            os.path.join(fx.repo, ".git"))})
        store = os.path.join(fx.repo, ".git", STORE_REL)
        self.assertEqual([n for n in os.listdir(store)
                          if n.startswith(".tmp-")], [])
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(os.stat(store).st_mode), 0o700)

    def test_contract_failed_write_leaves_no_temp_file(self):
        fx = ScopeRepo(self, "head")
        store = os.path.join(fx.repo, ".git", STORE_REL)
        record = expected_record_path(os.path.join(fx.repo, ".git"),
                                      fx.state_path)
        os.makedirs(record)  # the final name is a directory: replace fails
        self.assertEqual(cli_record(fx.repo, fx.state_path),
                         (0, RECORD_NOT_WRITTEN, NOTE_NOT_WRITTEN))
        self.assertEqual([n for n in os.listdir(store)
                          if n.startswith(".tmp-")], [])


class HelperLocks(unittest.TestCase):
    """AST locks on the helper source, and proof that each can trip."""

    def test_imports_set_is_exact(self):
        self.assertEqual(import_problems(_helper_source()), [])

    def test_imports_subprocess_shape(self):
        self.assertEqual(subprocess_problems(_helper_source()), [])

    def test_imports_single_write_site(self):
        self.assertEqual(write_site_problems(_helper_source()), [])

    def _trips(self, lock, snippet):
        source = _helper_source()
        new = set(lock(source + snippet)) - set(lock(source))
        self.assertTrue(new, "%s did not trip on %r" % (lock.__name__,
                                                        snippet))

    def test_imports_lock_trips_on_shell_true(self):
        self._trips(subprocess_problems, LOCK_TRIP_SHELL)

    def test_imports_lock_trips_on_string_argv(self):
        self._trips(subprocess_problems, LOCK_TRIP_STRING_ARGV)

    def test_imports_lock_trips_on_extra_import(self):
        self._trips(import_problems, LOCK_TRIP_IMPORT)

    def test_imports_lock_trips_on_write_outside_write_record(self):
        self._trips(write_site_problems, LOCK_TRIP_WRITE)


class Mutants(unittest.TestCase):
    """Each guard is proven by a helper mutant that breaks a named scenario."""

    def _breaks(self, scenario, old, new):
        helper = mutated_helper(self, old, new)
        self.assertNotEqual(scenario(self, helper=helper), [],
                            "mutant %r -> %r did not break %s"
                            % (old, new, scenario.__name__))

    def test_mutant_1_record_writes_nothing_breaks_legit_resume(self):
        self._breaks(scenario_legit_resume, MUTANT_RECORD_OLD,
                     MUTANT_RECORD_NEW)

    def test_mutant_2_compare_always_true_binds_candidate(self):
        self._breaks(scenario_candidate, MUTANT_COMPARE_OLD,
                     MUTANT_COMPARE_TRUE)

    def test_mutant_3_ancestor_compare_binds_candidate(self):
        self._breaks(scenario_candidate, MUTANT_COMPARE_OLD,
                     MUTANT_COMPARE_ANCESTOR)

    def test_mutant_4_raw_head_sha_breaks_cr01_control(self):
        self._breaks(scenario_cr01, MUTANT_CR01_OLD, MUTANT_CR01_NEW)

    def test_mutant_5_key_ignores_state_path_breaks_two_keys(self):
        self._breaks(scenario_two_keys, MUTANT_KEY_OLD, MUTANT_KEY_NEW)

    def test_mutant_6_confirm_does_not_write_asks_twice(self):
        self._breaks(scenario_confirm_once, MUTANT_CONFIRM_OLD,
                     MUTANT_CONFIRM_NEW)

    def test_mutant_r1_record_any_route_breaks_route_refusal(self):
        self._breaks(scenario_record_route, MUTANT_ROUTE_OLD,
                     MUTANT_GUARD_OFF)

    def test_mutant_r2_record_ignores_expect_breaks_expect_refusal(self):
        self._breaks(scenario_record_expect, MUTANT_EXPECT_OLD,
                     MUTANT_GUARD_OFF)

    def test_mutant_r3_record_ignores_head_breaks_stale_refusal(self):
        self._breaks(scenario_record_stale, MUTANT_HEAD_OLD,
                     MUTANT_GUARD_OFF)

    def test_mutant_r_refusal_reason_collapse(self):
        old_root, _fence, _collect = materialize_v215_review(self)
        self.assertEqual(refusal_reason_problems(self, old_root), [])
        helper = mutated_helper(self, REASON_COLLAPSE_OLD, REASON_COLLAPSE_NEW)
        self.assertNotEqual(
            refusal_reason_problems(self, old_root, helper=helper), [])

# ---------------------------------------------------------------------------
# Wider start, skip counts and the effective-range line: `wider`,
# `confirm --choice wider` and `range-line`.
# ---------------------------------------------------------------------------

WIDER_KEYS = ("WIDER_START", "WIDER_LABEL", "WIDER_FILES", "SAVED_PRESENT",
              "SAVED_ON_BRANCH", "SKIP_COMMITS", "SKIP_FILES")
WIDER_CHOICE_OUT = "LAST_REVIEWED_SHA=%s\nSCOPE_BASIS=%s\nWIDER_LABEL=%s\n"
BRANCH_POINT_TEXT = "the branch point with the main branch"
PHASE_START_TEXT = "the phase's first commit"

# Mutant anchors (7 to 10): each source line occurs exactly once in
# scope_trust.py.
MUTANT_WIDER_BOUND_OLD = "WIDER_CHOICE % (start, basis, label)"
MUTANT_WIDER_BOUND_NEW = "WIDER_CHOICE % (saved, basis, label)"
MUTANT_NO_MAIN_OLD = "    if ref is None:\n"
MUTANT_NO_MAIN_NEW = ('    if ref is None:\n'
                      '        return head, "branch-point"\n'
                      '    if ref is None:\n')
MUTANT_GSD_EMPTY_OLD = '    if mode == "gsd" and phase_start:\n'
MUTANT_GSD_EMPTY_NEW = ('    if mode == "gsd" and not phase_start:\n'
                        '        return head, "branch-point"\n'
                        '    if mode == "gsd" and phase_start:\n')
MUTANT_WIDENED_OLD = 'basis = "widened" if reaches_back else "chosen"'
MUTANT_WIDENED_NEW = 'basis = "widened"'


def wider_out(start="", label="none", files="", present="0", on_branch="0",
              commits="", skip_files=""):
    """The seven `wider` lines, in order."""
    values = (start, label, files, present, on_branch, commits, skip_files)
    return "".join("%s=%s\n" % kv for kv in zip(WIDER_KEYS, values))


def cli_wider(root, saved, mode="default", phase_start=None,
              helper=SCOPE_TRUST_PY):
    args = ["wider", "--root", root, "--mode", mode, "--saved", saved]
    if phase_start is not None:
        args += ["--phase-start", phase_start]
    return _triple(run_cli(args, root, helper))


def wider_fields(stdout):
    return dict(ln.split("=", 1) for ln in stdout.splitlines())


def cli_confirm_wider(root, state, saved, mode="default", phase_start="",
                      helper=SCOPE_TRUST_PY):
    return _triple(run_cli(["confirm", "--root", root, "--state", state,
                            "--choice", "wider", "--saved", saved,
                            "--mode", mode, "--phase-start", phase_start],
                           root, helper))


def cli_range_line(root, *args, helper=SCOPE_TRUST_PY):
    return _triple(run_cli(["range-line", "--root", root, *args], root,
                           helper))


def _rev(repo, rev):
    return git(repo, "rev-parse", rev).stdout.strip()


def _commit_file(repo, rel, text, msg):
    write(repo, rel, text)
    git(repo, "add", "--", rel)
    git(repo, "commit", "-q", "-m", msg)
    return _rev(repo, "HEAD")


class WiderRepo:
    """One small repo per wider-start row. `expected` is the wider start the
    default-mode rule must find ("" when there is none); `head` is HEAD's
    commit ("" when unborn)."""

    KINDS = ("feat", "origin-head", "master", "on-main", "no-main", "unborn")

    def __init__(self, case, kind):
        tmp = _temp_dir(case, "scope-wider-")
        repo = self.repo = gitfixture.make_repo(tmp)
        self.expected = ""
        self.head = ""
        if kind == "unborn":
            return
        base = _commit_file(repo, "f.txt", "one\n", "B0")
        if kind == "feat":
            git(repo, "checkout", "-q", "-b", "feat/x")
            self.expected = base
        elif kind == "origin-head":
            git(repo, "update-ref", "refs/remotes/origin/trunk", base)
            git(repo, "symbolic-ref", "refs/remotes/origin/HEAD",
                "refs/remotes/origin/trunk")
            git(repo, "checkout", "-q", "-b", "feat/x")
            git(repo, "branch", "-q", "-D", "main")
            self.expected = base
        elif kind == "master":
            git(repo, "branch", "-q", "-m", "main", "master")
            git(repo, "checkout", "-q", "-b", "feat/x")
            self.expected = base
        elif kind == "on-main":
            pass
        elif kind == "no-main":
            git(repo, "branch", "-q", "-m", "main", "trunk")
            git(repo, "checkout", "-q", "-b", "feat/x")
        else:
            raise AssertionError("unknown kind %r" % kind)
        self.head = _commit_file(repo, "f.txt", "one\ntwo\n", "C")
        refs = git(repo, "for-each-ref", "--format=%(refname)").stdout
        if kind == "origin-head":
            case.assertNotIn("refs/heads/main\n", refs)
        if kind == "no-main":
            for ref in scope_trust.MAIN_REFS:
                case.assertNotIn(ref + "\n", refs)


def scenario_no_main_ref(case, helper=SCOPE_TRUST_PY):
    """No main-like ref: no wider start in either mode, never HEAD."""
    wr = WiderRepo(case, "no-main")
    problems = []
    for mode in ("default", "gsd"):
        got = cli_wider(wr.repo, wr.head, mode, "", helper)
        want = (0, wider_out(present="1"), "")
        if got != want:
            problems.append("%s: %r != %r" % (mode, got, want))
    return problems


def scenario_gsd_empty_phase_start(case, helper=SCOPE_TRUST_PY):
    """D-13: GSD with an empty phase start uses the branch point with the
    main branch, and the pass >= 2 range source started there shows the
    committed change on line 3."""
    fx = ScopeRepo(case, "head")
    problems = []
    got = cli_wider(fx.repo, fx.saved, "gsd", "", helper)
    want = (0, wider_out(fx.base, "branch-point", "1", "1", "1", "1", "1"),
            "")
    if got != want:
        problems.append("wider: %r != %r" % (got, want))
    start = wider_fields(got[1]).get("WIDER_START", "") if got[0] == 0 else ""
    if start == fx.head:
        problems.append("WIDER_START is HEAD")
    if start:
        with open(os.path.join(tdr.PLUGIN_ROOT, "phases", "review",
                               "30-collect-score.md"),
                  encoding="utf-8") as fh:
            collect = fh.read()
        ranges = old_ranges(case, tdr.PLUGIN_ROOT, collect, fx.repo, start)
        if [3, 3] not in ranges.get("f.txt", []):
            problems.append("range source from %s misses line 3: %r"
                            % (start, ranges))
    else:
        problems.append("no wider start printed")
    return problems


def scenario_confirm_wider_bound(case, helper=SCOPE_TRUST_PY):
    """confirm --choice wider binds the start `wider` printed for the same
    arguments (computed by the unmutated helper), never --saved."""
    fx = ScopeRepo(case, "head")
    problems = []
    for mode, phase_start, label in (("default", "", "branch-point"),
                                     ("gsd", "", "branch-point"),
                                     ("gsd", fx.base, "phase-start")):
        fact = cli_wider(fx.repo, fx.saved, mode, phase_start)
        start = wider_fields(fact[1]).get("WIDER_START")
        got = cli_confirm_wider(fx.repo, fx.state_path, fx.saved, mode,
                                phase_start, helper)
        want = (0, WIDER_CHOICE_OUT % (start, "widened", label), "")
        if got != want:
            problems.append("%s/%r: %r != %r" % (mode, phase_start, got,
                                                  want))
        if start != fx.base:
            problems.append("%s/%r: wider printed %r" % (mode, phase_start,
                                                         start))
    if os.path.exists(os.path.join(fx.repo, ".git", STORE_REL)):
        problems.append("confirm --choice wider wrote a private copy")
    return problems


def _plumbing_commit(repo, parent, name, text, msg):
    """A commit with `parent` holding one file, made with plumbing so HEAD,
    the index and the working tree are untouched -> its id."""
    env = gitfixture.helper_env()
    blob = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"], cwd=repo, env=env,
        input=text, text=True, capture_output=True, timeout=CALL_TIMEOUT,
        check=True).stdout.strip()
    tree = subprocess.run(
        ["git", "mktree"], cwd=repo, env=env,
        input="100644 blob %s\t%s\n" % (blob, name), text=True,
        capture_output=True, timeout=CALL_TIMEOUT, check=True).stdout.strip()
    return git(repo, "commit-tree", tree, "-p", parent, "-m",
               msg).stdout.strip()


def _side_commit(repo, from_rev):
    """A commit on branch `side` cut from `from_rev`."""
    sha = _plumbing_commit(repo, from_rev, "side.txt", "side\n", "side")
    git(repo, "update-ref", "refs/heads/side", sha)
    return sha


def _main_after_branch_point(fx):
    """A commit on main after B0 (HEAD stays on feat/x)."""
    sha = _plumbing_commit(fx.repo, fx.base, "m.txt", "main only\n",
                           "main after B0")
    git(fx.repo, "update-ref", "refs/heads/main", sha)
    return sha


def scenario_confirm_wider_chosen(case, helper=SCOPE_TRUST_PY):
    """D-13: the offered start is bound as `chosen`, never `widened`, when
    it does not reach further back than the saved commit: saved absent
    locally, on a side branch, or equal to the wider start."""
    problems = []
    fx = ScopeRepo(case, "head")
    side = _side_commit(fx.repo, fx.base)
    tmp = _temp_dir(case, "scope-chosen-")
    rows = (("saved absent locally", ABSENT_SHA),
            ("saved on a side branch", side),
            ("saved equals the wider start", fx.base))
    for name, saved in rows:
        state = os.path.join(tmp, name.replace(" ", "-") + ".json")
        with open(state, "w", encoding="utf-8") as fh:
            fh.write(_state_text(saved))
        got = cli_confirm_wider(fx.repo, state, saved, "default", "", helper)
        want = (0, WIDER_CHOICE_OUT % (fx.base, "chosen", "branch-point"), "")
        if got != want:
            problems.append("%s: %r != %r" % (name, got, want))
    if os.path.exists(os.path.join(fx.repo, ".git", STORE_REL)):
        problems.append("confirm --choice wider wrote a private copy")
    return problems


class WiderStart(unittest.TestCase):
    """The wider start per mode (D-05, D-13), through the `wider` CLI."""

    def _fact(self, wr, mode="default", phase_start=None):
        code, out, err = cli_wider(wr.repo, wr.head or ABSENT_SHA, mode,
                                   phase_start)
        self.assertEqual((code, err), (0, ""), out)
        fields = wider_fields(out)
        self.assertEqual(tuple(fields), WIDER_KEYS)
        return fields["WIDER_START"], fields["WIDER_LABEL"]

    def test_wider_default_branch_point_from_main(self):
        wr = WiderRepo(self, "feat")
        self.assertEqual(self._fact(wr), (wr.expected, "branch-point"))

    def test_wider_default_origin_head_target(self):
        wr = WiderRepo(self, "origin-head")
        self.assertEqual(self._fact(wr), (wr.expected, "branch-point"))

    def test_wider_default_master_only(self):
        wr = WiderRepo(self, "master")
        self.assertEqual(self._fact(wr), (wr.expected, "branch-point"))

    def test_wider_default_on_main_has_no_wider_start(self):
        wr = WiderRepo(self, "on-main")
        self.assertEqual(self._fact(wr), ("", "none"))

    def test_wider_default_no_main_ref_has_no_wider_start(self):
        self.assertEqual(scenario_no_main_ref(self), [])

    def test_wider_default_unborn_has_no_wider_start(self):
        wr = WiderRepo(self, "unborn")
        self.assertEqual(self._fact(wr), ("", "none"))

    def test_wider_gsd_phase_start_commit(self):
        wr = WiderRepo(self, "feat")
        first = _rev(wr.repo, "HEAD~1")
        self.assertEqual(self._fact(wr, "gsd", first),
                         (first, "phase-start"))

    def test_wider_gsd_empty_phase_start_uses_branch_point(self):
        wr = WiderRepo(self, "feat")
        self.assertEqual(self._fact(wr, "gsd", ""),
                         (wr.expected, "branch-point"))

    def test_wider_gsd_empty_phase_start_without_branch_point(self):
        for kind in ("on-main", "no-main", "unborn"):
            with self.subTest(kind=kind):
                wr = WiderRepo(self, kind)
                self.assertEqual(self._fact(wr, "gsd", ""), ("", "none"))

    def test_wider_gsd_phase_start_not_a_commit_here(self):
        wr = WiderRepo(self, "feat")
        self.assertEqual(self._fact(wr, "gsd", ABSENT_SHA), ("", "none"))

    def test_wider_gsd_phase_start_equal_to_head_is_not_wider(self):
        wr = WiderRepo(self, "feat")
        self.assertEqual(self._fact(wr, "gsd", wr.head), ("", "none"))

    def test_wider_start_is_never_head(self):
        for kind in WiderRepo.KINDS:
            wr = WiderRepo(self, kind)
            for mode, phase_start in (("default", None), ("gsd", ""),
                                      ("gsd", wr.head or ABSENT_SHA)):
                with self.subTest(kind=kind, mode=mode,
                                  phase_start=phase_start):
                    start, label = self._fact(wr, mode, phase_start)
                    self.assertIn(label, ("branch-point", "phase-start",
                                          "none"))
                    self.assertNotEqual(label, "head")
                    if wr.head:
                        self.assertNotEqual(start, wr.head)


class WiderFacts(unittest.TestCase):
    """The seven `wider` lines, exactly (D-04)."""

    def test_wider_shape_head_default(self):
        fx = ScopeRepo(self, "head")
        self.assertEqual(
            cli_wider(fx.repo, fx.saved),
            (0, wider_out(fx.base, "branch-point", "1", "1", "1", "1", "1"),
             ""))

    def test_wider_shape_committed_state_default(self):
        fx = ScopeRepo(self, "committed-state")
        # The state file is tracked, so it is one of the changed files; the
        # saved commit is the one before it.
        self.assertEqual(
            cli_wider(fx.repo, fx.saved),
            (0, wider_out(fx.base, "branch-point", "2", "1", "1", "1", "1"),
             ""))

    def test_wider_gsd_phase_start_is_b0(self):
        fx = ScopeRepo(self, "head")
        self.assertEqual(
            cli_wider(fx.repo, fx.saved, "gsd", fx.base),
            (0, wider_out(fx.base, "phase-start", "1", "1", "1", "1", "1"),
             ""))

    def test_wider_gsd_empty_phase_start_branch_point_shows_line_3(self):
        self.assertEqual(scenario_gsd_empty_phase_start(self), [])

    def test_wider_gsd_empty_phase_start_on_main_no_wider(self):
        wr = WiderRepo(self, "on-main")
        self.assertEqual(cli_wider(wr.repo, wr.head, "gsd", ""),
                         (0, wider_out(present="1"), ""))

    def test_wider_saved_absent_locally(self):
        fx = ScopeRepo(self, "head")
        self.assertEqual(
            cli_wider(fx.repo, ABSENT_SHA),
            (0, wider_out(fx.base, "branch-point", "1", "0", "0", "", ""),
             ""))

    def test_wider_saved_on_main_after_branch_point(self):
        fx = ScopeRepo(self, "head")
        saved = _main_after_branch_point(fx)
        # Main moved on: the branch point with it is still B0.
        self.assertEqual(
            cli_wider(fx.repo, saved),
            (0, wider_out(fx.base, "branch-point", "1", "1", "0", "", ""),
             ""))

    def test_wider_saved_on_side_branch(self):
        fx = ScopeRepo(self, "head")
        saved = _side_commit(fx.repo, fx.base)
        self.assertEqual(
            cli_wider(fx.repo, saved),
            (0, wider_out(fx.base, "branch-point", "1", "1", "0", "", ""),
             ""))

    def test_wider_no_wider_start_still_reports_saved(self):
        wr = WiderRepo(self, "on-main")
        self.assertEqual(cli_wider(wr.repo, wr.head),
                         (0, wider_out(present="1"), ""))
        self.assertEqual(cli_wider(wr.repo, ABSENT_SHA),
                         (0, wider_out(), ""))

    def test_wider_counts_odd_file_names_once(self):
        tmp = _temp_dir(self, "scope-names-")
        repo = gitfixture.make_repo(tmp)
        base = _commit_file(repo, "f.txt", "one\n", "B0")
        git(repo, "checkout", "-q", "-b", "feat/x")
        names = ("a b.txt", "über.txt", "tab\tname.txt", "f.txt")
        for name in names:
            write(repo, name, "x\n")
        git(repo, "add", "--", *names)
        git(repo, "commit", "-q", "-m", "odd names")
        saved = _rev(repo, "HEAD")
        write(repo, "über.txt", "y\n")
        self.assertEqual(
            cli_wider(repo, saved),
            (0, wider_out(base, "branch-point", "4", "1", "1", "1", "4"),
             ""))

    def test_wider_bad_arguments_refuse(self):
        fx = ScopeRepo(self, "head")
        rows = (
            ("mode pr", ["--mode", "pr", "--saved", fx.saved]),
            ("mode unknown", ["--mode", "both", "--saved", fx.saved]),
            ("saved symbolic", ["--mode", "default", "--saved", "HEAD"]),
            ("saved short", ["--mode", "default", "--saved", fx.saved[:7]]),
            ("saved uppercase", ["--mode", "default", "--saved",
                                 fx.saved.upper()]),
            ("saved missing", ["--mode", "default"]),
            ("phase start not hex", ["--mode", "gsd", "--saved", fx.saved,
                                     "--phase-start", "feat/x"]),
            ("phase start option", ["--mode", "gsd", "--saved", fx.saved,
                                    "--phase-start", "--all"]),
        )
        for name, args in rows:
            with self.subTest(row=name):
                got = _triple(run_cli(["wider", "--root", fx.repo, *args],
                                      fx.repo))
                self.assertEqual(got, (2, "", scope_trust.REASON_ARGS))


class ConfirmWider(unittest.TestCase):
    """confirm --choice wider: the recomputed start, `widened` only when it
    reaches further back than the saved commit, and no private copy
    (D-06, D-13)."""

    def test_confirm_wider_binds_the_wider_start(self):
        self.assertEqual(scenario_confirm_wider_bound(self), [])

    def test_confirm_wider_chosen_when_not_further_back(self):
        self.assertEqual(scenario_confirm_wider_chosen(self), [])

    def test_confirm_wider_on_main_refuses_no_wider(self):
        wr = WiderRepo(self, "on-main")
        state = os.path.join(wr.repo, STATE_REL)
        write(wr.repo, STATE_REL, _state_text(wr.head))
        for mode in ("default", "gsd"):
            with self.subTest(mode=mode):
                self.assertEqual(
                    cli_confirm_wider(wr.repo, state, wr.head, mode, ""),
                    (2, "", scope_trust.REASON_NO_WIDER))
        self.assertFalse(os.path.exists(
            os.path.join(wr.repo, ".git", STORE_REL)))

    def test_confirm_wider_state_changed_refuses(self):
        fx = ScopeRepo(self, "head")
        self.assertEqual(
            cli_confirm_wider(fx.repo, fx.state_path, fx.base),
            (2, "", scope_trust.REASON_CHANGED))
        self.assertFalse(os.path.exists(
            os.path.join(fx.repo, ".git", STORE_REL)))

    def test_confirm_wider_bad_phase_start_refuses(self):
        fx = ScopeRepo(self, "head")
        self.assertEqual(
            cli_confirm_wider(fx.repo, fx.state_path, fx.saved, "gsd",
                              "feat/x"),
            (2, "", scope_trust.REASON_ARGS))

    def test_confirm_wider_then_check_still_unconfirmed(self):
        # Nothing is written until the pass's own persist records.
        fx = ScopeRepo(self, "head")
        cli_confirm_wider(fx.repo, fx.state_path, fx.saved)
        self.assertEqual(cli_check(fx.repo, fx.state_path),
                         (3, UNCONFIRMED % (fx.saved, "no-record"), ""))


class RangeLine(unittest.TestCase):
    """Every effective-range line as an exact string (D-09, D-10)."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.mkdtemp(prefix="scope-range-")
        cls.repo = gitfixture.make_repo(os.path.realpath(cls._tmp))
        cls.b = _commit_file(cls.repo, "f.txt", "one\n", "B0")
        git(cls.repo, "checkout", "-q", "-b", "feat/x")
        cls.p = _commit_file(cls.repo, "f.txt", "one\ntwo\n", "P")
        cls.h = _commit_file(cls.repo, "f.txt", "one\ntwo\nthree\n", "H")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls._tmp, ignore_errors=True)

    def line(self, *args, helper=SCOPE_TRUST_PY):
        return cli_range_line(self.repo, *args, helper=helper)

    def ok(self, text):
        return (0, text, "")

    def _diff(self, base, head):
        return "DIFF_RANGE=%s..%s\n" % (base, head)

    def test_range_line_default_first_pass(self):
        self.assertEqual(
            self.line("--mode", "default", "--pass", "1", "--basis",
                      "first-pass", "--base", ""),
            self.ok("RANGE_LINE=Reviewed: uncommitted changes on %s (pass 1)\n"
                    % self.h[:7] + self._diff(self.h, self.h)))

    def test_range_line_gsd_first_pass_with_phase_start(self):
        self.assertEqual(
            self.line("--mode", "gsd", "--pass", "1", "--basis",
                      "first-pass", "--base", self.p),
            self.ok("RANGE_LINE=Reviewed: %s..%s + uncommitted changes "
                    "(pass 1, from %s)\n" % (self.p[:7], self.h[:7],
                                             PHASE_START_TEXT)
                    + self._diff(self.p, self.h)))

    def test_range_line_gsd_first_pass_without_phase_start(self):
        self.assertEqual(
            self.line("--mode", "gsd", "--pass", "1", "--basis",
                      "first-pass", "--base", ""),
            self.ok("RANGE_LINE=Reviewed: uncommitted changes on %s "
                    "(pass 1, the phase has no commits yet)\n" % self.h[:7]
                    + self._diff(self.h, self.h)))

    def _report(self, reason, mode="default", basis="trusted", label=None):
        args = ["--mode", mode, "--pass", "3", "--basis", basis,
                "--base", self.b]
        if label:
            args += ["--wider-label", label]
        got = self.line(*args)
        want = self.ok("RANGE_LINE=Reviewed: %s..%s + uncommitted changes "
                       "(pass 3, %s)\n" % (self.b[:7], self.h[:7], reason)
                       + self._diff(self.b, self.h))
        self.assertEqual(got, want)

    def test_range_line_trusted(self):
        for mode in ("default", "gsd"):
            with self.subTest(mode=mode):
                self._report("since your last review", mode)

    def test_range_line_widened_branch_point(self):
        self._report("widened: saved starting point unconfirmed; you chose "
                     + BRANCH_POINT_TEXT, basis="widened",
                     label="branch-point")

    def test_range_line_widened_phase_start(self):
        self._report("widened: saved starting point unconfirmed; you chose "
                     + PHASE_START_TEXT, mode="gsd", basis="widened",
                     label="phase-start")

    def test_range_line_chosen_branch_point(self):
        self._report("saved starting point unconfirmed; you chose "
                     + BRANCH_POINT_TEXT, basis="chosen",
                     label="branch-point")

    def test_range_line_chosen_phase_start(self):
        self._report("saved starting point unconfirmed; you chose "
                     + PHASE_START_TEXT, mode="gsd", basis="chosen",
                     label="phase-start")

    def test_range_line_confirmed(self):
        self._report("saved starting point confirmed by you",
                     basis="confirmed")

    def test_range_line_range_mode_resolves_ends(self):
        for text in ("feat/x~2..feat/x", "feat/x~2...feat/x"):
            with self.subTest(text=text):
                got = self.line("--mode", "range", "--pass", "2",
                                "--range", text)
                self.assertEqual(got, self.ok(
                    "RANGE_LINE=Reviewed: %s..%s (pass 2, the range you "
                    "gave)\n" % (self.b[:7], self.h[:7])))
                self.assertNotIn("feat/x", got[1])

    def test_range_line_range_mode_unresolved_end(self):
        for text in ("feat/x..no-such-ref", "--all..HEAD", "HEAD..-x",
                     "not a range"):
            with self.subTest(text=text):
                got = self.line("--mode", "range", "--pass", "2",
                                "--range", text)
                self.assertEqual(got, self.ok(
                    "RANGE_LINE=Reviewed: the range you gave (pass 2)\n"))
                self.assertNotIn(text, got[1])

    def test_range_line_pr(self):
        self.assertEqual(
            self.line("--mode", "pr", "--pass", "2"),
            self.ok("RANGE_LINE=Reviewed: the whole pull request (pass 2, "
                    "every change in it)\n"))

    def test_range_line_all(self):
        self.assertEqual(
            self.line("--mode", "all", "--pass", "1"),
            self.ok("RANGE_LINE=Reviewed: all tracked files at %s (--all)\n"
                    % self.h[:7]))

    def test_range_line_stop_trusted(self):
        self.assertEqual(
            self.line("--mode", "default", "--pass", "3", "--basis",
                      "trusted", "--base", self.b, "--form", "stop"),
            self.ok("STOP_LINE=No new changes since pass 2 (compared %s..%s "
                    "+ uncommitted changes).\n" % (self.b[:7], self.h[:7])))

    def test_range_line_stop_with_reason(self):
        rows = (("confirmed", None, "saved starting point confirmed by you"),
                ("widened", "branch-point",
                 "widened: saved starting point unconfirmed; you chose "
                 + BRANCH_POINT_TEXT),
                ("chosen", "phase-start",
                 "saved starting point unconfirmed; you chose "
                 + PHASE_START_TEXT))
        for basis, label, reason in rows:
            with self.subTest(basis=basis):
                args = ["--mode", "gsd", "--pass", "3", "--basis", basis,
                        "--base", self.b, "--form", "stop"]
                if label:
                    args += ["--wider-label", label]
                self.assertEqual(self.line(*args), self.ok(
                    "STOP_LINE=No new changes since pass 2 (compared %s..%s "
                    "+ uncommitted changes; %s).\n"
                    % (self.b[:7], self.h[:7], reason)))

    def test_range_line_head_unreadable(self):
        tmp = _temp_dir(self, "scope-unborn-")
        repo = gitfixture.make_repo(tmp)
        self.assertEqual(
            cli_range_line(repo, "--mode", "default", "--pass", "2",
                           "--basis", "trusted", "--base", self.b),
            (0, "RANGE_LINE=Reviewed: range could not be read (pass 2)\n",
             ""))

    def test_range_line_bad_arguments_refuse(self):
        b = self.b
        rows = (
            ("unknown mode", ["--mode", "x", "--pass", "1"]),
            ("unknown basis", ["--mode", "default", "--pass", "2",
                               "--basis", "resumed", "--base", b]),
            ("unknown label", ["--mode", "default", "--pass", "2", "--basis",
                               "widened", "--base", b, "--wider-label",
                               "trunk"]),
            ("label head", ["--mode", "default", "--pass", "2", "--basis",
                            "widened", "--base", b, "--wider-label",
                            "head"]),
            ("label none", ["--mode", "default", "--pass", "2", "--basis",
                            "chosen", "--base", b, "--wider-label", "none"]),
            ("unknown form", ["--mode", "default", "--pass", "2", "--basis",
                              "trusted", "--base", b, "--form", "json"]),
            ("pass zero", ["--mode", "pr", "--pass", "0"]),
            ("pass negative", ["--mode", "pr", "--pass", "-1"]),
            ("pass text", ["--mode", "pr", "--pass", "two"]),
            ("pass missing", ["--mode", "pr"]),
            ("base not hex", ["--mode", "default", "--pass", "2", "--basis",
                              "trusted", "--base", "feat/x"]),
            ("trusted without base", ["--mode", "default", "--pass", "2",
                                      "--basis", "trusted", "--base", ""]),
            ("widened without base", ["--mode", "default", "--pass", "2",
                                      "--basis", "widened",
                                      "--wider-label", "branch-point"]),
            ("chosen without base", ["--mode", "gsd", "--pass", "2",
                                     "--basis", "chosen", "--wider-label",
                                     "phase-start"]),
            ("confirmed without base", ["--mode", "default", "--pass", "2",
                                        "--basis", "confirmed"]),
            ("widened without label", ["--mode", "default", "--pass", "2",
                                       "--basis", "widened", "--base", b]),
            ("chosen without label", ["--mode", "default", "--pass", "2",
                                      "--basis", "chosen", "--base", b]),
            ("default without basis", ["--mode", "default", "--pass", "2"]),
            # The stop line exists only for a resumed default or GSD pass
            # (PR and range modes never stop on the saved commit, D-12).
            ("stop on first pass", ["--mode", "default", "--pass", "1",
                                    "--basis", "first-pass", "--form",
                                    "stop"]),
            ("stop in pr mode", ["--mode", "pr", "--pass", "2", "--form",
                                 "stop"]),
            ("stop in range mode", ["--mode", "range", "--pass", "2",
                                    "--range", "HEAD~1..HEAD", "--form",
                                    "stop"]),
        )
        for name, args in rows:
            with self.subTest(row=name):
                self.assertEqual(self.line(*args),
                                 (2, "", scope_trust.REASON_ARGS))


class _SavedOnBranchFinder(ast.NodeVisitor):
    """Function names whose body holds the text `is-ancestor`, and the
    functions that call `_saved_on_branch`."""

    def __init__(self):
        self.holders = set()
        self.callers = set()
        self._stack = []

    def visit_FunctionDef(self, node):
        self._stack.append(node.name)
        self.generic_visit(node)
        self._stack.pop()

    def visit_Constant(self, node):
        if (isinstance(node.value, str) and "is-ancestor" in node.value
                and self._stack):
            self.holders.add(self._stack[0])

    def visit_Call(self, node):
        if (isinstance(node.func, ast.Name)
                and node.func.id == "_saved_on_branch" and self._stack):
            self.callers.add(self._stack[0])
        self.generic_visit(node)


def ancestor_use_problems(source):
    """The ancestor relation is display information only (D-03): its git
    call lives in `_saved_on_branch`, called only from `wider` and
    `confirm`, and appears nowhere at module level."""
    finder = _SavedOnBranchFinder()
    finder.visit(ast.parse(source))
    problems = []
    if finder.holders != {"_saved_on_branch"}:
        problems.append("is-ancestor in %s" % sorted(finder.holders))
    extra = finder.callers - {"wider", "confirm"}
    if extra:
        problems.append("_saved_on_branch called from %s" % sorted(extra))
    lines = [ln for ln in source.splitlines() if "is-ancestor" in ln]
    if len(lines) > 2:
        problems.append("is-ancestor on %d lines" % len(lines))
    return problems


LOCK_TRIP_ANCESTOR_IN_CHECK = (
    '\n\ndef check_by_ancestry(root, saved):\n'
    '    return _git(root, ["merge-base", "--is-ancestor", saved, "HEAD"])\n')
LOCK_TRIP_ANCESTOR_CALLER = (
    '\n\ndef read_record_by_ancestry(root, wider_sha, saved):\n'
    '    return _saved_on_branch(root, wider_sha, saved)\n')


class WiderLocks(unittest.TestCase):
    """The ancestor relation never reaches the trust decision (D-03)."""

    def test_wider_ancestor_use_is_display_only(self):
        self.assertEqual(ancestor_use_problems(_helper_source()), [])

    def test_wider_ancestor_lock_trips(self):
        source = _helper_source()
        for snippet in (LOCK_TRIP_ANCESTOR_IN_CHECK,
                        LOCK_TRIP_ANCESTOR_CALLER):
            with self.subTest(snippet=snippet):
                new = (set(ancestor_use_problems(source + snippet))
                       - set(ancestor_use_problems(source)))
                self.assertTrue(new, snippet)

    def test_wider_no_head_label_in_helper(self):
        code = "\n".join(ln for ln in _helper_source().splitlines()
                         if not ln.lstrip().startswith("#"))
        self.assertNotIn('"head"', code)


class WiderMutants(unittest.TestCase):
    """Mutants 7 to 10: each breaks a named scenario."""

    def _breaks(self, scenario, old, new):
        helper = mutated_helper(self, old, new)
        self.assertNotEqual(scenario(self, helper=helper), [],
                            "mutant %r -> %r did not break %s"
                            % (old, new, scenario.__name__))

    def test_mutant_7_confirm_wider_binds_saved(self):
        self._breaks(scenario_confirm_wider_bound, MUTANT_WIDER_BOUND_OLD,
                     MUTANT_WIDER_BOUND_NEW)

    def test_mutant_8_no_main_ref_falls_back_to_head(self):
        self._breaks(scenario_no_main_ref, MUTANT_NO_MAIN_OLD,
                     MUTANT_NO_MAIN_NEW)

    def test_mutant_9_gsd_empty_phase_start_falls_back_to_head(self):
        self._breaks(scenario_gsd_empty_phase_start, MUTANT_GSD_EMPTY_OLD,
                     MUTANT_GSD_EMPTY_NEW)

    def test_mutant_10_always_widened(self):
        self._breaks(scenario_confirm_wider_chosen, MUTANT_WIDENED_OLD,
                     MUTANT_WIDENED_NEW)


if __name__ == "__main__":
    unittest.main()

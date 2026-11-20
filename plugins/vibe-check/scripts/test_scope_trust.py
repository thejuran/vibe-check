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


def cli_record(root, state, helper=SCOPE_TRUST_PY):
    return _triple(run_cli(["record", "--root", root, "--state", state], root,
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

    def test_record_reads_the_state_not_head(self):
        fx = ScopeRepo(self, "committed-state")
        self.assertNotEqual(fx.saved, fx.head)
        self.assertEqual(cli_record(fx.repo, fx.state_path),
                         (0, RECORD_WRITTEN, ""))
        path = expected_record_path(os.path.join(fx.repo, ".git"),
                                    fx.state_path)
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["head_sha"], fx.saved)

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
        rows = (("choice wider (not yet)", "wider", "default"),
                ("unknown choice", "both", "default"),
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
        self.assertEqual(cli_record(origin.repo, origin.state_path),
                         (0, RECORD_WRITTEN, ""))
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

    def test_mutant_r_refusal_reason_collapse(self):
        old_root, _fence, _collect = materialize_v215_review(self)
        self.assertEqual(refusal_reason_problems(self, old_root), [])
        helper = mutated_helper(self, REASON_COLLAPSE_OLD, REASON_COLLAPSE_NEW)
        self.assertNotEqual(
            refusal_reason_problems(self, old_root, helper=helper), [])


if __name__ == "__main__":
    unittest.main()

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

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import carry_state  # noqa: E402  (names the expected refusal constants only)
import gitfixture  # noqa: E402  (shared temp-repo helper)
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


if __name__ == "__main__":
    unittest.main()

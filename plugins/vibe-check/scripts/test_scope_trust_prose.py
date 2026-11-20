"""The scope-trust record in the prose: written at persist, named in the
write contract.

Phase 4.5 (45-persist.md) runs `scope_trust.py record` right after the state
file is written, so the private copy inside the git directory holds the
commit that pass reviewed. The fence is read from the file (never retyped)
and run in a fresh `bash -s` inside a temp repo. The plugin contract and both
command spines name that one write outside `.turingmind/`.

Every lock here returns a list of problems and has mutants that prove it
trips when the guarded prose is broken. Run with bare `pytest`.
"""

import json
import os
import subprocess
import sys
import unittest

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import test_diff_ranges as tdr  # noqa: E402  (fence cutters, range rows)
import test_scope_trust as tst  # noqa: E402  (ScopeRepo, run_cli)
from gitfixture import git  # noqa: E402

PLUGIN_ROOT = tdr.PLUGIN_ROOT
PERSIST_MD = os.path.join(PLUGIN_ROOT, "phases", "review", "45-persist.md")
CONTRACT_MD = os.path.join(PLUGIN_ROOT, "phases", "shared", "00-contract.md")
REVIEW_MD = os.path.join(PLUGIN_ROOT, "commands", "review.md")
DEEP_MD = os.path.join(PLUGIN_ROOT, "commands", "deep-review.md")

RECORD_CALL = 'scope_trust.py" record'
RECORD_LINE = ('python3 "$VC_ROOT/scripts/scope_trust.py" record --root '
               '"$(git rev-parse --show-toplevel)" --state "$STATE_FILE"')
APPEND_SENTENCE = "Append to `state.passes`, write to state file."
SNAPSHOT_PARAGRAPH = "Optional: snapshot this run"
RULE_NEEDLES = ("never fails the pass", "printed after `STATE_FILE=`")
TIMEOUT = 60


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _fence_span(text, needle):
    """(start of the ```bash line, end just past the closing ```) of the
    fence holding `needle`."""
    at = text.index(needle)
    start = text.rindex("```bash\n", 0, at)
    close = text.index("```", at)
    return start, close + 3


# --------------------------------------------------------------------------- #
# The persist record fence.
# --------------------------------------------------------------------------- #
def persist_record_holds(text):
    """Problems with the record fence in 45-persist.md ([] when it holds)."""
    problems = []
    if text.count(RECORD_LINE) != 1:
        problems.append("expected the record call exactly once, found %d"
                        % text.count(RECORD_LINE))
    if text.count(RECORD_CALL) != 1:
        problems.append("expected one `scope_trust.py\" record` mention, "
                        "found %d" % text.count(RECORD_CALL))
    if problems:
        return problems
    fence = tdr._fence_holding(text, RECORD_CALL)
    if fence is None or fence.strip() != RECORD_LINE:
        problems.append("the record fence holds more than the record call: %r"
                        % (fence,))
    at = text.index(RECORD_LINE)
    append = text.find(APPEND_SENTENCE)
    snapshot = text.find(SNAPSHOT_PARAGRAPH)
    if append < 0 or at < append:
        problems.append("the record fence is not after the state write")
    if snapshot < 0 or at > snapshot:
        problems.append("the record fence is not before the snapshot step")
    _, end = _fence_span(text, RECORD_CALL)
    rest = text[end:].lstrip("\n")
    paragraph = rest.split("\n\n", 1)[0]
    for needle in RULE_NEEDLES:
        if needle not in paragraph:
            problems.append("the paragraph after the record fence lacks %r"
                            % needle)
    return problems


def run_fence(fence, repo, state_path):
    """The fence in a fresh `bash -s` in `repo`: nothing from an earlier
    Bash call survives; STATE_FILE is the printed literal."""
    env = tst.clean_env()
    env["GIT_CEILING_DIRECTORIES"] = os.path.dirname(os.path.realpath(repo))
    env["VC_ROOT"] = PLUGIN_ROOT
    for key in ("LAST_REVIEWED_SHA", "PHASE_START"):
        env.pop(key, None)
    env["STATE_FILE"] = state_path
    return subprocess.run(["bash", "-s"], input=fence, cwd=repo, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, timeout=TIMEOUT)


def check(repo, state_path):
    """`scope_trust.py check` run directly (not through the bind fence)."""
    proc = tst.run_cli(["check", "--root", repo, "--state", state_path], repo)
    return proc.returncode, proc.stdout


def bind(repo, state_path):
    """How Phase 0.5 learns where the pass >= 2 diff starts:
    (returncode, stdout)."""
    proc = tst.run_cli(["check", "--root", repo, "--state", state_path], repo)
    return proc.returncode, proc.stdout


def printed(stdout, key):
    vals = [ln[len(key) + 1:] for ln in stdout.splitlines()
            if ln.startswith(key + "=")]
    if len(vals) != 1:
        raise AssertionError("%s printed %d times in %r" % (key, len(vals),
                                                           stdout))
    return vals[0]


def _clean_repo(case):
    """ScopeRepo('head') with its uncommitted line-5 edit dropped: HEAD is
    the saved commit and the working tree is clean."""
    fx = tst.ScopeRepo(case, "head")
    git(fx.repo, "checkout", "-q", "--", "f.txt")
    case.assertEqual(git(fx.repo, "diff", "HEAD", "--name-only").stdout, "")
    return fx


class PersistRecordFence(unittest.TestCase):
    """The record fence, read from 45-persist.md and run as written."""

    def setUp(self):
        self.text = _read(PERSIST_MD)
        self.fence = tdr._fence_holding(self.text, RECORD_CALL)

    def test_persist_record_lock_holds(self):
        self.assertEqual(persist_record_holds(self.text), [])

    def test_persist_record_fence_writes_and_check_is_trusted(self):
        self.assertIsNotNone(self.fence, "45-persist.md has no record fence")
        fx = _clean_repo(self)
        before = check(fx.repo, fx.state_path)
        self.assertEqual(before[0], 3, before)
        proc = run_fence(self.fence, fx.repo, fx.state_path)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(printed(proc.stdout, "SCOPE_RECORD"), "written")
        self.assertEqual(check(fx.repo, fx.state_path),
                         (0, tst.TRUSTED % fx.saved))

    def test_persist_record_advisory_when_store_blocked(self):
        self.assertIsNotNone(self.fence, "45-persist.md has no record fence")
        fx = _clean_repo(self)
        with open(os.path.join(fx.repo, ".git", "vibe-check"), "w",
                  encoding="utf-8") as fh:
            fh.write("a file where the store directory should be")
        proc = run_fence(self.fence, fx.repo, fx.state_path)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(printed(proc.stdout, "SCOPE_RECORD"), "not-written")
        self.assertEqual(check(fx.repo, fx.state_path)[0], 3)

    # mutants ------------------------------------------------------------ #
    def _cut(self):
        start, end = _fence_span(self.text, RECORD_CALL)
        return self.text[:start] + self.text[end:], self.text[start:end]

    def test_persist_record_mutant_fence_deleted(self):
        self.assertEqual(persist_record_holds(self.text), [])
        without, _ = self._cut()
        self.assertNotEqual(persist_record_holds(without), [])

    def test_persist_record_mutant_fence_moved_above_state_write(self):
        self.assertEqual(persist_record_holds(self.text), [])
        without, fence = self._cut()
        at = without.index(APPEND_SENTENCE)
        moved = without[:at] + fence + "\n\n" + without[at:]
        self.assertNotEqual(persist_record_holds(moved), [])

    def test_persist_record_mutant_rule_paragraph_dropped(self):
        self.assertEqual(persist_record_holds(self.text), [])
        for needle in RULE_NEEDLES:
            with self.subTest(needle=needle):
                self.assertNotEqual(
                    persist_record_holds(self.text.replace(needle, "x")), [])

    def test_persist_record_mutant_extra_command_in_fence(self):
        self.assertEqual(persist_record_holds(self.text), [])
        mutant = self.text.replace(RECORD_LINE,
                                   RECORD_LINE + "\nrm -rf .git/vibe-check")
        self.assertNotEqual(persist_record_holds(mutant), [])


class LegitResumeChain(unittest.TestCase):
    """A pass persisted through the real fence, then a new commit: the next
    pass is trusted and its range holds only the new change."""

    def setUp(self):
        self.text = _read(PERSIST_MD)
        self.fence = tdr._fence_holding(self.text, RECORD_CALL)
        self.assertIsNotNone(self.fence, "45-persist.md has no record fence")
        self.collect = tdr._collect_text()
        self.range_fence = tdr.prose_range_fence(self.collect)

    def persist(self, fx):
        proc = run_fence(self.fence, fx.repo, fx.state_path)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(printed(proc.stdout, "SCOPE_RECORD"), "written")

    def ranges(self, repo, sha):
        source = tdr.prose_range_source(self.collect, "default or GSD")
        self.assertIn(tdr.INCR_PLACEHOLDER, source)
        source = source.replace(tdr.INCR_PLACEHOLDER, '"%s"' % sha)
        proc = run_fence(self.range_fence.replace("<range source>", source),
                         repo, "")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def _edit(self, fx, changes, msg):
        with open(os.path.join(fx.repo, "f.txt"), encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        for n, value in changes.items():
            lines[n - 1] = value
        with open(os.path.join(fx.repo, "f.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        git(fx.repo, "commit", "-q", "-a", "-m", msg)

    def test_legit_resume_is_trusted_and_narrow(self):
        fx = _clean_repo(self)
        self.persist(fx)
        self._edit(fx, {2: "TWO"}, "next change")
        rc, out = bind(fx.repo, fx.state_path)
        self.assertEqual((rc, out), (0, tst.TRUSTED % fx.saved))
        sha = printed(out, "LAST_REVIEWED_SHA")
        self.assertEqual(self.ranges(fx.repo, sha), {"f.txt": [[2, 2]]})

    def test_rerun_silent_after_committed_fix(self):
        fx = _clean_repo(self)
        self.persist(fx)
        self._edit(fx, {4: "FOUR", 5: "FIVE"}, "fix: the finding")
        self.assertEqual(git(fx.repo, "diff", "HEAD", "--name-only").stdout,
                         "")
        rc, out = bind(fx.repo, fx.state_path)
        self.assertEqual(rc, 0, out)
        self.assertNotIn("SAVED_SHA=", out)
        self.assertEqual(printed(out, "SCOPE_BASIS"), "trusted")
        sha = printed(out, "LAST_REVIEWED_SHA")
        self.assertEqual(sha, fx.saved)
        self.assertEqual(self.ranges(fx.repo, sha), {"f.txt": [[4, 5]]})


# --------------------------------------------------------------------------- #
# The write contract and both command spines.
# --------------------------------------------------------------------------- #
CONTRACT_KEEP = "**WRITE only to `.turingmind/`** in the user's project."
CONTRACT_NEEDLES = ("vibe-check/scope-trust", "scripts/scope_trust.py",
                    "never a ref, object, index entry or config")
SPINE_KEEP = "never write to `.planning/`"


def _bullets(text):
    """Top-level `- ` bullets of `text`, one string each."""
    return [ln for ln in text.splitlines() if ln.startswith("- ")]


def _write_line(text):
    lines = [ln for ln in text.splitlines() if "Write only to" in ln]
    return lines[0] if len(lines) == 1 else None


def contract_holds(contract_text, review_text, deep_text):
    """Problems with the named scope-trust write in 00-contract.md and the
    two spine one-liners ([] when they hold)."""
    problems = []
    if CONTRACT_KEEP not in contract_text:
        problems.append("00-contract.md lost the WRITE-only-to-.turingmind "
                        "rule")
    bullets = _bullets(contract_text)
    named = [b for b in bullets if all(n in b for n in CONTRACT_NEEDLES)]
    if len(named) != 1:
        problems.append("00-contract.md has %d bullets naming the "
                        "scope-trust record, expected 1" % len(named))
    else:
        keep = [i for i, b in enumerate(bullets) if CONTRACT_KEEP in b]
        if not keep or bullets.index(named[0]) != keep[0] + 1:
            problems.append("the scope-trust bullet is not directly after "
                            "the WRITE-only-to-.turingmind bullet")
    review, deep = _write_line(review_text), _write_line(deep_text)
    for name, line in (("review.md", review), ("deep-review.md", deep)):
        if line is None:
            problems.append("%s: expected exactly one write line" % name)
            continue
        if SPINE_KEEP not in line:
            problems.append("%s: write line lost %r" % (name, SPINE_KEEP))
        if "scope_trust.py" not in line:
            problems.append("%s: write line does not name scope_trust.py"
                            % name)
    if review is not None and deep is not None and review != deep:
        problems.append("the two spine write lines differ")
    return problems


class WriteContract(unittest.TestCase):
    """The contract and both spines name the one write outside
    `.turingmind/`, and the spines say it identically."""

    def setUp(self):
        self.texts = (_read(CONTRACT_MD), _read(REVIEW_MD), _read(DEEP_MD))

    def test_contract_holds(self):
        self.assertEqual(contract_holds(*self.texts), [])

    def test_contract_mutant_bullet_removed(self):
        self.assertEqual(contract_holds(*self.texts), [])
        contract, review, deep = self.texts
        line = [b for b in _bullets(contract) if CONTRACT_NEEDLES[0] in b][0]
        mutant = contract.replace(line + "\n", "")
        self.assertNotEqual(contract_holds(mutant, review, deep), [])

    def test_contract_mutant_each_needle_dropped(self):
        self.assertEqual(contract_holds(*self.texts), [])
        contract, review, deep = self.texts
        for needle in CONTRACT_NEEDLES + (CONTRACT_KEEP,):
            with self.subTest(needle=needle):
                self.assertNotEqual(contract_holds(
                    contract.replace(needle, "x"), review, deep), [])

    def test_contract_mutant_spines_differ(self):
        self.assertEqual(contract_holds(*self.texts), [])
        contract, review, deep = self.texts
        line = _write_line(deep)
        mutant = deep.replace(line, line.replace("git directory", "git dir"))
        self.assertNotEqual(mutant, deep)
        self.assertNotEqual(contract_holds(contract, review, mutant), [])

    def test_contract_mutant_spine_loses_a_needle(self):
        self.assertEqual(contract_holds(*self.texts), [])
        contract, review, deep = self.texts
        for needle in (SPINE_KEEP, "scope_trust.py"):
            with self.subTest(needle=needle):
                self.assertNotEqual(contract_holds(
                    contract, review.replace(needle, "x"),
                    deep.replace(needle, "x")), [])


if __name__ == "__main__":
    unittest.main()

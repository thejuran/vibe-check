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
import tempfile
import unittest

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import test_diff_ranges as tdr  # noqa: E402  (fence cutters, range rows)
import test_scope_trust as tst  # noqa: E402  (ScopeRepo, run_cli)
import gitfixture  # noqa: E402
import test_state_shape as tss  # noqa: E402  (valid pass-entry builders)
from gitfixture import git, write  # noqa: E402

PLUGIN_ROOT = tdr.PLUGIN_ROOT
PERSIST_MD = os.path.join(PLUGIN_ROOT, "phases", "review", "45-persist.md")
CONTRACT_MD = os.path.join(PLUGIN_ROOT, "phases", "shared", "00-contract.md")
REVIEW_MD = os.path.join(PLUGIN_ROOT, "commands", "review.md")
DEEP_MD = os.path.join(PLUGIN_ROOT, "commands", "deep-review.md")

RECORD_CALL = 'scope_trust.py" record'
RECORD_LINE = ('python3 -E -s "$VC_ROOT/scripts/scope_trust.py" record --root '
               '"$(git rev-parse --show-toplevel)" --state "$STATE_FILE" '
               '--mode "<default|gsd>" --expect "<head-sha>"')
APPEND_SENTENCE = "Append to `state.passes`, write to state file."
SNAPSHOT_PARAGRAPH = "Optional: snapshot this run"
RULE_NEEDLES = ("never fails the pass", "printed after `STATE_FILE=`",
                "Run it only after a default or GSD pass",
                "never after a PR, range or `--all` pass",
                "the value this pass entry's `head_sha` holds")
RECORD_MODE_PH = "<default|gsd>"
RECORD_HEAD_PH = "<head-sha>"
TIMEOUT = 60

# Phase 0.5 (05-state.md): fence needles and the placeholders the prose
# names; the tests substitute printed literals for them as the prose directs.
STATE_MD = tdr.STATE_MD
BIND_CALL = 'scope_trust.py" check --root'
WIDER_CALL = 'scope_trust.py" wider --root'
CONFIRM_CALL = 'scope_trust.py" confirm --root'
STOP_CALL = "--form stop"
SAVED_PH = "<saved-sha>"
MODE_PH = "<default|gsd>"
PHASE_START_PH = "<phase-start-sha>"
CHOICE_PH = "<saved|wider>"
PASS_PH = "<pass-number>"
BASIS_PH = "<scope-basis>"
BASE_PH = "<last-reviewed-sha>"
FINALIZE_REF = tdr.FINALIZE_MODE_REF
FINALIZE_ARM_IF = 'if [ "$FINALIZE_MODE" = "1" ]; then'
FINALIZE_ARM = (":  # Finalize reads the state file, not the diff; "
                "LAST_REVIEWED_SHA is never consumed on this run.")
BOUND_HALT = ("Review halted — the starting point could not be bound (the "
              "line above says why); nothing was scored. Run the review "
              "again.")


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


def record_fence(text, mode, head):
    """45-persist.md's record fence with the route word and the head_sha the
    pass wrote substituted for their placeholders (each asserted present),
    as the prose directs."""
    fence = tdr._fence_holding(text, RECORD_CALL)
    if fence is None:
        raise AssertionError("45-persist.md has no record fence")
    for placeholder, value in ((RECORD_MODE_PH, mode),
                               (RECORD_HEAD_PH, head)):
        if fence.count(placeholder) != 1:
            raise AssertionError("placeholder %r not once in the record "
                                 "fence" % placeholder)
        fence = fence.replace(placeholder, value)
    return fence


def run_fence(fence, repo, state_path, vc_root=PLUGIN_ROOT, env_extra=None):
    """The fence in a fresh `bash -s` in `repo`: nothing from an earlier
    Bash call survives; STATE_FILE is the printed literal."""
    env = tst.clean_env()
    env["GIT_CEILING_DIRECTORIES"] = os.path.dirname(os.path.realpath(repo))
    env["VC_ROOT"] = vc_root
    for key in ("LAST_REVIEWED_SHA", "PHASE_START", "FINALIZE_MODE",
                "TURINGMIND_NONINTERACTIVE"):
        env.pop(key, None)
    env["STATE_FILE"] = state_path
    env.update(env_extra or {})
    return subprocess.run(["bash", "-s"], input=fence, cwd=repo, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, timeout=TIMEOUT)


def check(repo, state_path):
    """`scope_trust.py check` run directly (not through the bind fence)."""
    proc = tst.run_cli(["check", "--root", repo, "--state", state_path], repo)
    return proc.returncode, proc.stdout


def bind_fence_text(mode="0"):
    """The 05-state.md step-2 bind fence with the literal Phase 0 printed
    after `FINALIZE_MODE=` substituted, as the prose directs."""
    fence = tdr._fence_holding(_read(STATE_MD), BIND_CALL)
    if fence is None:
        raise AssertionError("05-state.md has no fence holding %r" % BIND_CALL)
    if FINALIZE_REF not in fence:
        raise AssertionError("the bind fence lost %r" % FINALIZE_REF)
    return fence.replace(FINALIZE_REF, '"%s"' % mode)


def bind(repo, state_path):
    """How Phase 0.5 learns where the pass >= 2 diff starts: the real bind
    fence in a fresh shell -> (returncode, stdout)."""
    proc = run_fence(bind_fence_text(), repo, state_path)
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
        proc = run_fence(record_fence(self.text, "default", fx.saved),
                         fx.repo, fx.state_path)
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
        proc = run_fence(record_fence(self.text, "default", fx.saved),
                         fx.repo, fx.state_path)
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


def append_pass(state_path, head):
    """The next pass entry, with `head` as its head_sha, appended to the
    state file the way Phase 4.5 persists it on every route."""
    with open(state_path, encoding="utf-8") as fh:
        state = json.load(fh)
    number = state["passes"][-1]["pass_number"] + 1
    state["passes"].append({"pass_number": number, "head_sha": head,
                            "findings": []})
    with open(state_path, "w", encoding="utf-8") as fh:
        json.dump(state, fh)


class PersistRecordRoutes(unittest.TestCase):
    """Only a default or GSD pass records. A PR or range pass shares the
    default route's state file and persists head_sha = HEAD, but it reviewed
    a fixed range, not everything up to HEAD: the next default pass must not
    trust HEAD silently."""

    def setUp(self):
        self.text = _read(PERSIST_MD)
        self.assertIsNotNone(tdr._fence_holding(self.text, RECORD_CALL),
                             "45-persist.md has no record fence")

    def record(self, fx, mode, head):
        proc = run_fence(record_fence(self.text, mode, head), fx.repo,
                         fx.state_path)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return printed(proc.stdout, "SCOPE_RECORD")

    def _commit(self, fx, line, value):
        with open(os.path.join(fx.repo, "f.txt"), encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        lines[line - 1] = value
        with open(os.path.join(fx.repo, "f.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        git(fx.repo, "commit", "-q", "-a", "-m", "unreviewed %d" % line)
        return git(fx.repo, "rev-parse", "HEAD").stdout.strip()

    def _range_then_default(self, mode, recorded_first):
        fx = _clean_repo(self)
        if recorded_first:
            # Pass 1 was a default pass at the saved commit: recorded.
            self.assertEqual(self.record(fx, "default", fx.saved), "written")
        self._commit(fx, 2, "TWO")
        head = self._commit(fx, 4, "FOUR")
        # A PR or range pass reviews one fixed range and persists HEAD.
        append_pass(fx.state_path, head)
        self.assertEqual(self.record(fx, mode, head), "not-written")
        # The next default pass: HEAD is never trusted silently.
        rc, out = bind(fx.repo, fx.state_path)
        self.assertEqual(rc, 0, out)
        self.assertEqual(_lines(out, "LAST_REVIEWED_SHA"), [])
        self.assertEqual(printed(out, "SAVED_SHA"), head)
        self.assertEqual(printed(out, "SCOPE_STATUS"),
                         "mismatch" if recorded_first else "no-record")

    def test_range_pass_then_default_pass_is_not_trusted(self):
        for recorded_first in (False, True):
            with self.subTest(recorded_first=recorded_first):
                self._range_then_default("range", recorded_first)

    def test_pr_pass_then_default_pass_is_not_trusted(self):
        for recorded_first in (False, True):
            with self.subTest(recorded_first=recorded_first):
                self._range_then_default("pr", recorded_first)

    def test_all_pass_never_records(self):
        fx = _clean_repo(self)
        self.assertEqual(self.record(fx, "all", fx.saved), "not-written")
        self.assertEqual(check(fx.repo, fx.state_path)[0], 3)

    def test_gsd_pass_records(self):
        fx = _clean_repo(self)
        self.assertEqual(self.record(fx, "gsd", fx.saved), "written")
        self.assertEqual(bind(fx.repo, fx.state_path),
                         (0, tst.TRUSTED % fx.saved))

    def test_state_write_that_did_not_land_is_not_recorded(self):
        # The pass reviewed a new HEAD but its state write did not land:
        # the state still holds the older commit, and nothing vouches for
        # it.
        fx = _clean_repo(self)
        head = self._commit(fx, 2, "TWO")
        self.assertEqual(self.record(fx, "default", head), "not-written")
        rc, out = bind(fx.repo, fx.state_path)
        self.assertEqual(rc, 0, out)
        self.assertEqual(printed(out, "SAVED_SHA"), fx.saved)
        self.assertEqual(printed(out, "SCOPE_STATUS"), "no-record")

    def test_route_rule_mutant_fence_admits_any_route(self):
        self.assertEqual(persist_record_holds(self.text), [])
        mutant = self.text.replace('--mode "<default|gsd>" --expect',
                                   '--mode "<default|gsd|range|pr|all>" '
                                   '--expect')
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
        proc = run_fence(record_fence(self.text, "default", fx.saved),
                         fx.repo, fx.state_path)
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


# --------------------------------------------------------------------------- #
# Phase 0.5: the resume base is bound through the trust check. Every fence is
# read from 05-state.md and run in a fresh shell with printed literals
# substituted for its placeholders.
# --------------------------------------------------------------------------- #
def step_fence(needle, substitutions):
    """The 05-state.md fence holding `needle`, every placeholder in
    `substitutions` (each asserted present) replaced by its literal."""
    fence = tdr._fence_holding(_read(STATE_MD), needle)
    if fence is None:
        raise AssertionError("05-state.md has no fence holding %r" % needle)
    for placeholder, value in substitutions.items():
        if placeholder not in fence:
            raise AssertionError("placeholder %r not in the fence holding %r"
                                 % (placeholder, needle))
        fence = fence.replace(placeholder, value)
    return fence


def run_step_fence(needle, substitutions, repo, state_path):
    return run_fence(step_fence(needle, substitutions), repo, state_path)


def incremental_ranges(case, repo, sha):
    """The current "default or GSD, pass >= 2" range source with `sha`
    substituted, through the 30-collect-score.md range fence."""
    collect = tdr._collect_text()
    source = tdr.prose_range_source(collect, "default or GSD")
    case.assertEqual(source.count(tdr.INCR_PLACEHOLDER), 1, source)
    source = source.replace(tdr.INCR_PLACEHOLDER, '"%s"' % sha)
    fence = tdr.prose_range_fence(collect).replace("<range source>", source)
    proc = run_fence(fence, repo, "")
    case.assertEqual(proc.returncode, 0, proc.stderr)
    return json.loads(proc.stdout)


def _lines(stdout, key):
    return [ln for ln in stdout.splitlines() if ln.startswith(key + "=")]


# Routes for the 999.27 repro: (test-name part, --mode, phase start, label).
# "base" stands for the fixture's B0 commit (the phase's first commit).
REPRO_ROUTES = (
    ("default", "default", "", "branch-point"),
    ("gsd_phase_start", "gsd", "base", "phase-start"),
    ("gsd_empty_phase_start", "gsd", "", "branch-point"),
)


def main_only_repo(case):
    """A review made on main itself: B0, a committed change to line 3 (the
    saved commit, HEAD), an uncommitted edit to line 5. No branch point with
    the main branch exists. -> (repo, state_path, saved)."""
    tmp = tst._temp_dir(case, "scope-main-")
    repo = gitfixture.make_repo(tmp)
    lines = list(tst.LINES)
    write(repo, "f.txt", "".join(ln + "\n" for ln in lines))
    git(repo, "add", "f.txt")
    git(repo, "commit", "-q", "-m", "B0")
    lines[2] = "THREE"
    write(repo, "f.txt", "".join(ln + "\n" for ln in lines))
    git(repo, "commit", "-q", "-a", "-m", "change line 3")
    saved = git(repo, "rev-parse", "HEAD").stdout.strip()
    state_path = write(repo, tst.STATE_REL, tst._state_text(saved))
    lines[4] = "FIVE"
    write(repo, "f.txt", "".join(ln + "\n" for ln in lines))
    case.assertEqual(git(repo, "branch", "--show-current").stdout.strip(),
                     "main")
    return repo, state_path, saved


class Repro999_27Fences(unittest.TestCase):
    """999.27 through the real Phase 0.5 fences: the crafted saved commit is
    never bound silently; choosing the wider start reviews the committed
    change 2.15.0 hid."""

    def _unconfirmed(self, fx_repo, state_path, saved):
        rc, out = bind(fx_repo, state_path)
        self.assertEqual(rc, 0, out)
        self.assertEqual(_lines(out, "LAST_REVIEWED_SHA"), [])
        self.assertEqual(printed(out, "SAVED_SHA"), saved)
        return printed(out, "SAVED_SHA")

    def _widen(self, shape, route):
        _name, mode, phase_start, label = route
        fx = tst.ScopeRepo(self, shape)
        saved = self._unconfirmed(fx.repo, fx.state_path, fx.saved)
        start = fx.base if phase_start == "base" else phase_start
        subs = {SAVED_PH: saved, MODE_PH: mode, PHASE_START_PH: start}
        wider = run_step_fence(WIDER_CALL, subs, fx.repo, fx.state_path)
        self.assertEqual(wider.returncode, 0, wider.stderr)
        self.assertEqual(printed(wider.stdout, "WIDER_START"), fx.base)
        self.assertEqual(printed(wider.stdout, "WIDER_LABEL"), label)
        subs[CHOICE_PH] = "wider"
        conf = run_step_fence(CONFIRM_CALL, subs, fx.repo, fx.state_path)
        self.assertEqual(conf.returncode, 0, conf.stderr)
        bound = printed(conf.stdout, "LAST_REVIEWED_SHA")
        self.assertEqual(bound, fx.base)
        self.assertNotEqual(bound, fx.head)
        self.assertEqual(printed(conf.stdout, "SCOPE_BASIS"), "widened")
        self.assertEqual(printed(conf.stdout, "WIDER_LABEL"), label)
        ranges = incremental_ranges(self, fx.repo, bound)
        self.assertIn([3, 3], ranges["f.txt"])

    def test_repro_999_27_candidate_head_default(self):
        self._widen("head", REPRO_ROUTES[0])

    def test_repro_999_27_candidate_head_gsd_phase_start(self):
        self._widen("head", REPRO_ROUTES[1])

    def test_repro_999_27_candidate_head_gsd_empty_phase_start(self):
        self._widen("head", REPRO_ROUTES[2])

    def test_repro_999_27_candidate_committed_state_default(self):
        self._widen("committed-state", REPRO_ROUTES[0])

    def test_repro_999_27_candidate_committed_state_gsd_phase_start(self):
        self._widen("committed-state", REPRO_ROUTES[1])

    def test_repro_999_27_candidate_committed_state_gsd_empty_phase_start(
            self):
        self._widen("committed-state", REPRO_ROUTES[2])

    def test_repro_999_27_candidate_stop_writes_nothing(self):
        for shape in ("head", "committed-state"):
            with self.subTest(shape=shape):
                fx = tst.ScopeRepo(self, shape)
                with open(fx.state_path, "rb") as fh:
                    state_before = fh.read()
                paths_before, facts_before = tst._git_dir_snapshot(fx.repo)
                saved = self._unconfirmed(fx.repo, fx.state_path, fx.saved)
                wider = run_step_fence(
                    WIDER_CALL, {SAVED_PH: saved, MODE_PH: "default",
                                 PHASE_START_PH: ""},
                    fx.repo, fx.state_path)
                self.assertEqual(wider.returncode, 0, wider.stderr)
                with open(fx.state_path, "rb") as fh:
                    self.assertEqual(fh.read(), state_before)
                self.assertFalse(os.path.exists(tst.expected_record_path(
                    os.path.join(fx.repo, ".git"), fx.state_path)))
                self.assertFalse(os.path.exists(
                    os.path.join(fx.repo, ".git", "vibe-check")))
                paths_after, facts_after = tst._git_dir_snapshot(fx.repo)
                self.assertEqual(paths_after, paths_before)
                self.assertEqual(facts_after, facts_before)

    def test_repro_999_27_candidate_confirm_once(self):
        fx = tst.ScopeRepo(self, "head")
        saved = self._unconfirmed(fx.repo, fx.state_path, fx.saved)
        conf = run_step_fence(
            CONFIRM_CALL, {CHOICE_PH: "saved", SAVED_PH: saved,
                           MODE_PH: "default", PHASE_START_PH: ""},
            fx.repo, fx.state_path)
        self.assertEqual(conf.returncode, 0, conf.stderr)
        self.assertEqual(conf.stdout, tst.CONFIRMED % saved)
        self.assertEqual(bind(fx.repo, fx.state_path),
                         (0, tst.TRUSTED % saved))

    def _no_wider(self, mode):
        repo, state_path, saved = main_only_repo(self)
        saved = self._unconfirmed(repo, state_path, saved)
        subs = {SAVED_PH: saved, MODE_PH: mode, PHASE_START_PH: ""}
        wider = run_step_fence(WIDER_CALL, subs, repo, state_path)
        self.assertEqual(wider.returncode, 0, wider.stderr)
        self.assertEqual(printed(wider.stdout, "WIDER_START"), "")
        self.assertEqual(printed(wider.stdout, "WIDER_LABEL"), "none")
        conf = run_step_fence(CONFIRM_CALL, dict(subs, **{CHOICE_PH: "wider"}),
                              repo, state_path)
        self.assertEqual(conf.returncode, 1, conf.stdout)
        self.assertEqual(_lines(conf.stdout, "LAST_REVIEWED_SHA"), [])
        self.assertEqual(conf.stderr.strip().splitlines()[-1], BOUND_HALT)
        conf = run_step_fence(CONFIRM_CALL, dict(subs, **{CHOICE_PH: "saved"}),
                              repo, state_path)
        self.assertEqual(conf.returncode, 0, conf.stderr)
        self.assertEqual(conf.stdout, tst.CONFIRMED % saved)

    def test_no_wider_default_on_main(self):
        self._no_wider("default")

    def test_no_wider_gsd_empty_phase_start_on_main(self):
        self._no_wider("gsd")

    def test_range_line_stop_fence_prints_one_stop_line(self):
        fx = tst.ScopeRepo(self, "head")
        proc = run_step_fence(
            STOP_CALL, {MODE_PH: "default", PASS_PH: "2",
                        BASIS_PH: "trusted", BASE_PH: fx.saved},
            fx.repo, fx.state_path)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, "")
        self.assertEqual(proc.stdout,
                         "STOP_LINE=No new changes since pass 1 (compared "
                         "%s..%s + uncommitted changes).\n"
                         % (fx.saved[:7], fx.head[:7]))


# --------------------------------------------------------------------------- #
# The new bind against the literal 2.15.0 bind fence: what may differ, and
# what must stay byte for byte.
# --------------------------------------------------------------------------- #
RAW_STATE_CASES = (("invalid JSON", b"not json"),
                   ("empty object", b"{}"),
                   ("empty passes", b'{"passes": []}'))
# The only cases where the new bind may (and must) differ from 2.15.0.
LISTED_DIFFERENCES = ("trusted resume", "no private copy",
                      "missing state file")


def _triple(proc):
    return (proc.returncode, proc.stdout, proc.stderr)


def bind_differences(case, new_vc_root):
    """Old literal d5acc19 bind fence vs the current one (VC_ROOT at
    `new_vc_root`), same repo, state and env. Returns every problem: an
    unlisted case that differs, or a listed case that does not differ the
    named way. [] when only the listed differences exist."""
    old_root, old_fence, old_collect = tst.materialize_v215_review(case)
    if FINALIZE_REF not in old_fence:
        return ["the 2.15.0 bind fence has no %r" % FINALIZE_REF]
    new_fence_text = {m: bind_fence_text(m) for m in ("0", "1")}
    problems = []

    def both(repo, state_path, mode="0", env_extra=None):
        old = run_fence(old_fence.replace(FINALIZE_REF, '"%s"' % mode), repo,
                        state_path, old_root, env_extra)
        new = run_fence(new_fence_text[mode], repo, state_path, new_vc_root,
                        env_extra)
        return _triple(old), _triple(new)

    fx = tst.ScopeRepo(case, "head")  # no private copy is ever written here
    store = os.path.join(fx.repo, ".git", "vibe-check")

    def same(name, old, new):
        if old != new:
            problems.append("%s: old %r != new %r" % (name, old, new))

    # MUST NOT DIFFER: CR-01 bad values (and nothing they carry runs).
    for head in tst.BAD_HEADS:
        marker = tst._temp_dir(case, "scope-marker-")
        path = tdr._write_state(tst._temp_dir(case, "scope-bad-"), head)
        old, new = both(fx.repo, path, env_extra={"T": marker})
        same("bad head_sha %r" % (head,), old, new)
        if os.path.exists(os.path.join(marker, "pwned")):
            problems.append("bad head_sha %r: the payload ran" % (head,))
    # MUST NOT DIFFER: the refusal reasons, from raw state-file text.
    for name, data in RAW_STATE_CASES:
        path = os.path.join(tst._temp_dir(case, "scope-raw-"), "state.json")
        with open(path, "wb") as fh:
            fh.write(data)
        old, new = both(fx.repo, path)
        same(name, old, new)
    # MUST NOT DIFFER: Finalize binds nothing and runs nothing.
    for label, head in (("finalize valid sha", fx.saved),
                        ("finalize HEAD", "HEAD"),
                        ("finalize injection payload",
                         tdr.INJECTION_PAYLOAD)):
        marker = tst._temp_dir(case, "scope-marker-")
        path = tdr._write_state(tst._temp_dir(case, "scope-fin-"), head)
        old, new = both(fx.repo, path, mode="1", env_extra={"T": marker})
        same(label, old, new)
        if new != (0, "", ""):
            problems.append("%s: new side printed or failed: %r"
                            % (label, new))
        if os.path.exists(store):
            problems.append("%s: the new side created the store" % label)
        if os.path.exists(os.path.join(marker, "pwned")):
            problems.append("%s: the payload ran" % label)

    # LISTED: no private copy. 2.15.0 binds the crafted commit; now unconfirmed.
    old, new = both(fx.repo, fx.state_path)
    if old == new:
        problems.append("no private copy: did not differ")
    if old != (0, "LAST_REVIEWED_SHA=%s\n" % fx.saved, ""):
        problems.append("no private copy: old side %r" % (old,))
    if new != (0, tst.UNCONFIRMED % (fx.saved, "no-record"), ""):
        problems.append("no private copy: new side %r" % (new,))

    # LISTED: missing state file. Same exit and halt line; the line before
    # it (the shell's redirect error vs the helper's reason) differs.
    absent = os.path.join(tst._temp_dir(case, "scope-absent-"), "absent.json")
    old, new = both(fx.repo, absent)
    old_err, new_err = old[2].strip().splitlines(), new[2].strip().splitlines()
    if old == new:
        problems.append("missing state file: did not differ")
    if (old[0], old[1]) != (new[0], new[1]) or old[0] != 1:
        problems.append("missing state file: exit or stdout differ: %r %r"
                        % (old, new))
    if not old_err or not new_err or old_err[-1] != new_err[-1] \
            or new_err[-1] != tst.OLD_HEAD_SHA_HALT:
        problems.append("missing state file: halt lines differ: %r %r"
                        % (old_err, new_err))
    elif old_err[:-1] == new_err[:-1]:
        problems.append("missing state file: earlier stderr lines equal")

    # LISTED: trusted resume. Same first line and range; one more line.
    tr = tst.ScopeRepo(case, "head")
    if tst.cli_record(tr.repo, tr.state_path)[1] != tst.RECORD_WRITTEN:
        problems.append("trusted resume: record not written")
    old, new = both(tr.repo, tr.state_path)
    if old == new:
        problems.append("trusted resume: did not differ")
    if new != (old[0], old[1] + "SCOPE_BASIS=trusted\n", old[2]) \
            or old[0] != 0:
        problems.append("trusted resume: new %r is not old %r plus the "
                        "basis line" % (new, old))
    else:
        sha = printed(old[1], "LAST_REVIEWED_SHA")
        if printed(new[1], "LAST_REVIEWED_SHA") != sha:
            problems.append("trusted resume: first lines differ")
        old_r = tst.old_ranges(case, old_root, old_collect, tr.repo, sha)
        if incremental_ranges(case, tr.repo, sha) != old_r:
            problems.append("trusted resume: ranges differ")
    return problems


class TestOnlyIntendedDifferences67(unittest.TestCase):
    """Both directions: every listed case differs the named way; no
    unlisted case differs."""

    def test_only_intended_differences_from_2_15_0(self):
        self.assertEqual(bind_differences(self, PLUGIN_ROOT), [])

    def test_only_intended_mutant_collapsed_reasons_are_reported(self):
        helper = tst.mutated_helper(self, tst.REASON_COLLAPSE_OLD,
                                    tst.REASON_COLLAPSE_NEW)
        root = os.path.dirname(os.path.dirname(helper))
        problems = bind_differences(self, root)
        for name, _data in RAW_STATE_CASES:
            with self.subTest(case=name):
                self.assertTrue(
                    any(p.startswith(name + ":") for p in problems),
                    problems)


# --------------------------------------------------------------------------- #
# Prose locks on the owner decisions in 05-state.md, each with a mutant.
# --------------------------------------------------------------------------- #
NONINTERACTIVE = "$TURINGMIND_NONINTERACTIVE"
NONINTERACTIVE_NEEDLES = ("no one can be asked", "no reviewer was started",
                          "run the review once interactively",
                          "/vibe-check:review <commit>..HEAD")
PR_RANGE_NEEDLES = ("Steps 3-5 apply to default and GSD modes only",
                    "PR and range modes never use the saved commit",
                    "no prompt")
NO_RECORD_WORDING = ("this review started before vibe-check could confirm "
                     "its starting point")
NOT_ANSWERED = "is treated as Stop: nothing is bound"
NO_WIDER = "No wider start exists"
PROMPT_NEEDLES = (NO_RECORD_WORDING, "Use the saved commit anyway",
                  "Stop — review nothing", "Review from",
                  "before any reviewer starts", NOT_ANSWERED,
                  "Drop the saved option when `SAVED_PRESENT=0`",
                  NO_WIDER, "offers only")
RETIRED_WIDER_TEXT = ("no earlier branch point to widen to",
                      "uncommitted changes only")
UNCONFIRMED_HEAD = "Saved starting point unconfirmed ("
FINALIZE_NO_PROMPT = "never on a `FINALIZE_MODE=1` run"
STOP_LINE_NEEDLES = ("No new changes since pass",
                     "Phase 0 printed `FINALIZE_MODE=0`", "and stop",
                     "`FINALIZE_MODE=1`", "STOP_LINE=")
STEP_TWO = "2. If present: parse it."
STEP_THREE = "\n3. Narrow diff"


def _step_two(text):
    start, end = text.find(STEP_TWO), text.find(STEP_THREE)
    return text[start:end] if 0 <= start < end else ""


def _unconfirmed_section(text):
    region = _step_two(text)
    at = region.find(UNCONFIRMED_HEAD)
    if at < 0:
        return None
    end = region.find("`$CARRYFORWARD = ", at)
    return region[at:end if end >= 0 else len(region)]


def _ask_paragraph(text):
    section = _unconfirmed_section(text)
    if section is None:
        return None
    for para in section.split("\n\n"):
        if "AskUserQuestion" in para and NONINTERACTIVE not in para:
            return para
    return None


def noninteractive_stop_holds(text):
    """D-11: problems with the non-interactive stop ([] when it holds)."""
    paras = _step_two(text).split("\n\n")
    hits = [i for i, p in enumerate(paras) if NONINTERACTIVE in p]
    if len(hits) != 1:
        return ["expected one step-2 paragraph naming %s, found %d"
                % (NONINTERACTIVE, len(hits))]
    problems = []
    para = paras[hits[0]]
    for needle in NONINTERACTIVE_NEEDLES:
        if needle not in para:
            problems.append("the non-interactive stop lacks %r" % needle)
    asks = [i for i, p in enumerate(paras)
            if "AskUserQuestion" in p and i != hits[0]]
    if not asks or asks[0] < hits[0]:
        problems.append("the non-interactive stop is not before the "
                        "question")
    return problems


def pr_range_not_narrowed_holds(text):
    """D-12: problems with the PR / range paragraph ([] when it holds)."""
    problems = []
    paras = [p for p in text.split("\n\n") if PR_RANGE_NEEDLES[0] in p]
    if len(paras) != 1:
        return ["expected one paragraph holding %r, found %d"
                % (PR_RANGE_NEEDLES[0], len(paras))]
    for needle in PR_RANGE_NEEDLES:
        if needle not in paras[0]:
            problems.append("the PR / range paragraph lacks %r" % needle)
    at = text.index(paras[0])
    start, end = text.find(STEP_TWO), text.find(STEP_THREE)
    if not 0 <= start < at < end:
        problems.append("the PR / range paragraph is not between step 2 and "
                        "step 3")
    stops = [ln for ln in text.split("\n") if "No new changes since pass" in ln]
    if len(stops) != 1 or not stops[0].startswith("4. "):
        problems.append("'No new changes since pass' is not on step 4 alone")
    return problems


def prompt_holds(text):
    """D-04 / D-08 / D-11 / D-13: problems with the owner question."""
    para = _ask_paragraph(text)
    if para is None:
        return ["no AskUserQuestion paragraph in the unconfirmed section"]
    problems = ["the question lacks %r" % n for n in PROMPT_NEEDLES
                if n not in para]
    problems += ["05-state.md holds the retired text %r" % r
                 for r in RETIRED_WIDER_TEXT if r in text]
    return problems


def finalize_no_prompt_holds(text):
    """D-07: problems with the Finalize exemption."""
    problems = []
    section = _unconfirmed_section(text)
    if section is None or FINALIZE_NO_PROMPT not in section:
        problems.append("the unconfirmed section does not exempt Finalize")
    fence = tdr._fence_holding(text, BIND_CALL)
    lines = [ln.strip() for ln in (fence or "").split("\n")]
    if FINALIZE_ARM_IF not in lines or \
            lines.index(FINALIZE_ARM_IF) + 1 >= len(lines) or \
            lines[lines.index(FINALIZE_ARM_IF) + 1] != FINALIZE_ARM:
        problems.append("the bind fence's Finalize arm is not the bare `:`")
    return problems


def stop_line_holds(text):
    """D-09: problems with step 4's stop line."""
    lines = [ln for ln in text.split("\n") if ln.startswith("4. ")]
    if len(lines) != 1:
        return ["expected one step-4 line, found %d" % len(lines)]
    problems = ["step 4 lacks %r" % n for n in STOP_LINE_NEEDLES
                if n not in lines[0]]
    start = text.index(lines[0])
    end = text.find("\n5. ", start)
    block = text[start:end if end >= 0 else len(text)]
    if tdr._fence_holding(block, STOP_CALL) is None:
        problems.append("step 4 has no stop-line fence")
    return problems


class StateProseLocks(unittest.TestCase):

    def setUp(self):
        self.text = _read(STATE_MD)

    def _drop(self, needle):
        self.assertIn(needle, self.text)
        return self.text.replace(needle, "")

    def test_noninteractive_stop_holds(self):
        self.assertEqual(noninteractive_stop_holds(self.text), [])

    def test_noninteractive_stop_mutant(self):
        self.assertNotEqual(noninteractive_stop_holds(
            self._drop("no one can be asked")), [])

    def test_pr_range_not_narrowed_holds(self):
        self.assertEqual(pr_range_not_narrowed_holds(self.text), [])

    def test_pr_range_not_narrowed_mutant(self):
        self.assertNotEqual(pr_range_not_narrowed_holds(
            self._drop(PR_RANGE_NEEDLES[0])), [])

    def test_prompt_holds_no_record_wording(self):
        self.assertEqual(prompt_holds(self.text), [])

    def test_prompt_mutant_no_record_wording(self):
        self.assertNotEqual(prompt_holds(self._drop(NO_RECORD_WORDING)), [])

    def test_prompt_mutant_options(self):
        for needle in ("Use the saved commit anyway", "Stop — review nothing",
                       "Review from"):
            with self.subTest(needle=needle):
                self.assertNotEqual(prompt_holds(self._drop(needle)), [])

    def test_prompt_no_wider_mutant_sentence_removed(self):
        self.assertNotEqual(prompt_holds(self._drop(NO_WIDER)), [])

    def test_prompt_no_wider_mutant_retired_text_inserted(self):
        self.assertEqual(prompt_holds(self.text), [])
        self.assertIn(NO_WIDER, self.text)
        mutant = self.text.replace(
            NO_WIDER, NO_WIDER + " (no earlier branch point to widen to)", 1)
        self.assertNotEqual(prompt_holds(mutant), [])

    def test_prompt_not_answered_mutant(self):
        self.assertNotEqual(prompt_holds(self._drop(NOT_ANSWERED)), [])

    def test_finalize_no_prompt_holds(self):
        self.assertEqual(finalize_no_prompt_holds(self.text), [])

    def test_finalize_no_prompt_mutant(self):
        self.assertNotEqual(finalize_no_prompt_holds(
            self._drop(FINALIZE_NO_PROMPT)), [])

    def test_finalize_no_prompt_mutant_arm_runs_the_check(self):
        self.assertNotEqual(finalize_no_prompt_holds(
            self._drop(FINALIZE_ARM)), [])

    def test_range_line_stop_holds(self):
        self.assertEqual(stop_line_holds(self.text), [])

    def test_range_line_stop_mutant(self):
        self.assertNotEqual(stop_line_holds(self._drop("STOP_LINE=")), [])

    def test_range_line_stop_mutant_fence_removed(self):
        self.assertNotEqual(stop_line_holds(self._drop(STOP_CALL)), [])



# --------------------------------------------------------------------------- #
# Phase 4: every report states the effective range. The fence is read from
# 40-render.md and run in a fresh shell with each route's arguments.
# --------------------------------------------------------------------------- #
RENDER_MD = os.path.join(PLUGIN_ROOT, "phases", "review", "40-render.md")
OUTPUT_FORMAT_MD = os.path.join(PLUGIN_ROOT, "templates", "output-format.md")
RANGE_CALL = 'scope_trust.py" range-line --root'
RANGE_ARGS_PH = ('--mode "<default|gsd|range|pr|all>" --pass "<pass-number>" '
                 '--basis "<scope-basis>" --base "<effective-base-sha>"')
RENDER_HEAD = "**Effective range line (every report, pass 1 included).**"
HEADER_ANCHOR = "Per `templates/output-format.md`:"
ZERO_ANCHOR = "If zero findings after filtering:"
ZERO_FIRST = "✅ No significant issues found."
RANGE_TOKEN = "{{RANGE_LINE}}"
TEMPLATE_TOKEN = "{{range_line}}"
RENDER_NEEDLES = ("pass 1 included", "printed after `RANGE_LINE=`",
                  "printed after `SCOPE_BASIS=`", "inert display text",
                  "printed after `DIFF_RANGE=`",
                  "Reviewed: range could not be read")
ROUTE_ROWS = ("| default, pass 1 |", "| GSD, pass 1 |",
              "| default or GSD, pass >= 2 |", "| range |", "| PR |",
              "| `--all` |")


def _code_block_after(text, anchor):
    """Lines of the first ``` block after `anchor` (None if absent)."""
    at = text.find(anchor)
    if at < 0:
        return None
    start = text.find("```", at)
    if start < 0:
        return None
    start = text.index("\n", start) + 1
    end = text.find("```", start)
    return text[start:end].split("\n") if end >= 0 else None


def _next_nonblank_after(lines, index):
    """The line after lines[index], one blank line allowed between."""
    rest = lines[index + 1:index + 3]
    if rest and rest[0] == "":
        rest = rest[1:]
    return rest[0] if rest else None


def render_holds(render_text, template_text):
    """D-09 / D-10 / D-12: problems with the range line's placement ([] when
    it holds)."""
    problems = []
    if render_text.count(RANGE_CALL) != 1:
        problems.append("expected one range-line call in 40-render.md, "
                        "found %d" % render_text.count(RANGE_CALL))
    header = render_text.find(HEADER_ANCHOR)
    if header < 0:
        problems.append("40-render.md lost the report header template")
    if RANGE_CALL in render_text:
        fence = tdr._fence_holding(render_text, RANGE_CALL)
        if fence is None:
            problems.append("the range-line call is not in a bash fence")
        elif RANGE_ARGS_PH not in fence:
            problems.append("the range-line fence lost its placeholders")
        if header >= 0 and render_text.index(RANGE_CALL) > header:
            problems.append("the range-line fence is not before the header "
                            "template")
    head_at = render_text.find(RENDER_HEAD)
    if head_at < 0 or (header >= 0 and head_at > header):
        problems.append("the range-line paragraph is missing or after the "
                        "header template")
    else:
        para = render_text[head_at:header if header >= 0 else None]
        problems += ["the range-line paragraph lacks %r" % n
                     for n in RENDER_NEEDLES + ROUTE_ROWS if n not in para]
    lines = _code_block_after(render_text, HEADER_ANCHOR) or []
    summary = [i for i, ln in enumerate(lines)
               if ln.startswith("**Summary:**")]
    if len(summary) != 1 or \
            _next_nonblank_after(lines, summary[0]) != RANGE_TOKEN:
        problems.append("the header template has no %s under the Summary "
                        "line" % RANGE_TOKEN)
    zero = _code_block_after(render_text, ZERO_ANCHOR) or []
    if RANGE_TOKEN not in zero or ZERO_FIRST not in zero or \
            zero.index(RANGE_TOKEN) > zero.index(ZERO_FIRST):
        problems.append("the zero-findings block has no %s before %r"
                        % (RANGE_TOKEN, ZERO_FIRST))
    tlines = template_text.split("\n")
    tsummary = [i for i, ln in enumerate(tlines)
                if ln.startswith("**Summary:**")]
    if len(tsummary) != 2:
        problems.append("expected two Summary lines in output-format.md, "
                        "found %d" % len(tsummary))
    for i in tsummary:
        # One blank line between, as in 40-render.md: without it Markdown
        # joins the range line onto the Summary paragraph.
        if tlines[i + 1:i + 3] != ["", TEMPLATE_TOKEN]:
            problems.append("output-format.md line %d has no blank line and "
                            "%s under it" % (i + 1, TEMPLATE_TOKEN))
    return problems


class RenderRangeLine(unittest.TestCase):

    def setUp(self):
        self.render = _read(RENDER_MD)
        self.template = _read(OUTPUT_FORMAT_MD)

    def test_render_lock_holds(self):
        self.assertEqual(render_holds(self.render, self.template), [])

    def test_render_lock_mutant_fence_deleted(self):
        start, end = _fence_span(self.render, RANGE_CALL)
        mutant = self.render[:start] + self.render[end:]
        self.assertNotEqual(render_holds(mutant, self.template), [])

    def test_render_lock_mutant_header_token_deleted(self):
        lines = _code_block_after(self.render, HEADER_ANCHOR)
        self.assertIn(RANGE_TOKEN, lines)
        at = self.render.index(HEADER_ANCHOR)
        token = self.render.index(RANGE_TOKEN + "\n", at)
        mutant = (self.render[:token]
                  + self.render[token + len(RANGE_TOKEN) + 1:])
        self.assertNotEqual(render_holds(mutant, self.template), [])

    def test_render_lock_mutant_zero_findings_token_deleted(self):
        at = self.render.index(ZERO_ANCHOR)
        token = self.render.index(RANGE_TOKEN + "\n", at)
        mutant = (self.render[:token]
                  + self.render[token + len(RANGE_TOKEN) + 1:])
        self.assertNotEqual(render_holds(mutant, self.template), [])

    def test_render_lock_mutant_template_token_deleted(self):
        for nth in (1, 2):
            with self.subTest(nth=nth):
                at = -1
                for _ in range(nth):
                    at = self.template.index(TEMPLATE_TOKEN + "\n", at + 1)
                mutant = (self.template[:at]
                          + self.template[at + len(TEMPLATE_TOKEN) + 1:])
                self.assertNotEqual(render_holds(self.render, mutant), [])

    def test_render_lock_mutant_template_blank_line_dropped(self):
        self.assertEqual(render_holds(self.render, self.template), [])
        for nth in (1, 2):
            with self.subTest(nth=nth):
                at = -1
                for _ in range(nth):
                    at = self.template.index("\n\n" + TEMPLATE_TOKEN + "\n",
                                             at + 1)
                mutant = self.template[:at] + self.template[at + 1:]
                self.assertNotEqual(render_holds(self.render, mutant), [])

    def test_render_lock_mutant_needles(self):
        for needle in RENDER_NEEDLES + ROUTE_ROWS:
            with self.subTest(needle=needle):
                self.assertIn(needle, self.render)
                mutant = self.render.replace(needle, "")
                self.assertNotEqual(render_holds(mutant, self.template), [])

    # -- the fence itself, per route, in a fresh shell ----------------------

    def _run(self, repo, args):
        fence = tdr._fence_holding(self.render, RANGE_CALL)
        self.assertIsNotNone(fence)
        self.assertEqual(fence.count(RANGE_ARGS_PH), 1, fence)
        proc = run_fence(fence.replace(RANGE_ARGS_PH, args), repo.repo,
                         repo.state_path)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, "")
        return proc.stdout

    def _check(self, stdout, diff_range, contains=(), absent=()):
        lines = _lines(stdout, "RANGE_LINE")
        self.assertEqual(len(lines), 1, stdout)
        line = lines[0]
        self.assertTrue(line.startswith("RANGE_LINE=Reviewed: "), line)
        for text in contains:
            self.assertIn(text, line)
        for text in absent:
            self.assertNotIn(text, line)
        diffs = _lines(stdout, "DIFF_RANGE")
        if diff_range:
            self.assertEqual(len(diffs), 1, stdout)
            self.assertRegex(diffs[0],
                             r"^DIFF_RANGE=[0-9a-f]{40}\.\.[0-9a-f]{40}$")
        else:
            self.assertEqual(diffs, [], stdout)
        return line, diffs

    def test_range_line_fence_first_pass_routes(self):
        repo = tst.ScopeRepo(self, "head")
        b0 = repo.base
        head = repo.head
        cases = (
            ("default pass 1", '--mode default --pass 1 --basis first-pass',
             True, ("uncommitted changes on %s" % head[:7], "(pass 1)")),
            ("gsd pass 1", '--mode gsd --pass 1 --basis first-pass --base '
             '"%s"' % b0, True, ("%s..%s" % (b0[:7], head[:7]),
                                 "phase's first commit")),
            ("gsd pass 1 empty", '--mode gsd --pass 1 --basis first-pass '
             '--base ""', True, ("the phase has no commits yet",)),
            ("range", '--mode range --pass 1 --range "%s..HEAD"' % b0,
             False, ("%s..%s" % (b0[:7], head[:7]), "the range you gave")),
            ("pr", "--mode pr --pass 2", False,
             ("the whole pull request", "every change in it")),
            ("all", "--mode all --pass 1", False, ("all tracked files",)),
        )
        for name, args, diff, contains in cases:
            with self.subTest(route=name):
                _, diffs = self._check(self._run(repo, args), diff, contains)
                if name == "default pass 1":
                    self.assertEqual(diffs, ["DIFF_RANGE=%s..%s"
                                             % (head, head)])
                if name == "gsd pass 1":
                    self.assertEqual(diffs, ["DIFF_RANGE=%s..%s" % (b0, head)])

    def test_range_line_fence_resumed_bases(self):
        repo = tst.ScopeRepo(self, "head")
        b0 = repo.base
        head = repo.head
        cases = (
            ("trusted", None, ("since your last review",), ("widened",)),
            ("confirmed", None, ("confirmed by you",), ("widened",)),
            ("widened", "branch-point", ("widened: ", "branch point"), ()),
            ("widened", "phase-start", ("widened: ", "phase's first"), ()),
            ("chosen", "branch-point", ("you chose", "branch point"),
             ("widened",)),
            ("chosen", "phase-start", ("you chose", "phase's first"),
             ("widened",)),
        )
        for mode in ("default", "gsd"):
            for basis, label, contains, absent in cases:
                args = ('--mode %s --pass 2 --basis "%s" --base "%s"'
                        % (mode, basis, b0))
                if label is not None:
                    args += ' --wider-label "%s"' % label
                with self.subTest(mode=mode, basis=basis, label=label):
                    _, diffs = self._check(
                        self._run(repo, args), True,
                        ("%s..%s + uncommitted changes" % (b0[:7], head[:7]),
                         "pass 2") + contains, absent)
                    self.assertEqual(diffs, ["DIFF_RANGE=%s..%s"
                                             % (b0, head)])



# --------------------------------------------------------------------------- #
# Phase 4.5: the persisted pass names the range it reviewed, in the existing
# diff_range key (no schema change).
# --------------------------------------------------------------------------- #
PHASE_BASE = "a2f86b71"
PERSIST_REL = "plugins/vibe-check/phases/review/45-persist.md"
SCHEMA_REL = "plugins/vibe-check/scripts/fixtures/future-schema.json"
DIFF_RANGE_ROW = "| `diff_range` |"
MODE_ROW = "| `mode` |"
DIFF_RANGE_NEEDLES = ("printed after `DIFF_RANGE=`",
                      "`pr:` followed by the literal printed after `PR_REF=`",
                      "printed after `RANGE=`")
NOTHING_ELSE = "Nothing else goes into the pass entry"
STATE_SHAPE_PY = os.path.join(SCRIPTS_DIR, "state_shape.py")


def _at_phase_base(rel):
    proc = subprocess.run(["git", "show", "%s:%s" % (PHASE_BASE, rel)],
                          cwd=SCRIPTS_DIR, env=tst.clean_env(),
                          stdin=subprocess.DEVNULL, capture_output=True,
                          timeout=TIMEOUT)
    if proc.returncode != 0:
        raise AssertionError("cannot read %s at %s (needs full history)"
                             % (rel, PHASE_BASE))
    return proc.stdout.decode("utf-8")


PHASE68_PURPOSE = (" v2.16 Phase 68 (D-04) added the optional root key `target` "
                   "(`{kind, value}`: the review that owns the saved progress), "
                   "written only by `scope_bind.py target-stamp`; a state "
                   "without it stays valid and no state is migrated; rollback "
                   "per `_rollback.phase68_added`.")
PHASE68_PROCEDURE = (" For a state written by 2.16 or later, also remove the root "
                     "key listed in `phase68_added` from the root object (a "
                     "dropped target only means the next review of that scope "
                     "archives the file and starts at pass 1, or adopts it when "
                     "it is a GSD phase file).")


def schema_minus_phase68(schema):
    """The future schema with exactly the recorded Phase 68 addition (root
    `target`, `_rollback.phase68_added` and its two sentences) removed."""
    out = json.loads(json.dumps(schema))
    if out.get("root_optional", [])[-1:] == ["target"]:
        out["root_optional"] = out["root_optional"][:-1]
    rollback = out.get("_rollback", {})
    if rollback.get("phase68_added") == {"root": ["target"]}:
        del rollback["phase68_added"]
    for holder, key, text in ((out, "_purpose", PHASE68_PURPOSE),
                              (rollback, "procedure", PHASE68_PROCEDURE)):
        value = holder.get(key, "")
        if value.endswith(text):
            holder[key] = value[:-len(text)]
    return out


def _pass_entry_block(text):
    start = text.find("````json\n{\n  \"pass_number\"")
    end = text.find("````", start + 4) if start >= 0 else -1
    return text[start:end] if 0 <= start < end else None


def diff_range_holds(text, base_text):
    """Problems with the diff_range value rule ([] when it holds)."""
    problems = []
    lines = text.split("\n")
    rows = [i for i, ln in enumerate(lines) if ln.startswith(DIFF_RANGE_ROW)]
    if len(rows) != 1:
        return ["expected one diff_range row in Field values, found %d"
                % len(rows)]
    row = lines[rows[0]]
    problems += ["the diff_range row lacks %r" % n
                 for n in DIFF_RANGE_NEEDLES if n not in row]
    if rows[0] == 0 or not lines[rows[0] - 1].startswith(MODE_ROW):
        problems.append("the diff_range row is not directly after the mode "
                        "row")
    block = _pass_entry_block(text)
    if block is None or block != _pass_entry_block(base_text):
        problems.append("the pass-entry JSON block changed")
    if text.count(NOTHING_ELSE) != 1:
        problems.append("expected %r once" % NOTHING_ELSE)
    return problems


class PersistDiffRange(unittest.TestCase):

    def setUp(self):
        self.text = _read(PERSIST_MD)
        self.base_text = _at_phase_base(PERSIST_REL)

    def test_diff_range_lock_holds(self):
        self.assertEqual(diff_range_holds(self.text, self.base_text), [])

    def test_diff_range_mutant_row_deleted(self):
        lines = self.text.split("\n")
        rows = [ln for ln in lines if ln.startswith(DIFF_RANGE_ROW)]
        self.assertEqual(len(rows), 1)
        mutant = "\n".join(ln for ln in lines if ln != rows[0])
        self.assertNotEqual(diff_range_holds(mutant, self.base_text), [])

    def test_diff_range_mutant_needles(self):
        for needle in DIFF_RANGE_NEEDLES + (NOTHING_ELSE,):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.text)
                mutant = self.text.replace(needle, "")
                self.assertNotEqual(diff_range_holds(mutant, self.base_text),
                                    [])

    def test_diff_range_mutant_new_pass_key(self):
        block = _pass_entry_block(self.text)
        self.assertIsNotNone(block)
        mutant = self.text.replace(
            block, block.replace('  "agents_run"',
                                 '  "range_reason": "<why>",\n  "agents_run"'))
        self.assertNotEqual(diff_range_holds(mutant, self.base_text), [])

    def test_diff_range_schema_unchanged(self):
        """The effective range lives in the existing pass key: no schema
        change. The one later schema change is v2.16 Phase 68's root
        `target` (D-04); after removing exactly that recorded addition, the
        schema equals the phase base."""
        with open(os.path.join(SCRIPTS_DIR, "fixtures", "future-schema.json"),
                  encoding="utf-8") as fh:
            now = json.loads(fh.read())
        base = json.loads(_at_phase_base(SCHEMA_REL))
        self.assertEqual(schema_minus_phase68(now), base)

    def test_diff_range_schema_lock_trips(self):
        base = json.loads(_at_phase_base(SCHEMA_REL))
        with open(os.path.join(SCRIPTS_DIR, "fixtures", "future-schema.json"),
                  encoding="utf-8") as fh:
            now = json.loads(fh.read())
        mutants = (
            dict(now, pass_optional=now["pass_optional"] + ["range_reason"]),
            dict(now, root_optional=now["root_optional"] + ["owner"]),
            dict(now, _rollback=dict(now["_rollback"], extra={"pass": ["x"]})),
            dict(now, _purpose=now["_purpose"] + " More."),
        )
        for mutant in mutants:
            with self.subTest(mutant=sorted(k for k in mutant
                                            if mutant[k] != now.get(k))):
                self.assertNotEqual(schema_minus_phase68(mutant), base)

    def test_diff_range_shape_passes_future_schema(self):
        sha_a, sha_b = "a" * 40, "b" * 40
        state = tss.make_state(passes=[tss.make_pass(
            diff_range="%s..%s" % (sha_a, sha_b))])
        fd, path = tempfile.mkstemp(suffix=".json")
        self.addCleanup(os.unlink, path)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(state, fh)
        proc = subprocess.run([sys.executable, STATE_SHAPE_PY, path,
                               "--schema", "future"], capture_output=True,
                              text=True, timeout=TIMEOUT)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr.strip(), "")


if __name__ == "__main__":
    unittest.main()

"""prhead.py and the PR-head fence of 00-scope.md (rulings PR-CARRY-FIX and
PR-CARRY-SCOPE, 71-10).

The owner's rulings: on a PR review, "verify local HEAD matches the resolved
PR head commit before carry processing, state changes, or reviewers. If it
differs—or verification fails—stop with clear checkout guidance using the
resolved PR identity, including fork cases. Preserve saved findings
unchanged." The check runs on EVERY PR review pass (pass 1 included);
`--finalize` is unchanged. "Describe this as requiring the PR-head commit;
saved progress remains tied to the current branch."

WHAT IS PROVEN HERE.

  Helper          match prints `PR_HEAD_CHECK=match`; a different head, an
                  empty / short / upper-case / non-hex head and a failing
                  `git rev-parse` each exit 1 with one `Review halted`
                  paragraph naming the PR (number or fork identity), the
                  short commit ids when known and `gh pr checkout "<ref>"`;
                  a bad --ref or --target exits 2 before any git command
                  runs (recording git shim).
  Mutants         a helper that skips the head validation, or compares the
                  short ids only, trips a Helper lock.
  Fence           the exact 00-scope.md PR-head fence under bash and zsh with
                  a fake `gh`: a mismatched head stops before the snapshot
                  (no `REVIEWED_SNAPSHOT=` line); a matching head prints both
                  lines; `gh` failing or printing garbage stops; the helper
                  removed and an empty `$VC_ROOT` stop.
  Reproduced      the live PR-CARRY inputs (fixtures/prcarry/): from `main`
                  the fence stops on pass 1 (no state) and on pass 2 (state
                  present) with the state file byte-identical; from the PR
                  head it passes, and the carried finding is `persisted` by
                  score.py — where the same envelope read from `main` reports
                  it fixed (the loss the stop prevents).
  Prose           the check runs in the fence skipped on `--finalize`, after
                  PR_HEAD is bound and before `worktree_snap.py take`, with
                  `|| exit 1`; no other instruction fence calls prhead.py;
                  the prose says to STOP on a non-zero exit (with mutants).
"""

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import gitfixture  # noqa: E402  (temp repos with isolated git config)
import test_cross_call_vars as tccv  # noqa: E402  (fence extraction)

PLUGIN_ROOT = tccv.PLUGIN_ROOT
PRHEAD = os.path.join(SCRIPTS_DIR, "prhead.py")
SCORE = os.path.join(SCRIPTS_DIR, "score.py")
FIXTURES = os.path.join(SCRIPTS_DIR, "fixtures", "prcarry")
CALL_TIMEOUT = 60
BASH = "/bin/bash"
ZSH = "/bin/zsh"
SHELLS = (BASH, ZSH)

SCOPE_MD = "phases/review/00-scope.md"
FENCE_NEEDLE = '"$VC_ROOT/scripts/prhead.py"'
CHECK_CALL = ('python3 -E -s "$VC_ROOT/scripts/prhead.py" --root "$GREPO" '
              '--pr-head "$PR_HEAD" --ref "<pr-ref>" --target "<pr-target>" '
              '|| exit 1')
TAKE_CALL = ('python3 -E -s "$VC_ROOT/scripts/worktree_snap.py" take '
             '--root "$GREPO" --pr-head "$PR_HEAD"')
PR_HEAD_BIND = ('PR_HEAD=$(gh pr view "<pr-ref>" --json headRefOid '
                '--jq .headRefOid) || PR_HEAD=')
MATCH_LINE = "PR_HEAD_CHECK=match"
HALTED = "Review halted"
UNREADABLE = "could not read the head commit"

FAKE_GH = """#!/bin/sh
# Stand-in for `gh` (no network): `pr view` prints $FAKE_PR_DIR/head, or
# fails when that file is absent.
case "$1 $2" in
  "pr view") [ -f "$FAKE_PR_DIR/head" ] || exit 1; cat "$FAKE_PR_DIR/head" ;;
  *) exit 2 ;;
esac
"""


def _temp_dir(case, prefix):
    tmp = tempfile.mkdtemp(prefix=prefix)
    case.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
    return os.path.realpath(tmp)


def clean_env(extra=None):
    """os.environ with the developer's git config off and no inherited
    `GIT_*` or `PYTHON*` variable."""
    env = gitfixture.helper_env()
    for key in list(env):
        if key.startswith("PYTHON") or (
                key.startswith("GIT_") and key not in ("GIT_CONFIG_GLOBAL",
                                                       "GIT_CONFIG_NOSYSTEM")):
            del env[key]
    env.update(extra or {})
    return env


def _sh_quote(text):
    return "'" + text.replace("'", "'\\''") + "'"


def _executable(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP
             | stat.S_IXOTH)


class GitShim(object):
    """A recording `git` first on PATH: it logs each call, then execs the
    real git."""

    def __init__(self, case):
        real = shutil.which("git", path=clean_env().get("PATH"))
        if not real:
            raise AssertionError("no git on PATH")
        self.dir = _temp_dir(case, "prhead-git-shim-")
        self.log = os.path.join(self.dir, "calls.log")
        _executable(os.path.join(self.dir, "git"),
                    "#!/bin/sh\nprintf '%%s\\n' \"$*\" >> %s\nexec %s \"$@\"\n"
                    % (_sh_quote(self.log), _sh_quote(real)))

    def path(self, rest):
        return self.dir + os.pathsep + rest

    def calls(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log, encoding="utf-8") as fh:
            return [l for l in fh.read().splitlines() if l]


def make_pr_repo(case):
    """A repo whose `main` holds notes.py as local main had it in the live
    run, and whose branch `pr` adds the PR head's notes.py on top.
    -> (repo, main_sha, pr_sha)."""
    base = _temp_dir(case, "prhead-")
    repo = gitfixture.make_repo(base)
    with open(os.path.join(FIXTURES, "notes-main.txt"), encoding="utf-8") as fh:
        gitfixture.write(repo, "notes.py", fh.read())
    gitfixture.git(repo, "add", "-A")
    gitfixture.git(repo, "commit", "-qm", "main")
    main_sha = gitfixture.git(repo, "rev-parse", "HEAD").stdout.strip()
    gitfixture.git(repo, "checkout", "-qb", "pr")
    with open(os.path.join(FIXTURES, "notes-prhead.txt"),
              encoding="utf-8") as fh:
        gitfixture.write(repo, "notes.py", fh.read())
    gitfixture.git(repo, "commit", "-qam", "pr head")
    pr_sha = gitfixture.git(repo, "rev-parse", "HEAD").stdout.strip()
    gitfixture.git(repo, "checkout", "-q", "main")
    return repo, main_sha, pr_sha


def run_helper(argv, cwd, env=None):
    proc = subprocess.run([sys.executable, "-E", "-s", PRHEAD] + list(argv),
                          cwd=cwd, env=env or clean_env(),
                          stdin=subprocess.DEVNULL, capture_output=True,
                          timeout=CALL_TIMEOUT)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


def run_source(source, argv, cwd):
    """Run a (mutated) copy of prhead.py placed next to its siblings."""
    fd, path = tempfile.mkstemp(prefix="prhead_mutant_", suffix=".py",
                                dir=SCRIPTS_DIR)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(source)
        proc = subprocess.run([sys.executable, "-E", "-s", path] + argv,
                              cwd=cwd, env=clean_env(),
                              stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=CALL_TIMEOUT)
    finally:
        os.remove(path)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


def args(root, head, ref="1", target="1"):
    return ["--root", root, "--pr-head", head, "--ref", ref,
            "--target", target]


# --- Helper ---------------------------------------------------------------

def helper_problems(run, repo, main_sha, pr_sha):
    """Every way `run(argv, cwd) -> (rc, out, err)` departs from the pinned
    behaviour; [] when it holds. Shared by Helper and Mutants."""
    problems = []
    gitfixture.git(repo, "checkout", "-q", "main")
    rc, out, err = run(args(repo, main_sha), repo)
    if (rc, out.strip()) != (0, MATCH_LINE):
        problems.append("match: %r %r %r" % (rc, out, err))
    for label, head in (("different", pr_sha), ("empty", ""),
                        ("short", main_sha[:12]), ("prefix", main_sha[:39]),
                        ("upper", main_sha.upper()),
                        ("garbage", "not a sha"),
                        ("sha256-length", main_sha + "0" * 24),
                        ("injection", "$(touch X)" + main_sha[:30])):
        rc, out, err = run(args(repo, head), repo)
        if rc != 1 or out or HALTED not in err:
            problems.append("%s: %r %r %r" % (label, rc, out, err))
        # Only a well-formed head can be compared; anything else is reported
        # as unreadable, never as a different commit.
        unreadable = label not in ("different", "sha256-length")
        if unreadable != (UNREADABLE in err):
            problems.append("%s: wrong reason %r" % (label, err))
    return problems


class Helper(unittest.TestCase):

    def setUp(self):
        self.repo, self.main_sha, self.pr_sha = make_pr_repo(self)

    def test_pinned_answers(self):
        self.assertEqual(helper_problems(run_helper, self.repo, self.main_sha,
                                         self.pr_sha), [])

    def test_mismatch_message_names_pr_ids_and_way_forward(self):
        rc, out, err = run_helper(args(self.repo, self.pr_sha), self.repo)
        self.assertEqual((rc, out), (1, ""))
        self.assertEqual(err.count(HALTED), 1, err)
        self.assertIn("PR #1", err)
        self.assertIn(self.main_sha[:12], err)
        self.assertIn(self.pr_sha[:12], err)
        self.assertIn('gh pr checkout "1"', err)
        self.assertIn("fork", err)
        self.assertIn("head commit", err)
        self.assertIn("Nothing was reviewed or written", err)
        self.assertIn("saved review progress is unchanged", err)
        # Owner wording: the requirement is the head COMMIT, not a branch.
        for wrong in ("PR's branch", "pull request's branch", "PR branch"):
            self.assertNotIn(wrong, err)
        self.assertIn("tied to the branch", err)

    def test_fork_identity_named(self):
        ref = "https://github.com/parent/repo/pull/7"
        target = "github.com/parent/repo#7"
        rc, out, err = run_helper(args(self.repo, self.pr_sha, ref, target),
                                  self.repo)
        self.assertEqual(rc, 1, err)
        self.assertIn("PR github.com/parent/repo#7", err)
        self.assertIn('gh pr checkout "%s"' % ref, err)

    def test_unverifiable_head_says_so(self):
        rc, out, err = run_helper(args(self.repo, ""), self.repo)
        self.assertEqual((rc, out), (1, ""))
        self.assertIn("could not read the head commit", err)
        self.assertIn('gh pr checkout "1"', err)
        self.assertIn("saved review progress is unchanged", err)

    def test_git_failure_is_unverifiable(self):
        outside = _temp_dir(self, "prhead-norepo-")
        rc, out, err = run_helper(args(outside, self.main_sha), outside)
        self.assertEqual((rc, out), (1, ""), err)
        self.assertIn(HALTED, err)
        self.assertIn("could not read this checkout's commit", err)
        self.assertNotIn("Traceback", err)

    def test_bad_ref_or_target_refused_before_git(self):
        shim = GitShim(self)
        env = clean_env({"PATH": shim.path(clean_env().get("PATH", ""))})
        for ref, target in (("1; rm -rf x", "1"), ("1", "$(id)"),
                            ("-1", "1"), ("1", ""), ("", "1"),
                            ("https://github.com/o/r/pull/1/files", "1")):
            with self.subTest(ref=ref, target=target):
                rc, out, err = run_helper(
                    args(self.repo, self.main_sha, ref, target), self.repo,
                    env)
                self.assertEqual((rc, out), (2, ""), err)
                self.assertNotIn("Traceback", err)
                if ref:
                    self.assertNotIn(ref, err)
        self.assertEqual(shim.calls(), [])


class Mutants(unittest.TestCase):

    def setUp(self):
        self.repo, self.main_sha, self.pr_sha = make_pr_repo(self)
        with open(PRHEAD, encoding="utf-8") as fh:
            self.source = fh.read()

    def _trips(self, old, new):
        self.assertIn(old, self.source)
        mutant = self.source.replace(old, new)
        problems = helper_problems(
            lambda argv, cwd: run_source(mutant, argv, cwd),
            self.repo, self.main_sha, self.pr_sha)
        self.assertNotEqual(problems, [])

    def test_skipped_validation_trips(self):
        self._trips("if not OBJECT_ID_RE.fullmatch(pr_head):",
                    "if not pr_head:")

    def test_prefix_compare_trips(self):
        self._trips("if local == pr_head:",
                    "if local[:SHORT] == pr_head[:SHORT]:")


# --- Fence ----------------------------------------------------------------

def scope_fence():
    return tccv.fence_holding(SCOPE_MD, FENCE_NEEDLE)


def run_fence(case, shell, body, cwd, env):
    folder = _temp_dir(case, "prhead-fence-")
    path = os.path.join(folder, "fence.sh")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body + "\n")
    argv = [shell, "-f", path] if shell == ZSH else [shell, path]
    proc = subprocess.run(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=CALL_TIMEOUT)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


class _FenceCase(unittest.TestCase):

    def setUp(self):
        self.repo, self.main_sha, self.pr_sha = make_pr_repo(self)
        self.fake = _temp_dir(self, "prhead-gh-")
        os.makedirs(os.path.join(self.fake, "bin"))
        _executable(os.path.join(self.fake, "bin", "gh"), FAKE_GH)

    def gh_reports(self, text):
        path = os.path.join(self.fake, "head")
        if text is None:
            if os.path.exists(path):
                os.remove(path)
            return
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def env(self, vc_root=PLUGIN_ROOT):
        return clean_env({
            "VC_ROOT": vc_root, "FAKE_PR_DIR": self.fake,
            "PATH": os.path.join(self.fake, "bin") + os.pathsep
            + clean_env().get("PATH", "")})

    def fence(self, ref="1", target="1"):
        return tccv.substitute(scope_fence(), (("<pr-ref>", ref),
                                               ("<pr-target>", target)))

    def run_all(self, vc_root=PLUGIN_ROOT, ref="1", target="1"):
        for shell in SHELLS:
            yield shell, run_fence(self, shell, self.fence(ref, target),
                                   self.repo, self.env(vc_root))

    def assert_stopped(self, vc_root=PLUGIN_ROOT):
        for shell, (rc, out, err) in self.run_all(vc_root):
            with self.subTest(shell=shell):
                self.assertNotEqual(rc, 0, out + err)
                self.assertNotIn("REVIEWED_SNAPSHOT=", out)
                self.assertNotIn(MATCH_LINE, out)


class Fence(_FenceCase):

    def test_mismatched_head_stops_before_snapshot(self):
        self.gh_reports(self.pr_sha + "\n")
        self.assert_stopped()
        for shell, (rc, out, err) in self.run_all():
            self.assertIn(HALTED, err)

    def test_matching_head_passes_and_snapshots(self):
        self.gh_reports(self.pr_sha + "\n")
        gitfixture.git(self.repo, "checkout", "-q", "pr")
        for shell, (rc, out, err) in self.run_all():
            with self.subTest(shell=shell):
                self.assertEqual(rc, 0, err)
                self.assertIn(MATCH_LINE, out.splitlines())
                self.assertTrue(tccv.printed_literal(out, "REVIEWED_SNAPSHOT"))

    def test_fork_reference_passes_on_matching_head(self):
        self.gh_reports(self.pr_sha + "\n")
        gitfixture.git(self.repo, "checkout", "-q", "pr")
        for shell, (rc, out, err) in self.run_all(
                ref="https://github.com/parent/repo/pull/7",
                target="github.com/parent/repo#7"):
            with self.subTest(shell=shell):
                self.assertEqual(rc, 0, err)
                self.assertIn(MATCH_LINE, out.splitlines())

    def test_gh_failure_or_garbage_stops(self):
        gitfixture.git(self.repo, "checkout", "-q", "pr")
        for reported in (None, "", "error: not found\n",
                         "$(touch PWNED)\n", self.pr_sha[:20] + "\n"):
            with self.subTest(reported=reported):
                self.gh_reports(reported)
                self.assert_stopped()
                self.assertFalse(os.path.exists(
                    os.path.join(self.repo, "PWNED")))

    def test_missing_helper_and_empty_root_stop(self):
        self.gh_reports(self.pr_sha + "\n")
        gitfixture.git(self.repo, "checkout", "-q", "pr")
        root = _temp_dir(self, "prhead-root-")
        os.makedirs(os.path.join(root, "scripts"))
        for name in os.listdir(SCRIPTS_DIR):
            if (name.endswith(".py") and not name.startswith("test_")
                    and name != "prhead.py"):
                shutil.copy(os.path.join(SCRIPTS_DIR, name),
                            os.path.join(root, "scripts", name))
        self.assert_stopped(root)
        self.assert_stopped("")


# --- Reproduced finding-loss case ----------------------------------------

def _canon(lines, line):
    """30-collect-score.md step 0, as the live reproduction's
    build_envelope.py transcribes it."""
    if not isinstance(line, int) or line < 1 or line > len(lines):
        return None, None
    c = lines[line - 1].rstrip()
    win = [c]
    j = line
    while j < len(lines) and len(win) < 3:
        if lines[j].strip():
            win.append(lines[j].rstrip())
        j += 1
    return c, "\n".join(win)


def pass2_envelope(state, head_text):
    lines = head_text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    carry = []
    for f in state["passes"][-1]["findings"]:
        g = dict(f)
        g["canonical_line_content"], g["canonical_window"] = _canon(
            lines, f.get("line"))
        if isinstance(g.get("members"), list):
            members = []
            for m in g["members"]:
                m = dict(m)
                m["canonical_line_content"], m["canonical_window"] = _canon(
                    lines, m.get("line"))
                members.append(m)
            g["members"] = members
        carry.append(g)
    return {"command": "review", "all_mode": False, "pass_number": 2,
            "changed_line_ranges": {"notes.py": [[9, 14]]},
            "reviewed_union": ["notes.py"],
            "file_line_totals": {"notes.py": 14}, "findings": [],
            "carryforward": carry,
            "head_sha": state["passes"][-1]["head_sha"]}


def score(envelope):
    proc = subprocess.run([sys.executable, "-E", "-s", SCORE],
                          input=json.dumps(envelope).encode("utf-8"),
                          env=clean_env(), capture_output=True,
                          timeout=CALL_TIMEOUT)
    if proc.returncode != 0:
        raise AssertionError(proc.stderr.decode("utf-8", "replace"))
    return json.loads(proc.stdout.decode("utf-8"))


class Reproduced(_FenceCase):

    def setUp(self):
        super().setUp()
        with open(os.path.join(FIXTURES, "state-pass1.json"), "rb") as fh:
            self.state_bytes = fh.read()
        self.state = json.loads(self.state_bytes.decode("utf-8"))
        self.state_path = os.path.join(
            self.repo, ".turingmind", "state", "format-53",
            "repo-main.json")
        self.gh_reports(self.pr_sha + "\n")

    def _state_now(self):
        with open(self.state_path, "rb") as fh:
            return fh.read()

    def test_pass1_from_main_stops(self):
        self.assertFalse(os.path.exists(self.state_path))
        self.assert_stopped()
        self.assertFalse(os.path.exists(os.path.join(self.repo,
                                                     ".turingmind")))

    def test_resumed_pass_from_main_stops_state_unchanged(self):
        os.makedirs(os.path.dirname(self.state_path))
        with open(self.state_path, "wb") as fh:
            fh.write(self.state_bytes)
        self.assert_stopped()
        self.assertEqual(self._state_now(), self.state_bytes)

    def test_resumed_pass_from_pr_head_keeps_the_finding(self):
        gitfixture.git(self.repo, "checkout", "-q", "pr")
        for shell, (rc, out, err) in self.run_all():
            self.assertEqual(rc, 0, err)
        head_text = gitfixture.git(self.repo, "show",
                                   "HEAD:notes.py").stdout
        kept = score(pass2_envelope(self.state, head_text))
        self.assertEqual(kept["fixed_since_last"], [])
        carried = [f for f in kept["findings"]
                   if f.get("file") == "notes.py" and f.get("line") == 13]
        self.assertEqual(len(carried), 1, kept["findings"])
        self.assertEqual(carried[0].get("status"), "persisted")
        # The hazard the stop prevents: the same envelope read from main.
        main_text = gitfixture.git(self.repo, "show",
                                   "main:notes.py").stdout
        lost = score(pass2_envelope(self.state, main_text))
        self.assertEqual(lost["findings"], [])
        self.assertTrue(lost["fixed_since_last"])


# --- Prose ----------------------------------------------------------------

CHECK_PARAGRAPH_LEAD = "**The PR-head check runs on every PR review pass**"
STOP_SENTENCE = ("print the fence's message as message text and STOP: no "
                 "snapshot, no diff, no Phase 0.5, no saved-progress read or "
                 "write, no reviewer.")
SILENT_STOP_SENTENCE = ("If the fence prints neither `PR_HEAD_CHECK=match` nor "
                        "a 'Review halted' message, STOP too: never continue "
                        "as if the check had passed.")


def _scope_text():
    return tccv.read_rel(SCOPE_MD)


def prose_problems(text):
    """[] when 00-scope.md runs the check where the rulings require it."""
    problems = []
    bodies = [b for _, b in tccv.bash_fences(text) if FENCE_NEEDLE in b]
    if len(bodies) != 1:
        return ["%d fences call prhead.py (want 1)" % len(bodies)]
    lines = [l.strip() for l in bodies[0].splitlines()]
    try:
        bind = lines.index(PR_HEAD_BIND)
        check = lines.index(CHECK_CALL)
        take = lines.index(TAKE_CALL)
    except ValueError as exc:
        return ["fence line missing: %s" % exc]
    if not bind < check < take:
        problems.append("check must follow the PR_HEAD bind and precede take")
    start = text.index(bodies[0])
    after = text[start + len(bodies[0]):start + len(bodies[0]) + 4000]
    for needle in ("Skip it on `--finalize`", "PR_HEAD_CHECK=match", "STOP"):
        if needle not in after:
            problems.append("prose after the fence lacks %r" % needle)
    if not re.search(r"every PR review pass", text):
        problems.append("prose does not say the check runs on every pass")
    # The check's own paragraph must carry the STOP sentence (FIX7 WR-01):
    # later paragraphs also say STOP, so the search is limited to it.
    lead = text.find(CHECK_PARAGRAPH_LEAD)
    if lead == -1:
        problems.append("the PR-head check paragraph is missing")
    else:
        end = text.find("\n", lead)
        paragraph = text[lead:end if end != -1 else len(text)]
        for sentence in (STOP_SENTENCE, SILENT_STOP_SENTENCE):
            if sentence not in paragraph:
                problems.append("the PR-head check paragraph lacks %r"
                                % sentence[:40])
    return problems


class Prose(unittest.TestCase):

    def test_check_placed_and_described(self):
        self.assertEqual(prose_problems(_scope_text()), [])

    def test_only_one_instruction_fence_calls_the_helper(self):
        found = []
        for dirpath, _, files in os.walk(PLUGIN_ROOT):
            for name in files:
                if name.endswith(".md"):
                    path = os.path.join(dirpath, name)
                    with open(path, encoding="utf-8") as fh:
                        for _, body in tccv.bash_fences(fh.read()):
                            if "prhead.py" in body:
                                found.append(os.path.relpath(path,
                                                             PLUGIN_ROOT))
        self.assertEqual(found, [SCOPE_MD])

    def test_mutants_trip(self):
        text = _scope_text()
        for label, old, new in (
                ("removed", CHECK_CALL + "\n", ""),
                ("no-exit", CHECK_CALL, CHECK_CALL[:-len(" || exit 1")]),
                ("after-take", None, None)):
            with self.subTest(mutant=label):
                if old is None:
                    i = text.index(CHECK_CALL)
                    line_start = text.rindex("\n", 0, i) + 1
                    line_end = text.index("\n", i) + 1
                    line = text[line_start:line_end]
                    rest = text[:line_start] + text[line_end:]
                    j = rest.index(TAKE_CALL)
                    j = rest.index("\n", j) + 1
                    mutant = rest[:j] + line + rest[j:]
                else:
                    self.assertIn(old, text)
                    mutant = text.replace(old, new, 1)
                self.assertNotEqual(prose_problems(mutant), [])

    def test_stop_sentence_mutant_trips(self):
        """71-FIX7-REVIEW.md WR-01: `|| exit 1` only skips the snapshot; the
        STOP sentence of the check's own paragraph keeps the model from the
        diff, Phase 0.5 and the reviewers. Weakening it there must trip even
        though later paragraphs also say STOP."""
        text = _scope_text()
        i = text.index(CHECK_PARAGRAPH_LEAD)
        for sentence in (STOP_SENTENCE, SILENT_STOP_SENTENCE):
            j = text.index(sentence, i)
            for label, new in (("continue", sentence.replace("STOP",
                                                              "continue")),
                               ("removed", "")):
                with self.subTest(sentence=sentence[:30], mutant=label):
                    mutant = text[:j] + new + text[j + len(sentence):]
                    self.assertNotEqual(prose_problems(mutant), [])


if __name__ == "__main__":
    unittest.main()

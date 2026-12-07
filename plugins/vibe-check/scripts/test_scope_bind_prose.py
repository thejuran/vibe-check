"""The prose side of scope binding: the literal 2.15.0 fences against the
candidate (999.39, 999.45, 999.48).

OLD SIDE (literal 2.15.0). Every file in V215_FILES is written byte for
byte from the 2.15.0 release commit (`V215_COMMIT`) into a temp plugin root
by `materialize_v215_scope`; nothing on the old side is re-typed, and
`test_materializer_is_literal_d5acc19` proves blob identity. A test takes
the one Bash fence of an old file holding a frozen needle, substitutes the
placeholder the prose tells the model to fill in, and runs that fence
exactly as extracted (indentation included) in a fresh `/bin/bash -s`
inside a temp git repo.

CANDIDATE SIDE. The working-tree prose and helpers.

THE 999.39 REPRODUCTION (Repro999_39, old side only). The 2.15.0 GSD
phase lookup (`find .planning/phases .planning/milestones -maxdepth 2
-type d -name "<arg>" | head -1`):
    duplicate       two folders named 01-setup -> exit 0, one PHASE_DIR=
                    line naming either of them (which one depends on the
                    filesystem's listing order, so it is never asserted)
    containers      `phases`, `milestones`, `v1-phases` accepted as ids
    container       `v1` resolves by prefix to the container v1-phases
    ambiguous       `01` matching 01-auth and 01-setup -> empty PHASE_DIR=
                    and nothing on stderr (no candidate list)
    typed id        `x$(touch PWNED)` runs the command, because the typed id
                    sits inside a double-quoted shell word
"""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import gitfixture  # noqa: E402  (shared temp-repo helper)
import scope_bind  # noqa: E402  (the refusal messages, never re-typed)
import state_shape  # noqa: E402  (a persisted pass is schema-valid)
import test_closeout_fresh as tcf  # noqa: E402  (the d5acc19 finalize helper)
import test_cross_call_vars as tccv  # noqa: E402  (fence extraction)
import test_decision_continuity as tdc  # noqa: E402  (a real scored pass)
import test_pasted_name_guard as tpng  # noqa: E402  (bash runner, markers)
import test_scope_bind as tsb  # noqa: E402  (layout table)

# The 2.15.0 release commit (PR #12 squash). The old side of every
# comparison here is exactly what was committed there.
V215_COMMIT = "d5acc19"
V215_PREFIX = "plugins/vibe-check/"
V215_FILES = ("phases/review/00-scope.md",
              "phases/review/00-scope-all.md",
              "phases/review/05-state.md",
              "phases/review/05-state-all.md",
              "phases/review/06-config.md",
              "phases/review/10-triage.md",
              "phases/review/30-collect-score.md",
              "phases/review/45-persist.md",
              "scripts/statepath.py",
              "scripts/review_archive.py")

# Frozen copies of the 2.15.0 needles: the live prose moves on.
OLD_LOOKUP_NEEDLE = "PHASE_DIR=$(find"
OLD_NARROW_ARG = '"${NARROW:-}"'
OLD_NORMALIZER_NEEDLE = "SCOPE_ARGS=$(printf '%s' \"$ARGUMENTS\""
OLD_RANGE_DIFF = "git diff <range>"
OLD_ARG = "<arg>"

LAYOUTS = tsb.LAYOUTS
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


def materialize_v215_scope(case):
    """Every V215_FILES entry as committed at d5acc19, written as raw bytes
    under a fresh temp plugin root (removed when `case` ends) -> root."""
    root = _temp_dir(case, "v215-scope-")
    for rel in V215_FILES:
        data = _git_show(V215_COMMIT + ":" + V215_PREFIX + rel)
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)
    return root


def old_text(root, rel):
    """One materialized 2.15.0 file as text."""
    with open(os.path.join(root, rel), encoding="utf-8") as fh:
        return fh.read()


def old_fence(root, rel, needle):
    """The one Bash fence of the 2.15.0 `rel` holding `needle`, exactly as
    extracted (indentation included)."""
    bodies = [b for _, b in tccv.bash_fences(old_text(root, rel))
              if needle in b]
    if len(bodies) != 1:
        raise AssertionError("2.15.0 %s: %d Bash fences hold %r (want 1)"
                             % (rel, len(bodies), needle))
    return bodies[0]


def planning_layout(case, dirs):
    """A temp git repo with each of `dirs` created under `.planning/`, each
    holding one committed placeholder file -> the repo path. The repo sits
    two levels below a case-owned temp dir, where run_bash puts its TMPDIR."""
    work = os.path.join(_temp_dir(case, "scope-bind-prose-"), "c")
    os.makedirs(work)
    repo = gitfixture.make_repo(work)
    for rel in dirs:
        gitfixture.write(repo, os.path.join(".planning", rel, ".keep"), "")
    gitfixture.write(repo, "src/a.txt", "a\n")
    gitfixture.git(repo, "add", "-A")
    gitfixture.git(repo, "commit", "-qm", "layout")
    return repo


class Repro999_39(unittest.TestCase):
    """999.39 SA-01 on the literal 2.15.0 lookup fence. These run only old
    code, so they pass before and after the repair."""

    def setUp(self):
        self.old_root = materialize_v215_scope(self)
        self.fence = old_fence(self.old_root, "phases/review/00-scope.md",
                               OLD_LOOKUP_NEEDLE)

    def old_lookup(self, case, phase_id):
        repo = planning_layout(self, LAYOUTS[case])
        script = tccv.substitute(self.fence, [(OLD_ARG, phase_id)])
        return repo, tpng.run_bash(script, repo)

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

    def test_materializer_frozen_needles_are_old_text(self):
        scope = old_text(self.old_root, "phases/review/00-scope.md")
        self.assertEqual(scope.count(OLD_LOOKUP_NEEDLE), 1)
        self.assertIn(OLD_NORMALIZER_NEEDLE, scope)
        self.assertIn(OLD_RANGE_DIFF, scope)
        self.assertIn(OLD_NARROW_ARG,
                      old_text(self.old_root, "phases/review/05-state-all.md"))
        self.assertEqual(self.fence.count(OLD_ARG), 2)

    def test_repro_sa01_duplicate_exact_old_picks_one(self):
        _repo, (rc, out, err) = self.old_lookup("duplicate", "01-setup")
        self.assertEqual(rc, 0, err)
        found = tpng.printed(out, "PHASE_DIR")
        self.assertEqual(len(found), 1, out)
        # Which one depends on the filesystem's listing order.
        self.assertIn(found[0], {".planning/phases/01-setup",
                                 ".planning/milestones/v1-phases/01-setup"})
        self.assertNotIn("halted", err)

    def test_repro_sa01_container_ids_old_accepts(self):
        rows = (("flat", "phases", ".planning/phases"),
                ("nested", "milestones", ".planning/milestones"),
                ("nested", "v1-phases", ".planning/milestones/v1-phases"))
        for case, phase_id, path in rows:
            with self.subTest(id=phase_id):
                _repo, (rc, out, err) = self.old_lookup(case, phase_id)
                self.assertEqual(rc, 0, err)
                self.assertEqual(tpng.printed(out, "PHASE_DIR"), [path])
                self.assertEqual(tpng.printed(out, "PHASE_ID"), [phase_id])

    def test_repro_sa01_container_prefix_old_resolves(self):
        _repo, (rc, out, err) = self.old_lookup("nested", "v1")
        self.assertEqual(rc, 0, err)
        self.assertEqual(tpng.printed(out, "PHASE_DIR"),
                         [".planning/milestones/v1-phases"])
        self.assertEqual(tpng.printed(out, "PHASE_ID"), ["v1-phases"])

    def test_repro_sa01_ambiguous_prefix_old_prints_no_list(self):
        _repo, (rc, out, err) = self.old_lookup("prefix", "01")
        self.assertEqual(rc, 0, err)
        self.assertEqual(tpng.printed(out, "PHASE_DIR"), [""])
        self.assertEqual(err, "")

    def test_repro_sa01_typed_id_payload_old_runs_it(self):
        for label, payload in (("dollar", "x$(touch %s)" % tpng.MARKER),
                               ("backtick", tpng.BACKTICK)):
            with self.subTest(payload=label):
                repo, _result = self.old_lookup("flat", payload)
                self.assertEqual(tpng.markers(repo),
                                 [os.path.join(repo, tpng.MARKER)])


# --------------------------------------------------------------------------- #
# The candidate lookup fence (00-scope.md mode 4) run as extracted.
# --------------------------------------------------------------------------- #
LOOKUP_NEEDLE = 'scope_bind.py" phase'
SCOPE_REL = tccv.SCOPE_REL
STATE_REL = tccv.STATE_REL
STATE_KEY_NEEDLE = "the phase id is empty"
PHASES_DIR = os.path.join(tccv.PLUGIN_ROOT, "phases")
HEREDOC_OPENER = "<<'VC_TYPED_"
ZSH = "/bin/zsh"

# Extra layouts for the differential: names the 2.15.0 lookup resolves and
# the candidate must resolve the same way.
EXTRA_LAYOUTS = {
    "space": ("phases/02-my phase",),
    "punctuation": ("milestones/v1.2_(a)-phases/02-x+y,z",),
}


def layout_dirs(case_name):
    return EXTRA_LAYOUTS.get(case_name) or LAYOUTS[case_name]


def lookup_fence_text():
    """The live lookup fence, exactly as extracted."""
    return tccv.fence_holding(SCOPE_REL, LOOKUP_NEEDLE)


def new_lookup(arg):
    """The live lookup fence with `<arg>` replaced by the typed id."""
    return tccv.substitute(lookup_fence_text(), [(OLD_ARG, arg)])


def old_lookup(root, arg):
    """The literal 2.15.0 lookup fence with `<arg>` replaced."""
    return tccv.substitute(
        old_fence(root, "phases/review/00-scope.md", OLD_LOOKUP_NEEDLE),
        [(OLD_ARG, arg)])


def run_shell(shell, script, cwd, extra_env=None):
    """`script` on stdin of `shell` with the same environment as
    test_pasted_name_guard.run_bash (zsh with -f, so no startup file runs),
    plus `extra_env` -> (rc, stdout, stderr)."""
    tmpdir = tempfile.mkdtemp(dir=os.path.dirname(os.path.dirname(cwd)))
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
           "VC_ROOT": tccv.PLUGIN_ROOT, "TMPDIR": tmpdir,
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    env.update(extra_env or {})
    argv = [shell, "-f", "-s"] if shell == ZSH else [shell, "-s"]
    proc = subprocess.run(argv, input=(script + "\n").encode(), cwd=cwd,
                          env=env, capture_output=True, timeout=CALL_TIMEOUT)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


def phases_texts():
    """{path relative to the plugin root: text} for every `*.md` under
    phases/."""
    texts = {}
    for dirpath, _dirs, files in os.walk(PHASES_DIR):
        for name in sorted(files):
            if name.endswith(".md"):
                path = os.path.join(dirpath, name)
                with open(path, encoding="utf-8") as fh:
                    texts[os.path.relpath(path, tccv.PLUGIN_ROOT)] = fh.read()
    return texts


# bash >= 4 (Linux CI) warns on stderr when a here-document runs to end of
# file; bash 3.2 (macOS /bin/bash) is silent. Either way the fence succeeds
# and prints nothing on stdout, which is the silent failure the column lock
# exists for. Accept exactly that one warning for the named terminator.
_HEREDOC_EOF_WARNING = re.compile(
    r"\A/bin/bash: line \d+: warning: here-document at line \d+ delimited "
    r"by end-of-file \(wanted `(?P<tag>[A-Za-z0-9_]+)'\)\n\Z")


def assert_silent_heredoc_run(test, result, terminator):
    """`result` is (rc, out, err) from a fence whose terminator was indented:
    exit 0, nothing on stdout, and stderr empty or only bash's EOF warning
    naming `terminator`."""
    rc, out, err = result
    test.assertEqual((rc, out), (0, ""))
    if err:
        m = _HEREDOC_EOF_WARNING.match(err)
        test.assertIsNotNone(m, err)
        test.assertEqual(m.group("tag"), terminator)


def heredoc_column_problems(texts):
    """Every `<<'VC_TYPED_...'` here-document under phases/ must be closed
    where the shell sees it: the line after the opener and the terminator
    start at column 0 (inside an indented list-item fence too). [] when
    every one holds."""
    problems = []
    openers = 0
    for rel in sorted(texts):
        lines = texts[rel].split("\n")
        for i, line in enumerate(lines):
            at = line.find(HEREDOC_OPENER)
            if at < 0:
                continue
            openers += 1
            start = at + len("<<'")
            end = line.find("'", start)
            if end < 0:
                problems.append("%s:%d: unterminated delimiter quote"
                                % (rel, i + 1))
                continue
            delim = line[start:end]
            later = lines[i + 1:]
            if later and later[0][:1] in (" ", "\t"):
                problems.append("%s:%d: the line after the opener is "
                                "indented" % (rel, i + 2))
            if delim not in later:
                problems.append("%s:%d: no line equals the terminator %s"
                                % (rel, i + 1, delim))
            for j, other in enumerate(later):
                if other.strip() == delim and other != delim:
                    problems.append("%s:%d: terminator %s has leading or "
                                    "trailing whitespace"
                                    % (rel, i + j + 2, delim))
    if not openers:
        problems.append("no VC_TYPED_ here-document found (lock is vacuous)")
    return problems


# (relative prose path, the literal its fence prints) for every fence whose
# prose must say STOP when the fence prints nothing.
RANGE_SILENT_SITE = (SCOPE_REL, "RANGE=")
PR_SILENT_SITE = (SCOPE_REL, "PR_REF=")
SILENT_FENCE_SITES = [
    (SCOPE_REL, "PHASE_DIR="),
    (SCOPE_REL, "FINALIZE_MODE="),
    ("phases/review/06-config.md", "ARGS_READ=1"),
    RANGE_SILENT_SITE,
    PR_SILENT_SITE,
]


def _sentences(text):
    return re.split(r"(?<=[.!?])\s+", text)


def silent_fence_problems(texts, sites=SILENT_FENCE_SITES):
    """One problem per site whose file holds no sentence with both
    "neither a `<literal>` line nor" and "STOP"."""
    problems = []
    for rel, literal in sites:
        text = texts.get(rel)
        if text is None:
            problems.append("%s: file not found" % rel)
            continue
        phrase = "neither a `%s` line nor" % literal
        if not any(phrase in s and "STOP" in s for s in _sentences(text)):
            problems.append("%s: no STOP sentence for a fence printing "
                            "neither a `%s` line nor a halt" % (rel, literal))
    return problems


def lookup_state_path_problems(fence_text):
    """The lookup fence reads no review state: it names neither the state
    folder nor STATE_FILE."""
    if not fence_text:
        return ["lookup fence not found (lock is vacuous)"]
    return ["lookup fence names %s" % word
            for word in (".turingmind", "STATE_FILE") if word in fence_text]


WR01_OLD = "so two GSD phases never share one state file"
WR01_NEW = "refused at lookup"
README_OLD = "let two GSD phases share one saved-progress file"


def wr01_problems(state_text, readme_text):
    problems = []
    if WR01_OLD in state_text:
        problems.append("05-state.md still claims %r" % WR01_OLD)
    if WR01_NEW not in state_text:
        problems.append("05-state.md lacks %r" % WR01_NEW)
    if README_OLD in readme_text:
        problems.append("README.md still holds %r" % README_OLD)
    return problems


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def state_key_fence(phase_id):
    """The live 05-state.md GSD key fence with the printed id pasted in."""
    return tccv.substitute(tccv.fence_holding(STATE_REL, STATE_KEY_NEEDLE),
                           [("${PHASE_ID}", phase_id)])


class LookupFence(unittest.TestCase):
    """The candidate lookup fence refuses before printing anything, lists
    every candidate, and resolves unique phases in both layouts."""

    def run_new(self, case_name, arg, repo=None):
        repo = repo or planning_layout(self, layout_dirs(case_name))
        return repo, tpng.run_bash(new_lookup(arg), repo)

    def assert_refused(self, result, err):
        rc, out, stderr = result
        self.assertEqual(rc, 1, result)
        self.assertEqual(tpng.printed(out, "PHASE_DIR"), [], out)
        self.assertEqual(tpng.printed(out, "PHASE_ID"), [], out)
        self.assertEqual(stderr, err)

    def test_duplicate_exact_fence_refuses_and_lists_both(self):
        _repo, result = self.run_new("duplicate", "01-setup")
        self.assert_refused(result, tsb.duplicate_halt(
            tsb.line(".planning/milestones/v1-phases/01-setup",
                     "archive v1-phases"),
            tsb.line(".planning/phases/01-setup", "active")))

    def test_prefix_ambiguous_fence_lists_with_location(self):
        _repo, result = self.run_new("prefix", "01")
        self.assert_refused(
            result,
            scope_bind.HALT_PREFIX_HEAD
            + tsb.line(".planning/milestones/v1-phases/01-setup",
                       "archive v1-phases")
            + tsb.line(".planning/phases/01-auth", "active")
            + scope_bind.HALT_PREFIX_TAIL % ("01-auth", "01-setup"))
        self.assertIn("Retry with the full folder name, for example",
                      result[2])

    def test_container_ids_fence_refused(self):
        for case_name, phase_id in tsb.CONTAINER_IDS:
            with self.subTest(id=phase_id):
                _repo, result = self.run_new(case_name, phase_id)
                self.assert_refused(result, scope_bind.HALT_CONTAINER)

    def test_typed_id_payload_runs_nothing(self):
        ids = (tpng.DOLLAR, tpng.BACKTICK, tpng.QUOTE,
               "x$(touch %s)" % tpng.MARKER, "a/b", "..")
        for phase_id in ids:
            with self.subTest(id=phase_id):
                repo, result = self.run_new("flat", phase_id)
                self.assert_refused(result, scope_bind.HALT_PHASE_ID)
                self.assertEqual(
                    tpng.markers(os.path.dirname(os.path.dirname(repo))), [])

    def test_heredoc_fence_lines_start_at_column_0(self):
        self.assertEqual(heredoc_column_problems(phases_texts()), [])

    def test_heredoc_lock_reports_vacuity(self):
        self.assertEqual(heredoc_column_problems({"x.md": "no fence\n"}),
                         ["no VC_TYPED_ here-document found (lock is "
                          "vacuous)"])

    def test_lookup_fence_prose_stops_on_a_silent_fence(self):
        self.assertEqual(silent_fence_problems(phases_texts()), [])

    def test_before_state_fence_refuses_with_unreadable_state(self):
        repo = planning_layout(self, LAYOUTS["duplicate"])
        plain = tpng.run_bash(new_lookup("01-setup"), repo)
        self.assertEqual(plain[0], 1, plain)
        state = os.path.join(repo, ".turingmind", "state", "format-53",
                             "01-setup.json")
        os.makedirs(os.path.dirname(state))
        with open(state, "w") as fh:
            fh.write('{"passes": []}')
        os.chmod(state, 0)
        self.addCleanup(os.chmod, state, 0o600)
        before = os.stat(state)
        planted = tpng.run_bash(new_lookup("01-setup"), repo)
        after = os.stat(state)
        self.assertEqual(planted, plain)
        self.assertEqual((after.st_size, after.st_mtime_ns, after.st_mode),
                         (before.st_size, before.st_mtime_ns, before.st_mode))

    def test_before_state_fence_names_no_state_path(self):
        self.assertEqual(lookup_state_path_problems(lookup_fence_text()), [])

    def test_lookup_state_path_lock_reports_vacuity(self):
        self.assertEqual(lookup_state_path_problems(""),
                         ["lookup fence not found (lock is vacuous)"])

    def test_both_layouts_resolve_same_id_and_state_key(self):
        rows = (("flat", "01-setup", ".planning/phases/01-setup"),
                ("flat", "01", ".planning/phases/01-setup"),
                ("flat", "02", ".planning/phases/02-auth"),
                ("nested", "01-setup",
                 ".planning/milestones/v1-phases/01-setup"),
                ("nested", "01", ".planning/milestones/v1-phases/01-setup"),
                ("nested", "02", ".planning/milestones/v1-phases/02-db"))
        keys = {}
        for case_name, arg, want in rows:
            with self.subTest(layout=case_name, id=arg):
                repo, (rc, out, err) = self.run_new(case_name, arg)
                self.assertEqual(rc, 0, err)
                self.assertEqual(tpng.printed(out, "PHASE_DIR"), [want])
                phase_id = os.path.basename(want)
                self.assertEqual(tpng.printed(out, "PHASE_ID"), [phase_id])
                rc, sout, serr = tpng.run_bash(state_key_fence(phase_id), repo)
                self.assertEqual(rc, 0, serr)
                files = tpng.printed(sout, "STATE_FILE")
                self.assertEqual(len(files), 1, sout)
                keys.setdefault(phase_id, set()).add(files[0])
        self.assertEqual(keys.get("01-setup"),
                         {".turingmind/state/format-53/01-setup.json"})

    def test_trailing_line_break_folder_refused_through_the_fence(self):
        # WR-04: `$(...)` drops trailing newlines before the fence's own
        # check, so the helper refuses; the review never binds `01-x`.
        repo = planning_layout(self, ("phases/01-x\n",))
        for shell in (tpng.BASH, ZSH):
            with self.subTest(shell=shell):
                rc, out, err = run_shell(shell, new_lookup("01"), repo)
                self.assertEqual(rc, 1, (out, err))
                self.assertEqual(tpng.printed(out, "PHASE_DIR"), [])
                self.assertEqual(tpng.printed(out, "PHASE_ID"), [])
                self.assertEqual(err, scope_bind.HALT_UNPRINTABLE_PATH)

    def test_both_shells_resolve_the_fence_as_extracted(self):
        repo = planning_layout(self, LAYOUTS["flat"])
        for shell in (tpng.BASH, ZSH):
            with self.subTest(shell=shell):
                rc, out, err = run_shell(shell, new_lookup("01"), repo)
                self.assertEqual(rc, 0, err)
                self.assertEqual(tpng.printed(out, "PHASE_DIR"),
                                 [".planning/phases/01-setup"])
                self.assertEqual(tpng.printed(out, "PHASE_ID"), ["01-setup"])


# The differential grid against the literal 2.15.0 lookup fence. Each case
# is (layout, typed id); a result is (rc, PHASE_DIR values, PHASE_ID
# values).
MUST_NOT_DIFFER = (
    ("flat", "01-setup"), ("flat", "01"), ("flat", "02"),
    ("nested", "01-setup"), ("nested", "01"), ("nested", "02-db"),
    ("space", "02"), ("punctuation", "02"),
)
# Listed differences: (layout, id) -> what 2.15.0 does. The candidate
# always stops: rc 1 and no PHASE_DIR= or PHASE_ID= line.
#   ("picks", n)       rc 0 and n non-empty PHASE_DIR= values
#   ("resolves", path) rc 0 and PHASE_DIR=<path>
#   ("empty", None)    rc 0 and one empty PHASE_DIR= value
LISTED_LOOKUP = {
    ("duplicate", "01-setup"): ("picks", 1),           # duplicate exact
    ("two-archives", "01"): ("empty", None),           # duplicate by prefix
    ("flat", "phases"): ("resolves", ".planning/phases"),
    ("nested", "milestones"): ("resolves", ".planning/milestones"),
    ("nested", "v1-phases"): ("resolves", ".planning/milestones/v1-phases"),
    ("nested", "v1"): ("resolves", ".planning/milestones/v1-phases"),
    ("prefix", "01"): ("empty", None),                 # ambiguous prefix
    ("flat", "99"): ("empty", None),                   # no match
    ("subfolder", "research"):
        ("resolves", ".planning/phases/01-setup/research"),
    ("odd-milestone", "03-x"): ("resolves", ".planning/milestones/v2.0/03-x"),
    ("flat", "a/b"): ("empty", None),                  # invalid id
}
LOOKUP_GRID = (
    ("flat", "01-setup"), ("flat", "01"), ("flat", "02"),
    ("nested", "01-setup"), ("nested", "01"), ("nested", "02-db"),
    ("space", "02"), ("punctuation", "02"),
    ("duplicate", "01-setup"), ("two-archives", "01"),
    ("flat", "phases"), ("nested", "milestones"), ("nested", "v1-phases"),
    ("nested", "v1"), ("prefix", "01"), ("flat", "99"),
    ("subfolder", "research"), ("odd-milestone", "03-x"), ("flat", "a/b"),
)


def _lookup_result(result):
    rc, out, _err = result
    return (rc, tpng.printed(out, "PHASE_DIR"), tpng.printed(out, "PHASE_ID"))


def _old_matches(kind, arg, got):
    rc, dirs, _ids = got
    if rc != 0:
        return False
    if kind == "picks":
        return len(dirs) == arg and all(dirs)
    if kind == "resolves":
        return dirs == [arg]
    return dirs == [""]


def lookup_differences(case, old_root):
    """Every problem with the candidate fence against the literal 2.15.0
    fence over LOOKUP_GRID: a MUST_NOT_DIFFER case that differs (or does
    not resolve), or a LISTED case that does not differ the named way.
    [] when only the listed differences exist."""
    problems = []
    for case_name, arg in LOOKUP_GRID:
        repo = planning_layout(case, layout_dirs(case_name))
        old = _lookup_result(tpng.run_bash(old_lookup(old_root, arg), repo))
        new = _lookup_result(tpng.run_bash(new_lookup(arg), repo))
        label = "%s %r" % (case_name, arg)
        if (case_name, arg) in LISTED_LOOKUP:
            kind, want = LISTED_LOOKUP[(case_name, arg)]
            if not _old_matches(kind, want, old):
                problems.append("%s: 2.15.0 gave %r, not %s %r"
                                % (label, old, kind, want))
            if new != (1, [], []):
                problems.append("%s: not refused (%r)" % (label, new))
        elif old != new:
            problems.append("%s: old %r != new %r" % (label, old, new))
        elif old[0] != 0 or not all(old[1]) or not old[1]:
            problems.append("%s: did not resolve (%r)" % (label, old))
    return problems


class OnlyIntendedLookup(unittest.TestCase):
    """Both directions: every listed case differs the named way; no
    unlisted case differs."""

    def test_only_intended_lookup_differences_from_2_15_0(self):
        old_root = materialize_v215_scope(self)
        self.assertEqual(lookup_differences(self, old_root), [])

    def test_only_intended_lookup_list_is_exhaustive(self):
        listed = list(LISTED_LOOKUP)
        both = list(MUST_NOT_DIFFER) + listed
        self.assertEqual(len(both), len(set(both)))
        self.assertEqual(sorted(both), sorted(LOOKUP_GRID))
        self.assertEqual(len(LOOKUP_GRID), len(set(LOOKUP_GRID)))
        self.assertFalse(set(MUST_NOT_DIFFER) & set(listed))
        # The live fence is the one the grid runs.
        self.assertIn(LOOKUP_NEEDLE, lookup_fence_text())


HEREDOC_TERMINATOR = "VC_TYPED_PHASE_3d9c"
HELPER_LINE_NEEDLE = 'if PHASE_DIR=$(python3 -E -s "$VC_ROOT/scripts/scope_bind.py"'
OLD_GUARD_START = 'case "$PHASE_DIR" in'


def refusal_problems(result):
    """[] when the lookup stopped: rc 1 and no PHASE_DIR= line."""
    rc, out, _err = result
    if rc == 1 and not tpng.printed(out, "PHASE_DIR"):
        return []
    return ["not refused (rc %d, PHASE_DIR %r)"
            % (rc, tpng.printed(out, "PHASE_DIR"))]


def _replace_line(body, needle, replacement):
    lines = body.split("\n")
    hits = [i for i, l in enumerate(lines) if needle in l]
    if len(hits) != 1:
        raise AssertionError("want one line holding %r in %r" % (needle, body))
    lines[hits[0]:hits[0] + 1] = replacement
    return "\n".join(lines)


class LookupFenceMutants(unittest.TestCase):
    """Each guard of the wired lookup, taken out, makes its check fail."""

    def test_mutant_find_restored_trips(self):
        repo = planning_layout(self, LAYOUTS["duplicate"])
        self.assertEqual(
            refusal_problems(tpng.run_bash(new_lookup("01-setup"), repo)), [])
        old = old_fence(materialize_v215_scope(self),
                        "phases/review/00-scope.md", OLD_LOOKUP_NEEDLE)
        old_lines = old.split("\n")
        find_lines = old_lines[:[i for i, l in enumerate(old_lines)
                                 if OLD_GUARD_START in l][0]]
        self.assertIn(OLD_LOOKUP_NEEDLE, find_lines[0])
        mutant = _replace_line(lookup_fence_text(), HELPER_LINE_NEEDLE,
                               find_lines)
        result = tpng.run_bash(
            tccv.substitute(mutant, [(OLD_ARG, "01-setup")]), repo)
        problems = refusal_problems(result)
        self.assertEqual(len(problems), 1, result)
        self.assertTrue(problems[0].startswith("not refused"), problems)

    def test_mutant_heredoc_unquoted_trips(self):
        quoted = "<<'%s'" % HEREDOC_TERMINATOR
        live = lookup_fence_text()
        self.assertEqual(live.count(quoted), 1)
        mutant = live.replace(quoted, "<<" + HEREDOC_TERMINATOR)
        # A plain space, not tpng.DOLLAR's ${IFS}: the read runs with IFS
        # empty, so an unquoted body expands `touch${IFS}x` to `touchx`.
        payload = "x$(touch %s)" % tpng.MARKER
        for body, want in ((live, []), (mutant, None)):
            repo = planning_layout(self, LAYOUTS["flat"])
            tpng.run_bash(tccv.substitute(body, [(OLD_ARG, payload)]), repo)
            found = tpng.markers(os.path.dirname(os.path.dirname(repo)))
            if want is None:
                self.assertEqual(found, [os.path.join(repo, tpng.MARKER)])
            else:
                self.assertEqual(found, want)

    def test_mutant_wr01_old_sentence_restored_trips(self):
        state = tccv.read_rel(STATE_REL)
        readme = _read(os.path.join(tccv.REPO_ROOT, "README.md"))
        self.assertEqual(wr01_problems(state, readme), [])
        new = ("same-named or ambiguous phases are refused at lookup "
               "(Phase 0), so a GSD state file is bound to one uniquely "
               "resolved folder name.")
        self.assertEqual(state.count(new), 1)
        mutant = state.replace(new, WR01_OLD + ".")
        self.assertIn("05-state.md still claims %r" % WR01_OLD,
                      wr01_problems(mutant, readme))
        self.assertTrue(wr01_problems(
            state, readme + "\n(" + README_OLD + ")\n"))

    def test_mutant_heredoc_terminator_indented_trips(self):
        text = tccv.read_rel(SCOPE_REL)
        self.assertEqual(heredoc_column_problems({SCOPE_REL: text}), [])
        line = "\n%s\n" % HEREDOC_TERMINATOR
        self.assertEqual(text.count(line), 1)
        mutant = text.replace(line, "\n   %s\n" % HEREDOC_TERMINATOR)
        self.assertTrue(heredoc_column_problems({SCOPE_REL: mutant}))
        bodies = [b for _, b in tccv.bash_fences(mutant)
                  if LOOKUP_NEEDLE in b]
        self.assertEqual(len(bodies), 1)
        repo = planning_layout(self, LAYOUTS["flat"])
        result = tpng.run_bash(
            tccv.substitute(bodies[0], [(OLD_ARG, "01")]), repo)
        # The silent failure the lock exists for: success, and nothing.
        assert_silent_heredoc_run(self, result, HEREDOC_TERMINATOR)

    def test_mutant_silent_fence_stop_sentence_removed_trips(self):
        texts = phases_texts()
        text = texts[SCOPE_REL]
        self.assertEqual(silent_fence_problems(texts), [])
        phrase = "neither a `PHASE_DIR=` line nor"
        hits = [s for s in _sentences(text) if phrase in s and "STOP" in s]
        self.assertEqual(len(hits), 1)
        mutant = text.replace(hits[0], "")
        self.assertEqual(
            len(silent_fence_problems(dict(texts, **{SCOPE_REL: mutant}))), 1)

    def test_mutant_unprintable_match_returned_trips(self):
        # The reproduction of WR-04: with the helper's refusal taken out,
        # the fence's capture drops the line break and binds a folder that
        # does not exist, with no "Review halted".
        repo = planning_layout(self, ("phases/01-x\n",))
        self.assertEqual(refusal_problems(
            tpng.run_bash(new_lookup("01"), repo)), [])
        helper = tsb.mutated_helper(self, *tsb.MUTANT_UNPRINTABLE_PATH)
        vc_root = os.path.dirname(os.path.dirname(helper))
        rc, out, err = tpng.run_bash(new_lookup("01"), repo,
                                     {"VC_ROOT": vc_root})
        self.assertEqual((rc, err), (0, ""), out)
        self.assertEqual(tpng.printed(out, "PHASE_DIR"),
                         [".planning/phases/01-x"])
        self.assertFalse(os.path.isdir(os.path.join(
            repo, ".planning", "phases", "01-x")))

    def test_mutant_lookup_fence_names_state_path_trips(self):
        live = lookup_fence_text()
        self.assertEqual(lookup_state_path_problems(live), [])
        mutant = live + "\n   cat .turingmind/state/format-53/x.json"
        self.assertEqual(lookup_state_path_problems(mutant),
                         ["lookup fence names .turingmind"])


class Wr01Lock(unittest.TestCase):
    """05-state.md and README.md claim only what the checks enforce."""

    def test_wr01_sentence_claims_only_what_is_enforced(self):
        self.assertEqual(
            wr01_problems(tccv.read_rel(STATE_REL),
                          _read(os.path.join(tccv.REPO_ROOT, "README.md"))),
            [])


README_BLOCK_HEADING = (
    "**Also in v2.16.0 — which phase and which saved "
    "progress a review binds to.**")
README_UPGRADE = "After upgrading from 2.15.0"
README_NOT_CARRIED = "not carried forward"
README_KEY_PHRASES = (".superseded-", "HEAD@{1}", "v1-phases", README_UPGRADE,
                      "feat/a", "web address", "same review",
                      README_NOT_CARRIED, "<start>..HEAD", "nothing to close")
# The owner dropped the advice to keep to one way of naming a pull request.
README_DROPPED_ADVICE = ("same form", "one form")
# WR-01/WR-02 (68-REVIEW): D-05/D-07 keep one shared file for `feat/a` and
# `feat-a`; reviewing one archives the other's progress. The README must not
# promise separate saved progress for such branch names.
README_FALSE_BRANCH_CLAIM = "keep separate saved progress"
README_BRANCH_SENTENCE = ("Branches named `feat/a` and `feat-a` are no longer "
                          "mixed up.")
README_SHARED_FILE = "still share one saved-progress file"
# WR-03: the whole tree and a narrow named `whole-tree` are separate, and a
# 2.15.0 `--all` file is not picked up after the upgrade.
README_WHOLE_TREE_NARROW = "even a folder named `whole-tree`"
README_ALL_NOT_PICKED_UP = "`--all` progress saved by 2.15.0 is not picked up"
# IN-03: a 2.15.0 GSD state is adopted only when the phase name matches one
# folder and does not begin with `<repo>-` (scope_bind.py TARGET=adopt).
README_GSD_ONE_FOLDER = "matches exactly one phase folder"
README_GSD_REPO_PREFIX = "not begin with the repository folder's name followed by `-`"
README_GSD_UNCONDITIONAL = "GSD phase reviews resume as before, and"


def readme_problems(text):
    """The README's phase-binding block carries every user-visible change,
    the upgrade consequence included, and not the dropped advice."""
    problems = []
    if README_BLOCK_HEADING not in text:
        problems.append("README.md lacks the block heading %r"
                        % README_BLOCK_HEADING)
    for phrase in README_KEY_PHRASES:
        if phrase not in text:
            problems.append("README.md lacks %r" % phrase)
    lowered = text.lower()
    for advice in README_DROPPED_ADVICE:
        if advice in lowered:
            problems.append("README.md holds the dropped advice %r" % advice)
    if README_FALSE_BRANCH_CLAIM in lowered:
        problems.append("README.md claims branch names %r"
                        % README_FALSE_BRANCH_CLAIM)
    for phrase in (README_SHARED_FILE, README_WHOLE_TREE_NARROW,
                   README_ALL_NOT_PICKED_UP, README_GSD_ONE_FOLDER,
                   README_GSD_REPO_PREFIX):
        if phrase not in text:
            problems.append("README.md lacks %r" % phrase)
    if README_GSD_UNCONDITIONAL in text:
        problems.append("README.md says GSD reviews resume unconditionally")
    return problems


def _readme_line(text, start):
    lines = [ln for ln in text.splitlines(True) if ln.startswith(start)]
    return lines


class ReadmeChangesBlock(unittest.TestCase):
    """README.md tells a user what changed in phase and scope binding."""

    def readme(self):
        return _read(os.path.join(tccv.REPO_ROOT, "README.md"))

    def test_readme_changes_block_covers_phase_68(self):
        text = self.readme()
        self.assertEqual(readme_problems(text), [])
        self.assertEqual(text.count(README_BLOCK_HEADING), 1)
        self.assertEqual(text.count(README_UPGRADE), 1)

    def test_readme_lock_mutant_upgrade_note_removed_trips(self):
        text = self.readme()
        lines = _readme_line(text, "- " + README_UPGRADE)
        self.assertEqual(len(lines), 1)
        mutant = text.replace(lines[0], "")
        self.assertIn("README.md lacks %r" % README_UPGRADE,
                      readme_problems(mutant))

    def test_readme_lock_mutant_not_carried_forward_removed_trips(self):
        text = self.readme()
        sentence = "Open findings in the archived progress are not carried forward"
        self.assertEqual(text.count(sentence), 1)
        self.assertEqual(text.count(README_NOT_CARRIED), 1)
        mutant = text.replace(sentence, "Open findings in the archived "
                                        "progress stay in the archive")
        self.assertIn("README.md lacks %r" % README_NOT_CARRIED,
                      readme_problems(mutant))

    def test_readme_lock_mutant_one_form_advice_restored_trips(self):
        text = self.readme()
        anchor = "A web address for a pull request in a different repository"
        self.assertEqual(text.count(anchor), 1)
        mutant = text.replace(anchor, "Use the same form each time. " + anchor)
        self.assertIn("README.md holds the dropped advice %r" % "same form",
                      readme_problems(mutant))

    def test_readme_lock_mutant_separate_branch_progress_restored_trips(self):
        text = self.readme()
        self.assertEqual(readme_problems(text), [])
        lines = _readme_line(text, "- " + README_BRANCH_SENTENCE)
        self.assertEqual(len(lines), 1)
        mutant = text.replace(lines[0], "- Branches named `feat/a` and "
                                        "`feat-a` now keep separate saved "
                                        "progress.\n")
        problems = readme_problems(mutant)
        self.assertIn("README.md claims branch names %r"
                      % README_FALSE_BRANCH_CLAIM, problems)
        self.assertIn("README.md lacks %r" % README_SHARED_FILE, problems)

    def test_readme_lock_mutant_gsd_resume_conditions_dropped_trips(self):
        text = self.readme()
        self.assertEqual(readme_problems(text), [])
        for phrase in (README_GSD_ONE_FOLDER, README_GSD_REPO_PREFIX):
            with self.subTest(phrase=phrase):
                self.assertEqual(text.count(phrase), 1)
                mutant = text.replace(phrase, "is a phase")
                self.assertEqual(readme_problems(mutant),
                                 ["README.md lacks %r" % phrase])
        lines = _readme_line(text, "- " + README_UPGRADE)
        self.assertEqual(len(lines), 1)
        mutant = text.replace(lines[0], "- " + README_UPGRADE + ": "
                              + README_GSD_UNCONDITIONAL + " "
                              + README_GSD_ONE_FOLDER + " "
                              + README_GSD_REPO_PREFIX + ".\n")
        self.assertIn("README.md says GSD reviews resume unconditionally",
                      readme_problems(mutant))

    def test_readme_lock_mutant_whole_tree_sentences_reverted_trips(self):
        text = self.readme()
        self.assertEqual(readme_problems(text), [])
        for phrase, old in (
                (README_WHOLE_TREE_NARROW, "separate from the whole tree"),
                (README_ALL_NOT_PICKED_UP, "`--all` reviews were archived")):
            with self.subTest(phrase=phrase):
                self.assertEqual(text.count(phrase), 1)
                mutant = text.replace(phrase, old)
                self.assertEqual(readme_problems(mutant),
                                 ["README.md lacks %r" % phrase])


# --------------------------------------------------------------------------- #
# Typed arguments at the first shell fences (00-scope.md normalizer and the
# 06-config.md flag fence).
#
# OLD paste model (d5acc19): nothing binds $ARGUMENTS in a Bash call, so the
# model fills each `"$ARGUMENTS"` with `"` + typed text + `"`; the shell then
# expands `$(...)`, backticks and a closing quote inside the typed text.
# NEW paste model: the one line `<typed arguments>` (the body of a quoted
# here-document) is replaced by the typed text; nothing else changes and no
# ARGUMENTS variable comes in from the environment.
# --------------------------------------------------------------------------- #
import test_scope_args as tsa  # noqa: E402  (the normalizer needle, tables)

TYPED_ARGS_PLACEHOLDER = "<typed arguments>"
TYPED_ARGS_TERMINATOR = "VC_TYPED_ARGS_5e1b"
NORMALIZER_NEEDLE = tsa.NEEDLE
CONFIG_REL = "phases/review/06-config.md"
CONFIG_NEEDLE = "MIN_CONFIDENCE_FLAG_VAL=$(printf"
QUOTED_ARGUMENTS = '"$ARGUMENTS"'
TYPED_PAYLOADS = (("range-dollar", "main..$(touch %s)" % tpng.MARKER),
                  ("backtick", tpng.BACKTICK),
                  ("quote-break", tpng.QUOTE))
ARGUMENTS_PROBE = "printf 'ARGUMENTS=%s\\n' \"$ARGUMENTS\""
SCOPE_ARGS_PROBE = "printf 'SCOPE_ARGS=%s\\n' \"$SCOPE_ARGS\""
HALTED = "Review halted"


def paste_old(fence, typed):
    """The OLD paste model: every `"$ARGUMENTS"` becomes `"<typed>"`."""
    if QUOTED_ARGUMENTS not in fence:
        raise AssertionError("no %s in the fence" % QUOTED_ARGUMENTS)
    return fence.replace(QUOTED_ARGUMENTS, '"' + typed + '"')


def paste_new(fence, typed):
    """The NEW paste model: the one `<typed arguments>` line becomes the
    typed text."""
    lines = fence.split("\n")
    hits = [i for i, l in enumerate(lines) if l == TYPED_ARGS_PLACEHOLDER]
    if len(hits) != 1:
        raise AssertionError("want exactly one %r line in the fence, found %d"
                             % (TYPED_ARGS_PLACEHOLDER, len(hits)))
    lines[hits[0]] = typed
    return "\n".join(lines)


def run_typed(script, cwd, shell=tpng.BASH, arguments=None):
    """`script` on stdin of `shell` with an explicit environment: no
    ARGUMENTS variable unless `arguments` is given, CONFIG_PY empty so
    config.py is never started -> (rc, stdout, stderr)."""
    tmpdir = tempfile.mkdtemp(dir=os.path.dirname(os.path.dirname(cwd)))
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
           "VC_ROOT": tccv.PLUGIN_ROOT, "TMPDIR": tmpdir,
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "CONFIG_PY": ""}
    if arguments is not None:
        env["ARGUMENTS"] = arguments
    argv = [shell, "-f", "-s"] if shell == ZSH else [shell, "-s"]
    proc = subprocess.run(argv, input=(script + "\n").encode(), cwd=cwd,
                          env=env, capture_output=True, timeout=CALL_TIMEOUT)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


def typed_workdir(case):
    """A fresh empty working dir two levels below a case-owned temp dir
    -> (workdir, the temp dir that markers() must search)."""
    base = _temp_dir(case, "typed-args-")
    work = os.path.join(base, "c", "w")
    os.makedirs(work)
    return work, base


def live_normalizer():
    return tccv.fence_holding(SCOPE_REL, NORMALIZER_NEEDLE)


def live_config_fence():
    return tccv.fence_holding(CONFIG_REL, CONFIG_NEEDLE)


# (label, fetch the live fence, the needle its 2.15.0 copy holds, the rel)
TYPED_FENCES = (("normalizer", live_normalizer, OLD_NORMALIZER_NEEDLE,
                 SCOPE_REL),
                ("config", live_config_fence, CONFIG_NEEDLE, CONFIG_REL))


def parity_rows():
    """Every typed invocation test_scope_args iterates: FINALIZE_CASES,
    WHOLE_TOKEN_NEGATIVES, REGRESSION_CASES, INVARIANCE_BASES (and the
    `--finalize` suffix and prefix forms TestInvariance builds from them),
    CARRIER_CASES, CARRIER_NEGATIVES, plus R1_INPUT, CARRIER_SANDBOX_INPUT
    and MARKER. Deduplicated, order kept."""
    rows = ([a for a, _ in tsa.FINALIZE_CASES] + list(tsa.WHOLE_TOKEN_NEGATIVES)
            + [a for a, _ in tsa.REGRESSION_CASES]
            + list(tsa.INVARIANCE_BASES)
            + [(b + " --finalize").strip() for b in tsa.INVARIANCE_BASES]
            + [("--finalize " + b).strip() for b in tsa.INVARIANCE_BASES]
            + [a for a, _ in tsa.CARRIER_CASES] + list(tsa.CARRIER_NEGATIVES)
            + [tsa.R1_INPUT, tsa.CARRIER_SANDBOX_INPUT, tsa.MARKER])
    seen, out = set(), []
    for row in rows:
        if row not in seen:
            seen.add(row)
            out.append(row)
    return out


def _normalizer_values(result):
    rc, out, _err = result
    return (rc, tpng.printed(out, "SCOPE_ARGS"),
            tpng.printed(out, "FINALIZE_MODE"),
            tpng.printed(out, "CLOSE_OUT_AFTER_RERUN"))


class TypedArguments(unittest.TestCase):
    """The typed arguments ran as shell code on the 2.15.0 fences; on the
    candidate they arrive as plain text and change nothing else."""

    def old(self, rel, needle):
        return old_fence(materialize_v215_scope(self), rel, needle)

    def assert_old_runs_payload(self, rel, needle):
        fence = self.old(rel, needle)
        for label, payload in TYPED_PAYLOADS:
            with self.subTest(payload=label):
                work, base = typed_workdir(self)
                run_typed(paste_old(fence, payload), work)
                self.assertTrue(tpng.markers(base), "no marker for %s" % label)

    def test_repro_typed_args_old_normalizer_runs_payload(self):
        self.assert_old_runs_payload("phases/review/00-scope.md",
                                     OLD_NORMALIZER_NEEDLE)

    def test_repro_typed_args_old_config_fence_runs_payload(self):
        self.assert_old_runs_payload(CONFIG_REL, CONFIG_NEEDLE)

    def assert_candidate_runs_nothing(self, fence):
        for shell in (tpng.BASH, ZSH):
            for label, payload in TYPED_PAYLOADS:
                with self.subTest(shell=shell, payload=label):
                    work, base = typed_workdir(self)
                    script = paste_new(fence, payload) + "\n" + ARGUMENTS_PROBE
                    rc, out, err = run_typed(script, work, shell)
                    self.assertEqual(tpng.markers(base), [])
                    self.assertEqual(rc, 0, err)
                    self.assertEqual(tpng.printed(out, "ARGUMENTS"), [payload])

    def test_typed_args_candidate_normalizer_runs_nothing(self):
        self.assert_candidate_runs_nothing(live_normalizer())

    def test_typed_args_candidate_config_fence_runs_nothing(self):
        self.assert_candidate_runs_nothing(live_config_fence())

    def test_typed_args_line_break_is_refused(self):
        for label, fetch, _needle, _rel in TYPED_FENCES:
            for shell in (tpng.BASH, ZSH):
                for body in ("main..feat\ntouch %s" % tpng.MARKER,
                             "49 --finalize\r"):
                    with self.subTest(fence=label, shell=shell, body=body):
                        work, base = typed_workdir(self)
                        script = (paste_new(fetch(), body) + "\n"
                                  + ARGUMENTS_PROBE)
                        rc, out, err = run_typed(script, work, shell)
                        self.assertEqual(rc, 1, (out, err))
                        self.assertIn(HALTED, err)
                        self.assertEqual(out, "")
                        self.assertEqual(tpng.markers(base), [])

    def test_typed_args_parity_with_2_15_0(self):
        """Every row test_scope_args iterates (parity_rows) gives the same
        SCOPE_ARGS, FINALIZE_MODE and CLOSE_OUT_AFTER_RERUN on the d5acc19
        fence (ARGUMENTS in the environment) and on the candidate fence
        (the NEW paste model), under each shell in test_scope_args.SHELLS."""
        old = self.old("phases/review/00-scope.md", OLD_NORMALIZER_NEEDLE)
        old = old + "\n" + SCOPE_ARGS_PROBE
        new = live_normalizer() + "\n" + SCOPE_ARGS_PROBE
        work, _base = typed_workdir(self)
        rows = parity_rows()
        self.assertGreater(len(rows), 40)
        for shell in tsa.SHELLS:
            for typed in rows:
                with self.subTest(shell=shell, typed=typed):
                    want = _normalizer_values(
                        run_typed(old, work, shell, arguments=typed))
                    got = _normalizer_values(
                        run_typed(paste_new(new, typed), work, shell))
                    self.assertEqual(want[0], 0, want)
                    self.assertEqual(got, want)

    def test_typed_args_prose_stops_on_a_silent_fence(self):
        sites = [s for s in SILENT_FENCE_SITES if s in TYPED_SILENT_SITES]
        self.assertEqual(sites, list(TYPED_SILENT_SITES))
        self.assertEqual(silent_fence_problems(phases_texts(), sites), [])


# The two typed-argument fences' rows in SILENT_FENCE_SITES.
TYPED_SILENT_SITES = ((SCOPE_REL, "FINALIZE_MODE="), (CONFIG_REL, "ARGS_READ=1"))
TYPED_ARGS_OPENER = "<<'%s'" % TYPED_ARGS_TERMINATOR
CASE_LINE_NEEDLE = 'case "$ARGUMENTS" in *$\'\\n\'*'


def _stop_sentence_span(text, literal):
    """(start, end) of the one STOP sentence for `literal`: from its "If the
    fence prints neither" to the end of its line."""
    head = "If the fence prints neither a `%s` line nor" % literal
    if text.count(head) != 1:
        raise AssertionError("want one %r in the text" % head)
    start = text.index(head)
    return start, text.index("\n", start)


def without_typed_args_lines(fence):
    """The fence with the five here-document lines removed."""
    lines = fence.split("\n")
    at = [i for i, l in enumerate(lines) if TYPED_ARGS_OPENER in l]
    if len(at) != 1:
        raise AssertionError("want one opener line in %r" % fence)
    i = at[0]
    if (lines[i + 1] != TYPED_ARGS_PLACEHOLDER
            or lines[i + 2] != TYPED_ARGS_TERMINATOR
            or not lines[i + 3].startswith("ARGUMENTS=${ARGUMENTS%")
            or CASE_LINE_NEEDLE not in lines[i + 4]):
        raise AssertionError("the five here-document lines are not in place")
    return "\n".join(lines[:i] + lines[i + 5:])


class TypedArgumentsMutants(unittest.TestCase):
    """Each guard of the typed-argument read, taken out, makes its check
    fail. Each mutant first shows the live fence passes the same check."""

    PAYLOAD = "main..$(touch %s)" % tpng.MARKER

    def marker_after(self, script):
        work, base = typed_workdir(self)
        run_typed(script, work)
        return tpng.markers(base)

    def test_mutant_typed_args_heredoc_delimiter_unquoted_trips(self):
        for label, fetch, _needle, _rel in TYPED_FENCES:
            with self.subTest(fence=label):
                live = fetch()
                self.assertEqual(live.count(TYPED_ARGS_OPENER), 1)
                self.assertEqual(
                    self.marker_after(paste_new(live, self.PAYLOAD)), [])
                mutant = live.replace(TYPED_ARGS_OPENER,
                                      "<<" + TYPED_ARGS_TERMINATOR)
                self.assertTrue(
                    self.marker_after(paste_new(mutant, self.PAYLOAD)))

    def test_mutant_typed_args_heredoc_lines_removed_trips(self):
        for label, fetch, _needle, _rel in TYPED_FENCES:
            with self.subTest(fence=label):
                live = fetch()
                self.assertEqual(
                    self.marker_after(paste_new(live, self.PAYLOAD)), [])
                mutant = without_typed_args_lines(live)
                self.assertNotIn(TYPED_ARGS_PLACEHOLDER, mutant)
                self.assertTrue(
                    self.marker_after(paste_old(mutant, self.PAYLOAD)))

    def test_mutant_typed_args_line_break_refusal_removed_trips(self):
        body = "main..feat\nfeat..main"
        for label, fetch, literal in (
                ("normalizer", live_normalizer, "FINALIZE_MODE"),
                ("config", live_config_fence, "ARGS_READ")):
            with self.subTest(fence=label):
                live = fetch()
                work, _base = typed_workdir(self)
                rc, out, err = run_typed(paste_new(live, body), work)
                self.assertEqual((rc, tpng.printed(out, literal)), (1, []))
                self.assertIn(HALTED, err)
                mutant = tpng.without_line(live, CASE_LINE_NEEDLE)
                rc, out, err = run_typed(paste_new(mutant, body), work)
                self.assertEqual(rc, 0, err)
                self.assertEqual(len(tpng.printed(out, literal)), 1, out)

    def test_mutant_typed_args_silent_fence_stop_sentence_removed_trips(self):
        texts = phases_texts()
        self.assertEqual(silent_fence_problems(texts), [])
        for rel, literal in TYPED_SILENT_SITES:
            with self.subTest(site=literal):
                start, end = _stop_sentence_span(texts[rel], literal)
                mutant = dict(texts, **{
                    rel: texts[rel][:start] + texts[rel][end:]})
                problems = silent_fence_problems(mutant)
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("`%s`" % literal, problems[0])
                self.assertTrue(problems[0].startswith(rel + ":"))
                self.assertEqual(
                    silent_fence_problems(mutant, [(SCOPE_REL, "PHASE_DIR=")]),
                    [])


# --------------------------------------------------------------------------- #
# WR-01 (68-REVIEW): what fills the `<typed arguments>` line on a re-entry the
# orchestrator makes itself. The fix loop's Close out re-enters with
# `$ARGUMENTS = "${original_args} --finalize"` and the D-17 Rerun with
# `$ARGUMENTS = "${original_args} --close-out-after-rerun"`; neither token was
# typed by the user, so "exactly as the user typed" alone would drop it.
# --------------------------------------------------------------------------- #
REENTRY_SETS = ('$ARGUMENTS = "${original_args} --finalize"',
                '$ARGUMENTS = "${original_args} --close-out-after-rerun"')
REENTRY_VALUES = ("`${original_args} --finalize`",
                  "`${original_args} --close-out-after-rerun`")
REENTRY_WORD = "re-entry"
FRESH_PHRASE = "fresh invocation"
REENTRY_FILL_SITES = (SCOPE_REL, CONFIG_REL)


def _reentry_sentences(text):
    return [s for s in _sentences(text)
            if FRESH_PHRASE in s and REENTRY_WORD in s
            and all(v in s for v in REENTRY_VALUES)]


def reentry_fill_problems(texts):
    """[] when each typed-arguments site holds one sentence that says the
    line is the user's typed text on a fresh invocation and exactly the
    `$ARGUMENTS` a fix-loop re-entry sets on a re-entry, naming both
    re-entry values, and 50-fix-loop.md still sets those two values."""
    problems = []
    for rel in REENTRY_FILL_SITES:
        text = texts.get(rel)
        if text is None:
            problems.append("%s: file not found" % rel)
            continue
        if not _reentry_sentences(text):
            problems.append("%s: no sentence says what fills the typed "
                            "line on a fix-loop re-entry" % rel)
    loop = texts.get(FIX_LOOP_REL, "")
    for value in REENTRY_SETS:
        if value not in loop:
            problems.append("%s: no longer sets %s" % (FIX_LOOP_REL, value))
    return problems


class TypedArgumentsReentry(unittest.TestCase):
    """The typed line on a fix-loop re-entry is the re-entry's own
    `$ARGUMENTS`, so Close out and the carried close-out reach Phase 0."""

    def test_reentry_fill_rule_is_stated_at_both_sites(self):
        self.assertEqual(reentry_fill_problems(phases_texts()), [])

    def test_reentry_value_reaches_the_normalizer(self):
        # The rule's effect: the re-entry value turns the mode on; the
        # user's original text alone (the misreading) leaves it off.
        rows = (("13 --finalize", "FINALIZE_MODE", "1"),
                ("13 --close-out-after-rerun", "CLOSE_OUT_AFTER_RERUN", "1"),
                ("13", "FINALIZE_MODE", "0"),
                ("13", "CLOSE_OUT_AFTER_RERUN", "0"))
        fence = live_normalizer() + "\n" + SCOPE_ARGS_PROBE
        for shell in (tpng.BASH, ZSH):
            for typed, name, want in rows:
                with self.subTest(shell=shell, typed=typed, name=name):
                    work, _base = typed_workdir(self)
                    rc, out, err = run_typed(paste_new(fence, typed), work,
                                             shell)
                    self.assertEqual(rc, 0, err)
                    self.assertEqual(tpng.printed(out, name), [want])
                    self.assertEqual(tpng.printed(out, "SCOPE_ARGS"), ["13"])

    def test_mutant_reentry_sentence_removed_trips(self):
        texts = phases_texts()
        self.assertEqual(reentry_fill_problems(texts), [])
        for rel in REENTRY_FILL_SITES:
            with self.subTest(site=rel):
                hits = _reentry_sentences(texts[rel])
                self.assertEqual(len(hits), 1, hits)
                mutant = dict(texts, **{rel: texts[rel].replace(hits[0], "")})
                problems = reentry_fill_problems(mutant)
                self.assertEqual(len(problems), 1, problems)
                self.assertTrue(problems[0].startswith(rel + ":"), problems)

    def test_mutant_reentry_value_dropped_trips(self):
        texts = phases_texts()
        for rel in REENTRY_FILL_SITES:
            for value in REENTRY_VALUES:
                with self.subTest(site=rel, value=value):
                    self.assertEqual(texts[rel].count(value), 1)
                    mutant = dict(texts, **{rel: texts[rel].replace(
                        value, "`${original_args}`")})
                    self.assertEqual(len(reentry_fill_problems(mutant)), 1)

    def test_mutant_fix_loop_value_changed_trips(self):
        texts = phases_texts()
        loop = texts[FIX_LOOP_REL]
        for value in REENTRY_SETS:
            with self.subTest(value=value):
                self.assertIn(value, loop)
                mutant = dict(texts, **{FIX_LOOP_REL: loop.replace(
                    value, '$ARGUMENTS = "${original_args}"')})
                self.assertIn("%s: no longer sets %s" % (FIX_LOOP_REL, value),
                              reentry_fill_problems(mutant))


# --------------------------------------------------------------------------- #
# The typed range (999.48) and the typed PR reference.
#
# OLD SIDE (d5acc19): range mode ran `git diff <range>`, Phase 1 ran
# `git diff --stat <range>`, Phase 3's range row ran `git diff ... <range>`
# and PR mode ran `gh pr view <ref>` / `gh pr diff <ref>`, each with the
# typed text pasted where the placeholder stands.
# CANDIDATE: one check fence per mode (`scope_bind.py range` / `pr`) reads
# the typed text from a quoted here-document and prints RANGE= (or PR_REF=
# and PR_TARGET=); every later site substitutes that printed literal inside
# double quotes.
# No test here reaches the network: every PR fence runs with a stub `gh`
# first on PATH, and the only remote-related git command any test runs is
# `git remote add origin` (a config write).
# --------------------------------------------------------------------------- #
RANGE_NEEDLE = 'scope_bind.py" range'
PR_NEEDLE = 'scope_bind.py" pr'
RANGE_PLACEHOLDER = "<range as typed>"
PR_PLACEHOLDER = "<PR reference as typed>"
RANGE_TERMINATOR = "VC_TYPED_RANGE_7f3a"
PR_TERMINATOR = "VC_TYPED_PR_c41d"
NEW_RANGE_DIFF = 'git diff "<range>"'
OLD_RANGE_SNAPSHOT = '--range "<range>"'
OLD_PR_HEAD = "PR_HEAD=$(gh pr view <ref> --json headRefOid"
OLD_PR_DIFF = "gh pr diff <ref> --patch"
OLD_COLLECT_RANGE_ROW = "| range (mode 3) |"
RANGE_TOKEN = "<range>"
REF_TOKEN = "<ref>"
PR_REF_TOKEN = "<pr-ref>"
TRIAGE_REL = "phases/review/10-triage.md"
COLLECT_REL = "phases/review/30-collect-score.md"
FINALIZE_REL = "phases/shared/90-finalize.md"
FIX_LOOP_REL = "phases/review/50-fix-loop.md"
RANGE_LITERAL_PHRASE = "printed after `RANGE=`"
PR_LITERAL_PHRASE = "printed after `PR_REF=`"
PR_MODE_HEAD = "2. **PR mode**"
RANGE_MODE_HEAD = "3. **Range mode**"
GSD_MODE_HEAD = "4. **GSD phase mode**"
SAME_REPO_ORIGIN = "git@github.com:Owner/repo.git"
PR_ADDRESS = "https://github.com/owner/repo/pull/13"
# Typed text the shell would run on 2.15.0. `; :` ends the payload cleanly
# whatever flags the prose puts after the placeholder.
RANGE_PAYLOADS = (("dollar", "main..$(touch %s)" % tpng.MARKER),
                  ("backtick", "main..`touch %s`" % tpng.MARKER),
                  ("separator", "main..feat; touch %s; :" % tpng.MARKER))
RANGE_QUOTE_BREAK = 'main..x"; touch %s; "' % tpng.MARKER
PR_PAYLOADS = (("separator", "1; touch %s; :" % tpng.MARKER),
               ("address", "https://x/o/r/pull/1$(touch %s)" % tpng.MARKER))
RANGE_ACCEPT_ROWS = ("main..feat", "origin/main...HEAD", "main~3..main",
                     "HEAD^..HEAD", "a1b2c3d..e4f5a6b")
RANGE_REFUSE_ROWS = (
    ("dollar", "main..$(touch %s)" % tpng.MARKER),
    ("backtick", "main..`touch %s`" % tpng.MARKER),
    ("quote-break", RANGE_QUOTE_BREAK),
    ("reflog", "HEAD@{1}..HEAD"),
    ("upstream", "main..@{upstream}"),
    ("one-sided", "main.."),
    ("leading-dash", "-x..main"),
    ("two-line", "main..feat\ntouch %s" % tpng.MARKER),
)
PR_REFUSE_ROWS = (
    ("separator", "1; touch %s; :" % tpng.MARKER),
    ("address-dollar", "https://x/o/r/pull/1$(touch %s)" % tpng.MARKER),
    ("path", "https://github.com/o/$(touch %s)/pull/1" % tpng.MARKER),
    ("query", PR_ADDRESS + "?x=$(touch %s)" % tpng.MARKER),
    ("fragment", PR_ADDRESS + "#`touch %s`" % tpng.MARKER),
    ("quote-break", '13"; touch %s; "' % tpng.MARKER),
    ("two-line", "13\ntouch %s" % tpng.MARKER),
)
PR_TAB_ROWS = ("/files", "/commits", "/", "?diff=split", "#diff-0a1b")
# (token, exact text, files it lives in): user-facing messages and a JSON
# example, never a command; exempt from the site locks by exact text.
EXEMPT_TEXTS = (
    (RANGE_TOKEN, "Run `/review <range>` again, then Close out.",
     (FINALIZE_REL,)),
    (REF_TOKEN, "Run `/review <ref>` again, then Close out.",
     (FINALIZE_REL,)),
    (REF_TOKEN, '{"refs": [<ref>,', (FINALIZE_REL, FIX_LOOP_REL)),
)


def _fixture_base(case, prefix):
    """(case-owned temp dir, its `c` subdir): a repo made in `c` sits two
    levels below the temp dir, where run_bash puts its TMPDIR."""
    base = _temp_dir(case, prefix)
    work = os.path.join(base, "c")
    os.makedirs(work)
    return base, work


def range_repo(case):
    """A temp git repo with branches main and feat one commit apart."""
    _base, work = _fixture_base(case, "range-repo-")
    repo = gitfixture.make_repo(work)
    gitfixture.write(repo, "a.txt", "a\n")
    gitfixture.git(repo, "add", "-A")
    gitfixture.git(repo, "commit", "-qm", "base")
    gitfixture.git(repo, "checkout", "-qb", "feat")
    gitfixture.write(repo, "a.txt", "a\nb\n")
    gitfixture.write(repo, "b.txt", "new\n")
    gitfixture.git(repo, "add", "-A")
    gitfixture.git(repo, "commit", "-qm", "feat")
    gitfixture.git(repo, "checkout", "-q", "main")
    return repo


def pr_repo(case, origin):
    """A temp git repo; when `origin` is not None, `git remote add origin
    <origin>` (a config write only; nothing is fetched)."""
    _base, work = _fixture_base(case, "pr-repo-")
    repo = gitfixture.make_repo(work)
    if origin is not None:
        gitfixture.git(repo, "remote", "add", "origin", origin)
    return repo


def _stub_dir(case, prefix):
    return _temp_dir(case, prefix)


def _write_exec(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.chmod(path, 0o755)


def stub_gh(case):
    """A PATH value whose first directory holds a `gh` that prints nothing
    and exits 0."""
    d = _stub_dir(case, "stub-gh-")
    _write_exec(os.path.join(d, "gh"), "#!/bin/sh\nexit 0\n")
    return d + os.pathsep + os.environ.get("PATH", "/usr/bin:/bin")


def recording_stubs(case, names, origin=""):
    """A directory holding one executable per name that appends its
    arguments to `<name>.log` beside it and exits 0; the `git` stub answers
    `remote get-url origin` with `origin`. -> (PATH value, {name: log})."""
    d = _stub_dir(case, "stub-rec-")
    with open(os.path.join(d, "origin.txt"), "w", encoding="utf-8") as fh:
        fh.write(origin + "\n")
    logs = {}
    for name in names:
        script = ('#!/bin/sh\n'
                  'here=$(dirname "$0")\n'
                  'printf \'%%s\\n\' "$*" >> "$here/%s.log"\n' % name)
        if name == "git":
            script += ('if [ "$*" = "remote get-url origin" ]; then '
                       'cat "$here/origin.txt"; fi\n')
        script += "exit 0\n"
        _write_exec(os.path.join(d, name), script)
        logs[name] = os.path.join(d, name + ".log")
    return d + os.pathsep + os.environ.get("PATH", "/usr/bin:/bin"), logs


def log_lines(path):
    """The lines a recording stub logged ([] when it never ran)."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return fh.read().splitlines()


def paste_line(fence, placeholder, typed):
    """`fence` with its one line equal to `placeholder` replaced by the
    typed text (a typed line break stays a line break)."""
    lines = fence.split("\n")
    hits = [i for i, l in enumerate(lines) if l == placeholder]
    if len(hits) != 1:
        raise AssertionError("want exactly one %r line in the fence, found %d"
                             % (placeholder, len(hits)))
    lines[hits[0]] = typed
    return "\n".join(lines)


def range_fence_text():
    """The live range-check fence, exactly as extracted."""
    return tccv.fence_holding(SCOPE_REL, RANGE_NEEDLE)


def pr_fence_text():
    """The live PR-check fence, exactly as extracted."""
    return tccv.fence_holding(SCOPE_REL, PR_NEEDLE)


def new_range(typed, fence=None):
    return paste_line(fence if fence is not None else range_fence_text(),
                      RANGE_PLACEHOLDER, typed)


def new_pr(typed, fence=None):
    return paste_line(fence if fence is not None else pr_fence_text(),
                      PR_PLACEHOLDER, typed)


def mode_section(text, head, next_head):
    """The prose of one mode of 00-scope.md: from `head` to `next_head`."""
    if text.count(head) != 1 or text.count(next_head) != 1:
        raise AssertionError("want one %r and one %r" % (head, next_head))
    return text[text.index(head):text.index(next_head)]


def mode_journey(section, placeholder, literal_name, tokens, typed, cwd,
                 extra_env=None):
    """Run every Bash fence of one mode section in order, each in its own
    shell, as the model would: the check fence (the one holding the
    `placeholder` line) gets the typed text; every later fence gets the
    literal the check printed after `<literal_name>=` (the typed text when
    no check fence ran) in place of each of `tokens`. Stops at the first
    non-zero exit. -> {"refused_at": index or None, "ran": n, "literal":
    printed literal or None, "results": [...]}"""
    literal = None
    results = []
    for i, (_, body) in enumerate(tccv.bash_fences(section)):
        if placeholder in body.split("\n"):
            script = paste_line(body, placeholder, typed)
        else:
            script = body
            for token in tokens:
                script = script.replace(
                    token, literal if literal is not None else typed)
        result = tpng.run_bash(script, cwd, extra_env)
        results.append(result)
        if placeholder in body.split("\n"):
            found = tpng.printed(result[1], literal_name)
            literal = found[0] if len(found) == 1 else None
        if result[0] != 0:
            return {"refused_at": i, "ran": i + 1, "literal": literal,
                    "results": results}
    return {"refused_at": None, "ran": len(results), "literal": literal,
            "results": results}


def journey_refusal_problems(journey):
    """[] when the journey stopped at its first fence."""
    if journey["refused_at"] == 0:
        return []
    return ["not refused (stopped at %r after %d fences)"
            % (journey["refused_at"], journey["ran"])]


def range_journey(text, typed, cwd):
    return mode_journey(mode_section(text, RANGE_MODE_HEAD, GSD_MODE_HEAD),
                        RANGE_PLACEHOLDER, "RANGE", (RANGE_TOKEN,), typed, cwd)


def pr_journey(text, typed, cwd, path):
    return mode_journey(mode_section(text, PR_MODE_HEAD, RANGE_MODE_HEAD),
                        PR_PLACEHOLDER, "PR_REF", (PR_REF_TOKEN, REF_TOKEN),
                        typed, cwd, {"PATH": path})


def without_fence(text, needle):
    """`text` with the one ``` fence holding `needle` removed (a mutant)."""
    lines = text.split("\n")
    hits = [i for i, l in enumerate(lines) if needle in l]
    if len(hits) != 1:
        raise AssertionError("want one line holding %r" % needle)
    start = hits[0]
    while not lines[start].lstrip().startswith("```"):
        start -= 1
    end = hits[0]
    while not lines[end].lstrip().startswith("```"):
        end += 1
    return "\n".join(lines[:start] + lines[end + 1:])


def _placeholder_lines(texts, token):
    """(problems, [(rel, line number, line)]) for every line under phases/
    holding `token` once the exempt texts listed for it are removed from
    lines of their own files. A listed exempt text its file no longer holds
    is a problem, so an exemption cannot outlive its text."""
    exempts = [(text, files) for tok, text, files in EXEMPT_TEXTS
               if tok == token]
    problems = []
    for text, files in exempts:
        for rel in files:
            if text not in texts.get(rel, ""):
                problems.append("exempt text not found: %s" % rel)
    found = []
    for rel in sorted(texts):
        for n, line in enumerate(texts[rel].split("\n"), 1):
            for text, files in exempts:
                if rel in files:
                    line = line.replace(text, "")
            if token in line:
                found.append((rel, n, line))
    return problems, found


def _unquoted(line, token):
    """True when some `token` in `line` is not immediately wrapped in
    double quotes."""
    at = line.find(token)
    while at >= 0:
        if (line[at - 1:at] != '"'
                or line[at + len(token):at + len(token) + 1] != '"'):
            return True
        at = line.find(token, at + 1)
    return False


def _literal_phrase_problems(texts, token, phrase):
    problems = []
    quoted = '"%s"' % token
    if not any(quoted in t for t in texts.values()):
        problems.append("no %s site found (lock is vacuous)" % quoted)
    for rel in sorted(texts):
        if quoted in texts[rel] and phrase not in texts[rel]:
            problems.append("%s: holds %s but never says it is the literal "
                            "%s" % (rel, quoted, phrase))
    return problems


def range_site_problems(texts):
    """Every `<range>` under phases/ is a quoted printed literal: each one
    sits inside double quotes and each file using it says it is the literal
    printed after `RANGE=`. Looks at `<range>` only."""
    problems, found = _placeholder_lines(texts, RANGE_TOKEN)
    for rel, n, line in found:
        if _unquoted(line, RANGE_TOKEN):
            problems.append("%s:%d: <range> not inside double quotes"
                            % (rel, n))
    return problems + _literal_phrase_problems(texts, RANGE_TOKEN,
                                               RANGE_LITERAL_PHRASE)


def pr_site_problems(texts):
    """No bare `<ref>` placeholder is left under phases/ and every
    `<pr-ref>` sits inside double quotes in a file that says it is the
    literal printed after `PR_REF=`. Looks at `<ref>` and `<pr-ref>`
    only."""
    problems, found = _placeholder_lines(texts, REF_TOKEN)
    for rel, n, _line in found:
        problems.append("%s:%d: bare <ref> placeholder" % (rel, n))
    _none, found = _placeholder_lines(texts, PR_REF_TOKEN)
    for rel, n, line in found:
        if _unquoted(line, PR_REF_TOKEN):
            problems.append("%s:%d: <pr-ref> not inside double quotes"
                            % (rel, n))
    return problems + _literal_phrase_problems(texts, PR_REF_TOKEN,
                                               PR_LITERAL_PHRASE)


def _old_command(text, needle, open_, close):
    """The command between `open_` and `close` on the one line of `text`
    holding `needle`."""
    hits = [l for l in text.split("\n") if needle in l]
    if len(hits) != 1:
        raise AssertionError("want one line holding %r, found %d"
                             % (needle, len(hits)))
    line = hits[0]
    start = line.index(open_) + len(open_)
    return line[start:line.index(close, start)]


class Repro999_48(unittest.TestCase):
    """999.48 and the PR-reference exposure on the literal 2.15.0 prose.
    These run only old code, so they pass before and after the repair."""

    def setUp(self):
        self.old_root = materialize_v215_scope(self)

    def assert_marker(self, script, extra_env=None):
        repo = range_repo(self)
        tpng.run_bash(script, repo, extra_env)
        base = os.path.dirname(os.path.dirname(repo))
        self.assertTrue(tpng.markers(base), "no marker for %r" % script)

    def test_repro_999_48_old_range_fence_runs_payload(self):
        fence = old_fence(self.old_root, "phases/review/00-scope.md",
                          OLD_RANGE_DIFF)
        for label, payload in RANGE_PAYLOADS:
            with self.subTest(payload=label):
                self.assert_marker(
                    tccv.substitute(fence, [(RANGE_TOKEN, payload)]))
        # The snapshot fence's quoted `"<range>"` breaks on a quote.
        snap = old_fence(self.old_root, "phases/review/00-scope.md",
                         OLD_RANGE_SNAPSHOT)
        with self.subTest(payload="quote-break"):
            self.assert_marker(
                tccv.substitute(snap, [(RANGE_TOKEN, RANGE_QUOTE_BREAK)]))

    def test_repro_999_48_old_collect_row_runs_payload(self):
        collect = _old_command(old_text(self.old_root, COLLECT_REL),
                               OLD_COLLECT_RANGE_ROW, "`", "`")
        triage = _old_command(old_text(self.old_root, TRIAGE_REL),
                              RANGE_TOKEN, "{{", "}}")
        self.assertTrue(collect.startswith("git diff --no-color"), collect)
        self.assertEqual(triage, "git diff --stat <range>")
        for name, command in (("collect", collect), ("triage", triage)):
            for label, payload in RANGE_PAYLOADS:
                with self.subTest(site=name, payload=label):
                    self.assert_marker(
                        tccv.substitute(command, [(RANGE_TOKEN, payload)]))

    def test_repro_pr_ref_old_fences_run_payload(self):
        path = stub_gh(self)
        for needle in (OLD_PR_HEAD, OLD_PR_DIFF):
            fence = old_fence(self.old_root, "phases/review/00-scope.md",
                              needle)
            for label, payload in PR_PAYLOADS:
                with self.subTest(fence=needle, payload=label):
                    self.assert_marker(
                        tccv.substitute(fence, [(REF_TOKEN, payload)]),
                        {"PATH": path})


class RangeFence(unittest.TestCase):
    """The candidate range check, run as extracted."""

    def test_range_allowlist_fence_accepts_and_prints_literal(self):
        for typed in RANGE_ACCEPT_ROWS:
            with self.subTest(typed=typed):
                work, _base = typed_workdir(self)
                rc, out, err = tpng.run_bash(new_range(typed), work)
                self.assertEqual((rc, err), (0, ""))
                self.assertEqual(out, "RANGE=%s\n" % typed)

    def test_range_allowlist_fence_refuses_and_runs_nothing(self):
        text = tccv.read_rel(SCOPE_REL)
        for label, typed in RANGE_REFUSE_ROWS:
            with self.subTest(typed=label):
                repo = range_repo(self)
                journey = range_journey(text, typed, repo)
                self.assertEqual(journey_refusal_problems(journey), [])
                rc, out, err = journey["results"][0]
                self.assertEqual(rc, 1)
                self.assertEqual(tpng.printed(out, "RANGE"), [])
                self.assertEqual(err, scope_bind.HALT_RANGE)
                self.assertEqual(
                    tpng.markers(os.path.dirname(os.path.dirname(repo))), [])

    def test_range_allowlist_fence_runs_on_finalize_without_network(self):
        path, logs = recording_stubs(self, ("gh", "git"))
        work, _base = typed_workdir(self)
        rc, out, err = tpng.run_bash(new_range("main..feat"), work,
                                     {"PATH": path, "FINALIZE_MODE": "1"})
        self.assertEqual((rc, out, err), (0, "RANGE=main..feat\n", ""))
        self.assertEqual(log_lines(logs["gh"]), [])
        self.assertEqual(log_lines(logs["git"]), [])

    def test_range_and_pr_fences_print_their_literal_in_both_shells(self):
        path = stub_gh(self)
        for shell in (tpng.BASH, ZSH):
            with self.subTest(shell=shell, fence="range"):
                work, _base = typed_workdir(self)
                rc, out, err = run_shell(shell, new_range("main..feat"), work)
                self.assertEqual(rc, 0, err)
                self.assertEqual(tpng.printed(out, "RANGE"), ["main..feat"])
            with self.subTest(shell=shell, fence="pr"):
                repo = pr_repo(self, SAME_REPO_ORIGIN)
                rc, out, err = run_shell(shell, new_pr("13"), repo,
                                         {"PATH": path})
                self.assertEqual(rc, 0, err)
                self.assertEqual(tpng.printed(out, "PR_REF"), ["13"])
                self.assertEqual(tpng.printed(out, "PR_TARGET"), ["13"])

    def test_range_prose_stops_on_a_silent_fence(self):
        self.assertIn(RANGE_SILENT_SITE, SILENT_FENCE_SITES)
        self.assertEqual(
            silent_fence_problems(phases_texts(), [RANGE_SILENT_SITE]), [])

    def test_range_sites_are_quoted_printed_literals(self):
        self.assertEqual(range_site_problems(phases_texts()), [])

    def test_range_accepted_diff_equals_2_15_0(self):
        old = old_fence(materialize_v215_scope(self),
                        "phases/review/00-scope.md", OLD_RANGE_DIFF)
        new = tccv.fence_holding(SCOPE_REL, NEW_RANGE_DIFF)
        repo = range_repo(self)
        for typed in ("main..feat", "main...feat", "feat...main"):
            with self.subTest(range=typed):
                want = tpng.run_bash(
                    tccv.substitute(old, [(RANGE_TOKEN, typed)]), repo)
                got = tpng.run_bash(
                    tccv.substitute(new, [(RANGE_TOKEN, typed)]), repo)
                self.assertEqual(want[0], 0, want)
                self.assertTrue(want[1].strip() or typed == "feat...main",
                                want)
                self.assertEqual(got, want)


class PrFence(unittest.TestCase):
    """The candidate PR-reference check, run as extracted."""

    def run_pr(self, typed, origin=SAME_REPO_ORIGIN, fence=None):
        repo = pr_repo(self, origin)
        return tpng.run_bash(new_pr(typed, fence), repo,
                             {"PATH": stub_gh(self)})

    def assert_pr(self, result, ref, target):
        rc, out, err = result
        self.assertEqual((rc, err), (0, ""), out)
        self.assertEqual(out, "PR_REF=%s\nPR_TARGET=%s\n" % (ref, target))

    def test_pr_ref_fence_accepts_and_prints_literal(self):
        self.assert_pr(self.run_pr("13"), "13", "13")
        self.assert_pr(self.run_pr(PR_ADDRESS), PR_ADDRESS, "13")

    def test_pr_ref_fence_refuses_and_runs_nothing(self):
        text = tccv.read_rel(SCOPE_REL)
        path = stub_gh(self)
        for label, typed in PR_REFUSE_ROWS:
            with self.subTest(typed=label):
                repo = pr_repo(self, SAME_REPO_ORIGIN)
                journey = pr_journey(text, typed, repo, path)
                self.assertEqual(journey_refusal_problems(journey), [])
                rc, out, err = journey["results"][0]
                self.assertEqual(rc, 1)
                self.assertEqual(tpng.printed(out, "PR_REF"), [])
                self.assertEqual(err, scope_bind.HALT_PR)
                self.assertEqual(
                    tpng.markers(os.path.dirname(os.path.dirname(repo))), [])

    def test_pr_ref_fence_number_and_same_repo_address_print_one_identity(self):
        for typed in ("13", PR_ADDRESS,
                      "https://GitHub.com/OWNER/Repo/pull/13"):
            with self.subTest(typed=typed):
                _rc, out, err = self.run_pr(typed)
                self.assertEqual(tpng.printed(out, "PR_TARGET"), ["13"], err)
                self.assertEqual(tpng.printed(out, "PR_REF"), [typed])

    def test_pr_ref_fence_tab_address_is_accepted_and_trimmed(self):
        for tail in PR_TAB_ROWS:
            with self.subTest(tail=tail):
                self.assert_pr(self.run_pr(PR_ADDRESS + tail), PR_ADDRESS,
                               "13")

    def test_pr_ref_fence_other_repo_address_is_distinct(self):
        result = self.run_pr(PR_ADDRESS, origin="git@github.com:other/thing.git")
        self.assert_pr(result, PR_ADDRESS, "github.com/owner/repo#13")

    def test_pr_ref_fence_no_origin_remote_is_distinct(self):
        for label, origin in (("no remote", None),
                              ("local path", "/srv/git/repo.git")):
            with self.subTest(origin=label):
                self.assert_pr(self.run_pr(PR_ADDRESS, origin=origin),
                               PR_ADDRESS, "github.com/owner/repo#13")
        # A number stays the number either way.
        self.assert_pr(self.run_pr("13", origin=None), "13", "13")

    def test_pr_ref_fence_same_repo_check_is_local(self):
        path, logs = recording_stubs(self, ("gh", "git"),
                                     origin="git@github.com:owner/repo.git")
        work, _base = typed_workdir(self)
        rc, out, err = tpng.run_bash(new_pr(PR_ADDRESS), work,
                                     {"PATH": path})
        self.assertEqual((rc, err), (0, ""))
        self.assertEqual(tpng.printed(out, "PR_TARGET"), ["13"])
        self.assertEqual(log_lines(logs["gh"]), [])
        self.assertEqual(log_lines(logs["git"]), ["remote get-url origin"])

    def test_pr_ref_prose_stops_on_a_silent_fence(self):
        self.assertIn(PR_SILENT_SITE, SILENT_FENCE_SITES)
        self.assertEqual(
            silent_fence_problems(phases_texts(), [PR_SILENT_SITE]), [])

    def test_pr_ref_sites_are_quoted_printed_literals(self):
        self.assertEqual(pr_site_problems(phases_texts()), [])



def _without_stop_sentence(texts, site):
    """`texts` with only the STOP sentence of `site` removed."""
    rel, literal = site
    phrase = "neither a `%s` line nor" % literal
    hits = [s for s in _sentences(texts[rel]) if phrase in s and "STOP" in s]
    if len(hits) != 1 or texts[rel].count(hits[0]) != 1:
        raise AssertionError("want one STOP sentence for %r" % literal)
    return dict(texts, **{rel: texts[rel].replace(hits[0], "")})


def _marker_after(case, script, extra_env=None):
    work, base = typed_workdir(case)
    tpng.run_bash(script, work, extra_env)
    return tpng.markers(base)


class RangeFenceMutants(unittest.TestCase):
    """Each guard of the range check, taken out, makes its check fail. Each
    mutant first shows the live text passes the same check."""

    PAYLOAD = "main..$(touch %s)" % tpng.MARKER

    def test_mutant_range_site_unquoted_trips(self):
        texts = phases_texts()
        self.assertEqual(range_site_problems(texts), [])
        text = texts[SCOPE_REL]
        self.assertEqual(text.count(NEW_RANGE_DIFF), 1)
        mutant = dict(texts, **{SCOPE_REL: text.replace(
            NEW_RANGE_DIFF, "git diff " + RANGE_TOKEN)})
        problems = range_site_problems(mutant)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith(SCOPE_REL + ":"), problems)
        self.assertIn("not inside double quotes", problems[0])

    def test_mutant_range_check_fence_removed_trips(self):
        text = tccv.read_rel(SCOPE_REL)
        live = range_journey(text, "HEAD@{1}..HEAD", range_repo(self))
        self.assertEqual(journey_refusal_problems(live), [])
        mutant = without_fence(text, RANGE_NEEDLE)
        self.assertNotIn(RANGE_NEEDLE, mutant)
        journey = range_journey(mutant, "HEAD@{1}..HEAD", range_repo(self))
        problems = journey_refusal_problems(journey)
        self.assertEqual(len(problems), 1, journey)
        self.assertTrue(problems[0].startswith("not refused"), problems)

    def test_mutant_range_heredoc_unquoted_trips(self):
        quoted = "<<'%s'" % RANGE_TERMINATOR
        live = range_fence_text()
        self.assertEqual(live.count(quoted), 1)
        self.assertEqual(_marker_after(self, new_range(self.PAYLOAD, live)),
                         [])
        mutant = live.replace(quoted, "<<" + RANGE_TERMINATOR)
        self.assertTrue(_marker_after(self, new_range(self.PAYLOAD, mutant)))

    def test_mutant_range_heredoc_terminator_indented_trips(self):
        text = tccv.read_rel(SCOPE_REL)
        line = "\n%s\n" % RANGE_TERMINATOR
        self.assertEqual(text.count(line), 1)
        mutant = text.replace(line, "\n   %s\n" % RANGE_TERMINATOR)
        self.assertTrue(heredoc_column_problems({SCOPE_REL: mutant}))
        bodies = [b for _, b in tccv.bash_fences(mutant) if RANGE_NEEDLE in b]
        self.assertEqual(len(bodies), 1)
        work, _base = typed_workdir(self)
        # The silent failure the column rule exists for: success, nothing.
        assert_silent_heredoc_run(
            self, tpng.run_bash(new_range("main..feat", bodies[0]), work),
            RANGE_TERMINATOR)

    def test_mutant_range_silent_fence_stop_sentence_removed_trips(self):
        sites = [s for s in SILENT_FENCE_SITES if s != PR_SILENT_SITE]
        texts = phases_texts()
        self.assertEqual(silent_fence_problems(texts, sites), [])
        problems = silent_fence_problems(
            _without_stop_sentence(texts, RANGE_SILENT_SITE), sites)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith(SCOPE_REL + ":"), problems)
        self.assertIn("`RANGE=`", problems[0])



REMOTE_ARG = '--remote "$(git remote get-url origin 2>/dev/null)"'
ONE_REVIEW_PHRASE = "are the same review"
ONE_FORM_ADVICE = "use the same form"


def same_repo_identity_problems(case, fence):
    """[] when, in a repository whose origin names it, the PR number and
    that repository's web address print one PR_TARGET= (the number)."""
    repo = pr_repo(case, SAME_REPO_ORIGIN)
    path = stub_gh(case)
    targets = {}
    for typed in ("13", PR_ADDRESS):
        _rc, out, _err = tpng.run_bash(new_pr(typed, fence), repo,
                                       {"PATH": path})
        targets[typed] = tpng.printed(out, "PR_TARGET")
    if targets["13"] == ["13"] and targets[PR_ADDRESS] == ["13"]:
        return []
    return ["the number and the address print different identities: %r"
            % targets]


def one_review_problems(text):
    problems = []
    if text.count(ONE_REVIEW_PHRASE) != 1:
        problems.append("00-scope.md does not say once that a number and "
                        "this repository's address %s" % ONE_REVIEW_PHRASE)
    if ONE_FORM_ADVICE in text:
        problems.append("00-scope.md still tells the user to %s"
                        % ONE_FORM_ADVICE)
    return problems


class PrFenceMutants(unittest.TestCase):
    """Each guard of the PR-reference check, taken out, makes its check
    fail. Each mutant first shows the live text passes the same check."""

    PAYLOAD = "13$(touch %s)" % tpng.MARKER

    def test_mutant_pr_ref_site_unquoted_trips(self):
        texts = phases_texts()
        self.assertEqual(pr_site_problems(texts), [])
        quoted = 'gh pr diff "%s" --patch' % PR_REF_TOKEN
        text = texts[SCOPE_REL]
        self.assertEqual(text.count(quoted), 1)
        mutant = dict(texts, **{SCOPE_REL: text.replace(
            quoted, "gh pr diff %s --patch" % PR_REF_TOKEN)})
        problems = pr_site_problems(mutant)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith(SCOPE_REL + ":"), problems)
        self.assertIn("<pr-ref> not inside double quotes", problems[0])
        # The range lock looks at <range> only.
        self.assertEqual(range_site_problems(mutant), [])

    def test_mutant_pr_check_fence_removed_trips(self):
        text = tccv.read_rel(SCOPE_REL)
        path = stub_gh(self)
        typed = "13$(touch %s)" % tpng.MARKER
        live = pr_journey(text, typed, pr_repo(self, SAME_REPO_ORIGIN), path)
        self.assertEqual(journey_refusal_problems(live), [])
        mutant = without_fence(text, PR_NEEDLE)
        self.assertNotIn(PR_NEEDLE, mutant)
        repo = pr_repo(self, SAME_REPO_ORIGIN)
        journey = pr_journey(mutant, typed, repo, path)
        # Without the check fence the typed text reaches `gh pr view` in the
        # PR-head fence and its `$(...)` runs. Since 71-10 that fence's
        # prhead.py refuses the unchecked reference too, but only after the
        # command already ran: the marker is the trip.
        self.assertGreaterEqual(journey["ran"], 1, journey)
        self.assertTrue(
            tpng.markers(os.path.dirname(os.path.dirname(repo))))

    def test_mutant_pr_heredoc_unquoted_trips(self):
        quoted = "<<'%s'" % PR_TERMINATOR
        live = pr_fence_text()
        self.assertEqual(live.count(quoted), 1)
        env = {"PATH": stub_gh(self)}
        self.assertEqual(
            _marker_after(self, new_pr(self.PAYLOAD, live), env), [])
        mutant = live.replace(quoted, "<<" + PR_TERMINATOR)
        self.assertTrue(_marker_after(self, new_pr(self.PAYLOAD, mutant), env))

    def test_mutant_pr_heredoc_terminator_indented_trips(self):
        text = tccv.read_rel(SCOPE_REL)
        line = "\n%s\n" % PR_TERMINATOR
        self.assertEqual(text.count(line), 1)
        mutant = text.replace(line, "\n   %s\n" % PR_TERMINATOR)
        self.assertTrue(heredoc_column_problems({SCOPE_REL: mutant}))
        bodies = [b for _, b in tccv.bash_fences(mutant) if PR_NEEDLE in b]
        self.assertEqual(len(bodies), 1)
        work, _base = typed_workdir(self)
        assert_silent_heredoc_run(
            self, tpng.run_bash(new_pr("13", bodies[0]), work,
                                {"PATH": stub_gh(self)}),
            PR_TERMINATOR)

    def test_mutant_pr_silent_fence_stop_sentence_removed_trips(self):
        sites = [s for s in SILENT_FENCE_SITES if s != RANGE_SILENT_SITE]
        texts = phases_texts()
        self.assertEqual(silent_fence_problems(texts, sites), [])
        problems = silent_fence_problems(
            _without_stop_sentence(texts, PR_SILENT_SITE), sites)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith(SCOPE_REL + ":"), problems)
        self.assertIn("`PR_REF=`", problems[0])

    def test_mutant_pr_remote_argument_emptied_trips(self):
        live = pr_fence_text()
        self.assertEqual(live.count(REMOTE_ARG), 1)
        self.assertEqual(same_repo_identity_problems(self, live), [])
        mutant = live.replace(REMOTE_ARG, '--remote ""')
        problems = same_repo_identity_problems(self, mutant)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith("the number and the address"))

    def test_pr_mode_prose_says_number_and_address_are_one_review(self):
        self.assertEqual(one_review_problems(tccv.read_rel(SCOPE_REL)), [])

    def test_mutant_pr_prose_one_form_advice_restored_trips(self):
        text = tccv.read_rel(SCOPE_REL)
        self.assertEqual(one_review_problems(text), [])
        mutant = text.replace(
            "A PR number and a web address for this repository's pull "
            "request are the same review: either form resumes the saved "
            "progress and either form can close it out.",
            "Always use the same form of the reference (the number or the "
            "address) for every run of one review.")
        self.assertNotEqual(mutant, text)
        self.assertEqual(len(one_review_problems(mutant)), 2)


# --------------------------------------------------------------------------- #
# The narrowed `--all` scope (999.45, OQ-4). On 2.15.0 nothing sets
# `$NARROW` inside a Bash call, so in a fresh shell the state-key fence
# hashes every narrow to the whole-tree key and the selection fence selects
# the whole tree. The candidate's guard fence prints `NARROW=`; every later
# fence takes that printed literal in place of `"<narrow>"`.
# --------------------------------------------------------------------------- #
SCOPE_ALL_REL = "phases/review/00-scope-all.md"
ALL_STATE_REL = tccv.ALL_STATE_REL
NARROW_PLACEHOLDER = "<narrow as typed>"
NARROW_LITERAL = '"<narrow>"'
NARROW_TERMINATOR = "VC_TYPED_NARROW_e2a7"
GUARD_NARROW_NEEDLE = "printf 'NARROW=%s"
STATE_ALL_NEEDLE = "statepath.py"
SELECT_NEEDLE = "PATHSPEC=()"
CONTAIN_NEEDLE = "LITERAL_PREFIX="
LINE_BREAK_NEEDLE = "holds a line break"
NARROW_BIND_LINE = 'NARROW="<narrow>"'
# Frozen 2.15.0 needles of the two guard stages (each its own fence there).
OLD_STAGE_I_NEEDLE = "Invalid --all path/glob (absolute"
OLD_STAGE_II_NEEDLE = "grep -Eq '^[A-Za-z0-9._*/-]+$'"
ALL_BRANCH = "feat/x"
ALL_FILES = ("src/api/a.py", "src/web/b.py", "top.py")
SYMLINK_ESCAPE = "out/x"
CONTAIN_REFUSAL = "--all narrow scope escaped the repo root — refusing."
NARROW_SILENT_SITE = (SCOPE_ALL_REL, "NARROW=")
EMPTY_NARROW_PHRASE = "`<narrow>` is the empty string"
EMPTY_NARROW_RULE = "ONLY when no narrow was typed"
UNQUOTED_TOKEN_PHRASE = "without surrounding quotes"
WHOLE_TREE_STATE_DIR = ".turingmind/state/format-53/by-mode/all"
# WR-03 (68-REVIEW, owner ruling 2026-11-29): the whole-tree `--all` scope
# token holds `:`, which the narrow allowlist (00-scope-all.md (ii),
# `^[A-Za-z0-9._*/-]+$`) refuses, so no allowed narrow can hash to the
# whole-tree key. On 2.15.0 the token was `whole-tree`, a legal folder name.
WHOLE_TREE_SCOPE_TOKEN = ":whole-tree"
WHOLE_TREE_TOKEN_LINE = ('[ -n "$SCOPE_TOKEN" ] || SCOPE_TOKEN="%s"'
                         % WHOLE_TREE_SCOPE_TOKEN)
NARROW_NAMED_WHOLE_TREE = "whole-tree"

# (label, typed narrow, refused by 2.15.0 when NARROW was set in the shell)
NARROW_REFUSE_ROWS = (
    ("dollar", "$(touch %s)" % tpng.MARKER, True),
    ("backtick", "a`touch %s`b" % tpng.MARKER, True),
    ("double-quote", 'a"b', True),
    ("pasted-double-quotes", '"src/api"', True),
    ("pasted-single-quotes", "'src/api'", True),
    ("traversal", "../x", True),
    ("option", "-x", True),
    ("absolute", "/etc", True),
    ("pathspec-magic", ":(top)*", True),
    ("space", "a b", True),
    ("two-lines", "src/api\nsrc/web", False),
)


class ScopeRefused(Exception):
    """The guard fence refused the typed narrow (non-zero exit)."""

    def __init__(self, result):
        super().__init__(result[1] + result[2])
        self.result = result


class ScopeStop(Exception):
    """The guard fence printed neither `NARROW=` nor a refusal: STOP."""

    def __init__(self, result):
        super().__init__("silent guard: %r" % (result,))
        self.result = result


def narrow_literal_for(typed, guard_run):
    """The prose rule for the narrow every later `--all` fence uses.
    No narrow typed -> "" without running the guard. Otherwise the guard
    runs once: exactly one `NARROW=` line on exit 0 -> its value; a
    non-zero exit -> ScopeRefused; anything else -> ScopeStop (a silent
    guard never means the whole tree)."""
    if typed == "":
        return ""
    result = guard_run(typed)
    rc, out, _err = result
    if rc != 0:
        raise ScopeRefused(result)
    found = tpng.printed(out, "NARROW")
    if len(found) == 1:
        return found[0]
    raise ScopeStop(result)


def all_repo(case, symlink=False):
    """A temp git repo on branch feat/x tracking ALL_FILES; with `symlink`,
    also a tracked symlink `out` to a directory outside the repository."""
    _base, work = _fixture_base(case, "all-repo-")
    repo = gitfixture.make_repo(work)
    for rel in ALL_FILES:
        gitfixture.write(repo, rel, "x = 1\n")
    if symlink:
        os.symlink(_temp_dir(case, "outside-"), os.path.join(repo, "out"))
    gitfixture.git(repo, "add", "-A")
    gitfixture.git(repo, "commit", "-qm", "all")
    gitfixture.git(repo, "checkout", "-qb", ALL_BRANCH)
    return repo


def load_statepath(path, name):
    """statepath.py imported from `path` under module name `name`."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def all_key(module, narrow):
    """The `--all` key `module` gives repo `repo` on ALL_BRANCH."""
    path, reason = module.resolve_current("all", repo="repo",
                                          branch=ALL_BRANCH, narrow=narrow)
    if path is None:
        raise AssertionError("statepath refused %r: %s" % (narrow, reason))
    return path


def candidate_all_key(module, narrow):
    """The `--all` key the candidate fence binds for the printed narrow
    literal: the narrow itself, or WHOLE_TREE_SCOPE_TOKEN for the whole
    tree (05-state-all.md, WR-03)."""
    return all_key(module, narrow or WHOLE_TREE_SCOPE_TOKEN)


def live_statepath():
    return load_statepath(os.path.join(SCRIPTS_DIR, "statepath.py"),
                          "statepath_live_68_07")


def guard_narrow_text():
    """The live narrow guard fence, exactly as extracted."""
    return tccv.fence_holding(SCOPE_ALL_REL, GUARD_NARROW_NEEDLE)


def new_guard(typed, fence=None):
    return paste_line(fence if fence is not None else guard_narrow_text(),
                      NARROW_PLACEHOLDER, typed)


def bind_narrow(fence, literal):
    """`fence` with `"<narrow>"` replaced by the printed literal."""
    return tccv.substitute(fence, [(NARROW_LITERAL, '"%s"' % literal)])


def state_all_text():
    return tccv.fence_holding(ALL_STATE_REL, STATE_ALL_NEEDLE)


def select_text():
    return tccv.fence_holding(SCOPE_ALL_REL, SELECT_NEEDLE)


def contain_text():
    return tccv.fence_holding(SCOPE_ALL_REL, CONTAIN_NEEDLE)


def state_file_of(result):
    rc, out, err = result
    if rc != 0:
        raise AssertionError("state-key fence failed: %r" % (result,))
    return tccv.printed_literal(out, "STATE_FILE")


def review_set_of(result):
    rc, out, err = result
    if rc != 0:
        raise AssertionError("selection fence failed: %r" % (result,))
    return json.loads(out)["review_set"]


SELECT_ENV = {"INCLUDE_DOCS": "0"}


def all_journey(typed, cwd, ran, guard_fence=None, select_fence=None,
                state_fence=None):
    """Every `--all` fence in order, each in its own shell, as the model
    runs them: the guard (only when a narrow was typed), the containment
    fence (likewise), the selection fence and the state-key fence, each
    later one given the printed literal. `ran` collects the fence names.
    -> {"literal", "review_set", "state_file"}; ScopeRefused / ScopeStop
    propagate before any later fence runs."""
    def guard_run(t):
        ran.append("guard")
        return tpng.run_bash(new_guard(t, guard_fence), cwd)

    literal = narrow_literal_for(typed, guard_run)
    if typed:
        ran.append("contain")
        result = tpng.run_bash(bind_narrow(contain_text(), literal), cwd)
        if result[0] != 0:
            raise ScopeRefused(result)
    ran.append("select")
    review_set = review_set_of(tpng.run_bash(
        bind_narrow(select_fence or select_text(), literal), cwd, SELECT_ENV))
    ran.append("state")
    state_file = state_file_of(tpng.run_bash(
        bind_narrow(state_fence or state_all_text(), literal), cwd))
    return {"literal": literal, "review_set": review_set,
            "state_file": state_file}


def old_guard_refusal(root, typed, cwd):
    """The 2.15.0 two-stage guard (its stage (i) and stage (ii) fences, in
    order, each in its own shell) with NARROW set in the shell, as a same-
    shell run would have it -> the refusing fence's stdout, or None."""
    for needle in (OLD_STAGE_I_NEEDLE, OLD_STAGE_II_NEEDLE):
        rc, out, _err = tpng.run_bash(old_fence(root, SCOPE_ALL_REL, needle),
                                      cwd, {"NARROW": typed})
        if rc != 0:
            return out
    return None


def empty_narrow_problems(text):
    """[] when one sentence ties the empty `<narrow>` to no narrow typed."""
    if any(EMPTY_NARROW_PHRASE in s and EMPTY_NARROW_RULE in s
           for s in _sentences(text)):
        return []
    return ["00-scope-all.md: no sentence ties %s to %r"
            % (EMPTY_NARROW_PHRASE, EMPTY_NARROW_RULE)]


class ReproAllNarrow(unittest.TestCase):
    """999.45 and OQ-4 on the literal 2.15.0 prose. These run only old
    code, so they pass before and after the repair."""

    def setUp(self):
        self.old_root = materialize_v215_scope(self)
        self.old_statepath = load_statepath(
            os.path.join(self.old_root, "scripts", "statepath.py"),
            "statepath_v215_68_07")
        self.repo = all_repo(self)
        self.env = {"VC_ROOT": self.old_root}

    def old_state_fence(self):
        return old_fence(self.old_root, ALL_STATE_REL, STATE_ALL_NEEDLE)

    def test_repro_all_narrow_old_fresh_shell_one_key(self):
        fence = self.old_state_fence()
        self.assertIn(OLD_NARROW_ARG, fence)
        keys = {}
        for narrow in ("src/api", "src/web", ""):
            # A fresh shell: the narrow the model parsed is in no variable.
            keys[narrow] = state_file_of(
                tpng.run_bash(fence, self.repo, self.env))
        self.assertEqual(len(set(keys.values())), 1, keys)
        self.assertEqual(keys[""], all_key(self.old_statepath, ""))

    def test_repro_all_narrow_old_same_shell_control_three_keys(self):
        fence = self.old_state_fence()
        keys = {}
        for narrow in ("src/api", "src/web", ""):
            keys[narrow] = state_file_of(tpng.run_bash(
                fence, self.repo, dict(self.env, NARROW=narrow)))
            self.assertEqual(keys[narrow], all_key(self.old_statepath, narrow))
        self.assertEqual(len(set(keys.values())), 3, keys)

    def test_repro_all_narrow_old_selection_selects_whole_tree(self):
        # select_files.py is byte-identical to 2.15.0, so the working-tree
        # copy runs the old selection.
        rel = "scripts/select_files.py"
        with open(os.path.join(tccv.PLUGIN_ROOT, rel), "rb") as fh:
            self.assertEqual(fh.read(),
                             _git_show(V215_COMMIT + ":" + V215_PREFIX + rel))
        fence = old_fence(self.old_root, SCOPE_ALL_REL, SELECT_NEEDLE)
        fresh = review_set_of(tpng.run_bash(fence, self.repo, SELECT_ENV))
        self.assertEqual(fresh, sorted(ALL_FILES))
        control = review_set_of(tpng.run_bash(
            fence, self.repo, dict(SELECT_ENV, NARROW="src/api")))
        self.assertEqual(control, ["src/api/a.py"])


class AllNarrow(unittest.TestCase):
    """The candidate: the guard prints `NARROW=`; the containment,
    selection and state-key fences take that literal."""

    def setUp(self):
        self.repo = all_repo(self)
        self.statepath = live_statepath()

    def literal(self, typed):
        return narrow_literal_for(
            typed, lambda t: tpng.run_bash(new_guard(t), self.repo))

    def test_all_narrow_candidate_three_distinct_keys(self):
        keys = {}
        for narrow in ("src/api", "src/web", ""):
            literal = self.literal(narrow)
            self.assertEqual(literal, narrow)
            keys[narrow] = state_file_of(tpng.run_bash(
                bind_narrow(state_all_text(), literal), self.repo))
            self.assertEqual(keys[narrow],
                             candidate_all_key(self.statepath, narrow))
        self.assertEqual(len(set(keys.values())), 3, keys)

    def test_all_narrow_candidate_selection_is_narrowed(self):
        for typed, want in (("src/api", ["src/api/a.py"]),
                            ("", sorted(ALL_FILES))):
            with self.subTest(typed=typed):
                ran = []
                journey = all_journey(typed, self.repo, ran)
                self.assertEqual(journey["review_set"], want)
                self.assertEqual(journey["state_file"],
                                 candidate_all_key(self.statepath, typed))

    def test_all_narrow_guard_refuses_bad_input(self):
        old_root = materialize_v215_scope(self)
        for label, typed, old_refused in NARROW_REFUSE_ROWS:
            with self.subTest(row=label):
                repo = all_repo(self)
                rc, out, err = tpng.run_bash(new_guard(typed), repo)
                self.assertEqual(rc, 1, (out, err))
                self.assertEqual(tpng.printed(out, "NARROW"), [])
                self.assertEqual(tpng.markers(repo), [])
                if old_refused:
                    self.assertEqual(out, old_guard_refusal(old_root, typed,
                                                            repo))

    def test_all_narrow_reentry_uses_the_latest_literal(self):
        guard = lambda t: tpng.run_bash(new_guard(t), self.repo)
        for first in ("", "src/api"):
            with self.subTest(first=first or "whole tree"):
                transcript = ""
                if first:
                    transcript += guard(first)[1]
                transcript += guard("src/web")[1]
                latest = tpng.printed(transcript, "NARROW")[-1]
                key = state_file_of(tpng.run_bash(
                    bind_narrow(state_all_text(), latest), self.repo))
                self.assertEqual(key, all_key(self.statepath, "src/web"))
                self.assertNotEqual(key, candidate_all_key(self.statepath, ""))

    def test_all_narrow_guard_refuses_a_line_break(self):
        for typed in ("src/api\nsrc/web", "src/\rapi"):
            with self.subTest(typed=typed):
                rc, out, err = tpng.run_bash(new_guard(typed), self.repo)
                self.assertEqual(rc, 1, (out, err))
                self.assertIn(HALTED, err)
                self.assertEqual(tpng.printed(out, "NARROW"), [])

    def test_all_narrow_containment_refuses_a_symlink_escape(self):
        repo = all_repo(self, symlink=True)
        guard_py = os.path.join(tccv.PLUGIN_ROOT, "scripts", "guard.py")
        rc, out, err = tpng.run_bash(new_guard(SYMLINK_ESCAPE), repo)
        self.assertEqual((rc, tpng.printed(out, "NARROW")),
                         (0, [SYMLINK_ESCAPE]), err)
        rc, out, err = tpng.run_bash(bind_narrow(contain_text(),
                                                 SYMLINK_ESCAPE),
                                     repo, {"GUARD_PY": guard_py})
        self.assertEqual(rc, 1, (out, err))
        self.assertIn(CONTAIN_REFUSAL, out)
        rc, out, err = tpng.run_bash(bind_narrow(contain_text(), "src/api"),
                                     repo, {"GUARD_PY": guard_py})
        self.assertEqual(rc, 0, (out, err))

    def test_all_narrow_guard_prints_in_both_shells(self):
        for shell in (tpng.BASH, ZSH):
            with self.subTest(shell=shell):
                rc, out, err = run_shell(shell, new_guard("src/api"),
                                         self.repo)
                self.assertEqual((rc, tpng.printed(out, "NARROW")),
                                 (0, ["src/api"]), err)

    def test_all_narrow_silent_guard_never_selects_the_whole_tree(self):
        live = guard_narrow_text()
        rc, out, _err = tpng.run_bash(new_guard("src/api", live), self.repo)
        self.assertEqual((rc, tpng.printed(out, "NARROW")), (0, ["src/api"]))
        line = "\n%s\n" % NARROW_TERMINATOR
        self.assertEqual(live.count(line), 1)
        silent = live.replace(line, "\n      %s\n" % NARROW_TERMINATOR)
        rc, out, _err = tpng.run_bash(new_guard("src/api", silent), self.repo)
        self.assertEqual((rc, out), (0, ""))
        ran = []
        with self.assertRaises(ScopeStop):
            all_journey("src/api", self.repo, ran, guard_fence=silent)
        self.assertEqual(ran, ["guard"])
        self.assertFalse(os.path.exists(
            os.path.join(self.repo, WHOLE_TREE_STATE_DIR)))

        def never(_typed):
            raise AssertionError("the guard ran for an empty narrow")
        self.assertEqual(narrow_literal_for("", never), "")

    def test_all_narrow_prose_stops_on_a_silent_guard(self):
        texts = phases_texts()
        self.assertEqual(
            silent_fence_problems(texts, [NARROW_SILENT_SITE])
            + empty_narrow_problems(texts[SCOPE_ALL_REL]), [])

    def test_all_narrow_whole_tree_key_differs_from_2_15_0_as_listed(self):
        # Was test_all_narrow_whole_tree_key_unchanged_from_2_15_0 (68-07):
        # WR-03 makes the whole-tree key an intended difference.
        old_root = materialize_v215_scope(self)
        old = state_file_of(tpng.run_bash(
            old_fence(old_root, ALL_STATE_REL, STATE_ALL_NEEDLE), self.repo,
            {"VC_ROOT": old_root}))
        new = state_file_of(tpng.run_bash(
            bind_narrow(state_all_text(), ""), self.repo))
        self.assertNotEqual(new, old)
        self.assertEqual(new, candidate_all_key(self.statepath, ""))
        self.assertEqual(old, all_key(self.statepath,
                                      NARROW_NAMED_WHOLE_TREE))


def narrow_token_prose_problems(text):
    """[] when a line of 00-scope-all.md names the `<narrow as typed>`
    placeholder and says the token goes there without surrounding quotes."""
    if any("`%s`" % NARROW_PLACEHOLDER in line and UNQUOTED_TOKEN_PHRASE in line
           for line in text.split("\n")):
        return []
    return ["00-scope-all.md: no line puts the token on the `%s` line %s"
            % (NARROW_PLACEHOLDER, UNQUOTED_TOKEN_PHRASE)]


def old_guard_lines_problems(old_root, live):
    """[] when every line of the 2.15.0 stage (i) and stage (ii) fences
    appears byte for byte, in the same order, in the live guard fence."""
    want = []
    for needle in (OLD_STAGE_I_NEEDLE, OLD_STAGE_II_NEEDLE):
        want += old_fence(old_root, SCOPE_ALL_REL, needle).split("\n")
    have = live.split("\n")
    at = 0
    for line in want:
        try:
            at = have.index(line, at) + 1
        except ValueError:
            return ["2.15.0 guard line missing or out of order: %r" % line]
    return []


class AllNarrowProse(unittest.TestCase):

    def test_narrow_prose_says_token_without_quotes(self):
        self.assertEqual(
            narrow_token_prose_problems(phases_texts()[SCOPE_ALL_REL]), [])

    def test_all_narrow_guard_checks_byte_identical_to_2_15_0(self):
        old_root = materialize_v215_scope(self)
        live = guard_narrow_text()
        self.assertEqual(old_guard_lines_problems(old_root, live), [])
        # Mutant: one character of one arm changed.
        arm = "/* | -* | *..* )"
        self.assertEqual(live.count(arm), 1)
        mutant = live.replace(arm, "/* | *..* )")
        self.assertEqual(len(old_guard_lines_problems(old_root, mutant)), 1)


class AllNarrowMutants(unittest.TestCase):
    """Each guard of the narrowed `--all` repair, taken out, makes its check
    fail. Each mutant first shows the live text passes the same check."""

    def setUp(self):
        self.repo = all_repo(self)

    def keys(self, make):
        return {state_file_of(tpng.run_bash(make(n), self.repo))
                for n in ("src/api", "src/web", "")}

    def test_mutant_narrow_env_default_restored_trips(self):
        live = state_all_text()
        self.assertEqual(len(self.keys(lambda lit: bind_narrow(live, lit))), 3)
        mutant = live.replace(NARROW_LITERAL, OLD_NARROW_ARG)
        self.assertNotIn(NARROW_LITERAL, mutant)
        # Nothing left to substitute: every narrow runs the same text.
        self.assertEqual(len(self.keys(lambda _lit: mutant)), 1)

    def test_mutant_narrow_print_removed_trips(self):
        live = guard_narrow_text()
        guard = lambda fence: (lambda t: tpng.run_bash(new_guard(t, fence),
                                                       self.repo))
        self.assertEqual(narrow_literal_for("src/api", guard(live)), "src/api")
        mutant = tpng.without_line(live, GUARD_NARROW_NEEDLE)
        with self.assertRaises(ScopeStop):
            narrow_literal_for("src/api", guard(mutant))

    def test_mutant_narrow_heredoc_unquoted_trips(self):
        live = guard_narrow_text()
        payload = "$(touch %s)" % tpng.MARKER
        tpng.run_bash(new_guard(payload, live), self.repo)
        self.assertEqual(tpng.markers(self.repo), [])
        quoted = "<<'%s'" % NARROW_TERMINATOR
        self.assertEqual(live.count(quoted), 1)
        mutant = live.replace(quoted, "<<%s" % NARROW_TERMINATOR)
        tpng.run_bash(new_guard(payload, mutant), self.repo)
        self.assertTrue(tpng.markers(self.repo))

    def test_mutant_selection_bind_removed_trips(self):
        live = select_text()
        self.assertEqual(review_set_of(tpng.run_bash(
            bind_narrow(live, "src/api"), self.repo, SELECT_ENV)),
            ["src/api/a.py"])
        mutant = tpng.without_line(live, NARROW_BIND_LINE)
        self.assertNotIn(NARROW_LITERAL, mutant)
        self.assertEqual(review_set_of(tpng.run_bash(
            mutant, self.repo, SELECT_ENV)), sorted(ALL_FILES))

    def test_mutant_silent_guard_stop_sentence_removed_trips(self):
        texts = phases_texts()
        self.assertEqual(silent_fence_problems(texts, [NARROW_SILENT_SITE]),
                         [])
        mutant = _without_stop_sentence(texts, NARROW_SILENT_SITE)
        self.assertEqual(
            len(silent_fence_problems(mutant, [NARROW_SILENT_SITE])), 1)

    def test_mutant_narrow_line_break_refusal_removed_trips(self):
        live = guard_narrow_text()
        two = "src/api\nsrc/web"
        rc, out, _err = tpng.run_bash(new_guard(two, live), self.repo)
        self.assertEqual((rc, tpng.printed(out, "NARROW")), (1, []))
        mutant = tpng.without_line(live, LINE_BREAK_NEEDLE)
        rc, out, _err = tpng.run_bash(new_guard(two, mutant), self.repo)
        self.assertEqual(rc, 0)
        self.assertEqual(tpng.printed(out, "NARROW"), ["src/api"])

    def test_mutant_containment_bind_removed_trips(self):
        repo = all_repo(self, symlink=True)
        env = {"GUARD_PY": os.path.join(tccv.PLUGIN_ROOT, "scripts",
                                        "guard.py")}
        live = contain_text()
        rc, _out, _err = tpng.run_bash(bind_narrow(live, SYMLINK_ESCAPE),
                                       repo, env)
        self.assertEqual(rc, 1)
        mutant = tpng.without_line(live, NARROW_BIND_LINE)
        self.assertNotIn(NARROW_LITERAL, mutant)
        # The prefix is empty, so CONTAINED=1 for everything.
        rc, _out, _err = tpng.run_bash(mutant, repo, env)
        self.assertEqual(rc, 0)

    def test_mutant_narrow_unquoted_token_phrase_removed_trips(self):
        text = phases_texts()[SCOPE_ALL_REL]
        self.assertEqual(narrow_token_prose_problems(text), [])
        self.assertIn(UNQUOTED_TOKEN_PHRASE, text)
        mutant = text.replace(UNQUOTED_TOKEN_PHRASE, "")
        self.assertEqual(len(narrow_token_prose_problems(mutant)), 1)


# --------------------------------------------------------------------------- #
# 999.45 / BIND-03: who owns the saved progress.
#
# OLD SIDE (ReproSharedState). On 2.15.0 the state filename is the only
# identity a review has: branches `feat/a` and `feat-a` slug to one name; a
# default review, PR 12, PR 13 and a range review on one branch share the
# one "other modes" key; a repo folder `02` on branch `code-review` gets the
# key GSD phase `02-code-review` gets; and the 2.15.0 Close out helper,
# given the progress one of them saved, answers "write the report" from the
# other's context.
#
# CANDIDATE SIDE. `Journey` plays one run through the REAL live fences, each
# in a fresh shell, the way the model runs them: the key fence, the forward
# migration, the Phase 0.5 owner check, the Phase 4.5 state write and the
# Phase 4.5 owner stamp, with every placeholder replaced by the fixed word or
# printed literal the prose names.
# --------------------------------------------------------------------------- #
CHECK_NEEDLE = 'scope_bind.py" target-check'
STAMP_NEEDLE = 'scope_bind.py" target-stamp'
MIGRATE_NEEDLE = 'review_archive.py" migrate'
OTHER_KEY_NEEDLE = "BRANCH_SLUG=$(git branch --show-current"
GSD_KEY_NEEDLE = "the phase id is empty"
RECORD_NEEDLE = 'scope_trust.py" record'
PERSIST_REL = "phases/review/45-persist.md"
STEP1_PREFIX = "1. If state file absent"
NEW_STATE_HEAD = "**New state file.**"
SUPERSEDED_INFIX = ".superseded-"
OLD_OTHER_MODES_LINE = "- Other modes (no args / PR / range):"
OWNER_BRANCHES = ("feat/a", "feat-a")
OTHER_REPO_ADDRESS = "https://github.com/other/repo/pull/13"
OTHER_REPO_TARGET = "github.com/other/repo#13"
_PLACEHOLDER = re.compile(r"<[A-Za-z][^<>\n]*>")


def owner_repo(case, name="repo", origin=None, branches=OWNER_BRANCHES,
               start="feat/a", files=None):
    """A temp git repo in a folder named `name` (two levels below a
    case-owned temp dir), one commit on main holding `files` (rel -> text),
    each of `branches` created at it, `start` checked out, `.turingmind/`
    excluded, and `origin` added when not None -> the repo path."""
    _base, work = _fixture_base(case, "owner-repo-")
    repo = os.path.join(work, name)
    os.makedirs(repo)
    gitfixture.git(repo, "init", "-q", "-b", "main")
    for key, value in (("user.name", "t"), ("user.email", "t@t"),
                       ("commit.gpgsign", "false")):
        gitfixture.git(repo, "config", key, value)
    with open(os.path.join(repo, ".git", "info", "exclude"), "a",
              encoding="utf-8") as fh:
        fh.write(".turingmind/\n")
    for rel, text in (files or {"a.txt": "a\n"}).items():
        gitfixture.write(repo, rel, text)
    gitfixture.git(repo, "add", "-A")
    gitfixture.git(repo, "commit", "-qm", "base")
    for branch in branches:
        gitfixture.git(repo, "branch", branch)
    if start:
        gitfixture.git(repo, "checkout", "-q", start)
    if origin is not None:
        gitfixture.git(repo, "remote", "add", "origin", origin)
    return os.path.realpath(repo)


_PASS_ENTRY = []


def pass_entry(n):
    """A schema-valid pass entry (a real scored pass 1 renumbered to `n`)."""
    if not _PASS_ENTRY:
        state, _h = tdc.pass1(tdc.base_file(), conf=95, kind="defer")
        _PASS_ENTRY.append(json.dumps(state["passes"][0]))
    entry = json.loads(_PASS_ENTRY[0])
    entry["pass_number"] = n
    return entry


def owned_state(target):
    """Saved progress with one pass; root `target` when `target` is not
    None (None = a file saved before owners were recorded)."""
    state = {"medium_acknowledgments": {}, "passes": [pass_entry(1)]}
    if target is not None:
        state["target"] = target
    return state


def new_state_root(persist_text):
    """The exact fresh root 45-persist.md prescribes (its ````json block
    after "New state file.")."""
    at = persist_text.index(NEW_STATE_HEAD)
    start = persist_text.index("````json\n", at) + len("````json\n")
    end = persist_text.index("\n````", start)
    return json.loads(persist_text[start:end])


def _fences(text, needle):
    return [b for _, b in tccv.bash_fences(text) if needle in b]


def _swap(body, pairs, strict):
    """`body` with each (token, literal) replaced; with `strict`, every token
    must be present (tccv.substitute)."""
    if strict:
        return tccv.substitute(body, pairs)
    for token, literal in pairs:
        body = body.replace(token, literal)
    return body


class Journey:
    """One review run through the live fences of `texts` (rel -> text; a
    file not listed is read from the working tree at call time).

    `strict` (the journey tests): a fence that is not in the prose is an
    AssertionError and every placeholder must be present. Not strict (the
    mutant scenarios): a fence the prose does not hold is not run, as a
    model following that prose would not run it, and a placeholder that is
    absent is not substituted."""

    def __init__(self, case, repo, texts=None, strict=True, path=None):
        self.case = case
        self.repo = repo
        self.texts = dict(texts or {})
        self.strict = strict
        self.env = {"PATH": path} if path else None
        self.state_file = None
        self.legacy_state_file = None

    # -- plumbing ------------------------------------------------------- #
    def text(self, rel):
        return self.texts[rel] if rel in self.texts else tccv.read_rel(rel)

    def fence(self, rel, needle):
        bodies = _fences(self.text(rel), needle)
        if len(bodies) == 1:
            return bodies[0]
        if not bodies and not self.strict:
            return None
        raise AssertionError("%s: %d Bash fences hold %r (want 1)"
                             % (rel, len(bodies), needle))

    def run(self, script):
        return tpng.run_bash(script, self.repo, self.env)

    def checkout(self, branch):
        gitfixture.git(self.repo, "checkout", "-q", branch)

    def path(self, rel=None):
        return os.path.join(self.repo, rel if rel is not None
                            else self.state_file)

    # -- Phase 0 literals ----------------------------------------------- #
    def pr(self, typed):
        """The live PR-check fence on the typed reference -> (PR_REF,
        PR_TARGET) as printed."""
        rc, out, err = self.run(new_pr(typed))
        if rc != 0:
            raise AssertionError("PR check refused %r: %s" % (typed, err))
        return (tccv.printed_literal(out, "PR_REF"),
                tccv.printed_literal(out, "PR_TARGET"))

    def range(self, typed):
        """The live range-check fence -> the RANGE= literal."""
        rc, out, err = self.run(new_range(typed))
        if rc != 0:
            raise AssertionError("range check refused %r: %s" % (typed, err))
        return tccv.printed_literal(out, "RANGE")

    # -- Phase 0.5 ------------------------------------------------------ #
    def bind(self, route, literal=""):
        """The key fence of `route` (default / pr / range: the "other modes"
        fence; gsd: the GSD fence with `literal` as PHASE_ID; all: the
        `--all` fence with `literal` as the narrow) -> STATE_FILE."""
        if route == "gsd":
            fence = tccv.substitute(self.fence(STATE_REL, GSD_KEY_NEEDLE),
                                    [("${PHASE_ID}", literal)])
        elif route == "all":
            fence = bind_narrow(self.fence(ALL_STATE_REL, STATE_ALL_NEEDLE),
                                literal)
        else:
            fence = self.fence(STATE_REL, OTHER_KEY_NEEDLE)
        rc, out, err = self.run(fence)
        if rc != 0:
            raise AssertionError("key fence failed: %s" % err)
        self.state_file = tccv.printed_literal(out, "STATE_FILE")
        self.legacy_state_file = (None if route == "all" else
                                  tccv.printed_literal(out, "LEGACY_STATE_FILE"))
        return self.state_file

    def migrate(self):
        fence = tccv.substitute(self.fence(STATE_REL, MIGRATE_NEEDLE), [
            ('"$LEGACY_STATE_FILE"', '"%s"' % self.legacy_state_file),
            ('"$STATE_FILE"', '"%s"' % self.state_file)])
        result = self.run(fence)
        if result[0] != 0:
            raise AssertionError("migrate fence failed: %r" % (result,))
        return result

    def check(self, kind, value, finalize, command="review"):
        """The owner-check fence (05-state.md; 05-state-all.md for kind
        all) with every placeholder substituted -> {rc, out, err, target,
        superseded, notice}, or None when a non-strict journey's prose
        holds no such fence."""
        rel = ALL_STATE_REL if kind == "all" else STATE_REL
        fence = self.fence(rel, CHECK_NEEDLE)
        if fence is None:
            return None
        pairs = [("<finalize-mode>", finalize),
                 ("<review|deep-review>", command),
                 ('"$STATE_FILE"', '"%s"' % self.state_file)]
        if kind == "all":
            pairs.append((NARROW_LITERAL, '"%s"' % value))
        else:
            pairs += [("<kind>", kind), ("<value>", value)]
        rc, out, err = self.run(_swap(fence, pairs, self.strict))
        found = {name: tpng.printed(out, name)
                 for name in ("TARGET", "SUPERSEDED", "NOTICE")}
        return {"rc": rc, "out": out, "err": err,
                "target": found["TARGET"][0] if found["TARGET"] else None,
                "superseded": (found["SUPERSEDED"][0]
                               if found["SUPERSEDED"] else None),
                "notice": found["NOTICE"][0] if found["NOTICE"] else None}

    # -- Phase 4.5 ------------------------------------------------------ #
    def persist(self, pass_number):
        """The model's Phase 4.5 write: a new file gets exactly the root
        45-persist.md prescribes; an existing one keeps every root key; the
        pass is appended. The result must be schema-valid."""
        path = self.path()
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                state = json.load(fh)
        else:
            state = new_state_root(self.text(PERSIST_REL))
        state["passes"].append(pass_entry(pass_number))
        problems = state_shape.check_state(state,
                                           state_shape.load_schema("future"))
        if problems:
            raise AssertionError("persisted state invalid: %r" % problems)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(state, fh)

    def stamp(self, kind, value):
        """The owner-stamp fence of 45-persist.md -> (rc, out, err), or None
        when a non-strict journey's prose holds no such fence."""
        fence = self.fence(PERSIST_REL, STAMP_NEEDLE)
        if fence is None:
            return None
        return self.run(_swap(fence, [
            ("<kind>", kind), ("<value>", value),
            ('"$STATE_FILE"', '"%s"' % self.state_file)], self.strict))

    def review(self, route, kind, value, literal="", pass_number=None):
        """bind, migrate (not on `--all`), check as a review run, then
        persist and stamp -> the check result."""
        self.bind(route, literal)
        if route != "all":
            self.migrate()
        result = self.check(kind, value, "0")
        if pass_number is None:
            pass_number = 1 if (result is None or result["target"] in (
                "new", "set-aside")) else len(self.state()["passes"]) + 1
        self.persist(pass_number)
        self.stamp(kind, value)
        return result

    # -- what is on disk ------------------------------------------------ #
    def plant(self, target):
        """Write the owner's saved progress directly at STATE_FILE."""
        path = self.path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(owned_state(target), fh)

    def state(self):
        path = self.path()
        if not os.path.exists(path):
            return None
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)

    def state_bytes(self):
        path = self.path()
        if not os.path.exists(path):
            return None
        with open(path, "rb") as fh:
            return fh.read()

    def superseded(self):
        """Repo-relative paths of every `.superseded-` file next to the
        state file."""
        rel_dir = os.path.dirname(self.state_file)
        d = self.path(rel_dir)
        if not os.path.isdir(d):
            return []
        base = os.path.basename(self.state_file) + SUPERSEDED_INFIX
        return sorted(os.path.join(rel_dir, n) for n in os.listdir(d)
                      if n.startswith(base))

    def has_report(self):
        return any("REVIEW.md" in names
                   for _, _, names in os.walk(self.repo))


def target(kind, value):
    return {"kind": kind, "value": value}


# --------------------------------------------------------------------------- #
# The old side: one shared state file on 2.15.0.
# --------------------------------------------------------------------------- #
class ReproSharedState(unittest.TestCase):

    def setUp(self):
        self.old = materialize_v215_scope(self)

    def old_key(self, repo, needle=OTHER_KEY_NEEDLE, phase_id=None):
        fence = old_fence(self.old, STATE_REL, needle)
        if phase_id is not None:
            fence = tccv.substitute(fence, [("${PHASE_ID}", phase_id)])
        rc, out, err = tpng.run_bash(fence, repo)
        self.assertEqual(rc, 0, err)
        return tccv.printed_literal(out, "STATE_FILE")

    def test_repro_branch_collision_old_one_state_file(self):
        repo = owner_repo(self)
        keys = []
        for branch in OWNER_BRANCHES:
            gitfixture.git(repo, "checkout", "-q", branch)
            keys.append(self.old_key(repo))
        self.assertEqual(keys, [".turingmind/state/format-53/repo-feat-a.json"]
                         * 2)

    def test_repro_target_kinds_old_one_state_file(self):
        text = old_text(self.old, STATE_REL)
        # The one "other modes" key serves no args, PR and range alike ...
        self.assertEqual(text.count(OLD_OTHER_MODES_LINE), 1)
        section = text[text.index(OLD_OTHER_MODES_LINE):]
        fence = old_fence(self.old, STATE_REL, OTHER_KEY_NEEDLE)
        self.assertIn(fence, section)
        # ... and nothing in it depends on the kind: no placeholder to fill,
        # no PR or range value read.
        self.assertIsNone(_PLACEHOLDER.search(fence), fence)
        for name in ("PR_", "RANGE", "ARGUMENTS", "SCOPE"):
            self.assertNotIn(name, fence)
        repo = owner_repo(self)
        keys = {kind: self.old_key(repo)
                for kind in ("default", "pr 12", "pr 13", "range main..feat/a")}
        self.assertEqual(set(keys.values()),
                         {".turingmind/state/format-53/repo-feat-a.json"})

    def test_repro_target_kinds_old_repo_branch_equals_phase_key(self):
        repo = owner_repo(self, name="02", branches=("code-review",),
                          start="code-review")
        branch_key = self.old_key(repo)
        phase_key = self.old_key(repo, GSD_KEY_NEEDLE, "02-code-review")
        self.assertEqual(branch_key,
                         ".turingmind/state/format-53/02-code-review.json")
        self.assertEqual(phase_key, branch_key)

    def test_repro_target_kinds_old_close_out_writes_from_another_reviews_state(self):
        lines = tdc.base_file()
        repo = owner_repo(self, files={tdc.F: "\n".join(lines) + "\n"})
        v215 = tcf.materialize_v215(self)
        # The feat/a review saves its progress (one finding, deferred by the
        # owner: nothing open), exactly as test_closeout_fresh builds it.
        state_rel = self.old_key(repo)
        state, _h = tdc.pass1(lines, conf=95, kind="defer")
        last = state["passes"][-1]
        last["head_sha"] = gitfixture.git(repo, "rev-parse",
                                          "HEAD").stdout.strip()
        last["reviewed_tree"] = gitfixture.git(repo, "rev-parse",
                                               "HEAD^{tree}").stdout.strip()
        state_path = os.path.join(repo, state_rel)
        os.makedirs(os.path.dirname(state_path))
        with open(state_path, "w", encoding="utf-8") as fh:
            json.dump(state, fh)
        blob_out = os.path.join(os.path.dirname(repo), "blobs.json")

        def close_out():
            with open(blob_out, "wb"):
                pass
            return tcf.run_old(v215, tcf.argv_for(state_path, blob_out), repo)

        control = close_out()  # the owner's own context, branch feat/a
        self.assertEqual(control[0], 0, control[1])
        answer = json.loads(control[1])
        self.assertEqual(answer["action"], "write")
        self.assertEqual(answer["next"], "write-review-md")
        gitfixture.git(repo, "checkout", "-q", "feat-a")
        self.assertEqual(self.old_key(repo), state_rel)
        other = close_out()  # another review: branch feat-a
        self.assertEqual(other[0], 0, other[1])
        self.assertEqual(json.loads(other[1]), answer)


# --------------------------------------------------------------------------- #
# The candidate: the owner check, the archive and the Close out refusal.
# --------------------------------------------------------------------------- #
class OwnerCase(unittest.TestCase):

    def journey(self, repo, **kw):
        return Journey(self, repo, **kw)

    def assert_target(self, result, word):
        self.assertIsNotNone(result, "owner-check fence not run")
        self.assertEqual((result["rc"], result["err"]), (0, ""), result["out"])
        self.assertEqual(result["target"], word, result["out"])

    def assert_set_aside(self, j, result, before, owner, this,
                         command="review"):
        """Archived under `.superseded-`, byte for byte; no state file left;
        the notice names the owner and this review."""
        self.assert_target(result, "set-aside")
        self.assertIsNone(j.state_bytes(), "state file left in place")
        self.assertEqual(j.superseded(), [result["superseded"]])
        with open(j.path(result["superseded"]), "rb") as fh:
            self.assertEqual(fh.read(), before)
        self.assertEqual(result["notice"], scope_bind.NOTICE_OWNER % (
            owner, result["superseded"], this)
            + scope_bind.NOTICE_TAIL % command)

    def assert_refused(self, j, result, before, owner, this, step,
                       this_command):
        """Close out refused: the D-08 sentence, nothing moved or written."""
        self.assertIsNotNone(result, "owner-check fence not run")
        self.assertEqual(result["rc"], 1, result["out"])
        self.assertEqual(result["out"], "")
        self.assertEqual(result["err"], scope_bind.REFUSE_OWNER % (
            owner, this, step, owner, this_command, this))
        self.assertEqual(j.state_bytes(), before)
        self.assertEqual(j.superseded(), [])
        self.assertFalse(j.has_report())

    def assert_owner(self, j, kind, value):
        self.assertEqual(j.state()["target"], target(kind, value))


class BranchCollision(OwnerCase):
    """`feat/a` and `feat-a` share one state filename; they are two owners."""

    def setUp(self):
        self.repo = owner_repo(self)

    def test_branch_collision_review_archives_and_restarts(self):
        j = self.journey(self.repo)
        first = j.review("default", "default", "")
        self.assert_target(first, "new")
        self.assert_owner(j, "default", "feat/a")
        before = j.state_bytes()
        j.checkout("feat-a")
        self.assertEqual(j.bind("default"), j.state_file)
        j.migrate()
        result = j.check("default", "", "0")
        self.assert_set_aside(j, result, before, "branch feat/a",
                              "branch feat-a")
        j.persist(1)
        j.stamp("default", "")
        self.assert_owner(j, "default", "feat-a")
        self.assertEqual([p["pass_number"] for p in j.state()["passes"]], [1])

    def test_branch_collision_close_out_refuses_and_names_both_commands(self):
        j = self.journey(self.repo)
        j.bind("default")
        j.plant(target("default", "feat/a"))
        before = j.state_bytes()
        j.checkout("feat-a")
        j.bind("default")
        j.migrate()
        result = j.check("default", "", "1")
        self.assert_refused(j, result, before, "branch feat/a",
                            "branch feat-a",
                            "Switch to branch feat/a and run /review --finalize",
                            "/review")

    def test_branch_collision_same_branch_resumes(self):
        j = self.journey(self.repo)
        self.assert_target(j.review("default", "default", ""), "new")
        before = j.state_bytes()
        j.bind("default")
        j.migrate()
        self.assert_target(j.check("default", "", "0"), "match")
        self.assertEqual(j.state_bytes(), before)
        self.assertEqual(j.superseded(), [])


class TargetKinds(OwnerCase):
    """Default, PR, range and GSD reviews are distinct owners even where
    they share one state filename."""

    def pr_journey(self, origin=SAME_REPO_ORIGIN):
        return self.journey(owner_repo(self, origin=origin),
                            path=stub_gh(self))

    def test_target_kinds_pr_12_then_pr_13(self):
        j = self.pr_journey()
        _ref, t12 = j.pr("12")
        self.assert_target(j.review("pr", "pr", t12), "new")
        before = j.state_bytes()
        _ref, t13 = j.pr("13")
        j.bind("pr")
        j.migrate()
        result = j.check("pr", t13, "0")
        self.assert_set_aside(j, result, before, "PR #12", "PR #13")
        j.persist(1)
        j.stamp("pr", t13)
        self.assert_owner(j, "pr", "13")

    def test_target_kinds_pr_12_then_pr_13_close_out_refuses(self):
        j = self.pr_journey()
        _ref, t12 = j.pr("12")
        j.bind("pr")
        j.plant(target("pr", t12))
        before = j.state_bytes()
        _ref, t13 = j.pr("13")
        j.bind("pr")
        j.migrate()
        result = j.check("pr", t13, "1")
        self.assert_refused(j, result, before, "PR #12", "PR #13",
                            "Run /review 12 --finalize", "/review 13")

    def test_target_kinds_pr_number_then_same_repo_address_resumes(self):
        for first, later in (
                ("13", ("https://github.com/owner/repo/pull/13/files",
                        "https://github.com/owner/Repo/pull/13")),
                ("https://github.com/owner/repo/pull/13", ("13",))):
            with self.subTest(first=first):
                j = self.pr_journey()
                _ref, owner = j.pr(first)
                self.assertEqual(owner, "13")
                self.assert_target(j.review("pr", "pr", owner), "new")
                for typed in later:
                    before = j.state_bytes()
                    _ref, value = j.pr(typed)
                    j.bind("pr")
                    j.migrate()
                    self.assert_target(j.check("pr", value, "0"), "match")
                    self.assertEqual(j.state_bytes(), before)
                    self.assertEqual(j.superseded(), [])

    def test_target_kinds_pr_close_out_across_forms_is_allowed(self):
        for first, later in (("13", PR_ADDRESS), (PR_ADDRESS, "13")):
            with self.subTest(first=first):
                j = self.pr_journey()
                _ref, owner = j.pr(first)
                self.assert_target(j.review("pr", "pr", owner), "new")
                before = j.state_bytes()
                _ref, value = j.pr(later)
                j.bind("pr")
                j.migrate()
                self.assert_target(j.check("pr", value, "1"), "match")
                self.assertEqual(j.state_bytes(), before)
                self.assertEqual(j.superseded(), [])

    def test_target_kinds_pr_other_repo_address_is_a_different_owner(self):
        j = self.pr_journey()
        _ref, owner = j.pr("13")
        self.assert_target(j.review("pr", "pr", owner), "new")
        before = j.state_bytes()
        _ref, value = j.pr(OTHER_REPO_ADDRESS)
        self.assertEqual(value, OTHER_REPO_TARGET)
        j.bind("pr")
        j.migrate()
        result = j.check("pr", value, "0")
        self.assert_set_aside(j, result, before, "PR #13",
                              "PR " + OTHER_REPO_TARGET)

    def test_target_kinds_pr_other_repo_address_close_out_refuses(self):
        j = self.pr_journey()
        j.bind("pr")
        j.plant(target("pr", "13"))
        before = j.state_bytes()
        _ref, value = j.pr(OTHER_REPO_ADDRESS)
        j.bind("pr")
        j.migrate()
        result = j.check("pr", value, "1")
        self.assert_refused(j, result, before, "PR #13",
                            "PR " + OTHER_REPO_TARGET,
                            "Run /review 13 --finalize",
                            "/review " + OTHER_REPO_ADDRESS)

    def test_target_kinds_pr_address_without_origin_is_a_different_owner(self):
        for finalize in ("0", "1"):
            with self.subTest(finalize=finalize):
                j = self.pr_journey(origin=None)
                _ref, owner = j.pr("13")
                self.assertEqual(owner, "13")
                j.bind("pr")
                j.plant(target("pr", owner))
                before = j.state_bytes()
                _ref, value = j.pr(PR_ADDRESS)
                self.assertEqual(value, "github.com/owner/repo#13")
                j.bind("pr")
                j.migrate()
                result = j.check("pr", value, finalize)
                if finalize == "0":
                    self.assert_set_aside(j, result, before, "PR #13",
                                          "PR github.com/owner/repo#13")
                else:
                    self.assert_refused(
                        j, result, before, "PR #13",
                        "PR github.com/owner/repo#13",
                        "Run /review 13 --finalize", "/review " + PR_ADDRESS)

    def test_target_kinds_default_then_range(self):
        j = self.journey(owner_repo(self))
        self.assert_target(j.review("default", "default", ""), "new")
        before = j.state_bytes()
        value = j.range("main..feat/a")
        j.bind("range")
        j.migrate()
        result = j.check("range", value, "0")
        self.assert_set_aside(j, result, before, "branch feat/a",
                              "range main..feat/a")
        j.persist(1)
        j.stamp("range", value)
        self.assert_owner(j, "range", "main..feat/a")

    def test_target_kinds_default_then_range_close_out_refuses(self):
        j = self.journey(owner_repo(self))
        j.bind("default")
        j.plant(target("default", "feat/a"))
        before = j.state_bytes()
        value = j.range("main..feat/a")
        j.bind("range")
        j.migrate()
        result = j.check("range", value, "1")
        self.assert_refused(j, result, before, "branch feat/a",
                            "range main..feat/a",
                            "Switch to branch feat/a and run /review --finalize",
                            "/review main..feat/a")

    def test_target_kinds_pr_then_range(self):
        j = self.pr_journey()
        _ref, t12 = j.pr("12")
        self.assert_target(j.review("pr", "pr", t12), "new")
        before = j.state_bytes()
        value = j.range("main...feat/a")
        j.bind("range")
        j.migrate()
        result = j.check("range", value, "0")
        self.assert_set_aside(j, result, before, "PR #12",
                              "range main...feat/a")

    def test_target_kinds_pr_then_range_close_out_refuses(self):
        j = self.pr_journey()
        j.bind("pr")
        j.plant(target("pr", "12"))
        before = j.state_bytes()
        value = j.range("main...feat/a")
        j.bind("range")
        j.migrate()
        result = j.check("range", value, "1")
        self.assert_refused(j, result, before, "PR #12",
                            "range main...feat/a",
                            "Run /review 12 --finalize",
                            "/review main...feat/a")

    def gsd_repo(self):
        return owner_repo(self, name="02", branches=("code-review",),
                          start="code-review")

    def test_target_kinds_repo_branch_key_vs_gsd_phase(self):
        for stamped in (True, False):
            with self.subTest(stamped=stamped):
                j = self.journey(self.gsd_repo())
                key = j.bind("default")
                j.migrate()
                self.assert_target(j.check("default", "", "0"), "new")
                j.persist(1)
                if stamped:
                    j.stamp("default", "")
                    self.assert_owner(j, "default", "code-review")
                before = j.state_bytes()
                self.assertEqual(j.bind("gsd", "02-code-review"), key)
                j.migrate()
                result = j.check("gsd", "02-code-review", "0")
                if stamped:
                    self.assert_set_aside(j, result, before,
                                          "branch code-review",
                                          "phase 02-code-review")
                else:
                    # Saved before owners were recorded: the folder `02` on
                    # branch `code-review` could have written this key, so
                    # it is not adopted.
                    self.assert_target(result, "set-aside")
                    self.assertIsNone(j.state_bytes())
                    self.assertEqual(result["notice"], scope_bind.NOTICE_LEGACY % (
                        result["superseded"], "phase 02-code-review")
                        + scope_bind.NOTICE_TAIL % "review")

    def test_target_kinds_repo_branch_key_vs_gsd_phase_close_out_refuses(self):
        for owner in (target("default", "code-review"), None):
            with self.subTest(owner=owner):
                j = self.journey(self.gsd_repo())
                j.bind("gsd", "02-code-review")
                j.plant(owner)
                before = j.state_bytes()
                j.migrate()
                result = j.check("gsd", "02-code-review", "1")
                if owner is not None:
                    self.assert_refused(
                        j, result, before, "branch code-review",
                        "phase 02-code-review",
                        "Switch to branch code-review and run /review --finalize",
                        "/review 02-code-review")
                else:
                    self.assertEqual(result["rc"], 1)
                    self.assertEqual(result["err"], scope_bind.REFUSE_LEGACY % (
                        "/review 02-code-review", "phase 02-code-review"))
                    self.assertEqual(j.state_bytes(), before)
                    self.assertEqual(j.superseded(), [])


def check_order_problems(state_text):
    """[] when, in 05-state.md, the owner-check fence comes after the
    forward-migration fence and before step 1."""
    check = state_text.find(CHECK_NEEDLE)
    if check < 0:
        return ["check fence not found (lock is vacuous)"]
    problems = []
    if state_text.count(CHECK_NEEDLE) != 1:
        problems.append("check fence text appears %d times"
                        % state_text.count(CHECK_NEEDLE))
    migrate = state_text.find(MIGRATE_NEEDLE)
    step1 = [m.start() for m in re.finditer(
        r"^" + re.escape(STEP1_PREFIX), state_text, re.M)]
    if migrate < 0:
        problems.append("migrate fence not found")
    elif check < migrate:
        problems.append("owner check runs before the forward migration")
    if len(step1) != 1:
        problems.append("want one line starting %r, found %d"
                        % (STEP1_PREFIX, len(step1)))
    elif check > step1[0]:
        problems.append("owner check comes after step 1")
    return problems


class OwnerCheckOrder(OwnerCase):

    def test_target_check_runs_after_migration(self):
        self.assertEqual(check_order_problems(tccv.read_rel(STATE_REL)), [])
        j = self.journey(owner_repo(self))
        j.bind("default")
        legacy = j.path(j.legacy_state_file)
        os.makedirs(os.path.dirname(legacy), exist_ok=True)
        with open(legacy, "w", encoding="utf-8") as fh:
            json.dump(owned_state(None), fh)
        with open(legacy, "rb") as fh:
            before = fh.read()
        j.migrate()
        self.assertEqual(j.state_bytes(), before)  # brought forward ...
        result = j.check("default", "", "0")       # ... THEN checked
        self.assert_target(result, "set-aside")
        self.assertIsNone(j.state_bytes(), "previous-format file resumed")
        with open(j.path(result["superseded"]), "rb") as fh:
            self.assertEqual(fh.read(), before)
        self.assertEqual(result["notice"], scope_bind.NOTICE_LEGACY % (
            result["superseded"], "branch feat/a")
            + scope_bind.NOTICE_TAIL % "review")


OWNER_HEADING = ("**Saved-progress owner check (every route; review and "
                 "Close out runs).**")
FINALIZE_WORD = '"<finalize-mode>"'
ALL_OWNER_NARROW = "src/web"
ALL_OTHER_OWNER = "src/api"
_CHECK_REPO = re.compile(r'--repo "(.+?)" --finalize')
_OTHER_KEY_REPO = re.compile(r'format-53/(\$\(.+?\))-\$\{BRANCH_SLUG\}')


def _one(problems, label, bodies):
    if len(bodies) != 1:
        problems.append("%s: %d fences (want 1)" % (label, len(bodies)))
        return None
    return bodies[0]


def repo_derivation_problems(state_text, all_state_text):
    """[] when, in each state file, the owner check's `--repo` expression is
    textually the one that file's key fence builds the repo name with."""
    problems = []
    for label, text, key_needle in (("05-state.md", state_text,
                                     OTHER_KEY_NEEDLE),
                                    ("05-state-all.md", all_state_text,
                                     STATE_ALL_NEEDLE)):
        check = _one(problems, label + " check", _fences(text, CHECK_NEEDLE))
        key = _one(problems, label + " key", _fences(text, key_needle))
        if check is None or key is None:
            continue
        found = _CHECK_REPO.search(check)
        if key_needle == OTHER_KEY_NEEDLE:
            m = _OTHER_KEY_REPO.search(key)
            key_expr = m.group(1) if m else None
        else:
            lines = [l.strip()[len("REPO="):] for l in key.split("\n")
                     if l.strip().startswith("REPO=")]
            key_expr = lines[0] if len(lines) == 1 else None
        if found is None or key_expr is None:
            problems.append("%s: repo expression not found" % label)
        elif found.group(1) != key_expr:
            problems.append("%s: owner check derives the repo as %r, the key "
                            "fence as %r" % (label, found.group(1), key_expr))
    return problems


def owner_section_moved_before_migration(state_text):
    """A mutant: the owner-check section, from its heading to the end of its
    fence, cut and re-inserted directly before the migrate fence."""
    start = state_text.index(OWNER_HEADING)
    fence_open = state_text.index("```bash\n", start)
    end = state_text.index("\n```\n", fence_open) + len("\n```\n")
    section = state_text[start:end]
    rest = state_text[:start] + state_text[end:]
    migrate = rest.index(MIGRATE_NEEDLE)
    migrate_open = rest.rindex("```bash\n", 0, migrate)
    return rest[:migrate_open] + section + "\n" + rest[migrate_open:]


def finalize_hardwired(text):
    """A mutant: the owner-check fence with its Close out word fixed at 0."""
    fence = _fences(text, CHECK_NEEDLE)[0]
    assert fence.count(FINALIZE_WORD) == 1, fence
    return text.replace(fence, fence.replace(FINALIZE_WORD, '"0"'))


def collision_problems(case, texts, finalize):
    """The branch-collision run through the prose in `texts`: progress owned
    by `feat/a` (planted), then a run on `feat-a`. Review: [] when it was
    archived and no state file is left. Close out: [] when it was refused and
    the state was neither moved nor changed."""
    j = Journey(case, owner_repo(case), texts=texts, strict=False)
    j.bind("default")
    j.plant(target("default", "feat/a"))
    before = j.state_bytes()
    j.checkout("feat-a")
    j.bind("default")
    j.migrate()
    result = j.check("default", "", finalize)
    return _outcome_problems(j, result, before, finalize)


def all_scope_problems(case, texts, finalize):
    """`--all src/web` finding progress owned by `--all src/api` at its key
    (planted directly), through the prose in `texts`; as collision_problems."""
    repo = all_repo(case)
    j = Journey(case, repo, texts=texts, strict=False)
    literal = narrow_literal_for(
        ALL_OWNER_NARROW, lambda typed: tpng.run_bash(new_guard(typed), repo))
    j.bind("all", literal)
    j.plant(target("all", ALL_OTHER_OWNER))
    before = j.state_bytes()
    result = j.check("all", literal, finalize)
    return _outcome_problems(j, result, before, finalize)


def _outcome_problems(j, result, before, finalize):
    if finalize == "0":
        if j.state_bytes() is not None or not j.superseded():
            return ["not archived"]
        return []
    problems = []
    if j.state_bytes() != before or j.superseded():
        problems.append("state was moved")
    if result is None or result["rc"] == 0:
        problems.append("not refused")
    return problems


def pr_owner_value_problems(case, literal_name):
    """PR 13 saved under the owner value taken from `literal_name`'s line of
    the first run (planted directly), then the other form typed: [] when
    every second run prints TARGET=match."""
    problems = []
    for first, later in (("13", PR_ADDRESS), (PR_ADDRESS, "13")):
        j = Journey(case, owner_repo(case, origin=SAME_REPO_ORIGIN),
                    path=stub_gh(case))
        pick = 0 if literal_name == "PR_REF" else 1
        j.bind("pr")
        j.plant(target("pr", j.pr(first)[pick]))
        j.migrate()
        result = j.check("pr", j.pr(later)[pick], "0")
        if result["target"] != "match":
            problems.append("%s then %s: %s" % (
                first, later, result["target"] or result["err"].strip()))
    return problems


class OwnerCheckMutants(OwnerCase):
    """Each guard of the owner check, taken out, makes its journey or lock
    fail; each first shows the live prose passes the same check."""

    def test_mutant_target_check_fence_removed_trips(self):
        self.assertEqual(collision_problems(self, {}, "0"), [])
        text = tccv.read_rel(STATE_REL)
        mutant = without_fence(text, CHECK_NEEDLE)
        self.assertEqual(_fences(mutant, CHECK_NEEDLE), [])
        self.assertEqual(collision_problems(self, {STATE_REL: mutant}, "0"),
                         ["not archived"])

    def test_mutant_finalize_word_hardwired_trips(self):
        self.assertEqual(collision_problems(self, {}, "1"), [])
        mutant = finalize_hardwired(tccv.read_rel(STATE_REL))
        self.assertIn("state was moved",
                      collision_problems(self, {STATE_REL: mutant}, "1"))

    def test_mutant_target_check_fence_removed_all_mode_trips(self):
        self.assertEqual(all_scope_problems(self, {}, "0"), [])
        mutant = without_fence(tccv.read_rel(ALL_STATE_REL), CHECK_NEEDLE)
        self.assertEqual(_fences(mutant, CHECK_NEEDLE), [])
        self.assertEqual(all_scope_problems(self, {ALL_STATE_REL: mutant}, "0"),
                         ["not archived"])

    def test_mutant_finalize_word_hardwired_all_mode_trips(self):
        self.assertEqual(all_scope_problems(self, {}, "1"), [])
        mutant = finalize_hardwired(tccv.read_rel(ALL_STATE_REL))
        self.assertIn("state was moved",
                      all_scope_problems(self, {ALL_STATE_REL: mutant}, "1"))

    def test_mutant_target_check_before_migration_trips(self):
        live = tccv.read_rel(STATE_REL)
        self.assertEqual(check_order_problems(live), [])
        mutant = owner_section_moved_before_migration(live)
        self.assertEqual(mutant.count(CHECK_NEEDLE), 1)
        self.assertEqual(mutant.count(OWNER_HEADING), 1)
        self.assertEqual(check_order_problems(mutant),
                         ["owner check runs before the forward migration"])

    def test_mutant_pr_owner_value_from_pr_ref_trips(self):
        self.assertEqual(pr_owner_value_problems(self, "PR_TARGET"), [])
        self.assertEqual(len(pr_owner_value_problems(self, "PR_REF")), 2)

    def test_owner_check_repo_derivation_matches_the_key_fence(self):
        self.assertEqual(repo_derivation_problems(
            tccv.read_rel(STATE_REL), tccv.read_rel(ALL_STATE_REL)), [])

    def test_mutant_owner_check_repo_derivation_changed_trips(self):
        state, all_state = (tccv.read_rel(STATE_REL),
                            tccv.read_rel(ALL_STATE_REL))
        self.assertEqual(repo_derivation_problems(state, all_state), [])
        here = '--repo "$(git rev-parse --show-toplevel | xargs basename)"'
        there = '--repo "$(basename "$(git rev-parse --show-toplevel)")"'
        self.assertEqual(state.count(here), 1)
        self.assertEqual(all_state.count(there), 1)
        mutant = state.replace(here, there)
        problems = repo_derivation_problems(mutant, all_state)
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("05-state.md:"), problems)


SINGLE_WRITER_PHRASE = ("written ONLY by `scope_bind.py target-stamp`, the "
                        "only write path for the root `target` key")
STAMP_SECTION_HEAD = ("Then, on every route (default, PR, range, GSD phase "
                      "and `--all`), run in its own Bash call:")
STAMP_SECTION_TAIL = "Do not write, edit or delete `target` by hand.\n"
SPINE_STOP_SENTENCE = (
    "If Phase 0.5's saved-progress owner check stops the run (the saved "
    "progress belongs to a different review), stop there: do not read "
    "`90-finalize.md`.")
REVIEW_SPINE_REL = "commands/review.md"
DEEP_SPINE_REL = "commands/deep-review.md"


def persist_prose_problems(text):
    """[] when 45-persist.md names `scope_bind.py target-stamp` as the one
    writer of root `target` and runs the stamp fence before the
    scope_trust record fence."""
    problems = []
    if SINGLE_WRITER_PHRASE not in text:
        problems.append("single-writer phrase for `target` not found")
    stamp, record = text.find(STAMP_NEEDLE), text.find(RECORD_NEEDLE)
    if stamp < 0 or record < 0:
        problems.append("stamp or record fence not found")
    elif stamp > record:
        problems.append("stamp fence comes after the scope_trust record fence")
    return problems


def stamp_moved_after_record(text):
    """A mutant: the stamp fence and its paragraph moved to just after the
    scope_trust record fence."""
    start = text.index(STAMP_SECTION_HEAD)
    end = text.index(STAMP_SECTION_TAIL, start) + len(STAMP_SECTION_TAIL)
    section = text[start:end]
    rest = text[:start] + text[end:]
    record = rest.index(RECORD_NEEDLE)
    after = rest.index("\n```\n", record) + len("\n```\n")
    return rest[:after] + "\n" + section + rest[after:]


def spine_stop_problems(review_text, deep_review_text):
    """[] when both command spines stop a Close out at a Phase 0.5 owner
    stop before reading 90-finalize.md."""
    return ["%s: owner-stop sentence not found" % label
            for label, text in (("review.md", review_text),
                                ("deep-review.md", deep_review_text))
            if SPINE_STOP_SENTENCE not in text]


def same_branch_resume_problems(case, texts):
    """A default review on feat/a persisted and stamped through the prose
    in `texts`, then run again on feat/a: [] when the second run resumes."""
    j = Journey(case, owner_repo(case), texts=texts, strict=False)
    j.review("default", "default", "")
    j.bind("default")
    j.migrate()
    result = j.check("default", "", "0")
    if result is None or result["target"] != "match":
        return ["second run did not resume (%s)"
                % (result and (result["target"] or result["err"].strip()))]
    return []


class OwnerStamp(OwnerCase):

    def test_target_kinds_all_scope_resumes_and_other_scope_is_archived(self):
        repo = all_repo(self)
        j = self.journey(repo)
        literal = narrow_literal_for(
            ALL_OWNER_NARROW, lambda t: tpng.run_bash(new_guard(t), repo))
        self.assert_target(j.review("all", "all", literal, literal), "new")
        self.assert_owner(j, "all", ALL_OWNER_NARROW)
        j.bind("all", literal)
        self.assert_target(j.check("all", literal, "0"), "match")
        # The owner of a key is the scope that stamped it: another scope's
        # progress found there (planted) is archived, never resumed.
        j.plant(target("all", ALL_OTHER_OWNER))
        before = j.state_bytes()
        result = j.check("all", literal, "0")
        self.assert_set_aside(j, result, before, "--all " + ALL_OTHER_OWNER,
                              "--all " + ALL_OWNER_NARROW)

    def test_stamp_refuses_a_different_owner(self):
        j = self.journey(owner_repo(self))
        j.bind("default")
        j.plant(target("default", "feat/a"))
        before = j.state_bytes()
        j.checkout("feat-a")
        rc, out, err = j.stamp("default", "")
        self.assertEqual((rc, out, err),
                         (1, "", scope_bind.HALT_STAMP_OTHER))
        self.assertEqual(j.state_bytes(), before)

    def test_mutant_stamp_fence_removed_trips(self):
        self.assertEqual(same_branch_resume_problems(self, {}), [])
        mutant = without_fence(tccv.read_rel(PERSIST_REL), STAMP_NEEDLE)
        self.assertEqual(_fences(mutant, STAMP_NEEDLE), [])
        self.assertEqual(len(same_branch_resume_problems(
            self, {PERSIST_REL: mutant})), 1)

    def test_persist_prose_names_the_single_writer(self):
        self.assertEqual(persist_prose_problems(tccv.read_rel(PERSIST_REL)),
                         [])

    def test_mutant_persist_single_writer_phrase_removed_trips(self):
        live = tccv.read_rel(PERSIST_REL)
        self.assertEqual(persist_prose_problems(live), [])
        self.assertEqual(live.count(SINGLE_WRITER_PHRASE), 1)
        self.assertEqual(
            persist_prose_problems(live.replace(SINGLE_WRITER_PHRASE, "")),
            ["single-writer phrase for `target` not found"])

    def test_mutant_stamp_after_record_order_trips(self):
        live = tccv.read_rel(PERSIST_REL)
        self.assertEqual(persist_prose_problems(live), [])
        mutant = stamp_moved_after_record(live)
        self.assertEqual(len(_fences(mutant, STAMP_NEEDLE)), 1)
        self.assertEqual(persist_prose_problems(mutant),
                         ["stamp fence comes after the scope_trust record "
                          "fence"])

    def test_spines_stop_before_finalize_on_owner_stop(self):
        self.assertEqual(spine_stop_problems(
            tccv.read_rel(REVIEW_SPINE_REL), tccv.read_rel(DEEP_SPINE_REL)),
            [])

    def test_mutant_spine_owner_stop_sentence_removed_trips(self):
        texts = {REVIEW_SPINE_REL: tccv.read_rel(REVIEW_SPINE_REL),
                 DEEP_SPINE_REL: tccv.read_rel(DEEP_SPINE_REL)}
        self.assertEqual(spine_stop_problems(texts[REVIEW_SPINE_REL],
                                             texts[DEEP_SPINE_REL]), [])
        for rel, label in ((REVIEW_SPINE_REL, "review.md"),
                           (DEEP_SPINE_REL, "deep-review.md")):
            with self.subTest(spine=rel):
                mutant = dict(texts)
                self.assertEqual(mutant[rel].count(SPINE_STOP_SENTENCE), 1)
                mutant[rel] = mutant[rel].replace(SPINE_STOP_SENTENCE, "")
                self.assertEqual(
                    spine_stop_problems(mutant[REVIEW_SPINE_REL],
                                        mutant[DEEP_SPINE_REL]),
                    ["%s: owner-stop sentence not found" % label])


# --------------------------------------------------------------------------- #
# Recorded outcomes through resume and Close out: range identity, narrowed
# `--all`, and saved progress from before owners were recorded. Every run
# goes through the live fences (range check, narrow guard, key, migrate,
# owner check, stamp) exactly as `Journey` plays them.
# --------------------------------------------------------------------------- #
RANGE_STEPS_HEAD = "**Steps 3-5 apply to default and GSD modes only.**"
RANGE_STEPS_PHRASES = (
    "PR and range modes never use the saved commit to choose what is "
    "reviewed",
    "skip steps 3, 4 and 5",
    "with the route's fixed diff from Phase 0 on every pass")
FEAT_MOVED_LINE = "feat moved after pass 1"
MAIN_MOVED_FILE = "main-only.txt"
OTHER_ENDPOINTS = ("main..HEAD", "feat..main", "main~1..feat")
ALL_SCOPES = ("src/api", "src/web", "")
MIGRATED_SUFFIX = ".migrated-format-53"
ARCHIVED_SUFFIX = ".archived-2026-01-01"
GSD_PROVEN_ID = "02-code-review"     # cannot be `repo-<branch>`
GSD_UNPROVEN_ID = "repo-feat"        # folder `repo` on branch `feat` gives it


def range_never_narrowed_problems(state_text):
    """[] when 05-state.md has one paragraph starting with RANGE_STEPS_HEAD
    and it holds every phrase of RANGE_STEPS_PHRASES (a resumed PR or range
    review always reviews the route's fixed diff, never a narrowed one)."""
    lines = [l for l in state_text.split("\n")
             if l.strip().startswith(RANGE_STEPS_HEAD)]
    if len(lines) != 1:
        return ["want one paragraph starting %r, found %d"
                % (RANGE_STEPS_HEAD, len(lines))]
    return ["paragraph lacks %r" % p for p in RANGE_STEPS_PHRASES
            if p not in lines[0]]


def range_diff(j, literal):
    """The live `git diff "<range>"` fence of 00-scope.md with the printed
    RANGE= literal -> its stdout."""
    fence = tccv.substitute(tccv.fence_holding(SCOPE_REL, NEW_RANGE_DIFF),
                            [('"<range>"', '"%s"' % literal)])
    rc, out, err = j.run(fence)
    if rc != 0:
        raise AssertionError("range diff fence failed: %s" % err)
    return out


def commit_file(repo, rel, text, message):
    gitfixture.write(repo, rel, text)
    gitfixture.git(repo, "add", "-A")
    gitfixture.git(repo, "commit", "-qm", message)


def read_file(path):
    with open(path, "rb") as fh:
        return fh.read()


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh)


class RangeIdentity(OwnerCase):
    """A range's identity is its text as typed (D-06)."""

    def test_range_identity_same_text_resumes_after_both_ends_moved(self):
        repo = range_repo(self)
        j = self.journey(repo)
        value = j.range("main..feat")
        self.assertEqual(value, "main..feat")
        self.assert_target(j.review("range", "range", value), "new")
        self.assert_owner(j, "range", "main..feat")
        key, before = j.state_file, j.state_bytes()
        self.assertNotIn(FEAT_MOVED_LINE, range_diff(j, value))
        # Both ends move after pass 1.
        commit_file(repo, MAIN_MOVED_FILE, "main\n", "main moved")
        j.checkout("feat")
        commit_file(repo, "a.txt", "a\nb\n%s\n" % FEAT_MOVED_LINE,
                    "feat moved")
        j.checkout("main")
        again = j.range("main..feat")
        self.assertEqual(again, value)
        self.assertEqual(j.bind("range"), key)
        j.migrate()
        self.assert_target(j.check("range", again, "0"), "match")
        self.assertEqual(j.state_bytes(), before)
        self.assertEqual(j.superseded(), [])
        # The resumed pass reviews the updated code.
        self.assertIn("+" + FEAT_MOVED_LINE, range_diff(j, again).split("\n"))
        j.persist(2)
        self.assertEqual(j.stamp("range", again),
                         (0, "TARGET_RECORD=unchanged\n", ""))
        self.assertEqual([p["pass_number"] for p in j.state()["passes"]],
                         [1, 2])
        self.assert_target(j.check("range", again, "1"), "match")

    def assert_different_range_targets(self, owner_typed, this_typed):
        # Review: the other range's progress is archived, bytes kept.
        j = self.journey(range_repo(self))
        owner = j.range(owner_typed)
        self.assert_target(j.review("range", "range", owner), "new")
        before = j.state_bytes()
        this = j.range(this_typed)
        self.assertNotEqual(this, owner)
        j.bind("range")
        j.migrate()
        self.assert_set_aside(j, j.check("range", this, "0"), before,
                              "range " + owner, "range " + this)
        # Close out: refused, naming both commands; nothing touched.
        k = self.journey(range_repo(self))
        self.assert_target(k.review("range", "range", k.range(owner_typed)),
                           "new")
        before = k.state_bytes()
        k.bind("range")
        k.migrate()
        self.assert_refused(k, k.check("range", k.range(this_typed), "1"),
                            before, "range " + owner, "range " + this,
                            "Run /review %s --finalize" % owner,
                            "/review " + this)

    def test_range_identity_two_dots_vs_three_dots_are_different_targets(self):
        for owner, this in (("main..feat", "main...feat"),
                            ("main...feat", "main..feat")):
            with self.subTest(owner=owner, this=this):
                self.assert_different_range_targets(owner, this)

    def test_range_identity_different_endpoints_are_different_targets(self):
        for this in OTHER_ENDPOINTS:
            with self.subTest(this=this):
                self.assert_different_range_targets("main..feat", this)

    def test_range_identity_resumed_range_is_never_narrowed(self):
        self.assertEqual(range_never_narrowed_problems(
            tccv.read_rel(STATE_REL)), [])

    def test_mutant_range_identity_never_narrowed_lock_trips(self):
        live = tccv.read_rel(STATE_REL)
        self.assertEqual(range_never_narrowed_problems(live), [])
        for phrase in RANGE_STEPS_PHRASES:
            with self.subTest(phrase=phrase):
                self.assertEqual(live.count(phrase), 1)
                self.assertEqual(
                    range_never_narrowed_problems(live.replace(phrase, "")),
                    ["paragraph lacks %r" % phrase])
        self.assertEqual(len(range_never_narrowed_problems(
            live.replace(RANGE_STEPS_HEAD, ""))), 1)


class AllNarrowCloseOut(OwnerCase):
    """Narrowed `--all` (999.45, SC 3) through resume and Close out."""

    def setUp(self):
        self.repo = all_repo(self)

    def literal(self, typed):
        return narrow_literal_for(
            typed, lambda t: tpng.run_bash(new_guard(t), self.repo))

    def mark(self, j, marker):
        """Give the last persisted pass a distinguishing timestamp."""
        state = j.state()
        state["passes"][-1]["timestamp"] = marker
        self.assertEqual(state_shape.check_state(
            state, state_shape.load_schema("future")), [])
        write_json(j.path(), state)

    def test_all_narrow_close_out_binds_its_own_state(self):
        files, markers = {}, {}
        for i, scope in enumerate(ALL_SCOPES):
            literal = self.literal(scope)
            self.assertEqual(literal, scope)
            j = self.journey(self.repo)
            j.bind("all", literal)
            self.assert_target(j.check("all", literal, "0"), "new")
            j.persist(1)
            markers[scope] = "2026-11-0%dT00:00:00Z" % (i + 1)
            self.mark(j, markers[scope])
            self.assertEqual(j.stamp("all", literal),
                             (0, "TARGET_RECORD=written\n", ""))
            files[scope] = j.state_file
        self.assertEqual(len(set(files.values())), 3, files)
        statepath = live_statepath()
        for scope in ALL_SCOPES:
            with self.subTest(scope=scope or "whole tree"):
                literal = self.literal(scope)
                j = self.journey(self.repo)
                self.assertEqual(j.bind("all", literal), files[scope])
                self.assertEqual(files[scope], candidate_all_key(statepath, scope))
                self.assert_target(j.check("all", literal, "1"), "match")
                self.assert_owner(j, "all", scope)
                self.assertEqual([p["timestamp"] for p in j.state()["passes"]],
                                 [markers[scope]])
                self.assertEqual(j.superseded(), [])

    def test_all_narrow_rerun_same_scope_matches_and_appends(self):
        literal = self.literal("src/api")
        j = self.journey(self.repo)
        self.assert_target(j.review("all", "all", literal, literal), "new")
        before = j.state_bytes()
        j.bind("all", literal)
        self.assert_target(j.check("all", literal, "0"), "match")
        self.assertEqual(j.state_bytes(), before)
        # Every `--all` run is a fresh snapshot at pass 1, appended to the
        # same file (05-state-all.md (ii); 45-persist.md "Append").
        j.persist(1)
        self.assertEqual(j.stamp("all", literal),
                         (0, "TARGET_RECORD=unchanged\n", ""))
        self.assertEqual([p["pass_number"] for p in j.state()["passes"]],
                         [1, 1])
        self.assertEqual(j.superseded(), [])
        self.assert_owner(j, "all", "src/api")

    def test_all_narrow_legacy_whole_tree_file_is_archived(self):
        # 2.15.0 bound every fresh-shell `--all` run, narrowed or not, to the
        # whole-tree key, so a file there may have been written by any scope.
        j = self.journey(self.repo)
        j.bind("all", "")
        j.plant(None)
        before = j.state_bytes()
        # A narrowed run binds its own key now and never touches it.
        for scope in ("src/api", "src/web"):
            literal = self.literal(scope)
            k = self.journey(self.repo)
            self.assertNotEqual(k.bind("all", literal), j.state_file)
            self.assert_target(k.check("all", literal, "0"), "new")
            self.assertEqual(j.state_bytes(), before)
        # Close out of the scope bound to that key: refused, untouched.
        result = j.check("all", "", "1")
        self.assertEqual((result["rc"], result["out"]), (1, ""))
        self.assertEqual(result["err"], scope_bind.REFUSE_LEGACY % (
            "/review --all", "--all (whole tree)"))
        self.assertEqual(j.state_bytes(), before)
        self.assertEqual(j.superseded(), [])
        # Review of that scope: archived, bytes kept, earlier-version notice.
        result = j.check("all", "", "0")
        self.assert_target(result, "set-aside")
        self.assertIsNone(j.state_bytes())
        self.assertEqual(j.superseded(), [result["superseded"]])
        self.assertEqual(read_file(j.path(result["superseded"])), before)
        self.assertEqual(result["notice"], scope_bind.NOTICE_LEGACY % (
            result["superseded"], "--all (whole tree)")
            + scope_bind.NOTICE_TAIL % "review")


def old_all_key(case, old_root, repo):
    """The `--all` state file the literal 2.15.0 key fence binds in a fresh
    shell (no NARROW set): the 2.15.0 whole-tree key."""
    rc, out, err = tpng.run_bash(
        old_fence(old_root, ALL_STATE_REL, STATE_ALL_NEEDLE), repo,
        {"VC_ROOT": old_root})
    case.assertEqual(rc, 0, err)
    return tccv.printed_literal(out, "STATE_FILE")


class WholeTreeKey(OwnerCase):
    """The whole-tree `--all` key cannot equal a narrow's key, and a 2.15.0
    whole-tree file left at the old key is never resumed under the wrong
    owner and never deleted."""

    def setUp(self):
        self.repo = all_repo(self)

    def test_whole_tree_and_narrow_named_whole_tree_get_different_keys(self):
        whole = self.journey(self.repo).bind("all", "")
        named = self.journey(self.repo).bind("all", NARROW_NAMED_WHOLE_TREE)
        self.assertNotEqual(whole, named)
        statepath = live_statepath()
        self.assertEqual(whole, all_key(statepath, WHOLE_TREE_SCOPE_TOKEN))
        self.assertEqual(named, all_key(statepath, NARROW_NAMED_WHOLE_TREE))
        # The token cannot be typed as a narrow: the guard refuses it.
        with self.assertRaises(ScopeRefused):
            narrow_literal_for(WHOLE_TREE_SCOPE_TOKEN, lambda t: tpng.run_bash(
                new_guard(t), self.repo))
        self.assertEqual(narrow_literal_for(
            NARROW_NAMED_WHOLE_TREE,
            lambda t: tpng.run_bash(new_guard(t), self.repo)),
            NARROW_NAMED_WHOLE_TREE)

    def test_whole_tree_and_narrow_named_whole_tree_each_keep_their_own(self):
        files = {}
        for scope in ("", NARROW_NAMED_WHOLE_TREE):
            j = self.journey(self.repo)
            self.assert_target(j.review("all", "all", scope, scope), "new")
            files[scope] = j.state_file
        self.assertEqual(len(set(files.values())), 2, files)
        for scope in ("", NARROW_NAMED_WHOLE_TREE):
            with self.subTest(scope=scope or "whole tree"):
                j = self.journey(self.repo)
                self.assertEqual(j.bind("all", scope), files[scope])
                self.assert_target(j.check("all", scope, "0"), "match")
                self.assert_target(j.check("all", scope, "1"), "match")
                self.assert_owner(j, "all", scope)
                self.assertEqual(j.superseded(), [])

    def test_old_whole_tree_file_at_the_old_key_is_never_resumed(self):
        old_root = materialize_v215_scope(self)
        old_key = old_all_key(self, old_root, self.repo)
        # The 2.15.0 whole-tree key is the key the narrow `whole-tree` binds
        # now, and not the whole tree's.
        named = self.journey(self.repo)
        self.assertEqual(named.bind("all", NARROW_NAMED_WHOLE_TREE), old_key)
        named.plant(None)  # 2.15.0 recorded no owner
        before = named.state_bytes()
        # The whole tree binds its new key: nothing to resume, nothing to
        # close; the old file is left exactly where it was.
        whole = self.journey(self.repo)
        self.assertNotEqual(whole.bind("all", ""), old_key)
        self.assert_target(whole.check("all", "", "1"), "new")
        self.assert_target(whole.check("all", "", "0"), "new")
        self.assertEqual(named.state_bytes(), before)
        self.assertEqual(named.superseded(), [])
        # Close out of the narrow `whole-tree` reaches the old file: refused,
        # nothing moved.
        result = named.check("all", NARROW_NAMED_WHOLE_TREE, "1")
        self.assertEqual((result["rc"], result["out"]), (1, ""))
        self.assertEqual(result["err"], scope_bind.REFUSE_LEGACY % (
            "/review --all whole-tree", "--all whole-tree"))
        self.assertEqual(named.state_bytes(), before)
        self.assertEqual(named.superseded(), [])
        # A review of it archives it, bytes kept, earlier-version notice.
        result = named.check("all", NARROW_NAMED_WHOLE_TREE, "0")
        self.assert_target(result, "set-aside")
        self.assertIsNone(named.state_bytes())
        self.assertEqual(named.superseded(), [result["superseded"]])
        self.assertEqual(read_file(named.path(result["superseded"])), before)
        self.assertEqual(result["notice"], scope_bind.NOTICE_LEGACY % (
            result["superseded"], "--all whole-tree")
            + scope_bind.NOTICE_TAIL % "review")

    def test_mutant_whole_tree_token_line_removed_trips(self):
        live = state_all_text()
        self.assertEqual(live.count(WHOLE_TREE_TOKEN_LINE), 1)
        mutant = tpng.without_line(live, WHOLE_TREE_TOKEN_LINE)
        whole = state_file_of(tpng.run_bash(bind_narrow(mutant, ""),
                                            self.repo))
        named = state_file_of(tpng.run_bash(
            bind_narrow(mutant, NARROW_NAMED_WHOLE_TREE), self.repo))
        # The collision the line exists to prevent.
        self.assertEqual(whole, named)


# The three non-GSD kinds of saved progress from before owners were
# recorded: (kind, how this review is named, its review command).
LEGACY_KINDS = (("default", "branch feat/a", "/review"),
                ("pr", "PR #13", "/review 13"),
                ("range", "range main..feat/a", "/review main..feat/a"))


class LegacyState(OwnerCase):
    """Saved progress with no recorded owner (D-09)."""

    def route(self, kind):
        """(journey, owner-check value) for a `kind` review on feat/a; the
        key is not bound yet."""
        if kind == "pr":
            j = self.journey(owner_repo(self, origin=SAME_REPO_ORIGIN),
                             path=stub_gh(self))
            return j, j.pr("13")[1]
        j = self.journey(owner_repo(self))
        return j, (j.range("main..feat/a") if kind == "range" else "")

    def test_legacy_gsd_proven_is_adopted_then_stamped(self):
        j = self.journey(owner_repo(self))
        j.bind("gsd", GSD_PROVEN_ID)
        j.plant(None)
        before = j.state_bytes()
        j.migrate()
        for finalize in ("0", "1"):
            self.assert_target(j.check("gsd", GSD_PROVEN_ID, finalize),
                               "adopt")
            self.assertEqual(j.state_bytes(), before)
            self.assertEqual(j.superseded(), [])
        j.persist(2)
        self.assertEqual(j.stamp("gsd", GSD_PROVEN_ID),
                         (0, "TARGET_RECORD=written\n", ""))
        self.assert_owner(j, "gsd", GSD_PROVEN_ID)
        self.assertEqual([p["pass_number"] for p in j.state()["passes"]],
                         [1, 2])
        j.bind("gsd", GSD_PROVEN_ID)
        j.migrate()
        for finalize in ("0", "1"):
            self.assert_target(j.check("gsd", GSD_PROVEN_ID, finalize),
                               "match")

    def test_legacy_gsd_not_proven_when_id_could_be_a_branch_key(self):
        # Folder `repo` on branch `feat` wrote this same key in 2.15.0.
        j = self.journey(owner_repo(self, branches=("feat",), start="feat"))
        self.assertEqual(j.bind("default"), j.bind("gsd", GSD_UNPROVEN_ID))
        j.plant(None)
        before = j.state_bytes()
        j.migrate()
        result = j.check("gsd", GSD_UNPROVEN_ID, "1")
        self.assertEqual((result["rc"], result["out"]), (1, ""))
        self.assertEqual(result["err"], scope_bind.REFUSE_LEGACY % (
            "/review " + GSD_UNPROVEN_ID, "phase " + GSD_UNPROVEN_ID))
        self.assertEqual(j.state_bytes(), before)
        self.assertEqual(j.superseded(), [])
        result = j.check("gsd", GSD_UNPROVEN_ID, "0")
        self.assert_target(result, "set-aside")
        self.assertEqual(read_file(j.path(result["superseded"])), before)
        self.assertEqual(result["notice"], scope_bind.NOTICE_LEGACY % (
            result["superseded"], "phase " + GSD_UNPROVEN_ID)
            + scope_bind.NOTICE_TAIL % "review")
        # Control: in a folder whose name the id does not start with, the
        # same id is proven and adopted.
        k = self.journey(owner_repo(self, name="other"))
        k.bind("gsd", GSD_UNPROVEN_ID)
        k.plant(None)
        k.migrate()
        self.assert_target(k.check("gsd", GSD_UNPROVEN_ID, "0"), "adopt")

    def test_legacy_default_pr_range_archived_on_review_bytes_kept(self):
        for kind, this, _command in LEGACY_KINDS:
            with self.subTest(kind=kind):
                j, value = self.route(kind)
                j.bind(kind)
                j.plant(None)
                before = j.state_bytes()
                j.migrate()
                result = j.check(kind, value, "0")
                self.assert_target(result, "set-aside")
                self.assertIsNone(j.state_bytes())
                self.assertEqual(j.superseded(), [result["superseded"]])
                self.assertEqual(read_file(j.path(result["superseded"])),
                                 before)
                self.assertEqual(result["notice"], scope_bind.NOTICE_LEGACY % (
                    result["superseded"], this)
                    + scope_bind.NOTICE_TAIL % "review")

    def test_legacy_default_pr_range_refused_on_close_out(self):
        for kind, this, command in LEGACY_KINDS:
            with self.subTest(kind=kind):
                j, value = self.route(kind)
                j.bind(kind)
                j.plant(None)
                before = j.state_bytes()
                j.migrate()
                result = j.check(kind, value, "1")
                self.assertEqual((result["rc"], result["out"]), (1, ""))
                self.assertEqual(result["err"], scope_bind.REFUSE_LEGACY % (
                    command, this))
                self.assertEqual(j.state_bytes(), before)
                self.assertEqual(j.superseded(), [])
                self.assertFalse(j.has_report())

    def test_legacy_previous_format_file_is_migrated_then_archived(self):
        for kind, this, _command in LEGACY_KINDS:
            with self.subTest(kind=kind):
                j, value = self.route(kind)
                j.bind(kind)
                legacy = j.path(j.legacy_state_file)
                write_json(legacy, owned_state(None))
                before = read_file(legacy)
                self.assertIsNone(j.state_bytes())
                j.migrate()
                # Brought forward, the original archived beside it ...
                self.assertEqual(j.state_bytes(), before)
                self.assertFalse(os.path.exists(legacy))
                self.assertEqual(read_file(legacy + MIGRATED_SUFFIX), before)
                # ... THEN checked: the copy is archived, never resumed.
                result = j.check(kind, value, "0")
                self.assert_target(result, "set-aside")
                self.assertIsNone(j.state_bytes())
                self.assertEqual(read_file(j.path(result["superseded"])),
                                 before)
                self.assertEqual(read_file(legacy + MIGRATED_SUFFIX), before)
                self.assertEqual(result["notice"], scope_bind.NOTICE_LEGACY % (
                    result["superseded"], this)
                    + scope_bind.NOTICE_TAIL % "review")

    def plant_archives(self, j):
        """`.archived-` and `.migrated-format-53` files next to the state
        and the old-location file -> {path: bytes}."""
        planted = {}
        for n, path in enumerate((j.path() + ARCHIVED_SUFFIX,
                                  j.path() + MIGRATED_SUFFIX,
                                  j.path(j.legacy_state_file)
                                  + MIGRATED_SUFFIX)):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            data = json.dumps(owned_state(target("default", "old-%d" % n)))
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(data)
            planted[path] = data.encode("utf-8")
        return planted

    def test_legacy_existing_archives_are_untouched(self):
        for journey in ("legacy review", "legacy close out",
                        "owner close out refused", "owner review then close out"):
            with self.subTest(journey=journey):
                j = self.journey(owner_repo(self))
                j.bind("default")
                legacy = journey.startswith("legacy")
                j.plant(None if legacy else target("default", "feat/a"))
                planted = self.plant_archives(j)
                if not legacy:
                    j.checkout("feat-a")
                    j.bind("default")
                j.migrate()
                finalize = "1" if "close out" in journey else "0"
                if journey == "owner review then close out":
                    finalize = "0"
                result = j.check("default", "", finalize)
                if finalize == "0":
                    self.assert_target(result, "set-aside")
                    j.persist(1)
                    j.stamp("default", "")
                    j.bind("default")
                    j.migrate()
                    self.assert_target(j.check("default", "", "1"), "match")
                else:
                    self.assertEqual(result["rc"], 1)
                for path, data in planted.items():
                    self.assertEqual(read_file(path), data, path)


# --------------------------------------------------------------------------- #
# Every Close out refusal clears by the commands it names (D-08; Phase 66
# D-16: no refusal loops). A named command is replayed the way Phase 0
# routes it: its scope text goes through the live PR-check, range-check,
# phase-lookup or narrow-guard fence, and the printed literal is what the
# key fence and the owner check get.
# --------------------------------------------------------------------------- #
FINALIZE_FLAG = "--finalize"
_SWITCH_STEP = re.compile(r"Switch to branch (\S+) and run (/\S.*)")
CLEAR_FILES = {"src/api/a.py": "x = 1\n", "src/web/b.py": "x = 1\n",
               "top.py": "x = 1\n", ".planning/phases/repo-x/.keep": "",
               ".planning/phases/repo-feat/.keep": ""}
OWNER_BRANCHES_CLEAR = ("feat/a", "feat-a", "x")
THIS_BRANCHES_CLEAR = ("feat", "feat-a")


class QuietJourney(Journey):
    """A Journey whose persisted passes found nothing: the saved progress
    holds no open finding, so a Close out that reaches Finalize may write
    the report."""

    def persist(self, pass_number):
        super().persist(pass_number)
        state = self.state()
        state["passes"][-1]["findings"] = []
        problems = state_shape.check_state(state,
                                           state_shape.load_schema("future"))
        if problems:
            raise AssertionError("persisted state invalid: %r" % problems)
        write_json(self.path(), state)


def split_command(named, word):
    """(scope text, finalize word) of a named `/<word> [scope] [--finalize]`
    command."""
    prefix = "/" + word
    if named != prefix and not named.startswith(prefix + " "):
        raise AssertionError("%r is not a /%s command" % (named, word))
    words = named[len(prefix):].split()
    finalize = "0"
    if words and words[-1] == FINALIZE_FLAG:
        finalize, words = "1", words[:-1]
    return " ".join(words), finalize


def replay(j, named, word="review"):
    """Phase 0 and the Phase 0.5 key of the named command, through the live
    fences, in the order 00-scope.md tries the routes (PR, range, GSD
    phase; `--all` and no scope have their own) -> (kind, value, finalize
    word). The key is bound and, off `--all`, the migration has run."""
    scope, finalize = split_command(named, word)
    if scope == "":
        j.bind("default")
        j.migrate()
        return "default", "", finalize
    if scope == "--all" or scope.startswith("--all "):
        literal = narrow_literal_for(scope[len("--all"):].strip(),
                                     lambda t: j.run(new_guard(t)))
        j.bind("all", literal)
        return "all", literal, finalize
    if scope.isdigit() or scope.startswith("https://"):
        kind, value = "pr", j.pr(scope)[1]
        j.bind("pr")
    elif ".." in scope:
        kind, value = "range", j.range(scope)
        j.bind("range")
    else:
        rc, out, err = j.run(new_lookup(scope))
        if rc != 0:
            raise AssertionError("phase lookup refused %r: %s" % (scope, err))
        kind, value = "gsd", tccv.printed_literal(out, "PHASE_ID")
        j.bind("gsd", value)
    j.migrate()
    return kind, value, finalize


def parse_step(step):
    """(branch to switch to, or None; command) of an owner close-out step."""
    found = _SWITCH_STEP.fullmatch(step)
    if found:
        return found.group(1), found.group(2)
    if step.startswith("Run "):
        return None, step[len("Run "):]
    raise AssertionError("not a close-out step: %r" % step)


def named_command_problems(refusal, commands):
    """[] when every command replayed is named, verbatim, in the refusal."""
    return ["%r is not named in the refusal" % c for c in commands
            if c not in refusal]


def finalize_entry(case, j, kind):
    """The working-tree finalize_inputs.py on the bound state file with a
    fresh empty fingerprint file and the route's switches -> (rc, answer)."""
    blob = os.path.join(_temp_dir(case, "blobs-"), "blobs.json")
    with open(blob, "wb"):
        pass
    switches = {"pr_mode": kind == "pr", "range_mode": kind == "range"}
    rc, out = tcf.run_new_cli(tcf.argv_for(j.path(), blob, switches), j.repo)
    return rc, (json.loads(out) if rc == 0 else out)


# (label, owner branch, owner command, this branch, this command, owner
#  display, owner close-out step, this display); %s = the command word.
OWNER_REFUSALS = (
    ("default on another branch", "feat/a", "/%s", "feat-a", "/%s",
     "branch feat/a", "Switch to branch feat/a and run /%s --finalize",
     "branch feat-a"),
    ("pr number", "feat/a", "/%s 12", "feat/a", "/%s 13",
     "PR #12", "Run /%s 12 --finalize", "PR #13"),
    ("pr in another repository", "feat/a",
     "/%s https://github.com/other/repo/pull/12", "feat/a", "/%s 12",
     "PR github.com/other/repo#12",
     "Run /%s https://github.com/other/repo/pull/12 --finalize", "PR #12"),
    ("range", "feat/a", "/%s main..feat/a", "feat/a", "/%s main...feat/a",
     "range main..feat/a", "Run /%s main..feat/a --finalize",
     "range main...feat/a"),
    ("gsd", "x", "/%s repo-x", "x", "/%s",
     "phase repo-x", "Run /%s repo-x --finalize", "branch x"),
    ("all narrow", "feat/a", "/%s --all src/api", "feat/a",
     "/%s --all src/web", "--all src/api", "Run /%s --all src/api --finalize",
     "--all src/web"),
    ("all whole tree", "feat/a", "/%s --all", "feat/a", "/%s --all src",
     "--all (whole tree)", "Run /%s --all --finalize", "--all src"),
)

# Saved progress with no owner or an invalid one: only "start this" exists.
# (label, stored target (absent = None), refusal template, this command,
#  this display, this branch)
NO_OWNER_REFUSALS = (
    ("legacy default", None, "legacy", "/%s", "branch feat-a", "feat-a"),
    ("legacy pr", None, "legacy", "/%s 13", "PR #13", "feat-a"),
    ("legacy range", None, "legacy", "/%s main..feat", "range main..feat",
     "feat-a"),
    ("legacy all", None, "legacy", "/%s --all src/web", "--all src/web",
     "feat-a"),
    ("legacy gsd not proven", None, "legacy", "/%s repo-feat",
     "phase repo-feat", "feat"),
    ("invalid owner: a PR web address",
     {"kind": "pr", "value": "https://github.com/hostile-o/r/pull/13"},
     "unmatched", "/%s 13", "PR #13", "feat-a"),
    ("invalid owner: unknown kind", {"kind": "branch", "value": "feat"},
     "unmatched", "/%s", "branch feat", "feat"),
    ("invalid owner: not an object", "feat-a", "unmatched", "/%s",
     "branch feat-a", "feat-a"),
)
_NO_OWNER_TEMPLATE = {"legacy": scope_bind.REFUSE_LEGACY,
                      "unmatched": scope_bind.REFUSE_UNMATCHED}


def mismatch_start_rows():
    """The 68-05 mismatch grid as start-this rows: (label, stored owner,
    expected refusal template args, this command, this branch)."""
    rows = []
    for (label, owner, owner_disp, step, kind, value, this_disp,
         cmd) in tsb.MISMATCH_ROWS:
        rows.append((label, owner, (owner_disp, this_disp, step, owner_disp,
                                    cmd, this_disp), cmd,
                     value if kind == "default" else "feat-a", kind, value))
    return rows


class RefusalClears(OwnerCase):
    """For a refusal R printed for (owner O, this target T, file F): the
    owner step binds F again with TARGET=match and reaches Finalize; the
    start-this step archives F and, after one persisted pass, T's Close out
    is TARGET=match and reaches Finalize."""

    def setUp(self):
        self.gh = stub_gh(self)

    def quiet(self, branches=OWNER_BRANCHES_CLEAR, start="feat/a"):
        repo = owner_repo(self, origin=SAME_REPO_ORIGIN, branches=branches,
                          start=start, files=CLEAR_FILES)
        return QuietJourney(self, repo, path=self.gh)

    def assert_reaches_finalize(self, j, kind):
        rc, answer = finalize_entry(self, j, kind)
        self.assertEqual(rc, 0, answer)
        self.assertEqual((answer["action"], answer["next"]),
                         ("write", "write-review-md"))

    # -- producing a refusal ------------------------------------------- #
    def owner_refusal(self, row, word):
        """The owner reviewed for real, then this target's Close out ->
        dict(j, err, owner (kind, value, file), this (kind, value, file),
        before)."""
        (_label, o_branch, o_cmd, t_branch, t_cmd, o_disp, step,
         t_disp) = row
        j = self.quiet()
        j.checkout(o_branch)
        kind_o, value_o, _fin = replay(j, o_cmd % word, word)
        self.assert_target(j.check(kind_o, value_o, "0", command=word), "new")
        j.persist(1)
        self.assertEqual(j.stamp(kind_o, value_o),
                         (0, "TARGET_RECORD=written\n", ""))
        owner_file = j.state_file
        j.checkout(t_branch)
        kind_t, value_t, fin = replay(j, t_cmd % word + " " + FINALIZE_FLAG,
                                      word)
        self.assertEqual(fin, "1")
        if j.state_file != owner_file:
            # The `--all` key is a function of the narrow: another scope's
            # progress reaches this key only as a copy.
            self.assertEqual((kind_o, kind_t), ("all", "all"))
            with open(j.path(), "wb") as fh:
                fh.write(read_file(j.path(owner_file)))
        before = j.state_bytes()
        result = j.check(kind_t, value_t, "1", command=word)
        self.assert_refused(j, result, before, o_disp, t_disp, step % word,
                            t_cmd % word)
        return {"j": j, "err": result["err"], "before": before,
                "owner": (kind_o, value_o, owner_file),
                "this": (kind_t, value_t, j.state_file)}

    def start_refusal(self, stored, this_cmd, this_branch, want_err, word):
        """`stored` saved at this target's key, then its Close out ->
        dict(j, err, this (kind, value), before)."""
        j = self.quiet(branches=THIS_BRANCHES_CLEAR, start="feat-a")
        j.checkout(this_branch)
        kind, value, fin = replay(j, this_cmd + " " + FINALIZE_FLAG, word)
        self.assertEqual(fin, "1")
        j.plant(stored)
        before = j.state_bytes()
        result = j.check(kind, value, "1", command=word)
        self.assertEqual((result["rc"], result["out"], result["err"]),
                         (1, "", want_err))
        self.assertEqual(j.state_bytes(), before)
        self.assertEqual(j.superseded(), [])
        return {"j": j, "err": result["err"], "this": (kind, value),
                "before": before}

    def start_rows(self, word):
        """Every start-this case -> [(label, refusal dict, this command)]."""
        out = []
        for (label, owner, args, cmd, branch, kind,
             value) in mismatch_start_rows():
            want = scope_bind.REFUSE_OWNER % (args[0], args[1],
                                              args[2] % word, args[3],
                                              args[4] % word, args[5])
            got = self.start_refusal(owner, cmd % word, branch, want, word)
            if kind == "default":
                # The default owner value is read from git inside the fence.
                self.assertEqual(gitfixture.git(
                    got["j"].repo, "branch", "--show-current").stdout.strip(),
                    value, label)
                value = ""
            self.assertEqual(got["this"], (kind, value), label)
            out.append((label, got, cmd % word))
        for label, stored, form, cmd, disp, branch in NO_OWNER_REFUSALS:
            want = _NO_OWNER_TEMPLATE[form] % (cmd % word, disp)
            out.append((label, self.start_refusal(stored, cmd % word, branch,
                                                  want, word), cmd % word))
        return out

    # -- the two steps --------------------------------------------------- #
    def clear_by_owner_step(self, row, word):
        got = self.owner_refusal(row, word)
        j = got["j"]
        kind_o, value_o, owner_file = got["owner"]
        this_file = got["this"][2]
        branch, command = parse_step(row[6] % word)
        self.assertEqual(named_command_problems(
            got["err"], [row[6] % word, command]), [])
        if branch is not None:
            j.checkout(branch)
        self.assertEqual(replay(j, command, word), (kind_o, value_o, "1"))
        self.assert_target(j.check(kind_o, value_o, "1", command=word),
                           "match")
        if kind_o == "all":
            # The owner's own progress, at the owner's own key; the copy at
            # this scope's key is untouched (only start-this clears it).
            self.assertEqual(j.state_file, owner_file)
            self.assertNotEqual(owner_file, this_file)
        else:
            self.assertEqual(j.state_file, this_file)
        self.assertEqual(read_file(j.path(this_file)), got["before"])
        self.assert_reaches_finalize(j, kind_o)

    def clear_by_start_this(self, got, command, word):
        j = got["j"]
        kind, value = got["this"]
        self.assertEqual(named_command_problems(got["err"], [command]), [])
        self.assertEqual(replay(j, command, word), (kind, value, "0"))
        result = j.check(kind, value, "0", command=word)
        self.assert_target(result, "set-aside")
        self.assertEqual(read_file(j.path(result["superseded"])),
                         got["before"])
        j.persist(1)
        self.assertEqual(j.stamp(kind, value),
                         (0, "TARGET_RECORD=written\n", ""))
        self.assertEqual(replay(j, command + " " + FINALIZE_FLAG, word),
                         (kind, value, "1"))
        self.assert_target(j.check(kind, value, "1", command=word), "match")
        self.assert_reaches_finalize(j, kind)

    # -- the tests ------------------------------------------------------- #
    def test_refusal_clears_owner_step(self):
        for row in OWNER_REFUSALS:
            with self.subTest(owner=row[0]):
                self.clear_by_owner_step(row, "review")

    def test_refusal_clears_start_this_step(self):
        for row in OWNER_REFUSALS:
            with self.subTest(owner=row[0]):
                got = self.owner_refusal(row, "review")
                got["this"] = got["this"][:2]
                self.clear_by_start_this(got, row[4] % "review", "review")
        for label, got, command in self.start_rows("review"):
            with self.subTest(pair=label):
                self.clear_by_start_this(got, command, "review")

    def test_refusal_names_commands_that_exist_in_the_message(self):
        for row in OWNER_REFUSALS:
            with self.subTest(owner=row[0]):
                got = self.owner_refusal(row, "review")
                step = row[6] % "review"
                branch, command = parse_step(step)
                named = [step, command, row[4] % "review"]
                if branch is not None:
                    named.append("Switch to branch %s " % branch)
                self.assertEqual(named_command_problems(got["err"], named),
                                 [])
        for label, got, command in self.start_rows("review"):
            with self.subTest(pair=label):
                self.assertEqual(named_command_problems(got["err"],
                                                        [command]), [])

    def test_mutant_refusal_names_missing_command_trips(self):
        row = OWNER_REFUSALS[1]
        got = self.owner_refusal(row, "review")
        step = row[6] % "review"
        _branch, command = parse_step(step)
        self.assertEqual(named_command_problems(got["err"], [command]), [])
        self.assertEqual(got["err"].count(command), 1)
        mutant = got["err"].replace(command, "Run the owner's close-out")
        self.assertEqual(named_command_problems(mutant, [command]),
                         ["%r is not named in the refusal" % command])
        # A command the message does not name is reported, too.
        self.assertEqual(named_command_problems(got["err"],
                                                ["/review 14 --finalize"]),
                         ["'/review 14 --finalize' is not named in the "
                          "refusal"])

    def test_refusal_deep_review_command_word(self):
        for row in OWNER_REFUSALS:
            with self.subTest(owner=row[0]):
                self.clear_by_owner_step(row, "deep-review")
        for label, got, command in self.start_rows("deep-review"):
            with self.subTest(pair=label):
                self.assertIn("/deep-review", got["err"])
                self.assertNotIn("/review",
                                 got["err"].replace("/deep-review", ""))
                self.clear_by_start_this(got, command, "deep-review")

    def test_refusal_never_fires_across_pr_forms(self):
        for first in ("13", PR_ADDRESS):
            for later in ("13", PR_ADDRESS, PR_ADDRESS + "/files",
                          PR_ADDRESS + "/"):
                with self.subTest(first=first, later=later):
                    j = self.quiet()
                    kind, value, _fin = replay(j, "/review " + first)
                    self.assertEqual((kind, value), ("pr", "13"))
                    self.assert_target(j.check(kind, value, "0"), "new")
                    j.persist(1)
                    j.stamp(kind, value)
                    key, before = j.state_file, j.state_bytes()
                    self.assertEqual(replay(j, "/review %s --finalize"
                                            % later), ("pr", "13", "1"))
                    self.assertEqual(j.state_file, key)
                    self.assert_target(j.check("pr", "13", "1"), "match")
                    self.assertEqual(j.state_bytes(), before)
                    self.assertEqual(j.superseded(), [])
                    self.assert_reaches_finalize(j, "pr")


# --------------------------------------------------------------------------- #
# The state key against the literal 2.15.0 key fences (BIND-03: no
# state-format migration; D-05). Each fence runs in a fresh process; the
# 2.15.0 `--all` fence is given nothing (a fresh shell has no NARROW).
# --------------------------------------------------------------------------- #
STATE_REPO_NAMES = ("r", "02", "my.repo")
STATE_BRANCHES = ("main", "feat/a", "feat-a", "release/1.2")
LONG_PHASE_ID = "07-a-phase-folder-name-of-sixty-characters-for-the-key-grids"
STATE_GSD_IDS = ("02-code-review", LONG_PHASE_ID)
STATE_NARROWS = ("", "src/api", "src/*.py")
SLUG_STEP = " | tr '/' '-'"
STATE_GRID = tuple(
    [(route, name, branch, "") for route in ("default", "pr", "range")
     for name in STATE_REPO_NAMES for branch in STATE_BRANCHES]
    + [("gsd", name, "main", phase_id) for name in STATE_REPO_NAMES
       for phase_id in STATE_GSD_IDS]
    + [("all", name, branch, narrow) for name in STATE_REPO_NAMES
       for branch in STATE_BRANCHES for narrow in STATE_NARROWS])
# Case kinds whose STATE_FILE= and LEGACY_STATE_FILE= must equal 2.15.0's.
MUST_NOT_DIFFER_STATE = ("default", "pr", "range", "gsd")
# The listed differences: kind -> what differs.
LISTED_STATE = {
    "all narrowed": "fresh shell: 2.15.0 binds the whole-tree key, the "
                    "candidate binds the narrow's own key (999.45)",
    "all whole tree": "2.15.0 hashes the scope token `whole-tree` (a legal "
                      "narrow); the candidate hashes `:whole-tree`, which no "
                      "allowed narrow can equal (68-REVIEW WR-03)",
}


def state_case_kind(case):
    route, _name, _branch, extra = case
    if route != "all":
        return route
    return "all narrowed" if extra else "all whole tree"


def _bound(result, legacy=True):
    rc, out, err = result
    if rc != 0:
        return ("refused", err.strip())
    return (tccv.printed_literal(out, "STATE_FILE"),
            tccv.printed_literal(out, "LEGACY_STATE_FILE") if legacy else None)


def state_repos(case):
    return {name: owner_repo(case, name=name,
                             branches=STATE_BRANCHES[1:], start="main")
            for name in STATE_REPO_NAMES}


def state_binding_differences(case, old_root, other_fence=None,
                              all_fence=None):
    """Every problem with the candidate key fences against the literal
    2.15.0 ones over STATE_GRID: a MUST_NOT_DIFFER case that differs or does
    not bind, or a LISTED case that does not differ the named way. [] when
    only the listed difference exists."""
    other_fence = other_fence or tccv.fence_holding(STATE_REL,
                                                    OTHER_KEY_NEEDLE)
    all_fence = all_fence or state_all_text()
    gsd_fence = tccv.fence_holding(STATE_REL, GSD_KEY_NEEDLE)
    old_other = old_fence(old_root, STATE_REL, OTHER_KEY_NEEDLE)
    old_gsd = old_fence(old_root, STATE_REL, GSD_KEY_NEEDLE)
    old_all = old_fence(old_root, ALL_STATE_REL, STATE_ALL_NEEDLE)
    statepath = live_statepath()
    repos = state_repos(case)
    other = {}
    problems = []
    for item in STATE_GRID:
        route, name, branch, extra = item
        repo = repos[name]
        gitfixture.git(repo, "checkout", "-q", branch)
        if route in ("default", "pr", "range"):
            # One fence serves all three routes, old and new alike.
            if (name, branch) not in other:
                other[(name, branch)] = (
                    _bound(tpng.run_bash(old_other, repo)),
                    _bound(tpng.run_bash(other_fence, repo)))
            old, new = other[(name, branch)]
        elif route == "gsd":
            pair = [("${PHASE_ID}", extra)]
            old = _bound(tpng.run_bash(tccv.substitute(old_gsd, pair), repo))
            new = _bound(tpng.run_bash(tccv.substitute(gsd_fence, pair),
                                       repo))
        else:
            old = _bound(tpng.run_bash(old_all, repo, {"VC_ROOT": old_root}),
                         legacy=False)
            new = _bound(tpng.run_bash(
                all_fence.replace(NARROW_LITERAL, '"%s"' % extra), repo),
                legacy=False)
        label = "%s repo=%s branch=%s %r" % (route, name, branch, extra)
        if state_case_kind(item) == "all whole tree":
            whole = statepath.resolve_current("all", repo=name, branch=branch,
                                              narrow="")[0]
            want = statepath.resolve_current(
                "all", repo=name, branch=branch,
                narrow=WHOLE_TREE_SCOPE_TOKEN)[0]
            named = statepath.resolve_current(
                "all", repo=name, branch=branch,
                narrow=NARROW_NAMED_WHOLE_TREE)[0]
            if old != (whole, None) or whole != named:
                problems.append("%s: 2.15.0 gave %r, not the `whole-tree` "
                                "token key %r" % (label, old, whole))
            if new != (want, None) or new == old:
                problems.append("%s: listed difference absent (new %r, want "
                                "%r)" % (label, new, want))
        elif state_case_kind(item) in LISTED_STATE:
            whole = statepath.resolve_current("all", repo=name, branch=branch,
                                              narrow="")[0]
            want = statepath.resolve_current("all", repo=name, branch=branch,
                                             narrow=extra)[0]
            if old != (whole, None):
                problems.append("%s: 2.15.0 gave %r, not the whole-tree key "
                                "%r" % (label, old, whole))
            if new != (want, None) or new == old:
                problems.append("%s: listed difference absent (new %r, want "
                                "%r)" % (label, new, want))
        elif old != new:
            problems.append("%s: unlisted difference: old %r != new %r"
                            % (label, old, new))
        elif old[0] == "refused":
            problems.append("%s: did not bind (%r)" % (label, old))
    return problems


class OnlyIntendedStateBinding(unittest.TestCase):
    """Both directions: the narrowed `--all` key is the one listed
    difference, and no other state key moved from 2.15.0."""

    def setUp(self):
        self.old_root = materialize_v215_scope(self)

    def test_only_intended_state_binding_differences_from_2_15_0(self):
        self.assertEqual(state_binding_differences(self, self.old_root), [])

    def test_only_intended_state_binding_list_is_exhaustive(self):
        self.assertEqual(len(STATE_GRID), len(set(STATE_GRID)))
        self.assertEqual(len(LONG_PHASE_ID), 60)
        kinds = [state_case_kind(c) for c in STATE_GRID]
        for kind in kinds:
            self.assertEqual((kind in MUST_NOT_DIFFER_STATE)
                             + (kind in LISTED_STATE), 1, kind)
        # No dead entry: every listed kind occurs in the grid.
        self.assertEqual(set(kinds),
                         set(MUST_NOT_DIFFER_STATE) | set(LISTED_STATE))
        self.assertEqual(len(LISTED_STATE), 2)
        # The live fences are the ones the grid runs.
        self.assertEqual(tccv.fence_holding(STATE_REL, OTHER_KEY_NEEDLE)
                         .count(SLUG_STEP), 1)
        self.assertEqual(state_all_text().count(NARROW_LITERAL), 1)

    def test_only_intended_state_binding_mutant_slug_changed_trips(self):
        live = tccv.fence_holding(STATE_REL, OTHER_KEY_NEEDLE)
        self.assertEqual(live.count(SLUG_STEP), 1)
        problems = state_binding_differences(
            self, self.old_root, other_fence=live.replace(SLUG_STEP, ""))
        slashed = [b for b in STATE_BRANCHES if "/" in b]
        self.assertEqual(len(problems), 3 * len(STATE_REPO_NAMES)
                         * len(slashed), problems)
        self.assertTrue(all("unlisted difference" in p for p in problems),
                        problems)

    def test_only_intended_state_binding_mutant_narrow_ignored_trips(self):
        live = state_all_text()
        problems = state_binding_differences(
            self, self.old_root,
            all_fence=live.replace(NARROW_LITERAL, '""'))
        narrowed = [n for n in STATE_NARROWS if n]
        self.assertEqual(len(problems), len(STATE_REPO_NAMES)
                         * len(STATE_BRANCHES) * len(narrowed), problems)
        self.assertTrue(all("listed difference absent" in p
                            for p in problems), problems)

    def test_only_intended_state_binding_mutant_whole_tree_token_removed_trips(self):
        live = state_all_text()
        self.assertEqual(live.count(WHOLE_TREE_TOKEN_LINE), 1)
        problems = state_binding_differences(
            self, self.old_root,
            all_fence=tpng.without_line(live, WHOLE_TREE_TOKEN_LINE))
        self.assertEqual(len(problems), len(STATE_REPO_NAMES)
                         * len(STATE_BRANCHES), problems)
        self.assertTrue(all("listed difference absent" in p and "''" in p
                            for p in problems), problems)


if __name__ == "__main__":
    unittest.main()

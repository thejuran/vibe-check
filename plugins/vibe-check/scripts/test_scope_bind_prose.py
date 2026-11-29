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
import test_cross_call_vars as tccv  # noqa: E402  (fence extraction)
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


def run_shell(shell, script, cwd):
    """`script` on stdin of `shell` with the same environment as
    test_pasted_name_guard.run_bash (zsh with -f, so no startup file runs)
    -> (rc, stdout, stderr)."""
    tmpdir = tempfile.mkdtemp(dir=os.path.dirname(os.path.dirname(cwd)))
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
           "VC_ROOT": tccv.PLUGIN_ROOT, "TMPDIR": tmpdir,
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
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
SILENT_FENCE_SITES = [
    (SCOPE_REL, "PHASE_DIR="),
    (SCOPE_REL, "FINALIZE_MODE="),
    ("phases/review/06-config.md", "ARGS_READ=1"),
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
HELPER_LINE_NEEDLE = 'if PHASE_DIR=$(python3 "$VC_ROOT/scripts/scope_bind.py"'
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
        rc, out, err = tpng.run_bash(
            tccv.substitute(bodies[0], [(OLD_ARG, "01")]), repo)
        # The silent failure the lock exists for: success, and nothing.
        self.assertEqual((rc, out, err), (0, "", ""))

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


if __name__ == "__main__":
    unittest.main()

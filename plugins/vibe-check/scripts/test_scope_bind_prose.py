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
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import gitfixture  # noqa: E402  (shared temp-repo helper)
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


if __name__ == "__main__":
    unittest.main()

"""Tests for scope_bind.py — a typed phase id binds to exactly one folder
(999.39).

CANDIDATE SIDE ONLY. The working-tree `scope_bind.py phase` runs as a
subprocess in a temp root holding plain directories under `.planning/`
(no git repo is needed: the lookup lists directories and opens no file).
Every expected message is built from the module's own constants, never
re-typed. The literal 2.15.0 side of the reproduction lives in
test_scope_bind_prose.py.

Layouts (directories under `<root>/.planning/`):
    flat           phases/01-setup, phases/02-auth
    nested         milestones/v1-phases/01-setup, milestones/v1-phases/02-db
    duplicate      phases/01-setup + milestones/v1-phases/01-setup
    two-archives   milestones/v1-phases/01-setup + milestones/v2-phases/01-setup
    prefix         phases/01-auth + milestones/v1-phases/01-setup
    subfolder      phases/01-setup/research
    odd-milestone  milestones/v2.0/03-x
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import gitfixture  # noqa: E402  (isolated git environment)
import scope_bind  # noqa: E402  (constants only; the lookup runs as a CLI)

SCOPE_BIND_PY = os.path.join(SCRIPTS_DIR, "scope_bind.py")
CALL_TIMEOUT = 60
MARKER = "PWNED"

LAYOUTS = {
    "flat": ("phases/01-setup", "phases/02-auth"),
    "nested": ("milestones/v1-phases/01-setup", "milestones/v1-phases/02-db"),
    "duplicate": ("phases/01-setup", "milestones/v1-phases/01-setup"),
    "two-archives": ("milestones/v1-phases/01-setup",
                     "milestones/v2-phases/01-setup"),
    "prefix": ("phases/01-auth", "milestones/v1-phases/01-setup"),
    "subfolder": ("phases/01-setup/research",),
    "odd-milestone": ("milestones/v2.0/03-x",),
}

FLAT_01 = ".planning/phases/01-setup"
ARCHIVE_V1_01 = ".planning/milestones/v1-phases/01-setup"
ARCHIVE_V2_01 = ".planning/milestones/v2-phases/01-setup"

# Ids that fail the character class, and the two that pass it but are
# refused by name in the same check.
BAD_IDS = ("a/b", "", "a b", "x$(touch %s)" % MARKER, ".", "..")
CONTAINER_IDS = (("flat", "phases"), ("nested", "milestones"),
                 ("nested", "v1-phases"), ("flat", "x-phases"))
# Characters that make a folder name unprintable in a refusal list.
UNPRINTABLE_CHARS = (("dollar", "$"), ("backtick", "`"), ("quote", '"'),
                     ("backslash", "\\"), ("newline", "\n"),
                     ("control", "\x01"), ("delete", "\x7f"))


def clean_env():
    """os.environ with the developer's git config off and no inherited
    `GIT_*` variable (a hook or a linked worktree may set GIT_DIR)."""
    env = gitfixture.helper_env()
    for key in list(env):
        if key.startswith("GIT_") and key not in ("GIT_CONFIG_GLOBAL",
                                                  "GIT_CONFIG_NOSYSTEM"):
            del env[key]
    return env


def _temp_dir(case, prefix):
    tmp = tempfile.mkdtemp(prefix=prefix)
    case.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
    return os.path.realpath(tmp)


def _decode(data):
    return data.decode("utf-8", "surrogateescape")


def layout(case, dirs):
    """A temp root with each of `dirs` created under `<root>/.planning/`
    (removed when `case` ends) -> root. An empty `dirs` leaves an empty
    `.planning/`."""
    root = _temp_dir(case, "scope-bind-")
    os.makedirs(os.path.join(root, ".planning"))
    for rel in dirs:
        os.makedirs(os.path.join(root, ".planning", rel))
    return root


def run_cli(root, argv, helper=SCOPE_BIND_PY):
    proc = subprocess.run([sys.executable, helper] + list(argv), cwd=root,
                          env=clean_env(), stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=CALL_TIMEOUT)
    return proc.returncode, _decode(proc.stdout), _decode(proc.stderr)


def run_phase(root, phase_id, helper=SCOPE_BIND_PY):
    """`scope_bind.py phase --planning .planning --id <id>` with cwd=root
    -> (rc, stdout, stderr)."""
    return run_cli(root, ["phase", "--planning", ".planning", "--id",
                          phase_id], helper)


def line(path, location):
    return "  %s (%s)\n" % (path, location)


def duplicate_halt(*lines):
    return (scope_bind.HALT_DUPLICATE_HEAD + "".join(lines)
            + scope_bind.HALT_DUPLICATE_TAIL)


def not_found(available):
    return scope_bind.HALT_NOT_FOUND_HEAD + available


def markers(root):
    found = []
    for dirpath, _dirnames, filenames in os.walk(root):
        found += [os.path.join(dirpath, n) for n in filenames if n == MARKER]
    return found


class PhaseUnique(unittest.TestCase):
    """SC 2: a unique phase resolves in both layouts, by exact name and by a
    unique `<id>-` prefix; the helper prints that one path and nothing
    else."""

    def test_phase_unique_flat(self):
        root = layout(self, LAYOUTS["flat"])
        self.assertEqual(run_phase(root, "01-setup"),
                         (0, FLAT_01 + "\n", ""))

    def test_phase_unique_nested(self):
        root = layout(self, LAYOUTS["nested"])
        self.assertEqual(run_phase(root, "01-setup"),
                         (0, ARCHIVE_V1_01 + "\n", ""))

    def test_phase_unique_prefix_flat(self):
        root = layout(self, LAYOUTS["flat"])
        self.assertEqual(run_phase(root, "02"),
                         (0, ".planning/phases/02-auth\n", ""))

    def test_phase_unique_prefix_nested(self):
        root = layout(self, LAYOUTS["nested"])
        self.assertEqual(run_phase(root, "02"),
                         (0, ".planning/milestones/v1-phases/02-db\n", ""))

    def test_phase_unique_exact_wins_over_prefix(self):
        root = layout(self, ("phases/01", "phases/01-setup"))
        self.assertEqual(run_phase(root, "01"),
                         (0, ".planning/phases/01\n", ""))

    def test_phase_unique_prefix_needs_the_dash(self):
        # `1` must not match `10-foo` / `11-bar`.
        root = layout(self, ("phases/10-foo", "phases/11-bar", "phases/1-x"))
        self.assertEqual(run_phase(root, "1"),
                         (0, ".planning/phases/1-x\n", ""))

    def test_phase_unique_absolute_planning_dir(self):
        root = layout(self, LAYOUTS["flat"])
        planning = os.path.join(root, ".planning")
        self.assertEqual(
            run_cli(root, ["phase", "--planning", planning, "--id", "01"]),
            (0, os.path.join(planning, "phases", "01-setup") + "\n", ""))


class PhaseRefusals(unittest.TestCase):
    """D-01 / D-02 / D-03 and not found: exit 1, stdout empty, the full
    message on stderr."""

    def test_phase_duplicate_exact_lists_both(self):
        root = layout(self, LAYOUTS["duplicate"])
        self.assertEqual(run_phase(root, "01-setup"), (1, "", duplicate_halt(
            line(ARCHIVE_V1_01, "archive v1-phases"),
            line(FLAT_01, "active"))))

    def test_phase_duplicate_two_archives_by_prefix(self):
        # Every prefix match has the same full name -> D-01, not D-02.
        root = layout(self, LAYOUTS["two-archives"])
        self.assertEqual(run_phase(root, "01"), (1, "", duplicate_halt(
            line(ARCHIVE_V1_01, "archive v1-phases"),
            line(ARCHIVE_V2_01, "archive v2-phases"))))

    def test_phase_prefix_ambiguous_lists_with_location(self):
        root = layout(self, LAYOUTS["prefix"])
        self.assertEqual(run_phase(root, "01"), (
            1, "",
            scope_bind.HALT_PREFIX_HEAD
            + line(ARCHIVE_V1_01, "archive v1-phases")
            + line(".planning/phases/01-auth", "active")
            + "Retry with the full folder name, for example 01-auth or "
              "01-setup.\n"))
        self.assertEqual(scope_bind.HALT_PREFIX_TAIL % ("01-auth", "01-setup"),
                         "Retry with the full folder name, for example "
                         "01-auth or 01-setup.\n")

    def test_phase_container_names_refused(self):
        for case, phase_id in CONTAINER_IDS:
            with self.subTest(layout=case, id=phase_id):
                root = layout(self, LAYOUTS[case])
                self.assertEqual(run_phase(root, phase_id),
                                 (1, "", scope_bind.HALT_CONTAINER))

    def test_phase_container_refused_before_listing(self):
        root = layout(self, LAYOUTS["nested"])
        planning = os.path.join(root, ".planning")
        for phase_id in ("phases", "milestones", "v1-phases"):
            with self.subTest(id=phase_id), mock.patch.object(
                    scope_bind.os, "scandir",
                    side_effect=AssertionError("listed a directory")):
                self.assertEqual(scope_bind.phase(planning, phase_id),
                                 (1, "", scope_bind.HALT_CONTAINER))

    def test_phase_not_found_lists_available(self):
        root = layout(self, LAYOUTS["flat"])
        self.assertEqual(run_phase(root, "03"), (
            1, "", not_found("Available: 01-setup, 02-auth\n")))

    def test_phase_not_found_container_prefix(self):
        # `v1` would reach `milestones/v1-phases` by prefix; a container is
        # never a candidate.
        root = layout(self, LAYOUTS["nested"])
        rc, out, err = run_phase(root, "v1")
        self.assertEqual((rc, out), (1, ""))
        self.assertTrue(err.startswith(scope_bind.HALT_NOT_FOUND_HEAD), err)
        self.assertEqual(err, not_found("Available: 01-setup, 02-db\n"))

    def test_phase_not_found_subfolder(self):
        root = layout(self, LAYOUTS["subfolder"])
        self.assertEqual(run_phase(root, "research"), (
            1, "", not_found("Available: 01-setup\n")))

    def test_phase_not_found_odd_milestone(self):
        root = layout(self, LAYOUTS["odd-milestone"])
        self.assertEqual(run_phase(root, "03"), (
            1, "", not_found("No phase folders were found.\n")))

    def test_phase_not_found_missing_roots(self):
        # Neither `.planning/phases` nor `.planning/milestones` exists.
        root = layout(self, ())
        self.assertEqual(run_phase(root, "01"), (
            1, "", not_found("No phase folders were found.\n")))

    def test_phase_not_found_available_is_capped(self):
        names = ["%02d-p" % n for n in range(scope_bind.MAX_LISTED + 3)]
        root = layout(self, ["phases/" + n for n in names])
        rc, out, err = run_phase(root, "zz")
        self.assertEqual((rc, out), (1, ""))
        self.assertEqual(err, not_found(
            "Available: " + ", ".join(names[:scope_bind.MAX_LISTED])
            + ", and 3 more\n"))

    def test_phase_bad_ids_refused(self):
        root = layout(self, LAYOUTS["flat"])
        for phase_id in BAD_IDS:
            with self.subTest(id=phase_id):
                self.assertEqual(run_phase(root, phase_id),
                                 (1, "", scope_bind.HALT_PHASE_ID))
        self.assertEqual(markers(root), [])

    def test_phase_bad_ids_refused_before_listing(self):
        root = layout(self, LAYOUTS["flat"])
        planning = os.path.join(root, ".planning")
        for phase_id in BAD_IDS:
            with self.subTest(id=phase_id), mock.patch.object(
                    scope_bind.os, "scandir",
                    side_effect=AssertionError("listed a directory")):
                self.assertEqual(scope_bind.phase(planning, phase_id),
                                 (1, "", scope_bind.HALT_PHASE_ID))

    def test_phase_symlink_is_not_a_candidate(self):
        root = layout(self, LAYOUTS["flat"])
        outside = _temp_dir(self, "scope-bind-outside-")
        os.symlink(outside, os.path.join(root, ".planning", "phases",
                                         "09-link"))
        for phase_id in ("09-link", "09"):
            with self.subTest(id=phase_id):
                self.assertEqual(run_phase(root, phase_id), (
                    1, "", not_found("Available: 01-setup, 02-auth\n")))

    def test_phase_symlinked_milestone_is_not_a_candidate(self):
        root = layout(self, ())
        outside = _temp_dir(self, "scope-bind-outside-")
        os.makedirs(os.path.join(outside, "05-x"))
        os.makedirs(os.path.join(root, ".planning", "milestones"))
        os.symlink(outside, os.path.join(root, ".planning", "milestones",
                                         "v9-phases"))
        self.assertEqual(run_phase(root, "05-x"), (
            1, "", not_found("No phase folders were found.\n")))


class PhaseUnprintable(unittest.TestCase):
    """T-68-03: a refusal list never echoes a name holding shell text or a
    control character; the one unique match is printed raw (the fence's
    printed-name guard refuses it)."""

    def test_phase_unprintable_masked_in_prefix_list(self):
        for label, char in UNPRINTABLE_CHARS:
            with self.subTest(char=label):
                bad = "01-a%sb" % char
                root = layout(self, ("phases/" + bad, "phases/01-zz"))
                rc, out, err = run_phase(root, "01")
                self.assertEqual((rc, out), (1, ""))
                # Sorted by path: "01-a..." comes before "01-zz".
                self.assertEqual(err, (
                    scope_bind.HALT_PREFIX_HEAD
                    + line(scope_bind.UNPRINTABLE, "active")
                    + line(".planning/phases/01-zz", "active")
                    + scope_bind.HALT_PREFIX_TAIL_BARE))
                self.assertNotIn(bad, err)

    def test_phase_unprintable_masked_in_duplicate_list(self):
        root = layout(self, ("phases/01-a$b", "milestones/v1-phases/01-a$b"))
        self.assertEqual(run_phase(root, "01-a$b"), (
            1, "", scope_bind.HALT_PHASE_ID))
        rc, out, err = run_phase(root, "01")
        self.assertEqual((rc, out), (1, ""))
        self.assertEqual(err, duplicate_halt(
            line(scope_bind.UNPRINTABLE, "archive"),
            line(scope_bind.UNPRINTABLE, "active")))
        self.assertNotIn("$", err)

    def test_phase_unprintable_milestone_location_masked(self):
        root = layout(self, ("milestones/v$1-phases/01-x", "phases/01-y"))
        rc, out, err = run_phase(root, "01")
        self.assertEqual((rc, out), (1, ""))
        self.assertEqual(err, (
            scope_bind.HALT_PREFIX_HEAD
            + line(scope_bind.UNPRINTABLE, "archive")
            + line(".planning/phases/01-y", "active")
            + scope_bind.HALT_PREFIX_TAIL % ("01-x", "01-y")))
        self.assertNotIn("$", err)

    def test_phase_unprintable_not_in_available(self):
        root = layout(self, ("phases/01-a$b", "phases/02-ok"))
        self.assertEqual(run_phase(root, "03"), (
            1, "", not_found("Available: 02-ok, and 1 more\n")))

    def test_phase_unprintable_unique_match_printed_raw(self):
        root = layout(self, ("phases/01-a$b",))
        self.assertEqual(run_phase(root, "01"),
                         (0, ".planning/phases/01-a$b\n", ""))


class Cli(unittest.TestCase):
    """Bad arguments and subcommands not implemented yet: exit 2, one fixed
    line on stderr, nothing on stdout."""

    def test_cli_usage_refusals(self):
        root = layout(self, LAYOUTS["flat"])
        cases = (
            [],
            ["bogus"],
            ["phase"],
            ["phase", "--planning", ".planning"],
            ["phase", "--id", "01"],
            ["phase", "--planning", "", "--id", "01"],
            ["phase", "--planning", ".planning", "--id"],
            ["phase", "--planning", ".planning", "--id", "01", "--x", "y"],
            ["phase", "--planning", ".planning", "--id", "01", "--id", "02"],
            ["phase", "--planning", ".planning", "--planning", ".planning",
             "--id", "01"],
            ["phase", "--text", "a..b"],
            ["--id", "01"],
        )
        for argv in cases:
            with self.subTest(argv=argv):
                self.assertEqual(run_cli(root, argv),
                                 (2, "", scope_bind.REASON_ARGS))

    def test_other_subcommands_not_implemented(self):
        root = layout(self, LAYOUTS["flat"])
        cases = (
            ["range"],
            ["range", "--text", "main..feat"],
            ["pr", "--text", "13", "--remote", ""],
            ["pr", "--bogus"],
            ["target-check", "--state", "s", "--kind", "pr", "--value", "13",
             "--repo", "r", "--finalize", "0", "--command", "review"],
            ["target-stamp", "--state", "s", "--kind", "pr", "--value", "13"],
        )
        for argv in cases:
            with self.subTest(argv=argv):
                self.assertEqual(run_cli(root, argv),
                                 (2, "", scope_bind.REASON_NOT_IMPLEMENTED))

    def test_cli_constants_are_the_contract(self):
        self.assertEqual((scope_bind.EXIT_OK, scope_bind.EXIT_HALT,
                          scope_bind.EXIT_USAGE), (0, 1, 2))
        self.assertEqual(scope_bind.KINDS,
                         ("default", "pr", "range", "gsd", "all"))
        self.assertEqual(scope_bind.CONTAINER_NAMES, ("phases", "milestones"))
        self.assertEqual(scope_bind.CONTAINER_SUFFIX, "-phases")


if __name__ == "__main__":
    unittest.main()

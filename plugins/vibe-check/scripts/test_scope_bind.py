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

import ast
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
            ["range"],
            ["range", "--text"],
            ["range", "--id", "01"],
            ["range", "--text", "a..b", "--text", "a..b"],
            ["range", "--text", "a..b", "--remote", ""],
            ["pr"],
            ["pr", "--bogus"],
            ["pr", "--text", "13"],
            ["pr", "--remote", ""],
        )
        for argv in cases:
            with self.subTest(argv=argv):
                self.assertEqual(run_cli(root, argv),
                                 (2, "", scope_bind.REASON_ARGS))

    def test_other_subcommands_not_implemented(self):
        root = layout(self, LAYOUTS["flat"])
        cases = (
            ["target-check"],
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


class BeforeState(unittest.TestCase):
    """BIND-01: every refusal happens before review state is accessed. The
    lookup lists directories and opens no file."""

    def test_before_state_refusal_with_unreadable_state(self):
        plain = layout(self, LAYOUTS["duplicate"])
        want = run_phase(plain, "01-setup")
        self.assertEqual(want[0], 1)
        root = layout(self, LAYOUTS["duplicate"])
        state_dir = os.path.join(root, ".turingmind", "state", "format-53")
        os.makedirs(state_dir)
        state = os.path.join(state_dir, "01-setup.json")
        with open(state, "wb") as fh:
            fh.write(b'{"passes": []}\n')
        os.chmod(state, 0)
        self.addCleanup(os.chmod, state, stat.S_IRUSR | stat.S_IWUSR)
        before = os.stat(state)
        self.assertEqual(run_phase(root, "01-setup"), want)
        after = os.stat(state)
        self.assertEqual((after.st_mode, after.st_size, after.st_mtime_ns),
                         (before.st_mode, before.st_size, before.st_mtime_ns))
        os.chmod(state, stat.S_IRUSR | stat.S_IWUSR)
        with open(state, "rb") as fh:
            self.assertEqual(fh.read(), b'{"passes": []}\n')

    def test_before_state_phase_path_opens_no_file(self):
        self.assertEqual(phase_path_problems(_helper_source()), [])

    def test_before_state_lock_trips(self):
        for snippet in (LOCK_TRIP_OPEN, LOCK_TRIP_OS_OPEN, LOCK_TRIP_READ,
                        LOCK_TRIP_TURINGMIND):
            with self.subTest(snippet=snippet):
                _trips(self, phase_path_problems, snippet)

    def test_before_state_lock_ignores_unreachable_open(self):
        source = _helper_source()
        self.assertEqual(phase_path_problems(source + LOCK_UNREACHED_OPEN),
                         phase_path_problems(source))

    def test_before_state_lock_vacuous_without_phase(self):
        self.assertEqual(phase_path_problems("def other():\n    pass\n"),
                         ["phase not found (lock is vacuous)"])


class HelperLocks(unittest.TestCase):
    """AST locks on the helper source, and proof that each can trip."""

    def test_import_set_is_exact(self):
        self.assertEqual(import_problems(_helper_source()), [])

    def test_import_set_lock_trips(self):
        for snippet in (LOCK_TRIP_IMPORT, LOCK_TRIP_DUNDER_IMPORT,
                        LOCK_TRIP_EVAL):
            with self.subTest(snippet=snippet):
                _trips(self, import_problems, snippet)


class Mutants(unittest.TestCase):
    """Each lookup rule and guard is proven by a helper mutant that changes
    one anchor (present exactly once) and breaks a named scenario."""

    def test_mutant_scenarios_hold_on_the_real_helper(self):
        for scenario in SCENARIOS:
            with self.subTest(scenario=scenario.__name__):
                self.assertEqual(scenario(self), [])

    def _breaks(self, scenario, old, new):
        helper = mutated_helper(self, old, new)
        self.assertNotEqual(scenario(self, helper=helper), [],
                            "mutant %r -> %r did not break %s"
                            % (old, new, scenario.__name__))

    def test_mutant_duplicate_count_dropped(self):
        self._breaks(scenario_duplicate_refused, *MUTANT_DUPLICATE)

    def test_mutant_container_rule_dropped(self):
        self._breaks(scenario_container_refused, *MUTANT_CONTAINER)

    def test_mutant_prefix_ambiguity_dropped(self):
        self._breaks(scenario_prefix_refused, *MUTANT_PREFIX)

    def test_mutant_symlink_followed_trips(self):
        self._breaks(scenario_symlink_not_candidate, *MUTANT_SYMLINK)

    def test_mutant_unprintable_mask_dropped_trips(self):
        self._breaks(scenario_unprintable_masked, *MUTANT_MASK)

    def test_mutant_structural_rule_dropped_trips(self):
        self._breaks(scenario_structural_rule, *MUTANT_STRUCTURAL)

    def test_mutant_id_rule_dropped_trips(self):
        self._breaks(scenario_bad_id_refused, *MUTANT_ID_RULE)


# --- AST locks: each takes helper SOURCE TEXT -> list of problems ----------

HELPER_IMPORTS = {"datetime", "json", "os", "re", "sys", "tempfile",
                  "carry_state", "review_archive"}
_OPEN_ATTRS = {("os", "open"), ("io", "open"), ("os", "read")}
_READ_METHODS = {"read", "read_text", "read_bytes"}

LOCK_TRIP_OPEN = "\n\ndef _dirs(path):\n    return open(path)\n"
LOCK_TRIP_OS_OPEN = ("\n\ndef _candidates(planning):\n"
                     "    return os.open(planning, 0)\n")
LOCK_TRIP_READ = ("\n\ndef _list_line(path, name, location):\n"
                  "    return path.read_text()\n")
LOCK_TRIP_TURINGMIND = '\n_STATE = ".turingmind/state"\n'
LOCK_UNREACHED_OPEN = "\n\ndef _unrelated(path):\n    return open(path)\n"
LOCK_TRIP_IMPORT = "\nimport subprocess\n"
LOCK_TRIP_DUNDER_IMPORT = "\n_X = __import__('subprocess')\n"
LOCK_TRIP_EVAL = "\n_Y = eval('1')\n"


def _helper_source():
    with open(SCOPE_BIND_PY, encoding="utf-8") as fh:
        return fh.read()


def _open_call(node):
    """A description when the Call `node` opens or reads a file, else
    None."""
    func = node.func
    if isinstance(func, ast.Name) and func.id == "open":
        return "open"
    if isinstance(func, ast.Attribute):
        if (isinstance(func.value, ast.Name)
                and (func.value.id, func.attr) in _OPEN_ATTRS):
            return "%s.%s" % (func.value.id, func.attr)
        if func.attr in _READ_METHODS:
            return "." + func.attr
    return None


def phase_path_problems(source):
    """Opens and reads in every function reachable from `phase` by name,
    and any `.turingmind` string anywhere in the module."""
    tree = ast.parse(source)
    defs = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defs.setdefault(node.name, []).append(node)
    problems = []
    if "phase" not in defs:
        return ["phase not found (lock is vacuous)"]
    seen, todo = set(), ["phase"]
    while todo:
        name = todo.pop()
        if name in seen or name not in defs:
            continue
        seen.add(name)
        for fn in defs[name]:
            for node in ast.walk(fn):
                if not isinstance(node, ast.Call):
                    continue
                what = _open_call(node)
                if what is not None:
                    problems.append("line %d: %s in %s"
                                    % (node.lineno, what, name))
                if isinstance(node.func, ast.Name):
                    todo.append(node.func.id)
                for arg in node.args:
                    # Functions passed by name (e.g. to sorted or map).
                    if isinstance(arg, ast.Name):
                        todo.append(arg.id)
    for node in ast.walk(tree):
        if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                and ".turingmind" in node.value):
            problems.append("line %d: .turingmind literal" % node.lineno)
    return problems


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


def _trips(case, lock, snippet):
    source = _helper_source()
    new = set(lock(source + snippet)) - set(lock(source))
    case.assertTrue(new, "%s did not trip on %r" % (lock.__name__, snippet))


# --- mutants: (anchor present exactly once in scope_bind.py, replacement) ---

MUTANT_DUPLICATE = ("    if len(exact) == 1:\n", "    if len(exact) >= 1:\n")
MUTANT_CONTAINER = (
    "    return name in CONTAINER_NAMES or name.endswith(CONTAINER_SUFFIX)\n",
    "    return False\n")
MUTANT_PREFIX = ("    if len(prefixed) == 1:\n", "    if len(prefixed) >= 1:\n")
MUTANT_SYMLINK = ("follow_symlinks=False", "follow_symlinks=True")
MUTANT_MASK = ("    if _unprintable(path):\n", "    if False:\n")
MUTANT_STRUCTURAL = ("    return m.endswith(CONTAINER_SUFFIX)\n",
                     "    return True\n")
MUTANT_ID_RULE = (
    '    bad_id = (re.fullmatch(r"[A-Za-z0-9._-]+", phase_id) is None\n'
    '              or phase_id in (".", ".."))\n',
    "    bad_id = False\n")


def mutated_helper(case, old, new):
    """scope_bind.py with `old` (present exactly once) replaced by `new`,
    written with carry_state.py and review_archive.py into
    `<temp dir>/scripts/` -> its path."""
    source = _helper_source()
    case.assertEqual(source.count(old), 1,
                     "mutant anchor not found exactly once: %r" % old)
    scripts = os.path.join(_temp_dir(case, "scope-bind-mutant-"), "scripts")
    os.makedirs(scripts)
    for sibling in ("carry_state.py", "review_archive.py"):
        shutil.copyfile(os.path.join(SCRIPTS_DIR, sibling),
                        os.path.join(scripts, sibling))
    path = os.path.join(scripts, "scope_bind.py")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(source.replace(old, new, 1))
    return path


# --- named scenarios: each returns [] when it holds -------------------------

def _expect(problems, label, got, want):
    if got != want:
        problems.append("%s: %r != %r" % (label, got, want))


def scenario_duplicate_refused(case, helper=SCOPE_BIND_PY):
    """D-01: two folders named 01-setup are refused, both listed."""
    problems = []
    root = layout(case, LAYOUTS["duplicate"])
    _expect(problems, "duplicate 01-setup", run_phase(root, "01-setup",
                                                      helper),
            (1, "", duplicate_halt(line(ARCHIVE_V1_01, "archive v1-phases"),
                                   line(FLAT_01, "active"))))
    return problems


def scenario_container_refused(case, helper=SCOPE_BIND_PY):
    """D-03: container names are refused as ids."""
    problems = []
    for case_name, phase_id in CONTAINER_IDS:
        root = layout(case, LAYOUTS[case_name])
        _expect(problems, "container %s" % phase_id,
                run_phase(root, phase_id, helper),
                (1, "", scope_bind.HALT_CONTAINER))
    return problems


def scenario_prefix_refused(case, helper=SCOPE_BIND_PY):
    """D-02: a short id matching differently named folders is refused."""
    problems = []
    root = layout(case, LAYOUTS["prefix"])
    _expect(problems, "prefix 01", run_phase(root, "01", helper), (
        1, "", scope_bind.HALT_PREFIX_HEAD
        + line(ARCHIVE_V1_01, "archive v1-phases")
        + line(".planning/phases/01-auth", "active")
        + scope_bind.HALT_PREFIX_TAIL % ("01-auth", "01-setup")))
    return problems


def scenario_symlink_not_candidate(case, helper=SCOPE_BIND_PY):
    """T-68-05: a symlink to a directory outside `.planning/` is never a
    candidate."""
    problems = []
    root = layout(case, LAYOUTS["flat"])
    outside = _temp_dir(case, "scope-bind-outside-")
    os.symlink(outside, os.path.join(root, ".planning", "phases", "09-link"))
    _expect(problems, "symlink 09-link", run_phase(root, "09-link", helper),
            (1, "", not_found("Available: 01-setup, 02-auth\n")))
    return problems


def scenario_unprintable_masked(case, helper=SCOPE_BIND_PY):
    """T-68-03: a folder name holding `$` is listed as <unprintable name>."""
    problems = []
    root = layout(case, ("phases/01-a$b", "phases/01-zz"))
    rc, out, err = run_phase(root, "01", helper)
    _expect(problems, "rc/stdout", (rc, out), (1, ""))
    if line(scope_bind.UNPRINTABLE, "active") not in err:
        problems.append("no masked line in %r" % err)
    if "$" in err:
        problems.append("raw $ on stderr: %r" % err)
    return problems


def scenario_structural_rule(case, helper=SCOPE_BIND_PY):
    """A folder under a milestone folder not ending -phases is never a
    candidate."""
    problems = []
    root = layout(case, LAYOUTS["odd-milestone"])
    _expect(problems, "odd-milestone 03", run_phase(root, "03", helper),
            (1, "", not_found("No phase folders were found.\n")))
    return problems


def scenario_bad_id_refused(case, helper=SCOPE_BIND_PY):
    """The id rule refuses a slash and the name `..`."""
    problems = []
    root = layout(case, LAYOUTS["flat"])
    for phase_id in ("a/b", ".."):
        _expect(problems, "id %r" % phase_id,
                run_phase(root, phase_id, helper),
                (1, "", scope_bind.HALT_PHASE_ID))
    return problems


SCENARIOS = (scenario_duplicate_refused, scenario_container_refused,
             scenario_prefix_refused, scenario_symlink_not_candidate,
             scenario_unprintable_masked, scenario_structural_rule,
             scenario_bad_id_refused)


# === range and pr: typed-text allowlists (999.48) and the PR identity =====
#
# Every PR call passes `--remote` as a literal string from the tables below;
# no test here runs git, reads a real remote or reaches the network.

PAYLOAD_DOLLAR = "$(touch %s)" % MARKER
PAYLOAD_BACKTICK = "`touch %s`" % MARKER

RANGE_ACCEPT = (
    "main..feat",
    "origin/main...HEAD",
    "main~3..main",
    "HEAD^..HEAD",
    "a1b2c3d..e4f5a6b",
    "v1.2.3..v1.3.0",
    "feat/x_y-z..release/1.2",
    "HEAD~2^..HEAD",
    "a.b..c.d",
    "a...b.c",           # three dots; right endpoint "b.c"
)

RANGE_REFUSE = (
    "",
    "main",
    "main..",            # one-sided
    "..feat",            # one-sided
    "...",
    "main....feat",      # right endpoint ".feat"
    "a..b..c",           # a second separator
    "a...b..c",
    "-x..main",          # leading dash, left
    "main..-x",          # leading dash, right
    "--output=x..main",
    "HEAD@{1}..HEAD",    # reflog form
    "main..@{upstream}",
    "main..@",
    "HEAD:path..HEAD",
    "main.. feat",
    " main..feat",
    "main..feat ",
    "main..feat;id",
    "main.." + PAYLOAD_DOLLAR,
    "main.." + PAYLOAD_BACKTICK,
    'main.."; touch %s; "' % MARKER,
    "main..fe\\at",
    "main..feat\ntouch %s" % MARKER,
    "main..feat\r",
    "main..feat\n\n",    # only ONE trailing newline is stripped
    "main..féat",
    "main..fe\x01at",
    "main..fe\x7fat",
)
RANGE_PAYLOADS = ("main.." + PAYLOAD_DOLLAR, "main.." + PAYLOAD_BACKTICK,
                  'main.."; touch %s; "' % MARKER)
RANGE_EXAMPLES = ("main..feat", "origin/main...HEAD", "main~3..main",
                  "HEAD^..HEAD")

R_DEFAULT = "https://github.com/Owner/repo.git"
GH_13 = "https://github.com/owner/repo/pull/13"
GHE_7 = "http://ghe.example.com:8443/o-1/r.2_x/pull/7"

# (typed text, remote text, PR_REF, PR_TARGET)
PR_ACCEPT_NUMBER = (
    ("13", R_DEFAULT, "13", "13"),
    ("1", R_DEFAULT, "1", "1"),
    ("13", "", "13", "13"),
    ("13\n", R_DEFAULT, "13", "13"),
)
PR_ACCEPT_CASE = (
    (GH_13, R_DEFAULT, GH_13, "13"),
    ("https://GitHub.com/OWNER/repo/pull/13", R_DEFAULT,
     "https://GitHub.com/OWNER/repo/pull/13", "13"),
    ("https://github.com/owner/Repo/pull/13", R_DEFAULT,
     "https://github.com/owner/Repo/pull/13", "13"),
    ("https://github.com/owner/REPO/pull/13/files", R_DEFAULT,
     "https://github.com/owner/REPO/pull/13", "13"),
    (GH_13, "git@github.com:owner/Repo.git", GH_13, "13"),
    (GH_13, "https://github.com/Owner/REPO", GH_13, "13"),
)
PR_ACCEPT_TABS = tuple(
    (GH_13 + tail, R_DEFAULT, GH_13, "13") for tail in (
        "/", "/files", "/commits", "/commits/a1b2c3d", "?diff=split",
        "/files#diff-0a1b", "/files?w=1#r1"))
# One same-repository row per remote form; host, owner and repo name are
# spelled in a different case on the address side and on the remote side.
PR_ACCEPT_REMOTE_FORMS = (
    ("https", "https://GitHub.com/owner/repo/pull/13",
     "https://github.com/OWNER/repo"),
    ("https .git", "https://github.com/Owner/repo/pull/13",
     "https://GITHUB.com/owner/Repo.git"),
    ("scp", "https://github.com/owner/REPO/pull/13",
     "git@github.com:owner/repo.git"),
    ("ssh", GH_13, "ssh://git@GitHub.com/owner/repo"),
    ("ssh port", GH_13, "ssh://git@github.com:22/OWNER/repo.git"),
    ("git", GH_13, "git://github.com/owner/REPO"),
    ("https userinfo", GH_13, "https://user:tok@github.com/owner/repo"),
)
PR_ACCEPT_OTHER = (
    ("https://github.com/other/repo/pull/13", R_DEFAULT,
     "https://github.com/other/repo/pull/13", "github.com/other/repo#13"),
    ("https://GitHub.com/Other/repo/pull/13", R_DEFAULT,
     "https://GitHub.com/Other/repo/pull/13", "github.com/other/repo#13"),
    ("https://github.com/Other/Repo/pull/13", R_DEFAULT,
     "https://github.com/Other/Repo/pull/13", "github.com/other/repo#13"),
    ("https://github.com/owner/repo2/pull/13", R_DEFAULT,
     "https://github.com/owner/repo2/pull/13", "github.com/owner/repo2#13"),
)
UNPARSEABLE_REMOTES = (
    "",
    "/srv/git/repo.git",
    "https://gitlab.com/group/sub/repo.git",
    "git@github.com:owner/repo.git; touch %s" % MARKER,
    "https://github.com/owner/" + PAYLOAD_DOLLAR,
)
PR_ACCEPT_UNPARSEABLE = tuple((GH_13, r, GH_13, "github.com/owner/repo#13")
                              for r in UNPARSEABLE_REMOTES)
PR_ACCEPT_PORT = (
    (GHE_7, "http://ghe.example.com:8443/o-1/r.2_x.git", GHE_7, "7"),
    (GHE_7, "https://ghe.example.com/o-1/r.2_x.git", GHE_7,
     "ghe.example.com:8443/o-1/r.2_x#7"),
    (GHE_7, "git@ghe.example.com:o-1/r.2_x.git", GHE_7,
     "ghe.example.com:8443/o-1/r.2_x#7"),
)
PR_ACCEPT = (PR_ACCEPT_NUMBER + PR_ACCEPT_CASE + PR_ACCEPT_TABS
             + tuple((a, r, a, "13") for _label, a, r in PR_ACCEPT_REMOTE_FORMS)
             + PR_ACCEPT_OTHER + PR_ACCEPT_UNPARSEABLE + PR_ACCEPT_PORT)

PR_TAIL_PAYLOADS = (
    "https://github.com/o/r/pull/1/files" + PAYLOAD_DOLLAR,
    "https://github.com/o/r/pull/1?x=" + PAYLOAD_DOLLAR,
    "https://github.com/o/r/pull/1#" + PAYLOAD_BACKTICK,
    "https://github.com/o/" + PAYLOAD_DOLLAR + "/pull/1",
)
PR_REFUSE = (
    "", "0", "013", "-13", "13a", "13 ", "#13", "owner/repo#13", "/pull/13",
    "github.com/owner/repo/pull/13",
    "https://github.com/owner/repo/pull/",
    "https://github.com/owner/pull/13",
    "ftp://github.com/o/r/pull/1",
    "https://user@github.com/o/r/pull/1",
    "https://github.com/o/r/pull/1/../2",
    "https://github.com/o/r/pull/1/./files",
    "https://github.com/o/r/pull/1//files",
    "https://github.com/o/r/pull/1; touch %s" % MARKER,
    "https://github.com/o/r/pull/1?x=a b",
    "https://github.com/o/r/pull/1?x='y'",
    "https://github.com/o/r/pull/1\ntouch",
    "13\n\n",
    "13\r",
    'https://github.com/o/r/pull/1"',
    "https://github.com/o/r/pull/1`",
    "https://github.com/o/r/pull/1\\",
    "https://github.com/o/r/pull/1\x01",
) + PR_TAIL_PAYLOADS
PR_REFUSE_REMOTES = (R_DEFAULT, "", "git@github.com:o/r.git")

# Every value an accepted row prints must be safe inside double quotes.
QUOTE_SAFE_CHARS = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    "._/~^:#-")


def _const(name):
    """A scope_bind constant, or None when it does not exist yet."""
    return getattr(scope_bind, name, None)


def run_range(case, text, helper=SCOPE_BIND_PY, cwd=None):
    """`scope_bind.py range --text <text>` in a fresh temp cwd."""
    cwd = cwd or _temp_dir(case, "scope-bind-range-")
    return run_cli(cwd, ["range", "--text", text], helper)


def run_pr(case, text, remote, helper=SCOPE_BIND_PY, cwd=None):
    """`scope_bind.py pr --text <text> --remote <remote>` in a fresh temp
    cwd."""
    cwd = cwd or _temp_dir(case, "scope-bind-pr-")
    return run_cli(cwd, ["pr", "--text", text, "--remote", remote], helper)


def pr_out(ref, target):
    return "PR_REF=%s\nPR_TARGET=%s\n" % (ref, target)


def printed_values(out):
    return [ln.split("=", 1)[1] for ln in out.splitlines() if "=" in ln]


class RangeAllowlist(unittest.TestCase):
    """D-10 / D-11 / D-12: `range --text` accepts two endpoints from the
    allowlist joined by `..` or `...`, prints the text back unchanged, and
    refuses everything else with one fixed message."""

    def test_range_allowlist_accepts(self):
        for text in RANGE_ACCEPT:
            with self.subTest(text=text):
                self.assertEqual(run_range(self, text),
                                 (0, "RANGE=%s\n" % text, ""))

    def test_range_allowlist_strips_one_trailing_newline(self):
        self.assertEqual(run_range(self, "main..feat\n"),
                         (0, "RANGE=main..feat\n", ""))

    def test_range_allowlist_refuses(self):
        halt = _const("HALT_RANGE")
        self.assertIsNotNone(halt, "HALT_RANGE is missing")
        for text in RANGE_REFUSE:
            with self.subTest(text=text):
                self.assertEqual(run_range(self, text), (1, "", halt))

    def test_range_allowlist_refuses_nul_in_process(self):
        # An argv value cannot carry a NUL byte.
        fn = _const("range_text")
        self.assertIsNotNone(fn, "range_text is missing")
        self.assertEqual(fn("a..b\x00"), (1, "", _const("HALT_RANGE")))
        self.assertEqual(fn(None), (1, "", _const("HALT_RANGE")))

    def test_range_allowlist_refusal_text_teaches_the_forms(self):
        halt = _const("HALT_RANGE")
        self.assertIsNotNone(halt, "HALT_RANGE is missing")
        for example in RANGE_EXAMPLES:
            self.assertIn(example, halt)
        self.assertIn("commit ID", halt)
        # Rows that are fragments of the taught examples (`main..`, `...`)
        # occur in any text that teaches them; every other refused row
        # must be absent.
        for text in RANGE_REFUSE:
            if not any(text.strip(" ") in ex for ex in RANGE_EXAMPLES):
                with self.subTest(text=text):
                    self.assertNotIn(text, halt)

    def test_range_allowlist_identity_two_vs_three_dots(self):
        two, three = run_range(self, "main..feat"), run_range(self,
                                                              "main...feat")
        self.assertEqual(two, (0, "RANGE=main..feat\n", ""))
        self.assertEqual(three, (0, "RANGE=main...feat\n", ""))
        self.assertNotEqual(two[1], three[1])
        self.assertEqual(run_range(self, "main..feat"), two)

    def test_range_allowlist_payloads_run_nothing(self):
        for text in RANGE_PAYLOADS:
            with self.subTest(text=text):
                cwd = _temp_dir(self, "scope-bind-payload-")
                self.assertEqual(run_range(self, text, cwd=cwd),
                                 (1, "", _const("HALT_RANGE")))
                self.assertEqual(markers(cwd), [])

    def test_range_allowlist_accepted_text_works_in_existing_consumers(self):
        # The printed value goes to scope_trust's range splitter; resolving
        # each end against git is replaced by the identity, so this checks
        # the split only.
        import scope_trust
        for text in RANGE_ACCEPT:
            with self.subTest(text=text):
                rc, out, _err = run_range(self, text)
                self.assertEqual(rc, 0)
                value = out[len("RANGE="):-1]
                with mock.patch.object(scope_trust, "_range_end",
                                       side_effect=lambda _r, end: end):
                    ends = scope_trust._range_ends("/nonexistent", value)
                self.assertIsNotNone(ends)
                self.assertTrue(all(ends), ends)
                self.assertFalse(any(e.startswith("-") for e in ends))


class PrRef(unittest.TestCase):
    """`pr --text --remote`: a PR number or a pull-request web address;
    PR_REF is what `gh` takes, PR_TARGET who owns saved progress (D-04)."""

    def _accepts(self, rows):
        for text, remote, ref, target in rows:
            with self.subTest(text=text, remote=remote):
                self.assertEqual(run_pr(self, text, remote),
                                 (0, pr_out(ref, target), ""))

    def test_pr_ref_accepts(self):
        self._accepts(PR_ACCEPT_NUMBER + PR_ACCEPT_CASE)

    def test_pr_ref_refuses(self):
        halt = _const("HALT_PR")
        self.assertIsNotNone(halt, "HALT_PR is missing")
        for text in PR_REFUSE:
            for remote in PR_REFUSE_REMOTES:
                with self.subTest(text=text, remote=remote):
                    self.assertEqual(run_pr(self, text, remote),
                                     (1, "", halt))

    def test_pr_ref_refusal_text_is_fixed(self):
        halt = _const("HALT_PR")
        self.assertIsNotNone(halt, "HALT_PR is missing")
        self.assertIn("13", halt)
        self.assertIn("https://github.com/owner/repo/pull/13", halt)
        for text in PR_TAIL_PAYLOADS:
            self.assertNotIn(text, halt)

    def test_pr_ref_trailing_slash_normalized(self):
        self.assertEqual(run_pr(self, GH_13 + "/", R_DEFAULT),
                         (0, pr_out(GH_13, "13"), ""))
        self.assertEqual(run_pr(self, "https://github.com/other/repo/pull/13/",
                                R_DEFAULT),
                         (0, pr_out("https://github.com/other/repo/pull/13",
                                    "github.com/other/repo#13"), ""))

    def test_pr_ref_tab_addresses_are_trimmed(self):
        self._accepts(PR_ACCEPT_TABS)

    def test_pr_ref_number_and_same_repo_address_have_one_identity(self):
        for label, address, remote in PR_ACCEPT_REMOTE_FORMS:
            with self.subTest(form=label):
                rc, out, err = run_pr(self, address, remote)
                self.assertEqual((rc, err), (0, ""))
                self.assertEqual(printed_values(out)[1:],
                                 printed_values(run_pr(self, "13",
                                                       remote)[1])[1:])
                self.assertEqual(out, pr_out(address, "13"))

    def test_pr_ref_other_repo_address_is_distinct(self):
        self._accepts(PR_ACCEPT_OTHER)

    def test_pr_ref_repo_name_case_is_ignored(self):
        for address, remote in (
                ("https://github.com/owner/Repo/pull/13",
                 "https://github.com/owner/repo.git"),
                (GH_13, "https://github.com/owner/REPO.git"),
                (GH_13, "git@github.com:owner/rEpO")):
            with self.subTest(address=address, remote=remote):
                self.assertEqual(run_pr(self, address, remote),
                                 (0, pr_out(address, "13"), ""))

    def test_pr_ref_port_doubt_falls_on_the_distinct_side(self):
        self._accepts(PR_ACCEPT_PORT)
        self.assertEqual(
            run_pr(self, GH_13, "https://github.com:8443/owner/repo.git"),
            (0, pr_out(GH_13, "github.com/owner/repo#13"), ""))

    def test_pr_ref_unparseable_remote_is_distinct(self):
        self._accepts(PR_ACCEPT_UNPARSEABLE)
        for remote in ("https://github.com/owner/repo/extra.git",
                       "owner/repo", "github.com/owner/repo"):
            with self.subTest(remote=remote):
                self.assertEqual(run_pr(self, GH_13, remote),
                                 (0, pr_out(GH_13, "github.com/owner/repo#13"),
                                  ""))

    def test_pr_ref_payload_in_path_query_or_fragment_is_refused(self):
        halt = _const("HALT_PR")
        self.assertIsNotNone(halt, "HALT_PR is missing")
        for text in PR_TAIL_PAYLOADS:
            with self.subTest(text=text):
                cwd = _temp_dir(self, "scope-bind-payload-")
                self.assertEqual(run_pr(self, text, R_DEFAULT, cwd=cwd),
                                 (1, "", halt))
                self.assertEqual(markers(cwd), [])

    def test_pr_ref_remote_is_never_echoed_and_runs_nothing(self):
        token = "s3cretTOKENvalue"
        for remote, target in (
                ("git@github.com:owner/repo.git; touch %s" % MARKER,
                 "github.com/owner/repo#13"),
                ("https://github.com/owner/" + PAYLOAD_DOLLAR,
                 "github.com/owner/repo#13"),
                ("https://user:%s@github.com/owner/repo" % token, "13")):
            for text, want in ((GH_13, pr_out(GH_13, target)),
                               ("13", pr_out("13", "13"))):
                with self.subTest(remote=remote, text=text):
                    cwd = _temp_dir(self, "scope-bind-remote-")
                    rc, out, err = run_pr(self, text, remote, cwd=cwd)
                    self.assertEqual((rc, out, err), (0, want, ""))
                    self.assertNotIn(remote, out + err)
                    self.assertNotIn(token, out + err)
                    self.assertEqual(markers(cwd), [])
        # A refusal never echoes the remote either.
        remote = "https://user:%s@github.com/owner/repo" % token
        rc, out, err = run_pr(self, "13a", remote)
        self.assertEqual((rc, out), (1, ""))
        self.assertNotIn(token, err)

    def test_pr_ref_remote_option_is_required(self):
        root = _temp_dir(self, "scope-bind-args-")
        for argv in (["pr", "--text", "13"],
                     ["pr", "--text", GH_13],
                     ["pr", "--remote", R_DEFAULT],
                     ["pr", "--text", "13", "--remote", "", "--remote", ""],
                     ["pr", "--text", "13", "--remote", "", "--x", "y"]):
            with self.subTest(argv=argv):
                self.assertEqual(run_cli(root, argv),
                                 (2, "", scope_bind.REASON_ARGS))

    def test_pr_ref_in_process_refuses_bad_types(self):
        fn = _const("pr_ref")
        self.assertIsNotNone(fn, "pr_ref is missing")
        halt = _const("HALT_PR")
        self.assertEqual(fn(None, ""), (1, "", halt))
        self.assertEqual(fn("13\x00", ""), (1, "", halt))
        self.assertEqual(fn(GH_13, None),
                         (0, pr_out(GH_13, "github.com/owner/repo#13"), ""))


class QuoteSafety(unittest.TestCase):
    """D-12: every accepted value is safe inside double quotes."""

    def test_accepted_values_are_double_quote_safe(self):
        printed = []
        for text in RANGE_ACCEPT:
            rc, out, _err = run_range(self, text)
            self.assertEqual(rc, 0, text)
            printed += printed_values(out)
        for text, remote, _ref, _target in PR_ACCEPT:
            rc, out, _err = run_pr(self, text, remote)
            self.assertEqual(rc, 0, text)
            printed += printed_values(out)
        self.assertTrue(printed)
        for value in printed:
            with self.subTest(value=value):
                self.assertTrue(value)
                self.assertTrue(set(value) <= QUOTE_SAFE_CHARS, value)


# --- range / pr: named scenarios, mutants and the no-filesystem lock -------

def _expect_range_refused(case, problems, helper, rows):
    for text in rows:
        _expect(problems, "range %r" % text, run_range(case, text, helper),
                (1, "", scope_bind.HALT_RANGE))


def _expect_pr(case, problems, helper, rows):
    for text, remote, want in rows:
        _expect(problems, "pr %r / %r" % (text, remote),
                run_pr(case, text, remote, helper), want)


def scenario_reflog_refused(case, helper=SCOPE_BIND_PY):
    """D-10: `@` is outside the endpoint allowlist."""
    problems = []
    _expect_range_refused(case, problems, helper,
                          ("HEAD@{1}..HEAD", "main..@{upstream}", "main..@"))
    return problems


def scenario_leading_dash_refused(case, helper=SCOPE_BIND_PY):
    """T-68-11: neither endpoint may start with `-`."""
    problems = []
    _expect_range_refused(case, problems, helper, ("-x..main", "main..-x"))
    return problems


def scenario_one_sided_refused(case, helper=SCOPE_BIND_PY):
    """D-10: both endpoints are non-empty."""
    problems = []
    _expect_range_refused(case, problems, helper, ("main..", "..feat"))
    return problems


def scenario_pr_suffix_refused(case, helper=SCOPE_BIND_PY):
    """T-68-12: text after a valid address prefix is refused."""
    problems = []
    halt = (1, "", scope_bind.HALT_PR)
    _expect_pr(case, problems, helper, (
        ("https://github.com/o/r/pull/1; touch %s" % MARKER, R_DEFAULT, halt),
        ("https://github.com/o/r/pull/1/files" + PAYLOAD_DOLLAR, R_DEFAULT,
         halt)))
    return problems


def scenario_pr_tail_payload_refused(case, helper=SCOPE_BIND_PY):
    """T-68-12: the trimmed-off query and fragment are validated."""
    problems = []
    halt = (1, "", scope_bind.HALT_PR)
    _expect_pr(case, problems, helper, (
        ("https://github.com/o/r/pull/1?x=" + PAYLOAD_DOLLAR, R_DEFAULT, halt),
        ("https://github.com/o/r/pull/1#" + PAYLOAD_BACKTICK, R_DEFAULT,
         halt)))
    return problems


def scenario_pr_host_case_ignored(case, helper=SCOPE_BIND_PY):
    problems = []
    address = "https://GitHub.com/owner/repo/pull/13"
    _expect_pr(case, problems, helper, (
        (address, "https://github.com/owner/repo.git",
         (0, pr_out(address, "13"), "")),))
    return problems


def scenario_pr_owner_case_ignored(case, helper=SCOPE_BIND_PY):
    problems = []
    address = "https://github.com/OWNER/repo/pull/13"
    _expect_pr(case, problems, helper, (
        (address, "https://github.com/Owner/repo.git",
         (0, pr_out(address, "13"), "")),))
    return problems


def scenario_pr_repo_case_ignored(case, helper=SCOPE_BIND_PY):
    problems = []
    address = "https://github.com/owner/Repo/pull/13"
    _expect_pr(case, problems, helper, (
        (address, "https://github.com/owner/repo.git",
         (0, pr_out(address, "13"), "")),))
    return problems


def scenario_pr_port_mismatch_distinct(case, helper=SCOPE_BIND_PY):
    """A port doubt falls on the distinct side."""
    problems = []
    want = (0, pr_out(GHE_7, "ghe.example.com:8443/o-1/r.2_x#7"), "")
    _expect_pr(case, problems, helper, (
        (GHE_7, "https://ghe.example.com/o-1/r.2_x.git", want),
        (GHE_7, "git@ghe.example.com:o-1/r.2_x.git", want)))
    return problems


def scenario_pr_other_repo_distinct(case, helper=SCOPE_BIND_PY):
    """T-68-12b: another repository's address is never this repo's PR."""
    problems = []
    _expect_pr(case, problems, helper, tuple(
        (text, remote, (0, pr_out(ref, target), ""))
        for text, remote, ref, target in PR_ACCEPT_OTHER))
    return problems


RANGE_PR_SCENARIOS = (
    scenario_reflog_refused, scenario_leading_dash_refused,
    scenario_one_sided_refused, scenario_pr_suffix_refused,
    scenario_pr_tail_payload_refused, scenario_pr_host_case_ignored,
    scenario_pr_owner_case_ignored, scenario_pr_repo_case_ignored,
    scenario_pr_port_mismatch_distinct, scenario_pr_other_repo_distinct)

MUTANT_AT_SIGN = ('_ENDPOINT = re.compile(r"[A-Za-z0-9._/~^-]*")\n',
                  '_ENDPOINT = re.compile(r"[A-Za-z0-9._/~^@-]*")\n')
MUTANT_LEADING_DASH = ('    if left.startswith("-") or right.startswith("-"):\n',
                       "    if False:\n")
MUTANT_ONE_SIDED = ("    if not left or not right:\n", "    if False:\n")
MUTANT_UNANCHORED = ("    m = _PR_ADDRESS.fullmatch(text)\n",
                     "    m = _PR_ADDRESS.match(text)\n")
MUTANT_TAIL = ('_PR_TAIL = r"[A-Za-z0-9._~=&%+-]*"\n', '_PR_TAIL = r".*"\n')
MUTANT_HOST_CASE = ("    same_host = a_host.lower() == r_host.lower()\n",
                    "    same_host = a_host == r_host\n")
MUTANT_OWNER_CASE = ("    same_owner = a_owner.lower() == r_owner.lower()\n",
                     "    same_owner = a_owner == r_owner\n")
MUTANT_REPO_CASE = ("    same_repo = a_repo.lower() == r_repo.lower()\n",
                    "    same_repo = a_repo == r_repo\n")
MUTANT_PORT_RULE = (
    '    same_port = a_port == r_port if r_is_http else a_port == ""\n',
    "    same_port = True\n")
MUTANT_SAME_REPO_SKIPPED = (
    "    return same_host and same_owner and same_repo and same_port\n",
    "    return True\n")


class RangePrMutants(unittest.TestCase):
    """Each range / pr rule is proven by a one-anchor helper mutant that
    breaks its named scenario."""

    def test_mutant_range_pr_scenarios_hold_on_the_real_helper(self):
        for scenario in RANGE_PR_SCENARIOS:
            with self.subTest(scenario=scenario.__name__):
                self.assertEqual(scenario(self), [])

    def _breaks(self, scenario, old, new):
        helper = mutated_helper(self, old, new)
        self.assertNotEqual(scenario(self, helper=helper), [],
                            "mutant %r -> %r did not break %s"
                            % (old, new, scenario.__name__))

    def test_mutant_at_sign_accepted_trips(self):
        self._breaks(scenario_reflog_refused, *MUTANT_AT_SIGN)

    def test_mutant_leading_dash_accepted_trips(self):
        self._breaks(scenario_leading_dash_refused, *MUTANT_LEADING_DASH)

    def test_mutant_one_sided_range_accepted_trips(self):
        self._breaks(scenario_one_sided_refused, *MUTANT_ONE_SIDED)

    def test_mutant_pr_address_unanchored_trips(self):
        self._breaks(scenario_pr_suffix_refused, *MUTANT_UNANCHORED)

    def test_mutant_pr_tail_unvalidated_trips(self):
        self._breaks(scenario_pr_tail_payload_refused, *MUTANT_TAIL)

    def test_mutant_pr_host_compared_case_sensitively_trips(self):
        self._breaks(scenario_pr_host_case_ignored, *MUTANT_HOST_CASE)

    def test_mutant_pr_owner_compared_case_sensitively_trips(self):
        self._breaks(scenario_pr_owner_case_ignored, *MUTANT_OWNER_CASE)

    def test_mutant_pr_repo_compared_case_sensitively_trips(self):
        self._breaks(scenario_pr_repo_case_ignored, *MUTANT_REPO_CASE)

    def test_mutant_pr_port_rule_dropped_trips(self):
        self._breaks(scenario_pr_port_mismatch_distinct, *MUTANT_PORT_RULE)

    def test_mutant_pr_same_repo_check_skipped_trips(self):
        self._breaks(scenario_pr_other_repo_distinct,
                     *MUTANT_SAME_REPO_SKIPPED)

    def test_mutant_pr_unanchored_trips_on_the_semicolon_row(self):
        # The acceptance row: with `match`, the `; touch` suffix is accepted.
        helper = mutated_helper(self, *MUTANT_UNANCHORED)
        rc, out, _err = run_pr(self, "https://github.com/o/r/pull/1; touch %s"
                               % MARKER, R_DEFAULT, helper)
        self.assertEqual((rc, out), (0, pr_out("https://github.com/o/r/pull/1",
                                               "github.com/o/r#1")))

    def test_compiled_patterns_carry_no_anchor_of_their_own(self):
        tree = ast.parse(_helper_source())
        found = 0
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "compile"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "re"):
                found += 1
                text = _const_text(node.args[0])
                with self.subTest(line=node.lineno):
                    self.assertIsNotNone(text, "pattern is not literal text")
                    self.assertFalse(text.startswith("^"), text)
                    self.assertFalse(text.endswith("$"), text)
        self.assertGreaterEqual(found, 8)


def _const_text(node):
    """The string a pattern expression concatenates to, resolving module
    constants by name; None when it is not literal text."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _const_text(node.left), _const_text(node.right)
        return None if left is None or right is None else left + right
    if isinstance(node, ast.Name):
        value = getattr(scope_bind, node.id, None)
        return value if isinstance(value, str) else None
    return None


PURE_ROOTS = ("range_text", "pr_ref", "valid_range", "valid_pr_ref",
              "valid_pr_target", "parse_pr_address", "parse_remote",
              "same_repository", "pr_identity")
_FS_OS_ATTRS = {"open", "read", "scandir", "listdir", "stat", "lstat", "walk",
                "system", "popen"}

LOCK_PURE_OPEN = "\n\ndef parse_remote(text):\n    return open(text)\n"
LOCK_PURE_LISTDIR = "\n\ndef valid_range(text):\n    return os.listdir(text)\n"
LOCK_PURE_SYSTEM = ("\n\ndef _helper_x(text):\n    return os.system(text)\n"
                    "\n\ndef pr_identity(address, remote_text):\n"
                    "    return _helper_x(remote_text)\n")
LOCK_PURE_EXEC = "\n\ndef pr_ref(text, remote):\n    os.execv(text, [])\n"
LOCK_PURE_SPAWN = ("\n\ndef same_repository(a, r):\n"
                   "    return os.spawnlp(0, a)\n")


def _fs_call(node):
    func = node.func
    if isinstance(func, ast.Name) and func.id == "open":
        return "open"
    if (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)
            and func.value.id in ("os", "io")
            and (func.attr in _FS_OS_ATTRS or func.attr.startswith("exec")
                 or func.attr.startswith("spawn"))):
        return "%s.%s" % (func.value.id, func.attr)
    return None


def pure_path_problems(source):
    """File, directory and process calls in every function reachable by
    name from the range / pr entry points."""
    tree = ast.parse(source)
    defs = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defs.setdefault(node.name, []).append(node)
    problems = ["%s not found (lock is vacuous)" % r for r in PURE_ROOTS
                if r not in defs]
    seen, todo = set(), list(PURE_ROOTS)
    while todo:
        name = todo.pop()
        if name in seen or name not in defs:
            continue
        seen.add(name)
        for fn in defs[name]:
            for node in ast.walk(fn):
                if not isinstance(node, ast.Call):
                    continue
                what = _fs_call(node)
                if what is not None:
                    problems.append("line %d: %s in %s"
                                    % (node.lineno, what, name))
                if isinstance(node.func, ast.Name):
                    todo.append(node.func.id)
                todo += [a.id for a in node.args if isinstance(a, ast.Name)]
    return problems


class RangePrPure(unittest.TestCase):
    """Neither subcommand reads a file, lists a directory or runs a
    program."""

    def test_range_and_pr_touch_no_file(self):
        self.assertEqual(pure_path_problems(_helper_source()), [])

    def test_range_and_pr_touch_no_file_lock_trips(self):
        for snippet in (LOCK_PURE_OPEN, LOCK_PURE_LISTDIR, LOCK_PURE_SYSTEM,
                        LOCK_PURE_EXEC, LOCK_PURE_SPAWN):
            with self.subTest(snippet=snippet):
                _trips(self, pure_path_problems, snippet)

    def test_range_and_pr_touch_no_file_lock_vacuous(self):
        self.assertEqual(len(pure_path_problems("def other():\n    pass\n")),
                         len(PURE_ROOTS))

    def test_range_and_pr_in_process_list_nothing(self):
        with mock.patch.object(scope_bind.os, "scandir",
                               side_effect=AssertionError("listed")):
            self.assertEqual(scope_bind.range_text("main..feat")[0], 0)
            self.assertEqual(scope_bind.pr_ref(GH_13, R_DEFAULT)[0], 0)


if __name__ == "__main__":
    unittest.main()

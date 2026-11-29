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


if __name__ == "__main__":
    unittest.main()

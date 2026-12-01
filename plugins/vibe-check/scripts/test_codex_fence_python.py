"""The inline Python programs in the Codex kickoff and collect fences compile
and run on every supported Python version, whatever the copy form.

The three programs (collect: payload to translate input; kickoff: probe
facts; kickoff: gate input) sit inside Bash fences that are themselves inside
a numbered Markdown list, so each program line carries the list's indent.
Python 3.14 dedents a `-c` program on its own; Python 3.11-3.13 do not, and a
program whose first statement is indented raises IndentationError there. The
kickoff gate then fails closed and Codex is skipped before it starts (with a
misleading reason); a collect program that crashed would report a finished
review as unreadable.

The fix shape: the program starts with `if 1:` on the opening line, directly
after `-c '`, and its body sits four spaces deeper than the fence. As written
the body is under `if 1:`; with the list indent removed it is still under
`if 1:`. Both compile on every Python 3.

SUPPORTED COPY FORMS. "as written" (the fence text with the list indent
kept) and "list indent removed" (every line after the first shortened by
the fence's own indent). A copy that strips ALL leading whitespace from the
body is not a supported copy form: the body of `if 1:` must be indented.

FencePrograms is the compile lock: it holds on every version, including
3.14, because `compile()` never dedents. FenceRuns runs the real programs
with the `python3` first on PATH, the interpreter the fences name.
"""

import json
import os
import shutil
import subprocess
import sys
import unittest

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import test_cross_call_vars as tccv  # noqa: E402  (fence extraction)
import test_helper_invocation_safe as thi  # noqa: E402  (fixture, shells)
import test_scope_bind_prose as tsbp  # noqa: E402  (temp dirs)

CALL_TIMEOUT = 60
COLLECT_REL = "phases/deep-review/30-codex-collect.md"
KICKOFF_REL = "phases/deep-review/2c-codex-kickoff.md"
OPEN = "python3 -I -c '"
GUARD = "if 1:"
UNTRANSLATABLE = "__CODEX_UNTRANSLATABLE__"

# Inline programs per instruction file (the same counts as
# test_inline_python_isolated.EXPECTED_COUNTS for these two files).
EXPECTED_PROGRAMS = {COLLECT_REL: 1, KICKOFF_REL: 2}

AS_WRITTEN = "as written"
INDENT_REMOVED = "list indent removed"

PROBE_READY = '{"codex":{"available":true},"auth":{"loggedIn":true},"ready":true}'
GATE_ARGS = ["default", "installed", "true", "authenticated", "false"]
GATE_OUT = ('{"mode": "default", "facts": {"installed": true, '
            '"authenticated": false}}')


def _indent_of(line):
    return len(line) - len(line.lstrip(" "))


def inline_programs(rel):
    """[(fence indent, program text as written)] for every inline
    `python3 -I -c '...'` program in the Bash fences of `rel`, in order. The
    fence indent is the leading-space count of the fence's opening line in
    the file; the program text keeps its indentation."""
    text = tccv.read_rel(rel)
    lines = text.splitlines()
    found = []
    for opened_at, body in tccv.bash_fences(text):
        indent = _indent_of(lines[opened_at - 1])
        pos = 0
        while True:
            i = body.find(OPEN, pos)
            if i < 0:
                break
            start = i + len(OPEN)
            end = body.index("'", start)
            found.append((indent, body[start:end]))
            pos = end + 1
    return found


def program_count_problems(rel, programs):
    want = EXPECTED_PROGRAMS[rel]
    if len(programs) != want:
        return ["%s: %d inline programs, expected %d"
                % (rel, len(programs), want)]
    return []


def remove_list_indent(text, indent):
    """`text` with `indent` leading spaces removed from every line after the
    first (the first line follows `-c '` on the shell line)."""
    pad = " " * indent
    lines = text.split("\n")
    return "\n".join([lines[0]] + [l[indent:] if l.startswith(pad) else l
                                   for l in lines[1:]])


def flatten(text):
    """`text` with all leading whitespace removed from every line."""
    return "\n".join(l.lstrip() for l in text.split("\n"))


def _compile_error(text):
    try:
        compile(text, "<-c>", "exec")
    except SyntaxError as exc:
        return "%s: %s (line %s)" % (type(exc).__name__, exc.msg, exc.lineno)
    return None


def program_problems(text, fence_indent):
    """[] when the program compiles both as written and with the list
    indent removed; else one named problem per failing copy form."""
    problems = []
    for form, body in ((AS_WRITTEN, text),
                       (INDENT_REMOVED,
                        remove_list_indent(text, fence_indent))):
        err = _compile_error(body)
        if err:
            problems.append("%s: %s" % (form, err))
    return problems


def all_programs():
    """[(label, fence indent, program)] for the three programs."""
    out = []
    for rel in (COLLECT_REL, KICKOFF_REL):
        for n, (indent, prog) in enumerate(inline_programs(rel)):
            out.append(("%s#%d" % (rel, n), indent, prog))
    return out


def path_python():
    """The `python3` the fences run: the first on PATH."""
    found = shutil.which("python3")
    if not found:
        raise AssertionError("no python3 on PATH")
    return found


def run_program(program, args, stdin_text=""):
    proc = subprocess.run([path_python(), "-I", "-c", program] + list(args),
                          input=stdin_text.encode(), capture_output=True,
                          timeout=CALL_TIMEOUT)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


class FencePrograms(unittest.TestCase):
    """Compile lock for the three programs, with mutants."""

    def test_program_counts(self):
        for rel in (COLLECT_REL, KICKOFF_REL):
            with self.subTest(rel=rel):
                self.assertEqual(
                    program_count_problems(rel, inline_programs(rel)), [])
        self.assertEqual(
            program_count_problems(KICKOFF_REL, inline_programs(KICKOFF_REL)
                                   [:1]),
            ["%s: 1 inline programs, expected 2" % KICKOFF_REL])

    def test_fence_indent_is_measured_from_the_file(self):
        for label, indent, _ in all_programs():
            with self.subTest(program=label):
                self.assertEqual(indent, 3)

    def test_every_program_compiles_in_both_copy_forms(self):
        programs = all_programs()
        self.assertEqual(len(programs), 3)
        for label, indent, prog in programs:
            with self.subTest(program=label):
                self.assertEqual(program_problems(prog, indent), [])

    def test_checker_names_each_failing_form(self):
        bad = "\n   import sys\n   print(sys.argv)"
        problems = program_problems(bad, 3)
        self.assertEqual(len(problems), 1, problems)
        self.assertTrue(problems[0].startswith(AS_WRITTEN + ": "
                                               "IndentationError"), problems)
        both = "\n       import sys\n   x = 1"
        problems = program_problems(both, 3)
        self.assertEqual([p.split(":")[0] for p in problems],
                         [AS_WRITTEN, INDENT_REMOVED], problems)

    def test_mutant_without_the_guard_line(self):
        for label, indent, prog in all_programs():
            with self.subTest(program=label):
                mutant = prog.replace(GUARD, "", 1)
                self.assertNotEqual(mutant, prog)
                problems = program_problems(mutant, indent)
                self.assertTrue(any(p.startswith(AS_WRITTEN + ": Indentation")
                                    for p in problems), problems)

    def test_mutant_body_at_list_indent_only(self):
        for label, indent, prog in all_programs():
            with self.subTest(program=label):
                # Every body line four spaces shallower: the body then sits
                # at the fence indent, so removing the list indent leaves it
                # at column 0 under `if 1:`.
                mutant = remove_list_indent(prog, 4)
                self.assertNotEqual(mutant, prog)
                problems = program_problems(mutant, indent)
                self.assertTrue(any(p.startswith(INDENT_REMOVED + ": "
                                                 "IndentationError")
                                    for p in problems), problems)

    def test_fully_flattened_body_is_a_named_unsupported_form(self):
        """A copy that strips all leading whitespace from the program is not
        a supported copy form: the body of `if 1:` must stay indented."""
        for label, _, prog in all_programs():
            with self.subTest(program=label):
                mutant = flatten(prog)
                self.assertNotEqual(mutant, prog)
                err = _compile_error(mutant)
                self.assertIsNotNone(err)
                self.assertTrue(err.startswith("IndentationError"), err)


def _env(base):
    home = os.path.join(base, "home")
    tmp = os.path.join(base, "tmp")
    for path in (home, tmp):
        os.makedirs(path, exist_ok=True)
    return {"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": home, "TMPDIR": tmp, "VC_ROOT": tccv.PLUGIN_ROOT,
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def collect_fence():
    """(fence indent, fence body as written) of the collect fence."""
    text = tccv.read_rel(COLLECT_REL)
    lines = text.splitlines()
    picked = [(_indent_of(lines[at - 1]), body)
              for at, body in tccv.bash_fences(text)
              if 'scripts/codex_translate.py"' in body]
    if len(picked) != 1:
        raise AssertionError("collect fence count %d" % len(picked))
    return picked[0]


class FenceRuns(unittest.TestCase):
    """The real programs run with the `python3` first on PATH."""

    def test_collect_fence_translates_on_the_path_interpreter(self):
        base = tsbp._temp_dir(self, "codex-fence-py-")
        repo = thi.git_fixture(base)
        env = _env(base)
        codex_dir = os.path.join(base, "codex")
        os.makedirs(codex_dir)
        with open(os.path.join(codex_dir, "payload.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(thi.CODEX_PAYLOAD, fh)
        indent, body = collect_fence()
        fence = tccv.substitute(
            body, [(thi.CODEX_DIR_TOKEN, codex_dir),
                   ("<the Phase-0 range arguments>", "HEAD~1 HEAD")])
        forms = ((AS_WRITTEN, fence),
                 (INDENT_REMOVED, "\n".join(
                     l[indent:] if l.startswith(" " * indent) else l
                     for l in fence.split("\n"))))
        self.assertNotEqual(forms[0][1], forms[1][1])
        for form, script in forms:
            for shell in thi.SHELLS:
                with self.subTest(form=form, shell=shell):
                    rc, out, err = thi.run_in(shell, script, repo, env)
                    self.assertEqual(rc, 0, err)
                    self.assertNotIn(UNTRANSLATABLE, out, err)
                    self.assertIn('"agent": "codex-adversarial"', out)

    def _kickoff(self):
        programs = inline_programs(KICKOFF_REL)
        self.assertEqual(len(programs), 2)
        (pi, probe), (gi, gate) = programs
        self.assertIn("json.load(sys.stdin)", probe)
        self.assertIn('"mode": a[0]', gate)
        return (pi, probe), (gi, gate)

    def test_kickoff_programs_run_on_the_path_interpreter(self):
        (pi, probe), (gi, gate) = self._kickoff()
        for form, p_text, g_text in (
                (AS_WRITTEN, probe, gate),
                (INDENT_REMOVED, remove_list_indent(probe, pi),
                 remove_list_indent(gate, gi))):
            with self.subTest(form=form, program="probe-ready"):
                rc, out, err = run_program(p_text, ["0"], PROBE_READY)
                self.assertEqual((rc, out), (0, "true true true\n"), err)
            with self.subTest(form=form, program="probe-not-json"):
                rc, out, err = run_program(p_text, ["0"], "not json")
                self.assertEqual((rc, out), (0, "true true false\n"), err)
            with self.subTest(form=form, program="gate-input"):
                rc, out, err = run_program(g_text, GATE_ARGS)
                self.assertEqual(rc, 0, err)
                self.assertEqual(out, GATE_OUT + "\n")
                self.assertEqual(json.loads(out),
                                 {"mode": "default",
                                  "facts": {"installed": True,
                                            "authenticated": False}})


if __name__ == "__main__":
    unittest.main()

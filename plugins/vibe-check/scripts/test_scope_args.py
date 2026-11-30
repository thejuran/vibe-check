"""Executable lock on Phase 0's `$SCOPE_ARGS` normalizer (BATCH-01 Close out).

The fix-loop card's "Close out" re-enters the command with
`$ARGUMENTS = "${original_args} --finalize"` (phases/review/50-fix-loop.md),
and a user may type `/review [<phase>] --finalize`. The command spines trigger
Finalize from raw `$ARGUMENTS`, but Phase 0 derives the scope from
`$SCOPE_ARGS`. If `--finalize` survives into `$SCOPE_ARGS`, a GSD phase pass
fails the sandbox ("Invalid phase id") and a default-diff pass becomes a phase
lookup ("Phase not found"). See `.planning/v2.11-MILESTONE-AUDIT.md` (BATCH-01).

This module runs the REAL normalizer fence from phases/review/00-scope.md under
/bin/bash and /bin/zsh and pins:
  * `<args> --finalize` and `--finalize <args>` resolve the same `$SCOPE_ARGS`
    as `<args>` (Close out resolves the scope of the pass it closes);
  * the strip is whole-token only (`foo--finalize`, `path/--finalize` survive);
  * every invocation without `--finalize` is unchanged;
  * the spines' finalize trigger and the fix loop's re-entry string still exist.
Mutants prove each lock can fail.

The fence and the sandbox regex are extracted from 00-scope.md, never retyped.
"""

import os
import re
import subprocess
import unittest

PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCOPE = os.path.join(PLUGIN_DIR, "phases", "review", "00-scope.md")
STATE = os.path.join(PLUGIN_DIR, "phases", "review", "05-state.md")
SPINES = [
    os.path.join(PLUGIN_DIR, "commands", "review.md"),
    os.path.join(PLUGIN_DIR, "commands", "deep-review.md"),
]
FIX_LOOP = os.path.join(PLUGIN_DIR, "phases", "review", "50-fix-loop.md")
FINALIZE = os.path.join(PLUGIN_DIR, "phases", "shared", "90-finalize.md")

FENCE = re.compile(r"```bash\n(.*?)```", re.S)
NEEDLE = "SCOPE_ARGS=$(printf '%s' \"$ARGUMENTS\""
# The whole-token strip expression the normalizer carries; M2 targets it.
STRIP_EXPR = "s/ --finalize( --finalize)* / /g"

TRIGGER = "Runs iff Phase 0 printed `FINALIZE_MODE=1`"
# The whole-token finalize match the normalizer fence carries; M3 targets it.
FINALIZE_MATCH = '*" --finalize "*)'
# Substring-test phrasings the finalize trigger used before FINALIZE_MODE: none
# of the files that branch on finalize may carry them again.
OLD_TRIGGER_PHRASES = [
    "contains `--finalize`",
    "contain `--finalize`",
    "contain the `--finalize` token",
]
REENTRY = "${original_args} --finalize"

SHELLS = ["/bin/bash"] + (["/bin/zsh"] if os.path.exists("/bin/zsh") else [])

R1_INPUT = "49-measure-release-2-11-0 --finalize"
R1_EXPECTED = "49-measure-release-2-11-0"

FINALIZE_CASES = [
    # R1
    (R1_INPUT, R1_EXPECTED),
    # R2
    ("--finalize", ""),
    ("--finalize --finalize", ""),
    ("--finalize --min-confidence=40", ""),
    # R3
    ("--all --finalize", "--all"),
    ("--finalize --all", "--all"),
    ("--all src --finalize", "--all src"),
    ("all --finalize", "all"),
    ("--finalize 49", "49"),
    # flag combos
    ("49-x --codex off --finalize", "49-x"),
    ("a --finalize --finalize b", "a b"),
    ("\t--finalize\t49 ", "49"),
]

WHOLE_TOKEN_NEGATIVES = [
    "foo--finalize",
    "--finalize-x",
    "--finalizex 49",
    "path/--finalize",
    "49 --finalize=1",
    "--finalize=1",
]

REGRESSION_CASES = [
    ("", ""),
    ("49", "49"),
    ("--codex off", ""),
    ("33 --codex off", "33"),
    ("--all --min-confidence 75", "--all"),
    ("--all src --codex=on", "--all src"),
    ("--all --full --fix --include-docs", "--all --full --fix --include-docs"),
    ("a..b", "a..b"),
    ("42", "42"),
]

INVARIANCE_BASES = ["", "49-foo", "01", "42", "--all", "--all src", "all",
                    "a..b", "--codex off", "--min-confidence 75", "--all --full"]


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def normalizer_block(text):
    hits = [b for b in FENCE.findall(text) if NEEDLE in b]
    assert len(hits) == 1, (
        "expected exactly one normalizer fence in 00-scope.md, found %d" % len(hits))
    return hits[0]


def sandbox_regex(text):
    m = re.search(r"does not match `([^`]+)`", text)
    assert m, "GSD sandbox sentence ('does not match `<regex>`') not found in 00-scope.md"
    pattern = m.group(1)
    assert pattern.startswith("^") and pattern.endswith("$"), pattern
    return re.compile(pattern)


TYPED_ARGS_LINE = "<typed arguments>"


def with_typed_arguments(block, arguments):
    """The block with its one `<typed arguments>` line replaced by the typed
    text, as the prose tells the model to fill it."""
    lines = block.split("\n")
    hits = [i for i, ln in enumerate(lines) if ln == TYPED_ARGS_LINE]
    if len(hits) != 1:
        raise AssertionError("want one %r line in the fence, found %d"
                             % (TYPED_ARGS_LINE, len(hits)))
    lines[hits[0]] = arguments
    return "\n".join(lines)


def env_without_arguments():
    """os.environ with no ARGUMENTS key: the fence reads its own here-document."""
    return {k: v for k, v in os.environ.items() if k != "ARGUMENTS"}


def scope_args(block, arguments, shell="/bin/bash"):
    block = with_typed_arguments(block, arguments)
    flags = ["-f"] if shell.endswith("zsh") else []
    proc = subprocess.run(
        [shell, *flags, "-c",
         "{\n" + block + '\n} >/dev/null\nprintf "%s" "$SCOPE_ARGS"\n'],
        env=env_without_arguments(),
        capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def finalize_mode(block, arguments, shell="/bin/bash"):
    """Run the normalizer fence and return the value of its one
    `FINALIZE_MODE=<0|1>` output line (which must equal $FINALIZE_MODE)."""
    block = with_typed_arguments(block, arguments)
    flags = ["-f"] if shell.endswith("zsh") else []
    proc = subprocess.run(
        [shell, *flags, "-c", block + '\nprintf "VAR=%s\\n" "$FINALIZE_MODE"\n'],
        env=env_without_arguments(),
        capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.splitlines()
    printed = [ln for ln in lines if ln.startswith("FINALIZE_MODE=")]
    assert len(printed) == 1, "expected one FINALIZE_MODE= line, got %r" % lines
    value = printed[0][len("FINALIZE_MODE="):]
    assert lines[-1] == "VAR=" + value, (lines, value)
    return value


def finalize_trigger_present(text):
    return TRIGGER in text


def old_trigger_phrases(text):
    return [p for p in OLD_TRIGGER_PHRASES if p in text]


class _Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = read(SCOPE)
        cls.block = normalizer_block(cls.text)

    def check_table(self, cases):
        for shell in SHELLS:
            for arguments, expected in cases:
                with self.subTest(shell=shell, arguments=arguments):
                    self.assertEqual(scope_args(self.block, arguments, shell), expected)


class TestFinalizeStrip(_Base):
    def test_finalize_table(self):
        self.check_table(FINALIZE_CASES)

    def test_r1_passes_gsd_sandbox(self):
        sandbox = sandbox_regex(self.text)
        for shell in SHELLS:
            with self.subTest(shell=shell):
                out = scope_args(self.block, R1_INPUT, shell)
                self.assertEqual(out, R1_EXPECTED)
                self.assertTrue(sandbox.fullmatch(out), out)

    def test_r2_bare_finalize_is_default_diff(self):
        for shell in SHELLS:
            with self.subTest(shell=shell):
                self.assertEqual(scope_args(self.block, "--finalize", shell), "")


class TestWholeToken(_Base):
    def test_negatives_unchanged(self):
        self.check_table([(x, x) for x in WHOLE_TOKEN_NEGATIVES])

    def test_path_finalize_still_rejected_by_sandbox(self):
        sandbox = sandbox_regex(self.text)
        out = scope_args(self.block, "path/--finalize")
        self.assertIsNone(sandbox.fullmatch(out))


class TestRegression(_Base):
    def test_no_finalize_shapes_unchanged(self):
        self.check_table(REGRESSION_CASES)


class TestInvariance(_Base):
    def test_finalize_suffix_and_prefix_are_neutral(self):
        for shell in SHELLS:
            for base in INVARIANCE_BASES:
                want = scope_args(self.block, base, shell)
                for arguments in ((base + " --finalize").strip(),
                                  ("--finalize " + base).strip()):
                    with self.subTest(shell=shell, arguments=arguments):
                        self.assertEqual(scope_args(self.block, arguments, shell), want)


@unittest.skipUnless(len(SHELLS) == 2, "/bin/zsh not present")
class TestFinalizeMode(_Base):
    """FINALIZE_MODE is the one place the finalize flag is decided."""

    def test_finalize_cases_are_1(self):
        for shell in SHELLS:
            for arguments, _ in FINALIZE_CASES:
                with self.subTest(shell=shell, arguments=arguments):
                    self.assertEqual(finalize_mode(self.block, arguments, shell), "1")

    def test_whole_token_negatives_are_0(self):
        for required in ("foo--finalize", "--finalize=1", "path/--finalize", "--finalize-x"):
            self.assertIn(required, WHOLE_TOKEN_NEGATIVES)
        for shell in SHELLS:
            for arguments in WHOLE_TOKEN_NEGATIVES:
                with self.subTest(shell=shell, arguments=arguments):
                    self.assertEqual(finalize_mode(self.block, arguments, shell), "0")

    def test_no_finalize_shapes_are_0(self):
        for shell in SHELLS:
            for arguments, _ in REGRESSION_CASES:
                with self.subTest(shell=shell, arguments=arguments):
                    self.assertEqual(finalize_mode(self.block, arguments, shell), "0")


class TestShellParity(_Base):
    def test_bash_equals_zsh(self):
        inputs = ([a for a, _ in FINALIZE_CASES] + WHOLE_TOKEN_NEGATIVES
                  + [a for a, _ in REGRESSION_CASES])
        for arguments in inputs:
            with self.subTest(arguments=arguments):
                self.assertEqual(scope_args(self.block, arguments, "/bin/bash"),
                                 scope_args(self.block, arguments, "/bin/zsh"))


class TestMutants(_Base):
    def test_m1_strip_neutralized_breaks_r1_and_r2(self):
        mutant = self.block.replace("--finalize", "--no-such-flag")
        self.assertNotEqual(mutant, self.block, "M1 is vacuous: no --finalize in the fence")
        self.assertNotEqual(scope_args(mutant, R1_INPUT), R1_EXPECTED)
        self.assertNotEqual(scope_args(mutant, "--finalize"), "")

    def test_m2_unanchored_strip_breaks_whole_token(self):
        self.assertIn(STRIP_EXPR, self.block)
        mutant = self.block.replace(STRIP_EXPR, "s/--finalize//g")
        self.assertNotEqual(mutant, self.block)
        self.assertNotEqual(scope_args(mutant, "foo--finalize"), "foo--finalize")

    def test_m3_substring_finalize_match_routes_negatives_to_1(self):
        self.assertIn(FINALIZE_MATCH, self.block)
        mutant = self.block.replace(FINALIZE_MATCH, "*--finalize*)")
        self.assertNotEqual(mutant, self.block)
        self.assertEqual(finalize_mode(self.block, "foo--finalize"), "0")
        self.assertEqual(finalize_mode(mutant, "foo--finalize"), "1")


class TestTypedArgumentsSource(_Base):
    def test_environment_arguments_no_longer_reach_the_fence(self):
        """The fence reads only its here-document: an ARGUMENTS variable in
        the environment with an empty typed line decides nothing."""
        block = with_typed_arguments(self.block, "")
        for shell in SHELLS:
            with self.subTest(shell=shell):
                flags = ["-f"] if shell.endswith("zsh") else []
                proc = subprocess.run(
                    [shell, *flags, "-c", block],
                    env=dict(os.environ, ARGUMENTS="--finalize"),
                    capture_output=True, text=True, timeout=30)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertIn("FINALIZE_MODE=0", proc.stdout.splitlines())


class TestBoundary(unittest.TestCase):
    def test_spines_keep_finalize_trigger(self):
        for spine in SPINES:
            with self.subTest(spine=os.path.basename(spine)):
                self.assertTrue(finalize_trigger_present(read(spine)))

    def test_no_substring_trigger_phrasing_left(self):
        for path in SPINES + [SCOPE, STATE, FINALIZE]:
            with self.subTest(file=os.path.basename(path)):
                self.assertEqual(old_trigger_phrases(read(path)), [])

    def test_substring_phrase_lock_mutant(self):
        text = read(SPINES[0])
        mutant = text.replace(TRIGGER, "Runs iff `$ARGUMENTS` contains `--finalize`")
        self.assertNotEqual(mutant, text)
        self.assertNotEqual(old_trigger_phrases(mutant), [])

    def test_fix_loop_reenters_with_finalize(self):
        self.assertIn(REENTRY, read(FIX_LOOP))

    def test_trigger_lock_mutant(self):
        text = read(SPINES[0])
        self.assertIn(TRIGGER, text)
        mutant = text.replace(TRIGGER, "Runs when finalizing")
        self.assertFalse(finalize_trigger_present(mutant))


CARVE_OUT = "Phase 0 printed `FINALIZE_MODE=0`"
SCOPE_STOP = "No changes to review."
STATE_STOP = "No new changes since pass"
SCOPE_STOP_2110 = '   If empty: print "No changes to review." and stop.'
STATE_STOP_2110 = ('4. If incremental diff empty AND `$CARRYFORWARD` empty: '
                   'print "No new changes since pass {{$PASS_NUMBER - 1}}." and stop.')


def stop_is_conditioned(text, message):
    """True iff exactly one line holds `message`, and that same line both keeps
    the stop (`and stop`) and conditions it on --finalize being absent."""
    lines = [ln for ln in text.splitlines() if message in ln]
    if len(lines) != 1:
        return False
    return CARVE_OUT in lines[0] and "and stop" in lines[0]


def stop_line(text, message):
    lines = [ln for ln in text.splitlines() if message in ln]
    assert len(lines) == 1, "expected one line holding %r, found %d" % (message, len(lines))
    return lines[0]


class TestEmptyDiffCarveOut(unittest.TestCase):
    """A Close out after a fix loop that committed everything runs on a clean
    tree; the two empty-diff stops must let a --finalize run through to
    Finalize (which reads $STATE_FILE, not the diff) and stay for every other run."""

    def test_scope_mode1_stop_is_conditioned(self):
        text = read(SCOPE)
        self.assertTrue(stop_is_conditioned(text, SCOPE_STOP))
        self.assertIn('print "No changes to review." and stop', stop_line(text, SCOPE_STOP))
        self.assertIn("`FINALIZE_MODE=1`", stop_line(text, SCOPE_STOP))

    def test_state_step4_stop_is_conditioned(self):
        text = read(STATE)
        self.assertTrue(stop_is_conditioned(text, STATE_STOP))
        line = stop_line(text, STATE_STOP)
        # The message names what it compared: it is the literal the
        # range-line stop fence prints after `STOP_LINE=`.
        self.assertIn("STOP_LINE=", line)
        self.assertIn("and stop", line)
        self.assertIn("`FINALIZE_MODE=1`", line)

    def test_e1_unconditional_scope_stop_fails_lock(self):
        text = read(SCOPE)
        line = stop_line(text, SCOPE_STOP)
        mutant = text.replace(line, SCOPE_STOP_2110)
        self.assertNotEqual(mutant, text)
        self.assertFalse(stop_is_conditioned(mutant, SCOPE_STOP))

    def test_e2_unconditional_state_stop_fails_lock(self):
        text = read(STATE)
        line = stop_line(text, STATE_STOP)
        mutant = text.replace(line, STATE_STOP_2110)
        self.assertNotEqual(mutant, text)
        self.assertFalse(stop_is_conditioned(mutant, STATE_STOP))

    def test_e3_condition_on_another_line_fails_lock(self):
        text = ("If " + CARVE_OUT + ", keep going.\n"
                '   If empty: print "No changes to review." and stop.\n')
        self.assertFalse(stop_is_conditioned(text, SCOPE_STOP))


RERUN_EXCEPTION = "the fix loop's Rerun after Step B committed a fix"
RERUN_CONTINUE = "continue to Phase 0.5"
RERUN_POINTER = "Phase 0's empty-diff stop does not apply to this Rerun"


def rerun_exempt(scope_text):
    """True iff the default-diff stop line also exempts the fix loop's Rerun
    after a committed fix and sends it on to Phase 0.5 (which reviews the
    commits since the last pass), while still stopping every other clean run."""
    try:
        line = stop_line(scope_text, SCOPE_STOP)
    except AssertionError:
        return False
    return (RERUN_EXCEPTION in line and RERUN_CONTINUE in line
            and stop_is_conditioned(scope_text, SCOPE_STOP))


class TestRerunAfterCommittedFix(unittest.TestCase):
    """In default-diff mode every fix is a commit, so the tree is clean when
    the fix loop reruns. Stopping there with "No changes to review." means
    the fix is never rechecked, and the next --finalize asks the owner about
    the same finding again (a redundant question, D-22)."""

    def test_scope_stop_exempts_the_rerun(self):
        self.assertTrue(rerun_exempt(read(SCOPE)))

    def test_fix_loop_rerun_points_at_the_exception(self):
        text = read(FIX_LOOP)
        rerun = text[text.index("**The Rerun.**"):]
        rerun = rerun[:rerun.index("\n\n")]
        self.assertIn(RERUN_POINTER, rerun)

    def test_r1_dropping_the_exception_fails_lock(self):
        text = read(SCOPE)
        line = stop_line(text, SCOPE_STOP)
        mutant = text.replace(line, line.replace(RERUN_EXCEPTION, "a rerun"))
        self.assertNotEqual(mutant, text)
        self.assertFalse(rerun_exempt(mutant))

    def test_r2_old_stop_line_fails_lock(self):
        text = read(SCOPE)
        mutant = text.replace(stop_line(text, SCOPE_STOP), SCOPE_STOP_2110)
        self.assertFalse(rerun_exempt(mutant))


# The fix loop's close-out carrier (D-17). When the owner's translated answer
# says "close out after the rerun", the Rerun re-enters with this whole-token
# marker; tmp files do not survive the loop back to Phase 0, only $ARGUMENTS
# and the JSON state do. Phase 0 must strip it from $SCOPE_ARGS (it is not a
# scope arg) and print one CLOSE_OUT_AFTER_RERUN=<0|1> line the fix-loop card
# and the spines' no-findings skip read.
MARKER = "--close-out-after-rerun"
MARKER_STRIP_EXPR = "s/ --close-out-after-rerun( --close-out-after-rerun)* / /g"
MARKER_MATCH = '*" --close-out-after-rerun "*)'
MARKER_LINE = "CLOSE_OUT_AFTER_RERUN="
SPINE_NO_FINDINGS_CARRY = "CLOSE_OUT_AFTER_RERUN=1"
NO_FINDINGS = "No issues to fix"
CLOSING_OUT = "closing out as you asked"
CARRIER_SANDBOX_INPUT = "49-foo --close-out-after-rerun"

CARRIER_CASES = [
    ("49-foo --close-out-after-rerun", "49-foo"),
    ("--close-out-after-rerun 49-foo", "49-foo"),
    ("--close-out-after-rerun", ""),
    ("--all --fix --close-out-after-rerun", "--all --fix"),
    ("49-foo --close-out-after-rerun --finalize", "49-foo"),
    ("--close-out-after-rerun --close-out-after-rerun", ""),
    ("a --finalize --close-out-after-rerun --finalize b", "a b"),
]

CARRIER_NEGATIVES = [
    "foo--close-out-after-rerun",
    "--close-out-after-rerun=1",
    "path/--close-out-after-rerun",
    "--close-out-after-rerunx",
]


def carrier_flag(block, arguments, shell="/bin/bash"):
    """Run the normalizer fence and return the value of its one
    `CLOSE_OUT_AFTER_RERUN=<0|1>` output line (which must equal
    $CLOSE_OUT_AFTER_RERUN)."""
    block = with_typed_arguments(block, arguments)
    flags = ["-f"] if shell.endswith("zsh") else []
    proc = subprocess.run(
        [shell, *flags, "-c",
         block + '\nprintf "VAR=%s\\n" "$CLOSE_OUT_AFTER_RERUN"\n'],
        env=env_without_arguments(),
        capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.splitlines()
    printed = [ln for ln in lines if ln.startswith(MARKER_LINE)]
    assert len(printed) == 1, "expected one CLOSE_OUT_AFTER_RERUN= line, got %r" % lines
    value = printed[0][len(MARKER_LINE):]
    assert lines[-1] == "VAR=" + value, (lines, value)
    return value


def no_findings_carry_problems(spine_text):
    """Problems with a spine's Phase 5 no-findings skip: it must be exactly one
    line and, on that line, honor a carried close-out by re-entering Finalize."""
    lines = [ln for ln in spine_text.splitlines() if NO_FINDINGS in ln]
    if len(lines) != 1:
        return ["expected one line holding %r, found %d" % (NO_FINDINGS, len(lines))]
    line = lines[0]
    return ["no-findings bullet lacks %r" % need
            for need in (SPINE_NO_FINDINGS_CARRY, REENTRY, CLOSING_OUT)
            if need not in line]


class TestCloseOutCarrierStrip(_Base):
    def test_carrier_table(self):
        self.check_table(CARRIER_CASES)

    def test_negatives_survive(self):
        self.check_table([(x, x) for x in CARRIER_NEGATIVES])

    def test_marker_passes_gsd_sandbox(self):
        sandbox = sandbox_regex(self.text)
        for shell in SHELLS:
            with self.subTest(shell=shell):
                out = scope_args(self.block, CARRIER_SANDBOX_INPUT, shell)
                self.assertEqual(out, "49-foo")
                self.assertTrue(sandbox.fullmatch(out), out)

    @unittest.skipUnless(len(SHELLS) == 2, "/bin/zsh not present")
    def test_bash_equals_zsh(self):
        inputs = [a for a, _ in CARRIER_CASES] + CARRIER_NEGATIVES
        for arguments in inputs:
            with self.subTest(arguments=arguments):
                self.assertEqual(scope_args(self.block, arguments, "/bin/bash"),
                                 scope_args(self.block, arguments, "/bin/zsh"))
                self.assertEqual(carrier_flag(self.block, arguments, "/bin/bash"),
                                 carrier_flag(self.block, arguments, "/bin/zsh"))


class TestCloseOutCarrierFlag(_Base):
    def test_carrier_cases_are_1(self):
        for shell in SHELLS:
            for arguments, _ in CARRIER_CASES:
                with self.subTest(shell=shell, arguments=arguments):
                    self.assertEqual(carrier_flag(self.block, arguments, shell), "1")

    def test_marker_never_sets_finalize_mode(self):
        for shell in SHELLS:
            for arguments, _ in CARRIER_CASES:
                want = "1" if "--finalize" in arguments.split() else "0"
                with self.subTest(shell=shell, arguments=arguments):
                    self.assertEqual(finalize_mode(self.block, arguments, shell), want)
        self.assertEqual(finalize_mode(self.block, MARKER), "0")

    def test_negatives_are_0(self):
        for shell in SHELLS:
            for arguments in CARRIER_NEGATIVES:
                with self.subTest(shell=shell, arguments=arguments):
                    self.assertEqual(carrier_flag(self.block, arguments, shell), "0")

    def test_marker_never_inferred(self):
        inputs = ([a for a, _ in FINALIZE_CASES] + [a for a, _ in REGRESSION_CASES]
                  + INVARIANCE_BASES)
        for shell in SHELLS:
            for arguments in inputs:
                with self.subTest(shell=shell, arguments=arguments):
                    self.assertEqual(carrier_flag(self.block, arguments, shell), "0")


class TestCloseOutCarrierMutants(_Base):
    def test_m4_strip_removed_poisons_gsd_sandbox(self):
        self.assertIn(MARKER_STRIP_EXPR + "; ", self.block)
        mutant = self.block.replace(MARKER_STRIP_EXPR + "; ", "")
        self.assertNotEqual(mutant, self.block)
        out = scope_args(mutant, CARRIER_SANDBOX_INPUT)
        self.assertIn(MARKER, out)
        self.assertIsNone(sandbox_regex(self.text).fullmatch(out))

    def test_m5_case_line_removed_prints_no_line(self):
        mutant = "\n".join(
            ln for ln in self.block.splitlines()
            if MARKER_MATCH not in ln and "printf '" + MARKER_LINE not in ln)
        self.assertNotEqual(mutant.strip(), self.block.strip())
        self.assertEqual(carrier_flag(self.block, MARKER), "1")
        with self.assertRaises(AssertionError):
            carrier_flag(mutant, MARKER)

    def test_m6_substring_match_routes_negatives_to_1(self):
        self.assertIn(MARKER_MATCH, self.block)
        mutant = self.block.replace(MARKER_MATCH, '*"--close-out-after-rerun"*)')
        self.assertNotEqual(mutant, self.block)
        self.assertEqual(carrier_flag(self.block, "foo--close-out-after-rerun"), "0")
        self.assertEqual(carrier_flag(mutant, "foo--close-out-after-rerun"), "1")


# D-20: a hand-typed marker on a first run is accepted as is. Documentation
# only; the normalizer paragraph must say so.
NORMALIZER_HEADING = "**Pre-mode universal-flag normalizer"
D20_NEEDLE = ("A hand-typed `--close-out-after-rerun` on a first run is "
              "accepted as is (D-20)")


def d20_problems(scope_text):
    """Problems with the D-20 sentence: it must sit in the normalizer
    paragraph of 00-scope.md (the one line that starts with its heading)."""
    paras = [ln for ln in scope_text.splitlines()
             if ln.startswith(NORMALIZER_HEADING)]
    if len(paras) != 1:
        return ["expected one normalizer paragraph, found %d" % len(paras)]
    if D20_NEEDLE not in paras[0]:
        return ["normalizer paragraph lacks the D-20 sentence"]
    return []


class TestHandTypedMarkerDocumented(unittest.TestCase):
    def test_d20_hand_typed_marker_documented(self):
        self.assertEqual(d20_problems(read(SCOPE)), [])

    def test_m8_d20_sentence_deleted_trips(self):
        text = read(SCOPE)
        para = [ln for ln in text.splitlines()
                if ln.startswith(NORMALIZER_HEADING)][0]
        start = para.find(D20_NEEDLE)
        self.assertNotEqual(start, -1)
        end = para.find(".", para.find("automatic Rerun", start)) + 1
        mutant = text.replace(para, (para[:start] + para[end:]).rstrip())
        self.assertNotEqual(mutant, text)
        self.assertNotEqual(d20_problems(mutant), [])


class TestSpineNoFindingsCarry(unittest.TestCase):
    def test_spines_honor_carried_close_out(self):
        for spine in SPINES:
            with self.subTest(spine=os.path.basename(spine)):
                self.assertEqual(no_findings_carry_problems(read(spine)), [])

    def test_m7_bullet_without_marker_clause_fails_lock(self):
        text = read(SPINES[0])
        line = stop_line(text, NO_FINDINGS)
        self.assertIn(" — unless", line)
        mutant = text.replace(line, line.split(" — unless")[0] + ")")
        self.assertNotEqual(mutant, text)
        self.assertNotEqual(no_findings_carry_problems(mutant), [])


if __name__ == "__main__":
    unittest.main()

"""codex_line.py and the scorer fence that runs it (ruling X-LINE, 71-10).

The owner's ruling: "Generate the status line from saved Codex status and
scored results within the required execution path. Cover joined, skipped,
and failed outcomes with focused tests, including finding and
cross-confirmation counts." Session X (candidate 1a3cf2bf) joined Codex with
2 findings, both cross-confirmed, and the model never printed the line.

WHAT IS PROVEN HERE.

  Helper    joined counts N (rows whose `attribution` holds
            `codex-adversarial`) and M (those that also hold another lane)
            from the scored JSON on stdin; skipped prints the gate's slug;
            failed prints one of the four fixed texts; off prints the off
            line; `--mode on` adds `⚠ ` to the skipped, failed and off forms
            only; `--command review` prints an empty `CODEX_LINE=` for every
            outcome. Anything invalid exits non-zero with stdout empty, one
            stderr line and no traceback.
  Evidence  the scored rows of session X give
            `✓ Codex joined — 2 findings (2 cross-confirmed)`.
  Fence     the exact score fence of 30-collect-score.md under bash and zsh
            with a stub scorer: one `CODEX_LINE=` line; the helper removed or
            an empty `$VC_ROOT` prints no `CODEX_LINE=` line while the fence
            still exits 0 with `SCORE_EXIT` 0 and `$SCORED` unchanged; a
            failing scorer runs no helper.
  Prose     the report templates render `{{CODEX_LINE}}` directly under
            every `{{RANGE_LINE}}`; the render, collect and spine prose say
            the line comes from the helper and is never composed by hand
            (with mutants: template line removed, helper call removed,
            `|| :` dropped).
"""

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import codex_gate  # noqa: E402  (the sealed skip slugs)
import test_cross_call_vars as tccv  # noqa: E402  (fence extraction)

PLUGIN_ROOT = tccv.PLUGIN_ROOT
HELPER = os.path.join(SCRIPTS_DIR, "codex_line.py")
X_SCORED = os.path.join(SCRIPTS_DIR, "fixtures", "xline", "scored-x.json")
CALL_TIMEOUT = 60
BASH = "/bin/bash"
ZSH = "/bin/zsh"
SHELLS = (BASH, ZSH)

SCORE_MD = "phases/review/30-collect-score.md"
RENDER_MD = "phases/review/40-render.md"
COLLECT_MD = "phases/deep-review/30-codex-collect.md"
SPINE_MD = "commands/deep-review.md"
FENCE_NEEDLE = '"$VC_ROOT/scripts/codex_line.py"'
HELPER_CALL = ('printf \'%s\' "$SCORED" | python3 -E -s '
               '"$VC_ROOT/scripts/codex_line.py" --command '
               '"<review|deep-review>" --outcome "<codex-outcome>" '
               '--detail "<codex-detail>" --mode "<codex-mode>" || :')
GUARD_OPEN = 'if [ "$SCORE_EXIT" -eq 0 ]; then'
SCORE_CALL = ('SCORED=$(printf \'%s\' "$FINDINGS_ENVELOPE_JSON" | '
              'python3 -E -s "$SCORE_PY")')
NOT_GENERATED = "Codex: status line could not be generated"

CODEX = "codex-adversarial"
FAILED_TEXTS = {
    "cap": "✗ Codex failed: hit the 300 s limit",
    "exit": "✗ Codex failed: exited with an error",
    "no-result": "✗ Codex failed: no result arrived",
    "unreadable": "✗ Codex failed: output unreadable",
}
OFF_TEXT = "⊘ Codex off via [noise] codex=off"
LOUD = "⚠ "
# A skipped pass was never launched, so the collection-time `timeout` code
# is never printed on a skipped line (30-codex-collect.md step 5).
SKIP_SLUGS = tuple(s for s in codex_gate.SLUGS if s != "timeout")


def clean_env(extra=None):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("PYTHON")}
    env.update(extra or {})
    return env


def run_helper(argv, stdin=b"", source=None):
    """(rc, stdout, stderr) of codex_line.py (or a mutated copy of it)."""
    path = HELPER
    if source is not None:
        fd, path = tempfile.mkstemp(prefix="codex_line_mutant_",
                                    suffix=".py", dir=SCRIPTS_DIR)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(source)
    try:
        proc = subprocess.run([sys.executable, "-E", "-s", path] + argv,
                              input=stdin, env=clean_env(),
                              capture_output=True, timeout=CALL_TIMEOUT)
    finally:
        if source is not None:
            os.remove(path)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


def argv(outcome, detail="", mode="auto", command="deep-review"):
    return ["--command", command, "--outcome", outcome, "--detail", detail,
            "--mode", mode]


def scored(*attributions):
    rows = [{"file": "a.py", "line": i + 1, "band": "warning",
             "orchestrator_score": 85, "stable_hash": "h%d" % i,
             "attribution": list(a)} for i, a in enumerate(attributions)]
    return json.dumps({"scored_by_script": True, "findings": rows,
                       "filtered": []}).encode("utf-8")


def line_of(out):
    lines = out.splitlines()
    if len(lines) != 1 or not lines[0].startswith("CODEX_LINE="):
        raise AssertionError("want one CODEX_LINE= line, got %r" % out)
    return lines[0][len("CODEX_LINE="):]


def helper_problems(run):
    """Every way `run(argv, stdin) -> (rc, out, err)` departs from the
    pinned behaviour; [] when it holds. Shared by Helper and Mutants."""
    problems = []

    def expect(label, args, stdin, want):
        rc, out, err = run(args, stdin)
        try:
            got = line_of(out) if rc == 0 else None
        except AssertionError as exc:
            got = str(exc)
        if got != want:
            problems.append("%s: rc %r out %r err %r" % (label, rc, out, err))

    def refuse(label, args, stdin=b""):
        rc, out, err = run(args, stdin)
        if (rc == 0 or out or len(err.strip().splitlines()) != 1
                or "Traceback" in err):
            problems.append("%s not refused: %r %r %r" % (label, rc, out,
                                                          err))

    expect("joined-both", argv("joined"),
           scored(["bugs", CODEX], [CODEX, "security", "impact"]),
           "✓ Codex joined — 2 findings (2 cross-confirmed)")
    expect("joined-codex-only", argv("joined"),
           scored([CODEX], ["bugs", CODEX]),
           "✓ Codex joined — 2 findings (1 cross-confirmed)")
    expect("joined-none", argv("joined"), scored(),
           "✓ Codex joined — 0 findings (0 cross-confirmed)")
    expect("joined-others-ignored", argv("joined"),
           scored(["bugs"], ["bugs", "security"], [CODEX]),
           "✓ Codex joined — 1 findings (0 cross-confirmed)")
    expect("joined-on-unchanged", argv("joined", mode="on"),
           scored(["bugs", CODEX]),
           "✓ Codex joined — 1 findings (1 cross-confirmed)")
    for slug in SKIP_SLUGS:
        expect("skipped-" + slug, argv("skipped", slug), b"",
               "⊘ Codex skipped: " + slug)
        expect("skipped-on-" + slug, argv("skipped", slug, "on"), b"",
               LOUD + "⊘ Codex skipped: " + slug)
    for code, text in FAILED_TEXTS.items():
        expect("failed-" + code, argv("failed", code), b"", text)
        expect("failed-off-mode-" + code, argv("failed", code, "off"), b"",
               text)
        expect("failed-on-" + code, argv("failed", code, "on"), b"",
               LOUD + text)
    expect("off", argv("off", mode="off"), b"", OFF_TEXT)
    expect("off-on", argv("off", mode="on"), b"", LOUD + OFF_TEXT)
    for outcome, detail in (("joined", ""), ("skipped", "not-installed"),
                            ("failed", "cap"), ("off", ""),
                            ("bogus", "x")):
        expect("review-" + outcome,
               argv(outcome, detail, command="review"), b"not json", "")
    refuse("bad-command", argv("off", command="deep"))
    refuse("bad-outcome", argv("launched"))
    refuse("bad-mode", argv("off", mode="loud"))
    refuse("skipped-unknown-slug", argv("skipped", "network-down"))
    refuse("skipped-timeout", argv("skipped", "timeout"))
    refuse("skipped-empty", argv("skipped", ""))
    refuse("failed-unknown", argv("failed", "timeout"))
    refuse("joined-detail", argv("joined", "cap"), scored())
    refuse("off-detail", argv("off", "x"))
    refuse("joined-not-json", argv("joined"), b"{not json")
    refuse("joined-not-object", argv("joined"), b"[]")
    refuse("joined-no-findings", argv("joined"), b'{"scored_by_script": true}')
    refuse("joined-findings-not-list", argv("joined"), b'{"findings": {}}')
    refuse("joined-row-not-object", argv("joined"), b'{"findings": [1]}')
    refuse("joined-bad-utf8", argv("joined"), b'{"findings": []}\xff')
    refuse("missing-arg", ["--command", "deep-review", "--outcome", "off"])
    return problems


class Helper(unittest.TestCase):

    def test_pinned_answers(self):
        self.assertEqual(helper_problems(run_helper), [])

    def test_session_x_rows(self):
        with open(X_SCORED, "rb") as fh:
            rows = fh.read()
        rc, out, err = run_helper(argv("joined"), rows)
        self.assertEqual(rc, 0, err)
        self.assertEqual(line_of(out),
                         "✓ Codex joined — 2 findings (2 cross-confirmed)")

    def test_c_locale_still_prints_the_glyphs(self):
        env = clean_env({"LC_ALL": "C", "LANG": "C"})
        proc = subprocess.run(
            [sys.executable, "-E", "-s", HELPER] + argv("failed", "cap", "on"),
            input=b"", env=env, capture_output=True, timeout=CALL_TIMEOUT)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.decode("utf-8"),
                         "CODEX_LINE=" + LOUD + FAILED_TEXTS["cap"] + "\n")


class Mutants(unittest.TestCase):

    def setUp(self):
        with open(HELPER, encoding="utf-8") as fh:
            self.source = fh.read()

    def _trips(self, old, new):
        self.assertIn(old, self.source)
        mutant = self.source.replace(old, new, 1)
        problems = helper_problems(
            lambda args, stdin: run_helper(args, stdin, source=mutant))
        self.assertNotEqual(problems, [])

    def test_cross_confirm_without_other_lane_trips(self):
        self._trips("if any(lane != CODEX for lane in lanes):", "if True:")

    def test_slug_check_dropped_trips(self):
        self._trips("if detail not in SKIP_SLUGS:", "if not detail:")

    def test_review_line_trips(self):
        self._trips('if args.command == "review":',
                    'if args.command == "never":')


# --- Fence ----------------------------------------------------------------

STUB_SCORER = """import sys
sys.stdin.read()
sys.stdout.write(open(sys.argv[0] + ".out", encoding="utf-8").read())
sys.exit(int(open(sys.argv[0] + ".rc").read()))
"""

TAIL = ('printf \'SCORE_EXIT=%s\\n\' "$SCORE_EXIT"\n'
        'printf \'%s\' "$SCORED" > "$VC_TEST_OUT/scored.json"\n')


def score_fence():
    return tccv.fence_holding(SCORE_MD, FENCE_NEEDLE)


class Fence(unittest.TestCase):

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="codex-line-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.scorer = os.path.join(self.tmp, "score.py")
        with open(self.scorer, "w", encoding="utf-8") as fh:
            fh.write(STUB_SCORER)
        with open(X_SCORED, encoding="utf-8") as fh:
            self.scored_text = fh.read().rstrip("\n")
        self.scorer_says(self.scored_text, 0)

    def scorer_says(self, text, rc):
        with open(self.scorer + ".out", "w", encoding="utf-8") as fh:
            fh.write(text)
        with open(self.scorer + ".rc", "w", encoding="utf-8") as fh:
            fh.write(str(rc))

    def run_fence(self, shell, vc_root=PLUGIN_ROOT, outcome="joined",
                  detail="", mode="auto", command="deep-review"):
        body = tccv.substitute(score_fence(), (
            ("<review|deep-review>", command), ("<codex-outcome>", outcome),
            ("<codex-detail>", detail), ("<codex-mode>", mode)))
        path = os.path.join(self.tmp, "fence.sh")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body + "\n" + TAIL)
        env = clean_env({"VC_ROOT": vc_root, "SCORE_PY": self.scorer,
                         "FINDINGS_ENVELOPE_JSON": "{}",
                         "VC_TEST_OUT": self.tmp})
        args = [shell, "-f", path] if shell == ZSH else [shell, path]
        proc = subprocess.run(args, cwd=self.tmp, env=env,
                              stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=CALL_TIMEOUT)
        return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
                proc.stderr.decode("utf-8", "replace"))

    def saved_scored(self):
        with open(os.path.join(self.tmp, "scored.json"),
                  encoding="utf-8") as fh:
            return fh.read()

    def codex_lines(self, out):
        return [l for l in out.splitlines() if l.startswith("CODEX_LINE=")]

    def test_joined_prints_one_line(self):
        for shell in SHELLS:
            with self.subTest(shell=shell):
                rc, out, err = self.run_fence(shell)
                self.assertEqual(rc, 0, err)
                self.assertEqual(self.codex_lines(out), [
                    "CODEX_LINE=✓ Codex joined — 2 findings "
                    "(2 cross-confirmed)"])
                self.assertIn("SCORE_EXIT=0", out.splitlines())
                self.assertEqual(self.saved_scored(), self.scored_text)

    def test_other_outcomes_and_review(self):
        cases = (("skipped", "unauthenticated", "on",
                  LOUD + "⊘ Codex skipped: unauthenticated"),
                 ("failed", "no-result", "auto", FAILED_TEXTS["no-result"]),
                 ("off", "", "off", OFF_TEXT))
        for shell in SHELLS:
            for outcome, detail, mode, want in cases:
                with self.subTest(shell=shell, outcome=outcome):
                    rc, out, err = self.run_fence(shell, outcome=outcome,
                                                  detail=detail, mode=mode)
                    self.assertEqual(rc, 0, err)
                    self.assertEqual(self.codex_lines(out),
                                     ["CODEX_LINE=" + want])
            with self.subTest(shell=shell, command="review"):
                rc, out, err = self.run_fence(shell, outcome="off",
                                              command="review")
                self.assertEqual(self.codex_lines(out), ["CODEX_LINE="])

    def test_missing_helper_keeps_the_scorer_result(self):
        empty = os.path.join(self.tmp, "empty-root")
        os.makedirs(os.path.join(empty, "scripts"))
        for shell in SHELLS:
            for root in (empty, ""):
                with self.subTest(shell=shell, root=root):
                    rc, out, err = self.run_fence(shell, vc_root=root)
                    self.assertEqual(rc, 0, err)
                    self.assertEqual(self.codex_lines(out), [])
                    self.assertIn("SCORE_EXIT=0", out.splitlines())
                    self.assertEqual(self.saved_scored(), self.scored_text)

    def test_invalid_input_prints_no_line(self):
        for shell in SHELLS:
            with self.subTest(shell=shell):
                rc, out, err = self.run_fence(shell, outcome="skipped",
                                              detail="made-up")
                self.assertEqual(rc, 0, err)
                self.assertEqual(self.codex_lines(out), [])
                self.assertIn("SCORE_EXIT=0", out.splitlines())

    def test_failing_scorer_runs_no_helper(self):
        self.scorer_says("", 3)
        for shell in SHELLS:
            with self.subTest(shell=shell):
                rc, out, err = self.run_fence(shell)
                self.assertEqual(self.codex_lines(out), [])
                self.assertIn("SCORE_EXIT=3", out.splitlines())


# --- Prose ----------------------------------------------------------------

def fence_problems(score_text):
    problems = []
    bodies = [b for _, b in tccv.bash_fences(score_text)
              if FENCE_NEEDLE in b]
    if len(bodies) != 1:
        return ["%d fences call codex_line.py (want 1)" % len(bodies)]
    lines = [l.strip() for l in bodies[0].splitlines()]
    try:
        # The scorer line ends with a `# python3 … scripts/score.py` note.
        score = [l.startswith(SCORE_CALL) for l in lines].index(True)
        exit_line = lines.index("SCORE_EXIT=$?")
        guard = lines.index(GUARD_OPEN)
        call = lines.index(HELPER_CALL)
    except ValueError as exc:
        return ["fence line missing: %s" % exc]
    if not score < exit_line < guard < call:
        problems.append("helper must run after SCORE_EXIT=$? under the guard")
    if lines[call + 1:call + 2] != ["fi"]:
        problems.append("guard not closed right after the helper call")
    return problems


def render_problems(render_text):
    problems = []
    n_range = render_text.count("{{RANGE_LINE}}\n")
    n_pair = render_text.count("{{RANGE_LINE}}\n{{CODEX_LINE}}\n")
    if n_range < 2 or n_pair != n_range:
        problems.append("{{CODEX_LINE}} not under every {{RANGE_LINE}} "
                        "(%d of %d)" % (n_pair, n_range))
    for needle in ("CODEX_LINE=", NOT_GENERATED, "never compose"):
        if needle not in render_text:
            problems.append("render prose lacks %r" % needle)
    return problems


def collect_problems(collect_text, spine_text):
    problems = []
    for needle in ("codex_line.py", "CODEX_LINE=",
                   "Never print or compose it by hand"):
        if needle not in collect_text:
            problems.append("collect prose lacks %r" % needle)
    for text in FAILED_TEXTS.values():
        if text not in collect_text:
            problems.append("collect prose lost %r" % text)
    if "as the Codex outcome line at the end of Phase 3 instead" in spine_text:
        problems.append("spine still prints the off line by hand")
    if "codex_line.py" not in spine_text:
        problems.append("spine does not name codex_line.py")
    return problems


class Prose(unittest.TestCase):

    def test_fence_render_and_prose(self):
        self.assertEqual(fence_problems(tccv.read_rel(SCORE_MD)), [])
        self.assertEqual(render_problems(tccv.read_rel(RENDER_MD)), [])
        self.assertEqual(collect_problems(tccv.read_rel(COLLECT_MD),
                                          tccv.read_rel(SPINE_MD)), [])

    def test_only_the_score_fence_calls_the_helper(self):
        found = []
        for dirpath, _, files in os.walk(PLUGIN_ROOT):
            for name in files:
                if name.endswith(".md"):
                    path = os.path.join(dirpath, name)
                    with open(path, encoding="utf-8") as fh:
                        for _, body in tccv.bash_fences(fh.read()):
                            if "codex_line.py" in body:
                                found.append(os.path.relpath(path,
                                                             PLUGIN_ROOT))
        self.assertEqual(found, [SCORE_MD])

    def test_mutants_trip(self):
        score_text = tccv.read_rel(SCORE_MD)
        render_text = tccv.read_rel(RENDER_MD)
        self.assertIn(HELPER_CALL, score_text)
        self.assertNotEqual(fence_problems(
            score_text.replace(HELPER_CALL, ":", 1)), [])
        self.assertNotEqual(fence_problems(
            score_text.replace(HELPER_CALL, HELPER_CALL[:-len(" || :")],
                               1)), [])
        self.assertNotEqual(render_problems(
            render_text.replace("{{CODEX_LINE}}\n", "", 1)), [])

    def test_dropped_or_operand_makes_a_failure_visible(self):
        """Without `|| :` a failing helper makes the fence exit non-zero,
        which the scorer gate could read as a scoring halt."""
        body = score_fence().replace(HELPER_CALL, HELPER_CALL[:-len(" || :")])
        body = tccv.substitute(body, (
            ("<review|deep-review>", "deep-review"),
            ("<codex-outcome>", "skipped"), ("<codex-detail>", "made-up"),
            ("<codex-mode>", "auto")))
        tmp = tempfile.mkdtemp(prefix="codex-line-mut-")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        scorer = os.path.join(tmp, "score.py")
        with open(scorer, "w", encoding="utf-8") as fh:
            fh.write('print("{}")\n')
        os.chmod(scorer, os.stat(scorer).st_mode | stat.S_IXUSR)
        path = os.path.join(tmp, "fence.sh")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body + "\n")
        proc = subprocess.run(
            [BASH, path], cwd=tmp, stdin=subprocess.DEVNULL,
            env=clean_env({"VC_ROOT": PLUGIN_ROOT, "SCORE_PY": scorer,
                           "FINDINGS_ENVELOPE_JSON": "{}"}),
            capture_output=True, timeout=CALL_TIMEOUT)
        self.assertNotEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()

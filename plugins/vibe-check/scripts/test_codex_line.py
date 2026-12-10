"""codex_line.py and the scorer fence that runs it (ruling X-LINE, 71-10).

The owner's ruling: "Generate the status line from saved Codex status and
scored results within the required execution path. Cover joined, skipped,
and failed outcomes with focused tests, including finding and
cross-confirmation counts." Session X (candidate 1a3cf2bf) joined Codex with
2 findings, both cross-confirmed, and the model never printed the line.

WHAT IS PROVEN HERE.

  Helper    joined counts N (scored rows holding a member that is one of
            this pass's Codex findings, read from the scorer's envelope
            given by `--envelope`) and M (those whose `attribution` also
            holds another lane) — a Codex member carried from an earlier
            pass never counts (ruling REV-678 item 1, 71-XLINE2-FIX.md); skipped prints the gate's slug;
            failed prints one of the four fixed texts; off prints the off
            line; `--mode on` adds `⚠ ` to the skipped, failed and off forms
            only; `--command review` prints an empty `CODEX_LINE=` for every
            outcome. Anything invalid exits non-zero with stdout empty, one
            stderr line and no traceback.
  Evidence  the scored rows of session X2 (members included) with their
            pass-1 envelope give `✓ Codex joined — 2 findings
            (2 cross-confirmed)`; pass-2 rows built by score.py itself give
            0 for a carried Codex row.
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
X_ENVELOPE = os.path.join(SCRIPTS_DIR, "fixtures", "xline", "envelope-x.json")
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
               '--detail "<codex-detail>" --mode "<codex-mode>" '
               '--envelope /dev/fd/3 3<<<"$FINDINGS_ENVELOPE_JSON" || :')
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


def argv(outcome, detail="", mode="auto", command="deep-review",
         envelope=None):
    out = ["--command", command, "--outcome", outcome, "--detail", detail,
           "--mode", mode]
    return out + (["--envelope", envelope] if envelope is not None else [])


def rows_and_envelope(*rows):
    """(scored bytes, envelope object). Each row is a list of member lanes;
    a lane written `~lane` is a member carried from an earlier pass (in the
    row, absent from this pass's envelope `findings[]`)."""
    out, fresh = [], []
    for i, lanes in enumerate(rows):
        members = []
        for lane in lanes:
            agent = lane.lstrip("~")
            m = {"file": "a.py", "line": i + 1, "agent": agent,
                 "title": "t%d %s" % (i, agent)}
            members.append(m)
            if not lane.startswith("~"):
                fresh.append(dict(m))
        attribution = []
        for m in members:
            if m["agent"] not in attribution:
                attribution.append(m["agent"])
        out.append({"file": "a.py", "line": i + 1, "band": "warning",
                    "orchestrator_score": 85, "stable_hash": "h%d" % i,
                    "attribution": attribution, "members": members})
    scored_bytes = json.dumps({"scored_by_script": True, "findings": out,
                               "filtered": []}).encode("utf-8")
    envelope = {"command": "deep-review", "codex": {"status": "joined"},
                "carryforward": [], "findings": fresh}
    return scored_bytes, envelope


def scored(*rows):
    return rows_and_envelope(*rows)[0]


def score_pass2(fresh, carry_lanes=(CODEX,)):
    """Real score.py rows for a pass 2: one carried row (members of the
    given lanes at src/a.py:10, raised on pass 1 by score.py itself) plus
    the `fresh` findings of this pass. Returns (scored bytes, envelope)."""
    import score
    import test_score as ts
    base = {"command": "deep-review", "all_mode": False,
            "changed_line_ranges": {"src/a.py": [[1, 20]]},
            "reviewed_union": ["src/a.py"],
            "file_line_totals": {"src/a.py": 40},
            "codex": {"status": "joined"}}
    first = [ts.make_finding(id="p1-%d" % i, agent=lane,
                             category="adversarial" if lane == CODEX
                             else "bug", title="pass-1 %s" % lane)
             for i, lane in enumerate(carry_lanes)]
    row = score.run(dict(base, pass_number=1, carryforward=[],
                         findings=first))["findings"][0]
    row["canonical_line_content"] = "x = 1"
    envelope = dict(base, pass_number=2, carryforward=[row],
                    findings=list(fresh))
    result = score.run(json.loads(json.dumps(envelope)))
    return json.dumps(result).encode("utf-8"), envelope


def line_of(out):
    lines = out.splitlines()
    if len(lines) != 1 or not lines[0].startswith("CODEX_LINE="):
        raise AssertionError("want one CODEX_LINE= line, got %r" % out)
    return lines[0][len("CODEX_LINE="):]


def helper_problems(run):
    """Every way `run(argv, stdin) -> (rc, out, err)` departs from the
    pinned behaviour; [] when it holds. Shared by Helper and Mutants."""
    problems = []
    tmp = tempfile.mkdtemp(prefix="codex-line-env-")

    def env_path(envelope, name):
        path = os.path.join(tmp, name)
        with open(path, "w", encoding="utf-8") as fh:
            if isinstance(envelope, bytes):
                fh.write(envelope.decode("utf-8", "replace"))
            else:
                json.dump(envelope, fh)
        return path

    def joined(label, rows_env, want, mode="auto"):
        stdin, envelope = rows_env
        expect(label, argv("joined", mode=mode,
                           envelope=env_path(envelope, label + ".json")),
               stdin, want)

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

    joined("joined-both",
           rows_and_envelope(["bugs", CODEX], [CODEX, "security", "impact"]),
           "✓ Codex joined — 2 findings (2 cross-confirmed)")
    joined("joined-codex-only", rows_and_envelope([CODEX], ["bugs", CODEX]),
           "✓ Codex joined — 2 findings (1 cross-confirmed)")
    joined("joined-none", rows_and_envelope(),
           "✓ Codex joined — 0 findings (0 cross-confirmed)")
    joined("joined-others-ignored",
           rows_and_envelope(["bugs"], ["bugs", "security"], [CODEX]),
           "✓ Codex joined — 1 findings (0 cross-confirmed)")
    joined("joined-on-unchanged", rows_and_envelope(["bugs", CODEX]),
           "✓ Codex joined — 1 findings (1 cross-confirmed)", mode="on")
    # Carried Codex members never count (REV-678 item 1).
    joined("joined-carried-codex-only", rows_and_envelope(["~" + CODEX]),
           "✓ Codex joined — 0 findings (0 cross-confirmed)")
    joined("joined-carried-codex-fresh-bugs",
           rows_and_envelope(["bugs", "~" + CODEX]),
           "✓ Codex joined — 0 findings (0 cross-confirmed)")
    joined("joined-fresh-and-carried-codex",
           rows_and_envelope([CODEX, "~" + CODEX], ["~" + CODEX, "~bugs"]),
           "✓ Codex joined — 1 findings (0 cross-confirmed)")
    joined("joined-fresh-codex-carried-bugs",
           rows_and_envelope([CODEX, "~bugs"]),
           "✓ Codex joined — 1 findings (1 cross-confirmed)")
    joined("joined-row-without-members",
           (json.dumps({"findings": [{"attribution": [CODEX, "bugs"]}]})
            .encode("utf-8"), rows_and_envelope([CODEX])[1]),
           "✓ Codex joined — 0 findings (0 cross-confirmed)")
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
    refuse("joined-detail", argv("joined", "cap",
                                 envelope=env_path({"findings": []}, "d")),
           scored())
    good = env_path({"findings": []}, "good.json")
    refuse("joined-no-envelope", argv("joined"), scored())
    refuse("joined-envelope-missing-file",
           argv("joined", envelope=os.path.join(tmp, "absent.json")),
           scored())
    for name, body in (("env-not-json", b"{not json"), ("env-list", b"[]"),
                       ("env-findings-not-list", b'{"findings": {}}'),
                       ("env-findings-null", b'{"findings": null}')):
        refuse("joined-" + name,
               argv("joined", envelope=env_path(body, name)), scored())
    # The envelope inputs score.py accepts are accepted too (71-FIX9 IN-01):
    # no findings key reads as none; a non-object entry is skipped.
    for name, body in (("env-no-findings", b'{"carryforward": []}'),
                       ("env-odd-entry", b'{"findings": [1, "x"]}')):
        expect("joined-" + name,
               argv("joined", envelope=env_path(body, name)),
               scored(["bugs"]),
               "✓ Codex joined — 0 findings (0 cross-confirmed)")
    refuse("off-detail", argv("off", "x"))
    refuse("joined-not-json", argv("joined", envelope=good), b"{not json")
    refuse("joined-not-object", argv("joined", envelope=good), b"[]")
    refuse("joined-no-findings", argv("joined", envelope=good),
           b'{"scored_by_script": true}')
    refuse("joined-findings-not-list", argv("joined", envelope=good),
           b'{"findings": {}}')
    refuse("joined-row-not-object", argv("joined", envelope=good),
           b'{"findings": [1]}')
    refuse("joined-bad-utf8", argv("joined", envelope=good),
           b'{"findings": []}\xff')
    refuse("missing-arg", ["--command", "deep-review", "--outcome", "off"])
    shutil.rmtree(tmp, ignore_errors=True)
    return problems


class Helper(unittest.TestCase):

    def test_pinned_answers(self):
        self.assertEqual(helper_problems(run_helper), [])

    def test_session_x_rows(self):
        with open(X_SCORED, "rb") as fh:
            rows = fh.read()
        rc, out, err = run_helper(argv("joined", envelope=X_ENVELOPE), rows)
        self.assertEqual(rc, 0, err)
        self.assertEqual(line_of(out),
                         "✓ Codex joined — 2 findings (2 cross-confirmed)")

    def _pass2_line(self, fresh, carry_lanes=(CODEX,)):
        rows, envelope = score_pass2(fresh, carry_lanes)
        tmp = tempfile.mkdtemp(prefix="codex-line-p2-")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        path = os.path.join(tmp, "envelope.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(envelope, fh)
        rc, out, err = run_helper(argv("joined", envelope=path), rows)
        self.assertEqual(rc, 0, err)
        return line_of(out), json.loads(rows.decode("utf-8"))

    def test_pass2_carried_codex_row_counts_nothing(self):
        """71-FIX8-REVIEW.md WR-01, both reproduced cases, on rows the
        real score.py builds: the carried row keeps `codex-adversarial` in
        its attribution, and the line still says 0."""
        import test_score as ts
        for label, fresh in (
                ("no fresh findings", []),
                ("bugs re-reports the line",
                 [ts.make_finding(id="b-9", title="bug")])):
            with self.subTest(case=label):
                line, result = self._pass2_line(fresh)
                self.assertTrue(any(CODEX in r["attribution"]
                                    for r in result["findings"]), result)
                self.assertEqual(
                    line, "✓ Codex joined — 0 findings (0 cross-confirmed)")

    def _line(self, scored_obj, envelope):
        tmp = tempfile.mkdtemp(prefix="codex-line-id-")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        path = os.path.join(tmp, "envelope.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(envelope, fh)
        rc, out, err = run_helper(argv("joined", envelope=path),
                                  json.dumps(scored_obj).encode("utf-8"))
        self.assertEqual(rc, 0, err)
        return line_of(out)

    def test_needs_verification_codex_counts(self):
        """71-FIX9-REVIEW.md WR-02: score.py adds a field to a
        Needs-verification Codex record; it is still this pass's finding."""
        import score
        import test_score as ts
        nv = {"trigger": "when the cache is cold and two requests race",
              "path": "load_user -> cache.get -> db.fetch without lock",
              "consequence": "duplicate rows are written to the users table"}
        env = {"command": "deep-review", "all_mode": False,
               "changed_line_ranges": {"src/a.py": [[1, 40]]},
               "reviewed_union": ["src/a.py"],
               "file_line_totals": {"src/a.py": 40},
               "codex": {"status": "joined"}, "pass_number": 1,
               "carryforward": [],
               "findings": [ts.make_finding(id="c1", agent=CODEX,
                                            category="adversarial",
                                            title="race", line=12,
                                            needs_verification=nv)]}
        result = score.run(json.loads(json.dumps(env)))
        self.assertEqual(len(result["findings"]), 1, result)
        self.assertEqual(self._line(result, env),
                         "✓ Codex joined — 1 findings (0 cross-confirmed)")

    def test_pass2_reported_again_counts(self):
        """71-FIX9-REVIEW.md WR-01: on pass 2 the scorer keeps one copy of a
        re-reported finding (often the carried one); a Codex finding reported
        again at the same file, line and title is this pass's finding."""
        import score
        import test_score as ts
        base = {"command": "deep-review", "all_mode": False,
                "changed_line_ranges": {"src/a.py": [[1, 40]]},
                "reviewed_union": ["src/a.py"],
                "file_line_totals": {"src/a.py": 40},
                "codex": {"status": "joined"}}
        for bconf, cconf in ((100, 80), (80, 100)):
            b = ts.make_finding(id="b1", agent="bugs", title="bug t", line=10,
                                agent_confidence=bconf)
            c = ts.make_finding(id="c1", agent=CODEX, category="adversarial",
                                title="codex t", line=11,
                                agent_confidence=cconf)
            row = score.run(json.loads(json.dumps(dict(
                base, pass_number=1, carryforward=[],
                findings=[b, c]))))["findings"][0]
            row["canonical_line_content"] = "  x = 1"
            for mem in row["members"]:
                mem["canonical_line_content"] = "  x = 1"
            for label, fresh, want in (
                    ("both again", [dict(b), dict(c)], "1 findings (1"),
                    ("codex problem reworded",
                     [dict(b), dict(c, problem="zz")], "1 findings (1"),
                    ("nothing fresh", [], "0 findings (0"),
                    ("only bugs again", [dict(b)], "0 findings (0")):
                with self.subTest(order=(bconf, cconf), case=label):
                    env = dict(base, pass_number=2, carryforward=[row],
                               findings=fresh)
                    result = score.run(json.loads(json.dumps(env)))
                    self.assertEqual(
                        self._line(result, env),
                        "✓ Codex joined — %s cross-confirmed)" % want)

    def test_pass2_fresh_codex_counts(self):
        import test_score as ts
        line, _ = self._pass2_line([ts.make_finding(
            id="c-9", agent=CODEX, category="adversarial",
            title="codex again")])
        self.assertEqual(line,
                         "✓ Codex joined — 1 findings (0 cross-confirmed)")
        line, _ = self._pass2_line([ts.make_finding(
            id="c-9", agent=CODEX, category="adversarial",
            title="codex again")], carry_lanes=("bugs",))
        self.assertEqual(line,
                         "✓ Codex joined — 1 findings (1 cross-confirmed)")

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

    def test_whole_record_match_trips(self):
        """Back to the afb79956 exact-record match: WR-01/WR-02 cases trip."""
        mutant = self.source.replace(
            "return (ref[\"agent\"], ref[\"file\"], ref[\"line\"], "
            "ref[\"title\"])",
            "return json.dumps(ref, sort_keys=True)", 1)
        self.assertNotEqual(mutant, self.source)
        tmp = tempfile.mkdtemp(prefix="codex-line-mut-")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        import score
        import test_score as ts
        env = {"command": "deep-review", "all_mode": False,
               "changed_line_ranges": {"src/a.py": [[1, 40]]},
               "reviewed_union": ["src/a.py"],
               "file_line_totals": {"src/a.py": 40},
               "codex": {"status": "joined"}, "pass_number": 1,
               "carryforward": [],
               "findings": [ts.make_finding(
                   id="c1", agent=CODEX, category="adversarial", title="r",
                   line=12, needs_verification={
                       "trigger": "t when x", "path": "a -> b -> c",
                       "consequence": "rows are duplicated"})]}
        result = score.run(json.loads(json.dumps(env)))
        path = os.path.join(tmp, "e.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(env, fh)
        rc, out, err = run_helper(argv("joined", envelope=path),
                                  json.dumps(result).encode("utf-8"),
                                  source=mutant)
        self.assertEqual(rc, 0, err)
        self.assertNotEqual(line_of(out),
                            "✓ Codex joined — 1 findings (0 cross-confirmed)")

    def test_carried_member_counted_trips(self):
        self._trips("if not fresh_codex(row):", "if not row.get(\"members\"):")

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
        with open(X_ENVELOPE, encoding="utf-8") as fh:
            self.envelope_text = fh.read().rstrip("\n")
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
                         "FINDINGS_ENVELOPE_JSON": self.envelope_text,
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


def score_note_problems(score_text):
    """The step-5 Codex note must not claim the envelope block is the only
    Codex-specific input (the fence runs codex_line.py; IN-02)."""
    stale = "The one Codex-specific input is the envelope's `codex` block"
    return (["score prose still says %r" % stale] if stale in score_text
            else [])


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
    # Stale since the helper (71-FIX8-REVIEW.md IN-02, ruling REV-678).
    for stale in ("the spine prints the off outcome line itself",
                  "it does **NOT** edit that file",
                  "nothing else special-cases Codex"):
        if stale in collect_text:
            problems.append("collect prose still says %r" % stale)
    for needle in ("this pass's Codex findings",
                   "carried from an earlier pass"):
        if needle not in collect_text:
            problems.append("collect prose lacks %r" % needle)
    if "as the Codex outcome line at the end of Phase 3 instead" in spine_text:
        problems.append("spine still prints the off line by hand")
    if "codex_line.py" not in spine_text:
        problems.append("spine does not name codex_line.py")
    return problems


class Prose(unittest.TestCase):

    def test_fence_render_and_prose(self):
        self.assertEqual(fence_problems(tccv.read_rel(SCORE_MD)), [])
        self.assertEqual(score_note_problems(tccv.read_rel(SCORE_MD)), [])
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

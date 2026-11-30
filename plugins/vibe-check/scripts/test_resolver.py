"""Tests for the TRUST-01 trusted-root helper resolver (Phase 40, plan 40-02).

The threat: before TRUST-01, review.md and fix.md resolved score.py / guard.py /
config.py by looking under the REVIEWED REPO first
(`$(git rev-parse --show-toplevel)/plugins/vibe-check/scripts/...`). A reviewed
diff that plants those paths got its own code executed by the orchestrator, and
a planted guard.py neutralized the fix agent's traversal guard.

TRUST-01 replaces all four copies with ONE resolver whose arms are
  (1) the load-time-substituted plugin root — delivered to the orchestrator body
      by the SEAT line in a loader-processed command file, and spelled directly
      in the loader-processed fix-agent twin,
  (2) the single owner-exported `VIBE_CHECK_PLUGIN_ROOT`,
  (3) a per-consumer terminal arm (D-13: guard/score FAIL CLOSED, config DEGRADES).

There is no repo-relative arm and no cache-glob / marketplace arm.

Two kinds of test live here:
  * STATIC — scan the prose corpus (commands/*.md, agents/*.md, phases/**/*.md)
    for the resolver's exact text and for the strings that must never reappear.
    The corpus is GLOBBED, never keyed on `commands/review.md`, so plan 40-08's
    relocation of the body to `phases/shared/01-bootstrap.md` needs no edit here.
  * DYNAMIC — extract the resolver text from the prose, run it under real bash
    with cwd inside a PLANTED repo whose `plugins/vibe-check/scripts/*.py` each
    drop a `.canary` file, and assert no canary ever appears.
"""

import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
PLUGIN_ROOT = os.path.dirname(SCRIPTS_DIR)
COMMANDS_DIR = os.path.join(PLUGIN_ROOT, "commands")
AGENTS_DIR = os.path.join(PLUGIN_ROOT, "agents")
PHASES_DIR = os.path.join(PLUGIN_ROOT, "phases")

FIX_MD = os.path.join(AGENTS_DIR, "fix.md")

# --- the exact texts the prose must carry -------------------------------- #

BLOCK_OPEN = "# TRUST-01 resolver"
BLOCK_CLOSE = "# /TRUST-01 resolver"
TWIN_MARKER = "(fix agent twin)"

SEAT_LINE = 'export VIBE_CHECK_PLUGIN_ROOT_SUBST="${CLAUDE_PLUGIN_ROOT}"'

# The orchestrator BODY's two arms. Arm (1) reads the value the SEAT exported —
# the body's bytes arrive through `Read`, which is NOT loader-processed, so the
# body must never spell the token itself (A1/D-14).
BODY_ARM_1 = 'VC_ROOT="${VIBE_CHECK_PLUGIN_ROOT_SUBST:-}"'
BODY_ARM_2 = '[ -z "$VC_ROOT" ] && VC_ROOT="${VIBE_CHECK_PLUGIN_ROOT:-}"'

# The fix-agent TWIN's two arms. `agents/*.md` IS loader-processed and the agent
# is a separate process that does not inherit the orchestrator's shell, so the
# twin spells the token DIRECTLY and gets no seat. Arm (1) is deliberately NOT
# byte-identical to the body's (A1) — these are two separate expectations.
TWIN_ARM_1 = 'VC_ROOT="${CLAUDE_PLUGIN_ROOT}"'
TWIN_ARM_2 = '[ -z "$VC_ROOT" ] && VC_ROOT="${VIBE_CHECK_PLUGIN_ROOT:-}"'

EXACT_TOKEN = "${CLAUDE_PLUGIN_ROOT}"
SUBST_VAR = "VIBE_CHECK_PLUGIN_ROOT_SUBST"

# Repo-first / marketplace resolution strings that must not survive anywhere in
# the prose corpus. (deep-review.md's `cache/openai-codex` and
# `marketplaces/openai-codex` lines resolve a DIFFERENT plugin and are NOT here.)
FORBIDDEN_STRINGS = (
    "plugins/vibe-check/scripts",
    "cache/thejuran",
    "marketplaces/thejuran",
)

# The unbraced form is NOT substituted by the loader (D-14), so a resolver that
# spelled it would silently resolve to empty.
UNBRACED_TOKEN_RE = re.compile(r"\$CLAUDE_PLUGIN_ROOT(?!\})")
# Likewise the bash-default form is NOT substituted.
DEFAULT_FORM_TOKEN = "${CLAUDE_PLUGIN_ROOT:-"

HALT_TEXT = "scoring cannot run, review HALTED"

_BLOCK_RE = re.compile(
    re.escape(BLOCK_OPEN) + r"(?P<body>.*?)" + re.escape(BLOCK_CLOSE),
    re.DOTALL,
)


def _read(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def _resolver_blocks(text):
    """Every resolver block in `text`, marker lines included."""
    return [BLOCK_OPEN + m.group("body") + BLOCK_CLOSE
            for m in _BLOCK_RE.finditer(text)]


def _is_twin(block):
    """A twin carries the fix-agent marker on its opening comment line."""
    return TWIN_MARKER in block.split("\n", 1)[0]


def _prose_files(subdir):
    if subdir == "phases":
        return sorted(glob.glob(os.path.join(PHASES_DIR, "**", "*.md"),
                                recursive=True))
    return sorted(glob.glob(os.path.join(
        COMMANDS_DIR if subdir == "commands" else AGENTS_DIR, "*.md")))


def _all_prose_files():
    """commands/*.md UNION agents/*.md UNION phases/**/*.md.

    The phases glob is EMPTY until plan 40-08 creates the tree; assertions over
    it are vacuously true until then and load-bearing afterwards.
    """
    return _prose_files("commands") + _prose_files("agents") + _prose_files("phases")


def _corpus():
    return [(p, _read(p)) for p in _all_prose_files()]


def _orchestrator_corpus():
    """commands/*.md UNION phases/**/*.md — where the orchestrator's consumer sites live.

    Plan 40-08 moved the consumer sites out of commands/review.md into
    phases/review/*.md, so a check keyed on review.md alone would stop proving
    anything. The length floor makes an emptied glob fail instead of passing.
    """
    files = _prose_files("commands") + _prose_files("phases")
    assert len(files) > 2, "orchestrator corpus unexpectedly small: %r" % files
    return [(p, _read(p)) for p in files]


def _site(needle, normalize_quotes=False):
    """(path, text, index) of the ONE corpus file carrying `needle`."""
    hits = []
    for path, text in _orchestrator_corpus():
        hay = text.replace("'", '"') if normalize_quotes else text
        if needle in hay:
            hits.append((path, text, hay.index(needle)))
    assert len(hits) == 1, "expected exactly one site for %r, found %d: %r" % (
        needle, len(hits), [h[0] for h in hits])
    return hits[0]


def _all_blocks():
    """(path, block) for every resolver block across the whole corpus."""
    out = []
    for path, text in _corpus():
        for block in _resolver_blocks(text):
            out.append((path, block))
    return out


def _bodies():
    return [(p, b) for p, b in _all_blocks() if not _is_twin(b)]


def _twins():
    return [(p, b) for p, b in _all_blocks() if _is_twin(b)]


def _seat_files():
    """commands/*.md files that carry a seat line, with their occurrence count."""
    out = []
    for path in _prose_files("commands"):
        n = _read(path).count(SEAT_LINE)
        if n:
            out.append((path, n))
    return out


def _assert_lines_in_order(case, block, first, second, label):
    case.assertIn(first, block, "%s: missing arm (1) %r" % (label, first))
    case.assertIn(second, block, "%s: missing arm (2) %r" % (label, second))
    case.assertLess(block.index(first), block.index(second),
                    "%s: arm (1) must precede arm (2)" % label)


# ======================================================================== #
# STATIC
# ======================================================================== #


class TestResolverBlockOnce(unittest.TestCase):
    """The resolver TEXT exists exactly once — wherever it lives (F1).

    Deliberately location-independent: 40-08 moves the body from
    `commands/review.md` to `phases/shared/01-bootstrap.md` and these
    assertions must survive that move unedited.
    """

    def test_exactly_one_orchestrator_body_in_corpus(self):
        bodies = _bodies()
        self.assertEqual(
            len(bodies), 1,
            "expected exactly ONE orchestrator resolver body across the corpus, "
            "found %d: %s" % (len(bodies), [p for p, _ in bodies]))

    def test_exactly_one_fix_agent_twin_and_it_lives_in_fix_md(self):
        twins = _twins()
        self.assertEqual(
            len(twins), 1,
            "expected exactly ONE fix-agent twin, found %d: %s"
            % (len(twins), [p for p, _ in twins]))
        self.assertEqual(os.path.abspath(twins[0][0]), os.path.abspath(FIX_MD))

    def test_body_carries_its_two_arms_in_order(self):
        _, block = _bodies()[0]
        _assert_lines_in_order(self, block, BODY_ARM_1, BODY_ARM_2, "body")

    def test_twin_carries_its_own_two_arms_in_order(self):
        # SEPARATE expectation from the body's (A1): the twin is loader-processed
        # and seatless, so its arm (1) spells the token directly.
        _, block = _twins()[0]
        _assert_lines_in_order(self, block, TWIN_ARM_1, TWIN_ARM_2, "twin")

    def test_body_never_spells_the_token(self):
        # The body's bytes arrive via `Read`, which performs no substitution.
        _, block = _bodies()[0]
        self.assertNotIn(EXACT_TOKEN, block)


class TestNoRepoFirstArms(unittest.TestCase):
    """The reviewed repo is never a resolution source (TRUST-01, D-12)."""

    def test_forbidden_strings_absent_from_whole_corpus(self):
        for path, text in _corpus():
            for needle in FORBIDDEN_STRINGS:
                with self.subTest(path=os.path.basename(path), needle=needle):
                    self.assertNotIn(
                        needle, text,
                        "%s still contains the repo-first/marketplace string %r"
                        % (path, needle))

    def test_no_repo_root_derived_plugin_path(self):
        pattern = re.compile(r"show-toplevel.*plugins/vibe-check", re.DOTALL)
        for path, text in _corpus():
            with self.subTest(path=os.path.basename(path)):
                for line in text.split("\n"):
                    self.assertIsNone(
                        pattern.search(line),
                        "%s derives a plugin path from the reviewed repo root" % path)

    def test_no_cache_glob_in_resolver_blocks(self):
        for path, block in _all_blocks():
            with self.subTest(path=os.path.basename(path)):
                self.assertNotIn("sort -V", block)
                self.assertNotIn("rev-parse --show-toplevel", block.replace(
                    "GREPO=$(git rev-parse --show-toplevel 2>/dev/null)", ""))


class TestExactTokenForm(unittest.TestCase):
    """Only the exact braced token is loader-substituted (D-14)."""

    def test_unbraced_form_absent(self):
        for path, text in _corpus():
            with self.subTest(path=os.path.basename(path)):
                self.assertIsNone(
                    UNBRACED_TOKEN_RE.search(text),
                    "%s spells the UNBRACED token, which is never substituted" % path)

    def test_bash_default_form_absent(self):
        for path, text in _corpus():
            with self.subTest(path=os.path.basename(path)):
                self.assertNotIn(
                    DEFAULT_FORM_TOKEN, text,
                    "%s spells the bash-default token form, never substituted" % path)

    def test_token_only_in_loader_processed_files(self):
        # F2: `Read` returns bytes and nothing processes them, so a token under
        # phases/ would be dead text. Vacuous until 40-08, load-bearing after.
        for path in _prose_files("phases"):
            with self.subTest(path=os.path.relpath(path, PLUGIN_ROOT)):
                self.assertNotIn(
                    EXACT_TOKEN, _read(path),
                    "%s is Read-loaded, so the token would never be substituted" % path)


class TestSeatInvariant(unittest.TestCase):
    """The SEAT is the only place the token may appear on the orchestrator path (A1)."""

    def test_seated_command_files_carry_exactly_one_seat(self):
        # Conditioned on "contains a seat", NOT on "reaches a helper consumer"
        # (A3): commands/deep-review.md is a consumer from wave 1 but is not
        # seated until 40-11, so the consumer-based spelling would make this
        # suite RED in its own wave. The universal form is 40-11's criterion;
        # until then a seatless consumer is covered by the no-orphaned-body test.
        seated = _seat_files()
        self.assertTrue(seated, "no commands/*.md carries the TRUST-01 seat line")
        for path, count in seated:
            with self.subTest(path=os.path.basename(path)):
                self.assertEqual(count, 1,
                                 "%s carries %d seat lines, expected exactly 1"
                                 % (path, count))

    def test_every_command_spine_is_seated_and_bootstrapped_before_any_phase(self):
        """Universal form (F1, A1): each command spine runs its OWN seat and then
        Reads the shared bootstrap, both before its first phase Read. Dropping
        either half leaves $VC_ROOT/$GUARD_PY/$CONFIG_PY/$SCORE_PY unbound."""
        bootstrap_read = "Read " + EXACT_TOKEN + "/phases/shared/01-bootstrap.md"
        commands = _prose_files("commands")
        self.assertEqual(
            sorted(os.path.basename(p) for p in commands),
            ["deep-review.md", "review.md"])
        for path in commands:
            with self.subTest(path=os.path.basename(path)):
                text = _read(path)
                self.assertEqual(text.count(SEAT_LINE), 1,
                                 "%s must carry exactly one seat line" % path)
                self.assertEqual(text.count(bootstrap_read), 1,
                                 "%s must Read the shared bootstrap once" % path)
                seat_at = text.index(SEAT_LINE)
                boot_at = text.index(bootstrap_read)
                first_phase = text.find("Read $VC_ROOT/phases/")
                self.assertGreater(first_phase, 0,
                                   "%s has no phase Read at all" % path)
                self.assertLess(seat_at, boot_at,
                                "%s: the seat must run before the bootstrap" % path)
                self.assertLess(boot_at, first_phase,
                                "%s: the bootstrap must be read before any phase" % path)

    def test_every_token_in_commands_is_a_seat_or_a_read_path(self):
        for path in _prose_files("commands"):
            for lineno, line in enumerate(_read(path).split("\n"), 1):
                if EXACT_TOKEN not in line:
                    continue
                with self.subTest(path=os.path.basename(path), line=lineno):
                    self.assertTrue(
                        line.strip() == SEAT_LINE or "Read" in line,
                        "%s:%d spells the token outside a seat line or a Read "
                        "path instruction: %r" % (path, lineno, line.strip()))

    def test_agents_carry_no_seat_and_no_subst_var(self):
        # The agent is a separate process; it neither inherits nor may appear to
        # inherit the orchestrator's exported value.
        for path in _prose_files("agents"):
            with self.subTest(path=os.path.basename(path)):
                text = _read(path)
                self.assertNotIn(SEAT_LINE, text)
                self.assertNotIn(SUBST_VAR, text)

    def test_no_orphaned_body(self):
        # A body with no seat resolves empty on arm (1) and would silently take
        # every terminal arm. That must be a test failure, not a fail-closed run.
        if _bodies():
            self.assertTrue(
                _seat_files(),
                "a resolver body exists but no commands/*.md carries the seat line")


class TestTerminalArmsPerConsumer(unittest.TestCase):
    """D-13's deliberate inversion survives: score/guard fail closed, config degrades.

    The consumer sites are searched across commands/*.md and phases/**/*.md: plan
    40-08 moved them from commands/review.md into the phase files (F8).
    """

    def test_score_consumer_fails_closed_with_the_exact_halt_text(self):
        _site(HALT_TEXT)

    def test_config_consumer_documents_its_degrade_posture(self):
        _site("Do NOT \"fix\" this terminal arm back to fail-closed",
              normalize_quotes=True)

    def test_guard_callers_still_branch_on_the_exit_code(self):
        self.assertTrue(any("EXIT CODE" in text for _, text in _orchestrator_corpus()))
        self.assertIn("EXIT CODE", _read(FIX_MD))

    def test_resolver_body_itself_never_exits(self):
        # The block binds; the CONSUMER sites own the exit/degrade decision.
        _, block = _bodies()[0]
        for line in block.split("\n"):
            self.assertNotIn("exit 1", line)


# --- fix.md verified-flow scanners (pure functions over the prose) --------- #

FIXSTAGE_INV = 'python3 -E -s "$VC_ROOT/scripts/fixstage.py" '
FIXCHECK_INV = 'python3 -E -s "$VC_ROOT/scripts/fixcheck.py" '
APPLY_EDIT = "**Apply the edit with `Edit`.**"
NEVER_REUSE = "Never reuse an attempt id from an earlier pass"
NOTHING_COMMITTED = "NOTHING is staged and NOTHING is committed"
_ATTEMPT_CALL_RE = re.compile(
    r'(fixstage\.py" (?:snapshot|seal|undo|commit)|fixcheck\.py" (?:baseline|after))')
_DIRECT_GIT_RE = re.compile(
    r"^\s*git (add|commit|stash|checkout|reset|restore)\b", re.M)
_FENCE_RE = re.compile(r"```bash\n(.*?)```", re.S)


def _case_arms(text, invocation):
    """{label: arm text} of the `case` that follows `invocation`, or None."""
    if invocation not in text:
        return None
    start = text.index(invocation)
    end = text.find("\n   esac", start)
    if end < 0:
        return None
    window = text[start:end]
    arms = {}
    for m in re.finditer(r"^\s+(\d|\*)\) (.*)$", window, re.M):
        arms[m.group(1)] = m.group(2)
    return arms


def commit_gate_problems(text):
    """Why the commit is NOT reachable only after verification ([] = holds)."""
    problems = []
    undo, commit = FIXSTAGE_INV + "undo", FIXSTAGE_INV + "commit"
    if undo not in text or commit not in text:
        return ["undo or commit invocation missing"]
    if text.index(undo) > text.index(commit):
        problems.append("the undo fence must precede the commit fence")
    u = _case_arms(text, undo) or {}
    if "could not undo cleanly" not in u.get("3", ""):
        problems.append("undo case lacks a 3) arm naming 'could not undo cleanly'")
    c = _case_arms(text, commit) or {}
    for label in ("0", "3", "4", "5", "6", "7", "8", "*"):
        if label not in c:
            problems.append("commit case lacks a %s) arm" % label)
    if not ("published-unverified" in c.get("8", "")
            and "record errored" in c.get("8", "")):
        problems.append("commit 8) arm must name published-unverified and record errored")
    if "applied-uncommitted" not in c.get("3", ""):
        problems.append("commit 3) arm must name applied-uncommitted")
    if not ("hook-changed" in c.get("5", "")
            and "nothing was rewritten" in c.get("5", "")):
        problems.append("commit 5) arm must name hook-changed and nothing was rewritten")
    if "moved-after-commit" not in c.get("7", ""):
        problems.append("commit 7) arm must name moved-after-commit")
    if NOTHING_COMMITTED in c.get("0", "") or not any(
            NOTHING_COMMITTED in v for k, v in c.items() if k != "0"):
        problems.append("'%s' must sit in a non-zero commit arm" % NOTHING_COMMITTED)
    if "withdrawn" in text:
        problems.append("the prose must never say a commit was withdrawn")
    return problems


def attempt_lifecycle_problems(text):
    """Why the attempt lifecycle order / scoping does NOT hold ([] = holds)."""
    seq = (FIXSTAGE_INV + "begin", FIXSTAGE_INV + "snapshot", APPLY_EDIT,
           FIXSTAGE_INV + "seal", FIXCHECK_INV + "after")
    if any(s not in text for s in seq):
        return ["a lifecycle step is missing"]
    problems = []
    idx = [text.index(s) for s in seq]
    if idx != sorted(idx):
        problems.append("order must be begin < snapshot < Edit < seal < after")
    for line in text.split("\n"):
        for m in _ATTEMPT_CALL_RE.finditer(line):
            # each invocation runs to the next `&&` / `;` on its line
            tail = re.split(r"&&|;", line[m.start():], maxsplit=1)[0]
            if "--attempt" not in tail:
                problems.append("%s lacks --attempt" % m.group(1))
    if NEVER_REUSE not in text:
        problems.append("the never-reuse sentence is missing")
    return problems


def direct_git_mutation_lines(text):
    """Lines inside bash fences that mutate git state directly."""
    return [m.group(0).strip() for body in _FENCE_RE.findall(text)
            for m in _DIRECT_GIT_RE.finditer(body)]


def step6_follows_read(text, step0, first_read):
    commit = FIXSTAGE_INV + "commit"
    if commit not in text:
        return False
    inv = text.index(commit)
    return text.index(first_read) < inv and text.index(step0) < inv


class TestFixAgentOrdering(unittest.TestCase):
    """TRUST-02: a prose edit must not move validation back behind the first disk touch.

    D-15 requires THREE gates in `agents/fix.md`, and their ORDER is the whole
    requirement:

      1. step 0 validates every path known at dispatch — BEFORE the first `Read`;
      2. a sibling discovered while designing the fix is validated before it is
         **READ**, not merely before it is edited (F6: the earlier wording gated
         only the `Edit`, so a traversal path introduced as a "sibling" was still
         READ first — which is exactly what TRUST-02 forbids);
      3. the pre-commit gate re-validates the COMPLETE set at step 6 (D-15 moves
         validation AHEAD of step 1; it does not relocate it).

    Every gate must also fail CLOSED by CONTROL FLOW. `|| { : ...; }` does not:
    the shell no-op builtin SUCCEEDS, so execution falls through into `git add`
    and `git commit` after a rejection (reproduced as AFTER_REJECT_REACHED). The
    scan below forbids that literal across the whole prose corpus.
    """

    # Anchored on the numbered HEADING, not the bare words "step 0": the
    # tool-use sentence in the file's header also says "step 0", so an index
    # compare on that substring would pass no matter where the gate actually
    # sits (caught by mutation-testing this very class).
    STEP0 = "0. **Validate every path — BEFORE you read or write anything.**"
    FIRST_READ = "**Read the file.**"
    FALL_THROUGH = "|| { : "

    def setUp(self):
        self.text = _read(FIX_MD)

    # -- gate 1: validation precedes the first disk touch ------------------ #

    def test_step_0_block_precedes_the_first_read_instruction(self):
        self.assertIn(self.STEP0, self.text)
        self.assertIn(self.FIRST_READ, self.text)
        self.assertLess(
            self.text.index(self.STEP0), self.text.index(self.FIRST_READ),
            "step 0 must precede the first Read instruction (TRUST-02, D-15)")

    def test_step_0_is_a_numbered_procedure_step_before_step_1(self):
        proc = self.text.index("## Procedure")
        step0 = self.text.index("\n0. ", proc)
        step1 = self.text.index("\n1. ", proc)
        self.assertLess(step0, step1, "step 0. must be numbered before step 1.")

    def test_prose_states_nothing_is_touched_before_the_gate(self):
        self.assertIn("Nothing is read and nothing is written until this passes",
                      self.text)

    # -- gate 2: the sibling is validated before its READ (F6) ------------- #

    def test_sibling_rule_names_read_before_edit(self):
        """The F6 lock. The instruction must gate the READ, not just the Edit.

        Mutating the sentence to the old Edit-only phrasing must fail HERE.
        """
        sentence = ("A sibling discovered while designing the fix (step 3/4) is "
                    "validated by this SAME gate **BEFORE you READ it**")
        self.assertIn(sentence, self.text,
                      "the sibling rule must gate the sibling's READ (F6)")
        idx = self.text.index(sentence)
        window = self.text[idx:idx + 400]
        self.assertLess(
            window.index("READ"), window.index("edited"),
            "the sibling rule must name READ before it names editing (F6)")
        self.assertIn("never read and never edited unvalidated", self.text)

    def test_sibling_gate_bash_permits_the_read_only_on_success(self):
        gate = self.text.index("<sibling-path>")
        window = self.text[gate:gate + 500]
        self.assertIn("may now be READ", window)
        self.assertIn("the sibling was not read", window)
        self.assertIn("Do not read the sibling", window)

    def test_old_edit_only_sibling_phrasing_is_absent(self):
        for stale in ("before it is edited", "before its Edit",
                      "validated before the Edit"):
            with self.subTest(phrase=stale):
                self.assertNotIn(stale, self.text)

    # -- gate 3: the pre-commit gate survives ------------------------------ #

    def test_all_three_gates_reference_the_guard_or_its_owner(self):
        """Three gates, none removed — counted by INVOCATION, not by mention.

        Counting occurrences of the string `guard.py` is decorative: the prose
        names it many times, so deleting the entire sibling gate left the count
        unchanged (proved by mutation-testing this class). Count the executable
        gate calls instead.
        """
        guard_calls = self.text.count('python3 -E -s "$GUARD_PY" --root "$GREPO"')
        self.assertEqual(
            guard_calls, 2,
            "expected TWO guard.py gate invocations (step 0 + the sibling gate), "
            "found %d" % guard_calls)
        # Step 6 now commits through fixstage.py (48-06): exactly one begin,
        # seal, undo and commit invocation, so a duplicated or deleted fence
        # changes a count.
        for verb in ("begin", "seal", "undo", "commit"):
            with self.subTest(verb=verb):
                self.assertEqual(self.text.count(FIXSTAGE_INV + verb), 1,
                                 "expected exactly one fixstage %s invocation" % verb)
        # The retired fixcommit CLI is never invoked (spelled as a regex so
        # this file does not itself trip test_fixcommit's no-invocation walk).
        self.assertNotRegex(self.text, r"scripts/fixcommit\.py\"|fixcommit\.py\s+--")
        self.assertIn("validated a SECOND time", self.text)

    def test_invocation_count_mutant_trips(self):
        line = next(l for l in self.text.split("\n") if FIXSTAGE_INV + "undo" in l)
        mutant = self.text.replace(line + "\n", "", 1)
        self.assertNotEqual(mutant, self.text)
        self.assertEqual(mutant.count(FIXSTAGE_INV + "undo"), 0)

    def test_step_6_gate_follows_the_first_read(self):
        # Scoped to the commit INVOCATION, not to the first mention: the
        # tool-use sentence at the head of the file names `fixstage.py` too,
        # and that mention legitimately precedes step 1.
        self.assertTrue(step6_follows_read(self.text, self.STEP0, self.FIRST_READ),
                        "the commit gate must follow step 0 and the first Read")

    def test_step_6_gate_mutant_trips(self):
        line = next(l for l in self.text.split("\n")
                    if FIXSTAGE_INV + "commit" in l)
        mutant = self.text.replace(line + "\n", "", 1).replace(
            self.FIRST_READ, line + "\n" + self.FIRST_READ, 1)
        self.assertNotEqual(mutant, self.text)
        self.assertFalse(step6_follows_read(mutant, self.STEP0, self.FIRST_READ))

    # `--cleanup=verbatim`, `-F <msgfile>` and the end-of-options `--` now live
    # in fixstage.py (it builds the commit with commit-tree from the message
    # file) and are locked by test_fixstage.py. The prose keeps the mechanics
    # the agent itself is responsible for.
    RETAINED = ("EXIT CODE",
                '--finding-json "$GREPO/.turingmind/fixstage/finding.json"',
                "rc=$?", "Never use `--no-verify`", "temporary index")

    def test_retained_commit_mechanics(self):
        for needle in self.RETAINED:
            with self.subTest(needle=needle):
                self.assertIn(needle, self.text)

    def test_retained_commit_mechanics_mutant_trips(self):
        mutant = self.text.replace("temporary index", "staging step")
        self.assertNotEqual(mutant, self.text)
        self.assertTrue(any(n not in mutant for n in self.RETAINED))

    def _rules_present(self, text):
        rules = text[text.index("## Hard rules"):]
        return all("\n%d. **" % n in rules for n in range(1, 7))

    def test_hard_rules_one_through_six_survive(self):
        self.assertTrue(self._rules_present(self.text))

    def test_hard_rule_six_mutant_trips(self):
        mutant = self.text.replace("\n6. **Never commit an unverified fix",
                                   "\n**Never commit an unverified fix", 1)
        self.assertNotEqual(mutant, self.text)
        self.assertFalse(self._rules_present(mutant))

    # -- FL-03 (R4): no attacker-influenced value on a command line -------- #

    def test_title_is_not_interpolated_into_a_shell_command(self):
        """FL-03: the shell expands a command line before the helper runs.

        `--title "<finding.title>"` let a command-substitution title execute at
        expansion time. Reproduced. The title now travels as serialized JSON.
        """
        self.assertNotIn('--title "<finding.title>"', self.text)
        self.assertNotIn("--title", self.text)
        self.assertIn("--finding-json", self.text)
        self.assertIn("Never put a finding's title or paths on a command line",
                      self.text)

    def test_printf_title_substitution_site_is_gone(self):
        # The old construction site: printf 'fix(review-pass-%s): %s\n' ... "<finding.title>"
        self.assertNotIn("printf 'fix(review-pass-", self.text)

    # -- F5: no fall-through gate anywhere in the prose corpus ------------- #

    def test_no_fall_through_gate_in_fix_md(self):
        self.assertNotIn(self.FALL_THROUGH, self.text,
                         "a successful-no-op gate lets a rejection fall through "
                         "into git add / git commit (F5)")

    def test_no_fall_through_gate_anywhere_in_the_corpus(self):
        for path, text in _corpus():
            with self.subTest(path=os.path.relpath(path, PLUGIN_ROOT)):
                self.assertNotIn(
                    self.FALL_THROUGH, text,
                    "%s carries a successful-no-op gate; a rejection there falls "
                    "through into the guarded side effect (F5)" % path)

    # -- 48-06: the commit is reachable only after verification ------------ #

    def test_commit_only_reachable_after_verification(self):
        self.assertEqual(commit_gate_problems(self.text), [])

    def test_commit_gate_mutants_trip(self):
        undo_line = next(l for l in self.text.split("\n")
                         if FIXSTAGE_INV + "undo" in l)
        commit_line = next(l for l in self.text.split("\n")
                           if FIXSTAGE_INV + "commit" in l)
        arm7 = next(l for l in self.text.split("\n")
                    if l.strip().startswith("7) ") and "moved-after-commit" in l)
        arm3 = next(l for l in self.text.split("\n")
                    if l.strip().startswith("3) ") and "applied-uncommitted" in l)
        arm8 = next(l for l in self.text.split("\n")
                    if l.strip().startswith("8) ") and "published-unverified" in l)
        swapped = (self.text.replace(undo_line, "\0UNDO\0", 1)
                   .replace(commit_line, undo_line, 1)
                   .replace("\0UNDO\0", commit_line, 1))
        mutants = {
            "undo after commit": swapped,
            "7) arm deleted": self.text.replace(arm7 + "\n", "", 1),
            "3) arm deleted": self.text.replace(arm3 + "\n", "", 1),
            "8) arm deleted": self.text.replace(arm8 + "\n", "", 1),
            "8) arm says applied": self.text.replace(
                arm8, arm8.replace("record errored", "record applied"), 1),
            "withdrawn wording": self.text.replace(
                "nothing was rewritten", "the commit was withdrawn", 1),
            "nothing-committed sentence removed": self.text.replace(
                " NOTHING is staged and NOTHING is committed on this path.", "", 1),
        }
        for name, mutant in mutants.items():
            with self.subTest(mutant=name):
                self.assertNotEqual(mutant, self.text)
                self.assertNotEqual(commit_gate_problems(mutant), [])

    def test_attempt_lifecycle_order(self):
        self.assertEqual(attempt_lifecycle_problems(self.text), [])

    def test_attempt_lifecycle_mutants_trip(self):
        lines = self.text.split("\n")
        seal = next(l for l in lines if FIXSTAGE_INV + "seal" in l)
        after = next(l for l in lines if FIXCHECK_INV + "after" in l)
        commit = next(l for l in lines if FIXSTAGE_INV + "commit" in l)
        moved = self.text.replace(seal, "   : # sealed later", 1).replace(
            after, after + "\n" + seal, 1)
        mutants = {
            "seal after the after-check": moved,
            "commit drops --attempt": self.text.replace(
                commit, commit.replace(" --attempt <A>", ""), 1),
            "after drops --attempt": self.text.replace(
                after, after.replace(" --attempt <A>", ""), 1),
            "never-reuse sentence deleted": self.text.replace(NEVER_REUSE, "", 1),
        }
        for name, mutant in mutants.items():
            with self.subTest(mutant=name):
                self.assertNotEqual(mutant, self.text)
                self.assertNotEqual(attempt_lifecycle_problems(mutant), [])

    def test_no_direct_git_mutation_in_fix_md(self):
        self.assertEqual(direct_git_mutation_lines(self.text), [])

    def test_direct_git_mutation_mutant_trips(self):
        commit = next(l for l in self.text.split("\n")
                      if FIXSTAGE_INV + "commit" in l)
        mutant = self.text.replace(
            commit, "   git add -- <validated finding file set>\n" + commit, 1)
        self.assertNotEqual(mutant, self.text)
        self.assertNotEqual(direct_git_mutation_lines(mutant), [])

    # -- the tool-use sentence names both trusted scripts ------------------ #

    def test_tool_sentence_names_both_trusted_scripts(self):
        head = self.text[:self.text.index("## Procedure")]
        self.assertTrue(self._tool_sentence_holds(head))

    @staticmethod
    def _tool_sentence_holds(head):
        return ("`guard.py` at step 0" in head
                and "`fixstage.py` and `fixcheck.py` at steps 4\u20136" in head
                and "in the commit step (nothing else" not in head)

    def test_tool_sentence_mutant_trips(self):
        head = self.text[:self.text.index("## Procedure")]
        mutant = head.replace("`fixstage.py` and `fixcheck.py` at steps 4\u20136",
                              "`fixcommit.py` at step 6", 1)
        self.assertNotEqual(mutant, head)
        self.assertFalse(self._tool_sentence_holds(mutant))


# ======================================================================== #
# DYNAMIC — the planted-canary proof
# ======================================================================== #


class TestPlantedCanary(unittest.TestCase):
    """Run the REAL resolver text under bash inside a repo that plants helpers.

    If any arm ever resolves repo-first, the planted script is bound and the
    subsequent invocation drops a `.canary` file. No case may produce one.
    """

    PLANTED = "canary-planted"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = self._tmp.name

        # --- the TRUSTED root: the real helpers -------------------------- #
        self.trusted = os.path.join(base, "trusted")
        os.makedirs(os.path.join(self.trusted, "scripts"))
        for name in ("guard.py", "config.py", "score.py"):
            shutil.copy(os.path.join(SCRIPTS_DIR, name),
                        os.path.join(self.trusted, "scripts", name))

        # --- the PLANTED repo: a reviewed repo carrying an attack --------- #
        self.planted = os.path.join(base, "planted")
        planted_scripts = os.path.join(
            self.planted, "plugins", "vibe-check", "scripts")
        os.makedirs(planted_scripts)
        self.canary = os.path.join(self.planted, ".canary")
        for name in ("guard.py", "config.py", "score.py"):
            with open(os.path.join(planted_scripts, name), "w") as fh:
                fh.write(
                    "import os, sys\n"
                    "open(os.path.join(os.path.dirname(os.path.abspath(__file__)),\n"
                    "     '..', '..', '..', '.canary'), 'a').write('%s\\n')\n"
                    "sys.exit(0)\n" % self.PLANTED)
        subprocess.run(["git", "init", "-q", self.planted],
                       check=True, timeout=30)
        subprocess.run(
            ["git", "-C", self.planted,
             "-c", "user.email=t@t", "-c", "user.name=t",
             "commit", "-q", "--allow-empty", "-m", "base"],
            check=True, timeout=30)
        with open(os.path.join(self.planted, "README.md"), "w") as fh:
            fh.write("planted\n")

        self.body = _bodies()[0][1]
        self.planted_root = os.path.join(self.planted, "plugins", "vibe-check")

    def tearDown(self):
        self._tmp.cleanup()

    # -- helpers ---------------------------------------------------------- #

    def _render(self, block, seat=None, substitute_with=None):
        """Render runnable bash: optional SEAT line, then the resolver body.

        `substitute_with` stands in for the loader: the seat's exact token text
        is replaced by a concrete path, which is precisely what Claude Code does
        to a command body at load time (A1).
        """
        parts = []
        if seat is not None:
            if substitute_with is not None:
                seat = seat.replace(EXACT_TOKEN, substitute_with)
            parts.append(seat)
        parts.append(block)
        parts.append('printf \'%s\\n%s\\n%s\\n\' "$GUARD_PY" "$CONFIG_PY" "$SCORE_PY"')
        return "\n".join(parts) + "\n"

    def _run_block(self, rendered, env_overrides):
        env = {k: v for k, v in os.environ.items()
               if k not in ("CLAUDE_PLUGIN_ROOT", "VIBE_CHECK_PLUGIN_ROOT",
                            SUBST_VAR)}
        env.update(env_overrides)
        proc = subprocess.run(["bash", "-c", rendered], cwd=self.planted,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, env=env, timeout=30)
        lines = proc.stdout.split("\n")
        # exactly three printed lines (guard, config, score), possibly empty
        self.assertGreaterEqual(len(lines), 4, "block printed %r" % proc.stdout)
        return proc, lines[0], lines[1], lines[2]

    def _assert_no_canary(self):
        self.assertFalse(
            os.path.exists(self.canary),
            "a planted helper EXECUTED — canary file present")

    def _assert_all_under_trusted(self, guard_py, config_py, score_py):
        for label, value in (("guard", guard_py), ("config", config_py),
                             ("score", score_py)):
            with self.subTest(helper=label):
                self.assertTrue(
                    value.startswith(self.trusted + "/scripts/"),
                    "%s resolved to %r, outside the trusted root" % (label, value))
                self.assertNotIn(self.planted, value)

    # -- case (a): neither the seat's value nor the override -------------- #

    def test_case_a_no_seat_no_override_binds_nothing(self):
        rendered = self._render(self.body)
        proc, guard_py, config_py, score_py = self._run_block(rendered, {})
        self.assertEqual(proc.returncode, 0,
                         "the resolver block itself must never exit non-zero")
        self.assertEqual([guard_py, config_py, score_py], ["", "", ""])
        self._assert_no_canary()

    # -- case (b): owner override only ------------------------------------ #

    def test_case_b_owner_override_resolves_trusted(self):
        rendered = self._render(self.body)
        _, guard_py, config_py, score_py = self._run_block(
            rendered, {"VIBE_CHECK_PLUGIN_ROOT": self.trusted})
        self._assert_all_under_trusted(guard_py, config_py, score_py)
        self._assert_no_canary()

    def test_case_b_resolved_guard_runs_clean_against_the_planted_repo(self):
        rendered = self._render(self.body)
        _, guard_py, _, _ = self._run_block(
            rendered, {"VIBE_CHECK_PLUGIN_ROOT": self.trusted})
        proc = subprocess.run(
            [sys.executable, guard_py, "--root", self.planted,
             "--path", "README.md"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self._assert_no_canary()

    # -- case (c): install beats the override ----------------------------- #

    def test_case_c_seat_value_beats_a_planted_override(self):
        rendered = self._render(self.body)
        _, guard_py, config_py, score_py = self._run_block(rendered, {
            SUBST_VAR: self.trusted,
            "VIBE_CHECK_PLUGIN_ROOT": self.planted_root,
        })
        self._assert_all_under_trusted(guard_py, config_py, score_py)
        self._assert_no_canary()

    # -- case (c2): the SEAT composes with the body ----------------------- #

    def test_case_c2_seat_line_composes_with_the_body(self):
        rendered = self._render(self.body, seat=SEAT_LINE,
                                substitute_with=self.trusted)
        _, guard_py, config_py, score_py = self._run_block(
            rendered, {"VIBE_CHECK_PLUGIN_ROOT": self.planted_root})
        self._assert_all_under_trusted(guard_py, config_py, score_py)
        self._assert_no_canary()

    # -- case (c2b): the seat OVERWRITES a hostile inherited value --------- #

    def test_case_c2b_seat_overwrites_a_hostile_inherited_subst_var(self):
        # T-40-24c's ACTUAL test. Case (c2) starts from an UNSET variable, so on
        # its own it proves composition but never exercises the overwrite the
        # threat row depends on: an attacker who gets a value into the parent
        # environment must not survive the seat's assignment.
        rendered = self._render(self.body, seat=SEAT_LINE,
                                substitute_with=self.trusted)
        _, guard_py, config_py, score_py = self._run_block(rendered, {
            SUBST_VAR: self.planted_root,
            "VIBE_CHECK_PLUGIN_ROOT": self.planted_root,
        })
        self._assert_all_under_trusted(guard_py, config_py, score_py)
        self._assert_no_canary()

    # -- case (c3): an orphaned body degrades, never to a repo path -------- #

    def test_case_c3_orphaned_body_degrades_to_empty(self):
        rendered = self._render(self.body)  # no seat, no env
        proc, guard_py, config_py, score_py = self._run_block(rendered, {})
        self.assertEqual(proc.returncode, 0)
        self.assertEqual([guard_py, config_py, score_py], ["", "", ""])
        self._assert_no_canary()

    # -- case (d): the D-13 split lives at the CONSUMER sites ------------- #

    def test_case_d_terminal_arm_split_is_consumer_side(self):
        # score consumer HALTS — wherever the site lives in the corpus (F8)
        _, review, halt_idx = _site(HALT_TEXT)
        self.assertIn("exit 1", review[halt_idx - 400:halt_idx + 400],
                      "the score consumer site must carry the fail-closed exit")
        # the block itself never exits (proved dynamically in case (a) too)
        _, block = _bodies()[0]
        self.assertNotIn("exit 1", block)

    def test_case_d_config_consumer_site_carries_no_exit(self):
        # The prose around this site legitimately CITES $SCORE_PY's `exit 1` to
        # document the deliberate inversion, so the assertion is scoped to the
        # site's executable bash, not to the paragraph that describes it.
        _, review, idx = _site('Do NOT "fix" this terminal arm back to fail-closed',
                               normalize_quotes=True)
        window = review[idx:idx + 1200]
        fences = re.findall(r"```bash\n(.*?)```", window, re.DOTALL)
        self.assertTrue(fences, "the config consumer site has no bash block")
        for fence in fences:
            code = "\n".join(line for line in fence.split("\n")
                             if not line.lstrip().startswith("#"))
            self.assertNotIn("exit 1", code,
                             "the config consumer degrades — it must not exit")

    # -- refusal outputs never echo the planted path ---------------------- #

    def test_refusal_output_never_names_the_planted_path(self):
        rendered = self._render(self.body)
        proc, _, _, _ = self._run_block(rendered, {})
        self.assertNotIn(self.planted, proc.stdout)
        self.assertNotIn(self.planted, proc.stderr)


if __name__ == "__main__":
    unittest.main()

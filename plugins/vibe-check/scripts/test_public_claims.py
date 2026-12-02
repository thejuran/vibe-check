"""Public claims in shipped text: no dollar figures, no price anchors.

The cost figures the plugin used to print (a dollar bracket in the `--all`
estimate, a "typical pass" range in `/review`, a "typical deep pass" range
and per-token prices in `/deep-review`) were estimates that cannot be
recalculated from current models, current pricing and documented usage
assumptions. They are gone; these locks keep them gone.

THE COST-CLAIM LOCK. `shipped_text_files()` lists every `.md` and `.txt`
file Claude reads at run time (`commands/`, `phases/`, `agents/`,
`templates/`) plus `docs/architecture.md`. Historical records
(`docs/efficacy/`, `docs/design/`) and the scripts are not shipped
instruction text and are never listed. `dollar_claim_problems` reports one
problem per line holding a money claim: `$` followed by a digit (except the
shell and SQL positionals in `POSITIONAL_ALLOW`), `~$`, the token `MTok`,
a dollar-bracket placeholder (`$lo`, `$hi`, `${{lo}}`, `${{hi}}`), or the
phrases "per MTok", "price anchor", "cost anchor", "cost bracket".

THE ESTIMATE-GATE LOCK. `estimate_gate_problems` keeps the `--all` gate's
approval content whole after the cost line left: dispatch counts, the upper
bound, the time band, the caveat sentence, the question template, the four
options and the single non-interactive stop sentence.

THE COST-NOTE LOCK. `cost_note_problems` keeps the `/deep-review` Cost note
saying that nothing there is measured, that cost depends on the user's plan
or API pricing, and that Codex usage is excluded and subject to the user's
plan or billing arrangement.

THE README CLAIMS LOCK. `readme_claim_problems` checks the root README's
public claims, one named clause per statement, each prefixed with its clause
id: the v2.11 result keeps both catch readings (15/15 and the stricter
12/15), its MISS verdict attributed to false alarms and its link to the
results record; the "not B3-measured" statements stay; the size paragraph
carries the disclaimer that bytes and steps are not token usage or billing;
no dollar figure appears; the usage paragraph says nothing is measured and
that Codex usage is excluded and billed under the user's own arrangement; the
Codex lane is called "Codex (configured default)" with no fixed model name
and its outcome summary lists a failed pass; and from the Quick Start heading
down, Claude models are named by family, not by version. Historical
measured-run records above the Quick Start heading keep their wording.
"""

import os
import re
import unittest

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
PLUGIN_ROOT = os.path.dirname(SCRIPTS_DIR)
REPO_ROOT = os.path.dirname(os.path.dirname(PLUGIN_ROOT))

SHIPPED_DIRS = ("commands", "phases", "agents", "templates")
SHIPPED_EXTRA = ("docs/architecture.md",)
SHIPPED_EXTS = (".md", ".txt")

# The four files that held a money claim before the cleanup; the listing
# must always include them.
KNOWN_MONEY_FILES = (
    "phases/review/03-estimate-gate.md",
    "phases/review/20-dispatch.md",
    "commands/deep-review.md",
    "docs/architecture.md",
)

ESTIMATE_GATE_REL = "phases/review/03-estimate-gate.md"
DEEP_REVIEW_REL = "commands/deep-review.md"

# Legitimate `$<digit>` positionals in shipped text: (file, exact fragment of
# the line). A `$<digit>` anywhere else is a money claim.
POSITIONAL_ALLOW = (
    ("phases/deep-review/30-codex-collect.md",
     "sh -c 'until [ -e \"$1\" ]; do sleep 2; done'"),
    ("agents/security.md",
     "use a bound parameter ($1) and pass email in the values array"),
    # The root README's sample output shows a parameterized SQL query.
    ("README.md",
     "+ const query = `SELECT * FROM users WHERE email = $1`;"),
)

DOLLAR_DIGIT = re.compile(r"\$\d")
MONEY_PATTERNS = (
    ("tilde-dollar", re.compile(r"~\$")),
    ("MTok", re.compile(r"MTok")),
    ("dollar-bracket placeholder",
     re.compile(r"\$(lo|hi)\b|\$\{\{\s*(lo|hi)\s*\}\}")),
    ("price phrase",
     re.compile(r"per MTok|price anchor|cost anchor|cost bracket",
                re.IGNORECASE)),
)

CAVEAT_SENTENCE = (
    "Estimate, not a quote — actual usage depends on file contents, how many "
    "agents triage skips, and your plan or API pricing. Dispatch counts are "
    "exact; the time figure is a band."
)
QUESTION_TEMPLATE = (
    "About to review {{T}} files in {{N}} chunks (~{{floor}}–{{max}} "
    "agents/chunk, ~{{lo_dispatch}}–{{hi_dispatch}} dispatches, "
    "~{{time band}}; {{$SELECTION_SKIPPED_COUNT}} skipped at selection). "
    "How do you want to proceed?"
)
NONINTERACTIVE_SENTENCE = (
    "Non-interactive mode — the estimate gate cannot prompt for approval. "
    "Re-run interactively to choose Run full / Cap, or (future) pass an "
    "explicit scope/cap flag. Nothing was dispatched."
)
GATE_REQUIRED = (
    "Estimated dispatches",
    "Upper bound",
    "Approx time",
    CAVEAT_SENTENCE,
    QUESTION_TEMPLATE,
    "**Run full**",
    "**Narrow scope**",
    "**Cap at top-K chunks**",
    "**Cancel**",
)
GATE_FORBIDDEN = ("Rough cost", "dollar")

CODEX_BILLING = "excluded and subject to the user's plan or billing arrangement"
COST_NOTE_HEADING = "## Cost note"


ROOT_README_REL = "README.md"
ROOT_README = os.path.join(REPO_ROOT, ROOT_README_REL)


def read_rel(rel):
    with open(os.path.join(PLUGIN_ROOT, rel), encoding="utf-8") as f:
        return f.read()


def read_allow_source(rel):
    """`POSITIONAL_ALLOW` entries name plugin files, except the root README."""
    if rel == ROOT_README_REL:
        with open(ROOT_README, encoding="utf-8") as f:
            return f.read()
    return read_rel(rel)


def shipped_text_files(root=PLUGIN_ROOT):
    """Relative paths of every shipped instruction file, sorted."""
    out = []
    for top in SHIPPED_DIRS:
        base = os.path.join(root, top)
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            for name in filenames:
                if name.endswith(SHIPPED_EXTS):
                    full = os.path.join(dirpath, name)
                    out.append(os.path.relpath(full, root).replace(os.sep, "/"))
    for rel in SHIPPED_EXTRA:
        if os.path.isfile(os.path.join(root, rel)):
            out.append(rel)
    return sorted(out)


def listing_floor_problems(listing, direct_count):
    """Problems if `listing` is missing a known money file or is smaller than
    a direct count of the shipped folders."""
    problems = []
    for rel in KNOWN_MONEY_FILES:
        if rel not in listing:
            problems.append("listing misses %s" % rel)
    if len(listing) < direct_count:
        problems.append("listing holds %d files, direct count is %d"
                        % (len(listing), direct_count))
    for rel in listing:
        if rel.startswith(("docs/efficacy/", "docs/design/", "scripts/")):
            problems.append("listing includes non-shipped %s" % rel)
    return problems


def _allowed_positional(rel, line):
    return any(rel == f and frag in line for f, frag in POSITIONAL_ALLOW)


def dollar_claim_problems(rel, text):
    """One problem per line of `text` (file `rel`) holding a money claim."""
    problems = []
    for lineno, line in enumerate(text.splitlines(), 1):
        kinds = []
        if DOLLAR_DIGIT.search(line) and not _allowed_positional(rel, line):
            kinds.append("dollar amount")
        for name, pat in MONEY_PATTERNS:
            if pat.search(line):
                kinds.append(name)
        if kinds:
            problems.append("%s:%d: %s" % (rel, lineno, ", ".join(kinds)))
    return problems


def estimate_gate_problems(text):
    problems = []
    for needle in GATE_REQUIRED:
        if needle not in text:
            problems.append("gate missing %r" % needle[:60])
    for needle in GATE_FORBIDDEN:
        if needle in text:
            problems.append("gate holds %r" % needle)
    count = text.count(NONINTERACTIVE_SENTENCE)
    if count != 1:
        problems.append("non-interactive sentence occurs %d times" % count)
    return problems


def cost_note_body(text):
    start = text.find("\n" + COST_NOTE_HEADING + "\n")
    if start == -1:
        return None
    body = text[start + len(COST_NOTE_HEADING) + 2:]
    end = body.find("\n## ")
    return body if end == -1 else body[:end]


def cost_note_problems(text):
    body = cost_note_body(text)
    if body is None:
        return ["no %r heading" % COST_NOTE_HEADING]
    problems = []
    if "not a measurement" not in body and "not measured" not in body:
        problems.append("cost note does not say it is not a measurement")
    if "your plan or API pricing" not in body:
        problems.append("cost note does not name your plan or API pricing")
    if CODEX_BILLING not in body:
        problems.append("cost note lacks the Codex billing phrase")
    problems.extend(dollar_claim_problems(DEEP_REVIEW_REL, body))
    return problems


def _direct_count():
    n = 0
    for top in SHIPPED_DIRS:
        for _, _, filenames in os.walk(os.path.join(PLUGIN_ROOT, top)):
            n += sum(1 for name in filenames if name.endswith(SHIPPED_EXTS))
    return n + len(SHIPPED_EXTRA)


# A shipped file that holds no money claim, used as the mutant base.
CLEAN_BASE_REL = "commands/review.md"


class TestShippedListing(unittest.TestCase):
    def test_listing_floor(self):
        listing = shipped_text_files()
        self.assertEqual(listing_floor_problems(listing, _direct_count()), [])

    def test_listing_floor_trips_when_a_known_file_is_dropped(self):
        listing = shipped_text_files()
        shrunk = [r for r in listing if r != DEEP_REVIEW_REL]
        self.assertNotEqual(shrunk, listing)
        problems = listing_floor_problems(shrunk, _direct_count())
        self.assertIn("listing misses %s" % DEEP_REVIEW_REL, problems)

    def test_listing_floor_trips_on_a_historical_record(self):
        listing = shipped_text_files() + ["docs/efficacy/ledger.md"]
        self.assertIn("listing includes non-shipped docs/efficacy/ledger.md",
                      listing_floor_problems(listing, _direct_count()))


class TestShippedText(unittest.TestCase):
    def test_no_money_claims(self):
        problems = []
        for rel in shipped_text_files():
            problems.extend(dollar_claim_problems(rel, read_rel(rel)))
        self.assertEqual(problems, [])

    def test_clean_base_is_clean(self):
        self.assertEqual(
            dollar_claim_problems(CLEAN_BASE_REL, read_rel(CLEAN_BASE_REL)), [])


class TestMoneyMutants(unittest.TestCase):
    MUTANTS = (
        "Typical pass ~$2–5.",
        "A pass costs about $0.25.",
        "Opus is $5/$25 per MTok.",
        "rough cost ~${{lo}}–${{hi}}",
        "pass a bound parameter ($1) here",
    )

    def test_each_mutant_is_reported(self):
        base = read_rel(CLEAN_BASE_REL)
        for added in self.MUTANTS:
            mutant = base + "\n" + added + "\n"
            with self.subTest(mutant=added):
                self.assertNotEqual(mutant, base)
                self.assertNotEqual(
                    dollar_claim_problems(CLEAN_BASE_REL, mutant), [])

    def test_allowed_positional_moved_to_another_file_is_reported(self):
        for rel, frag in POSITIONAL_ALLOW:
            with self.subTest(rel=rel):
                self.assertNotEqual(
                    dollar_claim_problems(CLEAN_BASE_REL, frag), [])


class TestPositionalAllowControl(unittest.TestCase):
    def test_allow_listed_positionals_exist_and_are_not_reported(self):
        for rel, frag in POSITIONAL_ALLOW:
            text = read_allow_source(rel)
            lines = [ln for ln in text.splitlines() if frag in ln]
            with self.subTest(rel=rel):
                self.assertEqual(len(lines), 1)
                self.assertEqual(dollar_claim_problems(rel, lines[0]), [])


class TestEstimateGate(unittest.TestCase):
    def test_live_gate(self):
        self.assertEqual(estimate_gate_problems(read_rel(ESTIMATE_GATE_REL)),
                         [])

    def _mutant(self, old, new):
        text = read_rel(ESTIMATE_GATE_REL)
        self.assertIn(old, text)
        mutant = text.replace(old, new)
        self.assertNotEqual(mutant, text)
        return mutant

    def test_time_band_removed(self):
        text = read_rel(ESTIMATE_GATE_REL)
        mutant = "\n".join(ln for ln in text.splitlines()
                           if "Approx time" not in ln)
        self.assertNotEqual(mutant, text)
        self.assertNotEqual(estimate_gate_problems(mutant), [])

    def test_upper_bound_removed(self):
        mutant = self._mutant("Upper bound", "Ceiling")
        self.assertNotEqual(estimate_gate_problems(mutant), [])

    def test_rough_cost_restored(self):
        text = read_rel(ESTIMATE_GATE_REL)
        mutant = text + "\n> Rough cost: **~$2–$6**.\n"
        self.assertNotEqual(mutant, text)
        self.assertNotEqual(estimate_gate_problems(mutant), [])

    def test_noninteractive_sentence_duplicated(self):
        text = read_rel(ESTIMATE_GATE_REL)
        mutant = text + "\n" + NONINTERACTIVE_SENTENCE + "\n"
        self.assertNotEqual(mutant, text)
        self.assertNotEqual(estimate_gate_problems(mutant), [])


class TestCostNote(unittest.TestCase):
    def test_live_cost_note(self):
        self.assertEqual(cost_note_problems(read_rel(DEEP_REVIEW_REL)), [])

    def test_billing_phrase_removed(self):
        text = read_rel(DEEP_REVIEW_REL)
        self.assertTrue(CODEX_BILLING in text, "live text lacks the phrase")
        mutant = text.replace(CODEX_BILLING, "billed separately")
        self.assertNotEqual(mutant, text)
        self.assertNotEqual(cost_note_problems(mutant), [])


# ---------------------------------------------------------------------------
# Root README claims
# ---------------------------------------------------------------------------

V211_LEAD = "**v2.11 (previous release"
V211_MISS_FRAGMENT = "received a MISS verdict due to false alarms"
V211_LINK = "(plugins/vibe-check/docs/efficacy/RESULTS-v2.11.md)"
NOT_MEASURED_LEAD = "**Release not B3-measured.**"
V215_LEAD = "**v2.15.0 (previous release)"
V215_NO_NUMBERS = "no v2.15 false-alarm or catch numbers"
# Release 2.16.0 (71-06): the one `(this release)` lead, and its not-measured
# statement inside the known-limits block.
V216_LEAD = "**v2.16.0 (this release)"
V216_LIMITS_LEAD = "**Known limits in 2.16.0**"
V216_NOT_MEASURED = "2.16.0 was not B3- or holdout-measured"
THIS_RELEASE = "(this release)"
SIZE_LEAD = "**What changed in size**"
SIZE_DISCLAIMER = (
    "These figures measure instruction-text size and step counts, not actual "
    "token usage or billing.",
    "Smaller numbers do not guarantee lower costs.",
)
USAGE_LEAD = "**What drives usage"
RUNS_WHERE_LEAD = "**What runs where.**"
CODEX_ROW_LEAD = "| `[noise].codex`"
CODEX_TREE_MARK = "codex-adversarial.md"
CODEX_LABEL = "Codex (configured default)"
GPT_NAME = re.compile(r"GPT-\d")
QUICK_START_HEADING = "## 🚀 Quick Start"
VERSION_TOKENS = ("Sonnet 5", "Opus 5", "Haiku 4.5", "Fable 5.1")
# Exact sentences below the Quick Start heading that may keep a versioned
# model name: (sentence, reason). Only a record of what a past measured run
# used qualifies, never a statement of what runs today. Empty: the one such
# record (the v2.10 "What was measured" sentence) sits above Quick Start.
VERSION_ALLOW = ()


def read_root_readme():
    with open(ROOT_README, encoding="utf-8") as f:
        return f.read()


def readme_paragraph(text, start):
    """The paragraph whose first line begins with `start`, through the next
    blank line; None when no line begins with it."""
    if text.startswith(start):
        i = 0
    else:
        i = text.find("\n" + start)
        if i == -1:
            return None
        i += 1
    end = text.find("\n\n", i)
    return text[i:] if end == -1 else text[i:end]


def readme_line(text, start):
    """The single line beginning with `start`; None when there is none."""
    for line in text.splitlines():
        if line.startswith(start):
            return line
    return None


def readme_line_with(text, mark):
    for line in text.splitlines():
        if mark in line:
            return line
    return None


def _version_problems(text):
    i = text.find("\n" + QUICK_START_HEADING + "\n")
    if i == -1:
        return ["model-families: no %r heading" % QUICK_START_HEADING]
    first = text[:i + 1].count("\n") + 1
    problems = []
    for offset, line in enumerate(text[i + 1:].splitlines()):
        if any(s in line for s, _ in VERSION_ALLOW):
            continue
        for tok in VERSION_TOKENS:
            if tok in line:
                problems.append("model-families: line %d names %r"
                                % (first + offset, tok))
    return problems


def readme_claim_problems(text):
    """One problem per failed README clause, each prefixed `<clause-id>:`."""
    problems = []

    v211 = readme_paragraph(text, V211_LEAD)
    if v211 is None:
        problems.append("v211-both-readings: no v2.11 paragraph")
        problems.append("v211-miss-kept: no v2.11 paragraph")
        problems.append("v211-link-kept: no v2.11 paragraph")
    else:
        for needle in ("15/15", "12/15", "stricter reading"):
            if needle not in v211:
                problems.append("v211-both-readings: v2.11 paragraph lacks %r"
                                % needle)
        if V211_MISS_FRAGMENT not in v211:
            problems.append("v211-miss-kept: v2.11 paragraph lacks %r"
                            % V211_MISS_FRAGMENT)
        if V211_LINK not in v211:
            problems.append("v211-link-kept: v2.11 paragraph lacks the "
                            "RESULTS-v2.11 link")

    if readme_paragraph(text, NOT_MEASURED_LEAD) is None:
        problems.append("not-measured-kept: no %r paragraph" % NOT_MEASURED_LEAD)
    v215 = readme_paragraph(text, V215_LEAD)
    if v215 is None or V215_NO_NUMBERS not in v215:
        problems.append("not-measured-kept: v2.15.0 paragraph lacks %r"
                        % V215_NO_NUMBERS)
    limits = readme_paragraph(text, V216_LIMITS_LEAD)
    if limits is None or V216_NOT_MEASURED not in limits:
        problems.append("not-measured-kept: 2.16.0 known limits lack %r"
                        % V216_NOT_MEASURED)
    leads = [line for line in text.splitlines()
             if line.startswith("**") and THIS_RELEASE in line]
    if len(leads) != 1 or not leads[0].startswith(V216_LEAD) \
            or readme_paragraph(text, V216_LEAD) is None:
        problems.append("this-release-is-2.16.0: %d %r leads, want one "
                        "starting %r" % (len(leads), THIS_RELEASE, V216_LEAD))

    size = readme_paragraph(text, SIZE_LEAD)
    if size is None:
        problems.append("size-disclaimer: no size paragraph")
    else:
        for sentence in SIZE_DISCLAIMER:
            if sentence not in size:
                problems.append("size-disclaimer: size paragraph lacks %r"
                                % sentence[:50])

    for p in dollar_claim_problems(ROOT_README_REL, text):
        problems.append("no-money: " + p)

    if CODEX_BILLING not in text:
        problems.append("codex-billing: README lacks %r" % CODEX_BILLING)

    usage = readme_paragraph(text, USAGE_LEAD)
    if usage is None:
        problems.append("usage-not-measured: no %r paragraph" % USAGE_LEAD)
    else:
        for needle in ("not measured", "your plan or API pricing"):
            if needle not in usage:
                problems.append("usage-not-measured: usage paragraph lacks %r"
                                % needle)

    for m in GPT_NAME.finditer(text):
        line = text[:m.start()].count("\n") + 1
        problems.append("codex-label: line %d names a fixed GPT model" % line)
    places = (
        ("What runs where", readme_paragraph(text, RUNS_WHERE_LEAD)),
        ("[noise].codex row", readme_line(text, CODEX_ROW_LEAD)),
        ("file tree", readme_line_with(text, CODEX_TREE_MARK)),
    )
    for name, chunk in places:
        if chunk is None or CODEX_LABEL not in chunk:
            problems.append("codex-label: %s lacks %r" % (name, CODEX_LABEL))

    row = readme_line(text, CODEX_ROW_LEAD)
    if row is None:
        problems.append("codex-outcomes: no [noise].codex row")
    else:
        for needle in ("joined", "skipped: reason", "failed: reason"):
            if needle not in row:
                problems.append("codex-outcomes: [noise].codex row lacks %r"
                                % needle)

    problems.extend(_version_problems(text))
    return problems


def _clause_ids(problems):
    return {p.split(":", 1)[0] for p in problems}


def _replace_in_chunk(text, chunk, old, new, count=1):
    """`text` with the first `count` `old` inside `chunk` replaced."""
    if chunk is None:
        return text
    i = text.find(chunk)
    changed = chunk.replace(old, new, count) if count else chunk.replace(old, new)
    return text[:i] + changed + text[i + len(chunk):]


class TestReadmeClaims(unittest.TestCase):
    def setUp(self):
        self.text = read_root_readme()

    def assert_trips(self, mutant, clause):
        self.assertTrue(mutant != self.text, "mutant did not change the text")
        ids = _clause_ids(readme_claim_problems(mutant))
        self.assertTrue(clause in ids, "%s not reported; got %s"
                        % (clause, sorted(ids)))

    def test_live_readme_holds_every_claim(self):
        self.assertEqual(readme_claim_problems(self.text), [])

    def test_v211_second_reading_removed(self):
        para = readme_paragraph(self.text, V211_LEAD)
        self.assert_trips(_replace_in_chunk(self.text, para, "12/15", "", 0),
                          "v211-both-readings")

    def test_v211_miss_replaced_by_pass(self):
        para = readme_paragraph(self.text, V211_LEAD)
        self.assert_trips(_replace_in_chunk(self.text, para, "MISS", "PASS", 0),
                          "v211-miss-kept")

    def test_v211_false_alarm_attribution_removed(self):
        para = readme_paragraph(self.text, V211_LEAD)
        mutant = _replace_in_chunk(
            self.text, para, V211_MISS_FRAGMENT,
            V211_MISS_FRAGMENT.replace(" due to false alarms", ""))
        mutated_para = readme_paragraph(mutant, V211_LEAD)
        self.assertTrue("false alarms" in mutated_para)
        self.assert_trips(mutant, "v211-miss-kept")

    def test_v211_link_removed(self):
        para = readme_paragraph(self.text, V211_LEAD)
        self.assert_trips(_replace_in_chunk(self.text, para, V211_LINK, ""),
                          "v211-link-kept")

    def test_not_measured_paragraph_removed(self):
        para = readme_paragraph(self.text, NOT_MEASURED_LEAD)
        self.assertIsNotNone(para)
        self.assert_trips(self.text.replace(para + "\n\n", "", 1),
                          "not-measured-kept")

    def test_this_release_put_back_on_v215(self):
        self.assert_trips(
            self.text.replace(V215_LEAD, "**v2.15.0 " + THIS_RELEASE, 1),
            "this-release-is-2.16.0")

    def test_v216_not_measured_removed(self):
        para = readme_paragraph(self.text, V216_LIMITS_LEAD)
        self.assertIsNotNone(para)
        self.assert_trips(
            _replace_in_chunk(self.text, para, V216_NOT_MEASURED, "2.16.0"),
            "not-measured-kept")

    def test_v215_no_numbers_removed_under_new_label(self):
        para = readme_paragraph(self.text, V215_LEAD)
        self.assertIsNotNone(para)
        mutant = _replace_in_chunk(self.text, para, V215_NO_NUMBERS, "")
        self.assertIsNotNone(readme_paragraph(mutant, V216_LIMITS_LEAD))
        self.assert_trips(mutant, "not-measured-kept")

    def test_size_disclaimer_first_sentence_removed(self):
        para = readme_paragraph(self.text, SIZE_LEAD)
        self.assert_trips(
            _replace_in_chunk(self.text, para, " " + SIZE_DISCLAIMER[0], ""),
            "size-disclaimer")

    def test_size_disclaimer_weakened(self):
        para = readme_paragraph(self.text, SIZE_LEAD)
        self.assert_trips(
            _replace_in_chunk(self.text, para, "do not guarantee", "guarantee"),
            "size-disclaimer")

    def test_dollar_range_restored_in_usage_paragraph(self):
        para = readme_paragraph(self.text, USAGE_LEAD)
        self.assertIsNotNone(para)
        self.assert_trips(
            _replace_in_chunk(self.text, para, para,
                              para + " A typical pass is ~$2–5."),
            "no-money")

    def test_dollar_amount_added(self):
        self.assert_trips(self.text + "\nA pass costs about $0.25.\n",
                          "no-money")

    def test_codex_billing_removed(self):
        self.assert_trips(self.text.replace(CODEX_BILLING, "billed separately"),
                          "codex-billing")

    def test_usage_heading_renamed_back(self):
        self.assert_trips(
            self.text.replace(USAGE_LEAD, "**Rough cost", 1),
            "usage-not-measured")

    def test_fixed_codex_model_restored(self):
        places = (
            ("What runs where", readme_paragraph(self.text, RUNS_WHERE_LEAD)),
            ("[noise].codex row", readme_line(self.text, CODEX_ROW_LEAD)),
            ("file tree", readme_line_with(self.text, CODEX_TREE_MARK)),
        )
        for name, chunk in places:
            with self.subTest(place=name):
                self.assert_trips(
                    _replace_in_chunk(self.text, chunk, CODEX_LABEL,
                                      "Codex (GPT-5-codex)"),
                    "codex-label")

    def test_failed_outcome_removed(self):
        row = readme_line(self.text, CODEX_ROW_LEAD)
        self.assert_trips(
            _replace_in_chunk(self.text, row, "failed: reason / ", ""),
            "codex-outcomes")

    def test_version_names_restored(self):
        cases = (
            ("Sonnet 5 in What runs where",
             readme_paragraph(self.text, RUNS_WHERE_LEAD), "Sonnet", "Sonnet 5"),
            ("Opus 5 in the Configuration lead-in",
             readme_paragraph(self.text, "The plugin works out of the box"),
             "Opus", "Opus 5"),
            ("Fable 5.1 in the Top-tier agents row",
             readme_line(self.text, "| **Top-tier agents**"),
             "Fable", "Fable 5.1"),
            ("Haiku 4.5 in the /review paragraph",
             readme_paragraph(self.text, "`/review` never uses the top tier"),
             "Haiku", "Haiku 4.5"),
        )
        for name, chunk, old, new in cases:
            with self.subTest(case=name):
                self.assertIsNotNone(chunk)
                self.assert_trips(_replace_in_chunk(self.text, chunk, old, new),
                                  "model-families")

    def test_version_allow_entries_are_records_with_reasons(self):
        for sentence, reason in VERSION_ALLOW:
            with self.subTest(sentence=sentence[:40]):
                self.assertTrue(reason.strip())
                self.assertEqual(self.text.count(sentence), 1)


if __name__ == "__main__":
    unittest.main()

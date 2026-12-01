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

The root README's cost and claims paragraphs get their own checker in this
file in a later change.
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


def read_rel(rel):
    with open(os.path.join(PLUGIN_ROOT, rel), encoding="utf-8") as f:
        return f.read()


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
            text = read_rel(rel)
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


if __name__ == "__main__":
    unittest.main()

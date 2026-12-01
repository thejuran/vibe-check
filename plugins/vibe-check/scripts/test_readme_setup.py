"""The two READMEs: one shared setup section, a standalone plugin README, and
hook and Python statements that say no more than what was tested.

THE PARITY LOCK. `setup_block(text)` is the text between the heading line
`## Setup — required and optional` (level 2 or 3) and the next line that
starts with `#`. Both READMEs must hold the same block once, compared with
runs of whitespace collapsed (`parity_problems`). In the root README a
troubleshooting paragraph with the literal command name follows the block
under its own `#### Checking your Python version` heading, so the block ends
before it (`root_setup_boundary_problems`).

THE CONTENT LOCKS. `required_optional_problems` keeps Required before
Optional, with Python under Required and Codex and `gh` under Optional;
`prerequisite_problems` keeps every named prerequisite; `python_missing_
problems` keeps the accepted known limit for a missing Python 3 command under
Required; `tested_version_problems` ties the "Tested on Python X and Y"
sentence to the CI workflow's matrix and rejects a range claim.

THE PLUGIN README LOCK. `plugin_readme_problems` keeps the plugin-folder
README standalone: at least 40 prose words with code excluded, absolute https
links only, both commands, an install line, what it runs, sends and fetches,
the MIT license, no `python3` literal, no fixed model name, no dollar figure,
no range claim, and a hook statement qualified to a correctly installed
plugin.

THE HOOK WORDING LOCKS. `fail_closed_claim_problems` reports any text unit
that says the hook blocks without limiting that to when Python is available,
or that claims more than the four tested cases. `hook_doc_problems` ties the
root README's hook bullet to the live `hooks/hooks.json`: the message the
README describes must be the one that entry prints, and every case the README
names must be one the entry checks.

Every checker is pure and returns named problems; the live files yield `[]`;
every mutant first asserts that its text changed.
"""

import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_ROOT = os.path.dirname(os.path.dirname(PLUGIN_ROOT))
PLUGIN_README = os.path.join(PLUGIN_ROOT, "README.md")
ROOT_README = os.path.join(REPO_ROOT, "README.md")
WORKFLOW = os.path.join(REPO_ROOT, ".github", "workflows", "offline-suite.yml")
HOOKS_JSON = os.path.join(PLUGIN_ROOT, "hooks", "hooks.json")

SETUP_HEADING = re.compile(r"^#{2,3} Setup — required and optional$")
TROUBLESHOOT_HEADING = "#### Checking your Python version"
RUNS_HEADING = "## What it runs, sends and fetches"
LICENSE_HEADING = "## License"
HELPER_HEADING = (
    "**Also after 2.15.0 (not yet released) — helper and hook safety.**")
PACKAGING_HEADING = (
    "**Also after 2.15.0 (not yet released) — packaging and wording.**")

# The accepted known limit (D-14c): the shared block's wording (no literal
# command name, which the plugin README may not hold) and the owner's
# sentence with the literal, root README only.
PYTHON_MISSING_SENTENCE = (
    "If the Python 3 command is unavailable on your PATH, the safety hook "
    "cannot run and tool calls are not blocked.")
OWNER_PYTHON3_SENTENCE = (
    "If `python3` is unavailable on PATH, the safety hook cannot run and "
    "tool calls are not blocked.")

PREREQUISITE_TERMS = (
    "Python 3", "below 3.11", "`.vibe-check.toml`", "ignored", "notice",
    "codex@openai-codex", "signed in", "Node.js", "timeout", "gtimeout",
    "gh")
RANGE_WORDINGS = (
    "3.11 or later", "3.11+", "3.11 and later", "versions before 3.14")
TESTED_SENTENCE = re.compile(r"Tested on Python (\d+\.\d+) and (\d+\.\d+)")

BLOCKING_MARKERS = (
    "are blocked", "is blocked", "stay blocked", "still blocked", "blocks ",
    "blocked until", "fail closed", "fails closed", "fail-closed")
OVERCLAIM_MARKERS = (
    "corrupted", "invalid script", "in every case", "in all cases",
    "always block")

# The message a user sees when the hook's script is missing. Under the
# portal-compliant form the interpreter prints its own line; under the
# `sh -c` fallback the shell guard refuses first with its own line.
COMPLIANT_MISSING_FRAGMENT = "can't open file"
FALLBACK_MISSING_FRAGMENT = "is missing or empty"
REINSTALL_COMMANDS = (
    "claude plugin uninstall vibe-check@thejuran",
    "claude plugin install vibe-check@thejuran")
FOUR_CASE_TERMS = (
    "four tested cases", "missing", "empty (0-byte)", "directory",
    "plugin folder path is empty")

# The Phase 69 hook entry (db5bbb28): a regular-file test only, and a
# message that names only a missing script.
PHASE69_HOOKS_JSON = r'''{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash|Agent|Task|Write|Edit|MultiEdit|NotebookEdit|EnterWorktree|ExitWorktree",
        "hooks": [
          {
            "type": "command",
            "command": "sh",
            "args": ["-c", "[ -f \"$1\" ] || { printf '%s\\n' \"vibe-check: the git-safety hook script is missing ($1), so Bash, file-edit and agent calls are blocked. In a separate terminal run: claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran, then relaunch Claude Code.\" >&2; exit 2; }; exec python3 -E -s -X utf8 \"$1\" hook", "vibe-check-gitguard", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py"],
            "timeout": 10
          }
        ]
      }
    ]
  }
}
'''
# A portal-rule entry: the interpreter runs the script directly, with no
# shell guard and no reinstall sentence of its own.
COMPLIANT_HOOKS_JSON = r'''{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash|Agent|Task|Write|Edit|MultiEdit|NotebookEdit|EnterWorktree|ExitWorktree",
        "hooks": [
          {
            "type": "command",
            "command": "python3",
            "args": ["-E", "-s", "-X", "utf8", "${CLAUDE_PLUGIN_ROOT}/scripts/gitguard.py", "hook"],
            "timeout": 10
          }
        ]
      }
    ]
  }
}
'''


def _read(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def _collapse(text):
    return " ".join(text.split())


# --------------------------------------------------------------------------- #
# Text helpers.
# --------------------------------------------------------------------------- #
def _setup_heading_index(lines):
    hits = [i for i, line in enumerate(lines) if SETUP_HEADING.match(line)]
    return hits[0] if len(hits) == 1 else None


def setup_block(text):
    """The lines after the setup heading up to (not including) the next line
    that starts with `#`; empty if the heading is absent or repeated."""
    lines = text.split("\n")
    start = _setup_heading_index(lines)
    if start is None:
        return ""
    body = []
    for line in lines[start + 1:]:
        if line.startswith("#"):
            break
        body.append(line)
    return "\n".join(body)


def _setup_heading_line(text):
    lines = text.split("\n")
    start = _setup_heading_index(lines)
    return None if start is None else lines[start]


def section(text, heading):
    """The lines after the exact heading line up to the next `#`/`##`
    heading; empty if the heading is absent."""
    lines = text.split("\n")
    if heading not in lines:
        return ""
    body = []
    for line in lines[lines.index(heading) + 1:]:
        if re.match(r"#{1,2} ", line):
            break
        body.append(line)
    return "\n".join(body)


def bold_block(text, heading):
    """A root README release-note block: its bold heading through the line
    before the next blank line; empty if the heading is absent."""
    start = text.find(heading)
    if start < 0:
        return ""
    end = text.find("\n\n", start)
    return text[start:] if end < 0 else text[start:end]


def troubleshoot_paragraph(text):
    """The lines under `#### Checking your Python version` up to a `---`
    rule or the next heading."""
    lines = text.split("\n")
    if TROUBLESHOOT_HEADING not in lines:
        return ""
    body = []
    for line in lines[lines.index(TROUBLESHOOT_HEADING) + 1:]:
        if line.strip() == "---" or line.startswith("#"):
            break
        body.append(line)
    return "\n".join(body)


def text_units(text):
    """One unit per bullet (with its indented continuation lines) and per
    run of non-bullet lines, split at blank lines."""
    units = []
    for para in re.split(r"\n\s*\n", text):
        current, is_bullet = None, False
        for line in para.split("\n"):
            if not line.strip():
                continue
            if re.match(r"\s*[-*] ", line):
                if current is not None:
                    units.append(current)
                current, is_bullet = line.strip(), True
            elif current is not None and (not is_bullet
                                          or line.startswith(" ")):
                current += " " + line.strip()
            else:
                if current is not None:
                    units.append(current)
                current, is_bullet = line.strip(), False
        if current is not None:
            units.append(current)
    return units


def _sentences(text):
    return re.split(r"(?<=[.!?])\s+", _collapse(text))


def prose_word_count(text):
    """Words outside code: fenced blocks and inline code removed, link text
    kept and link targets dropped."""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’-]*", text))


def link_targets(text):
    return re.findall(r"\]\(([^)\s]*)", text)


def workflow_versions(workflow_text):
    """The matrix `python` list, read by regular expression over the lines
    with comments removed."""
    for raw in workflow_text.split("\n"):
        line = raw.split("#", 1)[0]
        m = re.match(r"\s*python:\s*\[(.*)\]\s*$", line)
        if m:
            return [a or b for a, b in
                    re.findall(r"'([^']*)'|\"([^\"]*)\"", m.group(1))]
    return []


# --------------------------------------------------------------------------- #
# Checkers.
# --------------------------------------------------------------------------- #
def parity_problems(sites):
    """`sites` is a list of (path, text)."""
    problems, blocks = [], []
    for path, text in sites:
        block = setup_block(text)
        if not block.strip():
            problems.append("%s has no setup section" % path)
        blocks.append(_collapse(block))
    if len(set(blocks)) > 1:
        problems.append("setup sections differ")
    return problems


def root_setup_boundary_problems(root_text):
    problems = []
    block = setup_block(root_text)
    if "python3" in block:
        problems.append("root setup section holds the literal python3")
    if any(line.strip() == "---" for line in block.split("\n")):
        problems.append("root setup section runs past its end")
    lines = root_text.split("\n")
    start = _setup_heading_index(lines)
    heads = [i for i, line in enumerate(lines) if line == TROUBLESHOOT_HEADING]
    owner = [i for i, line in enumerate(lines)
             if OWNER_PYTHON3_SENTENCE in _collapse(line)]
    if (len(heads) != 1 or start is None or not owner
            or not start < heads[0] < owner[0]):
        problems.append("troubleshooting heading missing or misplaced")
    return problems


def _required_optional_split(block):
    req, opt = block.find("**Required**"), block.find("**Optional**")
    return req, opt


def required_optional_problems(block):
    req, opt = _required_optional_split(block)
    if req < 0 or opt < 0 or not req < opt:
        return ["required and optional lead-ins missing or out of order"]
    problems = []
    py = block.find("A Python 3 interpreter")
    if not req < py < opt:
        problems.append("Python item not under Required")
    codex = block.find("Codex second opinion")
    if codex < opt:
        problems.append("Codex item not under Optional")
    gh = block.find("GitHub CLI (`gh`)")
    if gh < opt:
        problems.append("gh item not under Optional")
    return problems


def prerequisite_problems(block):
    return ["missing prerequisite term: %s" % term
            for term in PREREQUISITE_TERMS if term not in block]


def python_missing_problems(block):
    req, opt = _required_optional_split(block)
    if req < 0:
        return ["known limit for a missing Python command not stated"]
    required = block[req:opt] if opt > req else block[req:]
    if PYTHON_MISSING_SENTENCE not in _collapse(required):
        return ["known limit for a missing Python command not stated"]
    return []


def tested_version_problems(block, workflow_text):
    problems = []
    collapsed = _collapse(block)
    if re.search(r"\b3\.\d+\s*(\+|or later|and later)", collapsed) \
            or "versions before" in collapsed:
        problems.append("claims a range")
    m = TESTED_SENTENCE.search(collapsed)
    if not m:
        problems.append("tested-version sentence missing")
        return problems
    if list(m.groups()) != workflow_versions(workflow_text):
        problems.append("tested versions differ from the CI matrix")
    return problems


# The name starts with "test"; it is a checker, not a test case.
tested_version_problems.__test__ = False


def _range_problems(text):
    return ["claims a range: %s" % w for w in RANGE_WORDINGS if w in text]


def fail_closed_claim_problems(units):
    problems = []
    for unit in units:
        first = " ".join(unit.split()[:8])
        stripped = unit.replace("not blocked", "")
        if any(m in stripped for m in BLOCKING_MARKERS) \
                and "python is available" not in unit.lower():
            problems.append("unqualified fail-closed claim: %s" % first)
        lower = unit.lower()
        if any(m in lower for m in OVERCLAIM_MARKERS):
            problems.append("claims more than the four tested cases: %s"
                            % first)
    return problems


def plugin_readme_units(text):
    return text_units(section(text, RUNS_HEADING)) + text_units(
        setup_block(text))


def plugin_readme_problems(text):
    problems = []
    if prose_word_count(text) < 40:
        problems.append("fewer than 40 prose words")
    for target in link_targets(text):
        if not target.startswith("https://"):
            problems.append("relative or non-https link: %s" % target)
    for needed in ("/vibe-check:review", "/vibe-check:deep-review"):
        if needed not in text:
            problems.append("command not named: %s" % needed)
    if "MIT" not in section(text, LICENSE_HEADING):
        problems.append("license section missing")
    if "/plugin install vibe-check" not in text:
        problems.append("no marketplace install line")
    runs = section(text, RUNS_HEADING)
    if not runs.strip():
        problems.append("no section on what it runs, sends and fetches")
    else:
        for term in ("OpenAI", "gh"):
            if term not in runs:
                problems.append("runs/sends/fetches section omits %s" % term)
    if "python3" in text:
        problems.append("holds the literal python3")
    if re.search(r"GPT-\d", text):
        problems.append("names a fixed GPT model")
    if re.search(r"\$\d", text):
        problems.append("holds a dollar figure")
    problems.extend(_range_problems(text))
    for sentence in _sentences(text):
        if "never affects the main session" in sentence \
                and "installed correctly" not in sentence:
            problems.append(
                "unqualified claim that the hook never affects the main "
                "session")
    if "blocked until the plugin is reinstalled" not in _collapse(runs):
        problems.append("missing-script consequence not stated")
    problems.extend(fail_closed_claim_problems(plugin_readme_units(text)))
    return problems


def root_readme_problems(text):
    problems = []
    paras = [p for p in re.split(r"\n\s*\n", text)
             if "Drop a `.vibe-check.toml`" in p]
    if len(paras) != 1 or "on a supported Python" not in paras[0]:
        problems.append(".vibe-check.toml paragraph lacks the supported "
                        "Python qualifier")
    problems.extend(_range_problems(text))
    if text.count(PACKAGING_HEADING) != 1:
        problems.append("packaging-and-wording block missing or repeated")
    if "### Requirements" in text:
        problems.append("old Requirements section still present")
    if _collapse(text).count(OWNER_PYTHON3_SENTENCE) != 1:
        problems.append("known limit for missing python3 not stated")
    return problems


def root_readme_units(text):
    return (text_units(bold_block(text, HELPER_HEADING))
            + text_units(bold_block(text, PACKAGING_HEADING))
            + text_units(setup_block(text))
            + text_units(troubleshoot_paragraph(text)))


def _hook_bullet(block):
    for unit in text_units(block):
        if "reinstalled" in unit and "hook" in unit:
            return unit
    return ""


def hook_doc_problems(readme_text, hooks_json_text):
    problems = []
    block = bold_block(readme_text, HELPER_HEADING)
    bullet = _hook_bullet(block)
    shell_text = hooks_json_text.replace('\\"', '"')
    sh_form = "claude plugin install vibe-check@thejuran" in hooks_json_text
    if sh_form:
        if "interpreter's own line" in block \
                or COMPLIANT_MISSING_FRAGMENT in block:
            problems.append(
                "README describes a hook message the hook does not print")
        if FALLBACK_MISSING_FRAGMENT not in shell_text:
            problems.append(
                "hook refusal message does not cover the empty case")
        if '[ -f "$1" ]' not in shell_text or '[ -s "$1" ]' not in shell_text:
            problems.append(
                "README claims a case the hook entry does not check")
    elif COMPLIANT_MISSING_FRAGMENT not in block:
        problems.append("README does not describe the missing-script message")
    if not all(cmd in block for cmd in REINSTALL_COMMANDS):
        problems.append("reinstall steps missing")
    if not all(term in bullet for term in FOUR_CASE_TERMS):
        problems.append("README does not name the four tested cases")
    problems.extend(fail_closed_claim_problems(root_readme_units(readme_text)))
    return problems


# --------------------------------------------------------------------------- #
# Tests.
# --------------------------------------------------------------------------- #
def _replace_once(test, text, old, new):
    test.assertIn(old, text)
    mutated = text.replace(old, new, 1)
    test.assertNotEqual(mutated, text)
    return mutated


class _Live(unittest.TestCase):
    def plugin(self):
        return _read(PLUGIN_README)

    def root(self):
        return _read(ROOT_README)

    def workflow(self):
        return _read(WORKFLOW)

    def hooks(self):
        return _read(HOOKS_JSON)

    def sites(self):
        return [(PLUGIN_README, self.plugin()), (ROOT_README, self.root())]

    def blocks(self):
        return [(PLUGIN_README, setup_block(self.plugin())),
                (ROOT_README, setup_block(self.root()))]


class Parity(_Live):
    def test_live_setup_sections_are_identical(self):
        self.assertEqual(parity_problems(self.sites()), [])

    def _mutant_each_copy(self, mutate, expected):
        sites = self.sites()
        for index, (path, text) in enumerate(sites):
            with self.subTest(path=path):
                mutated = mutate(path, text)
                self.assertNotEqual(mutated, text)
                mutant_sites = list(sites)
                mutant_sites[index] = (path, mutated)
                self.assertIn(expected(path), parity_problems(mutant_sites))

    def test_block_deleted_mutant(self):
        def drop(path, text):
            heading = _setup_heading_line(text)
            self.assertIsNotNone(heading)
            return _replace_once(self, text,
                                 heading + "\n" + setup_block(text), "")
        self._mutant_each_copy(drop, lambda p: "%s has no setup section" % p)

    def test_one_word_changed_mutant(self):
        def reword(path, text):
            block = setup_block(text)
            self.assertIn("3.11", block)
            return _replace_once(self, text, block,
                                 block.replace("3.11", "3.12"))
        self._mutant_each_copy(reword, lambda p: "setup sections differ")

    def test_sentence_appended_mutant(self):
        def append(path, text):
            block = setup_block(text)
            self.assertTrue(block.strip())
            body = block.rstrip("\n")
            grown = (body + "\n- Also needs a spare monitor."
                     + block[len(body):])
            return _replace_once(self, text, block, grown)
        self._mutant_each_copy(append, lambda p: "setup sections differ")

    def test_appended_line_sits_directly_before_the_next_heading(self):
        for path, text, nxt in (
                (ROOT_README, self.root(), TROUBLESHOOT_HEADING),
                (PLUGIN_README, self.plugin(), RUNS_HEADING)):
            with self.subTest(path=path):
                lines = text.split("\n")
                start = _setup_heading_index(lines)
                self.assertIsNotNone(start)
                after = [line for line in lines[start + 1:]
                         if line.startswith("#")]
                self.assertEqual(after[0], nxt)


class RootBoundary(_Live):
    def test_live_root_setup_block_holds_no_python3_literal(self):
        text = self.root()
        self.assertEqual(root_setup_boundary_problems(text), [])
        self.assertNotIn("python3", setup_block(text))

    def test_root_heading_removed_mutant(self):
        text = self.root()
        mutated = _replace_once(self, text, TROUBLESHOOT_HEADING + "\n\n", "")
        problems = root_setup_boundary_problems(mutated)
        self.assertIn("root setup section holds the literal python3",
                      problems)
        self.assertIn("root setup section runs past its end", problems)
        self.assertIn("setup sections differ", parity_problems(
            [(PLUGIN_README, self.plugin()), (ROOT_README, mutated)]))


class RequiredOptional(_Live):
    def test_live_blocks_separate_required_from_optional(self):
        for path, block in self.blocks():
            with self.subTest(path=path):
                self.assertTrue(block.strip())
                self.assertEqual(required_optional_problems(block), [])

    def test_optional_lead_in_removed_mutant(self):
        for path, block in self.blocks():
            with self.subTest(path=path):
                mutated = _replace_once(self, block, "**Optional**", "")
                self.assertIn(
                    "required and optional lead-ins missing or out of order",
                    required_optional_problems(mutated))

    def test_codex_item_moved_above_optional_mutant(self):
        for path, block in self.blocks():
            with self.subTest(path=path):
                lines = block.split("\n")
                codex = [l for l in lines if "Codex second opinion" in l]
                self.assertEqual(len(codex), 1)
                rest = [l for l in lines if l != codex[0]]
                at = rest.index("**Optional**")
                mutated = "\n".join(rest[:at] + codex + rest[at:])
                self.assertNotEqual(mutated, block)
                self.assertIn("Codex item not under Optional",
                              required_optional_problems(mutated))


class Prerequisites(_Live):
    def test_live_blocks_name_every_prerequisite(self):
        for path, block in self.blocks():
            with self.subTest(path=path):
                self.assertTrue(block.strip())
                self.assertEqual(prerequisite_problems(block), [])

    def _each(self, old, new, expected):
        for path, block in self.blocks():
            with self.subTest(path=path):
                mutated = _replace_once(self, block, old, new)
                problems = prerequisite_problems(mutated)
                for term in expected:
                    self.assertIn("missing prerequisite term: %s" % term,
                                  problems)

    def test_python_fallback_sentence_removed_mutant(self):
        self._each(
            " Versions below 3.11 are not supported: there the "
            "`.vibe-check.toml` settings file is ignored, defaults apply, "
            "and each review shows a one-line notice.", "",
            ("below 3.11", "`.vibe-check.toml`", "ignored", "notice"))

    def test_node_removed_mutant(self):
        self._each("Node.js 18.18 or later, ", "", ("Node.js",))

    def test_watchdog_sentence_removed_mutant(self):
        self._each(
            ", and `timeout` or `gtimeout` from GNU coreutils for the "
            "300-second watchdog (on macOS: `brew install coreutils`)", "",
            ("timeout", "gtimeout"))


class PythonMissing(_Live):
    def test_python_missing_live_blocks_state_the_limit(self):
        for path, block in self.blocks():
            with self.subTest(path=path):
                self.assertTrue(block.strip())
                self.assertEqual(python_missing_problems(block), [])

    def _each(self, mutate):
        for path, block in self.blocks():
            with self.subTest(path=path):
                mutated = mutate(block)
                self.assertNotEqual(mutated, block)
                self.assertEqual(
                    python_missing_problems(mutated),
                    ["known limit for a missing Python command not stated"])

    def test_python_missing_sentence_removed_mutant(self):
        self._each(lambda b: _replace_once(
            self, b, " " + PYTHON_MISSING_SENTENCE, ""))

    def test_python_missing_not_blocked_flipped_mutant(self):
        self._each(lambda b: _replace_once(
            self, b, "tool calls are not blocked.", "tool calls are blocked."))

    def test_python_missing_moved_under_optional_mutant(self):
        def move(block):
            without = _replace_once(self, block,
                                    " " + PYTHON_MISSING_SENTENCE, "")
            return _replace_once(self, without, "**Optional**",
                                 "**Optional**\n- " + PYTHON_MISSING_SENTENCE)
        self._each(move)


class TestedVersions(_Live):
    def test_live_blocks_name_exactly_the_ci_matrix(self):
        workflow = self.workflow()
        self.assertEqual(workflow_versions(workflow), ["3.11", "3.14"])
        for path, block in self.blocks():
            with self.subTest(path=path):
                self.assertTrue(block.strip())
                self.assertEqual(tested_version_problems(block, workflow), [])

    def test_readme_names_another_version_mutant(self):
        for path, block in self.blocks():
            with self.subTest(path=path):
                mutated = _replace_once(self, block, "Python 3.11 and 3.14",
                                        "Python 3.12 and 3.14")
                self.assertIn("tested versions differ from the CI matrix",
                              tested_version_problems(mutated,
                                                      self.workflow()))

    def test_workflow_gains_a_version_mutant(self):
        workflow = self.workflow()
        mutated = _replace_once(self, workflow, "['3.11', '3.14']",
                                "['3.11', '3.13', '3.14']")
        for path, block in self.blocks():
            with self.subTest(path=path):
                self.assertTrue(block.strip())
                self.assertIn("tested versions differ from the CI matrix",
                              tested_version_problems(block, mutated))

    def test_range_claim_mutant(self):
        for path, block in self.blocks():
            with self.subTest(path=path):
                mutated = _replace_once(self, block,
                                        "Tested on Python 3.11 and 3.14",
                                        "Tested on Python 3.11 or later")
                self.assertIn("claims a range", tested_version_problems(
                    mutated, self.workflow()))


class PluginReadme(_Live):
    def test_live_plugin_readme_is_standalone(self):
        self.assertEqual(plugin_readme_problems(self.plugin()), [])

    def test_prose_word_count_is_exposed(self):
        self.assertGreaterEqual(prose_word_count(self.plugin()), 40)
        self.assertEqual(prose_word_count("one ```two three``` `four` "
                                          "[five](https://x.y/six)"), 2)

    def test_relative_link_mutant(self):
        text = self.plugin()
        mutated = _replace_once(self, text, "## License",
                                "See [the root](../../README.md).\n\n"
                                "## License")
        self.assertIn("relative or non-https link: ../../README.md",
                      plugin_readme_problems(mutated))

    def test_license_section_removed_mutant(self):
        text = self.plugin()
        body = section(text, LICENSE_HEADING)
        self.assertIn("MIT", body)
        mutated = _replace_once(self, text, LICENSE_HEADING + "\n" + body, "")
        self.assertIn("license section missing",
                      plugin_readme_problems(mutated))

    def test_command_name_removed_mutant(self):
        text = self.plugin()
        self.assertIn("/vibe-check:review", text)
        mutated = text.replace("/vibe-check:review", "/vibe-check:look")
        self.assertNotEqual(mutated, text)
        self.assertIn("command not named: /vibe-check:review",
                      plugin_readme_problems(mutated))

    def test_prose_cut_to_30_words_mutant(self):
        text = self.plugin()
        words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'’-]*", text)
        mutated = " ".join(words[:30])
        self.assertNotEqual(mutated, text)
        self.assertIn("fewer than 40 prose words",
                      plugin_readme_problems(mutated))

    def test_python3_added_mutant(self):
        text = self.plugin()
        mutated = text + "\nCheck with python3 first.\n"
        self.assertIn("holds the literal python3",
                      plugin_readme_problems(mutated))

    def test_range_wording_mutants(self):
        text = self.plugin()
        for wording in RANGE_WORDINGS:
            with self.subTest(wording=wording):
                mutated = _replace_once(self, text,
                                        "Tested on Python 3.11 and 3.14",
                                        "Tested on Python " + wording)
                self.assertIn("claims a range: %s" % wording,
                              plugin_readme_problems(mutated))

    def test_unqualified_never_affects_mutant(self):
        text = self.plugin()
        mutated = _replace_once(self, text,
                                "When the plugin is installed correctly ", "")
        self.assertIn(
            "unqualified claim that the hook never affects the main session",
            plugin_readme_problems(mutated))

    def test_blocking_consequence_removed_mutant(self):
        text = self.plugin()
        sentence = [s for s in _sentences(section(text, RUNS_HEADING))
                    if "blocked until the plugin is reinstalled" in s]
        self.assertEqual(len(sentence), 1)
        mutated = _replace_once(self, text, sentence[0], "")
        self.assertIn("missing-script consequence not stated",
                      plugin_readme_problems(mutated))


class RootReadme(_Live):
    def test_live_root_readme_statements(self):
        self.assertEqual(root_readme_problems(self.root()), [])

    def test_toml_qualifier_removed_mutant(self):
        mutated = _replace_once(self, self.root(), "on a supported Python",
                                "anywhere")
        self.assertIn(".vibe-check.toml paragraph lacks the supported "
                      "Python qualifier", root_readme_problems(mutated))

    def test_range_wording_mutants(self):
        text = self.root()
        for wording in RANGE_WORDINGS[:3]:
            with self.subTest(wording=wording):
                mutated = _replace_once(self, text,
                                        "Tested on Python 3.11 and 3.14",
                                        "Tested on Python " + wording)
                self.assertIn("claims a range: %s" % wording,
                              root_readme_problems(mutated))
        with self.subTest(wording="versions before 3.14"):
            mutated = _replace_once(self, text, "now work on Python 3.11",
                                    "now work on Python versions before 3.14")
            self.assertIn("claims a range: versions before 3.14",
                          root_readme_problems(mutated))

    def test_old_defect_wording_is_not_a_range_claim(self):
        text = self.root()
        self.assertIn("below 3.14 the Codex pass was skipped before it started", text)
        self.assertEqual([p for p in root_readme_problems(text)
                          if p.startswith("claims a range")], [])

    def test_packaging_block_removed_mutant(self):
        mutated = _replace_once(self, self.root(), PACKAGING_HEADING, "")
        self.assertIn("packaging-and-wording block missing or repeated",
                      root_readme_problems(mutated))

    def test_requirements_heading_restored_mutant(self):
        text = self.root()
        heading = _setup_heading_line(text)
        self.assertIsNotNone(heading)
        mutated = _replace_once(self, text, heading, "### Requirements")
        self.assertIn("old Requirements section still present",
                      root_readme_problems(mutated))

    def test_python_missing_owner_sentence_removed_mutant(self):
        mutated = _replace_once(self, self.root(), OWNER_PYTHON3_SENTENCE, "")
        self.assertIn("known limit for missing python3 not stated",
                      root_readme_problems(mutated))

    def test_python_missing_owner_sentence_flipped_mutant(self):
        mutated = _replace_once(
            self, self.root(), OWNER_PYTHON3_SENTENCE,
            OWNER_PYTHON3_SENTENCE.replace("are not blocked", "are blocked"))
        self.assertIn("known limit for missing python3 not stated",
                      root_readme_problems(mutated))


class FailClosed(_Live):
    def test_fail_closed_live_units_are_qualified(self):
        plugin_units = plugin_readme_units(self.plugin())
        root_units = root_readme_units(self.root())
        self.assertTrue(plugin_units)
        self.assertTrue(root_units)
        self.assertEqual(fail_closed_claim_problems(plugin_units), [])
        self.assertEqual(fail_closed_claim_problems(root_units), [])

    def test_fail_closed_controls_not_reported(self):
        note = ("vibe-check prevents reviewed repositories from injecting "
                "Python startup code into its helpers and refuses helper "
                "calls with empty or missing paths. It trusts your Python "
                "interpreter and virtual environment, along with your Git "
                "and Node installations and configuration; it does not "
                "sandbox those prerequisites.")
        self.assertEqual(fail_closed_claim_problems(
            [OWNER_PYTHON3_SENTENCE, PYTHON_MISSING_SENTENCE, note]), [])

    def _reported(self, units, prefix):
        self.assertTrue(any(p.startswith(prefix)
                            for p in fail_closed_claim_problems(units)),
                        fail_closed_claim_problems(units))

    def test_fail_closed_plugin_qualifier_removed_mutant(self):
        mutated = _replace_once(self, self.plugin(),
                                "When Python is available and the", "The")
        self._reported(plugin_readme_units(mutated),
                       "unqualified fail-closed claim")

    def test_fail_closed_root_hook_bullet_qualifier_removed_mutant(self):
        text = self.root()
        block = bold_block(text, HELPER_HEADING)
        mutated_block = _replace_once(self, block,
                                      "When Python is available, the", "The")
        mutated = _replace_once(self, text, block, mutated_block)
        self._reported(root_readme_units(mutated),
                       "unqualified fail-closed claim")
        self.assertTrue(any(p.startswith("unqualified fail-closed claim")
                            for p in hook_doc_problems(mutated,
                                                       self.hooks())))

    def test_fail_closed_release_note_qualifier_removed_mutant(self):
        text = self.root()
        block = bold_block(text, PACKAGING_HEADING)
        mutated_block = _replace_once(self, block,
                                      "When Python is available, an", "An")
        mutated = _replace_once(self, text, block, mutated_block)
        self._reported(root_readme_units(mutated),
                       "unqualified fail-closed claim")

    def test_fail_closed_overclaim_mutant_each_readme(self):
        for path, text, units in (
                (PLUGIN_README, self.plugin(), plugin_readme_units),
                (ROOT_README, self.root(), root_readme_units)):
            with self.subTest(path=path):
                mutated = _replace_once(
                    self, text, "This covers those four cases only",
                    "This protects against any corrupted script")
                self._reported(units(mutated),
                               "claims more than the four tested cases")

    def test_fail_closed_always_blocks_bullet_appended_mutant(self):
        text = self.root()
        block = bold_block(text, HELPER_HEADING)
        self.assertTrue(block)
        mutated = _replace_once(
            self, text, block,
            block + "\n- The hook always blocks unsafe calls.")
        problems = fail_closed_claim_problems(root_readme_units(mutated))
        self.assertIn("claims more than the four tested cases: - The hook "
                      "always blocks unsafe calls.", problems)
        self.assertIn("unqualified fail-closed claim: - The hook always "
                      "blocks unsafe calls.", problems)


class HookDoc(_Live):
    def test_hook_doc_live_readme_matches_live_hooks_json(self):
        self.assertEqual(hook_doc_problems(self.root(), self.hooks()), [])

    def test_hook_doc_sh_form_with_interpreter_message_mutant(self):
        text = self.root()
        mutated = _replace_once(
            self, text, "This covers those four cases only",
            "The block message is now the interpreter's own line "
            "(`can't open file`). This covers those four cases only")
        self.assertIn("README describes a hook message the hook does not "
                      "print", hook_doc_problems(mutated, self.hooks()))

    def test_hook_doc_compliant_form_without_fragment_mutant(self):
        self.assertNotEqual(COMPLIANT_HOOKS_JSON, self.hooks())
        self.assertIn("README does not describe the missing-script message",
                      hook_doc_problems(self.root(), COMPLIANT_HOOKS_JSON))

    def test_hook_doc_reinstall_commands_removed_mutant(self):
        text = self.root()
        cmd = ("`claude plugin uninstall vibe-check@thejuran && claude "
               "plugin install vibe-check@thejuran`")
        block = bold_block(text, HELPER_HEADING)
        mutated = _replace_once(self, text, block,
                                _replace_once(self, block, cmd, "the steps"))
        self.assertIn("reinstall steps missing",
                      hook_doc_problems(mutated, self.hooks()))

    def test_hook_doc_zero_byte_case_removed_mutant(self):
        text = self.root()
        block = bold_block(text, HELPER_HEADING)
        mutated = _replace_once(
            self, text, block,
            _replace_once(self, block,
                          "its script is an empty (0-byte) file, ", ""))
        self.assertIn("README does not name the four tested cases",
                      hook_doc_problems(mutated, self.hooks()))

    def test_hook_doc_phase69_entry_mutant(self):
        self.assertNotEqual(PHASE69_HOOKS_JSON, self.hooks())
        problems = hook_doc_problems(self.root(), PHASE69_HOOKS_JSON)
        self.assertIn("README claims a case the hook entry does not check",
                      problems)
        self.assertIn("hook refusal message does not cover the empty case",
                      problems)

    def test_hook_doc_live_entry_is_the_fallback_form(self):
        hooks = self.hooks()
        self.assertIn("claude plugin install vibe-check@thejuran", hooks)
        self.assertIn(FALLBACK_MISSING_FRAGMENT, hooks)


if __name__ == "__main__":
    unittest.main()

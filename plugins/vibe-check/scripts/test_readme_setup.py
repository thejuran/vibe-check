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
problems` keeps, under Required, the sentence that a missing Python 3 command
blocks calls (D-19) and the minimum Claude Code version sentence;
`tested_version_problems` ties the "Tested on Python X and Y" sentence to the
CI workflow's matrix and rejects a range claim; `older_version_problems`
rejects any statement about older Claude Code versions (not tested).

THE PLUGIN README LOCK. `plugin_readme_problems` keeps the plugin-folder
README standalone: at least 40 prose words with code excluded, absolute https
links only, both commands, an install line, what it runs, sends and fetches,
the MIT license, no `python3` literal, no fixed model name, no dollar figure,
no range claim, and a hook statement qualified to a correctly installed
plugin.

THE HOOK WORDING LOCKS (Phase 71, D-12, D-19). `fail_closed_claim_problems`
reports any text unit that says calls are blocked without the tested-case
list, the python-missing sentence or the release note's both-empty clause
beside it, and any unit that claims more than the tested cases.
`tested_case_problems` requires the root hook bullet and the plugin hook
paragraph to name every `TESTED_CASE_TERMS` term and the both-empty limit;
`phase70_wording_problems` rejects the Phase 70 "four tested cases" text.
`hook_doc_problems` ties the root README's hook bullet to the live
`hooks/hooks.json`: the README describes the two-entry hook with
`"onFailure": "block"`, decided from the entry shape (`hook_form`).
`guard_doc_problems` keeps the `gitguard.py` docstring in step with the live
hook.

Every checker is pure and returns named problems; the live files yield `[]`;
every mutant first asserts that its text changed. Mutants that need the
Phase 71 text build it from the live file with `with_chosen_text`, which
replaces each Phase 70 span by its Phase 71 sentence (a no-op once the
READMEs carry the new text).
"""

import ast
import json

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
GITGUARD = os.path.join(PLUGIN_ROOT, "scripts", "gitguard.py")
MANIFEST = os.path.join(PLUGIN_ROOT, ".claude-plugin", "plugin.json")

SETUP_HEADING = re.compile(r"^#{2,3} Setup — required and optional$")
TROUBLESHOOT_HEADING = "#### Checking your Python version"
RUNS_HEADING = "## What it runs, sends and fetches"
LICENSE_HEADING = "## License"
HELPER_HEADING = (
    "**Also in v2.16.0 — helper and hook safety.**")
PACKAGING_HEADING = (
    "**Also in v2.16.0 — packaging and wording.**")

# A missing Python 3 command blocks calls (D-19): the shared block's wording
# (no literal command name, which the plugin README may not hold) and the
# owner's sentence with the literal, root README only.
PYTHON_MISSING_SENTENCE = (
    "If the Python 3 command is unavailable on your PATH, the safety hook "
    "cannot start and Claude Code blocks Bash, file-edit and agent calls in "
    "every session until Python 3 is installed or the plugin is disabled.")
# The plugin-wide minimum Claude Code version (71-08 owner ruling on SA-01):
# 2.1.328 is the highest documented minimum among the shipped settings
# (`network` 2.1.328; hook `onFailure` 2.1.295; exec-form `args` 2.1.139;
# `icon` is not read by Claude Code). It is the first Required item in both
# setup sections, so the parity lock keeps the two READMEs equal.
MIN_SUPPORTED_ITEM = "- Claude Code 2.1.328 or later, installed and signed in."
# The plugin README's install section states the same minimum and names no
# lower Claude Code version (IN-07 owner ruling, 71-09): "2.1.275 or later can
# install it in one step" read as enough to run the plugin.
INSTALL_HEADING = "## Install"
INSTALL_MIN_SENTENCE = "vibe-check needs Claude Code 2.1.328 or later."
MIN_CLAUDE_CODE_SENTENCE = (
    "This blocking needs Claude Code 2.1.295 or later. The plugin's network "
    "disclosure needs Claude Code 2.1.328 or later.")
OWNER_PYTHON3_SENTENCE = (
    "If `python3` is unavailable on PATH, the safety hook cannot start and "
    "Bash, file-edit and agent calls are blocked in every session until "
    "Python 3 is installed or the plugin is disabled.")
# The timeout and missing-Python rows block only through `"onFailure":
# "block"`, which needs Claude Code 2.1.295 or later (71-07 WR-02); a missing,
# empty or directory script is refused by the other script (exit 2) without
# that field. Both hook texts carry this sentence.
HOOK_VERSION_SENTENCE = (
    "Blocking when the hook takes longer than 10 seconds or Python 3 is "
    "missing needs Claude Code 2.1.295 or later.")
# The root README hook bullet, the packaging bullet and the plugin README hook
# paragraph for the two-entry hook (D-12, D-15, D-19).
ROOT_HOOK_BULLET = (
    "The git-safety hook now runs as two small checks, and each one verifies "
    "the other's script. Bash, file-edit and agent calls in every session "
    "are blocked when either script is missing, is an empty (0-byte) file or "
    "is a directory, when the plugin folder is missing or empty, when the "
    "hook takes longer than 10 seconds, or when `python3` is not on your "
    "PATH. The calls stay blocked until the cause is fixed: reinstall the "
    "plugin (in a separate terminal run `claude plugin uninstall "
    "vibe-check@thejuran && claude plugin install vibe-check@thejuran`, then "
    "relaunch Claude Code) or install Python 3. One case is not caught: if "
    "both scripts are empty (0-byte) files, calls are not blocked. "
    + HOOK_VERSION_SENTENCE + " These are the tested cases only; it is not a "
    "check of the scripts' contents.")
PACKAGING_EMPTY_BULLET = (
    "An empty (0-byte) git-safety hook script now blocks calls the same way "
    "a missing one does, unless both of the hook's scripts are empty; "
    "before, it let them through.")
PLUGIN_HOOK_PARAGRAPH = (
    "When the plugin is installed correctly the hook never affects the main "
    "session or other plugins' agents. When either of the hook's two "
    "scripts is missing, is an empty file or is a directory, when the plugin "
    "folder is missing or empty, when the hook takes longer than 10 seconds, "
    "or when the Python 3 command is not on your PATH, Bash, file-edit and "
    "agent calls in every session are blocked until the plugin is "
    "reinstalled or Python 3 is installed; the full documentation gives the "
    "reinstall steps. If both scripts are empty files, calls are not "
    "blocked. " + HOOK_VERSION_SENTENCE + " These are the tested cases only; "
    "it is not a check of the scripts' contents.")

# The Phase 70 text each of those replaces (D-12: now false).
PHASE70_PYTHON_MISSING = (
    "If the Python 3 command is unavailable on your PATH, the safety hook "
    "cannot run and tool calls are not blocked.")
PHASE70_OWNER_PYTHON3 = (
    "If `python3` is unavailable on PATH, the safety hook cannot run and "
    "tool calls are not blocked.")
PHASE70_ROOT_HOOK_BULLET = (
    "When Python is available, the git-safety hook blocks Bash, file-edit "
    "and agent calls in every session in four tested cases: its script is "
    "missing, its script is an empty (0-byte) file, its script path is a "
    "directory, or the plugin folder path is empty. The calls stay blocked "
    "until the plugin is reinstalled. In a separate terminal run `claude "
    "plugin uninstall vibe-check@thejuran && claude plugin install "
    "vibe-check@thejuran`, then relaunch Claude Code. This covers those four "
    "cases only; it is not a check of the script's contents.")
PHASE70_PACKAGING_BULLET = (
    "When Python is available, an empty (0-byte) git-safety hook script now "
    "blocks calls the same way a missing one does; before, it let them "
    "through.")
PHASE70_PLUGIN_HOOK_PARAGRAPH = (
    "When the plugin is installed correctly the hook never affects the main "
    "session or other plugins' agents. When Python is available and the "
    "hook's script is missing, is an empty file or is a directory, or the "
    "plugin folder path is empty, Bash, file-edit and agent calls in every "
    "session are blocked until the plugin is reinstalled; the full "
    "documentation gives the reinstall steps. This covers those four cases "
    "only; it is not a check of the script's contents.")
# (Phase 70 span, Phase 71 text) in the order `with_chosen_text` applies them.
CHOSEN_TEXT_SPANS = (
    (PHASE70_PYTHON_MISSING,
     PYTHON_MISSING_SENTENCE + " " + MIN_CLAUDE_CODE_SENTENCE),
    (PHASE70_OWNER_PYTHON3, OWNER_PYTHON3_SENTENCE),
    (PHASE70_ROOT_HOOK_BULLET, ROOT_HOOK_BULLET),
    (PHASE70_PACKAGING_BULLET, PACKAGING_EMPTY_BULLET),
    (PHASE70_PLUGIN_HOOK_PARAGRAPH, PLUGIN_HOOK_PARAGRAPH))

# Every case the measured table (71-HOOK-DECISION.md, C5+onFailure) reads
# BLOCKED on both Python versions. "10 seconds" stays only if the timeout is
# observed live (71-08); removing it is a one-term edit here.
TESTED_CASE_TERMS = (
    "missing",
    "empty",
    "directory",
    "plugin folder",
    "10 seconds",
    "not on your PATH",
)
# The one NOT BLOCKED row, stated in each README's hook text.
LIMIT_BOTH_EMPTY_ROOT = (
    "if both scripts are empty (0-byte) files, calls are not blocked")
LIMIT_BOTH_EMPTY_PLUGIN = "If both scripts are empty files, calls are not blocked"
RELEASE_NOTE_LIMIT = "unless both of the hook's scripts are empty"
PYTHON_MISSING_QUALIFIERS = (
    "the Python 3 command is unavailable on your PATH",
    "`python3` is unavailable on PATH")
PHASE70_FOUR_CASES = "in four tested cases"
PHASE70_ONLY = "This covers those four cases only"
# Older Claude Code versions were not tested (research assumption A1).
OLDER_VERSION_CLAIMS = ("older versions", "earlier versions", "before 2.1.295")

# The root README's release-2.16.0 limits list (71-06, D-16, D-17): a bold
# heading line followed directly by 4 to 8 bullets; both hook limits and the
# minimum Claude Code version are required; nothing about the plugin
# directory or older Claude Code versions.
KNOWN_LIMITS_HEADING = "**Known limits in 2.16.0**"
KNOWN_LIMIT_TERMS = (
    "both scripts are empty",
    "until Python 3 is installed or the plugin is disabled",
    "2.1.295",
)
KNOWN_LIMITS_FORBIDDEN = ("portal", "plugin directory", "submission")
UNRELEASED_LABEL = "not yet released"

# The gitguard.py docstring's residual bullets: the Phase 70 text (false once
# the hook is the two-entry form) and the Phase 71 text (D-19, D-20).
PHASE70_GUARD_PY_MISSING = (
    "  - python3 missing: the hook's `sh` wrapper then exits 127, which Claude\n"
    "    Code treats as a non-blocking error: if `python3` is unavailable on PATH,\n"
    "    the safety hook cannot run and tool calls are not blocked (an accepted\n"
    "    known limit, D-14c)\n")
PHASE70_GUARD_RESIDUALS = PHASE70_GUARD_PY_MISSING + (
    "  - the wrapper needs `sh` on PATH (macOS and Linux; on Windows outside Git\n"
    "    Bash the hook cannot start and fails open, as the `python3` command\n"
    "    could before)\n"
    "  - when `python3` is available, the wrapper blocks the call with reinstall\n"
    "    steps in four tested cases: the script is missing, the script is a 0-byte\n"
    "    file, the script path is a directory, or the plugin root is empty (fails\n"
    "    closed, D-07, D-14b). This is a check of the script path, not of the\n"
    "    script's contents\n")
GUARD_PY_MISSING = (
    "  - python3 missing: neither hook entry can start; each carries\n"
    "    `\"onFailure\": \"block\"`, so Claude Code 2.1.295 or later blocks\n"
    "    every matched call in every session until Python 3 is installed or\n"
    "    the plugin is disabled (D-19)\n")
GUARD_RESIDUALS = GUARD_PY_MISSING + (
    "  - the hook is two exec-form `python3` entries with no shell, so `sh` is\n"
    "    not needed\n"
    "  - each entry checks the other's script and blocks the call with the\n"
    "    reinstall line when that script is missing, a 0-byte file, not a\n"
    "    regular file, or reached through a path that is not absolute; when\n"
    "    both scripts are 0 bytes neither can notice and calls are not blocked\n"
    "    (the one known limit). This is a check of the script paths, not of\n"
    "    their contents\n"
    "  - a relative or unexpanded plugin root behaves as in 2.15.0 (D-20)\n")
# The pull-request fetch sentence in the plugin README (D-13): Phase 70 text
# and the text that names the declared host.
PHASE70_GH_SENTENCE = (
    "Pull-request reviews call the GitHub CLI (`gh`) to fetch the pull "
    "request's diff.")
GH_HOST_SENTENCE = (
    "Pull-request reviews call the GitHub CLI (`gh`) to fetch the pull "
    "request's diff from `api.github.com`, or from your GitHub Enterprise "
    "host if your repository lives there.")
GUARD_DOC_REQUIRED = ("onFailure", "both scripts")
GUARD_DOC_FORBIDDEN = (
    "D-14c", "four tested cases", "needs `sh` on PATH", "`sh` wrapper")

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

REINSTALL_COMMANDS = (
    "claude plugin uninstall vibe-check@thejuran",
    "claude plugin install vibe-check@thejuran")
# The hook form the READMEs describe, as `hook_form` names it.
TWO_ENTRY_FORM = "two-entry"

# The Phase 69 hook entry (db5bbb28): one `sh -c` entry.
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
# A single portal-rule entry: the interpreter runs one script directly, with
# no second check and no `onFailure`.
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


def with_chosen_text(text):
    """`text` with every Phase 70 span of CHOSEN_TEXT_SPANS replaced by its
    Phase 71 text; unchanged when no Phase 70 span is present."""
    for old, new in CHOSEN_TEXT_SPANS:
        text = text.replace(old, new)
    return text


def module_docstring(source):
    return ast.get_docstring(ast.parse(source), clean=False) or ""


def guard_doc_with_chosen_text(doc):
    return doc.replace(PHASE70_GUARD_RESIDUALS, GUARD_RESIDUALS)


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
    minimum = block.find(MIN_SUPPORTED_ITEM)
    if not req < minimum < opt:
        problems.append("minimum supported Claude Code version not under Required")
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
    required = _collapse(block[req:opt] if opt > req else block[req:])
    problems = []
    if PYTHON_MISSING_SENTENCE not in required:
        problems.append("known limit for a missing Python command not stated")
    if PYTHON_MISSING_SENTENCE + " " + MIN_CLAUDE_CODE_SENTENCE \
            not in required:
        problems.append("minimum Claude Code version not stated")
    return problems


def older_version_problems(text):
    lower = text.lower()
    return ["states what older Claude Code versions do: %s" % claim
            for claim in OLDER_VERSION_CLAIMS if claim in lower]


def phase70_wording_problems(text):
    collapsed = _collapse(text)
    return ["Phase 70 wording present: %s" % phrase
            for phrase in (PHASE70_FOUR_CASES, PHASE70_ONLY)
            if phrase in collapsed]


def tested_case_problems(unit, limit):
    """`unit` is the root hook bullet or the plugin hook paragraph; `limit`
    the both-empty sentence that README states."""
    collapsed = _collapse(unit)
    problems = ["tested case not named: %s" % term
                for term in TESTED_CASE_TERMS if term not in collapsed]
    if limit not in collapsed:
        problems.append("both-empty limit not stated")
    return problems


# The name starts with "test"; it is a checker, not a test case.
tested_case_problems.__test__ = False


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


def _blocking_claim_is_qualified(unit):
    collapsed = _collapse(unit)
    return (all(term in collapsed for term in TESTED_CASE_TERMS)
            or any(q in collapsed for q in PYTHON_MISSING_QUALIFIERS)
            or RELEASE_NOTE_LIMIT in collapsed)


def fail_closed_claim_problems(units):
    """A unit that says calls are blocked must carry the tested-case list,
    the python-missing sentence or the release note's both-empty clause."""
    problems = []
    for unit in units:
        first = " ".join(unit.split()[:8])
        stripped = unit.replace("not blocked", "")
        if any(m in stripped for m in BLOCKING_MARKERS) \
                and not _blocking_claim_is_qualified(unit):
            problems.append("unqualified fail-closed claim: %s" % first)
        lower = unit.lower()
        if any(m in lower for m in OVERCLAIM_MARKERS):
            problems.append("claims more than the tested cases: %s" % first)
    return problems


def plugin_readme_units(text):
    return text_units(section(text, RUNS_HEADING)) + text_units(
        setup_block(text))


def host_problems(text, hosts):
    """Every host the manifest declares appears in the plugin README's
    "What it runs, sends and fetches" section."""
    runs = section(text, RUNS_HEADING)
    return ["declared host not named in the README: %s" % host
            for host in hosts if host not in runs]


def plugin_hook_paragraph(text):
    for unit in text_units(section(text, RUNS_HEADING)):
        if "blocked until the plugin is reinstalled" in unit:
            return unit
    return ""


def install_version_problems(install):
    """The install section states `INSTALL_MIN_SENTENCE`, names no other
    Claude Code version and does not say "any version" (IN-07)."""
    problems = []
    if INSTALL_MIN_SENTENCE not in _collapse(install):
        problems.append("install section does not state the minimum Claude "
                        "Code version")
    for version in re.findall(r"Claude Code (\d+\.\d+\.\d+)", install):
        if version != "2.1.328":
            problems.append("install section names Claude Code %s" % version)
    if "any version" in install.lower():
        problems.append("install section says any version")
    return problems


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
    problems.extend(install_version_problems(section(text, INSTALL_HEADING)))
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
    problems.extend(tested_case_problems(plugin_hook_paragraph(text),
                                         LIMIT_BOTH_EMPTY_PLUGIN))
    problems.extend(phase70_wording_problems(text))
    problems.extend(older_version_problems(text))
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
    if PHASE70_OWNER_PYTHON3 in _collapse(text):
        problems.append("Phase 70 python3 sentence present")
    problems.extend(phase70_wording_problems(text))
    problems.extend(older_version_problems(text))
    return problems


def known_limits_problems(text):
    """The root README labels its changes as release 2.16.0 and carries one
    `KNOWN_LIMITS_HEADING` block of 4 to 8 bullets holding every
    `KNOWN_LIMIT_TERMS` term, no `KNOWN_LIMITS_FORBIDDEN` word and no
    statement about older Claude Code versions."""
    problems = []
    if UNRELEASED_LABEL in text:
        problems.append("a release note is still labelled %r"
                        % UNRELEASED_LABEL)
    lines = text.split("\n")
    if lines.count(KNOWN_LIMITS_HEADING) != 1:
        return problems + ["known-limits block missing or repeated"]
    block = bold_block(text, KNOWN_LIMITS_HEADING)
    bullets = [u for u in text_units(block) if u.startswith("- ")]
    if not 4 <= len(bullets) <= 8:
        problems.append("known-limits block has %d bullets, not 4 to 8"
                        % len(bullets))
    collapsed = _collapse(block)
    problems.extend("known limit not stated: %s" % term
                    for term in KNOWN_LIMIT_TERMS if term not in collapsed)
    lower = collapsed.lower()
    problems.extend("known-limits block names %r" % word
                    for word in KNOWN_LIMITS_FORBIDDEN if word in lower)
    problems.extend(older_version_problems(block))
    return problems


def root_readme_units(text):
    return (text_units(bold_block(text, HELPER_HEADING))
            + text_units(bold_block(text, PACKAGING_HEADING))
            + text_units(bold_block(text, KNOWN_LIMITS_HEADING))
            + text_units(setup_block(text))
            + text_units(troubleshoot_paragraph(text)))


def _hook_bullet(block):
    for unit in text_units(block):
        if REINSTALL_COMMANDS[0] in unit and "hook" in unit:
            return unit
    return ""


def hook_form(hooks_json_text):
    """The hook's form, from its entry shape: `two-entry` (two `python3`
    entries, each with `"onFailure": "block"`), `two-entry without
    onFailure`, `sh`, `single-entry`, `other` or `unreadable`."""
    try:
        data = json.loads(hooks_json_text)
        entries = [entry for group in data["hooks"]["PreToolUse"]
                   for entry in group["hooks"]]
    except (ValueError, KeyError, TypeError):
        return "unreadable"
    commands = [entry.get("command") for entry in entries]
    if "sh" in commands:
        return "sh"
    if commands == ["python3", "python3"]:
        if all(entry.get("onFailure") == "block" for entry in entries):
            return TWO_ENTRY_FORM
        return "two-entry without onFailure"
    if commands == ["python3"]:
        return "single-entry"
    return "other"


def hook_doc_problems(readme_text, hooks_json_text):
    """The root README's hook bullet describes the two-entry hook; the hook
    entry must be that form for the README's case list to hold."""
    problems = []
    form = hook_form(hooks_json_text)
    if form != TWO_ENTRY_FORM:
        problems.append("README does not match the hook entry form: %s"
                        % form)
    block = bold_block(readme_text, HELPER_HEADING)
    if not all(cmd in block for cmd in REINSTALL_COMMANDS):
        problems.append("reinstall steps missing")
    problems.extend(tested_case_problems(_hook_bullet(block),
                                         LIMIT_BOTH_EMPTY_ROOT))
    problems.extend(fail_closed_claim_problems(root_readme_units(readme_text)))
    return problems


def guard_doc_problems(doc):
    """The `gitguard.py` module docstring describes the live two-entry hook."""
    problems = ["gitguard.py docstring lacks: %s" % term
                for term in GUARD_DOC_REQUIRED if term not in doc]
    problems.extend("gitguard.py docstring holds Phase 70 text: %s" % term
                    for term in GUARD_DOC_FORBIDDEN if term in doc)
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

    # The live text carrying the Phase 71 sentences, for mutants.
    def plugin_new(self):
        text = with_chosen_text(self.plugin())
        self.assertIn(PLUGIN_HOOK_PARAGRAPH, _collapse(text))
        return text

    def root_new(self):
        text = with_chosen_text(self.root())
        self.assertIn(ROOT_HOOK_BULLET, _collapse(text))
        return text

    def blocks_new(self):
        return [(PLUGIN_README, setup_block(self.plugin_new())),
                (ROOT_README, setup_block(self.root_new()))]

    def target_hooks(self):
        import test_gitguard
        return test_gitguard.TARGET_HOOKS_JSON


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

    def test_minimum_supported_version_removed_mutant(self):
        for path, block in self.blocks():
            with self.subTest(path=path):
                mutated = _replace_once(
                    self, block, "Claude Code 2.1.328 or later, installed",
                    "Claude Code, installed")
                self.assertIn(
                    "minimum supported Claude Code version not under Required",
                    required_optional_problems(mutated))

    def test_minimum_supported_version_lowered_mutant(self):
        for path, block in self.blocks():
            with self.subTest(path=path):
                mutated = _replace_once(
                    self, block, "Claude Code 2.1.328 or later, installed",
                    "Claude Code 2.1.295 or later, installed")
                self.assertIn(
                    "minimum supported Claude Code version not under Required",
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

    def test_python_missing_new_text_is_clean(self):
        for path, block in self.blocks_new():
            with self.subTest(path=path):
                self.assertEqual(python_missing_problems(block), [])

    def _each(self, mutate, expected):
        for path, block in self.blocks_new():
            with self.subTest(path=path):
                mutated = mutate(block)
                self.assertNotEqual(mutated, block)
                self.assertIn(expected, python_missing_problems(mutated))

    LIMIT = "known limit for a missing Python command not stated"
    MINIMUM = "minimum Claude Code version not stated"

    def test_python_missing_sentence_removed_mutant(self):
        self._each(lambda b: _replace_once(
            self, b, PYTHON_MISSING_SENTENCE + " ", ""), self.LIMIT)

    def test_python_missing_flipped_back_to_not_blocked_mutant(self):
        self._each(lambda b: _replace_once(
            self, b, PYTHON_MISSING_SENTENCE, PHASE70_PYTHON_MISSING),
            self.LIMIT)

    def test_python_missing_moved_under_optional_mutant(self):
        def move(block):
            without = _replace_once(self, block,
                                    PYTHON_MISSING_SENTENCE + " ", "")
            return _replace_once(self, without, "**Optional**",
                                 "**Optional**\n- " + PYTHON_MISSING_SENTENCE)
        self._each(move, self.LIMIT)

    def test_minimum_version_sentence_removed_mutant(self):
        self._each(lambda b: _replace_once(
            self, b, " " + MIN_CLAUDE_CODE_SENTENCE, ""), self.MINIMUM)

    def test_minimum_version_changed_mutant(self):
        self._each(lambda b: _replace_once(
            self, b, "Claude Code 2.1.295", "Claude Code 2.1.200"),
            self.MINIMUM)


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

    def test_install_minimum_removed_mutant(self):
        text = self.plugin()
        mutated = _replace_once(self, text, INSTALL_MIN_SENTENCE + " ", "")
        self.assertIn("install section does not state the minimum Claude "
                      "Code version", plugin_readme_problems(mutated))

    def test_install_old_one_step_line_mutant(self):
        text = self.plugin()
        mutated = _replace_once(
            self, text, INSTALL_MIN_SENTENCE + " Install it in one step:",
            "Claude Code 2.1.275 or later can install it in one step:")
        problems = plugin_readme_problems(mutated)
        self.assertIn("install section names Claude Code 2.1.275", problems)
        self.assertIn("install section does not state the minimum Claude "
                      "Code version", problems)

    def test_install_any_version_mutant(self):
        text = self.plugin()
        mutated = _replace_once(
            self, text, "Or add the marketplace first",
            "On any version you can add the marketplace first")
        self.assertIn("install section says any version",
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

    def test_root_readme_new_text_is_clean(self):
        self.assertEqual(root_readme_problems(self.root_new()), [])

    def test_python_missing_owner_sentence_removed_mutant(self):
        mutated = _replace_once(self, self.root_new(),
                                OWNER_PYTHON3_SENTENCE, "")
        self.assertIn("known limit for missing python3 not stated",
                      root_readme_problems(mutated))

    def test_python_missing_owner_sentence_flipped_back_mutant(self):
        mutated = _replace_once(self, self.root_new(),
                                OWNER_PYTHON3_SENTENCE, PHASE70_OWNER_PYTHON3)
        problems = root_readme_problems(mutated)
        self.assertIn("known limit for missing python3 not stated", problems)
        self.assertIn("Phase 70 python3 sentence present", problems)


class FailClosed(_Live):
    def test_fail_closed_live_units_are_qualified(self):
        plugin_units = plugin_readme_units(self.plugin())
        root_units = root_readme_units(self.root())
        self.assertTrue(plugin_units)
        self.assertTrue(root_units)
        self.assertEqual(fail_closed_claim_problems(plugin_units), [])
        self.assertEqual(fail_closed_claim_problems(root_units), [])

    def test_fail_closed_new_text_units_are_qualified(self):
        self.assertEqual(fail_closed_claim_problems(
            plugin_readme_units(self.plugin_new())), [])
        self.assertEqual(fail_closed_claim_problems(
            root_readme_units(self.root_new())), [])

    def test_fail_closed_controls_not_reported(self):
        note = ("vibe-check prevents reviewed repositories from injecting "
                "Python startup code into its helpers and refuses helper "
                "calls with empty or missing paths. It trusts your Python "
                "interpreter and virtual environment, along with your Git "
                "and Node installations and configuration; it does not "
                "sandbox those prerequisites.")
        self.assertEqual(fail_closed_claim_problems(
            [OWNER_PYTHON3_SENTENCE, PYTHON_MISSING_SENTENCE,
             MIN_CLAUDE_CODE_SENTENCE, PACKAGING_EMPTY_BULLET,
             ROOT_HOOK_BULLET, PLUGIN_HOOK_PARAGRAPH, note]), [])

    def _reported(self, units, prefix):
        self.assertTrue(any(p.startswith(prefix)
                            for p in fail_closed_claim_problems(units)),
                        fail_closed_claim_problems(units))

    def test_fail_closed_plugin_case_list_removed_mutant(self):
        mutated = _replace_once(
            self, self.plugin_new(),
            "When either of the hook's two scripts is missing, is an empty "
            "file or is a directory, when the plugin folder is missing or "
            "empty, when the hook takes longer than 10 seconds, or when the "
            "Python 3 command is not on your PATH, Bash", "Bash")
        self._reported(plugin_readme_units(mutated),
                       "unqualified fail-closed claim")

    def test_fail_closed_root_hook_bullet_case_list_removed_mutant(self):
        text = self.root_new()
        block = bold_block(text, HELPER_HEADING)
        mutated_block = _replace_once(
            self, block,
            "are blocked when either script is missing, is an empty (0-byte) "
            "file or is a directory, when the plugin folder is missing or "
            "empty, when the hook takes longer than 10 seconds, or when "
            "`python3` is not on your PATH.", "are blocked.")
        mutated = _replace_once(self, text, block, mutated_block)
        self._reported(root_readme_units(mutated),
                       "unqualified fail-closed claim")
        self.assertTrue(any(p.startswith("unqualified fail-closed claim")
                            for p in hook_doc_problems(mutated,
                                                       self.target_hooks())))

    def test_fail_closed_release_note_limit_removed_mutant(self):
        text = self.root_new()
        block = bold_block(text, PACKAGING_HEADING)
        mutated_block = _replace_once(self, block,
                                      ", " + RELEASE_NOTE_LIMIT, "")
        mutated = _replace_once(self, text, block, mutated_block)
        self._reported(root_readme_units(mutated),
                       "unqualified fail-closed claim")

    def test_fail_closed_overclaim_mutant_each_readme(self):
        for path, text, units in (
                (PLUGIN_README, self.plugin_new(), plugin_readme_units),
                (ROOT_README, self.root_new(), root_readme_units)):
            with self.subTest(path=path):
                mutated = _replace_once(
                    self, text, "These are the tested cases only",
                    "This protects against any corrupted script")
                self._reported(units(mutated),
                               "claims more than the tested cases")

    def test_fail_closed_always_blocks_bullet_appended_mutant(self):
        text = self.root_new()
        block = bold_block(text, HELPER_HEADING)
        self.assertTrue(block)
        mutated = _replace_once(
            self, text, block,
            block + "\n- The hook always blocks unsafe calls.")
        problems = fail_closed_claim_problems(root_readme_units(mutated))
        self.assertIn("claims more than the tested cases: - The hook "
                      "always blocks unsafe calls.", problems)
        self.assertIn("unqualified fail-closed claim: - The hook always "
                      "blocks unsafe calls.", problems)


class TestedCases(_Live):
    """The root hook bullet and the plugin hook paragraph name every case
    the measured table reads BLOCKED, and the one case it does not (D-12)."""

    def sites(self):
        return (
            ("root", lambda t: _hook_bullet(bold_block(t, HELPER_HEADING)),
             LIMIT_BOTH_EMPTY_ROOT, self.root, self.root_new),
            ("plugin", plugin_hook_paragraph, LIMIT_BOTH_EMPTY_PLUGIN,
             self.plugin, self.plugin_new))

    def test_tested_cases_live_readmes_name_every_case(self):
        for name, unit_of, limit, live, _new in self.sites():
            with self.subTest(readme=name):
                text = live()
                self.assertEqual(tested_case_problems(unit_of(text), limit),
                                 [])
                self.assertEqual(phase70_wording_problems(text), [])

    def test_tested_cases_new_text_is_clean(self):
        for name, unit_of, limit, _live, new in self.sites():
            with self.subTest(readme=name):
                text = new()
                self.assertTrue(unit_of(text))
                self.assertEqual(tested_case_problems(unit_of(text), limit),
                                 [])
                self.assertEqual(phase70_wording_problems(text), [])

    def test_tested_case_term_removed_mutant(self):
        for name, unit_of, limit, _live, new in self.sites():
            unit = unit_of(new())
            for term in TESTED_CASE_TERMS:
                with self.subTest(readme=name, term=term):
                    self.assertIn(term, unit)
                    mutated = unit.replace(term, "")
                    self.assertNotEqual(mutated, unit)
                    self.assertIn("tested case not named: %s" % term,
                                  tested_case_problems(mutated, limit))

    def test_hook_version_sentence_in_both_readmes(self):
        """Both hook texts say once that the timeout and missing-Python rows
        need Claude Code 2.1.295 or later (71-07 WR-02)."""
        for label, text in (("root", self.root()), ("plugin", self.plugin())):
            with self.subTest(label):
                self.assertEqual(_collapse(text).count(HOOK_VERSION_SENTENCE),
                                 1)

    def test_both_empty_limit_removed_mutant(self):
        for name, unit_of, limit, _live, new in self.sites():
            with self.subTest(readme=name):
                unit = unit_of(new())
                mutated = _replace_once(self, unit, limit, "")
                self.assertIn("both-empty limit not stated",
                              tested_case_problems(mutated, limit))

    def test_phase70_sentence_restored_mutant(self):
        # D-12 reproduction: the Phase 70 text put back is reported.
        root = _replace_once(self, self.root_new(), ROOT_HOOK_BULLET,
                             PHASE70_ROOT_HOOK_BULLET)
        problems = hook_doc_problems(root, self.target_hooks())
        self.assertIn("tested case not named: 10 seconds", problems)
        self.assertIn("both-empty limit not stated", problems)
        self.assertIn("Phase 70 wording present: in four tested cases",
                      root_readme_problems(root))
        plugin = _replace_once(self, self.plugin_new(), PLUGIN_HOOK_PARAGRAPH,
                               PHASE70_PLUGIN_HOOK_PARAGRAPH)
        problems = plugin_readme_problems(plugin)
        self.assertIn("tested case not named: 10 seconds", problems)
        self.assertIn("Phase 70 wording present: This covers those four "
                      "cases only", problems)


class OlderVersions(_Live):
    def test_older_versions_live_readmes_say_nothing(self):
        for path, text in self.sites():
            with self.subTest(path=path):
                self.assertEqual(older_version_problems(text), [])

    def test_older_version_claim_appended_mutant(self):
        for path, text, check in (
                (PLUGIN_README, self.plugin_new(), plugin_readme_problems),
                (ROOT_README, self.root_new(), root_readme_problems)):
            with self.subTest(path=path):
                mutated = _replace_once(
                    self, text, MIN_CLAUDE_CODE_SENTENCE,
                    MIN_CLAUDE_CODE_SENTENCE + " On older versions a hook "
                    "that cannot start does not block.")
                self.assertIn("states what older Claude Code versions do: "
                              "older versions", check(mutated))


class PluginReadmeNewText(_Live):
    def test_plugin_readme_new_text_is_clean(self):
        self.assertEqual(plugin_readme_problems(self.plugin_new()), [])

    def test_plugin_readme_new_text_keeps_parity(self):
        self.assertEqual(parity_problems(
            [(PLUGIN_README, self.plugin_new()),
             (ROOT_README, self.root_new())]), [])


class Hosts(_Live):
    """The plugin README names every host plugin.json declares (D-13)."""

    def hosts(self):
        with open(MANIFEST, "r", encoding="utf-8") as fh:
            return json.load(fh).get("network", {}).get("hosts", [])

    def plugin_with_host(self):
        text = self.plugin()
        if PHASE70_GH_SENTENCE in text:
            text = text.replace(PHASE70_GH_SENTENCE, GH_HOST_SENTENCE)
        self.assertIn(GH_HOST_SENTENCE, text)
        return text

    def test_live_readme_names_every_declared_host(self):
        hosts = self.hosts()
        self.assertEqual(hosts, ["api.github.com"])
        self.assertEqual(host_problems(self.plugin(), hosts), [])

    def test_host_sentence_text_is_clean(self):
        self.assertEqual(host_problems(self.plugin_with_host(),
                                       ["api.github.com"]), [])
        self.assertEqual(plugin_readme_problems(
            with_chosen_text(self.plugin_with_host())), [])

    def test_host_removed_from_readme_mutant(self):
        mutated = _replace_once(self, self.plugin_with_host(),
                                GH_HOST_SENTENCE, PHASE70_GH_SENTENCE)
        self.assertEqual(host_problems(mutated, ["api.github.com"]),
                         ["declared host not named in the README: "
                          "api.github.com"])

    def test_undisclosed_extra_host_mutant(self):
        self.assertIn("declared host not named in the README: "
                      "api.openai.com",
                      host_problems(self.plugin_with_host(),
                                    ["api.github.com", "api.openai.com"]))


class HookDoc(_Live):
    def test_hook_doc_live_readme_matches_live_hooks_json(self):
        self.assertEqual(hook_doc_problems(self.root(), self.hooks()), [])

    def test_hook_doc_live_entry_is_the_two_entry_form(self):
        self.assertEqual(hook_form(self.hooks()), TWO_ENTRY_FORM)

    def test_hook_doc_new_text_matches_target_hooks_json(self):
        self.assertEqual(hook_form(self.target_hooks()), TWO_ENTRY_FORM)
        self.assertEqual(
            hook_doc_problems(self.root_new(), self.target_hooks()), [])

    def test_hook_doc_sh_entry_mutant(self):
        for hooks in (PHASE69_HOOKS_JSON, hooks_json_phase70()):
            with self.subTest(hooks=hooks[:40]):
                self.assertEqual(hook_form(hooks), "sh")
                self.assertIn("README does not match the hook entry form: sh",
                              hook_doc_problems(self.root_new(), hooks))

    def test_hook_doc_single_entry_mutant(self):
        self.assertEqual(hook_form(COMPLIANT_HOOKS_JSON), "single-entry")
        self.assertIn(
            "README does not match the hook entry form: single-entry",
            hook_doc_problems(self.root_new(), COMPLIANT_HOOKS_JSON))

    def test_hook_doc_onfailure_removed_mutant(self):
        target = self.target_hooks()
        mutated = target.replace(',\n            "onFailure": "block"', "", 1)
        self.assertNotEqual(mutated, target)
        self.assertIn(
            "README does not match the hook entry form: two-entry without "
            "onFailure", hook_doc_problems(self.root_new(), mutated))

    def test_hook_doc_reinstall_commands_removed_mutant(self):
        text = self.root_new()
        cmd = ("`claude plugin uninstall vibe-check@thejuran && claude "
               "plugin install vibe-check@thejuran`")
        block = bold_block(text, HELPER_HEADING)
        mutated = _replace_once(self, text, block,
                                _replace_once(self, block, cmd, "the steps"))
        self.assertIn("reinstall steps missing",
                      hook_doc_problems(mutated, self.target_hooks()))

    def test_hook_doc_script_cases_removed_mutant(self):
        text = self.root_new()
        block = bold_block(text, HELPER_HEADING)
        mutated = _replace_once(
            self, text, block,
            _replace_once(self, block,
                          "when either script is missing, is an empty "
                          "(0-byte) file or is a directory, ", ""))
        self.assertIn("tested case not named: directory",
                      hook_doc_problems(mutated, self.target_hooks()))


def hooks_json_phase70():
    import test_gitguard
    return test_gitguard.hooks_json_at("3400e72c")


class GuardDocstring(_Live):
    def guard_doc(self):
        return module_docstring(_read(GITGUARD))

    def test_guard_docstring_describes_the_live_hook(self):
        self.assertEqual(guard_doc_problems(self.guard_doc()), [])

    def test_guard_docstring_new_text_is_clean(self):
        doc = guard_doc_with_chosen_text(self.guard_doc())
        self.assertIn(GUARD_RESIDUALS, doc)
        self.assertEqual(guard_doc_problems(doc), [])

    def test_guard_docstring_phase70_bullet_restored_mutant(self):
        doc = guard_doc_with_chosen_text(self.guard_doc())
        mutated = _replace_once(self, doc, GUARD_PY_MISSING,
                                PHASE70_GUARD_PY_MISSING)
        problems = guard_doc_problems(mutated)
        self.assertIn("gitguard.py docstring holds Phase 70 text: D-14c",
                      problems)
        self.assertIn("gitguard.py docstring lacks: onFailure", problems)

    def test_guard_docstring_phase70_residuals_restored_mutant(self):
        doc = guard_doc_with_chosen_text(self.guard_doc())
        mutated = _replace_once(self, doc, GUARD_RESIDUALS,
                                PHASE70_GUARD_RESIDUALS)
        problems = guard_doc_problems(mutated)
        for term in GUARD_DOC_FORBIDDEN:
            with self.subTest(term=term):
                self.assertIn("gitguard.py docstring holds Phase 70 text: %s"
                              % term, problems)


class KnownLimits(_Live):
    """The root README's release-2.16.0 labels and limits list (71-06)."""

    def block(self, text):
        block = bold_block(text, KNOWN_LIMITS_HEADING)
        self.assertTrue(block, "no known-limits block")
        return block

    def mutate_block(self, old, new):
        text = self.root()
        block = self.block(text)
        return _replace_once(self, text, block,
                             _replace_once(self, block, old, new))

    def test_known_limits_live_root_readme(self):
        self.assertEqual(known_limits_problems(self.root()), [])

    def test_known_limits_units_are_scanned_for_fail_closed_claims(self):
        units = root_readme_units(self.root())
        self.assertTrue(any("2.1.295" in u for u in units))

    def test_hook_limit_removed_mutant(self):
        for term in KNOWN_LIMIT_TERMS:
            with self.subTest(term=term):
                self.assertIn("known limit not stated: %s" % term,
                              known_limits_problems(
                                  self.mutate_block(term, "(removed)")))

    def test_both_empty_bullet_removed_mutant(self):
        text = self.root()
        bullet = [u for u in text_units(self.block(text))
                  if "both scripts are empty" in u]
        self.assertEqual(len(bullet), 1)
        mutated = self.mutate_block(bullet[0] + "\n", "")
        self.assertIn("known limit not stated: both scripts are empty",
                      known_limits_problems(mutated))

    def test_unreleased_label_restored_mutant(self):
        mutated = _replace_once(self, self.root(), "**Also in v2.16.0 — ",
                                "**Also after 2.15.0 (not yet released) — ")
        self.assertIn("a release note is still labelled %r" % UNRELEASED_LABEL,
                      known_limits_problems(mutated))

    def test_forbidden_word_appended_mutant(self):
        for word in KNOWN_LIMITS_FORBIDDEN:
            with self.subTest(word=word):
                mutated = self.mutate_block(
                    KNOWN_LIMITS_HEADING,
                    KNOWN_LIMITS_HEADING + "\n- Not yet in the " + word + ".")
                self.assertIn("known-limits block names %r" % word,
                              known_limits_problems(mutated))

    def test_older_version_claim_appended_mutant(self):
        for claim in OLDER_VERSION_CLAIMS:
            with self.subTest(claim=claim):
                mutated = self.mutate_block(
                    KNOWN_LIMITS_HEADING,
                    KNOWN_LIMITS_HEADING + "\n- On " + claim + " it differs.")
                self.assertIn("states what older Claude Code versions do: %s"
                              % claim, known_limits_problems(mutated))

    def test_block_removed_mutant(self):
        text = self.root()
        mutated = _replace_once(self, text, self.block(text) + "\n\n", "")
        self.assertIn("known-limits block missing or repeated",
                      known_limits_problems(mutated))

    def test_too_many_bullets_mutant(self):
        extra = "".join("\n- Extra limit %d." % i for i in range(8))
        mutated = self.mutate_block(KNOWN_LIMITS_HEADING,
                                    KNOWN_LIMITS_HEADING + extra)
        self.assertTrue(any("bullets, not 4 to 8" in p
                            for p in known_limits_problems(mutated)))

    def test_unqualified_blocking_bullet_mutant(self):
        mutated = self.mutate_block(
            KNOWN_LIMITS_HEADING,
            KNOWN_LIMITS_HEADING + "\n- Calls are blocked until you restart.")
        self.assertTrue(any(p.startswith("unqualified fail-closed claim")
                            for p in fail_closed_claim_problems(
                                root_readme_units(mutated))))


if __name__ == "__main__":
    unittest.main()

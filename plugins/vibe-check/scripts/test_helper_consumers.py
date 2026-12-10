"""What each helper call's caller does when the helper cannot run (HELP-02,
D-05, D-06).

D-06 says a step whose helper could not run must never be reported as a
completed step: no success line, and no state or report written as if the
step ran. This module proves that consumer by consumer, for every helper call
in the shipped instruction files.

THE CLASSES (`consumer_class`). Each inventoried instruction-file call is put
in exactly one class by how its caller reacts to the call's exit status:
    if       the call is the tested condition of an `if`/`elif`, or an operand
             of a `||` list whose other side stops; a call that is not the
             last command of its pipeline counts only under `set -o pipefail`
    case-rc  the call's exit status is stored or read as `$?` in the same
             fence, and the fence branches on it in a `case`, or prints it for
             the prose to branch on
    bound    the operand is `$GUARD_PY`, `$CONFIG_PY` or `$SCORE_PY` (each
             already checks `[ -f "$VAR" ]` in the same call)
    prose    a `$VC_ROOT` command the prose tells the model to compose
    none     no branch at all: the fence ends with the call's output
The per-class counts, the `none` set (`NO_BRANCH_SITES`) and the `prose` set
(`PROSE_SITES`) are pinned, so a new unbranched call fails the lock
(`D06Classes`).

STOPPED VERSUS DONE (`D06Branching`). Every fence holding an `if` or
`case-rc` call has one row in `BRANCH_ROWS`. Each fence runs alone, in a
planted repository, under bash and zsh, two ways:
    cannot run  exactly as written with `VC_ROOT=""`: Python's own
                `can't open file` line is printed, `reported_done` is False,
                no planted marker is created, and no file of the repository
                (its `.git` folder and `.turingmind/` included) is created or
                changed
    stand-in    the same text with a `python3` shell function prepended that
                answers each script call with the row's success text and
                passes every inline `-c` program to the real interpreter:
                `reported_done` is True for every row, so the detector can
                tell a stopped step from a completed one

SILENT FENCES (`D06NoBranch`). Each of the eleven fences holding a `none`
call (`NO_BRANCH_FENCES`) prints none of its result lines and changes
nothing on disk when its helper cannot run. `NO_BRANCH_RULINGS` holds one
ruling per fence group and per prose `$VC_ROOT` site: `degrade` (the
documented 2.15.0 fallback continues), `stop`, or `informational` (a prose
command whose call text Tier A already refuses); each names the sentence
that states what the silence means, and `no_branch_sentence_problems` locks
it, with one removal mutant per sentence.

SAFE FALLBACKS (`D06Safety`). Each `degrade` ruling names, in
`SAFETY_TESTS`, the test that runs the shipped helpers and the live fences
(live plugin root, `python3 -E -s`) to show the fallback can only ask more:
empty collect values never keep an owner decision a real nearby edit
reopens and never let Close out write; a missing range line leaves nothing
that reads `diff_range` and nothing to record; a missing scope record never
lets the next pass start from the unrecorded commit. Each has a control
showing the opposite outcome.
"""

import ast
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import unittest
from collections import Counter, namedtuple
from unittest import mock

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import gitfixture  # noqa: E402  (shared temp-repo helper)
import test_cross_call_vars as tccv  # noqa: E402  (fence extraction)
import test_helper_invocation_safe as thi  # noqa: E402  (the call inventory)
import test_decision_continuity as tdc  # noqa: E402  (scored passes)
import test_scope_bind_prose as tsbp  # noqa: E402  (temp dirs, sentences)
import test_worktree_snap as tws  # noqa: E402  (the live snapshot chain)

CALL_TIMEOUT = 60
CANNOT_OPEN = "can't open file"
CLASSES = ("if", "case-rc", "bound", "prose", "none")


# --------------------------------------------------------------------------- #
# The classifier
# --------------------------------------------------------------------------- #

def _clean(unit):
    """`unit` with the same length and line breaks, where single-quoted text,
    backslash-escaped characters, comments and the `;`, `|` and `&` of
    double-quoted text are blanked, so the separators and parentheses left
    in it are shell syntax."""
    out = list(unit)
    i, n = 0, len(unit)
    in_double = False
    while i < n:
        ch = unit[i]
        if ch == "\\" and i + 1 < n:
            if unit[i + 1] != "\n":
                out[i] = out[i + 1] = " "
            i += 2
            continue
        if in_double:
            if ch == '"':
                in_double = False
            elif ch in ";|&":
                out[i] = " "
            i += 1
            continue
        if ch == '"':
            in_double = True
        elif ch == "'":
            j = unit.find("'", i + 1)
            j = n if j < 0 else j
            for k in range(i + 1, j):
                if out[k] != "\n":
                    out[k] = " "
            i = j + 1
            continue
        elif ch == "#" and (i == 0 or unit[i - 1] in " \t\n"):
            j = unit.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = " "
            i = j
            continue
        i += 1
    return "".join(out)


def statements(unit):
    """[(start, end)] spans of `unit` split into simple statements: at paren
    depth 0, a line break that does not continue the line (after `\\`, `|` or
    `&`), a `;`, or a `)` closing a `case` pattern ends a statement. A `&&`
    or `||` list stays one statement."""
    text = _clean(unit)
    spans, start, depth = [], 0, 0
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            if depth:
                depth -= 1
            else:
                spans.append((start, i))
                start = i + 1
        elif depth == 0 and ch == ";":
            spans.append((start, i))
            start = i + 1
        elif depth == 0 and ch == "\n":
            before = text[start:i].rstrip(" \t")
            if before.endswith(("\\", "|", "&")):
                continue
            spans.append((start, i))
            start = i + 1
    spans.append((start, len(text)))
    return [(s, e) for s, e in spans if text[s:e].strip()]


def _call_span(unit, line_index, operand):
    """(start, end) of the call on line `line_index` (0-based) of `unit`:
    from its interpreter word through its quoted operand."""
    lines = unit.split("\n")
    offset = sum(len(l) + 1 for l in lines[:line_index])
    line = lines[line_index]
    quoted = '"%s"' % operand
    at = line.find(quoted)
    if at < 0:
        raise AssertionError("operand %r not on line %d of the fence"
                             % (operand, line_index + 1))
    head = line.rfind("python3", 0, at)
    return offset + head, offset + at + len(quoted)


def _piped_after(text, end):
    """True when the command ending at `end` feeds a pipe (`|`, not `||`)
    within its own pipeline."""
    depth, i = 0, end
    while i < len(text):
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            if depth == 0:
                return False
            depth -= 1
        elif depth == 0 and text.startswith(("&&", "||"), i):
            return False
        elif depth == 0 and ch in ";\n":
            if ch == "\n" and text[:i].rstrip(" \t").endswith(("\\", "|")):
                i += 1
                continue
            return False
        elif depth == 0 and ch == "|":
            return True
        i += 1
    return False


_STOP_SIDE = re.compile(r"\|\|\s*(?:exit\b|\{)")
_STORE_RC = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)=\$\?\s*$")
_CASE_STATUS = re.compile(r"^\s*case\s+\"?\$\?\"?\s+in\b")


def classify_unit(unit, line_index, operand):
    """`if`, `case-rc` or `none` for the call of `operand` on line
    `line_index` (0-based) of the fence `unit`."""
    text = _clean(unit)
    start, end = _call_span(unit, line_index, operand)
    spans = statements(unit)
    at = [k for k, (s, e) in enumerate(spans) if s <= start < e]
    if not at:
        raise AssertionError("call outside every statement")
    k = at[0]
    s, e = spans[k]
    statement = text[s:e]
    head = statement.lstrip()
    piped = _piped_after(text, end)
    pipefail = "set -o pipefail" in text[:start]
    conditional = (head.startswith(("if ", "elif "))
                   or bool(_STOP_SIDE.search(text[end:e])))
    if conditional and (not piped or pipefail):
        return "if"
    if piped:
        return "none"
    rest = [text[a:b] for a, b in spans[k + 1:]]
    if rest and _CASE_STATUS.match(rest[0]):
        return "case-rc"
    stored = _STORE_RC.match(rest[0]) if rest else None
    if stored:
        name = re.escape(stored.group(1))
        branch = re.compile(r"^\s*case\s+\"?\$%s\"?\s+in\b" % name)
        printed = re.compile(r"^\s*(?:echo|printf)\b.*\$\{?%s\b" % name)
        for later in rest[1:]:
            if branch.match(later) or printed.match(later):
                return "case-rc"
    return "none"


def _fence_open(call):
    """The line number of the opening fence line of `call`'s fence."""
    return thi.fence_lines(tccv.read_rel(call.rel))[call.line]


def consumer_class(call):
    """The one class of an inventoried instruction-file call."""
    if call.operand in thi.BOUND_VARS:
        return "bound"
    if call.kind == "prose":
        return "prose"
    return classify_unit(call.unit, call.line - _fence_open(call) - 1,
                         call.operand)


def _fence_order(calls):
    """{rel: [(fence body, first script)]} in file order, for every fence
    holding a `$VC_ROOT` call."""
    order = {}
    for call in calls:
        if call.kind != "fence":
            continue
        items = order.setdefault(call.rel, [])
        if call.unit not in [u for u, _ in items]:
            items.append((call.unit, thi.target_name(call)))
    return order


def fence_key(call, calls=None):
    """(rel, first `$VC_ROOT` script of the fence, n-th fence of that file
    with that first script) for a fence call; stable across line moves."""
    order = _fence_order(thi.tier_a_calls() if calls is None else calls)
    seen = Counter()
    for unit, script in order.get(call.rel, []):
        if unit == call.unit:
            return (call.rel, script, seen[script])
        seen[script] += 1
    raise AssertionError("%s:%d is not a $VC_ROOT fence" % (call.rel,
                                                           call.line))


# The inventory by class. A new, moved or reclassified call changes a number.
EXPECTED_CLASSES = {
    "if": 56,
    "case-rc": 13,
    "bound": 10,
    "prose": 3,
    "none": 13,
}

# The `none` calls: (file, script, the line its fence prints when it runs).
# Thirteen calls in twelve fences (the two `gitguard.py notices` calls share
# the git-safety fence; the score fence's `codex_line.py` call joined in
# 71-10, ruling X-LINE).
NO_BRANCH_SITES = [
    ("phases/review/00-scope-all.md", "worktree_snap.py",
     "REVIEWED_SNAPSHOT="),
    ("phases/review/00-scope.md", "worktree_snap.py", "REVIEWED_SNAPSHOT="),
    ("phases/review/00-scope.md", "worktree_snap.py", "REVIEWED_SNAPSHOT="),
    ("phases/review/00-scope.md", "worktree_snap.py", "REVIEWED_SNAPSHOT="),
    ("phases/review/05-state.md", "scope_trust.py", "STOP_LINE="),
    ("phases/review/30-collect-score.md", "gitguard.py", "pass halted"),
    ("phases/review/30-collect-score.md", "gitguard.py", "pass halted"),
    ("phases/review/30-collect-score.md", "codex_line.py", "CODEX_LINE="),
    ("phases/review/30-collect-score.md", "worktree_snap.py",
     "REVIEWED_TREE="),
    ("phases/review/30-collect-score.md", "worktree_snap.py",
     "REVIEWED_TREE="),
    ("phases/review/30-collect-score.md", "worktree_snap.py",
     "REVIEWED_TREE="),
    ("phases/review/40-render.md", "scope_trust.py", "RANGE_LINE="),
    ("phases/review/45-persist.md", "scope_trust.py", "SCOPE_RECORD="),
]

# The `$VC_ROOT` commands the prose tells the model to compose.
PROSE_SITES = [
    ("phases/deep-review/2c-codex-kickoff.md", "codex_gate.py"),
    ("phases/review/40-render-all.md", "chunks.py"),
    ("phases/shared/90-finalize.md", "finalize_gate.py"),
]


def classified():
    """[(call, class)] for every inventoried instruction-file call."""
    return [(c, consumer_class(c)) for c in thi.instruction_calls()]


# --------------------------------------------------------------------------- #
# Running one fence alone
# --------------------------------------------------------------------------- #

# A `gh` that prints nothing and fails: no test reaches the network.
GH_STAND_IN = "gh() { return 1; }\n"

# The coverage-gate fence reads two shell arrays an environment cannot carry.
ARRAY_PREFIX = "TS_FOUND=(src/a.txt); TS_INJECTED=()\n"


def stand_in(answers):
    """Shell text defining a `python3` function: an inline program (any `-c`
    argument) runs on the real interpreter with its arguments, stdin and exit
    status untouched; a script call (an argument ending in `.py`) prints
    `answers[basename]` (default `{}`) and returns 0 without starting
    Python; anything else fails."""
    arms = "".join("      %s) printf '%%s\\n' %s ;;\n"
                   % (shlex.quote(name), shlex.quote(text))
                   for name, text in sorted(answers.items()))
    return ("python3() {\n"
            "  local vc_a\n"
            "  for vc_a in \"$@\"; do\n"
            "    if [ \"$vc_a\" = \"-c\" ]; then command python3 \"$@\"; "
            "return $?; fi\n"
            "  done\n"
            "  for vc_a in \"$@\"; do\n"
            "    case \"$vc_a\" in\n"
            "    *.py)\n"
            "      if [ -p /dev/stdin ]; then cat > /dev/null; fi\n"
            "      case \"${vc_a##*/}\" in\n"
            + arms +
            "      *) printf '%s\\n' '{}' ;;\n"
            "      esac\n"
            "      return 0 ;;\n"
            "    esac\n"
            "  done\n"
            "  echo \"stand-in python3: unexpected call\" >&2\n"
            "  return 127\n"
            "}\n")


def run_script(case, shell, script, cwd, env):
    """`script` written to a file and run by `shell` (zsh with -f, so no
    startup file runs) with stdin at /dev/null -> (rc, stdout, stderr)."""
    folder = tsbp._temp_dir(case, "consumer-script-")
    path = os.path.join(folder, "fence.sh")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(script + "\n")
    argv = [shell, "-f", path] if shell == thi.ZSH else [shell, path]
    proc = subprocess.run(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=CALL_TIMEOUT)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


# Git rewrites its index on a read; nothing else may change.
TREE_NOISE = (".git/index",)


def tree_state(root):
    """{relative path: sha256 of the bytes, or 'dir'} for everything under
    `root`, `.git` and `.turingmind` included, minus TREE_NOISE."""
    state = {}
    for folder, dirs, files in os.walk(root):
        for name in dirs:
            rel = os.path.relpath(os.path.join(folder, name), root)
            state[rel] = "dir"
        for name in files:
            path = os.path.join(folder, name)
            rel = os.path.relpath(path, root)
            if rel in TREE_NOISE:
                continue
            if os.path.islink(path):
                state[rel] = "link:" + os.readlink(path)
                continue
            with open(path, "rb") as fh:
                state[rel] = hashlib.sha256(fh.read()).hexdigest()
    return state


STATE_REL = ".turingmind/state/s.json"
REVIEW_REL = ".turingmind/REVIEW.md"
FIXTURE_FILES = {STATE_REL: "{}\n", REVIEW_REL: "# Review\n\nPhase 69\n"}
FILE_VARS = thi.DIFF_FILE_VARS + ("LEGACY_STATE_FILE", "verdictfile")


def consumer_repo(case):
    """A PlantedRepo whose `.turingmind/` holds the files the fences read
    (an empty state file and a REVIEW.md), committed."""
    planted = thi.PlantedRepo(case)
    for rel, data in FIXTURE_FILES.items():
        gitfixture.write(planted.repo, rel, data)
    gitfixture.git(planted.repo, "add", "-A")
    gitfixture.git(planted.repo, "commit", "-qm", "fixture files")
    return planted


def fence_env(case, planted, root, extra=None):
    """The planted environment with the variables earlier fences bind: the
    plugin root (`VC_ROOT`, `CLAUDE_PLUGIN_ROOT`), the state file, the
    inputs of the JSON fences, and temp file names outside the repo."""
    files = tsbp._temp_dir(case, "consumer-files-")
    env = planted.env({"VC_ROOT": root, "CLAUDE_PLUGIN_ROOT": root,
                       "VIBE_CHECK_PLUGIN_ROOT": "",
                       "STATE_FILE": STATE_REL, "FINALIZE_MODE": "0"})
    env.update(thi.DIFF_JSON_INPUTS)
    for name in FILE_VARS:
        env[name] = os.path.join(files, name.lower())
    env.update(extra or {})
    return env


# --------------------------------------------------------------------------- #
# The branching-fence table
# --------------------------------------------------------------------------- #

BranchRow = namedtuple("BranchRow", "rel script index substitutions env "
                                    "halt_literal done_literal done_stub")

A = (("<A>", "1"),)
CODEX_FILL = (
    ("<mode>", "all"),
    ("<gsd-range only: the phase's start ref>", ""),
    ("<range only: the text before the .. or ... of the RANGE= literal>",
     ""),
    ("<range only: the text after it>", ""),
    ('<pr only: headRefOid from gh pr view "<pr-ref>" --json '
     'headRefOid,baseRefName,baseRefOid>', ""),
    ("<pr only: the local ref for baseRefName>", ""),
    ("<pr only: baseRefOid>", ""),
)
TARGET_FILL = (("<kind>", "default"), ("<finalize-mode>", "0"),
               ("<review|deep-review>", "review"))
WIDER_FILL = (("<default|gsd>", "default"), ("<saved-sha>", "HEAD"),
              ("<phase-start-sha>", "HEAD"))
STATEPATH_ANSWER = {"statepath.py":
                    '{"current_path": ".turingmind/state/all.json", '
                    '"reason": ""}'}
PHASE_ANSWER = {"scope_bind.py": ".planning/phases/01-x"}
# The HEAD-blob read (headblob.py, 71-09): one fence in each of four files.
PATHS_FILL = (("<paths-file>", "paths.json"),)
HEADBLOB_HALT = "headblob.py failed"
HEADBLOB_DONE = "HEAD_BLOBS="


def _row(rel, script, index, substitutions=(), env=None, halt=None,
         done=None, stub=None):
    return BranchRow(rel, script, index, tuple(substitutions), env or {},
                     halt, done, stub or {})


FIX = "agents/fix.md"
LOOP = "phases/review/50-fix-loop.md"
FIN = "phases/shared/90-finalize.md"
STATE = "phases/review/05-state.md"

BRANCH_ROWS = [
    _row(FIX, "fixstage.py", 0, halt="fixstage begin refused",
         done="attempt opened"),
    _row(FIX, "fixstage.py", 1, A, halt="snapshot/baseline refused"),
    _row(FIX, "fixstage.py", 2, A, halt="seal refused"),
    _row(FIX, "fixcheck.py", 0, A, done="after-check exit 0"),
    _row(FIX, "fixstage.py", 3, A, halt="undo refused", done="undone"),
    _row(FIX, "fixstage.py", 4, A, halt="commit refused",
         done="committed — record applied"),
    _row("phases/deep-review/01d-coverage.md", "coverage_gate.py", 0,
         halt="coverage gate failed"),
    _row("phases/deep-review/2c-codex-kickoff.md", "codex_gate.py", 0,
         CODEX_FILL, halt="__CODEX_GATE_FAILED__", done="CODEX_DECISION="),
    _row("phases/deep-review/30-codex-collect.md", "codex_translate.py", 0,
         (("<printed in Phase 2c step 3>", "/nonexistent-codex-dir"),
          ("<the Phase-0 range arguments>", "HEAD")),
         halt="__CODEX_UNTRANSLATABLE__"),
    _row("phases/review/00-scope-all.md", "select_files.py", 0,
         (("<narrow>", ""),), halt="selection failed"),
    _row("phases/review/00-scope.md", "scope_bind.py", 0,
         (("<PR reference as typed>", "1"),)),
    _row("phases/review/00-scope.md", "scope_bind.py", 1,
         (("<range as typed>", "HEAD~1..HEAD"),)),
    _row("phases/review/00-scope.md", "prhead.py", 0,
         (("<pr-ref>", "1"), ("<pr-target>", "1")), halt="Review halted",
         done="PR_HEAD_CHECK=match",
         stub={"prhead.py": "PR_HEAD_CHECK=match"}),
    _row("phases/review/00-scope.md", "scope_bind.py", 2,
         (("<arg>", "1"),), halt="Review halted", done="PHASE_DIR=",
         stub=PHASE_ANSWER),
    _row("phases/review/02-chunk-plan.md", "chunks.py", 0,
         halt="chunk planning failed"),
    _row("phases/review/03-estimate-gate.md", "chunks.py", 0,
         halt="estimate arithmetic failed"),
    _row("phases/review/05-state-all.md", "statepath.py", 0,
         (("<narrow>", ""),), halt="could not be resolved",
         done="STATE_FILE=", stub=STATEPATH_ANSWER),
    _row("phases/review/05-state-all.md", "scope_bind.py", 0,
         (("<narrow>", ""), ("<finalize-mode>", "0"),
          ("<review|deep-review>", "review"))),
    _row(STATE, "review_archive.py", 0, halt="Review stopped"),
    _row(STATE, "scope_bind.py", 0, TARGET_FILL + (("<value>", "x"),)),
    _row(STATE, "scope_trust.py", 0, halt="Review halted"),
    _row(STATE, "scope_trust.py", 1, WIDER_FILL, halt="Review halted"),
    _row(STATE, "scope_trust.py", 2,
         WIDER_FILL + (("<saved|wider>", "saved"),), halt="Review halted"),
    _row(STATE, "carry_state.py", 0, halt="I'm uncertain"),
    _row(STATE, "carry_state.py", 1, halt="I'm uncertain"),
    _row(STATE, "headblob.py", 0, PATHS_FILL, halt=HEADBLOB_HALT,
         done=HEADBLOB_DONE),
    _row("phases/review/20-dispatch.md", "headblob.py", 0, PATHS_FILL,
         halt=HEADBLOB_HALT, done=HEADBLOB_DONE),
    _row(STATE, "gitsnap.py", 0, halt="could not be taken",
         done="git-safety snapshot taken"),
    _row("phases/review/10-triage.md", "gitsnap.py", 0,
         halt="could not be taken", done="git-safety snapshot taken"),
    _row("phases/review/30-collect-score.md", "gitsnap.py", 0,
         halt="pass halted"),
    _row("phases/review/30-collect-score.md", "headblob.py", 0, PATHS_FILL,
         halt=HEADBLOB_HALT, done=HEADBLOB_DONE),
    _row("phases/review/30-collect-score.md", "diff_ranges.py", 0,
         (("<range source>", "git diff --no-color HEAD"),),
         halt="Review halted"),
    _row("phases/review/40-render-all.md", "coverage.py", 0,
         halt="coverage.py failed"),
    _row("phases/review/40-render-all.md", "dedup.py", 0,
         halt="dedup.py failed"),
    _row("phases/review/45-persist.md", "scope_bind.py", 0,
         (("<kind>", "default"), ("<value>", "x"))),
    _row(LOOP, "batch_card.py", 0, (("<subset path>", "src/a.txt"),),
         halt="batch_card.py refused"),
    _row(LOOP, "batch_card.py", 1, halt="batch_card.py refused"),
    _row(LOOP, "batch_card.py", 2, halt="suggestion refused"),
    _row(LOOP, "batch_card.py", 3, halt="batch_card.py refused"),
    _row(LOOP, "batch_card.py", 4, halt="nothing was recorded"),
    _row(LOOP, "carry_state.py", 0, halt="carry_state.py refused"),
    _row(LOOP, "batch_card.py", 5, halt="nothing was recorded"),
    _row(LOOP, "batch_card.py", 6, halt="nothing was recorded"),
    _row(LOOP, "fixstage.py", 0, halt="could not run",
         done="fix preflight passed"),
    _row(LOOP, "batch_card.py", 7, halt="batch_card.py refused"),
    _row(LOOP, "headblob.py", 0, PATHS_FILL, halt=HEADBLOB_HALT,
         done=HEADBLOB_DONE),
    _row(LOOP, "carry_state.py", 1, halt="carry_state.py refused"),
    _row(LOOP, "fixstage.py", 1, halt="could not run",
         done="fix preflight passed"),
    _row(LOOP, "fixstage.py", 2, halt="fixstage begin refused",
         done="attempt opened"),
    _row(LOOP, "fixstage.py", 3, A, halt="snapshot/baseline refused"),
    _row(LOOP, "fixstage.py", 4, A, halt="seal refused"),
    _row(LOOP, "fixcheck.py", 0, A, done="after-check exit 0"),
    _row(LOOP, "fixstage.py", 5, A, halt="undo refused", done="undone"),
    _row(LOOP, "fixstage.py", 6, A, halt="commit refused",
         done="committed — record applied"),
    _row(FIN, "finalize_inputs.py", 0, (("<true|false>", "false"),),
         halt="I'm uncertain"),
    _row(FIN, "review_archive.py", 0, halt="Finalize stopped",
         done="state archived as"),
    _row(FIN, "batch_card.py", 0, halt="I'm uncertain"),
    _row(FIN, "batch_card.py", 1, halt="suggestion refused"),
    _row(FIN, "batch_card.py", 2, halt="nothing was recorded"),
    _row(FIN, "batch_card.py", 3, halt="nothing was recorded"),
    _row(FIN, "batch_card.py", 4, halt="nothing was recorded"),
    _row(FIN, "carry_state.py", 0, halt="carry_state.py refused"),
    _row(FIN, "finalize_gate.py", 0, halt="Finalize stopped"),
]


def branching_fences():
    """{fence key: fence body} for every fence holding an `if` or `case-rc`
    call, from the inventory."""
    found = {}
    tier_a = thi.tier_a_calls()
    for call, cls in classified():
        if cls in ("if", "case-rc"):
            found[fence_key(call, tier_a)] = call.unit
    return found


def row_key(row):
    return (row.rel, row.script, row.index)


def reported_done(result, row):
    """True when the fence's result reads as a completed step: exit 0, no
    stop-arm text (`halt_literal`), and the success text when the row names
    one (`done_literal`)."""
    rc, out, err = result
    both = out + err
    if rc != 0:
        return False
    if row.halt_literal is not None and row.halt_literal in both:
        return False
    if row.done_literal is not None and row.done_literal not in both:
        return False
    return True


def fence_script(body, row, answers=None):
    """The runnable text of a table fence: `gh` stand-in, the array prefix,
    the stand-in `python3` when `answers` is given, then the fence with the
    row's placeholders filled."""
    text = tccv.substitute(body, row.substitutions) if row.substitutions \
        else body
    head = GH_STAND_IN + ARRAY_PREFIX
    if answers is not None:
        head += stand_in(answers)
    return head + text


class D06Classes(unittest.TestCase):
    """Every inventoried call is in exactly one pinned class."""

    def test_every_call_has_one_class(self):
        rows = classified()
        counts = Counter(cls for _, cls in rows)
        for _, cls in rows:
            self.assertIn(cls, CLASSES)
        self.assertEqual(dict(counts), EXPECTED_CLASSES)
        total = sum(thi.EXPECTED_COUNTS.values()) - 1   # minus the hook
        self.assertEqual(sum(EXPECTED_CLASSES.values()), total)
        self.assertEqual(len(rows), total)

    def test_no_branch_and_prose_sets_are_pinned(self):
        rows = classified()
        none = sorted((c.rel, thi.target_name(c)) for c, cls in rows
                      if cls == "none")
        self.assertEqual(none, sorted((r, s) for r, s, _ in NO_BRANCH_SITES))
        fences = {(c.rel, c.unit) for c, cls in rows if cls == "none"}
        self.assertEqual(len(fences), 12)
        prose = sorted((c.rel, thi.target_name(c)) for c, cls in rows
                       if cls == "prose")
        self.assertEqual(prose, sorted(PROSE_SITES))
        for c, cls in rows:
            if cls == "prose":
                self.assertTrue(c.operand.startswith("$VC_ROOT/"), c)

    def test_classifier_mutants(self):
        call = 'python3 -E -s "$VC_ROOT/scripts/x.py"'
        operand = "$VC_ROOT/scripts/x.py"
        cases = [
            # piped into another command, no pipefail: the `if` tests grep
            ("if %s | grep -q ok; then :; else exit 1; fi" % call, 0,
             "none"),
            # the same pipeline under pipefail
            ("set -o pipefail\nif %s | grep -q ok; then :; else exit 1; fi"
             % call, 1, "if"),
            # last in the pipeline of a condition substitution, pipefail on
            ("set -o pipefail\nif X=$(printf a | %s); then :; else\n"
             "  exit 1\nfi" % call, 1, "if"),
            # stored and branched on
            ('%s; rc=$?\ncase "$rc" in\n  0) echo ok ;;\n  *) exit 1 ;;\n'
             "esac" % call, 0, "case-rc"),
            # stored but never read
            ("%s; rc=$?\necho done" % call, 0, "none"),
            # a bare call on its own line
            ("GREPO=$(pwd)\n%s take --root \"$GREPO\"" % call, 1, "none"),
            # a stop side on a `||` list
            ("%s || exit 1" % call, 0, "if"),
            # a `||` whose other side does not stop
            ("%s || true" % call, 0, "none"),
            # inside a case arm, no branch on its status
            ('case "$rc" in\n  0) %s --a ;;\n  *) %s --b; echo halted ;;\n'
             "esac" % (call, call), 1, "none"),
        ]
        for unit, line_index, want in cases:
            with self.subTest(unit=unit):
                self.assertEqual(classify_unit(unit, line_index, operand),
                                 want)


class D06Branching(unittest.TestCase):
    """Every `if` and `case-rc` fence stops without claiming completion when
    its helper cannot run, and reads as completed with a stand-in helper."""

    @classmethod
    def setUpClass(cls):
        cls.fences = branching_fences()

    def _body(self, row):
        self.assertIn(row_key(row), self.fences, row)
        return self.fences[row_key(row)]

    def test_table_covers_every_branching_fence(self):
        table = [row_key(r) for r in BRANCH_ROWS]
        self.assertEqual(len(table), len(set(table)))
        self.assertEqual(set(table), set(self.fences))

    def test_a_helper_that_cannot_run_is_never_reported_done(self):
        planted = consumer_repo(self)
        for row in BRANCH_ROWS:
            body = self._body(row)
            for shell in thi.SHELLS:
                with self.subTest(fence=row_key(row), shell=shell):
                    planted.reset()
                    before = tree_state(planted.repo)
                    env = fence_env(self, planted, "", row.env)
                    result = run_script(self, shell, fence_script(body, row),
                                        planted.repo, env)
                    rc, out, err = result
                    self.assertEqual(planted.seen(), [], err)
                    self.assertIn(CANNOT_OPEN, err)
                    self.assertFalse(reported_done(result, row), result)
                    self.assertEqual(tree_state(planted.repo), before)

    def test_the_detector_sees_a_completed_step(self):
        planted = consumer_repo(self)
        for row in BRANCH_ROWS:
            body = self._body(row)
            for shell in thi.SHELLS:
                with self.subTest(fence=row_key(row), shell=shell):
                    for rel, data in FIXTURE_FILES.items():
                        gitfixture.write(planted.repo, rel, data)
                    env = fence_env(self, planted, tccv.PLUGIN_ROOT, row.env)
                    result = run_script(
                        self, shell, fence_script(body, row, row.done_stub),
                        planted.repo, env)
                    self.assertTrue(reported_done(result, row), result)

    def test_the_stub_passes_inline_programs_through(self):
        planted = consumer_repo(self)
        script = os.path.join(planted.marker_dir, "..", "probe.py")
        with open(script, "w", encoding="utf-8") as fh:
            fh.write(thi._planted_source(os.path.join(planted.marker_dir,
                                                      thi.MAIN_RAN)))
        text = (stand_in({"probe.py": "STUB_ANSWER"})
                + "python3 -I -c 'print(6*7)'\n"
                + "python3 -I -c 'import sys; sys.exit(3)'; echo rc=$?\n"
                + "printf 'in' | python3 -I -c "
                  "'import sys; print(sys.stdin.read())'\n"
                + "python3 -E -s %s\n" % shlex.quote(script))
        for shell in thi.SHELLS:
            with self.subTest(shell=shell):
                planted.reset()
                rc, out, err = run_script(self, shell, text, planted.repo,
                                          planted.env())
                self.assertEqual(rc, 0, err)
                self.assertEqual(out.splitlines(),
                                 ["42", "rc=3", "in", "STUB_ANSWER"])
                self.assertEqual(planted.seen(), [])



# --------------------------------------------------------------------------- #
# The fences with no branch, and what the text says their silence means
# --------------------------------------------------------------------------- #

NoBranchFence = namedtuple("NoBranchFence", "key literals substitutions env",
                           defaults=(None,))

SNAP_LITERALS = ("REVIEWED_SNAPSHOT=",)
COLLECT_LITERALS = ("REVIEWED_TREE=", "NEARBY_LINE_RANGES=",
                    "REMOVED_LINE_RANGES=")
SCOPE = "phases/review/00-scope.md"
COLLECT = "phases/review/30-collect-score.md"
RENDER = "phases/review/40-render.md"
PERSIST = "phases/review/45-persist.md"
GIT_SAFETY_KEY = (COLLECT, "gitsnap.py", 0)
GIT_SAFETY_HALT = "pass halted"

NO_BRANCH_FENCES = [
    NoBranchFence((SCOPE, "worktree_snap.py", 0), SNAP_LITERALS, ()),
    # The PR-head fence starts with prhead.py since 71-10 (ruling
    # PR-CARRY-FIX); its snapshot call is still the no-branch one.
    NoBranchFence((SCOPE, "prhead.py", 0), SNAP_LITERALS,
                  (("<pr-ref>", "1"), ("<pr-target>", "1"))),
    NoBranchFence((SCOPE, "worktree_snap.py", 1), SNAP_LITERALS,
                  (("<range>", "HEAD"),)),
    NoBranchFence(("phases/review/00-scope-all.md", "worktree_snap.py", 0),
                  SNAP_LITERALS, ()),
    NoBranchFence((COLLECT, "worktree_snap.py", 0), COLLECT_LITERALS,
                  (("<REVIEWED_SNAPSHOT>", ""),)),
    NoBranchFence((COLLECT, "worktree_snap.py", 1), COLLECT_LITERALS,
                  (("<REVIEWED_SNAPSHOT>", ""), ("<range>", "HEAD"))),
    NoBranchFence((COLLECT, "worktree_snap.py", 2), COLLECT_LITERALS,
                  (("<REVIEWED_SNAPSHOT>", ""), ("<pr-ref>", "1"))),
    NoBranchFence((STATE, "scope_trust.py", 3), ("STOP_LINE=",),
                  (("<default|gsd>", "default"), ("<pass-number>", "2"),
                   ("<scope-basis>", "trusted"),
                   ("<last-reviewed-sha>", "HEAD"))),
    NoBranchFence((RENDER, "scope_trust.py", 0),
                  ("RANGE_LINE=", "DIFF_RANGE="),
                  (("<default|gsd|range|pr|all>", "default"),
                   ("<pass-number>", "1"), ("<scope-basis>", "first-pass"),
                   ("<effective-base-sha>", ""))),
    NoBranchFence((PERSIST, "scope_trust.py", 0), ("SCOPE_RECORD=",),
                  (("<default|gsd>", "default"), ("<head-sha>", "HEAD"))),
    NoBranchFence(GIT_SAFETY_KEY, ("Blocked:",), ()),
    # The score fence's Codex-line call (71-10, ruling X-LINE): the scorer
    # must run first, so the live score.py and an envelope are bound.
    NoBranchFence((COLLECT, "codex_line.py", 0), ("CODEX_LINE=",),
                  (("<review|deep-review>", "deep-review"),
                   ("<codex-outcome>", "off"), ("<codex-detail>", ""),
                   ("<codex-mode>", "off")),
                  {"SCORE_PY": os.path.join(SCRIPTS_DIR, "score.py"),
                   "FINDINGS_ENVELOPE_JSON":
                       '{"command": "deep-review", "findings": []}'}),
]

# One ruling per fence group (rows 1-4, 5-7, 8, 9, 10 and 11 of the plan's
# table) and per prose site. `fragments` are the (file, words) of the
# sentence that states what the silence means; `silent` is the (file,
# literal) whose STOP sentence must trigger on the result line alone
# ("If the fence prints no `<literal>` line" ... "STOP"): a refusal line is
# not the result line, so it must not read as a reason to continue
# (69-REVIEW WR-01).
Ruling = namedtuple("Ruling", "name kind mode fences fragments silent")

INFORMATIONAL_SITES = [
    # 90-finalize.md:53, 2c-codex-kickoff.md:97, 40-render-all.md:41
    ("phases/shared/90-finalize.md", "finalize_gate.py"),
    ("phases/deep-review/2c-codex-kickoff.md", "codex_gate.py"),
    ("phases/review/40-render-all.md", "chunks.py"),
]

NO_BRANCH_RULINGS = [
    Ruling("snapshot-take", "degrade", "CITE",
           tuple(f.key for f in NO_BRANCH_FENCES[:4]),
           ((COLLECT, "(empty if it printed none)"),), None),
    Ruling("snapshot-collect", "degrade", "ADD",
           tuple(f.key for f in NO_BRANCH_FENCES[4:7]),
           ((COLLECT, "none of the three lines"),), None),
    Ruling("stop-line", "stop", "ADD", (NO_BRANCH_FENCES[7].key,),
           ((STATE, "If the fence prints no `STOP_LINE=` line"),),
           (STATE, "STOP_LINE=")),
    Ruling("range-line", "degrade", "CITE", (NO_BRANCH_FENCES[8].key,),
           ((RENDER, "If the fence exits non-zero, render "
                     "`Reviewed: range could not be read`"),
            (PERSIST, "copy it, never compute or edit it")), None),
    Ruling("scope-record", "degrade", "ADD", (NO_BRANCH_FENCES[9].key,),
           ((PERSIST, "no `SCOPE_RECORD=` line"),), None),
    Ruling("git-safety", "stop", "CITE", (GIT_SAFETY_KEY,),
           ((COLLECT, "`gitsnap.py compare` exited 2, or any other non-zero "
                      "code"),), None),
    Ruling("finalize-gate-prose", "informational", "CITE",
           (INFORMATIONAL_SITES[0],),
           ((INFORMATIONAL_SITES[0][0], "(exit 0 = a Phase-53 close)"),),
           None),
    Ruling("codex-gate-prose", "informational", "CITE",
           (INFORMATIONAL_SITES[1],),
           ((INFORMATIONAL_SITES[1][0], "Never launch on a gate failure"),),
           None),
    Ruling("codex-line", "degrade", "ADD", (NO_BRANCH_FENCES[11].key,),
           ((RENDER, "render the fixed text `Codex: status line could not "
                     "be generated` in its place"),), None),
    Ruling("chunk-budgets-prose", "informational", "CITE",
           (INFORMATIONAL_SITES[2],),
           ((INFORMATIONAL_SITES[2][0], "never re-type them"),), None),
]

# Each `degrade` ruling -> the D06Safety tests that prove the fallback safe.
SAFETY_TESTS = {
    "snapshot-take": ("test_take_then_collect_degrades_to_nothing_recorded",
                      "test_empty_collect_values_cannot_keep_a_decision",
                      "test_empty_collect_values_cannot_close_out"),
    "snapshot-collect": ("test_empty_collect_values_cannot_keep_a_decision",
                         "test_empty_collect_values_cannot_close_out"),
    "range-line": ("test_missing_range_line_cannot_vouch_for_a_range",),
    "scope-record": (
        "test_missing_scope_record_cannot_start_the_next_pass_from_it",),
    "codex-line": ("test_missing_codex_line_keeps_the_scorer_result",),
}


def _problem(ruling, rel, fragment):
    return "%s: %s holds no sentence stating %r" % (ruling.name, rel,
                                                    fragment)


# The 69-05 wording of the stop-line sentence, which a model could read as
# "Python's refusal line was printed, so do not stop" (69-REVIEW WR-01).
OLD_STOP_LINE_SENTENCE = (
    "If the fence prints neither a `STOP_LINE=` line nor a refusal, STOP: it "
    "has not run, and the \"No new changes\" line is never written by hand.")


def result_line_stop_holds(texts, silent):
    """True when the file of `silent` = (rel, literal) holds a sentence that
    STOPs on "If the fence prints no `<literal>` line", with no second
    condition next to the result line."""
    rel, literal = silent
    trigger = "If the fence prints no `%s` line" % literal
    return any(trigger in s and "STOP" in s and " nor " not in s
               for s in tsbp._sentences(texts.get(rel, "")))


def no_branch_sentence_problems(texts, rulings=NO_BRANCH_RULINGS):
    """One problem per (ruling, fragment) whose file holds no sentence with
    that fragment; for a ruling with a `silent` literal the sentence must
    also STOP on the missing result line alone (`result_line_stop_holds`)."""
    problems = []
    for ruling in rulings:
        for rel, fragment in ruling.fragments:
            text = texts.get(rel, "")
            found = any(fragment in s for s in tsbp._sentences(text))
            if found and ruling.silent is not None:
                found = result_line_stop_holds(texts, ruling.silent)
            if not found:
                problems.append(_problem(ruling, rel, fragment))
    return problems


def ruling_texts(rulings=NO_BRANCH_RULINGS):
    """{rel: live text} for every file a ruling names."""
    rels = {rel for r in rulings for rel, _ in r.fragments}
    return {rel: tccv.read_rel(rel) for rel in rels}


def remove_sentence(text, fragment):
    """`text` without the one sentence holding `fragment`."""
    found = [s for s in tsbp._sentences(text) if fragment in s]
    if len(found) != 1:
        raise AssertionError("%d sentences hold %r (want 1)"
                             % (len(found), fragment))
    return text.replace(found[0], "", 1)


def _prose_line(site, calls):
    """The line of the prose call `site` = (rel, script) in `calls`."""
    lines = [c.line for c in calls if c.kind == "prose"
             and (c.rel, thi.target_name(c)) == site]
    return lines[0] if len(lines) == 1 else None


def safety_problems(rulings=NO_BRANCH_RULINGS, safety=SAFETY_TESTS,
                    tier_a=None, calls=None, test_class=None):
    """Problems with the degrade-to-fixture and informational rules: a
    `degrade` ruling with no safety test, or one naming a method D06Safety
    lacks; an `informational` set other than INFORMATIONAL_SITES; an
    informational ruling with a safety entry, outside PROSE_SITES, or whose
    call (matched by file and line) is not in the Tier A selection."""
    tier_a = thi.tier_a_calls() if tier_a is None else tier_a
    calls = thi.instruction_calls() if calls is None else calls
    test_class = D06Safety if test_class is None else test_class
    problems = []
    for ruling in rulings:
        if ruling.kind == "degrade":
            names = safety.get(ruling.name, ())
            if not names:
                problems.append("%s: degrade ruling names no safety test"
                                % ruling.name)
            for name in names:
                if not callable(getattr(test_class, name, None)):
                    problems.append("%s: safety test %s does not exist"
                                    % (ruling.name, name))
    info = [r for r in rulings if r.kind == "informational"]
    sites = [r.fences[0] for r in info]
    if sorted(sites) != sorted(INFORMATIONAL_SITES):
        problems.append("informational rulings %r != %r"
                        % (sorted(sites), sorted(INFORMATIONAL_SITES)))
    tier_a_lines = {(c.rel, c.line) for c in tier_a}
    for ruling in info:
        site = ruling.fences[0]
        if ruling.name in safety:
            problems.append("%s: informational ruling has a safety entry"
                            % ruling.name)
        if tuple(site) not in [tuple(p) for p in PROSE_SITES]:
            problems.append("%s: not a prose site" % ruling.name)
        line = _prose_line(tuple(site), calls)
        if line is None or (site[0], line) not in tier_a_lines:
            problems.append("%s: %s:%s is not a Tier A call"
                            % (ruling.name, site[0], line))
    return problems


class D06NoBranch(unittest.TestCase):
    """Each fence with no branch prints nothing and changes nothing when its
    helper cannot run, and the text says what that silence means."""

    def test_rulings_cover_every_no_branch_fence(self):
        rows = classified()
        tier_a = thi.tier_a_calls()
        live = {fence_key(c, tier_a) for c, cls in rows if cls == "none"}
        walked = [f.key for f in NO_BRANCH_FENCES]
        self.assertEqual(len(walked), len(set(walked)))
        self.assertEqual(set(walked), live)
        ruled = [k for r in NO_BRANCH_RULINGS if r.kind != "informational"
                 for k in r.fences]
        self.assertEqual(sorted(ruled), sorted(walked))

    def test_silent_fence_prints_no_result_line(self):
        planted = consumer_repo(self)
        bodies = {}
        tier_a = thi.tier_a_calls()
        for call in tier_a:
            if call.kind == "fence":
                bodies.setdefault(fence_key(call, tier_a), call.unit)
        for fence in NO_BRANCH_FENCES:
            body = bodies[fence.key]
            if fence.substitutions:
                body = tccv.substitute(body, fence.substitutions)
            for shell in thi.SHELLS:
                with self.subTest(fence=fence.key, shell=shell):
                    planted.reset()
                    before = tree_state(planted.repo)
                    env = fence_env(self, planted, "", fence.env)
                    rc, out, err = run_script(
                        self, shell, GH_STAND_IN + body, planted.repo, env)
                    for literal in fence.literals:
                        self.assertNotIn(literal, out)
                    self.assertIn(CANNOT_OPEN, err)
                    self.assertEqual(planted.seen(), [], err)
                    if fence.key == GIT_SAFETY_KEY:
                        self.assertIn(GIT_SAFETY_HALT, out)
                    self.assertEqual(tree_state(planted.repo), before)

    def test_every_silent_fence_has_its_stated_outcome(self):
        self.assertEqual(no_branch_sentence_problems(ruling_texts()), [])

    def test_stop_line_sentence_triggers_on_the_result_line_only(self):
        texts = ruling_texts()
        self.assertNotIn(OLD_STOP_LINE_SENTENCE, texts[STATE])
        stop_line = [r for r in NO_BRANCH_RULINGS if r.name == "stop-line"]
        self.assertEqual(len(stop_line), 1)
        mine = _problem(stop_line[0], STATE, stop_line[0].fragments[0][1])
        new = [s for s in tsbp._sentences(texts[STATE])
               if stop_line[0].fragments[0][1] in s]
        self.assertEqual(len(new), 1)
        for name, sentence in (
                ("69-05 wording", OLD_STOP_LINE_SENTENCE),
                ("refusal as a second condition",
                 new[0].replace("` line (", "` line nor a refusal (", 1)),
                ("no STOP", new[0].replace("STOP", "Continue", 1))):
            with self.subTest(mutant=name):
                self.assertNotEqual(sentence, new[0])
                mutated = dict(texts)
                mutated[STATE] = texts[STATE].replace(new[0], sentence, 1)
                self.assertIn(mine, no_branch_sentence_problems(mutated))

    def test_mutant_removing_each_sentence_trips(self):
        texts = ruling_texts()
        base = no_branch_sentence_problems(texts)
        for ruling in NO_BRANCH_RULINGS:
            for rel, fragment in ruling.fragments:
                with self.subTest(ruling=ruling.name, fragment=fragment):
                    mine = _problem(ruling, rel, fragment)
                    self.assertNotIn(mine, base,
                                     "the sentence is not in the file yet")
                    mutated = dict(texts)
                    mutated[rel] = remove_sentence(texts[rel], fragment)
                    after = no_branch_sentence_problems(mutated)
                    self.assertEqual([p for p in after if p == mine], [mine])
                    self.assertEqual([p for p in after if p != mine], base)


def live_score(envelope):
    """`envelope` through the shipped score.py as the scorer fence runs it
    (`python3 -E -s <live score.py>`, envelope on stdin) -> the parsed
    result."""
    env = {k: v for k, v in tsbp.clean_env().items()
           if not k.startswith("PYTHON")}
    proc = subprocess.run(
        ["python3", "-E", "-s", thi.live_script("score.py")],
        input=json.dumps(envelope).encode(), capture_output=True, env=env,
        timeout=CALL_TIMEOUT)
    if proc.returncode != 0:
        raise AssertionError("score.py exited %d: %s"
                             % (proc.returncode, proc.stderr.decode()))
    return json.loads(proc.stdout)


def reasked(state):
    """The hashes whose decision this pass re-asks (`snapshot.nearby_at` is
    the last pass)."""
    last = state["passes"][-1]
    n = last["pass_number"]
    return {f["stable_hash"] for f in last["findings"]
            if (f.get("snapshot") or {}).get("nearby_at") == n}


FINALIZE_FILL = (("<true|false>", "false"),)
RECORD_FILL_MODE = ("<default|gsd>", "default")


def printed_lines(stdout, *keys):
    """The lines of `stdout` that start with one of `keys`."""
    return [l for l in stdout.splitlines() if l.startswith(keys)]


def shipped_diff_range_readers(sources):
    """[(name, line)] of every string constant `diff_range` in {name:
    Python source}."""
    found = []
    for name, source in sorted(sources.items()):
        for node in ast.walk(ast.parse(source)):
            if (isinstance(node, ast.Constant) and node.value == "diff_range"):
                found.append((name, node.lineno))
    return found


def shipped_sources():
    folder = os.path.join(tccv.PLUGIN_ROOT, "scripts")
    sources = {}
    for name in sorted(os.listdir(folder)):
        if name.endswith(".py") and not name.startswith("test_"):
            with open(os.path.join(folder, name), encoding="utf-8") as fh:
                sources[name] = fh.read()
    return sources


class D06Safety(tws._Chain):
    """Each "continue with a fallback" ruling, run on the real helpers and
    the live fences with the live plugin root: the fallback may ask more,
    never keep a decision, write a Close out or trust a range the helper did
    not print. Each test holds a control showing the opposite outcome."""

    def setUp(self):
        super().setUp()
        patch = mock.patch.object(tdc.score, "run", live_score)
        patch.start()
        self.addCleanup(patch.stop)

    # -- helpers ---------------------------------------------------------- #
    def write_state(self, state):
        """The state write of 45-persist.md, WITHOUT the record step."""
        path = os.path.join(os.path.dirname(self.repo.repo), "state.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(state, fh)
        return path

    def bind(self, state_path):
        """The live Phase 0.5 scope bind fence -> its stdout."""
        proc = tws._bash(self.bind_fence, self.repo.repo,
                         {"STATE_FILE": state_path, "FINALIZE_MODE": "0"})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout

    def record_fence(self, state_path, head):
        fence = tccv.fence_holding(PERSIST, tws.RECORD_CALL)
        fence = tccv.substitute(fence, (RECORD_FILL_MODE,
                                        ("<head-sha>", head)))
        proc = tws._bash(fence, self.repo.repo, {"STATE_FILE": state_path})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout

    def finalize(self, state_path):
        fence = tccv.substitute(
            tccv.fence_holding("phases/shared/90-finalize.md",
                               'finalize_inputs.py"'), FINALIZE_FILL)
        proc = tws._bash(fence, self.repo.repo, {"STATE_FILE": state_path})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        body = [l for l in proc.stdout.splitlines()
                if not l.startswith("BLOBFILE=")]
        return json.loads("\n".join(body))

    def head(self):
        return self.repo.git("rev-parse", "HEAD").stdout.strip()

    def git_dir_state(self):
        return tree_state(os.path.join(self.repo.repo, ".git"))

    # -- rows 1-4: snapshot take ------------------------------------------ #
    def test_take_then_collect_degrades_to_nothing_recorded(self):
        self.pass1()
        # No REVIEWED_SNAPSHOT= line -> the collect fence gets '' (the text:
        # "empty if it printed none").
        tree, nearby = self.collect_only(self.state_path, "")
        self.assertEqual((tree, nearby, self.removed_printed), ("", "", ""))
        # Control: a real snapshot is collected into a reviewed tree.
        snap = self.take_only(self.state_path)
        tree, nearby = self.collect_only(self.state_path, snap)
        self.assertRegex(tree, r"^[0-9a-f]{40}$")
        self.assertEqual(json.loads(nearby), {})

    # -- rows 5-7: snapshot collect --------------------------------------- #
    def test_empty_collect_values_cannot_keep_a_decision(self):
        self.pass1()
        L2 = list(self.L1)
        L2[36] = "uncommitted_37 = guard_removed"   # 3 lines above the 40
        s_true, _, changed, nearby = self.pass2(L2)
        self.assertEqual(json.loads(nearby), {tdc.F: [[37, 37]]})
        true_reasks = reasked(s_true)
        self.assertIn(self.h, true_reasks)
        # The degrade: all three values empty -> `nearby_line_ranges`
        # omitted and REMOVED_LINE_RANGES= empty.
        s_empty, _ = tdc.run_pass(
            self.s1, L2, [self.finding(L2)], 2, changed,
            decided=tdc.target_decided(self.s1), removed=None)
        self.assertTrue(true_reasks <= reasked(s_empty),
                        (true_reasks, reasked(s_empty)))
        # Control: a forged `{}` keeps the decision, so a keep is visible.
        s_forged, _ = tdc.run_pass(
            self.s1, L2, [self.finding(L2)], 2, changed,
            decided=tdc.target_decided(self.s1), nearby_line_ranges={})
        self.assertNotIn(self.h, reasked(s_forged))
        self.assert_keeps(s_forged, self.h, 40)

        # Forced re-ask: a decided record moved by an insertion far from it,
        # with REMOVED_LINE_RANGES= printed empty.
        L0 = tdc.base_file()
        s1, h = tdc.pass1(L0, conf=tdc.STABLE_CONF, line=40)
        L3 = ["inserted_%d = 0" % i for i in range(3)] + L0
        inserted = {tdc.F: [[1, 3]]}
        s_moved, _ = tdc.run_pass(s1, L3, [], 2, inserted,
                                  decided=tdc.target_decided(s1),
                                  removed=None)
        self.assertEqual(tdc.record_of(s_moved, h)["line"], 43)
        self.assertIn(h, reasked(s_moved))
        # Control: with the true values (nothing removed, nearby = the
        # insertion) the pure move keeps the decision.
        s_kept, _ = tdc.run_pass(s1, L3, [], 2, inserted,
                                 decided=tdc.target_decided(s1),
                                 removed={}, nearby_line_ranges=inserted)
        self.assertNotIn(h, reasked(s_kept))

    def test_empty_collect_values_cannot_close_out(self):
        # The pass entry as the degrade persists it: no `reviewed_tree`.
        self.pass1(record_tree=False)
        self.assertNotIn("reviewed_tree", self.s1["passes"][-1])
        with open(self.state_path, "rb") as fh:
            before = fh.read()
        result = self.finalize(self.state_path)
        self.assertEqual(result["action"], "refuse", result)
        self.assertIsNone(result["report"])
        self.assertEqual([s["cause"] for s in result["stale"]],
                         ["unverifiable"])
        with open(self.state_path, "rb") as fh:
            self.assertEqual(fh.read(), before)
        self.assertFalse(os.path.exists(os.path.join(
            self.repo.repo, ".turingmind", "REVIEW.md")))
        # The next pass, still degraded: all three values empty again.
        tree, nearby = self.collect_only(self.state_path, "")
        self.assertEqual((tree, nearby, self.removed_printed), ("", "", ""))
        # Even with a fresh snapshot nothing about the unrecorded pass is
        # trusted: no since-review ranges, no removed ranges.
        snap = self.take_only(self.state_path)
        tree, nearby = self.collect_only(self.state_path, snap)
        self.assertEqual((nearby, self.removed_printed), ("", ""))
        # Control: the same pass with a well-formed reviewed_tree reaches
        # the normal arm.
        self.pass1()
        result = self.finalize(self.state_path)
        self.assertEqual(result["action"], "write", result)
        self.assertNotIn("stale", result)

    # -- row 9: range line ------------------------------------------------ #
    def test_missing_codex_line_keeps_the_scorer_result(self):
        """codex-line degrade (71-10, ruling X-LINE): with the helper
        unable to run, the score fence still exits 0 with the scorer's
        exit status and result untouched, and prints no `CODEX_LINE=` line,
        so the report shows the fixed "could not be generated" text and
        never a joined, skipped or failed claim."""
        import test_codex_line as tcl
        case = tcl.Fence("test_missing_helper_keeps_the_scorer_result")
        case.setUp()
        try:
            case.test_missing_helper_keeps_the_scorer_result()
        finally:
            case.doCleanups()

    def test_missing_range_line_cannot_vouch_for_a_range(self):
        # (a) no shipped script reads `diff_range` back.
        self.assertEqual(shipped_diff_range_readers(shipped_sources()), [])
        self.assertEqual(shipped_diff_range_readers(
            {"scratch.py": 'x = state["diff_range"]\n'}), [("scratch.py", 1)])
        # (b) the next pass's bind prints the same lines whatever
        # diff_range holds (absent, made up, true).
        self.pass1()
        head = self.head()
        outputs = []
        for value in (None, "0" * 40 + ".." + "1" * 40,
                      "%s..%s" % (head, head)):
            state = json.loads(json.dumps(self.s1))
            state["passes"][-1].pop("diff_range", None)
            if value is not None:
                state["passes"][-1]["diff_range"] = value
            outputs.append(self.bind(self.write_state(state)))
        self.assertEqual(outputs[0], "LAST_REVIEWED_SHA=%s\n"
                                     "SCOPE_BASIS=trusted\n" % head)
        self.assertEqual(outputs, [outputs[0]] * 3)
        # (c) with no DIFF_RANGE= literal there is no <head-sha> to
        # substitute: an empty or other value records nothing.
        other = self.repo.base
        self.repo.commit("another commit")
        state = json.loads(json.dumps(self.s1))
        state["passes"][-1]["head_sha"] = self.head()
        path = self.write_state(state)
        for expect in ("", other):
            with self.subTest(expect=expect):
                before = self.git_dir_state()
                out = self.record_fence(path, expect)
                self.assertEqual(printed_lines(out, "SCOPE_RECORD="),
                                 ["SCOPE_RECORD=not-written"])
                self.assertEqual(self.git_dir_state(), before)
        # Control: the printed head records.
        before = self.git_dir_state()
        out = self.record_fence(path, self.head())
        self.assertEqual(printed_lines(out, "SCOPE_RECORD="),
                         ["SCOPE_RECORD=written"])
        self.assertNotEqual(self.git_dir_state(), before)

    # -- row 10: scope record --------------------------------------------- #
    def test_missing_scope_record_cannot_start_the_next_pass_from_it(self):
        # Case 1: no private copy at all.
        self.pass1()
        commit_a = self.head()
        self.repo.commit("commit B")
        commit_b = self.head()
        state = json.loads(json.dumps(self.s1))
        state["passes"][-1]["head_sha"] = commit_b
        fresh = os.path.join(os.path.dirname(self.repo.repo), "fresh.json")
        with open(fresh, "w", encoding="utf-8") as fh:
            json.dump(state, fh)
        out = self.bind(fresh)
        self.assertNotIn("LAST_REVIEWED_SHA=%s" % commit_b, out)
        self.assertIn("SCOPE_STATUS=no-record", out)
        # Case 2: the private copy of an earlier pass (A) exists: pass1()
        # ran the record step for A on `self.state_path`.
        path = self.write_state(state)
        out = self.bind(path)
        self.assertNotIn("LAST_REVIEWED_SHA=%s" % commit_b, out)
        trusted = printed_lines(out, "LAST_REVIEWED_SHA=")
        self.assertTrue(
            "SCOPE_STATUS=mismatch" in out
            or trusted == ["LAST_REVIEWED_SHA=%s" % commit_a], out)
        # Control: once the record step runs for B, the bind starts at B.
        self.assertEqual(printed_lines(self.record_fence(path, commit_b),
                                       "SCOPE_RECORD="),
                         ["SCOPE_RECORD=written"])
        self.assertEqual(self.bind(path), "LAST_REVIEWED_SHA=%s\n"
                                          "SCOPE_BASIS=trusted\n" % commit_b)

    # -- the rule tying rulings to these tests ---------------------------- #
    def test_every_degrade_row_names_its_safety_test(self):
        self.assertEqual(safety_problems(), [])
        names = [r.name for r in NO_BRANCH_RULINGS]
        # Mutant: dropping one entry gives exactly one problem.
        for name in SAFETY_TESTS:
            with self.subTest(dropped=name):
                cut = {k: v for k, v in SAFETY_TESTS.items() if k != name}
                self.assertEqual(len(safety_problems(safety=cut)), 1)
        # Mutant: a fence ruling relabelled informational.
        relabelled = [r._replace(kind="informational")
                      if r.name == "stop-line" else r
                      for r in NO_BRANCH_RULINGS]
        self.assertTrue(safety_problems(rulings=relabelled))
        # Mutant: a fourth informational ruling.
        fourth = NO_BRANCH_RULINGS + [Ruling(
            "extra", "informational", "CITE",
            (("phases/review/40-render-all.md", "coverage.py"),), (), None)]
        self.assertTrue(safety_problems(rulings=fourth))
        # Mutant: an informational ruling with a safety entry.
        extra = dict(SAFETY_TESTS)
        extra["codex-gate-prose"] = (
            "test_take_then_collect_degrades_to_nothing_recorded",)
        self.assertEqual(len(safety_problems(safety=extra)), 1)
        # Mutant: the Tier A selection without one informational call.
        tier_a = thi.tier_a_calls()
        calls = thi.instruction_calls()
        for site in INFORMATIONAL_SITES:
            with self.subTest(removed=site):
                line = _prose_line(site, calls)
                cut = [c for c in tier_a if (c.rel, c.line) != (site[0], line)]
                self.assertEqual(len(cut), len(tier_a) - 1)
                self.assertEqual(len(safety_problems(tier_a=cut)), 1)
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()

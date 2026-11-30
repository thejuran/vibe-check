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
"""

import hashlib
import os
import re
import shlex
import subprocess
import sys
import unittest
from collections import Counter, namedtuple

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import gitfixture  # noqa: E402  (shared temp-repo helper)
import test_cross_call_vars as tccv  # noqa: E402  (fence extraction)
import test_helper_invocation_safe as thi  # noqa: E402  (the call inventory)
import test_scope_bind_prose as tsbp  # noqa: E402  (temp dirs, sentences)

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
    "if": 51,
    "case-rc": 13,
    "bound": 12,
    "prose": 3,
    "none": 12,
}

# The `none` calls: (file, script, the line its fence prints when it runs).
# Twelve calls in eleven fences (the two `gitguard.py notices` calls share
# the git-safety fence).
NO_BRANCH_SITES = [
    ("phases/review/00-scope-all.md", "worktree_snap.py",
     "REVIEWED_SNAPSHOT="),
    ("phases/review/00-scope.md", "worktree_snap.py", "REVIEWED_SNAPSHOT="),
    ("phases/review/00-scope.md", "worktree_snap.py", "REVIEWED_SNAPSHOT="),
    ("phases/review/00-scope.md", "worktree_snap.py", "REVIEWED_SNAPSHOT="),
    ("phases/review/05-state.md", "scope_trust.py", "STOP_LINE="),
    ("phases/review/30-collect-score.md", "gitguard.py", "pass halted"),
    ("phases/review/30-collect-score.md", "gitguard.py", "pass halted"),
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
    _row(STATE, "gitsnap.py", 0, halt="could not be taken",
         done="git-safety snapshot taken"),
    _row("phases/review/10-triage.md", "gitsnap.py", 0,
         halt="could not be taken", done="git-safety snapshot taken"),
    _row("phases/review/30-collect-score.md", "gitsnap.py", 0,
         halt="pass halted"),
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
        self.assertEqual(len(fences), 11)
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


if __name__ == "__main__":
    unittest.main()

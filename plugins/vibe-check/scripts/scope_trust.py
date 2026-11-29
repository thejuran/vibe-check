"""scope_trust.py — may a saved starting point narrow an incremental review?

Why (999.27): on pass >= 2 the default and GSD routes review only what changed
since the last pass's `head_sha`, read from the state file under
`.turingmind/state/format-53/`. That file lives inside the reviewed repo and
can be committed, so the repository itself chose where the review resumed: a
crafted but valid commit id (current HEAD, say) emptied the incremental diff
and hid a committed change, and HEAD also passes git's merge-base ancestor
test, so ancestry is no answer. The answer is a private copy of the reviewed commit
under the repository's git directory (`git rev-parse --git-path
vibe-check/scope-trust`), which commits, PRs and clones never carry. A saved
`head_sha` is trusted only when it equals that private copy for the same
state file; anything else is unconfirmed and the owner decides.

check --root R --state S
    The state refusals run first and are the ones `carry_state.py
    last-head-sha` prints for the same input (Phase 60 CR-01): stdout empty,
    ONE reason line on stderr, exit 2:
        state file missing or unreadable          refused: last pass head_sha is not a commit sha
        state file not valid JSON (or not UTF-8)  refused: state is not valid JSON
        malformed state ({} or {"passes": []})    the carry_state.state_reason line
        head_sha not a 40/64 lowercase-hex id     refused: last pass head_sha is not a commit sha
    Trusted, exit 0:
        LAST_REVIEWED_SHA=<sha>
        SCOPE_BASIS=trusted
    Unconfirmed, exit 3 (never a LAST_REVIEWED_SHA= line):
        SAVED_SHA=<sha>
        SCOPE_STATUS=no-record|mismatch

record --root R --state S --mode default|gsd --expect SHA
    Advisory, always exit 0 once --root and --state are given. Writes the
    private copy of the state file's last `head_sha`, and only when that
    value equals --expect (the head_sha this pass wrote) and is still HEAD:
        SCOPE_RECORD=written
        SCOPE_RECORD=not-written      (plus one note line on stderr)
    Only a default or GSD pass records: those are the routes whose next pass
    resumes from the saved commit, and the only ones that reviewed everything
    up to HEAD. A PR, range or --all pass (or a missing or unknown --mode)
    writes nothing, whatever the state holds. A state head_sha that is not
    --expect (this pass's own write did not land, or the file holds another
    value) or that is no longer HEAD writes nothing either.

confirm --root R --state S --choice saved|wider --saved SHA --mode default|gsd [--phase-start SHA|""]
    saved, exit 0 (writes the private copy):
        LAST_REVIEWED_SHA=<saved>
        SCOPE_BASIS=confirmed
    wider, exit 0 (writes nothing; "widened" only when the range really
    reaches further back than the saved commit, otherwise "chosen"):
        LAST_REVIEWED_SHA=<wider start>
        SCOPE_BASIS=widened|chosen
        WIDER_LABEL=<branch-point|phase-start>
    exit 2 with one line on stderr:
        refused: saved starting point changed or is not available
        refused: no wider starting point
        refused: scope_trust arguments

wider --root R --mode default|gsd --saved SHA [--phase-start SHA|""]
    exit 0, always these seven lines in this order:
        WIDER_START=<sha|empty>
        WIDER_LABEL=<branch-point|phase-start|none>
        WIDER_FILES=<int|empty>
        SAVED_PRESENT=0|1
        SAVED_ON_BRANCH=0|1
        SKIP_COMMITS=<int|empty>
        SKIP_FILES=<int|empty>
    The wider start: in gsd mode with a --phase-start, that commit when it
    is a commit here other than HEAD, else none. Otherwise (default, or gsd
    with an empty --phase-start) the merge-base of HEAD with the first of
    origin/HEAD's target and MAIN_REFS that resolves, or none when HEAD is
    unborn, no main-like ref resolves, or that merge-base is HEAD. It is
    never HEAD and is never taken from the saved commit. Skip counts are
    filled only when SAVED_ON_BRANCH=1 (the saved commit lies between the
    wider start and HEAD); file counts are NUL-terminated name entries.

range-line --root R --mode M --pass N [--basis B] [--base SHA|""] [--wider-label L] [--range TEXT] [--form report|stop]
    report: RANGE_LINE=Reviewed: ...   (plus DIFF_RANGE=<base>..<head> for default/gsd)
    stop:   STOP_LINE=No new changes since pass <N-1> (compared ...).
    default and gsd need --basis; any basis but first-pass needs --base;
    widened and chosen need --wider-label (branch-point|phase-start). The
    stop form exists only for a default or gsd pass with a base. Range text
    is never echoed: both ends are resolved to short commit ids, or the line
    says "the range you gave". An unreadable HEAD prints "range could not be
    read" (exit 0).

Any other argv prints `refused: scope_trust arguments` on stderr and exits 2.
stdout carries only `KEY=value` lines; a refusal is one fixed line on stderr.

The private copy is `<git-path vibe-check/scope-trust>/<sha256 of the --state
argument as given>.json` holding `{"v": 1, "head_sha": "<40|64 hex>"}`.

Every subprocess.run is an argv list with timeout=GIT_TIMEOUT; nothing here
raises on bad input; the only write is the private copy.

I/O: stdlib imports exactly {hashlib, json, os, subprocess, sys, tempfile} plus the sibling carry_state
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import carry_state  # noqa: E402  (state parse, CR-01 sha rule, refusal lines)

GIT_TIMEOUT = 60
STORE_NAME = "vibe-check/scope-trust"
RECORD_VERSION = 1
SHORT = 7
EXIT_OK, EXIT_REFUSED, EXIT_UNCONFIRMED = 0, 2, 3
MODES = ("default", "gsd", "range", "pr", "all")
# The routes whose pass >= 2 resumes from the saved commit: the only ones
# whose pass reviewed everything up to HEAD, so the only ones that record.
RECORD_MODES = ("default", "gsd")
# "chosen": the owner picked the offered start but it does not reach further
# back than the saved commit, so the range is not called widened (D-13).
BASES = ("first-pass", "trusted", "widened", "chosen", "confirmed")
# HEAD is never a wider start, so there is no "head" label (D-13).
WIDER_LABELS = ("branch-point", "phase-start", "none")
STATUSES = ("no-record", "mismatch")
MAIN_REFS = ("refs/heads/main", "refs/heads/master",
             "refs/remotes/origin/main", "refs/remotes/origin/master")
REASON_ARGS = "refused: scope_trust arguments\n"
REASON_CHANGED = "refused: saved starting point changed or is not available\n"
REASON_NO_WIDER = "refused: no wider starting point\n"
NOTE_NOT_WRITTEN = ("note: starting point not remembered (private copy could "
                    "not be written)\n")
NOTE_ROUTE = ("note: starting point not remembered (only a default or GSD "
              "pass reviews up to HEAD)\n")
NOTE_EXPECT = ("note: starting point not remembered (the saved pass is not "
               "this pass's commit at HEAD)\n")

_OPTIONS = {
    "check": ("--root", "--state"),
    "record": ("--root", "--state", "--mode", "--expect"),
    "confirm": ("--root", "--state", "--choice", "--saved", "--mode",
                "--phase-start"),
    "wider": ("--root", "--mode", "--saved", "--phase-start"),
    "range-line": ("--root", "--mode", "--pass", "--basis", "--base",
                   "--wider-label", "--range", "--form"),
}


def read_state(state_path):
    """The parsed state file -> (state, None), or (None, reason) where reason
    is the carry_state REASON_* line `carry_state.py last-head-sha` prints for
    the same input. The one place this helper reads the state file.

    Order (that of carry_state.run and its stdin shim): a missing or
    unreadable file is the head_sha refusal (the 2.15.0 bind fence halts the
    same way when the file is absent); bytes that are not UTF-8 or text that
    is not strict JSON is REASON_STATE_JSON; a malformed state is its
    state_reason line, unchanged."""
    try:
        if not os.path.isfile(state_path):
            return None, carry_state.REASON_HEAD_SHA
        with open(state_path, "rb") as fh:
            data = fh.read()
    except (OSError, TypeError, ValueError):
        return None, carry_state.REASON_HEAD_SHA
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None, carry_state.REASON_STATE_JSON
    try:
        state = carry_state.load_json_text(text)
    except (ValueError, RecursionError):
        return None, carry_state.REASON_STATE_JSON
    reason = carry_state.state_reason(state)
    if reason is not None:
        return None, reason
    return state, None


def _git(root, args):
    """stdout bytes of `git <args>` run in `root`, or None when git cannot
    run, times out or exits non-zero. Never raises."""
    try:
        proc = subprocess.run(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false",
             *args],
            cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=GIT_TIMEOUT)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def record_path(root, state_path):
    """The private copy for `state_path` in the worktree at `root`, or None.

    The store is `git rev-parse --git-path vibe-check/scope-trust`: inside
    the main worktree's `.git`, or `.git/worktrees/<name>` for a linked
    worktree. The file name is the sha256 of the --state argument exactly as
    given, so the path itself is never stored and any bytes are safe."""
    out = _git(root, ["rev-parse", "--git-path", STORE_NAME])
    if out is None:
        return None
    store = os.fsdecode(out.rstrip(b"\n"))
    if not store:
        return None
    try:
        name = hashlib.sha256(os.fsencode(state_path)).hexdigest() + ".json"
    except (TypeError, ValueError):
        return None
    return os.path.join(root, store, name)


def read_record(path):
    """The commit id in the private copy at `path`, or None when there is no
    usable copy (absent, unreadable, not JSON, wrong shape or version, or a
    head_sha that is not a full commit id)."""
    if path is None:
        return None
    try:
        with open(path, "rb") as fh:
            data = fh.read()
        rec = json.loads(data.decode("utf-8"))
    except (OSError, ValueError, UnicodeDecodeError, RecursionError):
        return None
    if not isinstance(rec, dict):
        return None
    version = rec.get("v")
    if type(version) is not int or version != RECORD_VERSION:
        return None
    sha = rec.get("head_sha")
    return sha if carry_state._commit_sha(sha) else None


def write_record(path, sha):
    """Atomically write the private copy holding `sha` -> True, or False when
    it could not be written. The only function in this helper that writes a
    file: a temp file in the store directory, fsync, then os.replace."""
    if path is None or not carry_state._commit_sha(sha):
        return False
    store = os.path.dirname(path)
    tmp = None
    try:
        os.makedirs(store, mode=0o700, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=store, prefix=".tmp-")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"v": RECORD_VERSION, "head_sha": sha}))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        tmp = None
        return True
    except (OSError, ValueError):
        return False
    finally:
        if tmp is not None:
            try:
                os.remove(tmp)
            except OSError:
                pass


def check(root, state_path):
    """-> (code, stdout_text, stderr_text). See the module docstring."""
    state, reason = read_state(state_path)
    if reason is not None:
        return EXIT_REFUSED, "", reason
    saved = carry_state.last_head_sha(state)
    if saved is None:
        return EXIT_REFUSED, "", carry_state.REASON_HEAD_SHA
    recorded = read_record(record_path(root, state_path))
    # Trust is string equality with this machine's private copy and nothing
    # else: no ancestry or reachability test takes part (HEAD itself passes
    # git's merge-base ancestor test), and an absent store is never a reason to
    # trust (a fresh clone carrying a planted state has no store either).
    if recorded == saved:
        return (EXIT_OK,
                "LAST_REVIEWED_SHA=%s\nSCOPE_BASIS=trusted\n" % saved, "")
    status = "mismatch" if recorded is not None else "no-record"
    return (EXIT_UNCONFIRMED,
            "SAVED_SHA=%s\nSCOPE_STATUS=%s\n" % (saved, status), "")


NOT_WRITTEN = "SCOPE_RECORD=not-written\n"


def record(root, state_path, mode, expect):
    """-> (code, stdout_text, stderr_text). Advisory: always exit 0.

    Only a default or GSD pass records (`mode` in RECORD_MODES): a PR or
    range pass shares the default route's state file and persists HEAD, but
    it reviewed one fixed range, so recording it would let the next default
    pass skip commits nobody reviewed.

    The sha recorded is the state file's own last head_sha (the value the
    next check reads), and only when it is `expect`, the head_sha this pass
    wrote, and still HEAD: a state write that did not land leaves an older
    value there, which this pass never reviewed up to."""
    if mode not in RECORD_MODES:
        return EXIT_OK, NOT_WRITTEN, NOTE_ROUTE
    state, reason = read_state(state_path)
    sha = carry_state.last_head_sha(state) if reason is None else None
    if sha is None:
        return EXIT_OK, NOT_WRITTEN, NOTE_NOT_WRITTEN
    head = _head(root)
    if head is None:
        return EXIT_OK, NOT_WRITTEN, NOTE_NOT_WRITTEN
    if sha != expect:
        return EXIT_OK, NOT_WRITTEN, NOTE_EXPECT
    if sha != head:
        return EXIT_OK, NOT_WRITTEN, NOTE_EXPECT
    written = write_record(record_path(root, state_path), sha)
    if written:
        return EXIT_OK, "SCOPE_RECORD=written\n", ""
    return EXIT_OK, NOT_WRITTEN, NOTE_NOT_WRITTEN


def _head(root):
    """HEAD's commit id, or None when HEAD is unborn or unreadable."""
    out = _git(root, ["rev-parse", "--verify", "--quiet", "HEAD^{commit}"])
    sha = os.fsdecode(out).strip() if out is not None else ""
    return sha if carry_state._commit_sha(sha) else None


def _present(root, sha):
    """True when `sha` (already a full commit id) is a commit here."""
    return _git(root, ["cat-file", "-e", sha + "^{commit}"]) is not None


def _main_ref(root):
    """The first main-like ref that resolves to a commit, or None. Candidates
    in order: the target of refs/remotes/origin/HEAD (only when it is under
    refs/remotes/origin/), then MAIN_REFS. Nothing is fetched."""
    candidates = []
    out = _git(root, ["symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"])
    if out is not None:
        target = os.fsdecode(out).strip()
        if target.startswith("refs/remotes/origin/"):
            candidates.append(target)
    candidates.extend(MAIN_REFS)
    for ref in candidates:
        if _git(root, ["rev-parse", "--verify", "--quiet",
                       ref + "^{commit}"]) is not None:
            return ref
    return None


def _branch_point(root, head):
    """(merge-base of HEAD with the main branch, "branch-point"), or
    ("", "none") when there is no main-like ref or the branch point is HEAD
    itself (reviewing on main). Never HEAD."""
    ref = _main_ref(root)
    if ref is None:
        return "", "none"
    out = _git(root, ["merge-base", "HEAD", ref])
    base = os.fsdecode(out).strip() if out is not None else ""
    if not carry_state._commit_sha(base) or base == head:
        return "", "none"
    return base, "branch-point"


def wider_start(root, mode, phase_start):
    """-> (sha, label) for the wider start of `mode`, or ("", "none").

    gsd with a phase start commit present here: that commit. gsd with an
    empty phase start, and default: the branch point with the main branch.
    The answer is never HEAD (a phase start equal to HEAD is no wider start)
    and is never taken from the saved commit."""
    head = _head(root)
    if head is None:
        return "", "none"
    if mode == "gsd" and phase_start:
        if (carry_state._commit_sha(phase_start) and phase_start != head
                and _present(root, phase_start)):
            return phase_start, "phase-start"
        return "", "none"
    return _branch_point(root, head)


def _count_names(out):
    """Number of NUL-terminated entries in `git diff --name-only -z` output
    (names are never decoded), or None when git failed."""
    return None if out is None else out.count(b"\0")


def _saved_on_branch(root, wider_sha, saved):
    """True when the saved commit lies on the branch after the wider start:
    the wider start is an ancestor of it and it is an ancestor of HEAD.

    Display information only: it decides whether the prompt can state skip
    counts and whether a chosen start may be called "widened". Trust never
    rests on it (HEAD itself passes this test)."""
    if not wider_sha or not _present(root, saved):
        return False
    return (_git(root, ["merge-base", "--is-ancestor", wider_sha,
                        saved]) is not None
            and _git(root, ["merge-base", "--is-ancestor", saved,
                            "HEAD"]) is not None)


def _phase_start_ok(phase_start):
    return phase_start is None or phase_start == "" or \
        carry_state._commit_sha(phase_start)


WIDER_CHOICE = "LAST_REVIEWED_SHA=%s\nSCOPE_BASIS=%s\nWIDER_LABEL=%s\n"


def confirm(root, state_path, choice, saved, mode, phase_start):
    """-> (code, stdout_text, stderr_text).

    choice "saved": the owner chose to resume from the saved commit. It must
    still be the state's last head_sha (the value the owner was shown) and a
    commit present here; the private copy is then written so later passes
    on this machine resume without asking.

    choice "wider": the owner chose the offered wider start. The saved
    commit must still be the state's last head_sha; the start is recomputed
    here (never taken from argv) and printed. Nothing is written: the pass's
    own persist records what it reviewed."""
    if (choice not in ("saved", "wider") or mode not in ("default", "gsd")
            or state_path is None or saved is None
            or not _phase_start_ok(phase_start)):
        return EXIT_REFUSED, "", REASON_ARGS
    if not carry_state._commit_sha(saved):
        return EXIT_REFUSED, "", REASON_CHANGED
    state, reason = read_state(state_path)
    if reason is not None:
        return EXIT_REFUSED, "", REASON_CHANGED
    current = carry_state.last_head_sha(state)
    if current != saved:
        return EXIT_REFUSED, "", REASON_CHANGED
    if choice == "wider":
        start, label = wider_start(root, mode, phase_start)
        if not start:
            return EXIT_REFUSED, "", REASON_NO_WIDER
        # "widened" only when the start really reaches further back than
        # the saved commit (D-13).
        reaches_back = (start != saved
                        and _saved_on_branch(root, start, saved))
        basis = "widened" if reaches_back else "chosen"
        return EXIT_OK, WIDER_CHOICE % (start, basis, label), ""
    if _git(root, ["cat-file", "-e", saved + "^{commit}"]) is None:
        return EXIT_REFUSED, "", REASON_CHANGED
    written = write_record(record_path(root, state_path), saved)
    out = "LAST_REVIEWED_SHA=%s\nSCOPE_BASIS=confirmed\n" % saved
    return EXIT_OK, out, ("" if written else NOTE_NOT_WRITTEN)


def wider(root, mode, phase_start, saved):
    """-> (code, stdout_text, stderr_text): the seven facts the prompt shows
    (see the module docstring). Counts are empty when they cannot be
    stated."""
    if (mode not in ("default", "gsd") or not carry_state._commit_sha(saved)
            or not _phase_start_ok(phase_start)):
        return EXIT_REFUSED, "", REASON_ARGS
    start, label = wider_start(root, mode, phase_start)
    files = commits = skip_files = None
    if start:
        files = _count_names(_git(root, [
            "diff", "--no-ext-diff", "--no-textconv", "--name-only", "-z",
            start]))
    present = _present(root, saved)
    on_branch = bool(start) and present and _saved_on_branch(root, start,
                                                             saved)
    if on_branch:
        out = _git(root, ["rev-list", "--count", start + ".." + saved])
        text = os.fsdecode(out).strip() if out is not None else ""
        commits = int(text) if text.isdigit() else None
        skip_files = _count_names(_git(root, [
            "diff", "--no-ext-diff", "--no-textconv", "--name-only", "-z",
            start, saved]))
        if commits is None or skip_files is None:
            on_branch = False
            commits = skip_files = None

    def num(value):
        return "" if value is None else str(value)

    lines = (("WIDER_START", start), ("WIDER_LABEL", label),
             ("WIDER_FILES", num(files)),
             ("SAVED_PRESENT", "1" if present else "0"),
             ("SAVED_ON_BRANCH", "1" if on_branch else "0"),
             ("SKIP_COMMITS", num(commits)), ("SKIP_FILES", num(skip_files)))
    return EXIT_OK, "".join("%s=%s\n" % kv for kv in lines), ""


_LABEL_TEXT = {"branch-point": "the branch point with the main branch",
               "phase-start": "the phase's first commit"}


def _reason(basis, label):
    """The parenthesised reason for a pass >= 2 range, by basis."""
    if basis == "trusted":
        return "since your last review"
    if basis == "confirmed":
        return "saved starting point confirmed by you"
    chose = "saved starting point unconfirmed; you chose " + _LABEL_TEXT[label]
    return "widened: " + chose if basis == "widened" else chose


def _range_end(root, end):
    """A range end resolved to a commit id, or None. An empty end is HEAD;
    an end that starts with `-` is never passed to git as a revision."""
    end = end or "HEAD"
    if end.startswith("-"):
        return None
    out = _git(root, ["rev-parse", "--verify", "--quiet", "--end-of-options",
                      end + "^{commit}"])
    sha = os.fsdecode(out).strip() if out is not None else ""
    return sha if carry_state._commit_sha(sha) else None


def _range_ends(root, range_text):
    """(start, end) commit ids of an `a..b` or `a...b` range, or None."""
    if not isinstance(range_text, str) or ".." not in range_text:
        return None
    sep = "..." if "..." in range_text else ".."
    first, last = range_text.split(sep, 1)
    a, b = _range_end(root, first), _range_end(root, last)
    return (a, b) if a and b else None


def _positive(text):
    return (isinstance(text, str) and text.isdigit() and text.isascii()
            and str(int(text)) == text and int(text) > 0)


def range_line(root, mode, pass_number, basis, base, wider_label,
               range_text, form):
    """-> (code, stdout_text, stderr_text): the effective-range line (see the
    module docstring). Only fixed fragments, short commit ids and the pass
    number are printed; range text and file names never are."""
    form = "report" if form is None else form
    base = "" if base is None else base
    if (mode not in MODES or not _positive(pass_number)
            or form not in ("report", "stop")
            or (basis is not None and basis not in BASES)
            or (wider_label is not None
                and wider_label not in _LABEL_TEXT)
            or (base and not carry_state._commit_sha(base))):
        return EXIT_REFUSED, "", REASON_ARGS
    resumed = mode in ("default", "gsd") and basis not in (None,
                                                           "first-pass")
    if mode in ("default", "gsd"):
        if basis is None or (resumed and not base):
            return EXIT_REFUSED, "", REASON_ARGS
        if basis in ("widened", "chosen") and wider_label is None:
            return EXIT_REFUSED, "", REASON_ARGS
    if form == "stop" and not resumed:
        return EXIT_REFUSED, "", REASON_ARGS
    n = int(pass_number)
    if mode == "pr":
        return (EXIT_OK, "RANGE_LINE=Reviewed: the whole pull request "
                "(pass %d, every change in it)\n" % n, "")
    if mode == "range":
        ends = _range_ends(root, range_text)
        if ends is None:
            return (EXIT_OK, "RANGE_LINE=Reviewed: the range you gave "
                    "(pass %d)\n" % n, "")
        return (EXIT_OK, "RANGE_LINE=Reviewed: %s..%s (pass %d, the range "
                "you gave)\n" % (ends[0][:SHORT], ends[1][:SHORT], n), "")
    head = _head(root)
    if head is None:
        if form == "stop":
            return (EXIT_OK, "STOP_LINE=No new changes since pass %d (the "
                    "compared range could not be read).\n" % (n - 1), "")
        return (EXIT_OK, "RANGE_LINE=Reviewed: range could not be read "
                "(pass %d)\n" % n, "")
    h7 = head[:SHORT]
    if mode == "all":
        return (EXIT_OK, "RANGE_LINE=Reviewed: all tracked files at %s "
                "(--all)\n" % h7, "")
    if resumed:
        compared = "%s..%s + uncommitted changes" % (base[:SHORT], h7)
        reason = _reason(basis, wider_label)
        if form == "stop":
            tail = "" if basis == "trusted" else "; " + reason
            return (EXIT_OK, "STOP_LINE=No new changes since pass %d "
                    "(compared %s%s).\n" % (n - 1, compared, tail), "")
        line = "Reviewed: %s (pass %d, %s)" % (compared, n, reason)
        diff_base = base
    elif mode == "gsd" and base:
        line = ("Reviewed: %s..%s + uncommitted changes (pass %d, from the "
                "phase's first commit)" % (base[:SHORT], h7, n))
        diff_base = base
    elif mode == "gsd":
        line = ("Reviewed: uncommitted changes on %s (pass %d, the phase has "
                "no commits yet)" % (h7, n))
        diff_base = head
    else:
        line = "Reviewed: uncommitted changes on %s (pass %d)" % (h7, n)
        diff_base = head
    return (EXIT_OK, "RANGE_LINE=%s\nDIFF_RANGE=%s..%s\n"
            % (line, diff_base, head), "")


def _parse(argv):
    """(subcommand, {option: value}) or None."""
    if not argv or argv[0] not in _OPTIONS:
        return None
    cmd = argv[0]
    known = _OPTIONS[cmd]
    opts = {}
    rest = argv[1:]
    while rest:
        if rest[0] in known and rest[0] not in opts and len(rest) >= 2:
            opts[rest[0]] = rest[1]
            rest = rest[2:]
        else:
            return None
    root = opts.get("--root")
    if not root or not os.path.isdir(root):
        return None
    return cmd, opts


def run(argv):
    """CLI body: writes stdout/stderr itself, returns the exit code."""
    parsed = _parse(argv)
    if parsed is None:
        sys.stderr.write(REASON_ARGS)
        return EXIT_REFUSED
    cmd, opts = parsed
    root = os.path.abspath(opts["--root"])
    if cmd in ("check", "record"):
        if "--state" not in opts:
            sys.stderr.write(REASON_ARGS)
            return EXIT_REFUSED
        if cmd == "check":
            code, out, err = check(root, opts["--state"])
        else:
            code, out, err = record(root, opts["--state"],
                                    opts.get("--mode"), opts.get("--expect"))
    elif cmd == "confirm":
        code, out, err = confirm(root, opts.get("--state"),
                                 opts.get("--choice"), opts.get("--saved"),
                                 opts.get("--mode"), opts.get("--phase-start"))
    elif cmd == "wider":
        code, out, err = wider(root, opts.get("--mode"),
                               opts.get("--phase-start"), opts.get("--saved"))
    else:
        code, out, err = range_line(root, opts.get("--mode"),
                                    opts.get("--pass"), opts.get("--basis"),
                                    opts.get("--base"),
                                    opts.get("--wider-label"),
                                    opts.get("--range"), opts.get("--form"))
    if out:
        sys.stdout.write(out)
    if err:
        sys.stderr.write(err)
    return code


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))

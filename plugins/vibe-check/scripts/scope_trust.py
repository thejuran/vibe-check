"""scope_trust.py — may a saved starting point narrow an incremental review?

Why (999.27): on pass >= 2 the default and GSD routes review only what changed
since the last pass's `head_sha`, read from the state file under
`.turingmind/state/format-53/`. That file lives inside the reviewed repo and
can be committed, so the repository itself chose where the review resumed: a
crafted but valid commit id (current HEAD, say) emptied the incremental diff
and hid a committed change, and HEAD also passes `merge-base --is-ancestor`,
so ancestry is no answer. The answer is a private copy of the reviewed commit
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

record --root R --state S
    Advisory, always exit 0. Writes the private copy of the state file's last
    `head_sha`:
        SCOPE_RECORD=written
        SCOPE_RECORD=not-written      (plus one note line on stderr)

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

range-line --root R --mode M --pass N [--basis B] [--base SHA|""] [--wider-label L] [--range TEXT] [--form report|stop]
    report: RANGE_LINE=Reviewed: ...   (plus DIFF_RANGE=<base>..<head> for default/gsd)
    stop:   STOP_LINE=No new changes since pass <N-1> (compared ...).

Any other argv prints `refused: scope_trust arguments` on stderr and exits 2.
stdout carries only `KEY=value` lines; a refusal is one fixed line on stderr.

The private copy is `<git-path vibe-check/scope-trust>/<sha256 of the --state
argument as given>.json` holding `{"v": 1, "head_sha": "<40|64 hex>"}`.

Every subprocess.run is an argv list with timeout=GIT_TIMEOUT; nothing here
raises on bad input; the only write is the private copy.

I/O: stdlib imports exactly {hashlib, json, os, subprocess, sys, tempfile} plus the sibling carry_state
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import carry_state  # noqa: E402  (state parse, CR-01 sha rule, refusal lines)

GIT_TIMEOUT = 60
STORE_NAME = "vibe-check/scope-trust"
RECORD_VERSION = 1
SHORT = 7
EXIT_OK, EXIT_REFUSED, EXIT_UNCONFIRMED = 0, 2, 3
MODES = ("default", "gsd", "range", "pr", "all")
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

_OPTIONS = {
    "check": ("--root", "--state"),
    "record": ("--root", "--state"),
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


def check(root, state_path):
    """-> (code, stdout_text, stderr_text). See the module docstring."""
    state, reason = read_state(state_path)
    if reason is not None:
        return EXIT_REFUSED, "", reason
    sha = carry_state.last_head_sha(state)
    if sha is None:
        return EXIT_REFUSED, "", carry_state.REASON_HEAD_SHA
    # Answers as 2.15.0 does for now: the saved head_sha is not yet compared
    # with a private copy, so every valid id is reported trusted.
    return EXIT_OK, "LAST_REVIEWED_SHA=%s\nSCOPE_BASIS=trusted\n" % sha, ""


def record(root, state_path):
    """-> (code, stdout_text, stderr_text)."""
    # Not implemented yet: refuses every call.
    return EXIT_REFUSED, "", REASON_ARGS


def confirm(root, state_path, choice, saved, mode, phase_start):
    """-> (code, stdout_text, stderr_text)."""
    # Not implemented yet: refuses every call.
    return EXIT_REFUSED, "", REASON_ARGS


def wider(root, mode, phase_start, saved):
    """-> (code, stdout_text, stderr_text)."""
    # Not implemented yet: refuses every call.
    return EXIT_REFUSED, "", REASON_ARGS


def range_line(root, mode, pass_number, basis, base, wider_label,
               range_text, form):
    """-> (code, stdout_text, stderr_text)."""
    # Not implemented yet: refuses every call.
    return EXIT_REFUSED, "", REASON_ARGS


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
        fn = check if cmd == "check" else record
        code, out, err = fn(root, opts["--state"])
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

"""scope_bind.py — bind a typed review target to exactly one thing.

Why (999.39, 999.45, 999.48): a typed phase id, a typed range or PR
reference, and a saved-progress file must each bind to exactly one target.
On 2.15.0 the phase lookup was an inline `find | head -1`: two folders with
the same name resolved silently to whichever the filesystem listed first,
the folders that hold phases (`phases`, `milestones`, `v1-phases`) were
accepted as phase ids, and an ambiguous short id stopped with no candidate
list. A PR number and a web address for the same repository's PR are one
target, and a range is one target only as the exact text typed.

phase --planning DIR --id TEXT
    Candidates are exactly the directories directly under `DIR/phases`
    (location "active") and the directories directly under a
    `DIR/milestones/<m>` whose name ends with `-phases` (location
    "archive <m>"). Symlinks are never candidates. The exact name is matched
    first; only when nothing matches exactly, the `<id>-` prefix.
    exit 0: stdout is the ONE resolved folder path and a newline,
            `DIR/phases/<name>` or `DIR/milestones/<m>-phases/<name>`
            (DIR as given, so `--planning .planning` prints
            `.planning/phases/<name>`); the path is printed raw.
    exit 1: stdout empty; stderr is one of the HALT_* messages:
            HALT_PHASE_ID        the id is not [A-Za-z0-9._-]+, or is . or ..
            HALT_CONTAINER       the id is phases, milestones or ends -phases
            HALT_DUPLICATE_*     two or more folders share the matching name
            HALT_PREFIX_*        a short id matches differently named folders
            HALT_NOT_FOUND_HEAD  nothing matches, then
                                 "Available: <name>, <name>, ...\n" or
                                 "No phase folders were found.\n"
            A list line is "  <path> (active)\n" or
            "  <path> (archive <m>-phases)\n"; a name holding a control
            character, $, backtick, double quote or backslash is shown as
            "  <unprintable name> (active)\n" or
            "  <unprintable name> (archive)\n".

range --text TEXT
    exit 0: RANGE=<text>

pr --text TEXT --remote URL
    exit 0: PR_REF=<ref>
            PR_TARGET=<identity>
    (URL is the output of `git remote get-url origin` and may be empty.)

target-check --state S --kind K --value V --repo NAME --finalize 0|1 --command review|deep-review [--date YYYY-MM-DD]

target-stamp --state S --kind K --value V

Exit codes: 0 done; 1 a user-facing refusal whose full message is already
on stderr (the fence only exits 1); 2 bad arguments or a subcommand that is
not implemented, printed as one fixed `refused: ...` line on stderr (the
fence treats any non-zero exit as a halt).

Nothing here runs a program or raises on bad input; reasons are fixed
strings that never echo an untrusted value; the phase lookup lists
directories and opens no file; the only write is target-stamp's state
rewrite and target-check's no-clobber set-aside.

I/O: stdlib imports exactly {datetime, json, os, re, sys, tempfile} plus the siblings carry_state and review_archive
"""

import datetime  # noqa: F401  (target-check archive date)
import json  # noqa: F401  (target records)
import os
import re  # noqa: F401  (id and range rules)
import sys
import tempfile  # noqa: F401  (target-stamp atomic rewrite)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import carry_state  # noqa: E402,F401  (state parse for the target checks)
import review_archive  # noqa: E402,F401  (no-clobber set-aside)

EXIT_OK, EXIT_HALT, EXIT_USAGE = 0, 1, 2
KINDS = ("default", "pr", "range", "gsd", "all")
CONTAINER_NAMES = ("phases", "milestones")
CONTAINER_SUFFIX = "-phases"
MAX_LISTED = 20
REASON_ARGS = "refused: scope_bind arguments\n"
REASON_NOT_IMPLEMENTED = "refused: scope_bind subcommand not implemented\n"
HALT_PHASE_ID = ("Review halted — the phase id may hold only letters, digits, "
                 "dot, underscore and hyphen (no slashes), and cannot be . or "
                 "..; nothing was scored.\n")
HALT_CONTAINER = ("Review halted — that name is a folder that holds phases, "
                  "not a phase; nothing was scored. Give a phase folder name "
                  "instead, for example 02-code-review.\n")
HALT_DUPLICATE_HEAD = ("Review halted — more than one phase folder has this "
                       "name; nothing was scored. Matching folders:\n")
HALT_DUPLICATE_TAIL = ("Review a commit range instead (/review <start>..HEAD), "
                       "or rename one folder so the phase name is unique, then "
                       "retry.\n")
HALT_PREFIX_HEAD = ("Review halted — this short id matches more than one phase "
                    "folder; nothing was scored. Matching folders:\n")
HALT_PREFIX_TAIL = "Retry with the full folder name, for example %s or %s.\n"
HALT_PREFIX_TAIL_BARE = "Retry with the full folder name.\n"
HALT_NOT_FOUND_HEAD = ("Review halted — no phase folder matches this id under "
                       ".planning/phases/ or "
                       ".planning/milestones/<milestone>-phases/; nothing was "
                       "scored.\n")
UNPRINTABLE = "<unprintable name>"

_OPTIONS = {
    "phase": ("--planning", "--id"),
    "range": ("--text",),
    "pr": ("--text", "--remote"),
    "target-check": ("--state", "--kind", "--value", "--repo", "--finalize",
                     "--command", "--date"),
    "target-stamp": ("--state", "--kind", "--value"),
}


def phase(planning, phase_id):
    """(code, stdout text, stderr text) for one typed phase id."""
    return (EXIT_USAGE, "", REASON_NOT_IMPLEMENTED)


def _parse(argv):
    """(subcommand, {option: value}) or None. A value is taken as given,
    even when it is empty or starts with `-`."""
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
    return cmd, opts


def _emit(stream, text):
    """Write `text` to a standard stream byte for byte (a folder name that
    is not valid UTF-8 comes back from os.scandir as surrogate escapes)."""
    if not text:
        return
    stream.flush()
    stream.buffer.write(text.encode("utf-8", "surrogateescape"))
    stream.buffer.flush()


def run(argv):
    """CLI body: writes stdout/stderr itself, returns the exit code."""
    if argv and argv[0] in _OPTIONS and argv[0] != "phase":
        _emit(sys.stderr, REASON_NOT_IMPLEMENTED)
        return EXIT_USAGE
    parsed = _parse(argv)
    if parsed is None:
        _emit(sys.stderr, REASON_ARGS)
        return EXIT_USAGE
    _cmd, opts = parsed
    if not opts.get("--planning") or "--id" not in opts:
        _emit(sys.stderr, REASON_ARGS)
        return EXIT_USAGE
    code, out, err = phase(opts["--planning"], opts["--id"])
    _emit(sys.stdout, out)
    _emit(sys.stderr, err)
    return code


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))

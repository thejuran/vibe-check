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
            `.planning/phases/<name>`); the path is printed raw, and only
            when it holds no text the refusal-list mask would hide.
    exit 1: stdout empty; stderr is one of the HALT_* messages:
            HALT_PHASE_ID        the id is not [A-Za-z0-9._-]+, or is . or ..
            HALT_CONTAINER       the id is phases, milestones or ends -phases
            HALT_DUPLICATE_*     two or more folders share the matching name
            HALT_PREFIX_*        a short id matches differently named folders
            HALT_UNPRINTABLE_PATH the one match's path holds a control
                                 character (a line break included), $,
                                 backtick, double quote, backslash or
                                 non-UTF-8 text (never echoed)
            HALT_NOT_FOUND_HEAD  nothing matches, then
                                 "Available: <name>, <name>, ...\n" or
                                 "No phase folders were found.\n"
            A list line is "  <path> (active)\n" or
            "  <path> (archive <m>-phases)\n"; a name holding a control
            character, $, backtick, double quote or backslash is shown as
            "  <unprintable name> (active)\n" or
            "  <unprintable name> (archive)\n".

range --text TEXT
    One trailing newline is stripped from TEXT first. Accepted: two
    non-empty endpoints joined by `..` or `...`, each made only of ASCII
    letters, digits and . _ / ~ ^ -, neither starting with `-`, with no
    second separator (so `main..`, `HEAD@{1}`, `HEAD:path`, spaces and shell
    text are refused).
    exit 0: stdout "RANGE=<text>\n", the text unchanged (it is the range's
            identity: `main..feat` and `main...feat` differ).
    exit 1: stdout empty; stderr HALT_RANGE (never echoes the text).

pr --text TEXT --remote URL
    One trailing newline is stripped from TEXT and URL first. TEXT is a PR
    number, or an http(s) pull-request web address
    `<scheme>://<host>[:<port>]/<owner>/<repo>/pull/<n>` optionally followed
    by tab or sub-page segments, one `/`, a `?query` and a `#fragment`, all
    matched by one anchored pattern; only the part up to `/pull/<n>` is
    kept.
    exit 0: stdout "PR_REF=<ref>\nPR_TARGET=<identity>\n"
            PR_REF     the number, or the address cut at /pull/<n> as typed
            PR_TARGET  the number for a number or for an address of the
                       same repository as URL (host, owner and repo compared
                       ignoring case; ports equal for an http(s) URL, no
                       port on the address otherwise); else
                       "<host>[:<port>]/<owner>/<repo>#<n>" lower-cased
    exit 1: stdout empty; stderr HALT_PR (never echoes TEXT or URL).
    (URL is the output of `git remote get-url origin` and may be empty; it
    is parsed only, never printed. --remote is required.)

target-check --state S --kind K --value V --repo NAME --finalize 0|1 --command review|deep-review [--date YYYY-MM-DD]
    Saved progress has one owner, the root key `target` = {kind, value}:
    default the exact branch name ("" for a detached HEAD); pr the
    PR_TARGET value printed by `pr`; range the RANGE= text; gsd the
    resolved phase folder name; all the narrow path ("" = whole tree).
    Kind and value are compared exactly (`feat/a` is not `feat-a`).
    exit 0: stdout one of
            "TARGET=new\n"     no state file at S
            "TARGET=match\n"   S belongs to this target
            "TARGET=adopt\n"   S has no recorded owner, K is gsd, NAME is
                               non-empty and V does not start with NAME-
                               (the phase id cannot also be a
                               <repo>-<branch> key)
            "TARGET=set-aside\nSUPERSEDED=<S>.superseded-<date>[-N]\n
             NOTICE=<one line>\n"
                               --finalize 0 and S is anything else: S was
                               moved aside, no-clobber, bytes preserved
    exit 1: --finalize 1 and S is not this target's: stderr names the owner
            and both next steps, nothing is moved or written; or the
            set-aside move failed (stderr: the reason, then HALT_SET_ASIDE;
            S left in place).
    A stored owner is shown only after it passed its kind's rule; an invalid
    one gets a generic sentence and is never echoed.

target-stamp --state S --kind K --value V
    The only writer of the root `target`.
    exit 0: "TARGET_RECORD=written\n" (the key was added; every other key
            and pass unchanged; temp file + os.replace) or
            "TARGET_RECORD=unchanged\n" (the same target was present).
    exit 1: HALT_STAMP_OTHER (a different or invalid target is present) or
            HALT_STAMP_STATE (S missing, unreadable, not a JSON object, or
            the write failed); the file is left as it was.

Exit codes: 0 done; 1 a user-facing refusal whose full message is already
on stderr (the fence only exits 1); 2 bad arguments, printed as one fixed
`refused: ...` line on stderr (the fence treats any non-zero exit as a
halt).

Nothing here runs a program or raises on bad input; reasons are fixed
strings that never echo an untrusted value; the phase lookup lists
directories and opens no file; the only write is target-stamp's state
rewrite and target-check's no-clobber set-aside.

I/O: stdlib imports exactly {datetime, json, os, re, sys, tempfile} plus the siblings carry_state and review_archive
"""

import datetime
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import carry_state  # noqa: E402  (strict state parse)
import review_archive  # noqa: E402  (no-clobber set-aside)

EXIT_OK, EXIT_HALT, EXIT_USAGE = 0, 1, 2
KINDS = ("default", "pr", "range", "gsd", "all")
CONTAINER_NAMES = ("phases", "milestones")
CONTAINER_SUFFIX = "-phases"
MAX_LISTED = 20
REASON_ARGS = "refused: scope_bind arguments\n"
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
HALT_UNPRINTABLE_PATH = ("Review halted — the matching phase folder's path holds a line break, "
                         "another control character, $, `, \", \\ or text that is not UTF-8, "
                         "so it cannot be used safely; nothing was scored. Rename the folder, "
                         "then retry.\n")
HALT_RANGE = ("Review halted — the range is not in an accepted form; nothing was scored. "
              "Give two branch names, tags or commit IDs joined by .. or ..., for example "
              "main..feat, origin/main...HEAD, main~3..main or HEAD^..HEAD. Reflog forms such as "
              "HEAD@{1} or @{upstream} are not accepted: use the commit ID instead.\n")
HALT_PR = ("Review halted — the pull request reference is not in an accepted form; nothing was scored. "
           "Give the PR number (for example 13) or its web address (for example "
           "https://github.com/owner/repo/pull/13).\n")
HALT_SET_ASIDE = ("Review halted — the saved progress could not be archived (the line above "
                  "says why); it was left in place and nothing was scored.\n")
HALT_STAMP_OTHER = ("Review halted — the saved progress already belongs to a different review; "
                    "nothing was recorded.\n")
HALT_STAMP_STATE = ("Review halted — the saved progress file could not be read or written; "
                    "nothing was recorded.\n")
COMMANDS = ("review", "deep-review")
MAX_BRANCH_BYTES = 255
# %s = the command word. `<start>` is printed literally: it is advice to the
# reader, and NOTICE text is never substituted into a command.
NOTICE_TAIL = (" Open findings in the archived progress are not carried forward. A default "
               "review's pass 1 covers only uncommitted changes: run /%s <start>..HEAD to "
               "re-review committed work.")
NOTICE_OWNER = "Saved progress for %s was archived (kept at %s). Starting %s at pass 1."
NOTICE_LEGACY = ("Saved progress here was saved by an earlier version of vibe-check, which did "
                 "not record which review it belongs to. It was archived (kept at %s). "
                 "Starting %s at pass 1.")
NOTICE_UNMATCHED = ("Saved progress here could not be matched to a review. It was archived "
                    "(kept at %s). Starting %s at pass 1.")
REFUSE_OWNER = ("Saved progress belongs to %s, not %s. Nothing was written or archived. %s to "
                "close out %s, or run %s to archive that progress and start %s at pass 1.\n")
REFUSE_LEGACY = ("Saved progress here was saved by an earlier version of vibe-check, which did "
                 "not record which review it belongs to, so it cannot be closed out. Nothing "
                 "was written or archived. Run %s to archive it (it is kept next to the state "
                 "file under a .superseded-<date> name) and start %s at pass 1.\n")
REFUSE_UNMATCHED = ("Saved progress here could not be matched to a review, so it cannot be "
                    "closed out. Nothing was written or archived. Run %s to archive it (it is "
                    "kept next to the state file under a .superseded-<date> name) and start %s "
                    "at pass 1.\n")

# The characters a range endpoint may hold (D-10). `*`, not `+`: the
# empty-endpoint rule is its own statement in valid_range.
_ENDPOINT = re.compile(r"[A-Za-z0-9._/~^-]*")
_PR_NUMBER = re.compile(r"[1-9][0-9]*")
# Query and fragment characters of a pull-request web address.
_PR_TAIL = r"[A-Za-z0-9._~=&%+-]*"
# Groups: 1 the kept address, 2 host, 3 port, 4 owner, 5 repo, 6 number.
# No ^ or $: fullmatch is the only anchor.
_PR_ADDRESS = re.compile(
    r"(https?://([A-Za-z0-9.-]+)(?::([0-9]+))?/([A-Za-z0-9._-]+)/"
    r"([A-Za-z0-9._-]+)/pull/([1-9][0-9]*))"
    r"(?:/[A-Za-z0-9][A-Za-z0-9._-]*)*/?"
    r"(?:\?" + _PR_TAIL + r")?(?:#" + _PR_TAIL + r")?")
_PR_IDENTITY = re.compile(
    r"[a-z0-9.-]+(?::[0-9]+)?/[a-z0-9._-]+/[a-z0-9._-]+#[1-9][0-9]*")
_ALL_PATH = re.compile(r"[A-Za-z0-9._*/-]*")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
# Remote forms. Groups: host, port, owner, repo (repo may end in .git).
_USERINFO = r"(?:[A-Za-z0-9._~%:+-]*@)?"
_REMOTE_PATH = r"/([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+)/?"
_REMOTE_HTTP = re.compile(
    r"https?://" + _USERINFO + r"([A-Za-z0-9.-]+)(?::([0-9]+))?"
    + _REMOTE_PATH)
_REMOTE_SSH = re.compile(
    r"ssh://" + _USERINFO + r"([A-Za-z0-9.-]+)(?::([0-9]+))?" + _REMOTE_PATH)
_REMOTE_GIT = re.compile(
    r"git://([A-Za-z0-9.-]+)(?::([0-9]+))?" + _REMOTE_PATH)
_REMOTE_SCP = re.compile(
    _USERINFO + r"([A-Za-z0-9.-]+)():([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+)/?")

_OPTIONS = {
    "phase": ("--planning", "--id"),
    "range": ("--text",),
    "pr": ("--text", "--remote"),
    "target-check": ("--state", "--kind", "--value", "--repo", "--finalize",
                     "--command", "--date"),
    "target-stamp": ("--state", "--kind", "--value"),
}


def _dirs(path):
    """Sorted names of the real directories directly under `path` (a
    symlink is never one); [] when `path` cannot be listed."""
    try:
        with os.scandir(path) as entries:
            return sorted(e.name for e in entries
                          if e.is_dir(follow_symlinks=False))
    except (OSError, ValueError):
        return []


def _is_container(name):
    """The typed-id rule: a folder that holds phases is not a phase."""
    return name in CONTAINER_NAMES or name.endswith(CONTAINER_SUFFIX)


def _holds_phases(m):
    """The structural rule: which `milestones/<m>` folders hold phases."""
    return m.endswith(CONTAINER_SUFFIX)


def _candidates(planning):
    """[(path, name, location)] sorted by path, where location is "active"
    or "archive <m>"."""
    found = [(os.path.join(planning, "phases", name), name, "active")
             for name in _dirs(os.path.join(planning, "phases"))]
    milestones = os.path.join(planning, "milestones")
    for m in _dirs(milestones):
        if _holds_phases(m):
            found += [(os.path.join(milestones, m, name), name, "archive " + m)
                      for name in _dirs(os.path.join(milestones, m))]
    return sorted(found)


def _unprintable(text):
    """True when `text` holds a control character, DEL, a byte that is not
    UTF-8 (a surrogate escape), or one of $ ` " \\."""
    return any(ord(c) < 0x20 or c in '\x7f$`"\\' or 0xDC80 <= ord(c) <= 0xDCFF
               for c in text)


def _list_line(path, name, location):
    """One refusal list line; a path holding unprintable text is masked and
    its location is cut to "active" or "archive"."""
    if _unprintable(path):
        return "  %s (%s)\n" % (UNPRINTABLE, location.split(" ")[0])
    return "  %s (%s)\n" % (path, location)


def _listing(head, matches, tail):
    return head + "".join(_list_line(*c) for c in matches) + tail


def _printable_names(matches):
    return sorted({name for _path, name, _loc in matches
                   if not _unprintable(name)})


def _resolved(candidate):
    """(code, stdout, stderr) for the one matching candidate: its path, or
    HALT_UNPRINTABLE_PATH when the path holds text _unprintable() flags. The
    fence captures the path with $(...), which drops trailing line breaks
    before its own check could see them, so the refusal lives here."""
    where = candidate[0]
    if _unprintable(where):
        return (EXIT_HALT, "", HALT_UNPRINTABLE_PATH)
    return (EXIT_OK, where + "\n", "")


def phase(planning, phase_id):
    """(code, stdout text, stderr text) for one typed phase id."""
    bad_id = (re.fullmatch(r"[A-Za-z0-9._-]+", phase_id) is None
              or phase_id in (".", ".."))
    if bad_id:
        return (EXIT_HALT, "", HALT_PHASE_ID)
    if _is_container(phase_id):
        return (EXIT_HALT, "", HALT_CONTAINER)
    found = _candidates(planning)
    exact = [c for c in found if c[1] == phase_id]
    if len(exact) == 1:
        return _resolved(exact[0])
    if exact:
        return (EXIT_HALT, "", _listing(HALT_DUPLICATE_HEAD, exact,
                                        HALT_DUPLICATE_TAIL))
    prefixed = [c for c in found if c[1].startswith(phase_id + "-")]
    if len(prefixed) == 1:
        return _resolved(prefixed[0])
    if prefixed:
        if len({c[1] for c in prefixed}) == 1:
            return (EXIT_HALT, "", _listing(HALT_DUPLICATE_HEAD, prefixed,
                                            HALT_DUPLICATE_TAIL))
        names = _printable_names(prefixed)
        tail = (HALT_PREFIX_TAIL % (names[0], names[1]) if len(names) >= 2
                else HALT_PREFIX_TAIL_BARE)
        return (EXIT_HALT, "", _listing(HALT_PREFIX_HEAD, prefixed, tail))
    names = _printable_names(found)
    shown = names[:MAX_LISTED]
    hidden = len({c[1] for c in found}) - len(shown)
    if not shown and not hidden:
        return (EXIT_HALT, "", HALT_NOT_FOUND_HEAD
                + "No phase folders were found.\n")
    parts = shown + (["and %d more" % hidden] if hidden else [])
    return (EXIT_HALT, "", HALT_NOT_FOUND_HEAD
            + "Available: " + ", ".join(parts) + "\n")


def _strip_one_newline(text):
    return text[:-1] if text.endswith("\n") else text


def valid_range(text):
    """The D-10 rule on `text` as given (no stripping)."""
    if not isinstance(text, str):
        return False
    at = text.find("..")
    if at < 0:
        return False
    sep = "..." if text[at + 2:at + 3] == "." else ".."
    left, right = text[:at], text[at + len(sep):]
    if not left or not right:
        return False
    if _ENDPOINT.fullmatch(left) is None or _ENDPOINT.fullmatch(right) is None:
        return False
    if left.startswith("-") or right.startswith("-"):
        return False
    return ".." not in right and not right.startswith(".") and not left.endswith(".")


def range_text(text):
    """(code, stdout text, stderr text) for `range --text`."""
    if not isinstance(text, str):
        return (EXIT_HALT, "", HALT_RANGE)
    text = _strip_one_newline(text)
    if not valid_range(text):
        return (EXIT_HALT, "", HALT_RANGE)
    return (EXIT_OK, "RANGE=" + text + "\n", "")


def parse_pr_address(text):
    """(host, port, owner, repo, number, kept) for a pull-request web
    address, port "" when absent and `kept` the address up to /pull/<n>;
    None for anything else."""
    if not isinstance(text, str):
        return None
    m = _PR_ADDRESS.fullmatch(text)
    if m is None:
        return None
    return (m.group(2), m.group(3) or "", m.group(4), m.group(5), m.group(6),
            m.group(1))


def valid_pr_ref(text):
    """A PR_REF value: a number, or an address already cut at /pull/<n>."""
    if not isinstance(text, str):
        return False
    if _PR_NUMBER.fullmatch(text) is not None:
        return True
    address = parse_pr_address(text)
    return address is not None and address[5] == text


def valid_pr_target(text):
    """A PR_TARGET value: a number, or the lower-case distinct identity
    <host>[:<port>]/<owner>/<repo>#<n>."""
    return isinstance(text, str) and (
        _PR_NUMBER.fullmatch(text) is not None
        or _PR_IDENTITY.fullmatch(text) is not None)


def parse_remote(text):
    """(host, port, owner, repo, is_http) for an `origin` remote URL, port
    "" when absent and one trailing .git removed from repo; None when the
    text is not one of the four accepted forms."""
    if not isinstance(text, str):
        return None
    text = _strip_one_newline(text)
    for pattern, is_http in ((_REMOTE_HTTP, True), (_REMOTE_SSH, False),
                             (_REMOTE_GIT, False), (_REMOTE_SCP, False)):
        found = pattern.fullmatch(text)
        if found is None:
            continue
        host, port, owner, repo = found.groups()
        if repo.endswith(".git"):
            repo = repo[:-len(".git")]
        if not repo:
            return None
        return (host, port or "", owner, repo, is_http)
    return None


def same_repository(address, remote):
    """True when the parsed address names the parsed remote's repository.
    A port doubt falls on the distinct side."""
    a_host, a_port, a_owner, a_repo = address[0], address[1], address[2], address[3]
    r_host, r_port, r_owner, r_repo, r_is_http = remote
    same_host = a_host.lower() == r_host.lower()
    same_owner = a_owner.lower() == r_owner.lower()
    same_repo = a_repo.lower() == r_repo.lower()
    same_port = a_port == r_port if r_is_http else a_port == ""
    return same_host and same_owner and same_repo and same_port


def pr_identity(address, remote_text):
    """The PR number when the parsed address is the remote's repository,
    else the lower-case <host>[:<port>]/<owner>/<repo>#<n>."""
    remote = parse_remote(remote_text)
    if remote is not None and same_repository(address, remote):
        return address[4]
    host, port, owner, repo, number = address[:5]
    return "%s%s/%s/%s#%s" % (host.lower(), ":" + port if port else "",
                              owner.lower(), repo.lower(), number)


def pr_ref(text, remote):
    """(code, stdout text, stderr text) for `pr --text --remote`. The remote
    text is only parsed; it is never written to either stream."""
    if not isinstance(text, str):
        return (EXIT_HALT, "", HALT_PR)
    text = _strip_one_newline(text)
    if _PR_NUMBER.fullmatch(text) is not None:
        ref = target = text
    else:
        address = parse_pr_address(text)
        if address is None:
            return (EXIT_HALT, "", HALT_PR)
        ref, target = address[5], pr_identity(address, remote)
    if not (valid_pr_ref(ref) and valid_pr_target(target)):
        return (EXIT_HALT, "", HALT_PR)
    return (EXIT_OK, "PR_REF=%s\nPR_TARGET=%s\n" % (ref, target), "")


def _branch_like(value):
    """The default-kind rule: a str of at most 255 UTF-8 bytes holding no
    control character, no DEL and none of $ ` " \\ ("" = detached HEAD)."""
    if not isinstance(value, str):
        return False
    try:
        size = len(value.encode("utf-8"))
    except UnicodeEncodeError:
        return False
    return size <= MAX_BRANCH_BYTES and not any(
        ord(c) < 0x20 or c in '\x7f$`"\\' for c in value)


def valid_target_value(kind, value):
    """`value` is valid for `kind` (used for --value and for a stored
    target). A gsd value is a phase folder NAME, which may hold a space,
    +, , or parentheses, so the typed-id rule is not applied to it."""
    if kind == "default":
        return _branch_like(value)
    if kind == "pr":
        return valid_pr_target(value)
    if kind == "range":
        return valid_range(value)
    if kind == "gsd":
        return _branch_like(value) and value != "" and "/" not in value
    if kind == "all":
        return isinstance(value, str) and _ALL_PATH.fullmatch(value) is not None
    return False


def valid_target(target):
    """A dict with exactly the keys kind and value, kind in KINDS and value
    valid for that kind."""
    if not isinstance(target, dict) or set(target) != {"kind", "value"}:
        return False
    kind = target["kind"]
    return isinstance(kind, str) and kind in KINDS and valid_target_value(
        kind, target["value"])


def display(kind, value):
    """How a (valid) target is named to the reader."""
    if kind == "default":
        return "branch " + value if value else "a detached HEAD"
    if kind == "pr":
        return "PR #" + value if _PR_NUMBER.fullmatch(value) else "PR " + value
    if kind == "range":
        return "range " + value
    if kind == "gsd":
        return "phase " + value
    return "--all " + value if value else "--all (whole tree)"


def review_command(command, kind, value):
    """The command that reviews a (valid) target, with `command` as the
    command word."""
    if kind == "default":
        return "/" + command
    if kind == "pr" and _PR_NUMBER.fullmatch(value) is None:
        where, number = value.split("#")
        return "/%s https://%s/pull/%s" % (command, where, number)
    if kind == "all":
        return "/%s --all" % command + (" " + value if value else "")
    return "/%s %s" % (command, value)


def _close_out_step(command, kind, value):
    """The next step that closes out an OWNER target."""
    if kind == "default":
        if not value:
            return "Check out that commit and run /%s --finalize" % command
        return "Switch to branch %s and run /%s --finalize" % (value, command)
    return "Run %s --finalize" % review_command(command, kind, value)


def _same_target(stored, kind, value):
    """Exact equality on kind and value (never a sanitized name)."""
    same_kind = stored["kind"] == kind
    same_value = stored["value"] == value
    return same_kind and same_value


def read_state_for_target(state_path):
    """("absent", None) when no regular file is at state_path;
    ("unreadable", None) when it cannot be read, is not strict UTF-8 JSON,
    or is not a JSON object; ("ok", state) otherwise. The one state read."""
    if not os.path.isfile(state_path):
        return "absent", None
    try:
        with open(state_path, "rb") as fh:
            data = fh.read()
        state = carry_state.load_json_text(data.decode("utf-8"))
    except (OSError, ValueError, RecursionError):
        return "unreadable", None
    if not isinstance(state, dict):
        return "unreadable", None
    return "ok", state


def _valid_date(date):
    if not isinstance(date, str) or _DATE.fullmatch(date) is None:
        return False
    try:
        datetime.datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return False
    return True


def _target_args_ok(state_path, kind, value):
    """The state path is non-empty and one printable line (it is printed in
    SUPERSEDED= and NOTICE=); the kind is known; the value obeys its rule."""
    return (isinstance(state_path, str) and state_path != ""
            and not any(ord(c) < 0x20 or c == "\x7f" for c in state_path)
            and kind in KINDS and valid_target_value(kind, value))


def target_check(state_path, kind, value, repo, finalize, command, date=None):
    """(code, stdout text, stderr text) for `target-check`."""
    if not (_target_args_ok(state_path, kind, value)
            and isinstance(repo, str) and finalize in ("0", "1")
            and command in COMMANDS
            and (date is None or _valid_date(date))):
        return (EXIT_USAGE, "", REASON_ARGS)
    status, state = read_state_for_target(state_path)
    if status == "absent":
        return (EXIT_OK, "TARGET=new\n", "")
    stored = state.get("target") if status == "ok" else None
    owner_known = valid_target(stored)
    if owner_known and _same_target(stored, kind, value):
        return (EXIT_OK, "TARGET=match\n", "")
    legacy = status == "ok" and "target" not in state
    legacy_gsd = kind == "gsd" and repo != ""
    could_be_branch_key = value.startswith(repo + "-")
    if legacy and legacy_gsd and not could_be_branch_key:
        return (EXIT_OK, "TARGET=adopt\n", "")
    this = display(kind, value)
    this_command = review_command(command, kind, value)
    if finalize == "1":
        if owner_known:
            owner = display(stored["kind"], stored["value"])
            step = _close_out_step(command, stored["kind"], stored["value"])
            return (EXIT_HALT, "", REFUSE_OWNER % (owner, this, step, owner,
                                                   this_command, this))
        refusal = REFUSE_LEGACY if legacy else REFUSE_UNMATCHED
        return (EXIT_HALT, "", refusal % (this_command, this))
    date = date or datetime.date.today().strftime("%Y-%m-%d")
    try:
        archived = review_archive.archive(
            state_path, os.path.dirname(state_path) or ".",
            review_archive.superseded_base(state_path, date), "")
    except OSError as exc:
        reason = " ".join(str(exc).split())
        return (EXIT_HALT, "", reason + "\n" + HALT_SET_ASIDE)
    if owner_known:
        head = NOTICE_OWNER % (display(stored["kind"], stored["value"]),
                               archived, this)
    elif legacy:
        head = NOTICE_LEGACY % (archived, this)
    else:
        head = NOTICE_UNMATCHED % (archived, this)
    return (EXIT_OK, "TARGET=set-aside\nSUPERSEDED=%s\nNOTICE=%s\n"
            % (archived, head + NOTICE_TAIL % command), "")


def write_target(state_path, state):
    """Atomically rewrite the state file -> True, or False when it could not
    be written. The one write site in this helper: a temp file in the
    state's own directory, fsync, then os.replace."""
    tmp = None
    try:
        data = json.dumps(state, allow_nan=False).encode("utf-8")
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(state_path) or ".",
                                   prefix=".tmp-target-")
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, state_path)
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


def target_stamp(state_path, kind, value):
    """(code, stdout text, stderr text) for `target-stamp`."""
    if not _target_args_ok(state_path, kind, value):
        return (EXIT_USAGE, "", REASON_ARGS)
    status, state = read_state_for_target(state_path)
    if status != "ok":
        return (EXIT_HALT, "", HALT_STAMP_STATE)
    if "target" in state:
        stored = state["target"]
        if valid_target(stored) and _same_target(stored, kind, value):
            return (EXIT_OK, "TARGET_RECORD=unchanged\n", "")
        return (EXIT_HALT, "", HALT_STAMP_OTHER)
    new = json.loads(json.dumps(state, allow_nan=False))
    new["target"] = {"kind": kind, "value": value}
    if not write_target(state_path, new):
        return (EXIT_HALT, "", HALT_STAMP_STATE)
    return (EXIT_OK, "TARGET_RECORD=written\n", "")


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
    parsed = _parse(argv)
    if parsed is None:
        _emit(sys.stderr, REASON_ARGS)
        return EXIT_USAGE
    cmd, opts = parsed
    if cmd == "range" and "--text" in opts:
        code, out, err = range_text(opts["--text"])
    elif cmd == "pr" and "--text" in opts and "--remote" in opts:
        code, out, err = pr_ref(opts["--text"], opts["--remote"])
    elif cmd == "phase" and opts.get("--planning") and "--id" in opts:
        code, out, err = phase(opts["--planning"], opts["--id"])
    elif cmd == "target-check" and len(opts) >= 6 and all(
            o in opts for o in _OPTIONS[cmd][:6]):
        code, out, err = target_check(
            opts["--state"], opts["--kind"], opts["--value"], opts["--repo"],
            opts["--finalize"], opts["--command"], opts.get("--date"))
    elif cmd == "target-stamp" and len(opts) == 3:
        code, out, err = target_stamp(opts["--state"], opts["--kind"],
                                      opts["--value"])
    else:
        _emit(sys.stderr, REASON_ARGS)
        return EXIT_USAGE
    _emit(sys.stdout, out)
    _emit(sys.stderr, err)
    return code


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))

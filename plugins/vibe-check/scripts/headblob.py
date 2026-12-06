"""headblob.py — validate file names, then read their HEAD blobs, in one call.

USAGE.

    python3 headblob.py --paths-file PATH

`--paths-file` names a file holding a JSON list of file names (strings). The
caller writes that file with the Write tool, never with echo or printf, so no
name from the reviewed diff reaches a shell command line. The repository is
the one git finds from this process's working directory.

stdout (exit 0), one JSON object, one key per DISTINCT name in list order:

    {"<name>": {"valid": bool, "blob": "<sha>"|null, "clean": bool,
                "head_blob": "<sha>"|null}}

    valid      the name passed validation (below)
    blob       `git rev-parse HEAD:<name>`, or null when the name is invalid
               or the rev-parse failed (the file is absent at HEAD)
    clean      `git diff --quiet HEAD -- <name>` AND
               `git diff --cached --quiet -- <name>` both exit 0 (HEAD, index
               and working tree agree); false when invalid or rev-parse failed
    head_blob  `blob` when valid, read and clean, else null

    exit 0  result printed (an empty list prints `{}`)
         2  usage error (argparse's own message on stderr)
         3  the paths file is unreadable, not JSON, or not a list of strings
         4  internal failure
On every non-zero exit stdout is empty and stderr holds one line that never
echoes a name or path.

WHAT IT TRANSCRIBES. The HEAD read that Phase 0.5 (`05-state.md`, `head_blob`)
defines and Phases 2, 3 and 5 reuse (`snapshot_blob`, the collect-time
`head_blobs`, `$PRE_BLOBS`/`$PRE_CLEAN`/`$POST_BLOBS`/`$POST_CLEAN`), with the
validation and the three git reads Close out already runs inside
`finalize_inputs.py` (`_head_blobs`). Every primitive is that module's own:
`_git` (argv list, no shell, timeout, stderr dropped), `_toplevel`,
`_guard_command_accepts` (the guard command run in-process), `_up_to_top` and
`_pathspec_for_blob` (the subfolder pathspec rule, owner decision D-19).

VALIDATION FIRST. A name comes from the reviewed diff and may be
attacker-authored, so no git command runs for it until it is valid:
  1. it matches `PATH_RE` (`^[A-Za-z0-9._/-]+$`, from fixcommit.py);
  2. unless it starts with `./` or `../`, it has no empty, `.` or `..` part
     (`src/../a.py`, `a//b.py`, `/abs.py`, `a.py/`). git looks such a name up
     from the top exactly as written and `HEAD:<name>` names nothing, so
     finalize_inputs.py leaves it unbound after a failed rev-parse; refusing
     it here gives the same answer without running git for it;
  3. the guard command `guard.py --root <git rev-parse --show-toplevel>
     --path <name>` exits 0 (`guard.main` in-process; a name argparse reads
     as an option exits 2 and is refused, as in finalize_inputs.py).
The repo root is asked for (one `git rev-parse --show-toplevel`, no name in
it) only once a name has passed checks 1 and 2. An invalid name gets
`valid: false`, every other field null/false, and no git call at all.

WHAT IT DOES NOT DO. It never writes a file, never prints an owner sentence,
and never echoes a name on stderr.

I/O: stdlib imports exactly {argparse, json, os, sys}, plus the sibling
`finalize_inputs` (its git and validation primitives, called in-process) and
`fixcommit` (the PATH_RE constant only).
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import finalize_inputs as fi  # noqa: E402  (git + validation primitives)
from fixcommit import PATH_RE  # noqa: E402  (pre-filter constant only)

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_INPUT = 3
EXIT_INTERNAL = 4


def _invalid():
    return {"valid": False, "blob": None, "clean": False, "head_blob": None}


def _shape_ok(name):
    """Checks 1 and 2 of VALIDATION FIRST (no git, no file system)."""
    if not PATH_RE.match(name):
        return False
    if name.startswith(("./", "../")):
        return True
    return all(part not in ("", ".", "..") for part in name.split("/"))


class _Repo(object):
    """The repo root and the cwd's `../` lift, each asked for once, lazily."""

    def __init__(self, cwd):
        self.cwd = cwd
        self._root = None
        self._up = None
        self._up_known = False

    def root(self):
        if self._root is None:
            self._root = fi._toplevel(self.cwd)
        return self._root

    def up(self):
        if not self._up_known:
            self._up = fi._up_to_top(self.cwd)
            self._up_known = True
        return self._up


def _valid(name, repo):
    """VALIDATION FIRST: True only when every check passes."""
    if not _shape_ok(name):
        return False
    return fi._guard_command_accepts(repo.root(), name)


def read_one(name, repo):
    """The result object for one name; git runs only after validation."""
    if not _valid(name, repo):
        return _invalid()
    result = {"valid": True, "blob": None, "clean": False, "head_blob": None}
    up = repo.up()
    if up is None:
        return result
    rev = fi._git(["rev-parse", "HEAD:" + name], repo.cwd)
    if not fi._ok(rev) or not rev[1].strip():
        return result
    result["blob"] = rev[1].strip()
    spec = fi._pathspec_for_blob(name, up)
    clean = (fi._ok(fi._git(["diff", "--quiet", "HEAD", "--", spec],
                            repo.cwd))
             and fi._ok(fi._git(["diff", "--cached", "--quiet", "--", spec],
                                repo.cwd)))
    result["clean"] = bool(clean)
    if clean:
        result["head_blob"] = result["blob"]
    return result


def head_blob_map(names, cwd=None):
    """{name: result} for each distinct name of `names`, in order."""
    repo = _Repo(cwd)
    out = {}
    for name in names:
        if name not in out:
            out[name] = read_one(name, repo)
    return out


def load_names(path):
    """The list of names in `path`, or None when the file is unreadable, not
    JSON, or not a list of strings."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError, UnicodeError):
        return None
    if not isinstance(data, list) or not all(isinstance(n, str)
                                             for n in data):
        return None
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(prog="headblob.py")
    parser.add_argument("--paths-file", required=True)
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return EXIT_USAGE if exc.code else EXIT_OK
    names = load_names(args.paths_file)
    if names is None:
        sys.stderr.write("headblob.py: the paths file is unreadable or not "
                         "a JSON list of strings\n")
        return EXIT_INPUT
    try:
        text = json.dumps(head_blob_map(names))
    except Exception as exc:  # the boundary: one line, never a traceback
        sys.stderr.write("headblob.py: internal failure (%s)\n"
                         % type(exc).__name__)
        return EXIT_INTERNAL
    sys.stdout.write(text + "\n")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())

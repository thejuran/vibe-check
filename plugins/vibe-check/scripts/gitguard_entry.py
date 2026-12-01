"""gitguard_entry.py — second git-safety hook entry: checks gitguard.py is present.

The git-safety hook is two plain `python3` entries under one PreToolUse
matcher (D-15, D-19): `gitguard.py hook` decides the call, and this script
checks that `gitguard.py` beside it can run. Each script checks the other, so
a damaged install (a script missing, emptied or replaced by a folder) blocks
the call with reinstall steps instead of silently letting it through. Both
entries carry `"onFailure": "block"`, so this script must never exit with
anything other than 0 or 2: any other exit would block every session.

Contract (fail CLOSED on every ambiguity):
  - the checked path is `gitguard.py` in the folder of this script's path AS
    INVOKED (`sys.argv[0]`, not resolved), so a relative invocation is seen
    as relative
  - path not absolute, not a regular file, 0 bytes, or a check that raises
    OSError -> exit 2 with the one reinstall line naming that path
  - otherwise stdin (the tool-call JSON) is read and discarded, nothing is
    printed, exit 0
  - no `check` argument, or anything else -> exit 2 with one usage line
  - any unexpected exception -> exit 2 with the reinstall line; never 1

I/O: stdlib only, imports `os` and `sys`. It never imports gitguard.py (a
broken sibling must not break the checker); the reinstall line text is kept
equal to gitguard.py's by the hook tests.

CLI:

    python3 gitguard_entry.py check     (stdin = the tool-call JSON)
"""

import os
import sys

RECOVERY_LINE = ("vibe-check: the git-safety hook script is missing or empty "
                 "(%s), so Bash, file-edit and agent calls are blocked. In a "
                 "separate terminal run: claude plugin uninstall "
                 "vibe-check@thejuran && claude plugin install "
                 "vibe-check@thejuran, then relaunch Claude Code.\n")
USAGE_LINE = "usage: gitguard_entry.py check\n"
CHECKED_NAME = "gitguard.py"
REFUSE = 2


def script_problem(path):
    """True when `path` is not an absolute, regular, non-empty file."""
    try:
        if not os.path.isabs(path):
            return True
        if not os.path.isfile(path):
            return True
        if os.path.getsize(path) == 0:
            return True
    except OSError:
        return True
    return False


def _drain_stdin():
    """Read and discard the tool-call JSON; a read error changes nothing."""
    stream = getattr(sys.stdin, "buffer", None)
    if stream is None:
        return
    try:
        while stream.read(65536):
            pass
    except (OSError, ValueError):
        pass


def main(argv):
    """-> 0 allow | 2 refuse (one stderr line). Never anything else."""
    target = CHECKED_NAME
    try:
        if list(argv) != ["check"]:
            sys.stderr.write(USAGE_LINE)
            return REFUSE
        target = os.path.join(os.path.dirname(sys.argv[0]), CHECKED_NAME)
        if script_problem(target):
            sys.stderr.write(RECOVERY_LINE % target)
            return REFUSE
        _drain_stdin()
        return 0
    except BaseException:  # noqa: BLE001 — any exit but 0/2 blocks every session
        try:
            sys.stderr.write(RECOVERY_LINE % target)
        except BaseException:  # noqa: BLE001 — stderr itself failed; still 2
            pass
        return REFUSE


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

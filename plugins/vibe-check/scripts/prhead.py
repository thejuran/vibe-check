"""prhead.py — a PR review runs only on the pull request's head commit.

USAGE.

    python3 prhead.py --root <repo top> --pr-head <text> --ref <PR_REF>
                      --target <PR_TARGET>

`--pr-head` is what `gh pr view "<pr-ref>" --json headRefOid --jq
.headRefOid` printed (empty when gh failed). `--ref` and `--target` are the
literals 00-scope.md's check fence printed after `PR_REF=` and `PR_TARGET=`.

    exit 0  stdout `PR_HEAD_CHECK=match`: the checkout's HEAD commit is the
            PR's head commit
         1  stdout empty, stderr one `Review halted — …` paragraph: HEAD is a
            different commit, the PR head is not a 40- or 64-hex commit id
            (gh failed or printed something else), or HEAD could not be read
         2  usage error, or a --ref / --target that is not a value the check
            fence prints (stderr one line; nothing echoed; no git command)

WHY (rulings PR-CARRY-FIX and PR-CARRY-SCOPE, 71-10). A PR review reads the
PR's diff from gh, but every later "HEAD" read — the carried findings' line
content (30-collect-score.md step 0), headblob.py, `$TOUCHED_PATHS` — reads
the local checkout. From a checkout that is not the PR head, pass 2+ marked a
carried finding `fixed since last pass` and, with no fresh report, dropped it
(reproduced, 71-LIVE.md). So every PR review pass stops before the snapshot,
the diff, any saved-progress read or write and any reviewer unless HEAD is
the PR head commit. Close out (`--finalize`) does not run this check.

Matching commits do not mean the checkout is on the PR's branch: the check
is on the commit only. Saved progress stays tied to the branch it was saved
on, and the message says so.

I/O: stdlib imports exactly {argparse, os, re, sys}, plus the sibling
`finalize_inputs` (`_git`: argv list, no shell, timeout, stderr dropped) and
`scope_bind` (`valid_pr_ref`, `valid_pr_target`, `display`).
"""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import finalize_inputs as fi  # noqa: E402  (git primitive)
import scope_bind  # noqa: E402  (PR_REF / PR_TARGET validation, display)

EXIT_OK = 0
EXIT_HALT = 1
EXIT_USAGE = 2

OBJECT_ID_RE = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
SHORT = 12

NOTHING_DONE = ("Nothing was reviewed or written, and saved review progress "
                "is unchanged.")


def _way_forward(ref):
    return ('Check out the pull request\'s head commit and run the same review '
            'command again — for example `gh pr checkout "%s"`, which also '
            'works for a pull request from a fork (if that branch is already '
            'checked out, pull it first). Saved review progress stays tied '
            'to the branch it was saved on, so progress saved on another '
            'branch is not continued here.' % ref)


def local_head(root):
    """The checkout's HEAD commit id, or None when it cannot be read."""
    result = fi._git(["rev-parse", "--verify", "--quiet", "HEAD^{commit}"],
                     root)
    if not fi._ok(result):
        return None
    sha = result[1].strip()
    return sha if OBJECT_ID_RE.fullmatch(sha) else None


def check(root, pr_head, ref, target):
    """(exit code, stdout text, stderr text)."""
    name = scope_bind.display("pr", target)
    if not OBJECT_ID_RE.fullmatch(pr_head):
        return EXIT_HALT, "", (
            "Review halted — could not read the head commit of %s (the "
            "`gh pr view` call failed or printed something that is not a "
            "commit id), so this review cannot confirm it would run on that "
            "commit. %s Check that gh is signed in and can see the pull "
            "request. %s\n" % (name, NOTHING_DONE, _way_forward(ref)))
    local = local_head(root)
    if local is None:
        return EXIT_HALT, "", (
            "Review halted — could not read this checkout's commit (`git "
            "rev-parse HEAD` failed), so this review cannot confirm it would "
            "run on the head commit of %s. %s %s\n"
            % (name, NOTHING_DONE, _way_forward(ref)))
    if local == pr_head:
        return EXIT_OK, "PR_HEAD_CHECK=match\n", ""
    return EXIT_HALT, "", (
        "Review halted — a review of %s runs only on its head commit, and "
        "this checkout is a different commit (checked out: %s; pull request "
        "head: %s). Findings saved by an earlier pass are rechecked against "
        "the checked-out code, so reviewing here could report a real "
        "finding as fixed. %s %s\n"
        % (name, local[:SHORT], pr_head[:SHORT], NOTHING_DONE,
           _way_forward(ref)))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="prhead.py")
    for flag in ("--root", "--pr-head", "--ref", "--target"):
        parser.add_argument(flag, required=True)
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return EXIT_USAGE if exc.code else EXIT_OK
    if not (scope_bind.valid_pr_ref(args.ref)
            and scope_bind.valid_pr_target(args.target)):
        sys.stderr.write("Review halted — the pull-request head check was "
                         "given a reference that the PR check fence does not "
                         "print; nothing was reviewed or written.\n")
        return EXIT_USAGE
    code, out, err = check(args.root, args.pr_head, args.ref, args.target)
    sys.stdout.write(out)
    sys.stderr.write(err)
    return code


if __name__ == "__main__":
    sys.exit(main())

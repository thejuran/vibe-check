"""codex_line.py — the one Codex outcome line of a deep review.

USAGE (the score fence of phases/review/30-collect-score.md, step 4).

    printf '%s' "$SCORED" | python3 -E -s codex_line.py
        --command <review|deep-review> --outcome <joined|skipped|failed|off>
        --detail <text> --mode <auto|on|off>

    exit 0  stdout one line `CODEX_LINE=<text>`:
              joined   `✓ Codex joined — N findings (M cross-confirmed)`
                       N = scored rows (`findings[]` on stdin) whose
                       `attribution` holds `codex-adversarial`; M = those
                       that also hold another lane. `--detail` empty.
              skipped  `⊘ Codex skipped: <slug>`, the slug one of
                       codex_gate.SLUGS except the collection-time
                       `timeout` (a skipped pass was never launched).
              failed   one of the four fixed texts, chosen by
                       `--detail` cap | exit | no-result | unreadable.
              off      `⊘ Codex off via [noise] codex=off`.
            `--mode on` puts `⚠ ` before the skipped, failed and off lines
            (D-12); joined never changes. `--command review` prints
            `CODEX_LINE=` with nothing after it, whatever else it gets:
            /review never runs Codex and shows no Codex line.
         2  anything else (unknown outcome, detail or mode; stdin on joined
            not a JSON object with a `findings` list of objects): stdout
            empty, one stderr line, no traceback. The helper never invents
            an outcome; the report then shows a fixed "could not be
            generated" text instead.

WHY (ruling X-LINE, 71-10). In live session X Codex joined with 2 findings,
both cross-confirmed, and the model never printed the required outcome line:
prose alone does not make the line appear. The score fence runs on every
review and holds the scored rows, so the line is computed there and the
report renders the printed literal.

I/O: stdlib imports exactly {argparse, json, os, sys}, plus the sibling
`codex_gate` (SLUGS). Reads stdin only on joined; writes UTF-8 bytes so the
glyphs survive any locale.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import codex_gate  # noqa: E402  (the sealed skip slugs)

EXIT_OK = 0
EXIT_REFUSED = 2

CODEX = "codex-adversarial"
SKIP_SLUGS = tuple(s for s in codex_gate.SLUGS if s != "timeout")
FAILED = {
    "cap": "✗ Codex failed: hit the 300 s limit",
    "exit": "✗ Codex failed: exited with an error",
    "no-result": "✗ Codex failed: no result arrived",
    "unreadable": "✗ Codex failed: output unreadable",
}
OFF = "⊘ Codex off via [noise] codex=off"
LOUD = "⚠ "
MODES = ("auto", "on", "off")


class Refused(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused("usage: " + message)


def _parse(argv):
    parser = _Parser(add_help=False)
    for name in ("--command", "--outcome", "--detail", "--mode"):
        parser.add_argument(name, required=True)
    return parser.parse_args(argv)


def _counts(raw):
    """(N, M) from the scored JSON bytes."""
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise Refused("stdin is not JSON")
    if not isinstance(doc, dict) or not isinstance(doc.get("findings"), list):
        raise Refused("stdin has no findings list")
    n = m = 0
    for row in doc["findings"]:
        if not isinstance(row, dict):
            raise Refused("a findings row is not an object")
        lanes = row.get("attribution")
        if not isinstance(lanes, list) or CODEX not in lanes:
            continue
        n += 1
        if any(lane != CODEX for lane in lanes):
            m += 1
    return n, m


def line(args, read_stdin):
    """The text after `CODEX_LINE=`; raises Refused."""
    if args.command == "review":
        return ""
    if args.command != "deep-review":
        raise Refused("unknown --command")
    if args.mode not in MODES:
        raise Refused("unknown --mode")
    outcome, detail = args.outcome, args.detail
    if outcome == "joined":
        if detail:
            raise Refused("joined takes no --detail")
        n, m = _counts(read_stdin())
        return "✓ Codex joined — %d findings (%d cross-confirmed)" % (n, m)
    if outcome == "skipped":
        if detail not in SKIP_SLUGS:
            raise Refused("unknown skip reason")
        text = "⊘ Codex skipped: " + detail
    elif outcome == "failed":
        if detail not in FAILED:
            raise Refused("unknown failure kind")
        text = FAILED[detail]
    elif outcome == "off":
        if detail:
            raise Refused("off takes no --detail")
        text = OFF
    else:
        raise Refused("unknown --outcome")
    return LOUD + text if args.mode == "on" else text


def main(argv=None):
    try:
        args = _parse(sys.argv[1:] if argv is None else argv)
        text = line(args, lambda: sys.stdin.buffer.read())
    except Refused as exc:
        sys.stderr.write("codex_line.py: %s; no Codex line printed\n" % exc)
        return EXIT_REFUSED
    sys.stdout.buffer.write(("CODEX_LINE=" + text + "\n").encode("utf-8"))
    sys.stdout.flush()
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())

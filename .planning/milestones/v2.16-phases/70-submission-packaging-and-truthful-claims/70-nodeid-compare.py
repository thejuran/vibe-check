"""Node-ID identity check for the Phase 70 test-file split (D-03/D-04).

Stdlib only; run as `python3 -I 70-nodeid-compare.py <subcommand>`.

Subcommands:
  outcomes <junit.xml>
      Print one `node id<TAB>outcome` line per test case (outcome is `passed`
      or `skipped`). Any failure or error in the result file is a stop.
  compare <ids-before> <ids-after> <map.tsv> <outcomes-before> <outcomes-after>
      Map every before ID through the map (`old id<TAB>new id`; an ID with no
      row maps to itself) and require the after list, narrowed to the compared
      files, to hold exactly those IDs, once each, with the same outcome.
  selftest
      Run the failing shapes and the scope cases on in-memory inputs; exit 0
      only when each is reported under its own heading.
"""

import sys
import xml.etree.ElementTree as ElementTree

PLUGIN_CLASSNAME_PREFIX = "plugins.vibe-check.scripts."
PLUGIN_PATH_PREFIX = "plugins/vibe-check/scripts/"
OUTCOMES = ("passed", "skipped")


class Stop(Exception):
    def __init__(self, message, details=()):
        Exception.__init__(self, message)
        self.message = message
        self.details = list(details)


def _test_id(classname, name):
    if classname.startswith(PLUGIN_CLASSNAME_PREFIX):
        rest = classname[len(PLUGIN_CLASSNAME_PREFIX):]
        module, _, cls = rest.partition(".")
        if module and "." not in cls:
            path = PLUGIN_PATH_PREFIX + module + ".py"
            return "%s::%s::%s" % (path, cls, name) if cls else "%s::%s" % (path, name)
    return "%s::%s" % (classname, name)


def junit_outcomes(xml_path):
    root = ElementTree.parse(xml_path).getroot()
    rows = []
    bad = []
    for case in root.iter("testcase"):
        tid = _test_id(case.get("classname", ""), case.get("name", ""))
        if case.find("failure") is not None or case.find("error") is not None:
            bad.append(tid)
        elif case.find("skipped") is not None:
            rows.append((tid, "skipped"))
        else:
            rows.append((tid, "passed"))
    if bad:
        raise Stop("FAILED OR ERRORED TESTS IN %s" % xml_path, bad)
    if not rows:
        raise Stop("RESULT FILE HOLDS NO TEST CASES: %s" % xml_path)
    return sorted(rows)


def file_of(test_id):
    return test_id.split("::", 1)[0]


def rest_of(test_id):
    return test_id.split("::", 1)[1] if "::" in test_id else ""


def compare(before_ids, after_ids, map_rows, outcomes_before, outcomes_after):
    """Return (problems, info). problems: list of (heading, [items])."""
    problems = []
    info = []
    mapping = {}
    bad_rows = []
    for old, new in map_rows:
        if "::" not in old or "::" not in new or rest_of(old) != rest_of(new):
            bad_rows.append("%s -> %s" % (old, new))
        if old in mapping and mapping[old] != new:
            bad_rows.append("%s mapped twice" % old)
        mapping[old] = new
    if bad_rows:
        problems.append(("map changes more than the file", bad_rows))

    compared_files = set(file_of(i) for i in before_ids)
    compared_files.update(file_of(new) for new in mapping.values())

    ignored = {}
    kept_after = []
    for tid in after_ids:
        f = file_of(tid)
        if f in compared_files:
            kept_after.append(tid)
        else:
            ignored[f] = ignored.get(f, 0) + 1
    for f in sorted(ignored):
        info.append("ignored (file not in the before list or the map): %s %d" % (f, ignored[f]))

    seen = set()
    dups = []
    for tid in kept_after:
        if tid in seen:
            dups.append(tid)
        seen.add(tid)
    if dups:
        problems.append(("duplicated", sorted(set(dups))))

    mapped_before = set(mapping.get(i, i) for i in before_ids)
    after_set = set(kept_after)
    missing = sorted(mapped_before - after_set)
    unexpected = sorted(after_set - mapped_before)
    if missing:
        problems.append(("missing", missing))
    if unexpected:
        problems.append(("unexpected", unexpected))

    after_out = {}
    for tid, out in outcomes_after:
        after_out[tid] = out
    changed = []
    for tid, out in outcomes_before:
        new = mapping.get(tid, tid)
        got = after_out.get(new)
        if got != out:
            changed.append("%s: %s -> %s (as %s)" % (tid, out, got, new))
    if changed:
        problems.append(("outcome changed", changed))

    info.append("IDs before: %d" % len(before_ids))
    info.append("IDs after (compared): %d" % len(kept_after))
    info.append("IDs after (ignored): %d" % sum(ignored.values()))
    info.append("rows mapped: %d" % len(mapping))
    info.append("outcomes compared: %d" % len(outcomes_before))
    return problems, info


def _read_lines(path):
    with open(path, encoding="utf-8") as fh:
        return [ln.rstrip("\n") for ln in fh if ln.strip()]


def _read_pairs(path):
    rows = []
    for ln in _read_lines(path):
        parts = ln.split("\t")
        if len(parts) != 2:
            raise Stop("NOT A TWO-COLUMN ROW in %s" % path, [ln])
        rows.append((parts[0], parts[1]))
    return rows


def _read_outcomes(path):
    rows = _read_pairs(path)
    bad = [a + "\t" + b for a, b in rows if b not in OUTCOMES]
    if bad:
        raise Stop("OUTCOME NOT passed/skipped in %s" % path, bad)
    return rows


def _report(problems, info, out=sys.stdout, err=sys.stderr):
    for line in info:
        out.write(line + "\n")
    if problems:
        for heading, items in problems:
            err.write("%s (%d):\n" % (heading, len(items)))
            for it in items:
                err.write("  " + it + "\n")
        err.write("node-ID comparison failed — STOPPING\n")
        return 1
    out.write("node-ID comparison: OK\n")
    return 0


def selftest():
    a = "plugins/vibe-check/scripts/test_a.py::TestX::test_one"
    b = "plugins/vibe-check/scripts/test_a.py::TestX::test_two"
    b_moved = "plugins/vibe-check/scripts/test_a_split.py::TestX::test_two"
    other = "plugins/vibe-check/scripts/test_other_new.py::TestZ::test_z"
    before = [a, b]
    m = [(b, b_moved)]
    ob = [(a, "passed"), (b, "skipped")]
    oa = [(a, "passed"), (b_moved, "skipped")]

    cases = [
        ("passing case", ([a, b_moved], m, oa), None),
        ("missing", ([a], m, oa), "missing"),
        ("unexpected", ([a, b_moved, a.replace("test_one", "test_extra")], m, oa), "unexpected"),
        ("duplicated", ([a, b_moved, b_moved], m, oa), "duplicated"),
        ("outcome changed", ([a, b_moved], m, [(a, "skipped"), (b_moved, "skipped")]), "outcome changed"),
        ("map changes more than the file",
         ([a, "plugins/vibe-check/scripts/test_a_split.py::TestY::test_two"],
          [(b, "plugins/vibe-check/scripts/test_a_split.py::TestY::test_two")],
          [(a, "passed"), ("plugins/vibe-check/scripts/test_a_split.py::TestY::test_two", "skipped")]),
         "map changes more than the file"),
        ("scope: unrelated new file is ignored", ([a, b_moved, other], m, oa), None),
        ("scope: extra ID in a before-list file is unexpected",
         ([a, b_moved, "plugins/vibe-check/scripts/test_a.py::TestX::test_three"], m, oa), "unexpected"),
    ]
    ok = True
    for label, (after, rows, outs_after), want in cases:
        problems, info = compare(before, after, rows, ob, outs_after)
        headings = [h for h, _ in problems]
        if want is None:
            good = not problems
            if label.startswith("scope: unrelated"):
                good = good and any(l.startswith("ignored") and "test_other_new.py 1" in l for l in info)
        else:
            good = want in headings
        sys.stdout.write("%s %s -> %s\n" % ("DETECTED" if good and want else ("OK" if good else "FAIL"),
                                           label, headings or "no problems"))
        ok = ok and good
    if not ok:
        sys.stderr.write("selftest did not report every shape — STOPPING\n")
        return 1
    sys.stdout.write("selftest: OK\n")
    return 0


def main(argv):
    try:
        if len(argv) == 1 and argv[0] == "selftest":
            return selftest()
        if len(argv) == 2 and argv[0] == "outcomes":
            for tid, out in junit_outcomes(argv[1]):
                sys.stdout.write("%s\t%s\n" % (tid, out))
            return 0
        if len(argv) == 6 and argv[0] == "compare":
            before = _read_lines(argv[1])
            after = _read_lines(argv[2])
            rows = _read_pairs(argv[3])
            ob = _read_outcomes(argv[4])
            oa = _read_outcomes(argv[5])
            problems, info = compare(before, after, rows, ob, oa)
            return _report(problems, info)
        sys.stderr.write(__doc__)
        return 2
    except Stop as exc:
        for line in exc.details:
            sys.stderr.write(line + "\n")
        sys.stderr.write(exc.message + " — STOPPING\n")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

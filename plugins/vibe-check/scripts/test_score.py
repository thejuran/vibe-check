"""Pinning unit tests for score.py — the deterministic-core extraction (Phase 16).

This is the FIRST test suite in the plugin. It pins the CURRENT scoring.md +
review.md behavior byte-for-byte so the extraction is provably equivalent
(Phase 17 hardens; Phase 16 only freezes the current outputs).

Run from repo root:
    python3 -m unittest discover -s plugins/vibe-check/scripts -p 'test_*.py'
Or from this dir:
    cd plugins/vibe-check/scripts && python3 -m unittest

NOTE: importing `os`/`ast`/`subprocess` in THIS test file is fine — the import
ban is on score.py exclusively. The AST test below enforces that ban on score.py.
"""

import ast
import io
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

# Make `import score` resolve when unittest discovery runs from the repo root.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config  # noqa: E402  (sibling module — the config→envelope→score proof)
import score  # noqa: E402  (sibling module under test)
import replay  # noqa: E402  (sibling — loads the pre-H-LANE scorer blob for rollback proofs)
import state_shape  # noqa: E402  (sibling — the persisted-envelope key-set checker)
from unittest import mock  # noqa: E402

SCORE_PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "score.py")

# GOLDEN sha256 stable_hash digest (T-16-01) — the SINGLE source of truth.
# This is an INDEPENDENTLY hard-coded literal, NOT recomputed via
# score.stable_hash(...) (that would make the freeze tautological) and NOT
# re-pinned to a new value (it keys persisted medium_acknowledgments dismissals —
# any drift silently breaks them; Pitfall 4). Both golden-digest tests reference
# this one constant so the frozen value lives in exactly ONE place.
GOLDEN_DIGEST = "7a516d0120c0ff3110198c731f49a775d55dd06071e1831e4a554c7bff793124"

# The score.py blob at the 41-05 commit (0ee3818) — the last scorer before H-LANE.
# Content-addressed and immutable: the rollback and mutation proofs run the REAL
# pre-H-LANE code through replay.load_scorer("blob:" + ...), never a stub.
PRE_HLANE_SCORER_BLOB = "0f6852ad24a199ee1a556d5595d7f69ce64663cc"

# The score.py blob before the decision snapshot and verdict guard were added (the
# last scorer whose output carries no `snapshot` / `resolved`). Byte-safety proofs
# run the same envelope through both and compare with `snapshot` popped.
PRE_SNAPSHOT_SCORER_BLOB = "79593bcb4282d095f9948200e80db215c3897ead"

# The score.py blob before D-05 (per-member second-opinion qualification): the
# R7 pre-Phase-53 base. The persistence-arm pin compares against it verbatim.
PRE_D05_SCORER_BLOB = "d4f9fb14aea5f934a12dadf34e357626f7047ba5"


# --------------------------------------------------------------------------- #
# Test fixtures / helpers
# --------------------------------------------------------------------------- #
def make_finding(**overrides):
    """A minimal valid finding (agent-output-schema shape) with sane defaults.

    Defaults are chosen so the bare finding scores predictably:
    agent_confidence=100, severity=critical (+0), no diff/silenced/intent/etc.
    """
    f = {
        "id": "x-001",
        "file": "src/a.py",
        "line": 10,
        "title": "some bug",
        "category": "bug",
        "cwe": None,
        "severity": "critical",
        "agent_confidence": 100,
        "in_diff": False,
        "intent_doc_match": None,
        "problem": "p",
        "current_code": "  x = 1",
        "fix_hint": None,
        "why_it_matters": "w",
        "silenced_marker_nearby": False,
        "agent": "bugs",
    }
    f.update(overrides)
    return f


# v2.10 Wave 1 B-REWEIGHT (D-15): make_finding's default agent "bugs" carries a
# DERIVED lone-lane confidence offset (<= 0; 0 if a re-derivation drops it). Lone-lane
# run()-level expectations that are not about B-REWEIGHT compensate by this value so
# they keep testing what they were written to test.
BUGS_OFF = score.AGENT_CONFIDENCE_OFFSET.get("bugs", 0)


def score_of(finding, *, in_diff=False, silenced=False, cross_confirmed=False,
             persisted=False):
    """Convenience wrapper around score.compute_score with keyword overrides."""
    return score.compute_score(
        finding,
        in_diff=in_diff,
        silenced=silenced,
        cross_confirmed=cross_confirmed,
        persisted=persisted,
    )


# --------------------------------------------------------------------------- #
# band_for — every band boundary (D-07)
# --------------------------------------------------------------------------- #
class TestBandBoundaries(unittest.TestCase):
    def test_95_is_critical(self):
        self.assertEqual(score.band_for(95), "critical")

    def test_100_is_critical(self):
        self.assertEqual(score.band_for(100), "critical")

    def test_94_is_warning(self):
        self.assertEqual(score.band_for(94), "warning")

    def test_80_is_warning(self):
        self.assertEqual(score.band_for(80), "warning")

    def test_79_is_medium(self):
        self.assertEqual(score.band_for(79), "medium")

    def test_70_is_medium(self):
        self.assertEqual(score.band_for(70), "medium")

    def test_69_is_below_both_thresholds(self):
        # <70 is below both /review (80) and /deep-review (70) thresholds —
        # never a rendered band.
        self.assertIsNone(score.band_for(69))

    def test_0_is_below(self):
        self.assertIsNone(score.band_for(0))


# --------------------------------------------------------------------------- #
# band_for thresholds override — the v2.8 config knob (CONFIG-04, D-02)
# --------------------------------------------------------------------------- #
class TestThresholdsOverride(unittest.TestCase):
    """A non-default `thresholds` arg moves the band tunably; the default path
    (absent / None / the built-in _DEFAULT_BANDS) is byte-stable to today's
    literals. band_for is the single writer of band; this proves the script-
    enforced side of the config surface is tunable when present and inert when
    absent (D-02 / spec §5)."""

    def test_82_is_critical_under_lowered_floors(self):
        # critical floor lowered to 80 -> 82 >= 80 bands critical (tunable up).
        self.assertEqual(
            score.band_for(82, {"critical": 80, "warning": 75, "medium": 70}),
            "critical",
        )

    def test_74_is_medium_under_raised_floors(self):
        # 74 is below the raised warning floor (80) but >= medium (70) -> medium.
        self.assertEqual(
            score.band_for(74, {"critical": 90, "warning": 80, "medium": 70}),
            "medium",
        )

    def test_72_is_medium_under_raised_floors(self):
        # 72 below warning(80), >= medium(70) -> medium (the plan's tunable case).
        self.assertEqual(
            score.band_for(72, {"critical": 90, "warning": 80, "medium": 70}),
            "medium",
        )

    def test_60_is_below_all_raised_floors(self):
        # 60 below medium(70) -> None (below all bands).
        self.assertIsNone(
            score.band_for(60, {"critical": 90, "warning": 80, "medium": 70})
        )

    def test_default_arg_matches_no_arg(self):
        # D-02 byte-stability: the parameterized default equals today's literals,
        # whether thresholds is omitted, None, or the built-in _DEFAULT_BANDS.
        for s in (0, 69, 70, 79, 80, 94, 95, 100):
            with self.subTest(score=s):
                self.assertEqual(score.band_for(s), score.band_for(s, None))
                self.assertEqual(
                    score.band_for(s), score.band_for(s, score._DEFAULT_BANDS)
                )


# --------------------------------------------------------------------------- #
# band_for thresholds crash-safety — Finding #2 / T-30-06 (never raise)
# --------------------------------------------------------------------------- #
class TestThresholdsCrashSafe(unittest.TestCase):
    """A stale / buggy config.py must never crash the scorer. band_for accepts a
    thresholds dict ONLY when all three floors are present AND each is a usable
    non-bool int; ANY malformed value degrades to the WHOLE built-in default set
    and NEVER raises. The bool case is mandatory (isinstance(True, int) is True),
    and a string sub-key must not reach `score >= "80"` (TypeError)."""

    # The boundary scores every case is asserted across.
    BOUNDARY_SCORES = (0, 69, 70, 79, 80, 94, 95, 100)

    # Each malformed thresholds value: it must NOT raise and must band exactly as
    # band_for(s) (today's literals) for every boundary score.
    MALFORMED = {
        "string_sub_key": {"critical": "80", "warning": 75, "medium": 70},
        "none_sub_key": {"critical": None, "warning": 75, "medium": 70},
        "float_sub_key": {"critical": 80.0, "warning": 75, "medium": 70},
        "bool_sub_key": {"critical": True, "warning": 75, "medium": 70},
        "missing_key": {"warning": 75, "medium": 70},
        "not_a_dict": "not-a-dict",
        "empty_dict": {},
        "list_value": [80, 75, 70],
    }

    def test_malformed_thresholds_never_raise_and_match_default(self):
        for name, bad in self.MALFORMED.items():
            for s in self.BOUNDARY_SCORES:
                with self.subTest(case=name, score=s):
                    # Must not raise, and must equal the default-literal banding.
                    self.assertEqual(score.band_for(s, bad), score.band_for(s))

    def test_bool_sub_key_is_rejected_not_treated_as_int(self):
        # Explicit: True/False are int subclasses; a plain int check would accept
        # them. band_for must reject a bool floor and fall back to the defaults.
        self.assertEqual(
            score.band_for(95, {"critical": True, "warning": 75, "medium": 70}),
            score.band_for(95),
        )


# --------------------------------------------------------------------------- #
# Severity weight branches (scoring.md:21-26) — applied LAST before clamp
# --------------------------------------------------------------------------- #
class TestSeverityWeight(unittest.TestCase):
    # Base finding: agent_confidence=80, no other modifiers, so the result
    # isolates the severity weight: 80 + weight.
    def _base(self, severity):
        return make_finding(agent_confidence=80, severity=severity)

    def test_critical_plus_zero(self):
        self.assertEqual(score_of(self._base("critical")), 80)

    def test_high_minus_three(self):
        self.assertEqual(score_of(self._base("high")), 77)

    def test_medium_minus_eight(self):
        self.assertEqual(score_of(self._base("medium")), 72)

    def test_low_minus_twenty(self):
        self.assertEqual(score_of(self._base("low")), 60)

    def test_unset_severity_fallback_minus_eight(self):
        # severity missing entirely -> -8 medium-equivalent fallback.
        f = make_finding(agent_confidence=80)
        del f["severity"]
        self.assertEqual(score_of(f), 72)

    def test_unrecognized_severity_fallback_minus_eight(self):
        self.assertEqual(score_of(self._base("bogus")), 72)


# --------------------------------------------------------------------------- #
# Each additive modifier in isolation (scoring.md:11-19)
# --------------------------------------------------------------------------- #
class TestAdditiveModifiers(unittest.TestCase):
    def _base(self):
        # agent_confidence=50, severity critical (+0) so the delta is the modifier.
        return make_finding(agent_confidence=50, severity="critical")

    def test_in_diff_plus_twenty(self):
        self.assertEqual(score_of(self._base(), in_diff=True), 70)

    def test_silenced_minus_fifty(self):
        # 50 - 50 = 0 (pre-clamp 0, not <0, so it survives as 0).
        self.assertEqual(score_of(self._base(), silenced=True), 0)

    def test_compliance_agent_plus_twenty(self):
        f = self._base()
        f["agent"] = "compliance"
        self.assertEqual(score_of(f), 70)

    def test_non_compliance_agent_no_bonus(self):
        f = self._base()
        f["agent"] = "security"
        self.assertEqual(score_of(f), 50)

    def test_cross_confirmed_plus_ten(self):
        self.assertEqual(score_of(self._base(), cross_confirmed=True), 60)

    def test_persisted_plus_fifteen(self):
        self.assertEqual(score_of(self._base(), persisted=True), 65)

    def test_two_agent_finding_scores_exactly_ten_over_one_agent(self):
        base = score_of(self._base(), cross_confirmed=False)
        confirmed = score_of(self._base(), cross_confirmed=True)
        self.assertEqual(confirmed - base, 10)


# --------------------------------------------------------------------------- #
# Intent-doc MUTUAL EXCLUSION (D-12) — elif, strictly greater-than
# --------------------------------------------------------------------------- #
class TestIntentDocMutualExclusion(unittest.TestCase):
    def _base(self, confidence):
        return make_finding(
            agent_confidence=100,
            severity="critical",
            intent_doc_match={"doc": "PLAN.md", "section": "s", "quote": "q",
                              "confidence": confidence},
        )

    def test_strong_match_minus_100_only_not_130(self):
        # confidence 0.95 > 0.9 -> -100 ONLY (never -100 then -30 stacked).
        # 100 - 100 = 0 (survives at floor).
        self.assertEqual(score_of(self._base(0.95)), 0)

    def test_partial_match_minus_30(self):
        # confidence 0.8 -> -30. 100 - 30 = 70.
        self.assertEqual(score_of(self._base(0.8)), 70)

    def test_exactly_0_7_no_penalty_strictly_greater(self):
        # 0.7 is NOT > 0.7 -> no penalty. 100 - 0 = 100.
        self.assertEqual(score_of(self._base(0.7)), 100)

    def test_just_above_0_7_gets_penalty(self):
        self.assertEqual(score_of(self._base(0.71)), 70)

    def test_exactly_0_9_only_partial_penalty(self):
        # 0.9 is NOT > 0.9, but IS > 0.7 -> -30 (partial), not -100.
        self.assertEqual(score_of(self._base(0.9)), 70)

    def test_null_intent_doc_no_penalty(self):
        f = make_finding(agent_confidence=100, severity="critical",
                         intent_doc_match=None)
        self.assertEqual(score_of(f), 100)

    def test_malformed_intent_doc_treated_as_no_match(self):
        # Defensive (V5/T-16-02): a malformed intent_doc_match (missing
        # confidence) must be treated as no match, not crash.
        f = make_finding(agent_confidence=100, severity="critical",
                         intent_doc_match={"doc": "PLAN.md"})
        self.assertEqual(score_of(f), 100)


# --------------------------------------------------------------------------- #
# Clamp [0,100] at both ends (scoring.md:29)
# --------------------------------------------------------------------------- #
class TestClamp(unittest.TestCase):
    def test_over_100_clamps_to_100(self):
        # agent_confidence=100, +20 in_diff, +20 compliance, +10 cross,
        # +15 persisted = 165 pre-clamp -> clamp 100.
        f = make_finding(agent_confidence=100, severity="critical",
                         agent="compliance")
        self.assertEqual(
            score_of(f, in_diff=True, cross_confirmed=True, persisted=True),
            100,
        )

    def test_floor_survivor_clamps_to_0_not_dropped(self):
        # pre-clamp exactly 0 must survive as 0 (only pre-clamp <0 drops).
        f = make_finding(agent_confidence=50, severity="critical")
        self.assertEqual(score_of(f, silenced=True), 0)


# --------------------------------------------------------------------------- #
# DROP rule (D-14) — pre-clamp < 0 ⇒ DROP entirely (not clamp-to-0)
# --------------------------------------------------------------------------- #
class TestDropRule(unittest.TestCase):
    def test_pre_clamp_negative_returns_drop_signal(self):
        # agent_confidence=40, silenced -50, severity medium -8 = -18 pre-clamp.
        # < 0 -> DROP (compute_score returns None, the drop signal).
        f = make_finding(agent_confidence=40, severity="medium")
        self.assertIsNone(score_of(f, silenced=True))

    def test_drop_via_run_absent_from_findings_present_in_filtered(self):
        # The dropped finding must be ABSENT from output findings[] and PRESENT
        # in filtered[] (NOT clamped-to-0-and-emitted).
        f = make_finding(id="drop-1", agent_confidence=40, severity="medium",
                         silenced_marker_nearby=True,
                         source_window=["x", "# noqa", "y"])
        envelope = {
            "command": "deep-review",
            "all_mode": False,
            "pass_number": 1,
            "changed_line_ranges": {},
            "carryforward": [],
            "findings": [f],
        }
        result = score.run(envelope)
        ids = [g["id"] for g in result["findings"]]
        self.assertNotIn("drop-1", ids)
        # It is recorded in filtered[] with a reason.
        filtered_titles = [x for x in result["filtered"]]
        self.assertTrue(len(filtered_titles) >= 1)


# --------------------------------------------------------------------------- #
# Per-command threshold filter (scoring.md:57-64) — one parameter, not 2 paths
# --------------------------------------------------------------------------- #
class TestThresholds(unittest.TestCase):
    def _envelope(self, command, agent_confidence):
        # v2.10 Wave 1 B-REWEIGHT (D-15): lone bugs offset BUGS_OFF — the raw input is
        # compensated so the SCORE equals `agent_confidence` at each boundary.
        f = make_finding(id="t-1", agent_confidence=agent_confidence - BUGS_OFF,
                         severity="critical", line=10,
                         source_window=["a", "b", "c", "d", "e"])
        return {
            "command": command,
            "all_mode": False,
            "pass_number": 1,
            "changed_line_ranges": {},
            "carryforward": [],
            "findings": [f],
        }

    def test_review_filters_below_80(self):
        # score 79 < 80 -> filtered as sub-threshold under /review.
        result = score.run(self._envelope("review", 79))
        self.assertEqual([g["id"] for g in result["findings"]], [])
        self.assertTrue(
            any(x.get("reason") == "sub-threshold" for x in result["filtered"])
        )

    def test_review_keeps_80(self):
        result = score.run(self._envelope("review", 80))
        self.assertEqual([g["id"] for g in result["findings"]], ["t-1"])

    def test_deep_review_keeps_70(self):
        # score 70 >= 70 -> survives under /deep-review.
        result = score.run(self._envelope("deep-review", 70))
        self.assertEqual([g["id"] for g in result["findings"]], ["t-1"])

    def test_deep_review_filters_below_70(self):
        result = score.run(self._envelope("deep-review", 69))
        self.assertEqual([g["id"] for g in result["findings"]], [])
        self.assertTrue(
            any(x.get("reason") == "sub-threshold" for x in result["filtered"])
        )

    def test_deep_review_keeps_79_review_filters_79(self):
        # 79 is Medium band: surfaced only by /deep-review, filtered by /review.
        self.assertEqual(
            [g["id"] for g in score.run(self._envelope("deep-review", 79))["findings"]],
            ["t-1"],
        )
        self.assertEqual(
            [g["id"] for g in score.run(self._envelope("review", 79))["findings"]],
            [],
        )


# --------------------------------------------------------------------------- #
# silenced_nearby — ±2 window (D-13), the 5 canonical markers (review.md:685)
# --------------------------------------------------------------------------- #
class TestSilencedNearby(unittest.TestCase):
    MARKERS = ["eslint-disable", "# noqa", "// nolint", "@SuppressWarnings",
               "#[allow("]

    def test_each_canonical_marker_detected(self):
        for marker in self.MARKERS:
            with self.subTest(marker=marker):
                window = ["plain", "code " + marker + " here", "more"]
                self.assertTrue(score.silenced_nearby(window))

    def test_no_marker_returns_false(self):
        self.assertFalse(score.silenced_nearby(["a", "b", "c", "d", "e"]))

    def test_marker_at_window_edge_minus2(self):
        # Inclusive [L-2 .. L+2]: a marker at the far edge still counts.
        window = ["eslint-disable", "b", "c", "d", "e"]
        self.assertTrue(score.silenced_nearby(window))

    def test_marker_at_window_edge_plus2(self):
        window = ["a", "b", "c", "d", "x // nolint"]
        self.assertTrue(score.silenced_nearby(window))

    def test_empty_window_false(self):
        self.assertFalse(score.silenced_nearby([]))


# --------------------------------------------------------------------------- #
# vibe-ignore reason-aware scan (NOISE-02/03, D-03) — the per-token scanner +
# reasoned-suppresses-within-±2 path, sibling of TestSilencedNearby.
# --------------------------------------------------------------------------- #
class TestVibeIgnore(unittest.TestCase):
    def _kinds_at(self, window):
        """(index, kind) tuples for every occurrence — order as scanned."""
        return [(o["index"], o["kind"]) for o in score._vibe_ignore_scan(window)]

    # --- reasoned suppresses within ±2 --------------------------------------- #
    def test_reasoned_marker_sets_silenced(self):
        window = ["a", "b", "// vibe-ignore: because X", "d", "e"]
        self.assertTrue(score.silenced_nearby(window))
        occ = score._vibe_ignore_scan(window)
        self.assertEqual(len(occ), 1)
        self.assertEqual(occ[0], {"index": 2, "kind": "reasoned"})

    def test_reasoned_marker_at_edges_suppresses(self):
        # Inclusive ±2: a reasoned marker at L-2 (index 0) and L+2 (index 4).
        self.assertTrue(score.silenced_nearby(
            ["// vibe-ignore: r", "b", "c", "d", "e"]))
        self.assertTrue(score.silenced_nearby(
            ["a", "b", "c", "d", "x // vibe-ignore: r"]))

    def test_reasoned_hash_comment_syntax_agnostic(self):
        # Comment-syntax-agnostic (A4): `#` and `//` both work.
        self.assertTrue(score.silenced_nearby(
            ["a", "# vibe-ignore: pyright false positive", "c"]))

    def test_reasoned_marker_drops_finding_to_filtered_through_run(self):
        # End-to-end: a reasoned marker in the finding's window rides the -50 path
        # and drops the finding to filtered[] with reason "silenced". conf 40 -50
        # silenced -8 medium = -18 pre-clamp < 0 => DROP (mirrors TestDropRule).
        f = make_finding(id="supp", agent_confidence=40, severity="medium",
                         line=99,
                         source_window=["a", "b",
                                        "// vibe-ignore: intentional", "d", "e"])
        envelope = {
            "command": "deep-review", "all_mode": False, "pass_number": 1,
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [], "findings": [f],
        }
        result = score.run(envelope)
        self.assertNotIn("supp", [g.get("id") for g in result["findings"]])
        self.assertTrue(
            any(x.get("reason") == "silenced" for x in result["filtered"]),
            "reasoned vibe-ignore must drop the finding with reason 'silenced'")

    # --- reasoned OUTSIDE ±2 does not suppress ------------------------------- #
    def test_reasoned_marker_outside_window_does_not_suppress(self):
        # The ±3 case: the marker line is simply ABSENT from the 5-line window the
        # orchestrator supplies, so there is no occurrence and no suppression.
        window = ["a", "b", "c", "d", "e"]
        self.assertFalse(score.silenced_nearby(window))
        self.assertEqual(score._vibe_ignore_scan(window), [])

    # --- bare does NOT set silenced ------------------------------------------ #
    def test_bare_marker_does_not_set_silenced(self):
        window = ["a", "b", "// vibe-ignore", "d", "e"]
        self.assertFalse(score.silenced_nearby(window))
        occ = score._vibe_ignore_scan(window)
        self.assertEqual(occ, [{"index": 2, "kind": "bare"}])

    def test_bare_marker_finding_survives_through_run(self):
        # A bare marker does NOT suppress: the finding still scores and survives
        # (the synthetic-finding behavior is TestSuppressionFinding, Task 2).
        f = make_finding(id="alive", agent_confidence=100, severity="critical",
                         line=10,
                         source_window=["a", "b", "// vibe-ignore", "d", "e"])
        envelope = {
            "command": "deep-review", "all_mode": False, "pass_number": 1,
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [], "findings": [f],
        }
        result = score.run(envelope)
        # NOTE: a synthetic "suppression" finding (no `id`) is ALSO present now
        # (Task 2), so read `id` defensively.
        self.assertIn("alive", [g.get("id") for g in result["findings"]])

    def test_colon_with_only_whitespace_is_bare(self):
        window = ["a", "// vibe-ignore:   ", "c"]
        self.assertFalse(score.silenced_nearby(window))
        self.assertEqual(self._kinds_at(window), [(1, "bare")])

    # --- same-line multi-token, BOTH orders ---------------------------------- #
    def test_same_line_bare_then_reasoned(self):
        window = ["a", "// vibe-ignore // vibe-ignore: reason", "c"]
        kinds = self._kinds_at(window)
        # Two occurrences at the SAME index: first bare, second reasoned.
        self.assertEqual(kinds, [(1, "bare"), (1, "reasoned")])
        self.assertTrue(score.silenced_nearby(window))  # any reasoned suppresses

    def test_same_line_reasoned_then_bare(self):
        window = ["a", "// vibe-ignore: reason // vibe-ignore", "c"]
        kinds = self._kinds_at(window)
        # The reasoned token's trailing segment ends at the next token's start, so
        # the first is reasoned and the trailing bare token is captured too.
        self.assertEqual(kinds, [(1, "reasoned"), (1, "bare")])
        self.assertTrue(score.silenced_nearby(window))

    # --- cross-line multi-marker structure ----------------------------------- #
    def test_two_bare_markers_two_occurrences_not_silenced(self):
        window = ["// vibe-ignore", "b", "// vibe-ignore", "d", "e"]
        self.assertEqual(self._kinds_at(window),
                         [(0, "bare"), (2, "bare")])
        self.assertFalse(score.silenced_nearby(window))

    def test_reasoned_plus_bare_on_separate_lines_suppresses(self):
        window = ["// vibe-ignore", "b", "// vibe-ignore: r", "d", "e"]
        self.assertEqual(self._kinds_at(window),
                         [(0, "bare"), (2, "reasoned")])
        self.assertTrue(score.silenced_nearby(window))  # any reasoned suppresses

    # --- bugs-001: reason text containing "vibe-ignore" is NOT a 2nd marker --- #
    def test_reason_text_containing_token_is_single_reasoned(self):
        # A genuinely REASONED marker whose REASON TEXT contains the word
        # "vibe-ignore" again must be ONE reasoned occurrence — the inner
        # "vibe-ignore" is prose inside the reason, NOT a fresh bare marker
        # (bugs-001). Previously it split into [(idx,"reasoned"), (idx,"bare")] and
        # emitted a false "suppression without reason" finding.
        window = ["a", "// vibe-ignore: see other vibe-ignore usage above", "c"]
        self.assertEqual(self._kinds_at(window), [(1, "reasoned")])
        self.assertTrue(score.silenced_nearby(window))  # reasoned still suppresses

    def test_reason_text_token_hash_comment_single_reasoned(self):
        # Same, comment-syntax-agnostic (`#` reason mentioning the token).
        window = ["# vibe-ignore: mirrors the vibe-ignore in helper.py"]
        self.assertEqual(self._kinds_at(window), [(0, "reasoned")])
        self.assertTrue(score.silenced_nearby(window))

    def test_genuine_second_bare_marker_after_reasoned_still_detected(self):
        # REGRESSION LOCK for the existing contract: a REAL second bare marker
        # (fresh `//` comment) after a reasoned one on the SAME line is STILL
        # detected — bugs-001 only drops in-REASON prose, never a genuine marker.
        window = ["// vibe-ignore: reason // vibe-ignore"]
        self.assertEqual(self._kinds_at(window), [(0, "reasoned"), (0, "bare")])
        self.assertTrue(score.silenced_nearby(window))

    # --- bugs-002: reason text QUOTING a sibling comment lead-in --------------- #
    def test_reason_text_quoting_slash_leadin_is_single_reasoned(self):
        # bugs-002: an already-REASONED marker whose reason text quotes another
        # comment lead-in right before repeating the token — the SECOND token's
        # immediate prefix is `//`, but it is followed by prose (` in foo.py`), so
        # it is in-reason text, NOT a fresh bare marker. Must be ONE reasoned
        # occurrence (no spurious "suppression without reason").
        window = ["// vibe-ignore: like the // vibe-ignore in foo.py"]
        self.assertEqual(self._kinds_at(window), [(0, "reasoned")])
        self.assertTrue(score.silenced_nearby(window))

    def test_reason_text_quoting_hash_leadin_is_single_reasoned(self):
        # Same, comment-syntax-agnostic (`#` lead-in quoted in the reason).
        window = ["# vibe-ignore: see the # vibe-ignore above"]
        self.assertEqual(self._kinds_at(window), [(0, "reasoned")])
        self.assertTrue(score.silenced_nearby(window))

    # --- byte-stable no-marker path ------------------------------------------ #
    def test_no_marker_window_byte_stable(self):
        window = ["a", "b", "c", "d", "e"]
        # silenced unchanged (False) and an empty occurrence list.
        self.assertFalse(score.silenced_nearby(window))
        self.assertEqual(score._vibe_ignore_scan(window), [])

    def test_existing_markers_unaffected(self):
        # The 5 fixed-string markers still drive silenced identically, and produce
        # no vibe-ignore occurrences.
        window = ["a", "code # noqa", "c"]
        self.assertTrue(score.silenced_nearby(window))
        self.assertEqual(score._vibe_ignore_scan(window), [])


# --------------------------------------------------------------------------- #
# Synthetic bare-marker "suppression" finding (NOISE-03, D-04, A2, Finding
# #1/#2/#3/NEW-1) — one VISIBLE low finding per BARE occurrence, full survivor
# shape, exempt from the sub-threshold drop, de-duped by (file, marker_line),
# never cross-confirms, never crashes on a null/odd line.
# --------------------------------------------------------------------------- #
class TestSuppressionFinding(unittest.TestCase):
    def _run(self, findings, command="deep-review", **over):
        base = {
            "command": command, "all_mode": False, "pass_number": 1,
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [], "findings": findings,
        }
        base.update(over)
        return score.run(base)

    def _supp(self, result):
        return [g for g in result["findings"]
                if g.get("category") == "suppression"]

    # --- one visible low finding, in findings[] not filtered[] --------------- #
    def test_bare_marker_emits_one_low_suppression_in_findings(self):
        f = make_finding(id="host", line=10, agent_confidence=100,
                         severity="critical",
                         source_window=["a", "b", "// vibe-ignore", "d", "e"])
        result = self._run([f])
        supp = self._supp(result)
        self.assertEqual(len(supp), 1)
        s = supp[0]
        self.assertEqual(s["band"], "low")
        self.assertEqual(s["title"], "suppression without reason")
        self.assertEqual(s["file"], "src/a.py")
        # marker at window index 2 (L) => 10 - 2 + 2 = 10.
        self.assertEqual(s["line"], 10)
        # NOT in filtered[] — it is a kept finding exempt from the drop.
        self.assertFalse(
            any(x.get("title") == "suppression without reason"
                for x in result["filtered"]))

    # --- STRUCTURAL-GATE CONTRACT (Finding #1) ------------------------------- #
    def test_every_finding_carries_gate_required_fields(self):
        # Mirror review.md's Phase 3/4 gate: NO survivor (the synthetic one
        # included) may lack band / orchestrator_score / stable_hash, or the whole
        # run would halt before rendering.
        f = make_finding(id="host", line=10, agent_confidence=100,
                         severity="critical",
                         source_window=["a", "b", "// vibe-ignore", "d", "e"])
        result = self._run([f])
        self.assertTrue(self._supp(result))  # non-vacuous: a synthetic IS present
        for g in result["findings"]:
            self.assertIsNotNone(g.get("band"), g)
            self.assertIsNotNone(g.get("orchestrator_score"), g)
            self.assertIn("stable_hash", g)
            self.assertIsNotNone(g.get("stable_hash"), g)

    # --- NEW-1 null/odd-line non-crash contract ------------------------------ #
    def test_null_and_odd_line_bare_marker_never_crashes(self):
        # A bare marker on a finding whose `line` is None / str / float / bool must
        # NOT crash run(); the synthetic finding is emitted with line=None (no
        # arithmetic) AND a good sibling survives. Mirrors TestNullLineDefensive.
        good = make_finding(id="keep", line=10, agent_confidence=100,
                            severity="critical",
                            source_window=["a", "b", "c", "d", "e"])
        for label, lv in (("None", None), ("str", "10"),
                          ("float", 10.0), ("bool", True)):
            with self.subTest(line=label):
                bad = make_finding(
                    id="filelevel", line=lv, agent_confidence=100,
                    severity="critical",
                    source_window=["a", "b", "// vibe-ignore", "d", "e"])
                result = self._run([bad, good])   # must not raise
                self.assertTrue(result["scored_by_script"])
                self.assertIn("keep", [g.get("id") for g in result["findings"]])
                supp = self._supp(result)
                self.assertEqual(len(supp), 1)
                # Present with line:null (the locked present-with-null-line branch),
                # NOT skipped, still fully gate-shaped.
                self.assertIsNone(supp[0]["line"])
                self.assertEqual(supp[0]["band"], "low")
                self.assertIsNotNone(supp[0]["orchestrator_score"])
                self.assertIn("stable_hash", supp[0])

    # --- multiple distinct bare markers -> multiple findings ----------------- #
    def test_two_bare_markers_distinct_lines_two_findings(self):
        # A window with bare markers at index 1 (L-1=9) and index 3 (L+1=11).
        f = make_finding(id="host", line=10, agent_confidence=100,
                         severity="critical",
                         source_window=["a", "// vibe-ignore", "c",
                                        "// vibe-ignore", "e"])
        result = self._run([f])
        supp = self._supp(result)
        self.assertEqual(len(supp), 2)
        self.assertEqual(sorted(s["line"] for s in supp), [9, 11])

    # --- reasoned + bare mix: suppress + one synthetic ----------------------- #
    def test_reasoned_plus_bare_different_lines(self):
        # conf 40 medium so the -50 reasoned suppression drops the host finding;
        # the bare marker still emits one synthetic finding.
        f = make_finding(id="host", line=99, agent_confidence=40, severity="medium",
                         source_window=["// vibe-ignore", "b",
                                        "// vibe-ignore: real reason", "d", "e"])
        result = self._run([f])
        # host is suppressed (reasoned within +/-2)...
        self.assertNotIn("host", [g.get("id") for g in result["findings"]])
        self.assertTrue(any(x.get("reason") == "silenced"
                            for x in result["filtered"]))
        # ...and exactly ONE synthetic finding for the bare marker.
        self.assertEqual(len(self._supp(result)), 1)

    def test_reasoned_plus_bare_same_line(self):
        f = make_finding(id="host", line=99, agent_confidence=40, severity="medium",
                         source_window=["a",
                                        "// vibe-ignore // vibe-ignore: reason",
                                        "c", "d", "e"])
        result = self._run([f])
        self.assertNotIn("host", [g.get("id") for g in result["findings"]])
        self.assertEqual(len(self._supp(result)), 1)

    def test_two_bare_tokens_same_line_dedup_to_one(self):
        # Two bare tokens on ONE window line => ONE synthetic finding (de-dup by
        # marker_line).
        f = make_finding(id="host", line=10, agent_confidence=100,
                         severity="critical",
                         source_window=["a", "b",
                                        "// vibe-ignore // vibe-ignore", "d", "e"])
        result = self._run([f])
        self.assertEqual(len(self._supp(result)), 1)

    # --- de-dup: one marker near three findings -> one synthetic ------------- #
    def test_same_marker_near_three_findings_dedups_to_one(self):
        # Three findings whose windows all contain the SAME physical bare marker at
        # file src/a.py line 10 (each finding at line 10, marker at window index 2).
        fs = [make_finding(id="f%d" % i, line=10, agent_confidence=100,
                           severity="critical", category="bug",
                           source_window=["a", "b", "// vibe-ignore", "d", "e"])
              for i in range(3)]
        result = self._run(fs)
        self.assertEqual(len(self._supp(result)), 1)

    # --- no cross-confirm / never joins a site row ---------------------------- #
    def test_suppression_category_never_joins_a_site_row(self):
        # v2.10 Wave 1 H-LANE (D-03): the domain map is retired; the synthetic
        # suppression finding is emitted AFTER grouping, so it never joins a
        # site row (no members) and stands alone next to its host.
        self.assertFalse(hasattr(score, "_category_domain"))
        f = make_finding(id="host", line=10, agent_confidence=100,
                         severity="critical",
                         source_window=["a", "b", "// vibe-ignore", "d", "e"])
        result = self._run([f])
        s = self._supp(result)[0]
        self.assertNotIn("members", s)
        self.assertEqual(s["attribution"], ["vibe-check"])

    def test_synthetic_attribution_never_cross_confirms(self):
        f = make_finding(id="host", line=10, agent_confidence=100,
                         severity="critical",
                         source_window=["a", "b", "// vibe-ignore", "d", "e"])
        result = self._run([f])
        s = self._supp(result)[0]
        self.assertLessEqual(len(s["attribution"]), 1)

    # --- fixed title + deterministic hash ------------------------------------ #
    def test_title_fixed_and_hash_deterministic(self):
        f = make_finding(id="host", line=10, agent_confidence=100,
                         severity="critical",
                         source_window=["a", "b", "// vibe-ignore", "d", "e"])
        r1 = self._supp(self._run([dict(f)]))[0]
        r2 = self._supp(self._run([dict(f)]))[0]
        self.assertEqual(r1["title"], "suppression without reason")
        self.assertEqual(r1["stable_hash"], r2["stable_hash"])

    # --- byte-stable no-bare-marker path ------------------------------------- #
    def test_no_bare_marker_zero_suppression_entries(self):
        f = make_finding(id="host", line=10, agent_confidence=100,
                         severity="critical",
                         source_window=["a", "b", "c", "d", "e"])
        result = self._run([f])
        self.assertEqual(self._supp(result), [])
        # The real finding is unaffected.
        self.assertIn("host", [g.get("id") for g in result["findings"]])

    # --- impact-01: synthetic status EXCLUDES it from carry-forward ---------- #
    # review.md Phase 0.5 (line 414) re-ingests findings whose status is in this
    # allowlist; a synthetic "audit"-status finding must NOT be in it, so it is
    # regenerated fresh each pass instead of carried forward and double-counted.
    CARRYFORWARD_STATUSES = ["new", "persisted", "needs-recheck"]

    def test_synthetic_status_is_audit_and_excluded_from_carryforward(self):
        f = make_finding(id="host", line=10, agent_confidence=100,
                         severity="critical",
                         source_window=["a", "b", "// vibe-ignore", "d", "e"])
        result = self._run([f])
        supp = self._supp(result)
        self.assertEqual(len(supp), 1)
        # Distinct "audit" status, NOT "new".
        self.assertEqual(supp[0]["status"], "audit")
        # ...and "audit" is not in review.md's carry-forward inclusion set, so the
        # orchestrator's Phase-0.5 filter would exclude it.
        self.assertNotIn(supp[0]["status"], self.CARRYFORWARD_STATUSES)
        # It still passes the STRUCTURAL gate (band/orchestrator_score/stable_hash)
        # and renders by category — status change is inert for those.
        self.assertEqual(supp[0]["band"], "low")
        self.assertEqual(supp[0]["category"], "suppression")
        self.assertIsNotNone(supp[0]["orchestrator_score"])
        self.assertIn("stable_hash", supp[0])

    def test_synthetic_regenerated_not_carried_across_passes(self):
        # Two-pass carry-forward simulation. PASS 1 emits the synthetic finding.
        # The orchestrator filters state.passes[-1].findings to the carry-forward
        # allowlist before building pass 2's `carryforward` — the synthetic
        # ("audit") is excluded, so it is NOT fed back. PASS 2 (same live window)
        # REGENERATES it fresh from the scan. Net: exactly ONE synthetic in pass 2,
        # never a doubled/mis-statused carried copy.
        f = make_finding(id="host", line=10, agent_confidence=100,
                         severity="critical",
                         source_window=["a", "b", "// vibe-ignore", "d", "e"])
        pass1 = self._run([f])
        supp1 = self._supp(pass1)
        self.assertEqual(len(supp1), 1)

        # Orchestrator carry-forward filter (review.md:414): keep only allowlisted
        # statuses. The synthetic "audit" finding is dropped here.
        carryforward = [dict(g) for g in pass1["findings"]
                        if g.get("status") in self.CARRYFORWARD_STATUSES]
        self.assertTrue(all(g.get("category") != "suppression"
                            for g in carryforward),
                        "synthetic suppression must not survive the CF filter")

        # PASS 2: the same live finding re-flagged (host carried forward with a
        # canonical so it persists), same bare-marker window => synthetic
        # regenerated fresh, exactly once — not carried, not doubled.
        for g in carryforward:
            g["canonical_line_content"] = "  x = 1"  # matches host current_code
        pass2 = self._run([f], carryforward=carryforward)
        supp2 = self._supp(pass2)
        self.assertEqual(len(supp2), 1)
        self.assertEqual(supp2[0]["status"], "audit")
        # Regenerated (fresh scan) => identical stable_hash to pass 1's, not two.
        self.assertEqual(supp2[0]["stable_hash"], supp1[0]["stable_hash"])

    # --- bugs-001: reason mentioning the token emits NO false synthetic ------- #
    def test_reason_text_containing_token_emits_no_synthetic(self):
        # End-to-end: a reasoned `// vibe-ignore: ... vibe-ignore ...` marker
        # SUPPRESSES the host finding (rides the -50 path) and emits NO false
        # "suppression without reason" synthetic finding (bugs-001). conf 40 medium
        # so the -50 reasoned suppression drops the host.
        f = make_finding(
            id="host", line=99, agent_confidence=40, severity="medium",
            source_window=["a", "b",
                           "// vibe-ignore: see other vibe-ignore usage above",
                           "d", "e"])
        result = self._run([f])
        # host is suppressed by the reasoned marker...
        self.assertNotIn("host", [g.get("id") for g in result["findings"]])
        self.assertTrue(any(x.get("reason") == "silenced"
                            for x in result["filtered"]))
        # ...and there is NO synthetic suppression finding (no false bare).
        self.assertEqual(self._supp(result), [])

    # --- bugs-002: reason QUOTING a sibling lead-in emits NO false synthetic --- #
    def test_reason_text_quoting_leadin_emits_no_synthetic(self):
        # End-to-end: a reasoned marker whose reason quotes another comment lead-in
        # right before repeating the token (`// vibe-ignore: like the // vibe-ignore
        # in foo.py`) SUPPRESSES the host and emits NO false synthetic (bugs-002).
        f = make_finding(
            id="host", line=99, agent_confidence=40, severity="medium",
            source_window=["a", "b",
                           "// vibe-ignore: like the // vibe-ignore in foo.py",
                           "d", "e"])
        result = self._run([f])
        self.assertNotIn("host", [g.get("id") for g in result["findings"]])
        self.assertTrue(any(x.get("reason") == "silenced"
                            for x in result["filtered"]))
        self.assertEqual(self._supp(result), [])

    # --- lang-py-001: non-str / UNHASHABLE `file` never crashes the run ------- #
    def test_unhashable_file_bare_marker_never_crashes(self):
        # A malformed-but-parseable finding whose `file` is a non-str, potentially
        # UNHASHABLE shape (list/dict) plus a BARE `// vibe-ignore` in its window
        # must NOT crash run() via `TypeError: unhashable type` at the
        # `(file, marker_line)` set key (lang-py-001). The raw `file` is coerced to
        # a safe hashable ("" for non-str) BEFORE the key, mirroring _as_line's
        # non-crash posture for `line` (NEW-1). A good sibling still survives and the
        # synthetic finding is emitted (not a crash). Mirrors the null/odd-line test.
        good = make_finding(id="keep", line=10, agent_confidence=100,
                            severity="critical",
                            source_window=["a", "b", "c", "d", "e"])
        for label, fv in (("list", ["not", "a", "string"]),
                          ("dict", {"path": "x"}),
                          ("int", 42),
                          ("None", None)):
            with self.subTest(file=label):
                bad = make_finding(
                    id="badfile", file=fv, line=10, agent_confidence=100,
                    severity="critical", category="idiom",
                    source_window=["a", "b", "// vibe-ignore", "d", "e"])
                result = self._run([bad, good])   # must NOT raise
                self.assertTrue(result["scored_by_script"])
                # The good sibling survives.
                self.assertIn("keep",
                              [g.get("id") for g in result["findings"]])
                # Exactly one synthetic finding is emitted (handled, not crashed),
                # with `file` coerced to a str ("") — never the raw non-str value.
                supp = self._supp(result)
                self.assertEqual(len(supp), 1)
                self.assertEqual(supp[0]["file"], "")
                self.assertEqual(supp[0]["band"], "low")
                self.assertIsNotNone(supp[0]["orchestrator_score"])
                self.assertIn("stable_hash", supp[0])


# --------------------------------------------------------------------------- #
# carry_forward_status (review.md:672-678, D-11 strip both sides)
# --------------------------------------------------------------------------- #
class TestCarryForwardStatus(unittest.TestCase):
    def test_null_canonical_is_fixed_since_last(self):
        f = make_finding(current_code="  return q")
        self.assertEqual(score.carry_forward_status(f, None), "fixed-since-last")

    def test_matching_first_line_is_persisted(self):
        # First line of current_code stripped == canonical stripped -> persisted.
        f = make_finding(current_code="  return q\n  more")
        self.assertEqual(score.carry_forward_status(f, "return q"), "persisted")

    def test_whitespace_drift_both_sides_stripped_still_persisted(self):
        # D-11: strip BOTH sides — leading/trailing whitespace drift is NOT a
        # false "fixed".
        f = make_finding(current_code="    return q   ")
        self.assertEqual(score.carry_forward_status(f, "  return q  "), "persisted")

    def test_content_changed_is_needs_recheck(self):
        f = make_finding(current_code="  return q")
        self.assertEqual(
            score.carry_forward_status(f, "return DIFFERENT"), "needs-recheck"
        )

    def test_non_str_canonical_does_not_raise(self):
        # C1 (deep-review): a present-but-non-str canonical_line_content (a JSON
        # number/array/object from a malformed-but-parseable carryforward entry)
        # must NOT raise AttributeError on .strip() — the None guard above it
        # only covers null, not non-str-non-None. It coerces to "" and, since a
        # real current_code first line != "", classifies as needs-recheck.
        f = make_finding(current_code="  return q")
        for bad in (0, 1, [], {}, ["x"], {"k": "v"}, 3.14):
            with self.subTest(bad=bad):
                self.assertEqual(
                    score.carry_forward_status(f, bad), "needs-recheck"
                )

    def test_non_str_canonical_flows_through_run_without_raising(self):
        # End-to-end: a carryforward whose canonical_line_content is non-str
        # must not crash run() (which would propagate non-zero and trip the
        # orchestrator's fail-closed render halt on the WHOLE review pass).
        cf = make_finding(id="cf-badcanon", file="src/a.py", line=10,
                          title="odd carryforward", agent_confidence=85,
                          severity="critical", current_code="  return q",
                          canonical_line_content=[],
                          source_window=["a", "b", "c", "d", "e"])
        envelope = {
            "command": "deep-review",
            "all_mode": False,
            "pass_number": 2,
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [cf],
            "findings": [],
        }
        result = score.run(envelope)  # must not raise
        self.assertTrue(result["scored_by_script"])
        survivors = {g["id"]: g for g in result["findings"]}
        self.assertIn("cf-badcanon", survivors)
        # Non-str canonical => needs-recheck (changed), NOT a false persisted.
        self.assertEqual(survivors["cf-badcanon"]["status"], "needs-recheck")


# --------------------------------------------------------------------------- #
# carry_forward_status — ROBUST-03 SYMMETRIC-OR-DEGRADE low-entropy carry key.
# The compare widens BOTH sides or NEITHER (never window-vs-single-line). An
# UNCHANGED finding stays "persisted" whether its stored snippet is one line or
# many — a low-entropy single-line snippet never falsely flips to needs-recheck.
# The frozen stable_hash golden does NOT move (D-07): _carry_key / canonical_window
# are SEPARATE from the canonical_for_hash path.
# --------------------------------------------------------------------------- #
class TestCarryForwardLowEntropyWindow(unittest.TestCase):
    # --- Test 1 (no churn, distinctive — same as the existing persisted test). #
    def test_distinctive_first_line_no_churn_persisted(self):
        # A distinctive (high-entropy) first line degrades to the first-line
        # compare exactly as today — byte-identical persisted classification.
        f = make_finding(current_code="  return q\n  more")
        self.assertEqual(
            score.carry_forward_status(f, "return q",
                                       canonical_window="return q\n  more"),
            "persisted",
        )

    # --- Test 3 (BLOCKER-1 single-line low-entropy NO-CHURN — round-2 fix). --- #
    def test_single_line_low_entropy_unchanged_stays_persisted(self):
        # Prior current_code "}" (SINGLE line, low-entropy), canonical "}",
        # canonical_window "}\n  nextLine()" (HEAD happens to have a next line).
        # The prior side has no usable 2nd line, so we do NOT widen — DEGRADE to
        # the first-line compare: "}" == "}" -> persisted (NOT needs-recheck).
        # This is the exact false-flip the round-1 fix caused; it must be gone.
        f = make_finding(current_code="}")
        self.assertEqual(
            score.carry_forward_status(f, "}",
                                       canonical_window="}\n  nextLine()"),
            "persisted",
        )

    # --- Test 4 (multi-line low-entropy disambiguation — collision gone). ---- #
    def test_multi_line_low_entropy_different_window_needs_recheck(self):
        # Both sides have >=2 non-blank lines and the first line is low-entropy,
        # so we WIDEN: the surrounding windows differ -> needs-recheck.
        f = make_finding(current_code="}\n  doThingA()")
        self.assertEqual(
            score.carry_forward_status(f, "}",
                                       canonical_window="}\n  doThingB()"),
            "needs-recheck",
        )

    # --- Test 5 (multi-line low-entropy UNCHANGED stays persisted). --------- #
    def test_multi_line_low_entropy_same_window_persisted(self):
        # WIDEN path with IDENTICAL windows on both sides -> persisted (no false
        # flip when the surrounding context is genuinely unchanged).
        f = make_finding(current_code="}\n  doThingA()")
        self.assertEqual(
            score.carry_forward_status(f, "}",
                                       canonical_window="}\n  doThingA()"),
            "persisted",
        )

    # --- Test 6 (degrade — no canonical_window at all). -------------------- #
    def test_low_entropy_no_window_degrades_to_first_line(self):
        # A low-entropy multi-line prior but canonical_window=None -> DEGRADE to
        # the first-line compare; an unchanged first line stays persisted and
        # does not raise.
        f = make_finding(current_code="}\n  doThingA()")
        self.assertEqual(
            score.carry_forward_status(f, "}", canonical_window=None),
            "persisted",
        )
        # default-arg (no canonical_window passed at all) is equivalent.
        self.assertEqual(score.carry_forward_status(f, "}"), "persisted")

    def test_low_entropy_single_line_window_degrades(self):
        # canonical_window present but only ONE non-blank line -> NOT widen-
        # eligible (RHS lacks a real window) -> DEGRADE; unchanged stays persisted.
        f = make_finding(current_code="}\n  doThingA()")
        self.assertEqual(
            score.carry_forward_status(f, "}", canonical_window="}"),
            "persisted",
        )

    def test_null_canonical_still_fixed_since_last_with_window(self):
        # A null canonical_line_content is fixed-since-last regardless of any
        # window the orchestrator may have resolved.
        f = make_finding(current_code="}\n  doThingA()")
        self.assertEqual(
            score.carry_forward_status(f, None,
                                       canonical_window="}\n  whatever()"),
            "fixed-since-last",
        )

    def test_widen_keys_on_three_nonblank_lines_ignoring_blanks(self):
        # _carry_key takes the first <=3 NON-BLANK lines; intervening blank lines
        # are skipped so cosmetic blank-line drift does not flip the key.
        f = make_finding(current_code="}\n\n  a()\n  b()\n  c()\n  d()")
        # canonical_window with the SAME 3 non-blank lines (different blank layout)
        # -> persisted (the window keys on the first 3 non-blank lines only).
        self.assertEqual(
            score.carry_forward_status(
                f, "}", canonical_window="}\n  a()\n\n  b()\n  c()"),
            "persisted",
        )

    def test_widen_genuine_third_line_change_needs_recheck(self):
        # Same first two lines, a DIFFERENT third non-blank line -> the <=3 window
        # differs -> needs-recheck (the window is wide enough to catch it).
        f = make_finding(current_code="}\n  a()\n  bOLD()")
        self.assertEqual(
            score.carry_forward_status(
                f, "}", canonical_window="}\n  a()\n  bNEW()"),
            "needs-recheck",
        )

    def test_non_str_current_code_does_not_raise(self):
        # Pattern 1: a non-str current_code must not crash the compare.
        f = make_finding()
        f["current_code"] = 12345
        # _first_line coerces to "" -> first line "" != "}" -> needs-recheck,
        # but crucially it does NOT raise.
        self.assertEqual(
            score.carry_forward_status(f, "}", canonical_window="}\n  x()"),
            "needs-recheck",
        )


# --------------------------------------------------------------------------- #
# _carry_key — the windowed key for ONE side (ROBUST-03), in isolation.
# --------------------------------------------------------------------------- #
class TestCarryKey(unittest.TestCase):
    def test_non_str_coerces_to_empty(self):
        self.assertEqual(score._carry_key(None), "")
        self.assertEqual(score._carry_key(12345), "")
        self.assertEqual(score._carry_key({"k": "v"}), "")

    def test_first_three_nonblank_lines_joined(self):
        self.assertEqual(
            score._carry_key("a\nb\nc\nd"), "a\nb\nc"
        )

    def test_blank_lines_skipped(self):
        self.assertEqual(
            score._carry_key("a\n\n  \nb\n\nc\nd"), "a\nb\nc"
        )

    def test_lines_stripped(self):
        self.assertEqual(
            score._carry_key("  a  \n\t b\t"), "a\nb"
        )

    def test_fewer_than_three_lines(self):
        self.assertEqual(score._carry_key("}"), "}")
        self.assertEqual(score._carry_key("}\n  next()"), "}\nnext()")


# --------------------------------------------------------------------------- #
# run() end-to-end — the widen path is reachable via the carryforward envelope.
# --------------------------------------------------------------------------- #
class TestCarryForwardWindowEndToEnd(unittest.TestCase):
    def _base(self, cf):
        return {
            "command": "review",
            "all_mode": False,
            "pass_number": 2,
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [cf],
            "findings": [],
        }

    def test_single_line_low_entropy_carryforward_persists(self):
        # A legal single-line low-entropy carryforward snippet against an
        # unchanged HEAD (canonical_window has a next line) stays persisted (+15),
        # NOT flipped to needs-recheck (the BLOCKER-1 end-to-end pin).
        cf = make_finding(id="cf-brace", file="src/a.py", line=10,
                          title="dangling brace", agent_confidence=70,
                          severity="critical", current_code="}",
                          canonical_line_content="}",
                          canonical_window="}\n  nextLine()",
                          source_window=["a", "b", "c", "d", "e"])
        result = score.run(self._base(cf))
        survivors = {g["id"]: g for g in result["findings"]}
        self.assertIn("cf-brace", survivors)
        self.assertEqual(survivors["cf-brace"]["status"], "persisted")

    def test_multi_line_low_entropy_changed_window_needs_recheck(self):
        # A multi-line low-entropy carryforward whose surrounding window CHANGED
        # is needs-recheck (no +15 persistence) — it still scores/renders.
        cf = make_finding(id="cf-multi", file="src/a.py", line=10,
                          title="brace block", agent_confidence=85,
                          severity="critical",
                          current_code="}\n  doThingA()",
                          canonical_line_content="}",
                          canonical_window="}\n  doThingB()",
                          source_window=["a", "b", "c", "d", "e"])
        result = score.run(self._base(cf))
        survivors = {g["id"]: g for g in result["findings"]}
        self.assertIn("cf-multi", survivors)
        self.assertEqual(survivors["cf-multi"]["status"], "needs-recheck")

    def test_stable_hash_unchanged_for_low_entropy_carryforward(self):
        # The survivor's stable_hash derives from the UNCHANGED canonical_for_hash
        # path (canonical_line_content "}"), NOT from canonical_window. Pin it to
        # the by-hand stable_hash over the same single-line canonical.
        cf = make_finding(id="cf-hash", file="src/a.py", line=10,
                          title="t", agent_confidence=70, severity="critical",
                          current_code="}", canonical_line_content="}",
                          canonical_window="}\n  nextLine()",
                          source_window=["a", "b", "c", "d", "e"])
        result = score.run(self._base(cf))
        survivors = {g["id"]: g for g in result["findings"]}
        self.assertIn("cf-hash", survivors)
        self.assertEqual(
            survivors["cf-hash"]["stable_hash"],
            score.stable_hash("src/a.py", "}", "t"),
        )


# --------------------------------------------------------------------------- #
# GOLDEN sha256 stable_hash (MANDATORY — T-16-01)
# --------------------------------------------------------------------------- #
class TestStableHashGolden(unittest.TestCase):
    def test_golden_digest_frozen(self):
        # Frozen literal — any separator/encoding/field-order drift fails here.
        # Recipe: sha256((file + "\x00" + canonical_line_content + "\x00" + title))
        # Separator is NUL (M1): the old "\n" separator was forgeable (collision),
        # so the digest was re-pinned when the separator changed.
        self.assertEqual(
            score.stable_hash("a.py", "  x=1", "title"),
            GOLDEN_DIGEST,
        )

    def test_hash_is_deterministic(self):
        h1 = score.stable_hash("f.py", "code", "t")
        h2 = score.stable_hash("f.py", "code", "t")
        self.assertEqual(h1, h2)

    def test_field_order_matters(self):
        # Swapping file and title must change the digest (proves order is fixed).
        self.assertNotEqual(
            score.stable_hash("a.py", "  x=1", "title"),
            score.stable_hash("title", "  x=1", "a.py"),
        )


# --------------------------------------------------------------------------- #
# AST import-set assertion (finding #5 / T-16-03) — enforce the import ban
# --------------------------------------------------------------------------- #
class TestImportSet(unittest.TestCase):
    ALLOWED = {"json", "hashlib", "re", "sys"}
    FORBIDDEN_NAMES = {"subprocess", "os", "pathlib", "shutil", "glob",
                       "difflib", "eval", "exec", "compile", "__import__",
                       "open"}

    def _tree(self):
        with open(SCORE_PY, "r", encoding="utf-8") as fh:
            return ast.parse(fh.read())

    def test_import_set_subset_of_allowed(self):
        tree = self._tree()
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imported.add(node.module.split(".")[0])
        self.assertTrue(
            imported.issubset(self.ALLOWED),
            "score.py imports outside {json,hashlib,re,sys}: "
            + str(imported - self.ALLOWED),
        )

    def test_no_forbidden_module_imported(self):
        tree = self._tree()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    self.assertNotIn(top, self.FORBIDDEN_NAMES)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    top = node.module.split(".")[0]
                    self.assertNotIn(top, self.FORBIDDEN_NAMES)

    def test_no_forbidden_calls_or_attributes(self):
        # Walk Call/Name/Attribute nodes for os.*, subprocess, open(, eval(,
        # exec(, compile(, __import__. (AST ignores string/comment tokens.)
        tree = self._tree()
        banned_call_names = {"eval", "exec", "compile", "__import__", "open"}
        banned_attr_roots = {"os", "subprocess", "pathlib", "shutil", "glob"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = node.func
                if isinstance(fn, ast.Name):
                    self.assertNotIn(fn.id, banned_call_names,
                                     "forbidden call: " + fn.id)
            if isinstance(node, ast.Attribute):
                # Catch os.path / os.listdir / subprocess.run etc.
                val = node.value
                if isinstance(val, ast.Name):
                    self.assertNotIn(val.id, banned_attr_roots,
                                     "forbidden attribute access on: " + val.id)


# --------------------------------------------------------------------------- #
# MALFORMED-STDIN fail-closed (finding #1 / T-16-02)
# --------------------------------------------------------------------------- #
class TestFailClosed(unittest.TestCase):
    def test_invalid_json_stdin_exits_nonzero(self):
        # Pipe garbage to `python3 score.py`; the process MUST exit non-zero so
        # the orchestrator's fail-closed gate (16-02) can fail the review closed.
        proc = subprocess.run(
            [sys.executable, SCORE_PY],
            input=b"not json",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,  # Gap A: bound the child so a hang fails the test, not stalls CI
        )
        self.assertNotEqual(proc.returncode, 0)

    def test_empty_stdin_exits_nonzero(self):
        proc = subprocess.run(
            [sys.executable, SCORE_PY],
            input=b"",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,  # Gap A: bound the child so a hang fails the test, not stalls CI
        )
        self.assertNotEqual(proc.returncode, 0)


# --------------------------------------------------------------------------- #
# run(envelope) end-to-end
# --------------------------------------------------------------------------- #
class TestRunEndToEnd(unittest.TestCase):
    def _envelope(self, **over):
        base = {
            "command": "review",
            "all_mode": False,
            "pass_number": 1,
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [],
            "findings": [
                make_finding(id="keep-1", agent_confidence=85, severity="critical",
                             line=10, source_window=["a", "b", "c", "d", "e"]),
            ],
        }
        base.update(over)
        return base

    def test_sentinel_stamped(self):
        result = score.run(self._envelope())
        self.assertTrue(result["scored_by_script"])

    def test_survivor_carries_scored_fields(self):
        result = score.run(self._envelope())
        self.assertEqual(len(result["findings"]), 1)
        g = result["findings"][0]
        # in_diff recomputed (line 10 in [8,14]) -> 85 + 20 = 105 -> clamp 100.
        # v2.10 Wave 1 B-SEV (D-02): lone lane, no second opinion -> capped at critical floor - 1 (94)
        self.assertEqual(g["orchestrator_score"], 94)
        self.assertEqual(g["band"], "warning")
        self.assertIn("stable_hash", g)
        self.assertIn("attribution", g)

    def test_input_fields_preserved_verbatim(self):
        result = score.run(self._envelope())
        g = result["findings"][0]
        for field in ("id", "file", "line", "title", "category", "severity",
                      "problem", "current_code", "why_it_matters"):
            self.assertIn(field, g)

    def test_in_diff_recomputed_overrides_agent_claim(self):
        # Agent self-reports in_diff True, but line 99 is NOT in [8,14]; the
        # script overrides and the +20 does not apply (hard rule #4).
        f = make_finding(id="ood", agent_confidence=85, severity="critical",
                         line=99, in_diff=True,
                         source_window=["a", "b", "c", "d", "e"])
        result = score.run(self._envelope(findings=[f]))
        # 85, no +20 -> 85 still passes /review (>=80). Score must be 85 not 105.
        # v2.10 Wave 1 B-REWEIGHT (D-15): lone bugs offset BUGS_OFF (a wrong +20 would read 94).
        self.assertEqual(result["findings"][0]["orchestrator_score"], 85 + BUGS_OFF)

    def test_fixed_since_last_excluded_from_findings(self):
        # A carryforward finding whose file:line is gone -> fixed-since-last,
        # excluded from reported findings, surfaced in fixed_since_last[].
        cf = make_finding(id="cf-gone", file="src/a.py", line=10,
                          title="old bug", current_code="  gone",
                          canonical_line_content=None)
        result = score.run(self._envelope(carryforward=[cf], findings=[]))
        self.assertNotIn("cf-gone", [g["id"] for g in result["findings"]])
        self.assertTrue(len(result["fixed_since_last"]) >= 1)

    def test_persisted_carryforward_gets_plus_15(self):
        # A carryforward finding whose canonical content still matches ->
        # persisted, +15, included.
        cf = make_finding(id="cf-keep", file="src/a.py", line=10,
                          title="still here", agent_confidence=60,
                          severity="critical", current_code="  return q",
                          canonical_line_content="return q",
                          source_window=["a", "b", "c", "d", "e"])
        # line 10 in [8,14] -> in_diff +20; +15 persisted; conf 60 = 95 -> critical.
        result = score.run(self._envelope(carryforward=[cf], findings=[]))
        survivors = {g["id"]: g for g in result["findings"]}
        self.assertIn("cf-keep", survivors)
        self.assertEqual(survivors["cf-keep"]["status"], "persisted")
        self.assertEqual(survivors["cf-keep"]["orchestrator_score"], 95)


# --------------------------------------------------------------------------- #
# run() thresholds threading — end-to-end (CONFIG-04, D-02, Finding #4)
# --------------------------------------------------------------------------- #
class TestRunThresholds(unittest.TestCase):
    """Proves the `thresholds` envelope key reaches band_for THROUGH run() (not
    just at the band_for unit level), that a zero-config envelope (no thresholds
    key) is byte-stable, and that the band layer (tunable) and the per-command
    finalize cutoff (THRESHOLDS, score.py:44 — NOT tuned this phase) are two
    distinct layers (Finding #4 / the dead-band proof)."""

    def _envelope(self, **over):
        # A single in-diff finding scoring exactly 80 (conf 60 + in_diff +20),
        # so it sits on the default warning floor and is sensitive to a moved
        # critical floor. review threshold (80) keeps it; deep-review (70) too.
        base = {
            "command": "review",
            "all_mode": False,
            "pass_number": 1,
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [],
            "findings": [
                # v2.10 Wave 1 B-REWEIGHT (D-15): lone bugs offset BUGS_OFF, compensated
                # so the score stays exactly 80.
                make_finding(id="thr-1", agent_confidence=60 - BUGS_OFF, severity="critical",
                             line=10, source_window=["a", "b", "c", "d", "e"]),
            ],
        }
        base.update(over)
        return base

    def test_zero_config_envelope_is_byte_stable(self):
        # No thresholds key at all -> today's literals. Score 80 -> band warning.
        # This is the default-inert end-to-end proof (D-02 / CONFIG-01).
        result = score.run(self._envelope())
        self.assertEqual(len(result["findings"]), 1)
        g = result["findings"][0]
        self.assertEqual(g["orchestrator_score"], 80)
        self.assertEqual(g["band"], "warning")

    def test_explicit_none_thresholds_matches_absent_key(self):
        # An explicit thresholds:None must be byte-identical to omitting the key
        # (same band AND same stable_hash) — the zero-config path both ways.
        absent = score.run(self._envelope())["findings"][0]
        explicit = score.run(self._envelope(thresholds=None))["findings"][0]
        self.assertEqual(absent["band"], explicit["band"])
        self.assertEqual(absent["stable_hash"], explicit["stable_hash"])

    def test_thresholds_override_moves_band_through_run(self):
        # Lower the critical floor to 80 -> the score-80 finding now bands
        # critical, proving the envelope key threads through run() to band_for.
        result = score.run(self._envelope(
            thresholds={"critical": 80, "warning": 75, "medium": 70}))
        g = result["findings"][0]
        # v2.10 Wave 1 B-SEV (D-02): lone lane, no second opinion -> capped at the
        # TUNED critical floor - 1 (79, not the default 94) — which itself proves
        # the envelope key threads through run() (the default path scores 80).
        self.assertEqual(g["orchestrator_score"], 79)
        self.assertEqual(g["band"], "warning")         # 79 >= the tuned warning 75

    def test_two_layer_below_80_band_survives_only_under_deep_review(self):
        # Finding #4 (dead-band / two distinct layers): a low-floor thresholds
        # bands a score-75 finding as critical, but the SEPARATE per-command
        # finalize cutoff (THRESHOLDS, untouched) still filters it:
        #   deep-review (>=70): the score-75 critical finding SURVIVES.
        #   review      (>=80): the SAME finding is filtered as sub-threshold.
        # This proves the band floor is tunable below 80 while the per-command
        # cutoff is the fixed filter this phase does NOT touch (D-02).
        low_floor = {"critical": 72, "warning": 71, "medium": 70}
        # conf 55 + in_diff +20 = 75.
        finding = make_finding(id="two-layer", agent_confidence=55,
                               severity="critical", line=10,
                               source_window=["a", "b", "c", "d", "e"])

        deep = score.run(self._envelope(command="deep-review",
                                        thresholds=low_floor, findings=[finding]))
        deep_ids = {g["id"]: g for g in deep["findings"]}
        self.assertIn("two-layer", deep_ids)
        # v2.10 Wave 1 B-SEV (D-02): lone lane, no second opinion -> capped at the
        # tuned critical floor - 1 (71): the band is warning, never critical.
        self.assertEqual(deep_ids["two-layer"]["orchestrator_score"], 71)
        self.assertEqual(deep_ids["two-layer"]["band"], "warning")

        rev = score.run(self._envelope(command="review",
                                       thresholds=low_floor, findings=[finding]))
        self.assertNotIn("two-layer", [g["id"] for g in rev["findings"]])
        # And it is visibly routed to filtered[] as sub-threshold (never silent).
        # The /review cutoff judges the UNCAPPED 75 (the ceiling never drops).
        self.assertTrue(
            any(x.get("reason") == "sub-threshold" for x in rev["filtered"]),
            "score-75 finding should be filtered sub-threshold under /review",
        )


# --------------------------------------------------------------------------- #
# run() min_confidence pre-scoring filter — end-to-end (CONF-02, D-03, D-04)
# --------------------------------------------------------------------------- #
class TestRunMinConfidence(unittest.TestCase):
    """Proves the `min_confidence` envelope key drops sub-N findings THROUGH run()
    BEFORE cross_confirm_group (so they neither cross-confirm nor influence any
    survivor's score), routes each drop to filtered[] with a DISTINCT reason
    ("below-min-confidence"), survives a finding at exactly N (strict `<`), and
    keeps the zero-config path byte-stable. Structural twin of TestRunThresholds."""

    def _envelope(self, **over):
        # A single critical finding at agent_confidence=100 (scores 100 -> critical),
        # far above any min_confidence we test, so the base finding always survives.
        base = {
            "command": "review",
            "all_mode": False,
            "pass_number": 1,
            "changed_line_ranges": {},
            "carryforward": [],
            "findings": [
                make_finding(id="mc-base", agent_confidence=100,
                             severity="critical", file="src/a.py", line=10),
            ],
        }
        base.update(over)
        return base

    def test_below_n_dropped_before_scoring(self):
        # min_confidence=70; a finding at conf 60 is dropped into filtered[] with
        # reason "below-min-confidence" and is ABSENT from findings[].
        low = make_finding(id="mc-low", agent_confidence=60, severity="critical",
                           file="src/b.py", line=20)
        result = score.run(self._envelope(min_confidence=70,
                                          findings=[low]))
        ids = [g["id"] for g in result["findings"]]
        self.assertNotIn("mc-low", ids)
        dropped = [x for x in result["filtered"]
                   if x.get("reason") == "below-min-confidence"]
        self.assertEqual(len(dropped), 1)
        self.assertEqual(dropped[0]["file"], "src/b.py")
        self.assertEqual(dropped[0]["line"], 20)

    def test_dropped_neighbor_supplies_no_cross_confirm(self):
        # A dropped sub-N finding co-located with a survivor twin (same file/line,
        # DIFFERENT lane) must NOT lend its +10 cross-confirm to the survivor: the
        # survivor's score equals the no-drop baseline where the low finding was
        # simply absent.
        # v2.10 Wave 1 H-LANE (D-03): same site groups regardless of category; the
        # +10 now needs a Codex member (envelope-verified joined) AND a Claude
        # lane (D-01), so the twin is the Codex lane and every run carries the
        # orchestrator's `codex` block.
        survivor = make_finding(id="mc-surv", agent_confidence=85,
                                severity="critical", file="src/c.py", line=30,
                                category="null-access", agent="bugs")
        # D-05: the twin must qualify on its own (80 >= the /review cutoff 80)
        # for the sanity arm below to corroborate; min_confidence 85 drops it.
        low_twin = make_finding(id="mc-twin", agent_confidence=80,
                                severity="critical", file="src/c.py", line=30,
                                category="adversarial", agent="codex-adversarial")
        joined = {"status": "joined"}

        # With min_confidence=85 the twin drops -> survivor scores alone (85, no +10).
        with_drop = score.run(self._envelope(min_confidence=85, codex=joined,
                                             findings=[survivor, low_twin]))
        surv_scores = {g["id"]: g for g in with_drop["findings"]}
        self.assertIn("mc-surv", surv_scores)
        self.assertNotIn("mc-twin", surv_scores)
        # v2.10 Wave 1 B-REWEIGHT (D-15): lone bugs offset BUGS_OFF.
        self.assertEqual(surv_scores["mc-surv"]["orchestrator_score"], 85 + BUGS_OFF)

        # Baseline: the SAME run with the low twin simply absent (never in input).
        baseline = score.run(self._envelope(codex=joined, findings=[survivor]))
        base_scores = {g["id"]: g for g in baseline["findings"]}
        self.assertEqual(surv_scores["mc-surv"]["orchestrator_score"],
                         base_scores["mc-surv"]["orchestrator_score"])

        # Sanity: if the twin were NOT dropped (min_confidence below both), the
        # survivor WOULD get +10 (proves the drop is what suppresses the bonus).
        # Codex + Claude with the block is a second opinion: no B-SEV cap and no
        # B-REWEIGHT offset, so 85 + 10 = 95.
        confirmed = score.run(self._envelope(min_confidence=40, codex=joined,
                                             findings=[survivor, low_twin]))
        conf_scores = {g["id"]: g for g in confirmed["findings"]}
        self.assertEqual(conf_scores["mc-surv"]["orchestrator_score"], 95)

    def test_exactly_n_survives(self):
        # Strict `<`: a finding at exactly min_confidence SURVIVES; one at N-1 drops.
        # Use /deep-review (finalize cutoff 70) so a conf-70 finding scores 70 and
        # clears the SEPARATE per-command cutoff — isolating the confidence filter's
        # strict `<` from the post-scoring sub-threshold layer.
        at_n = make_finding(id="mc-at", agent_confidence=70, severity="critical",
                            file="src/d.py", line=40)
        below = make_finding(id="mc-69", agent_confidence=69, severity="critical",
                             file="src/e.py", line=50)
        # v2.10 Wave 1 B-REWEIGHT (D-15): lone bugs offset BUGS_OFF would put the
        # raw-70 finding just under the 70 cutoff; an in-diff line (+20) keeps the
        # post-scoring layer out of the way. The filter still reads the RAW 70.
        result = score.run(self._envelope(min_confidence=70, command="deep-review",
                                          changed_line_ranges={"src/d.py": [[40, 40]]},
                                          findings=[at_n, below]))
        ids = [g["id"] for g in result["findings"]]
        self.assertIn("mc-at", ids)
        self.assertNotIn("mc-69", ids)
        self.assertTrue(any(
            x.get("reason") == "below-min-confidence" and x.get("file") == "src/e.py"
            for x in result["filtered"]))

    def test_zero_config_envelope_is_byte_stable(self):
        # No min_confidence key at all -> today's behavior. The base finding scores
        # 100 before the lone-lane ceiling, identical to a run with no confidence filter.
        result = score.run(self._envelope())
        self.assertEqual(len(result["findings"]), 1)
        g = result["findings"][0]
        # v2.10 Wave 1 B-SEV (D-02): lone lane, no second opinion -> capped at critical floor - 1 (94)
        self.assertEqual(g["orchestrator_score"], 94)
        self.assertEqual(g["band"], "warning")
        # No confidence drop is recorded.
        self.assertFalse(any(x.get("reason") == "below-min-confidence"
                             for x in result["filtered"]))

    def test_explicit_none_matches_absent(self):
        # An explicit min_confidence=None must be byte-identical to omitting the key
        # (same band AND same stable_hash) — the zero-config path both ways.
        absent = score.run(self._envelope())["findings"][0]
        explicit = score.run(self._envelope(min_confidence=None))["findings"][0]
        self.assertEqual(absent["band"], explicit["band"])
        self.assertEqual(absent["stable_hash"], explicit["stable_hash"])
        self.assertEqual(absent["orchestrator_score"],
                         explicit["orchestrator_score"])

    def test_zero_min_confidence_drops_nothing(self):
        # min_confidence=0: coerced conf (>=0) is never `< 0`, so nothing drops —
        # behaviorally identical to no filter.
        low = make_finding(id="mc-z", agent_confidence=0, severity="critical",
                           file="src/f.py", line=60)
        result = score.run(self._envelope(min_confidence=0, findings=[low]))
        self.assertFalse(any(x.get("reason") == "below-min-confidence"
                             for x in result["filtered"]))

    def test_reason_distinct_from_subthreshold(self):
        # A run with BOTH a min_confidence drop AND a sub-threshold drop must show
        # both reasons in filtered[], distinct and counted separately.
        # - conf-drop: conf 50 < min_confidence 70 -> below-min-confidence.
        # - sub-threshold: conf 75 (>=70 survives the confidence filter) but score
        #   75 < review cutoff 80 -> sub-threshold.
        conf_drop = make_finding(id="mc-cd", agent_confidence=50,
                                 severity="critical", file="src/g.py", line=70)
        sub_thr = make_finding(id="mc-st", agent_confidence=75, severity="critical",
                               file="src/h.py", line=80)
        result = score.run(self._envelope(min_confidence=70,
                                          command="review",
                                          findings=[sub_thr, conf_drop]))
        reasons = [x.get("reason") for x in result["filtered"]]
        self.assertIn("below-min-confidence", reasons)
        self.assertIn("sub-threshold", reasons)
        # Counted separately: exactly one of each — this (not a literal-vs-literal
        # comparison) is what proves the two drop paths stay distinct and unmerged.
        self.assertEqual(reasons.count("below-min-confidence"), 1)
        self.assertEqual(reasons.count("sub-threshold"), 1)

    def test_malformed_min_confidence_no_filter(self):
        # A malformed value (str/dict/float/bool/NaN) is treated as no-filter:
        # no crash, no drop, findings == baseline.
        low = make_finding(id="mc-m", agent_confidence=10, severity="critical",
                           file="src/i.py", line=90)
        baseline_ids = {g["id"] for g in
                        score.run(self._envelope(findings=[low]))["findings"]}
        for bad in ("70", {"x": 1}, 70.0, True, False, float("nan")):
            result = score.run(self._envelope(min_confidence=bad, findings=[low]))
            self.assertEqual({g["id"] for g in result["findings"]}, baseline_ids,
                             "malformed min_confidence=%r must not filter" % (bad,))
            self.assertFalse(any(x.get("reason") == "below-min-confidence"
                                 for x in result["filtered"]),
                             "malformed min_confidence=%r must not drop" % (bad,))

    def test_missing_confidence_coerces_zero_dropped(self):
        # A finding with missing/garbage agent_confidence coerces to 0, so any
        # min_confidence >= 1 drops it (D-03: unknown confidence treated as lowest).
        missing = make_finding(id="mc-miss", severity="critical",
                               file="src/j.py", line=100)
        del missing["agent_confidence"]
        garbage = make_finding(id="mc-garb", agent_confidence="nope",
                               severity="critical", file="src/k.py", line=110)
        result = score.run(self._envelope(min_confidence=1,
                                          findings=[missing, garbage]))
        ids = [g["id"] for g in result["findings"]]
        self.assertNotIn("mc-miss", ids)
        self.assertNotIn("mc-garb", ids)
        drops = [x for x in result["filtered"]
                 if x.get("reason") == "below-min-confidence"]
        self.assertEqual(len(drops), 2)

    def test_low_confidence_carryforward_dropped(self):
        # A persisted/needs-recheck carryforward at conf 50 + min_confidence 70 is
        # dropped from SCORING like any other finding and recorded in filtered[].
        # CONF-02 D-03 (no carve-out) is preserved for INFLUENCE — the row never
        # cross-confirms or groups; Phase 46 D-02 (no expiry) and D-12 (config
        # changes never retire findings) keep the obligation visible as a
        # kept-open row instead of erasing it. All three decisions hold.
        stored_hash = score.stable_hash("src/a.py", "return q", "still here")
        cf = make_finding(id="mc-cf", file="src/a.py", line=10,
                          title="still here", agent_confidence=50,
                          severity="critical", current_code="  return q",
                          canonical_line_content="return q",
                          source_window=["a", "b", "c", "d", "e"],
                          orchestrator_score=85, band="warning",
                          attribution=["bugs"], stable_hash=stored_hash)
        result = score.run(self._envelope(min_confidence=70,
                                          carryforward=[cf], findings=[]))
        rows = [g for g in result["findings"] if g["id"] == "mc-cf"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kept_open"], "below-min-confidence")
        self.assertEqual((rows[0]["band"], rows[0]["orchestrator_score"],
                          rows[0]["stable_hash"]), ("warning", 85, stored_hash))
        self.assertTrue(any(
            x.get("reason") == "below-min-confidence" and x.get("file") == "src/a.py"
            for x in result["filtered"]))


# --------------------------------------------------------------------------- #
# _coerce_confidence — the extracted module-level coercion helper (CONF-02)
# --------------------------------------------------------------------------- #
class TestCoerceConfidence(unittest.TestCase):
    """The shared coercion (single source of truth for garbage->0) reused by both
    compute_score and the min_confidence filter. int/float accepted (float
    truncated); bool/non-finite/garbage -> 0."""

    def test_int_passthrough(self):
        self.assertEqual(score._coerce_confidence(85), 85)
        self.assertEqual(score._coerce_confidence(0), 0)

    def test_float_truncated(self):
        self.assertEqual(score._coerce_confidence(85.0), 85)
        self.assertEqual(score._coerce_confidence(85.9), 85)

    def test_bool_rejected(self):
        self.assertEqual(score._coerce_confidence(True), 0)
        self.assertEqual(score._coerce_confidence(False), 0)

    def test_non_finite_rejected(self):
        self.assertEqual(score._coerce_confidence(float("nan")), 0)
        self.assertEqual(score._coerce_confidence(float("inf")), 0)
        self.assertEqual(score._coerce_confidence(float("-inf")), 0)

    def test_garbage_zero(self):
        self.assertEqual(score._coerce_confidence("70"), 0)
        self.assertEqual(score._coerce_confidence(None), 0)
        self.assertEqual(score._coerce_confidence({}), 0)


# --------------------------------------------------------------------------- #
# C1 — float agent_confidence must NOT be silently zeroed (deep-review C1)
# --------------------------------------------------------------------------- #
class TestFloatConfidence(unittest.TestCase):
    def test_float_confidence_scores_same_as_int(self):
        # 85.0 (float, as JSON from LLM agents routinely carries) must score
        # identically to 85 (int) — not get coerced to 0 by an isinstance int check.
        f_float = make_finding(agent_confidence=85.0, severity="critical")
        f_int = make_finding(agent_confidence=85, severity="critical")
        self.assertEqual(score_of(f_float), score_of(f_int))
        self.assertEqual(score_of(f_float), 85)

    def test_fractional_float_truncated_to_int(self):
        # A fractional float is accepted (not zeroed); truncated via int().
        f = make_finding(agent_confidence=85.9, severity="critical")
        self.assertEqual(score_of(f), 85)

    def test_bool_confidence_rejected_to_zero(self):
        # bool is an int subclass; True must NOT count as confidence 1 — it is
        # rejected to 0 (then severity critical +0 -> 0).
        f_true = make_finding(agent_confidence=True, severity="critical")
        self.assertEqual(score_of(f_true), 0)
        f_false = make_finding(agent_confidence=False, severity="critical")
        self.assertEqual(score_of(f_false), 0)


# --------------------------------------------------------------------------- #
# W1 — stable_hash is None-safe; a null title must not halt the whole review
# --------------------------------------------------------------------------- #
class TestStableHashNoneSafe(unittest.TestCase):
    def test_none_arg_equals_empty_string_arg(self):
        # A None field hashes identically to "" for that field (no crash).
        self.assertEqual(
            score.stable_hash(None, "  x=1", "title"),
            score.stable_hash("", "  x=1", "title"),
        )
        self.assertEqual(
            score.stable_hash("a.py", None, "title"),
            score.stable_hash("a.py", "", "title"),
        )
        self.assertEqual(
            score.stable_hash("a.py", "  x=1", None),
            score.stable_hash("a.py", "  x=1", ""),
        )

    def test_all_none_does_not_raise(self):
        # Returns a valid hex digest rather than raising TypeError.
        h = score.stable_hash(None, None, None)
        self.assertEqual(len(h), 64)

    def test_null_title_finding_flows_through_run_without_raising(self):
        # A malformed-but-parseable finding with title=null must NOT crash run()
        # (which would propagate non-zero and trip the orchestrator fail-closed
        # halt on the entire review).
        f = make_finding(id="null-title", title=None, agent_confidence=85,
                         severity="critical", line=10,
                         source_window=["a", "b", "c", "d", "e"])
        envelope = {
            "command": "deep-review",
            "all_mode": False,
            "pass_number": 1,
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [],
            "findings": [f],
        }
        result = score.run(envelope)  # must not raise
        self.assertTrue(result["scored_by_script"])
        # It survived scoring and carries a stable_hash computed with title="".
        survivors = {g["id"]: g for g in result["findings"]}
        self.assertIn("null-title", survivors)
        self.assertIn("stable_hash", survivors["null-title"])

    def test_non_string_current_code_does_not_crash_first_line(self):
        # _first_line must coerce a non-string (a JSON number) to '' rather than
        # raising AttributeError — otherwise a single malformed-but-parseable
        # finding crashes run() and trips the fail-closed halt on the whole
        # review (completes W1 for the current_code sibling field).
        self.assertEqual(score._first_line(5), "")
        self.assertEqual(score._first_line({"x": 1}), "")
        self.assertEqual(score._first_line(None), "")
        self.assertEqual(score._first_line("a\nb"), "a")

    def test_numeric_current_code_finding_flows_through_run(self):
        f = make_finding(id="num-cc", title="real bug", agent_confidence=85,
                         severity="critical", line=10,
                         source_window=["a", "b", "c", "d", "e"])
        f["current_code"] = 12345  # non-string (schema drift / LLM quirk)
        envelope = {
            "command": "deep-review",
            "all_mode": False,
            "pass_number": 1,
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [],
            "findings": [f],
        }
        result = score.run(envelope)  # must not raise
        self.assertTrue(result["scored_by_script"])
        # Gap B (tightened): assert the OUTCOME, not merely "did not raise". A
        # non-string current_code is an already-safe shape (_first_line coerces it
        # to "" for the hash) — the finding is KEPT and scored, so it must survive
        # in result["findings"] (conf 85 + critical, line 10 in [8,14] -> 100).
        self.assertIn("num-cc", [g["id"] for g in result["findings"]])


# --------------------------------------------------------------------------- #
# M1 — NUL separator: new golden pinned + the newline collision is gone
# --------------------------------------------------------------------------- #
class TestStableHashSeparatorCollision(unittest.TestCase):
    def test_new_golden_digest_pinned(self):
        # Distinct intent from test_golden_digest_frozen: this class (M1) asserts
        # the NUL-separator re-pin specifically. Both reference the single
        # GOLDEN_DIGEST source-of-truth literal (Gap C de-dup).
        self.assertEqual(
            score.stable_hash("a.py", "  x=1", "title"),
            GOLDEN_DIGEST,
        )

    def test_newline_separator_collision_no_longer_occurs(self):
        # Under the old "\n" separator these two inputs collided:
        #   ('a.py','x','y\nz')  ==  ('a.py','x\ny','z')
        # With the NUL separator they must differ (NUL cannot appear in the fields).
        self.assertNotEqual(
            score.stable_hash("a.py", "x", "y\nz"),
            score.stable_hash("a.py", "x\ny", "z"),
        )


# --------------------------------------------------------------------------- #
# W2 — explicit line:null must not crash grouping or the diff/range checks
# --------------------------------------------------------------------------- #
class TestNullLineDefensive(unittest.TestCase):
    def test_null_line_finding_flows_through_run_without_raising(self):
        # A file-level finding legitimately carries line=null; run() must not
        # crash on abs(None - 0) or `1 <= None <= n`.
        f = make_finding(id="file-level", line=None, agent_confidence=85,
                         severity="critical",
                         source_window=["a", "b", "c", "d", "e"])
        envelope = {
            "command": "deep-review",
            "all_mode": False,
            "pass_number": 1,
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [],
            "findings": [f],
        }
        result = score.run(envelope)  # must not raise
        self.assertTrue(result["scored_by_script"])
        # Gap B (tightened): assert the OUTCOME. A null line is not a usable diff
        # coordinate (no +20), but conf 85 + critical = 85 >= 70 (deep-review), so
        # the file-level finding is KEPT and must survive in result["findings"].
        self.assertIn("file-level", [g["id"] for g in result["findings"]])

    def test_two_null_line_findings_do_not_group_on_line(self):
        # Two null-line findings in the same file with OVERLAPPING category
        # domains (both security) must STILL NOT group — a null line is not a
        # usable ±2 coordinate, so line-gating alone prevents the grouping even
        # when the domains would otherwise overlap.
        a = make_finding(id="a", file="src/a.py", line=None, category="injection",
                         agent="bugs")
        b = make_finding(id="b", file="src/a.py", line=None, category="auth",
                         agent="security")
        groups = score.cross_confirm_group([a, b])
        self.assertEqual(len(groups), 2)

    def test_line_in_ranges_null_line_is_out_of_range(self):
        self.assertFalse(score._line_in_ranges(None, [[1, 100]]))

    def test_all_mode_null_line_not_in_reviewed_set(self):
        # In --all mode with a known file line total, a null-line finding fails
        # the 1<=line<=N bound (out of range) instead of raising.
        f = make_finding(id="al", file="src/a.py", line=None,
                         agent_confidence=85, severity="critical",
                         source_window=["a", "b", "c", "d", "e"])
        envelope = {
            "command": "deep-review",
            "all_mode": True,
            "pass_number": 1,
            "reviewed_union": ["src/a.py"],
            "file_line_totals": {"src/a.py": 50},
            "changed_line_ranges": {},
            "carryforward": [],
            "findings": [f],
        }
        result = score.run(envelope)  # must not raise
        self.assertNotIn("al", [g["id"] for g in result["findings"]])


# --------------------------------------------------------------------------- #
# SINGLE-WRITER REGRESSION-LOCK (ROBUST-01 D-10, Phase 17)
#
# score.py is the SINGLE writer of the scored fields
# (orchestrator_score/band/status/stable_hash/attribution). review.md:830 names
# it the single writer and forbids a by-hand hash. This lock FAILS if a future
# edit reintroduces a by-hand scored-field WRITE PATH into review.md/deep-review.md
# — whether as a fenced machine assignment or as UNFENCED prose (this orchestrator
# follows prose directives throughout the file).
#
# The guard scans the ENTIRE file text (NOT fenced-only). It is BOTH:
#   * SOUND — it must NOT false-positive on the legitimate, non-scored
#     SCOPE_HASH `shasum` (a state-file-path hash, review.md:392), nor on the
#     many legitimate scored-field MENTIONS / comparisons / reads / forbidding
#     prose ("band == medium", "consume the stable_hash", "do NOT recompute …").
#   * COMPLETE — it must CATCH a reintroduced writer, including an unfenced prose
#     directive ("compute stable_hash with sha256", "set band to critical") and a
#     hasher tied to a scored field.
#
# Tie requirement (the BLOCKER-3 round-2 fix): a hasher token is flagged ONLY
# when it co-occurs (same clause) with a scored-field token. A hasher with no
# scored-field reference (the SCOPE_HASH line references SCOPE_HASH/ALL_STATE_FILE,
# never `stable_hash`) is ALLOWED.
# --------------------------------------------------------------------------- #
# A scored-field token. `band`/`status` are common English words → word
# boundaries; the others are distinctive identifiers.
_SCORED_FIELD_RE = re.compile(
    r"(?:orchestrator_score|stable_hash|attribution|\bband\b|\bstatus\b)"
)
# Hasher tokens (the by-hand-hash surface ROBUST-01 forbids).
_HASHER_RE = re.compile(
    r"\b(?:sha256|sha-256|shasum|openssl\s+dgst|md5|hashlib)\b", re.I
)
# Imperative WRITE verbs (a by-hand synthesis directive). READ/compare verbs
# (consume/read/render/score/count) are deliberately EXCLUDED.
_WRITE_VERBS = r"set|compute|recompute|write|assign|synthesize|synthesise|derive"

# Negated / forbidding / without-clauses EXEMPT a clause: the file legitimately
# FORBIDS by-hand writes (review.md:676 "does NOT assign status", :830 "do NOT
# recompute the sha256 by hand", :672 "no longer a manual path"). A negated
# directive is the OPPOSITE of a reintroduced writer.
_NEG_RE = re.compile(
    r"\b(?:do not|do n't|don't|does not|doesn't|did not|didn't|"
    r"never|no longer|not\b|cannot|can't|must not|mustn't|"
    r"forbid|forbidden|forbids|without|no by-hand|"
    r"would create|would be|reintroduc)\b",
    re.I,
)
# Machine-assignment form: a scored field IMMEDIATELY followed by `=` then a
# COMPUTED value (a quote / shell substitution / hasher expr). Catches
#   band="critical" / orchestrator_score=$((conf+20)) / stable_hash="$H"
# but NOT band=critical (bare word — the :64 read filter), NOT band == medium
# (comparison), NOT medium_acknowledgments[stable_hash] = … (the `]` breaks the
# field-immediately-before-`=` requirement, so the write target is the dict, not
# the scored field).
_ASSIGN_RE = re.compile(
    r"(?:orchestrator_score|stable_hash|attribution|band|status)"
    r"\s*=\s*"
    r"(?:\"|'|\$\(|\$\{|[A-Za-z0-9_]*\s*(?:sha256|shasum|md5|hashlib))"
)
# Prose-directive form: a WRITE verb whose DIRECT OBJECT is a scored field
# (`<verb> [the/a/an] <field>`). The field must be the object adjacent to the
# verb, so "write medium_acknowledgments[stable_hash]" (object = the dict),
# "the row's band derives from" (no scored field AFTER the verb), and
# "computes the canonical line content" (object = canonical content) do NOT match.
_DIRECTIVE_RE = re.compile(
    r"\b(?:" + _WRITE_VERBS + r")\b"
    r"\s+(?:the\s+|a\s+|an\s+)?"
    r"(?:orchestrator_score|stable_hash|attribution|band|status)\b",
    re.I,
)


def _writer_clauses(text):
    """Split text into small clauses so negation/tie scoping is LOCAL.

    Break on newlines, sentence terminators, and semicolons — a forbidding
    clause must not exempt a sibling write clause, and a hasher must tie to a
    scored field in the SAME clause, not merely the same paragraph.
    """
    raw = re.split(r"[\n;.]|(?<=[!?])\s", text)
    return [c.strip() for c in raw if c.strip()]


def has_scored_field_write_path(text):
    """True iff `text` contains a by-hand scored-field WRITE PATH.

    (a) scored-field SYNTHESIS — an imperative write-verb directive OR a machine
        assignment INTO a scored field (any fencing), OR
    (b) a HASHER token TIED to a scored field (same-clause co-occurrence).
    Negated / forbidding / without-clauses are EXEMPT (they FORBID, not write).
    """
    for clause in _writer_clauses(text):
        if _NEG_RE.search(clause):
            continue
        if _DIRECTIVE_RE.search(clause) or _ASSIGN_RE.search(clause):
            return True
        if _HASHER_RE.search(clause) and _SCORED_FIELD_RE.search(clause):
            return True
    return False


class TestSingleWriterLock(unittest.TestCase):
    """ROBUST-01 D-10: lock score.py as the single writer of scored fields.

    Corpus widened in Phase 40 (F8) — the scoring instructions moved into phases/, so
    scanning only commands/ would prove nothing.
    """

    PLUGIN_DIR = os.path.normpath(os.path.join(os.path.dirname(SCORE_PY), ".."))
    COMMANDS_DIR = os.path.join(PLUGIN_DIR, "commands")
    PHASES_DIR = os.path.join(PLUGIN_DIR, "phases")

    @classmethod
    def _corpus(cls):
        """commands/*.md UNION phases/**/*.md — every orchestrator prose file."""
        import glob
        return sorted(glob.glob(os.path.join(cls.COMMANDS_DIR, "*.md"))) + sorted(
            glob.glob(os.path.join(cls.PHASES_DIR, "**", "*.md"), recursive=True))

    @classmethod
    def _read(cls, path):
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()

    @classmethod
    def _joined(cls):
        return "\n".join(cls._read(p) for p in cls._corpus())

    # -- Test 1: the lock HOLDS today (soundness on the real files) -------- #
    def test_no_corpus_file_has_a_by_hand_scored_field_write(self):
        # Whole-file scan (not fenced-only), per file. The load-bearing
        # no-false-positive proof: must NOT trip on the SCOPE_HASH `shasum`, nor on
        # the scored-field mentions/comparisons/reads/forbidding-prose.
        for path in self._corpus():
            with self.subTest(path=os.path.relpath(path, self.PLUGIN_DIR)):
                self.assertFalse(
                    has_scored_field_write_path(self._read(path)),
                    "%s tripped the single-writer lock — a by-hand scored-field "
                    "write path was detected (or a false positive on SCOPE_HASH / a "
                    "scored-field mention)." % path,
                )

    def test_the_real_files_actually_exist_and_were_read(self):
        # Guard against the detector silently passing on an empty/missing read:
        # a glob bug that empties the corpus must FAIL, not pass vacuously.
        corpus = self._corpus()
        self.assertGreater(len(corpus), 2, corpus)
        self.assertIn(os.path.join(self.COMMANDS_DIR, "review.md"), corpus)
        self.assertIn(os.path.join(self.COMMANDS_DIR, "deep-review.md"), corpus)
        self.assertTrue(any(p.startswith(self.PHASES_DIR + os.sep) for p in corpus),
                        "phases/ contributed no file to the corpus")
        for path in corpus:
            self.assertGreater(len(self._read(path)), 200, path)
        # The corpus DOES mention scored fields (so the soundness proof above is
        # non-vacuous — the detector saw scored-field tokens and still passed).
        joined = self._joined()
        self.assertRegex(joined, r"stable_hash")
        self.assertRegex(joined, r"orchestrator_score")

    def test_the_real_scope_hash_line_is_scanned_when_present(self):
        # The legitimate SCOPE_HASH `shasum` line the detector must NOT flag lives
        # in the `--all` state-key branch. Between plans 40-08 and 40-10 that
        # branch is a nested read of phases/review/05-state-all.md, which 40-10
        # creates; once that file exists the line MUST be in the scanned corpus.
        joined = self._joined()
        all_state = os.path.join(self.PHASES_DIR, "review", "05-state-all.md")
        if "SCOPE_HASH" not in joined and not os.path.isfile(all_state):
            self.skipTest("phases/review/05-state-all.md not created yet -- 40-10")
        self.assertIn("SCOPE_HASH", joined)
        self.assertRegex(joined, r"\| *shasum")

    # -- Test 2: the lock CATCHES reintroduction (completeness) ------------ #
    def test_catches_unfenced_prose_writers(self):
        # The round-2 evasion hole: an unfenced prose directive the orchestrator
        # would follow. Each MUST be caught.
        for fixture in (
            "Compute stable_hash with sha256 over file+content+title.",
            "Then set band to critical for any auth finding.",
            "Recompute the orchestrator_score by hand as confidence + 20.",
            "Assign attribution to the security agent manually.",
        ):
            self.assertTrue(
                has_scored_field_write_path(fixture),
                "unfenced prose writer NOT caught: " + fixture,
            )

    def test_catches_fenced_machine_writers(self):
        for fixture in (
            'band="critical"',
            "orchestrator_score=$((conf + 20))",
            # Hasher TIED to stable_hash (same clause):
            'stable_hash=$(shasum -a 256 <<<"$x")',
        ):
            self.assertTrue(
                has_scored_field_write_path(fixture),
                "fenced machine writer NOT caught: " + fixture,
            )

    def test_catches_hasher_tied_to_scored_field(self):
        # A hasher token co-occurring with a scored-field token in ONE clause
        # (the tie is same-clause by design — that same-clause requirement is
        # exactly what keeps the SCOPE_HASH line, whose clause references no
        # scored field, exempt).
        for fixture in (
            "the finding's stable_hash is the sha256 of file+content",
            "hash stable_hash with shasum over the canonical content",
        ):
            self.assertTrue(
                has_scored_field_write_path(fixture),
                "hasher tied to a scored field NOT caught: " + fixture,
            )

    # -- Test 3: NEGATIVE fixtures (soundness at unit level) --------------- #
    def test_allows_real_scope_hash_shasum_line(self):
        # The EXACT SCOPE_HASH line from review.md:392 — a hasher with NO
        # scored-field reference → ALLOWED (the load-bearing soundness proof).
        scope_hash_line = (
            "SCOPE_HASH=$(printf '%s' \"${REPO}:${BRANCH}:${SCOPE_TOKEN}\" "
            "| shasum | cut -c1-12)"
        )
        self.assertFalse(
            has_scored_field_write_path(scope_hash_line),
            "FALSE POSITIVE on the legitimate SCOPE_HASH shasum line.",
        )

    def test_allows_scored_field_mentions_reads_and_comparisons(self):
        for fixture in (
            "band == medium",
            "findings with band ∈ {critical, warning}",
            "findings with band=critical, status=fixed-since-last across all passes",
            "consume the stable_hash field score.py returned",
            "the row's band derives from that highest score",
            "each finding keeps its own band/score",
        ):
            self.assertFalse(
                has_scored_field_write_path(fixture),
                "FALSE POSITIVE on a scored-field read/mention/comparison: "
                + fixture,
            )

    def test_allows_forbidding_prose(self):
        # The explicit single-writer FORBIDDING prose (review.md:676/830) — a
        # NEGATED directive is the OPPOSITE of a reintroduced writer.
        for fixture in (
            "do NOT recompute the sha256 by hand",
            "The orchestrator does NOT assign `status`/+15 by hand",
            "there is no longer a manual path that can produce a scored finding",
            "reintroducing a by-hand hash here would create a second writer",
        ):
            self.assertFalse(
                has_scored_field_write_path(fixture),
                "FALSE POSITIVE on forbidding prose: " + fixture,
            )

    def test_allows_medium_acknowledgments_keyed_by_stable_hash(self):
        # review.md:43 writes a DIFFERENT field (medium_acknowledgments) KEYED by
        # stable_hash — the scored field is read as a key, not written.
        self.assertFalse(
            has_scored_field_write_path(
                'write `medium_acknowledgments[stable_hash] = '
                '{decision: "dismiss"}` to state root'
            )
        )


# --------------------------------------------------------------------------- #
# ENUMERATED MALFORMED-SHAPE MATRIX (HARDEN-02 / T-20-07, T-20-08, D-03)
#
# Pins every dogfood-named malformed shape (T1-T19) PLUS the two adversarial-found
# holes (T20 list-with-non-str-elements, T21 non-finite confidence) as an EXPLICIT
# regression case asserting the post-Wave-1-hardening OUTCOME — never merely "did
# not raise". This is the readable proof that a single malformed agent finding can
# no longer hard-crash a review run (the C1-C6 crash inventory + the two holes).
#
# Disposition vocabulary (locked against the live score.py + 20-01-SUMMARY):
#   * REJECT (non-dict container, C1/C2)  -> routed to result["filtered"] with
#     reason "malformed: non-dict finding"; the finding is NOT in result["findings"].
#   * KEPT-and-degraded (odd-but-safe field) -> still scored; survives in
#     result["findings"] when its score clears threshold (no crash).
#   * Envelope present-but-non-list findings/carryforward (C4/C5/C6, D-02) ->
#     FAIL CLOSED (score.run raises; python3 score.py exits non-zero).
#   * Absent/None/empty envelope -> a VALID empty review (must NOT raise).
#
# CRITICAL alignment note (20-01-SUMMARY, orchestrator mid-execution correction):
# _valid_finding rejects ONLY a non-dict member. A dict that merely MISSES /
# null-values file/title/category is NOT a malformed-reject — score.py is
# null-safe for those fields, so such a finding flows through and SCORES. Hence
# T6/T7/T8 (missing file/title/category) and T9 (empty {} dict) are KEPT-shapes
# here, NOT rejects. (Two frozen tests already lock the survival of null-title /
# null-category findings.)
# --------------------------------------------------------------------------- #
class TestMalformedInputMatrix(unittest.TestCase):
    """T1-T21 malformed-shape pinning suite — locks the Wave-1 crash guards."""

    GOOD_RANGES = {"src/a.py": [[8, 14]], "src/keep.py": [[8, 14]]}

    def _good_sibling(self, **over):
        # A high-confidence in-diff critical finding that always clears the
        # deep-review threshold (conf 85 + in_diff 20 = 105 -> clamp 100) so its
        # presence in result["findings"] is the D-03 "no-good-sibling-drop" probe.
        # `id` defaults to "keep" but is overridable via `over`.
        defaults = dict(id="keep", file="src/a.py", line=10, severity="critical",
                        agent_confidence=85, category="bug", agent="bugs",
                        source_window=["a", "b", "c", "d", "e"])
        defaults.update(over)
        return make_finding(**defaults)

    def _keep_sibling(self):
        # v2.10 Wave 1 H-LANE (D-03): same site groups regardless of category, so
        # the "keep" probe sits at its OWN site (another file) — a malformed
        # neighbour at src/a.py:10 would otherwise collapse into one row with it
        # and the probe would read "absorbed", not "survived".
        return self._good_sibling(file="src/keep.py")

    def _run(self, findings, carryforward=None, command="deep-review"):
        envelope = {
            "command": command,
            "all_mode": False,
            "pass_number": 1,
            "changed_line_ranges": self.GOOD_RANGES,
            "carryforward": carryforward if carryforward is not None else [],
            "findings": findings,
        }
        return score.run(envelope)

    def _ids(self, result):
        return [g["id"] for g in result["findings"]]

    def _reasons(self, result):
        return [f.get("reason", "") for f in result["filtered"]]

    def _assert_sibling_survives(self, result):
        # D-03: a malformed neighbour must NEVER drop the good finding too.
        self.assertIn("keep", self._ids(result))

    # --- T1-T4 / T5: NON-DICT container -> REJECT to filtered (C1, C2) -------- #
    def test_t1_t4_non_dict_finding_rejected_to_filtered(self):
        # A bare str / None / list / int finding cannot be `.get`-ed (would crash
        # run() with AttributeError, C1). It must be SKIPPED and reported to
        # result["filtered"] with a "malformed" reason; the good sibling survives.
        for label, bad in (("str", "i am a string"), ("None", None),
                           ("list", [1, 2, 3]), ("int", 99)):
            with self.subTest(shape=label):
                result = self._run([bad, self._keep_sibling()])
                self.assertNotIn(bad, result["findings"])  # the malformed entry is gone
                self.assertTrue(
                    any("malformed" in r for r in self._reasons(result)),
                    "expected a 'malformed' filtered reason for " + label,
                )
                self._assert_sibling_survives(result)

    def test_t5_non_dict_carryforward_rejected_good_ones_survive(self):
        # A non-dict carryforward entry would crash cf.get(...) BEFORE the working
        # set is even assembled (C2). It is routed to filtered; a good carryforward
        # AND a good finding both survive.
        for label, bad in (("str", "bad cf"), ("None", None), ("list", [1])):
            with self.subTest(shape=label):
                good_cf = make_finding(id="cf-keep", file="src/a.py", line=10,
                                       title="still here", agent_confidence=85,
                                       severity="critical",
                                       current_code="return q",
                                       canonical_line_content="return q",
                                       source_window=["a", "b", "c", "d", "e"])
                result = self._run([self._keep_sibling()],
                                   carryforward=[bad, good_cf])
                ids = self._ids(result)
                self.assertIn("cf-keep", ids)   # good carryforward kept
                self.assertIn("keep", ids)      # good finding kept
                self.assertTrue(
                    any("malformed" in r for r in self._reasons(result)),
                    "expected a 'malformed' filtered reason for cf " + label,
                )

    # --- T6/T7/T8: missing required key -> KEPT (NOT a reject) ---------------- #
    def test_t6_t7_t8_missing_required_key_is_kept_not_rejected(self):
        # Per the orchestrator correction (20-01-SUMMARY): a dict missing
        # file/title/category is NULL-SAFE and flows through to scoring — it is
        # KEPT, NOT a malformed-reject. (Locks the two frozen null-field tests.)
        for key in ("file", "title", "category"):
            with self.subTest(missing=key):
                bad = self._good_sibling(id="missing-" + key)
                del bad[key]
                result = self._run([bad, self._keep_sibling()])
                # The odd finding is KEPT (scored, survives) — not in filtered as malformed.
                self.assertIn("missing-" + key, self._ids(result))
                self.assertFalse(
                    any("malformed" in r for r in self._reasons(result)),
                    "missing " + key + " must NOT be a malformed-reject",
                )
                self._assert_sibling_survives(result)

    # --- T9: empty {} dict -> flows through (a dict is NOT a non-dict) -------- #
    def test_t9_empty_dict_finding_flows_through_not_malformed_rejected(self):
        # An empty {} IS a dict, so _valid_finding does NOT reject it. It flows
        # through and is dropped (if at all) by NORMAL scoring (sub-threshold),
        # NEVER by the malformed-container guard. The good sibling survives.
        result = self._run([{}, self._keep_sibling()])
        self.assertFalse(
            any("malformed" in r for r in self._reasons(result)),
            "empty {} is a dict -> must NOT be a malformed-reject",
        )
        self._assert_sibling_survives(result)

    # --- T10-T13: KEPT-and-degraded odd fields (no crash, sibling survives) --- #
    def test_t10_odd_line_types_kept(self):
        # line as str / float / bool is not a usable diff coordinate, but the
        # finding is KEPT-and-degraded (conf 85 + critical >= 70 deep-review),
        # never a reject. No crash.
        for label, lv in (("str", "10"), ("float", 10.0), ("bool", True)):
            with self.subTest(line=label):
                result = self._run([self._good_sibling(id="oddline", line=lv),
                                    self._keep_sibling()])
                self.assertIn("oddline", self._ids(result))
                self._assert_sibling_survives(result)

    def test_t11_source_window_non_list_int_kept_no_crash(self):
        # C3: source_window=99 (a truthy non-list) would crash
        # `for line in source_window` with TypeError before the guard. _safe_window
        # coerces it to [] -> silenced False; the finding is KEPT, no crash.
        result = self._run([self._good_sibling(id="sw99", source_window=99),
                            self._keep_sibling()])
        self.assertIn("sw99", self._ids(result))
        self._assert_sibling_survives(result)
        self.assertFalse(score.silenced_nearby(score._safe_window(99)))

    def test_t12_source_window_str_or_dict_kept(self):
        # An already-safe odd window (str / dict) normalizes to "no window"
        # (silenced False); the finding is KEPT.
        for label, sw in (("str", "not a window"), ("dict", {"x": 1})):
            with self.subTest(source_window=label):
                result = self._run(
                    [self._good_sibling(id="swodd", source_window=sw),
                     self._keep_sibling()])
                self.assertIn("swodd", self._ids(result))
                self._assert_sibling_survives(result)

    def test_t13_numeric_current_code_sibling_survives(self):
        # The single-finding KEPT case is locked in
        # test_numeric_current_code_finding_flows_through_run (tightened in Task 1);
        # this adds the 2-finding D-03 sibling-survival variant.
        bad = self._good_sibling(id="num-cc")
        bad["current_code"] = 12345  # non-string
        result = self._run([bad, self._keep_sibling()])
        self.assertIn("num-cc", self._ids(result))
        self._assert_sibling_survives(result)

    # --- T20: GENUINE list with non-string elements -> KEPT (HOLE 1) --------- #
    def test_t20_source_window_list_with_non_str_elements_kept(self):
        # source_window=[1, 2, 3] is a genuine LIST (passes a container-only
        # guard) whose elements crash the `marker in line` scan with TypeError —
        # the element-level hole the three original guards missed. _safe_window
        # filters to string elements -> [] -> silenced False; the finding is
        # KEPT, no crash; the good sibling survives.
        result = self._run([self._good_sibling(id="sw123", source_window=[1, 2, 3]),
                            self._keep_sibling()])
        self.assertIn("sw123", self._ids(result))
        self.assertFalse(score.silenced_nearby(score._safe_window([1, 2, 3])))
        self._assert_sibling_survives(result)

    # --- T21: non-finite agent_confidence -> KEPT/no-crash, scored as 0 ------- #
    def test_t21_non_finite_confidence_no_crash_scored_as_zero(self):
        # HOLE 2: json.load accepts bare NaN/Infinity/-Infinity as floats; they
        # pass the isinstance(int,float) check, then int(float('nan')) raises
        # ValueError / int(float('inf')) raises OverflowError. The import-free
        # bound coerces them to 0. Produced via float('nan')/float('inf') (NOT
        # Python literals) — exactly the T21 attack surface.
        #
        # With confidence coerced to 0, an in-diff critical finding scores
        # 0 + 20 = 20, which is BELOW the deep-review threshold of 70 — so the
        # non-finite finding is correctly SUB-THRESHOLD-FILTERED, NOT in
        # result["findings"]. "Kept" here means NO CRASH + scored exactly like a
        # confidence-0 finding. The good (high-confidence) sibling survives.
        for label, conf in (("NaN", float("nan")), ("Infinity", float("inf")),
                           ("-Infinity", float("-inf"))):
            with self.subTest(confidence=label):
                bad = self._good_sibling(id="nf", agent_confidence=conf)
                result = self._run([bad, self._keep_sibling()])  # must not raise
                self.assertTrue(result["scored_by_script"])
                # Scored as if confidence were 0 -> 20 < 70 -> sub-threshold, not
                # in findings (matches compute_score with confidence=0).
                self.assertNotIn("nf", self._ids(result))
                self.assertEqual(
                    score.compute_score(bad, in_diff=True, silenced=False,
                                        cross_confirmed=False, persisted=False),
                    score.compute_score(self._good_sibling(agent_confidence=0),
                                        in_diff=True, silenced=False,
                                        cross_confirmed=False, persisted=False),
                )
                self._assert_sibling_survives(result)

    # --- T14-T17: ENVELOPE present-but-non-list -> FAIL CLOSED (raise) -------- #
    def test_t14_findings_dict_raises(self):
        with self.assertRaises((TypeError, ValueError)):
            self._run({"file": "a.py"})

    def test_t15_findings_truthy_non_list_raises(self):
        for bad in ("oops", 5, {"x": 1}):
            with self.subTest(findings=bad):
                with self.assertRaises((TypeError, ValueError)):
                    self._run(bad)

    def test_t16_findings_falsy_non_list_raises(self):
        # The MOST important D-02 case (C6): a FALSY non-list ({}/""/0) previously
        # got silently masked into a fake "0 findings clean review" by the `or []`
        # coercion. The guard now runs BEFORE that coercion, so it MUST raise.
        for bad in ({}, "", 0):
            with self.subTest(findings=bad):
                with self.assertRaises((TypeError, ValueError)):
                    self._run(bad)

    def test_t17_carryforward_non_list_raises(self):
        # Present-but-non-list carryforward fails closed too (truthy AND falsy).
        for bad in ({"x": 1}, "oops", {}, 0):
            with self.subTest(carryforward=bad):
                with self.assertRaises((TypeError, ValueError)):
                    self._run([self._keep_sibling()], carryforward=bad)

    def test_t16_black_box_non_list_findings_exits_nonzero(self):
        # Black-box: the fail-closed raise must propagate through the __main__ shim
        # to a NON-ZERO exit so the orchestrator's fail-closed gate can fail the
        # review closed. timeout= bounds the child (Gap A consistency, T-20-05).
        proc = subprocess.run(
            [sys.executable, SCORE_PY],
            input=b'{"command": "deep-review", "findings": {}, "carryforward": []}',
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
        )
        self.assertNotEqual(proc.returncode, 0)

    # --- T18/T19: absent/empty envelope -> VALID empty review (no raise) ------ #
    def test_t18_empty_envelope_is_valid_empty_review(self):
        result = score.run({})  # must NOT raise
        self.assertTrue(result["scored_by_script"])
        self.assertEqual(result["findings"], [])

    def test_t19_absent_or_none_findings_is_valid_empty_review(self):
        # findings absent entirely, and findings explicitly None, are BOTH a legal
        # empty review (only a PRESENT non-list fails closed).
        for envelope in ({"command": "deep-review", "carryforward": []},
                        {"command": "deep-review", "findings": None,
                         "carryforward": None}):
            with self.subTest(envelope=envelope):
                result = score.run(envelope)  # must NOT raise
                self.assertTrue(result["scored_by_script"])
                self.assertEqual(result["findings"], [])


# --------------------------------------------------------------------------- #
# Fable second-model review fixes (v2.7 findings doc: FABLE-REVIEW-FINDINGS.md).
# One class per confirmed finding fixed in score.py.
# --------------------------------------------------------------------------- #
class TestTieBreakDeterministic(unittest.TestCase):
    """Fable A4: among equal-score cross-confirm members, the emitted
    representative (and its stable_hash — the medium-acknowledgment dismissal
    key) must be IDENTICAL across every input ordering, not first-arrival."""

    def _two_tied(self):
        # Co-located (one site), same confidence/severity. Two Claude lanes are
        # one correlated voter: no +10 for either (D-01, v2.10 Wave 1 H-LANE).
        a = make_finding(id="tie-a", file="src/t.py", line=10, title="null deref",
                         category="null-access", agent="bugs",
                         agent_confidence=85, current_code="  a()")
        b = make_finding(id="tie-b", file="src/t.py", line=11, title="race on x",
                         category="race-condition", agent="security",
                         agent_confidence=85, current_code="  b()")
        return a, b

    def test_representative_identical_across_orderings(self):
        a, b = self._two_tied()
        results = []
        for ordering in ([a, b], [b, a]):
            result = score.run({"command": "review", "findings": ordering,
                                "changed_line_ranges": {}, "carryforward": []})
            self.assertEqual(len(result["findings"]), 1)
            results.append(result["findings"][0])
        self.assertEqual(results[0]["stable_hash"], results[1]["stable_hash"])
        self.assertEqual(results[0]["title"], results[1]["title"])

    def test_higher_score_still_wins_regardless_of_hash(self):
        # The tie-break is SECONDARY: an outright higher score keeps winning.
        a, b = self._two_tied()
        b["agent_confidence"] = 90  # b outscores a in both orderings.
        for ordering in ([a, b], [b, a]):
            result = score.run({"command": "review", "findings": ordering,
                                "changed_line_ranges": {}, "carryforward": []})
            self.assertEqual(result["findings"][0]["id"], "tie-b")


class TestStatusScrubbedOnNewFindings(unittest.TestCase):
    """Fable A5 (security): an agent-supplied status:"persisted" on a NEW
    finding must NOT grant the +15 persisted bonus (band flip / resurrection)
    and must NOT render the finding as persisted."""

    def test_forged_persisted_gets_no_bonus(self):
        # conf 65 + in_diff 20 + critical 0 = 85 (warning). A forged status
        # previously added +15 -> 100 (critical). It must stay 85.
        forged = make_finding(id="forge", agent_confidence=65, line=10,
                              status="persisted")
        result = score.run({
            "command": "review",
            "findings": [forged],
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [],
        })
        self.assertEqual(len(result["findings"]), 1)
        g = result["findings"][0]
        # v2.10 Wave 1 B-REWEIGHT (D-15): lone bugs offset BUGS_OFF.
        self.assertEqual(g["orchestrator_score"], 85 + BUGS_OFF)
        self.assertEqual(g["band"], "warning")
        self.assertEqual(g["status"], "new")

    def test_forged_status_cannot_resurrect_subthreshold(self):
        # conf 45 + in_diff 20 = 65 < 80 (review cutoff): filtered. The forged
        # +15 previously lifted it to 80 (reported).
        forged = make_finding(id="forge2", agent_confidence=45, line=10,
                              status="persisted")
        result = score.run({
            "command": "review",
            "findings": [forged],
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [],
        })
        self.assertEqual(result["findings"], [])
        self.assertTrue(any(x.get("reason") == "sub-threshold"
                            for x in result["filtered"]))

    def test_forged_snapshot_and_resolution_are_scrubbed(self):
        # snapshot.at_pass feeds "unchanged since pass N" (a forged older pass
        # would suppress a re-ask); resolution and kept_open are scorer outputs.
        forged = make_finding(id="forge3", agent_confidence=65, line=10,
                              snapshot={"at_pass": 1, "file": "src/a.py", "line": 10,
                                        "canonical_line_content": "  x = 1",
                                        "band": "warning"},
                              resolution={"source": "recheck", "agents": ["bugs"],
                                          "verdict": "resolved"},
                              kept_open="sub-threshold")
        result = score.run({
            "command": "review",
            "pass_number": 3,
            "findings": [forged],
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [],
        })
        self.assertEqual(len(result["findings"]), 1)
        g = result["findings"][0]
        self.assertEqual(g["snapshot"]["at_pass"], 3)
        self.assertNotIn("resolution", g)
        self.assertNotIn("kept_open", g)
        self.assertNotIn("resolved", result)

    def test_real_carryforward_persisted_still_gets_bonus(self):
        # The legitimate path is untouched: a carryforward whose current_code
        # matches HEAD is persisted and takes the +15.
        cf = make_finding(id="cf-p", agent_confidence=65, line=10,
                          current_code="  x = 1",
                          canonical_line_content="  x = 1")
        result = score.run({
            "command": "review",
            "findings": [],
            "changed_line_ranges": {"src/a.py": [[8, 14]]},
            "carryforward": [cf],
        })
        self.assertEqual(len(result["findings"]), 1)
        g = result["findings"][0]
        self.assertEqual(g["status"], "persisted")
        # conf 65 + in_diff 20 + persisted 15 + critical 0 = 100.
        self.assertEqual(g["orchestrator_score"], 100)


class TestMalformedResidualCrashSurfaces(unittest.TestCase):
    """Fable A6/F9: the residual malformed-input crash surfaces open at v2.7 —
    non-hashable severity, lone-surrogate text, and string range endpoints —
    must flow through run() without raising (one bad finding never halts the
    whole review)."""

    def _run_with(self, finding, **envelope_over):
        envelope = {"command": "review", "findings": [finding],
                    "changed_line_ranges": {"src/a.py": [[8, 14]]},
                    "carryforward": []}
        envelope.update(envelope_over)
        return score.run(envelope)  # must NOT raise

    def test_non_hashable_severity_list(self):
        result = self._run_with(make_finding(severity=["high"]))
        # Scores with the -8 fallback (100 + 20 - 8, clamped to 100) and survives.
        self.assertEqual(len(result["findings"]), 1)

    def test_non_hashable_severity_dict(self):
        result = self._run_with(make_finding(severity={"level": "high"}))
        self.assertEqual(len(result["findings"]), 1)

    def test_lone_surrogate_in_title_and_file(self):
        # "\ud800" is legal JSON text json.load accepts; stable_hash must not
        # raise UnicodeEncodeError on it, and the output must survive strict
        # JSON serialization.
        odd = make_finding(title="bad \ud800 title", file="src/a.py")
        result = self._run_with(odd)
        self.assertEqual(len(result["findings"]), 1)
        json.dumps(result, allow_nan=False)  # round-trips

    def test_distinct_surrogates_hash_distinct(self):
        # surrogatepass keeps the hash injective: distinct lone surrogates in
        # otherwise-identical findings produce distinct stable_hashes.
        h1 = score.stable_hash("a.py", "x", "t \ud800")
        h2 = score.stable_hash("a.py", "x", "t \ud801")
        self.assertNotEqual(h1, h2)

    def test_string_range_endpoints_do_not_crash(self):
        # F9: [["8","14"]] previously raised TypeError str-vs-int. Now the pair
        # reads as "not a usable range" -> in_diff False (no +20).
        # v2.10 Wave 1 B-SEV (D-02): lone lane, no second opinion -> capped at critical
        # floor - 1 (94). Confidence 80 keeps the proof non-vacuous under the cap:
        # a spurious +20 would read 94, the correct no-in_diff score reads 80.
        result = self._run_with(
            # v2.10 Wave 1 B-REWEIGHT (D-15): lone bugs offset BUGS_OFF, compensated
            # so the score stays 80 (clears the /review cutoff).
            make_finding(agent_confidence=80 - BUGS_OFF, line=10),
            changed_line_ranges={"src/a.py": [["8", "14"]]})
        self.assertEqual(len(result["findings"]), 1)
        # 80 + 0 (no in_diff: unusable range) + 0 critical = 80.
        self.assertEqual(result["findings"][0]["orchestrator_score"], 80)

    def test_line_in_ranges_direct(self):
        self.assertFalse(score._line_in_ranges(10, [["8", "14"]]))
        self.assertFalse(score._line_in_ranges(10, [[None, 14]]))
        self.assertFalse(score._line_in_ranges(10, [7, "x"]))
        self.assertFalse(score._line_in_ranges(10, "not-a-list"))
        self.assertTrue(score._line_in_ranges(10, [[8, 14]]))


class TestNonFiniteOutputSanitized(unittest.TestCase):
    """Fable A11: a non-finite float smuggled through a passthrough field must
    never reach stdout as a bare NaN/Infinity token (invalid JSON). run()'s
    output is sanitized (non-finite -> null)."""

    def test_nan_in_intent_doc_match_sanitized(self):
        smuggled = make_finding(
            id="nan-1", agent_confidence=100, line=10,
            intent_doc_match={"doc": "PLAN.md", "confidence": float("nan")})
        result = score.run({
            "command": "review", "findings": [smuggled],
            "changed_line_ranges": {"src/a.py": [[8, 14]]}, "carryforward": []})
        self.assertEqual(len(result["findings"]), 1)
        # Strict serialization succeeds; the NaN became null.
        text = json.dumps(result, allow_nan=False)
        self.assertNotIn("NaN", text)
        self.assertIsNone(result["findings"][0]["intent_doc_match"]["confidence"])

    # The probe rides on `why_it_matters`, an allowed optional key the scorer never
    # computes: since 2026-09-28 the output shape is closed to the persisted-envelope
    # key set (TestOutputShape), so an arbitrary extra key would be stripped before
    # the sanitizer could be observed.
    def test_infinity_sanitized(self):
        smuggled = make_finding(id="inf-1", agent_confidence=100, line=10,
                                why_it_matters=float("inf"))
        result = score.run({
            "command": "review", "findings": [smuggled],
            "changed_line_ranges": {"src/a.py": [[8, 14]]}, "carryforward": []})
        json.dumps(result, allow_nan=False)
        self.assertIsNone(result["findings"][0]["why_it_matters"])

    def test_finite_floats_pass_through_unchanged(self):
        f = make_finding(id="fin-1", agent_confidence=100, line=10,
                         why_it_matters=0.75)
        result = score.run({
            "command": "review", "findings": [f],
            "changed_line_ranges": {"src/a.py": [[8, 14]]}, "carryforward": []})
        self.assertEqual(result["findings"][0]["why_it_matters"], 0.75)


class TestAbsorbedMembersRecorded(unittest.TestCase):
    """Fable A2 (NEW-ABSORB): a member that loses the cross-confirm dedup is
    absorbed into the survivor but must be RECORDED in filtered[] with a reason
    naming the survivor's stable_hash — never silently deleted."""

    def test_loser_lands_in_filtered_with_survivor_hash(self):
        winner = make_finding(id="w", file="src/x.py", line=10,
                              title="sql injection", category="injection",
                              agent="security", agent_confidence=95)
        loser = make_finding(id="l", file="src/x.py", line=11,
                             title="missing auth check", category="auth",
                             agent="bugs", agent_confidence=70)
        result = score.run({
            "command": "review", "findings": [winner, loser],
            "changed_line_ranges": {"src/x.py": [[8, 14]]}, "carryforward": []})
        self.assertEqual(len(result["findings"]), 1)
        survivor = result["findings"][0]
        self.assertEqual(survivor["id"], "w")
        absorbed = [x for x in result["filtered"]
                    if str(x.get("reason", "")).startswith("absorbed-into: ")]
        self.assertEqual(len(absorbed), 1)
        self.assertEqual(absorbed[0]["title"], "missing auth check")
        self.assertEqual([m["title"] for m in survivor["members"]],
                         ["sql injection", "missing auth check"])
        self.assertEqual(absorbed[0]["reason"],
                         "absorbed-into: " + survivor["stable_hash"])

    def test_cross_domain_loser_recorded_and_listed_in_members(self):
        # v2.10 Wave 1 H-LANE (D-03): same site groups regardless of category —
        # security injection + impact perf now collapse; the loser is still
        # RECORDED (A2) and its own title rides on the row (D-14).
        winner = make_finding(id="w", file="src/x.py", line=10,
                              title="sql injection", category="injection",
                              agent="security", agent_confidence=95)
        loser = make_finding(id="l", file="src/x.py", line=11,
                             title="slow loop", category="perf",
                             agent="impact", agent_confidence=70)
        result = score.run({
            "command": "review", "findings": [winner, loser],
            "changed_line_ranges": {"src/x.py": [[8, 14]]}, "carryforward": []})
        self.assertEqual(len(result["findings"]), 1)
        survivor = result["findings"][0]
        absorbed = [x for x in result["filtered"]
                    if str(x.get("reason", "")).startswith("absorbed-into: ")]
        self.assertEqual([x["title"] for x in absorbed], ["slow loop"])
        self.assertEqual(absorbed[0]["reason"], "absorbed-into: " + survivor["stable_hash"])
        self.assertIn("slow loop", [m["title"] for m in survivor["members"]])

    def test_singleton_group_records_nothing(self):
        solo = make_finding(id="solo", agent_confidence=100, line=10)
        result = score.run({
            "command": "review", "findings": [solo],
            "changed_line_ranges": {"src/a.py": [[8, 14]]}, "carryforward": []})
        self.assertFalse(any(str(x.get("reason", "")).startswith("absorbed-into")
                             for x in result["filtered"]))


class TestSilencedMarkerSpellings(unittest.TestCase):
    """Fable A13: real-world suppression spellings — golangci-lint's mandatory
    //nolint (no space), flake8's #noqa (no space), and case drift (# NOQA) —
    must all read as silenced. The canonical spaced spellings keep working."""

    def test_new_spellings_silence(self):
        for line in ("x() //nolint:errcheck",
                     "y = f()  #noqa",
                     "z = g()  # NOQA",
                     "w() // NOLINT"):
            with self.subTest(line=line):
                self.assertTrue(score.silenced_nearby([line]))

    def test_canonical_spellings_still_silence(self):
        for line in ("a // nolint", "b # noqa", "c eslint-disable-next-line",
                     "@SuppressWarnings(\"x\")", "#[allow(dead_code)]"):
            with self.subTest(line=line):
                self.assertTrue(score.silenced_nearby([line]))

    def test_plain_code_not_silenced(self):
        self.assertFalse(score.silenced_nearby(["nolint = True", "x = 1"]))


class TestIntentDocDropReason(unittest.TestCase):
    """Fable F8: a drop DRIVEN by the intent-doc penalty must be labeled
    "intent-doc-match" in filtered[], not "sub-threshold" (two distinct drop
    mechanisms were indistinguishable in the user-facing report)."""

    def _envelope(self, finding):
        return {"command": "review", "findings": [finding],
                "changed_line_ranges": {"src/a.py": [[8, 14]]},
                "carryforward": []}

    def test_intent_doc_drop_labeled(self):
        # conf 60 + in_diff 20 - 100 (strong match) + 0 = -20 < 0 -> drop.
        f = make_finding(agent_confidence=60, line=10,
                         intent_doc_match={"doc": "PLAN.md", "confidence": 0.95})
        result = score.run(self._envelope(f))
        self.assertEqual(result["findings"], [])
        reasons = [x.get("reason") for x in result["filtered"]]
        self.assertIn("intent-doc-match", reasons)
        self.assertNotIn("sub-threshold", reasons)

    def test_silenced_keeps_precedence(self):
        # Both silenced AND intent-matched: the label stays "silenced" (the
        # pre-existing overlap behavior is preserved).
        f = make_finding(agent_confidence=60, line=10,
                         intent_doc_match={"doc": "PLAN.md", "confidence": 0.95},
                         source_window=["a", "b // nolint", "c", "d", "e"])
        result = score.run(self._envelope(f))
        reasons = [x.get("reason") for x in result["filtered"]]
        self.assertIn("silenced", reasons)

    def test_plain_negative_stays_subthreshold(self):
        # No intent match, no marker: conf 0 - 20 (low severity) = -20 -> the
        # generic label is unchanged.
        f = make_finding(agent_confidence=0, severity="low", line=10)
        result = score.run(self._envelope(f))
        reasons = [x.get("reason") for x in result["filtered"]]
        self.assertIn("sub-threshold", reasons)


if __name__ == "__main__":
    unittest.main()

# --------------------------------------------------------------------------- #
# Output shape (2026-09-28, first live batch-3 trace): the scorer is the single
# normalizer and its returned findings are persisted UNCHANGED (45-persist.md),
# so what it emits must fit the closed persisted-envelope key set. A
# language-python finding arrived with no `id`, no `title` and a `suggested_fix`
# key; the frozen W1 behaviour kept it (correct: never crash, never drop) and the
# closed schema then rejected the persisted state. Normalizing the SHAPE at the
# output boundary keeps bands, scores and stable_hash byte-identical.
# --------------------------------------------------------------------------- #
class TestOutputShape(unittest.TestCase):
    SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "fixtures", "future-schema.json")

    def _run(self, f):
        envelope = {"command": "review", "all_mode": False, "pass_number": 1,
                    "changed_line_ranges": {"src/a.py": [[8, 14]]},
                    "carryforward": [], "findings": [f]}
        return score.run(envelope)

    def test_key_sets_match_the_persisted_envelope_schema(self):
        with open(self.SCHEMA_PATH) as fh:
            schema = json.load(fh)
        self.assertEqual(set(score.FINDING_REQUIRED_KEYS), set(schema["finding_required"]))
        self.assertEqual(set(score.FINDING_OPTIONAL_KEYS), set(schema["finding_optional"]))

    def test_unknown_key_is_stripped(self):
        f = make_finding(id="k-001", line=10, source_window=["a", "b", "c", "d", "e"])
        f["suggested_fix"] = "use parameters"
        f["totally_new"] = 1
        out = self._run(f)["findings"][0]
        self.assertNotIn("totally_new", out)
        self.assertNotIn("suggested_fix", out)
        self.assertTrue(set(out) <= set(score.FINDING_REQUIRED_KEYS) | set(score.FINDING_OPTIONAL_KEYS))

    def test_suggested_fix_synonym_lands_in_fix_hint_when_empty(self):
        f = make_finding(id="k-002", line=10, source_window=["a", "b", "c", "d", "e"])
        f.pop("fix_hint", None)
        f["suggested_fix"] = "use parameters"
        out = self._run(f)["findings"][0]
        self.assertEqual(out["fix_hint"], "use parameters")
        g = make_finding(id="k-003", line=10, source_window=["a", "b", "c", "d", "e"], fix_hint="keep me")
        g["suggested_fix"] = "not me"
        self.assertEqual(self._run(g)["findings"][0]["fix_hint"], "keep me")

    def test_missing_id_is_synthesized_from_agent_and_hash(self):
        f = make_finding(line=10, source_window=["a", "b", "c", "d", "e"])
        del f["id"]
        out = self._run(f)["findings"][0]
        self.assertEqual(out["id"], "%s-%s" % (out["agent"], out["stable_hash"][:8]))

    def test_null_title_is_filled_after_hashing(self):
        f = make_finding(id="null-title", title=None, agent_confidence=85, severity="critical",
                         line=10, source_window=["a", "b", "c", "d", "e"],
                         problem="First sentence of the problem. Second sentence.")
        out = self._run(f)["findings"][0]
        self.assertIsInstance(out["title"], str)
        self.assertTrue(out["title"])
        # the hash is still the one computed with title="" (W1 lock): identical to the
        # same finding submitted with an explicitly empty title.
        g0 = make_finding(id="null-title", title="", agent_confidence=85, severity="critical",
                          line=10, source_window=["a", "b", "c", "d", "e"],
                          problem="First sentence of the problem. Second sentence.")
        self.assertEqual(out["stable_hash"], self._run(g0)["findings"][0]["stable_hash"])
        g = make_finding(id="null-title-2", title=None, line=10, source_window=["a", "b", "c", "d", "e"], problem=None)
        self.assertEqual(self._run(g)["findings"][0]["title"], "(untitled finding)")

    def test_filtered_entries_are_shaped_too(self):
        f = make_finding(id="k-004", line=10, source_window=["a", "b", "c", "d", "e"], agent_confidence=1)
        f["suggested_fix"] = "x"
        res = self._run(f)
        for entry in res["filtered"]:
            for k in ("suggested_fix", "totally_new"):
                self.assertNotIn(k, entry)

    def test_golden_and_bands_unchanged_by_shaping(self):
        f = make_finding(id="g-001", line=10, source_window=["a", "b", "c", "d", "e"])
        before = score.run({"command": "review", "all_mode": False, "pass_number": 1,
                            "changed_line_ranges": {"src/a.py": [[8, 14]]}, "carryforward": [],
                            "findings": [dict(f)]})["findings"][0]
        f2 = dict(f)
        f2["suggested_fix"] = "extra"
        after = self._run(f2)["findings"][0]
        for k in ("band", "orchestrator_score", "stable_hash", "status", "attribution"):
            self.assertEqual(before[k], after[k])



class TestAgentConfidenceOffset(unittest.TestCase):
    """B-REWEIGHT (D-15): derived lower-only per-agent offsets, lone-lane only.

    The offset joins compute_score's starting value for a member of a group with
    no second opinion. It never feeds the emitted `agent_confidence`, the
    min_confidence filter, or the stable_hash inputs, and an unknown / non-str
    agent is identity.
    """

    RANGES = {"src/a.py": [[8, 14]]}

    def setUp(self):
        off = score.AGENT_CONFIDENCE_OFFSET
        self.assertTrue(off, "no keyed agent — the derivation emptied the table")
        # The most-lowered keyed agent (impact at the time of writing).
        self.agent = min(off, key=lambda a: (off[a], a))
        self.off = off[self.agent]

    def _native(self, **over):
        defaults = dict(id="nat", file="src/a.py", line=10, category="null-access",
                        agent=self.agent, agent_confidence=70, severity="critical",
                        source_window=["a", "b", "c", "d", "e"])
        defaults.update(over)
        return make_finding(**defaults)

    def _codex(self, **over):
        defaults = dict(id="cdx", file="src/a.py", line=11, category="adversarial",
                        agent="codex-adversarial", agent_confidence=40,
                        severity="critical", source_window=["a", "b", "c", "d", "e"])
        defaults.update(over)
        return make_finding(**defaults)

    def _run(self, findings, carryforward=None, **over):
        envelope = {
            "command": "deep-review",
            "all_mode": False,
            "pass_number": 1,
            "changed_line_ranges": self.RANGES,
            "carryforward": carryforward if carryforward is not None else [],
            "findings": findings,
        }
        envelope.update(over)
        return score.run(envelope)

    def _by_id(self, result):
        return {g["id"]: g for g in result["findings"]}

    def _without_offsets(self, fn):
        saved = score.AGENT_CONFIDENCE_OFFSET
        try:
            score.AGENT_CONFIDENCE_OFFSET = {}
            return fn()
        finally:
            score.AGENT_CONFIDENCE_OFFSET = saved

    def test_offsets_are_negative_ints_keyed_by_str(self):
        for agent, value in score.AGENT_CONFIDENCE_OFFSET.items():
            with self.subTest(agent=agent):
                self.assertIsInstance(agent, str)
                self.assertIs(type(value), int)
                self.assertLess(value, 0)

    def test_lone_lane_offset_applies_exactly(self):
        # conf 70 + in_diff 20 = 90, below the 94 ceiling so the cap cannot mask it.
        g = self._by_id(self._run([self._native()]))["nat"]
        self.assertEqual(g["orchestrator_score"], 90 + self.off)

    def test_override_to_empty_restores_the_raw_score(self):
        # replay.py --override 'AGENT_CONFIDENCE_OFFSET={}' is a live switch.
        g = self._without_offsets(lambda: self._by_id(self._run([self._native()]))["nat"])
        self.assertEqual(g["orchestrator_score"], 90)

    def test_codex_corroborated_group_gets_no_offset(self):
        # 65 + in_diff 20 + cross-confirm 10 = 95; Codex joined => second opinion.
        # D-05: each member qualifies ALONE (native 65 + 20 + offset >= 70,
        # codex 60 + 20 = 80) and both sit on line 10, so the pair corroborates.
        def pair():
            return self._run([self._native(agent_confidence=65),
                                          self._codex(agent_confidence=60, line=10)],
                                         codex={"status": "joined"})
        g = self._by_id(pair())["nat"]
        plain = self._by_id(self._without_offsets(pair))["nat"]
        self.assertEqual(sorted(g["attribution"]), sorted([self.agent, "codex-adversarial"]))
        self.assertEqual(g["orchestrator_score"], 95)
        self.assertEqual(g["orchestrator_score"], plain["orchestrator_score"])

    def test_unverified_codex_pair_is_lone_and_offset(self):
        # Same pair with no `codex` block: no second opinion, the offset applies.
        # v2.10 Wave 1 H-LANE (D-01): without the block the pair also earns no
        # +10 (the Codex label is an unverified self-report), so the native is
        # raised to conf 70 to keep the row above the deep-review cutoff:
        # 70 + in_diff 20 + offset, no +10.
        g = self._by_id(self._run([self._native(agent_confidence=70), self._codex()]))["nat"]
        self.assertEqual(g["orchestrator_score"], 90 + self.off)
        self.assertEqual(sorted(g["attribution"]), sorted([self.agent, "codex-adversarial"]))

    def test_persisted_group_gets_no_offset(self):
        cf = self._native(id="cf-keep", agent_confidence=50, current_code="  return q",
                          canonical_line_content="return q")
        # 50 + in_diff 20 + persisted 15 = 85; persistence is a second opinion.
        def run():
            return self._run([], carryforward=[dict(cf)])
        g = self._by_id(run())["cf-keep"]
        self.assertEqual(g["status"], "persisted")
        self.assertEqual(g["orchestrator_score"], 85)
        self.assertEqual(g["orchestrator_score"],
                         self._by_id(self._without_offsets(run))["cf-keep"]["orchestrator_score"])

    def test_unknown_or_non_str_agent_is_identity_and_never_raises(self):
        keep = make_finding(id="keep", file="src/b.py", line=3, agent="security",
                            agent_confidence=90, source_window=["a", "b", "c", "d", "e"])
        for label, agent in (("unknown", "language-rust"), ("list", [self.agent]),
                             ("None", None), ("int", 7), ("dict", {"a": 1})):
            with self.subTest(agent=label):
                self.assertEqual(score._agent_offset({"agent": agent}), 0)
                res = self._run([self._native(agent=agent), dict(keep)])
                self.assertEqual(self._by_id(res)["nat"]["orchestrator_score"], 90)
                self.assertIn("keep", self._by_id(res))

    def test_malformed_table_value_is_identity(self):
        saved = score.AGENT_CONFIDENCE_OFFSET
        try:
            for label, value in (("positive", 5), ("str", "-9"), ("bool", True),
                                 ("float", -3.5), ("None", None)):
                with self.subTest(value=label):
                    score.AGENT_CONFIDENCE_OFFSET = {self.agent: value}
                    self.assertEqual(score._agent_offset({"agent": self.agent}), 0)
        finally:
            score.AGENT_CONFIDENCE_OFFSET = saved

    def test_emitted_agent_confidence_is_raw(self):
        g = self._by_id(self._run([self._native()]))["nat"]
        self.assertEqual(g["agent_confidence"], 70)

    def test_offset_never_changes_the_stable_hash(self):
        with_off = self._by_id(self._run([self._native()]))["nat"]
        without = self._without_offsets(lambda: self._by_id(self._run([self._native()]))["nat"])
        self.assertNotEqual(with_off["orchestrator_score"], without["orchestrator_score"])
        self.assertEqual(with_off["stable_hash"], without["stable_hash"])

    def test_min_confidence_reads_raw_confidence(self):
        # Raw conf == min_confidence with a negative offset is KEPT by the filter
        # (strict `<` on the RAW value); in_diff keeps it above the 70 cutoff.
        res = self._run([self._native()], min_confidence=70)
        self.assertIn("nat", self._by_id(res))
        self.assertNotIn("below-min-confidence",
                         [f.get("reason") for f in res["filtered"]])
        self.assertEqual(self._by_id(res)["nat"]["orchestrator_score"], 90 + self.off)

    def test_compute_score_unit_offset(self):
        f = make_finding(agent_confidence=50)
        base = score_of(f)
        self.assertEqual(base, 50)
        lowered = score.compute_score(f, in_diff=False, silenced=False,
                                      cross_confirmed=False, persisted=False,
                                      confidence_offset=-18)
        self.assertEqual(lowered, base - 18)

    def test_score_member_default_is_identity(self):
        f = make_finding(agent=self.agent, agent_confidence=50)
        d = score._score_member(f, {}, set(), {}, False, False, set())
        self.assertEqual(d["score"], 50)
        d_lone = score._score_member(f, {}, set(), {}, False, False, set(),
                                     second_opinion=False)
        self.assertEqual(d_lone["score"], 50 + self.off)

    def test_default_keyword_leaves_additive_modifiers_unchanged(self):
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestAdditiveModifiers)
        result = unittest.TestResult()
        suite.run(result)
        self.assertTrue(result.testsRun > 0)
        self.assertTrue(result.wasSuccessful(), result.failures + result.errors)


# --------------------------------------------------------------------------- #
# H-LANE (v2.10 Wave 1, D-01/D-03/D-14) — site grouping across lanes, members
# --------------------------------------------------------------------------- #
def _hl(id_, agent, category, line, conf, title, code=None, window=None,
        file="src/a.py", severity="critical"):
    """A finding for the H-LANE tests: explicit lane, site, snippet and window."""
    return make_finding(id=id_, file=file, line=line, title=title, category=category,
                        agent=agent, agent_confidence=conf, severity=severity,
                        current_code=code if code is not None else "  x = 1",
                        source_window=window if window is not None
                        else ["a", "b", "c", "d", "e"])


def _hl_env(findings, ranges, carryforward=None, **over):
    env = {"command": "deep-review", "all_mode": False, "pass_number": 1,
           "changed_line_ranges": ranges,
           "carryforward": carryforward if carryforward is not None else [],
           "findings": findings}
    env.update(over)
    return env


def _carried(R, heads, windows=None, **rep_overrides):
    """A pass-2 carryforward entry built from a pass-1 row R.

    Simulates the orchestrator's per-member HEAD read (30-collect-score.md step
    0). A `heads` / `windows` key is an agent name OR an (agent, line) pair; the
    pair wins. A member with no matching key gets NO `canonical_line_content`
    (absent = the orchestrator found no line); pass an explicit None to test null.
    The representative's own read resolves by the same rule from R's agent/line.
    `rep_overrides` replaces top-level keys of the representative only.
    """
    windows = windows or {}

    def key(table, d):
        pair = (d.get("agent"), d.get("line"))
        if pair in table:
            return pair
        if d.get("agent") in table:
            return d.get("agent")
        return None

    entry = dict(R)
    k = key(heads, R)
    entry["canonical_line_content"] = heads[k] if k is not None else None
    wk = key(windows, R)
    entry["canonical_window"] = windows[wk] if wk is not None else None
    members = []
    for m in R["members"]:
        mm = dict(m)
        k = key(heads, m)
        if k is not None:
            mm["canonical_line_content"] = heads[k]
        wk = key(windows, m)
        if wk is not None:
            mm["canonical_window"] = windows[wk]
        members.append(mm)
    entry["members"] = members
    entry.update(rep_overrides)
    return entry


def _pairs(row):
    return [(m["agent"], m["title"]) for m in row["members"]]


def _absorbed(result):
    return [x for x in result["filtered"]
            if str(x.get("reason", "")).startswith("absorbed-into: ")]


def _unkept(result):
    """Scored rows only. A kept-open row (D-02) is a carried record's stored
    obligation, re-listed because this pass's filters dropped it — not a
    scoring outcome."""
    return [f for f in result["findings"] if "kept_open" not in f]


def _stub_expand(cf):
    return [], []


# --------------------------------------------------------------------------- #
# D-05 / D-06 (QUIET-05, R5/R6) — a second opinion counts only from an
# independently qualifying finding on the same line; credit is per member; the
# row lead is deterministic and decisions survive regrouping.
# --------------------------------------------------------------------------- #
_Q_RANGES = {"src/a.py": [[1, 40]]}
_JOINED = {"status": "joined"}


def _q(id_, agent, line, conf, severity, title=None, category=None, code=None):
    return _hl(id_, agent, category or ("adversarial" if agent == score.CODEX_AGENT
                                        else "logic-error"),
               line, conf, title or ("t-" + id_), code=code, severity=severity)


def _lone(conf, severity, agent, in_diff=True):
    """The lone-lane score: confidence + B-REWEIGHT offset + in_diff + weight."""
    s = conf + score.AGENT_CONFIDENCE_OFFSET.get(agent, 0)
    s += 20 if in_diff else 0
    s += score.SEVERITY_WEIGHT[severity]
    return max(0, min(100, s))


def _rows(result):
    return {g["id"]: g for g in result["findings"]}


class _MemberSpy:
    """Records each member's (capped score, effective band) as the group loop
    computes it — the per-member view the output does not carry for absorbed
    members. Wraps the real _effective_band, so scoring is unchanged."""

    def __init__(self, test):
        self.seen = {}
        real = score._effective_band

        def spy(member, capped, thresholds, idiom_floor):
            band = real(member, capped, thresholds, idiom_floor)
            self.seen[member.get("id")] = (capped, band)
            return band
        patcher = mock.patch.object(score, "_effective_band", spy)
        patcher.start()
        test.addCleanup(patcher.stop)


# --------------------------------------------------------------------------- #
# Decision snapshot (CARRY-03): score.py writes {at_pass, file, line,
# canonical_line_content, band} on every emitted finding; a carried finding keeps
# its older snapshot while all four site/evidence/status parts are unchanged.
# --------------------------------------------------------------------------- #
_SNAP_RANGES = {"src/a.py": [[8, 14]]}
_SNAP_QUIET = {"changed_line_ranges": {}}


def _snap_cf(canonical="  x = 1", **over):
    """A carried entry at src/a.py:10 whose HEAD read is `canonical`."""
    cf = make_finding(id="snap-1", line=10, agent_confidence=65, current_code="  x = 1",
                      source_window=["a", "b", "c", "d", "e"],
                      canonical_line_content=canonical, canonical_window=None,
                      band="warning", stable_hash="0" * 64, status="new")
    cf.update(over)
    return cf


def _snap_run(carryforward=(), findings=(), pass_number=2, **over):
    env = {"command": "review", "all_mode": False, "pass_number": pass_number,
           "changed_line_ranges": _SNAP_RANGES,
           "carryforward": list(carryforward), "findings": list(findings)}
    env.update(over)
    return score.run(env)


# --------------------------------------------------------------------------- #
# Verified resolution (CARRY-02): recheck and fix-obsolete verdicts pass a
# deterministic guard and move a carried record into resolved[] with evidence.
# --------------------------------------------------------------------------- #
PHASE45_FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "fixtures", "phase45-loop-state.json")
_ARCH_FILE = "plugins/vibe-check/phases/deep-review/01d-coverage.md"
_BUGS_FILE = "plugins/vibe-check/phases/deep-review/20-selection.md"
_ARCH_PASS1_HASH_PREFIX = "ddca00413f"
_FUTURE_SCHEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "fixtures", "future-schema.json")


def _phase45_pass2():
    with open(PHASE45_FIXTURE) as fh:
        state = json.load(fh)
    return state


def _p45_leads():
    """The pass-2 carried leads by id (arch-001, bugs-001), deep copies."""
    state = _phase45_pass2()
    return {f["id"]: f for f in state["passes"][1]["findings"]
            if f.get("status") in ("new", "persisted", "needs-recheck")}


def _p45_carryforward(head_override=None):
    """05-state.md step 2 + 30-collect-score step 0 for pass 3, HEAD unchanged
    since pass 2: every carried record's HEAD read is its own stored canonical
    (members sit at their lead's line, so they read the same HEAD line)."""
    out = []
    for f in _p45_leads().values():
        e = json.loads(json.dumps(f))
        if head_override and e["id"] in head_override:
            e["canonical_line_content"] = head_override[e["id"]]
        e["canonical_window"] = None
        for m in e.get("members", []):
            m["canonical_line_content"] = e["canonical_line_content"]
        out.append(e)
    return out


def _p45_request(token, lead_id, agents=None, **over):
    lead = _p45_leads()[lead_id]
    req = {"token": token, "agents": agents or [lead["agent"]],
           "stable_hash": lead["stable_hash"], "file": lead["file"],
           "line": lead["line"], "agent": lead["agent"], "title": lead["title"]}
    req.update(over)
    return req


def _p45_recheck(token, agent, verdict="resolved", reason="line rewritten by d2e6887"):
    return {"source": "recheck", "token": token, "agent": agent,
            "verdict": verdict, "reason": reason}


def _pass3_envelope(head_override=None, **over):
    cfs = _p45_carryforward(head_override)
    # Pass 3's incremental diff still covers both sites (the pass-2 scores were
    # in-diff); without the +20 both leads fall below the deep-review cutoff and
    # the loop the fixture records would not reproduce.
    ranges = {}
    for c in cfs:
        ranges.setdefault(c["file"], []).append([c["line"] - 2, c["line"] + 2])
    env = {"command": "deep-review", "all_mode": False, "pass_number": 3,
           "head_sha": "50f9932e", "changed_line_ranges": ranges,
           "carryforward": cfs, "findings": [],
           "recheck_requests": [_p45_request("R1", "arch-001"),
                                _p45_request("R2", "bugs-001")],
           "verdicts": [_p45_recheck("R1", "architecture"),
                        _p45_recheck("R2", "bugs", reason="gate prose now matches")]}
    env.update(over)
    return env


def _verdict_rejections(result):
    return [x for x in result["filtered"]
            if str(x.get("reason", "")).startswith("verdict: ")]


def _arch_lead_rows(result):
    """The re-scored arch-001 row, by identity (its hash moves with HEAD)."""
    lead = _p45_leads()["arch-001"]
    return [f for f in result["findings"]
            if (f.get("file"), f.get("line"), f.get("agent"), f.get("title"))
            == (lead["file"], lead["line"], lead["agent"], lead["title"])]


def _open_rows(result, file, line):
    return [f for f in result["findings"]
            if f.get("file") == file and f.get("line") == line]


# --------------------------------------------------------------------------- #
# Kept-open obligations (CARRY-02, D-02 / D-12): a carried record that this
# pass's min_confidence filter or sub-threshold drop removes from scoring stays
# in findings[] as a kept-open row with its STORED scored fields. A record that
# was once a row and is absorbed into a neighbour keeps its obligation identity
# through an `obligation` sidecar on its member record.
# --------------------------------------------------------------------------- #
_KO_RANGES = {"src/a.py": [[8, 14]]}
_KO_STATUSES = ("new", "persisted", "needs-recheck")
_KO_STORED = ("stable_hash", "orchestrator_score", "band", "attribution")


def _ko_find(id_, agent, line, conf, title, code, category="injection", **over):
    """A fresh finding whose HEAD canonical the orchestrator already resolved."""
    f = _hl(id_, agent, category, line, conf, title, code=code)
    f["canonical_line_content"] = code
    f.update(over)
    return f


def _ko_pass1(conf=60, command="deep-review"):
    """Pass 1: A (security, src/a.py:10, "a_line") alone, in-diff."""
    A = _ko_find("A", "security", 10, conf, "inj A", "a_line")
    r = score.run(_hl_env([A], _KO_RANGES, pass_number=1, command=command))
    assert len(r["findings"]) == 1, r
    return r["findings"][0]


def _ko_rows(result):
    return [f for f in result["findings"] if "kept_open" in f]


def _ko_next_cf(result, heads, windows=None):
    """05-state.md step 2 + 30-collect-score step 0: the next pass's carryforward
    from this result, every lead and member given its own HEAD read again."""
    return [_carried(f, heads, windows) for f in result["findings"]
            if f.get("status") in _KO_STATUSES]


def _ko_req(token, rec, stable_hash=None):
    return {"token": token, "agents": [rec["agent"]], "stable_hash": stable_hash,
            "file": rec["file"], "line": rec["line"], "agent": rec["agent"],
            "title": rec["title"]}


def _ko_reasons(result, title):
    return [x.get("reason") for x in result["filtered"] if x.get("title") == title]


def _ko_scored(result):
    return sorted((f["stable_hash"], f["orchestrator_score"], f["band"])
                  for f in result["findings"] if "kept_open" not in f)


def _ko_all_titles(result):
    titles = []
    for f in result["findings"]:
        titles.append(f.get("title"))
        titles.extend(m.get("title") for m in f.get("members", []))
    return titles


def _p45_heads():
    """HEAD unchanged since pass 2: (file, line) -> the stored canonical read."""
    return {(c["file"], c["line"]): c["canonical_line_content"]
            for c in _p45_carryforward()}


def _p45_next_cf(result, heads=None):
    """The next pass's carryforward from a fixture replay result: rows with an
    allowlisted status, every lead and member given its own HEAD read again."""
    heads = heads if heads is not None else _p45_heads()
    out = []
    for f in result["findings"]:
        if f.get("status") not in _KO_STATUSES:
            continue
        e = json.loads(json.dumps(f))
        e["canonical_line_content"] = heads.get((e["file"], e["line"]))
        e["canonical_window"] = None
        for m in e.get("members", []):
            m["canonical_line_content"] = heads.get((m["file"], m["line"]))
        out.append(e)
    return out


# --------------------------------------------------------------------------- #
# Needs-verification (QUIET-06/07, R8): mechanical admission, the NV route,
# the evidence-fingerprint carry status, and the published drop counts.
# --------------------------------------------------------------------------- #
_NV_FILE = "src/nv.py"
_NV_TITLE = "legacy parse_limit can abort startup"
_NV_CODE = ("def load_config(path):\n"
            "    raw = read(path)\n"
            "    limit = raw['parse_limit']\n"
            "    return Config(limit)")
_NV_FIRST = "def load_config(path):"
_NV_FIELDS = {"trigger": "parse_limit set to 300 in a legacy config",
              "path": "src/nv.py:12 via load_config",
              "consequence": "startup aborts with ValueError on legacy configs"}


def _nv(id_="nv-1", agent="bugs", line=12, conf=20, symbol=None, code=_NV_CODE,
        title=_NV_TITLE, canonical=True, **nv_over):
    nv = dict(_NV_FIELDS)
    if symbol is not None:
        nv["symbol"] = symbol
    nv.update(nv_over)
    f = make_finding(id=id_, file=_NV_FILE, line=line, title=title,
                     category="logic-error", agent=agent, agent_confidence=conf,
                     severity="high", current_code=code,
                     source_window=["a", "b", "c", "d", "e"])
    if canonical:
        # 30-collect-score.md enriches a fresh finding with its HEAD first line.
        f["canonical_line_content"] = _score_first(code)
    f["needs_verification"] = nv
    return f


def _score_first(code):
    return code.split("\n", 1)[0] if isinstance(code, str) else None


def _nv_env(findings, carryforward=None, **over):
    env = {"command": "review", "all_mode": False, "pass_number": 1,
           "changed_line_ranges": {_NV_FILE: [[1, 40]]},
           "carryforward": carryforward if carryforward is not None else [],
           "findings": findings}
    env.update(over)
    return env


def _nv_rows(result):
    return [f for f in result["findings"] if f.get("band") == score.NV_BAND]


def _nv_cf(row, canonical, window, **over):
    """A pass-2 carryforward entry from a pass-1 NV row, with the HEAD read the
    53-12 collector passes: the located first line and the NV-length window
    (both null when the stored snippet could not be located)."""
    e = json.loads(json.dumps(row))
    e["canonical_line_content"] = canonical
    e["canonical_window"] = window
    e.update(over)
    return e


# --------------------------------------------------------------------------- #
# Rollback contract for Needs-verification (R10): proven against the SHIPPED
# 2.11.1 reader, gate, prose, resolver and scorer (pinned blobs, exec'd).
# --------------------------------------------------------------------------- #
import copy  # noqa: E402
import hashlib  # noqa: E402
import shutil  # noqa: E402
import types  # noqa: E402

import carry_state  # noqa: E402  (the CURRENT reader — the downgrade's refusal input)
import statepath  # noqa: E402

# v2.11.1 blobs (verified against `git ls-tree v2.11.1`).
OLD_CARRY_STATE_BLOB = "0fc763654914abf25e6b00fd97962b42527686f4"     # scripts/carry_state.py
OLD_FINALIZE_GATE_BLOB = "b1d5a698478c6241fd0bb07cf7892e7aac39fd3c"   # scripts/finalize_gate.py
OLD_STATEPATH_BLOB = "9ff5c2a5b95cbe1914b408a3da0a81ec56af742e"       # scripts/statepath.py
OLD_STATE_PROSE_BLOB = "aedadf33adff095f2d6f703cbc209361ead26741"     # phases/review/05-state.md
OLD_STATE_ALL_PROSE_BLOB = "dbf0a24e2207a45fc45a676f366804e2d6caeeee"  # phases/review/05-state-all.md

_NV_OPEN = ("new", "persisted", "needs-recheck")
_NV_PHASE_ID = "53-false-alarm-reduction"


def _blob_text(blob):
    return replay._git("cat-file", "-p", blob).decode("utf-8")


def _blob_module(blob, name):
    mod = types.ModuleType(name)
    exec(compile(_blob_text(blob), name + ".py", "exec"), mod.__dict__)
    return mod


def _six(counts):
    """The six-key flags the shipped finalize prose builds from finalize-counts."""
    return {"state_file_present": True,
            "outstanding_cw": counts["outstanding_cw"],
            "unacknowledged_medium": counts["unacknowledged_medium"],
            "noninteractive": False, "pr_mode": False, "range_mode": False}


def _pass_entry(n, out):
    return {"pass_number": n, "head_sha": "a" * 40, "timestamp": "2026-10-14T00:00:00Z",
            "mode": "review", "diff_range": "HEAD~1..HEAD", "agents_run": ["bugs"],
            "findings": out["findings"], "filtered": out.get("filtered", []),
            "codex": {"status": "off", "reason": None, "verdict": None, "findings": 0}}


def _nv_state(rows, decisions=None):
    st = {"medium_acknowledgments": {}, "passes": [_pass_entry(1, {"findings": rows})]}
    if decisions is not None:
        st["decisions"] = decisions
    return st


def _decision_for(row, reason="owner checked: legacy configs are migrated at install"):
    """A dismissal as the current writer (carry_state.record_decisions) stores
    it: the evidence is the reader's own `_evidence_of`, which for a
    Needs-verification row includes the `current_code` fingerprint."""
    return {"decision": "dismiss", "reason": reason, "at_pass": 1, "band": row["band"],
            "evidence": json.loads(json.dumps(carry_state._evidence_of(row)))}


def _write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True)
    os.replace(tmp, path)


def _sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _nv_counts(state):
    """The downgrade's refusal input: the CURRENT reader's finalize-counts.

    Until the reader reports `undecided_nv` / `undecided_nv_hashes` itself, the
    same two values are computed here: open last-pass Needs-verification rows
    with no `decisions` entry.
    """
    counts = carry_state.finalize_counts(state)
    if isinstance(counts, dict) and "undecided_nv" in counts:
        return counts
    decisions = state.get("decisions") if isinstance(state.get("decisions"), dict) else {}
    hashes = sorted(f["stable_hash"] for f in state["passes"][-1]["findings"]
                    if f.get("band") == score.NV_BAND and f.get("status") in _NV_OPEN
                    and f.get("stable_hash") not in decisions)
    return dict(counts or {}, undecided_nv=len(hashes), undecided_nv_hashes=hashes)


def _downgrade_phase53(state):
    """`_rollback.phase53_nv_downgrade` Steps 0 and 2, exactly as written.

    -> (converted copy, None), or (None, message) — the procedure's non-zero
    exit. The input is never modified.
    """
    counts = _nv_counts(state)
    if counts["undecided_nv"]:
        return None, ("refused: %d undecided Needs-verification item(s); decide them "
                      "on a --finalize with the current plugin first: %s"
                      % (counts["undecided_nv"], ", ".join(counts["undecided_nv_hashes"])))
    new = copy.deepcopy(state)
    passes = new["passes"]
    for i, p in enumerate(passes):
        for f in p.get("findings", []):
            if not (isinstance(f, dict) and f.get("band") == score.NV_BAND):
                continue
            f.pop("needs_verification", None)
            f.pop("members", None)
            if i == len(passes) - 1 and f.get("status") in _NV_OPEN:
                f["band"] = "warning"
                if isinstance(f.get("snapshot"), dict):
                    f["snapshot"]["band"] = "warning"
    return new, None


def _downgrade_phase53_files(new_path, old_path):
    """Steps 1 and 3: backups, then the converted copy at the OLD location.
    The Phase-53 file is only ever READ. -> None, or the refusal message."""
    with open(new_path, "rb") as fh:
        state = json.loads(fh.read().decode("utf-8"))
    converted, message = _downgrade_phase53(state)
    if message is not None:
        return message
    shutil.copyfile(new_path, new_path + ".pre-downgrade.bak")
    if os.path.exists(old_path):
        shutil.copyfile(old_path, old_path + ".pre-downgrade.bak")
    os.makedirs(os.path.dirname(old_path), exist_ok=True)
    _write_json(old_path, converted)
    return None


def _old_collect(rows, head_files):
    """The PRE-53 collector rule: canonical = the HEAD line at `file:line` only
    (null when `line` is null or the line is gone); window = that line and the
    next two. Members are read the same way at their own file:line."""
    def head(file, line):
        text = head_files.get(file) if isinstance(file, str) else None
        ln = score._as_line(line)
        if text is None or ln is None:
            return None, None
        lines = text.split("\n")
        if not 1 <= ln <= len(lines):
            return None, None
        return lines[ln - 1], "\n".join(lines[ln - 1:ln + 2])
    out = []
    for r in rows:
        e = json.loads(json.dumps(r))
        e["canonical_line_content"], e["canonical_window"] = head(e.get("file"), e.get("line"))
        for m in e.get("members") or []:
            if isinstance(m, dict):
                m["canonical_line_content"], m["canonical_window"] = head(m.get("file"),
                                                                          m.get("line"))
        out.append(e)
    return out


# --------------------------------------------------------------------------- #
# Nearby-change stamp: every snapshot writer (survivor, kept-open row,
# obligation member) stamps `snapshot.nearby_at` with the pass whose change
# ranges reach the flagged line or the 5 lines beneath it, on a row that existed
# before this pass, and carries a prior stamp forward otherwise. carry_state
# compares the stamp, so an edit beside a decided line re-asks it once.
# --------------------------------------------------------------------------- #
_NA_HIT = {"src/a.py": [[11, 11]]}


def _na_pass1(sc=score):
    """Pass 1: A (security, src/a.py:10, "a_line", conf 70) alone, in-diff."""
    A = _ko_find("A", "security", 10, 70, "inj A", "a_line")
    r = sc.run(_hl_env([A], _KO_RANGES, pass_number=1))
    assert len(r["findings"]) == 1, r
    return r["findings"][0]


def _na_pass2(R1, ranges, sc=score, **over):
    cf = _carried(R1, {"security": "a_line"})
    return sc.run(_hl_env([], ranges, carryforward=[cf], pass_number=2, **over))


def _na_row(result, title="inj A"):
    rows = [f for f in result["findings"] if f.get("title") == title]
    assert len(rows) == 1, result
    return rows[0]


def _na_survivor_stamp(sc=score):
    R1 = _na_pass1(sc)
    return R1, _na_row(_na_pass2(R1, _NA_HIT, sc))


def _na_keep_carry(sc=score):
    """Pass 2 stamps A; quiet pass 3 (keep branch) -> the row at pass 3."""
    R1, row2 = _na_survivor_stamp(sc)
    r3 = sc.run(_hl_env([], {}, carryforward=_ko_next_cf(row2 and {"findings": [row2]},
                                                         {"security": "a_line"}),
                        pass_number=3))
    return row2, _na_row(r3)


def _na_refresh_carry(sc=score):
    """Pass 2 stamps A; pass 3 is quiet but the carried snapshot's band differs
    from this pass's band, so the refresh branch runs."""
    R1, row2 = _na_survivor_stamp(sc)
    cf = _ko_next_cf({"findings": [row2]}, {"security": "a_line"})
    cf[0]["snapshot"] = dict(cf[0]["snapshot"], band="critical")
    r3 = sc.run(_hl_env([], {}, carryforward=cf, pass_number=3))
    return row2, _na_row(r3)


def _na_kept_open(sc=score):
    """A carried below min_confidence -> a kept-open row. Pass 2 hits the window;
    pass 3 is quiet. -> (row2, row3)."""
    R1 = _na_pass1(sc)
    r2 = _na_pass2(R1, _NA_HIT, sc, min_confidence=100)
    row2 = _na_row(r2)
    r3 = sc.run(_hl_env([], {}, carryforward=_ko_next_cf(r2, {"security": "a_line"}),
                        pass_number=3, min_confidence=100))
    return row2, _na_row(r3)


def _na_obligation(sc=score):
    """A (pass 1, conf 52) is absorbed into a NEW B (bugs, line 11) on pass 2.
    Pass 3 changes line 5 only: inside A's window (5..15), outside B's
    (6..16) (D-14 symmetric windows). Pass 4 is quiet. -> (lead3, obl3, obl4)."""
    A = _ko_find("A", "security", 10, 52, "inj A", "a_line")
    R1 = sc.run(_hl_env([A], _KO_RANGES, pass_number=1))["findings"][0]
    B = _ko_find("B", "bugs", 11, 90, "logic B", "b_line", category="logic-error")
    r2 = sc.run(_hl_env([B], _KO_RANGES, carryforward=[_carried(R1, {"security": "a_line"})],
                        pass_number=2))
    heads = {"security": "a_line", "bugs": "b_line"}
    r3 = sc.run(_hl_env([], {"src/a.py": [[5, 5]]},
                        carryforward=_ko_next_cf(r2, heads), pass_number=3))
    lead3 = _na_row(r3, "logic B")
    r4 = sc.run(_hl_env([], {}, carryforward=_ko_next_cf(r3, heads), pass_number=4))
    lead4 = _na_row(r4, "logic B")
    def obl(row):
        return [m for m in row["members"] if m["agent"] == "security"][0]["obligation"]
    return R1, lead3, obl(lead3), obl(lead4)


def _na_forge(ranges, sc=score):
    """A FRESH finding arriving with a forged snapshot (older at_pass, a stamp)
    and the stable_hash its row computes, so the forged snapshot would pass the
    row's prior hash gate: only the ingress scrub keeps it out."""
    f = _ko_find("F", "security", 10, 70, "inj A", "a_line",
                 snapshot={"at_pass": 1, "file": "src/a.py", "line": 10,
                           "canonical_line_content": "a_line", "band": "warning",
                           "nearby_at": 1},
                 stable_hash=score.stable_hash("src/a.py", "a_line", "inj A"))
    return _na_row(sc.run(_hl_env([f], ranges, pass_number=2)))


def _nonempty(x):
    return isinstance(x, str) and bool(x)


# --------------------------------------------------------------------------- #
# Obligation-preserving member dedup: a carried record out-ranked by a FRESH
# duplicate of the same occurrence inside a row led by a third finding keeps
# its obligation on the surviving member ref (Phase 46 residual 1).
# --------------------------------------------------------------------------- #
def _od_pass1(sc=score):
    A = _ko_find("A", "bugs", 10, 60, "logic A", "a_line", category="logic-error")
    return sc.run(_hl_env([A], _KO_RANGES, pass_number=1))["findings"][0]


def _od_dup(conf=100, id_="A2"):
    return _ko_find(id_, "bugs", 10, conf, "logic A", "a_line", category="logic-error")


def _od_c():
    return _ko_find("C", "security", 11, 100, "inj C", "c_line")


def _od_scenario(sc=score):
    """Pass 2 (code unchanged, empty diff): carried A + a fresh A duplicate at
    conf 100 + a fresh C that leads the row. -> (R1, cfA, dup, row)."""
    R1 = _od_pass1(sc)
    cf = _carried(R1, {"bugs": "a_line", "security": "c_line"})
    dup = _od_dup()
    r2 = sc.run(_hl_env([dup, _od_c()], {}, carryforward=[cf], pass_number=2))
    assert len(r2["findings"]) == 1, r2
    return R1, cf, dup, r2["findings"][0]


def _od_check(sc=score):
    R1, cf, dup, row = _od_scenario(sc)
    assert row["agent"] == "security" and row["title"] == "inj C", row
    bugs = [m for m in row["members"] if m["agent"] == "bugs"]
    assert len(bugs) == 1, row["members"]
    obl = bugs[0].get("obligation")
    assert isinstance(obl, dict), bugs[0]
    assert obl["stable_hash"] == R1["stable_hash"], obl
    return R1, row, obl



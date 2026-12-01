"""Decision-continuity scenarios across passes: line shifts, nearby edits,
severity direction, regrouping, split passes, same-lane re-reports, pooled
evidence, stale and deferred decisions, the reproduction pins and the
end-to-end and mutant checks that run them.

Split out of test_decision_continuity.py so no plugin file exceeds the 256 KiB
size at which the plugin directory review may hold a submission. The test
classes are moved unchanged; every helper, scenario, constant and base class
they use stays in test_decision_continuity.py and is imported from there by
name, so TITLE_B and TITLE_C carry their final bindings as before. Classes
that patch their own module stay in the host.
"""

import json
import os
import sys
import unittest
from unittest import mock

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import carry_state  # noqa: E402
import score  # noqa: E402
import test_nv_render  # noqa: E402
from test_carry_state import e2e_gate  # noqa: E402
from test_decision_continuity import (  # noqa: E402  (helpers stay in the host)
    COMPLIANCE_CONF,
    F,
    INSERTED,
    KEPT_OPEN_CONF,
    REASON,
    REHASH_CONF,
    REPRO_59,
    STABLE_CONF,
    TITLE_A,
    TITLE_B,
    TITLE_C,
    TITLE_D,
    _Base,
    _gained,
    _two_copy_lines,
    absorbed_split_scenario,
    arrival_order_scenario,
    base_file,
    card_row,
    card_rows,
    card_text_compact,
    card_text_full,
    covered_scope_scenario,
    cr01_scenario,
    cr01_three_copies_scenario,
    cr02_scenario,
    cr04_scenario,
    cross_lane_same_hash_scenario,
    decide_on,
    deferred_covered_lines,
    deferred_covered_sub_threshold_scenario,
    deletion_hunk_ranges,
    e2e_pass2,
    edited_carried_lead_scenario,
    edited_kept_open_scenario,
    edited_lead_member_scenario,
    far_twin_scenario,
    foreign_copy_scenario,
    fresh,
    joined_scenario,
    low_entropy_split_scenario,
    min_conf_twin_scenario,
    new_lane_scenario,
    owed_quiet_rereport_scenario,
    pass1,
    plain_rereport_scenario,
    pooled_prior_scenario,
    record_of,
    row_of,
    run_pass,
    shift_band,
    split_scenario,
    target_decided,
)


class TestLineShift(_Base):
    """D-01, DECN-02: a pure line shift above a decided finding keeps the
    decision; the decision follows the code."""

    def _shift(self, conf, rereport=False, decided=None):
        L0 = base_file()
        s1, hA = pass1(L0, conf=conf)
        L1 = INSERTED + L0
        finds = ([fresh("bugs", 13, L1, TITLE_A, conf=conf)]
                 if rereport else [])
        dec = target_decided(s1) if decided is None else decided
        s2, _ = run_pass(s1, L1, finds, 2, {F: [[1, 3]]}, decided=dec)
        return L1, s1, s2, hA

    def test_r1a_shift_above_threshold_keeps_decision_and_hash(self):
        _, s1, s2, hA = self._shift(REHASH_CONF)
        self._assert_band(s1, hA, "warning")
        rec = self._current(s2, hA)  # today: re-hashed, decision orphaned
        self.assertEqual(rec["line"], 13)
        self.assertEqual(rec["stable_hash"], hA)
        self.assertEqual(carry_state.decision_state(rec, s2), "current")
        self.assertEqual(e2e_gate(s2, {}), "write")
        self.assertNotIn(hA, [r["stable_hash"] for r in card_rows(s2)])
        self._assert_band(s2, hA, "warning")

    def test_r1b_shift_sub_threshold_keeps_decision(self):
        _, s1, s2, hA = self._shift(KEPT_OPEN_CONF)
        self._assert_band(s1, hA, "medium")
        rec = self._current(s2, hA)
        self.assertIn("kept_open", row_of(s2, hA))
        self.assertEqual(carry_state.decision_state(rec, s2), "current")
        self.assertIsNone(carry_state.stale_cause(rec, s2))
        self._assert_band(s2, hA, "medium")

    def test_r1c_shift_with_rereport_is_one_decided_row(self):
        _, s1, s2, hA = self._shift(REHASH_CONF, rereport=True)
        self._assert_band(s1, hA, "warning")
        recs = carry_state.open_findings(s2)
        at13 = [r for r in recs if (r.get("file"), r.get("line")) == (F, 13)]
        self.assertEqual(len(at13), 1, at13)
        self.assertEqual(at13[0]["stable_hash"], hA)
        self.assertEqual(carry_state.decision_state(at13[0], s2), "current")
        phantoms = [f["stable_hash"][:8] for f in s2["passes"][-1]["findings"]
                    if f.get("line") == 10]
        self.assertEqual(phantoms, [], "phantom row at the stored line")
        self._assert_band(s2, hA, "warning")

    def test_without_decided_hashes_the_decision_is_lost_so_binding_must_not_degrade(
            self):
        """Without `$DECIDED_HASHES` (no relocation of decided records) the
        same inputs still lose the decision: the stored-line read re-hashes
        the row onto whatever code now sits at line 10. This is why
        05-state.md halts when the `decided` read fails instead of binding an
        empty list."""
        # Retired as a repro pin in 57-07; kept as the rationale for the fail-closed binding (57-05).
        L1, s1, s2, hA = self._shift(REHASH_CONF, decided=frozenset())
        self._assert_band(s1, hA, "warning")
        self.assertIn(hA, target_decided(s1))
        rec = record_of(s2, hA)
        self.assertTrue(rec is None
                        or carry_state.decision_state(rec, s2) != "current")
        phantom = score.stable_hash(F, L1[9], TITLE_A)
        self.assertNotEqual(phantom, hA)
        self._assert_band(s2, phantom, "medium")


class TestNearbyEdit(_Base):
    """D-02, D-14, DECN-03: an edit to the pinned line's window (the line and
    the 5 lines above or below it, shared with the independent re-check
    trigger) reopens a decided finding whose own line is unchanged."""

    def _edit(self, at, n=2, base=None, state=None, h=None):
        L0 = base or base_file()
        if state is None:
            state, h = pass1(L0, conf=STABLE_CONF)
        L2 = list(L0)
        L2[at - 1] = "line_%02d = 'edited'" % at
        s2, _ = run_pass(state, L2, [], n, {F: [[at, at]]})
        return L2, state, s2, h

    def test_r2_edit_within_five_beneath_reopens(self):
        for offset in (1, 3, 5):
            with self.subTest(offset=offset):
                _, s1, s2, hA = self._edit(10 + offset)
                self._assert_band(s1, hA, "warning")
                self._assert_band(s2, hA, "warning")
                rec = self._current(s2, hA)
                self.assertEqual(carry_state.decision_state(rec, s2), "stale")
                self.assertEqual(carry_state.stale_cause(rec, s2), "nearby")
                self.assertEqual(row_of(s2, hA)["snapshot"].get("nearby_at"),
                                 2)
                self.assertNotEqual(e2e_gate(s2, {}), "write")
                row = card_row(s2, hA)
                self.assertIsNotNone(row, "decided row not on the card")
                self.assertEqual((row["stale"] or {}).get("cause"), "nearby")

    def test_r2_edit_six_beneath_keeps(self):
        _, s1, s2, hA = self._edit(16)
        self._assert_band(s1, hA, "warning")
        self._assert_band(s2, hA, "warning")
        rec = self._current(s2, hA)
        self.assertEqual(carry_state.decision_state(rec, s2), "current")
        self.assertNotIn("nearby_at", row_of(s2, hA)["snapshot"])

    def test_r2_edit_within_five_above_reopens(self):
        """D-14: the window is symmetric, so an edit 1, 3 or 5 lines ABOVE
        the pinned line reopens exactly as one beneath it does."""
        for offset in (1, 3, 5):
            with self.subTest(offset=offset):
                _, s1, s2, hA = self._edit(10 - offset)
                self._assert_band(s1, hA, "warning")
                self._assert_band(s2, hA, "warning")
                rec = self._current(s2, hA)
                self.assertEqual(carry_state.decision_state(rec, s2), "stale")
                self.assertEqual(carry_state.stale_cause(rec, s2), "nearby")
                self.assertEqual(row_of(s2, hA)["snapshot"].get("nearby_at"),
                                 2)
                self.assertNotEqual(e2e_gate(s2, {}), "write")
                row = card_row(s2, hA)
                self.assertIsNotNone(row, "decided row not on the card")
                self.assertEqual((row["stale"] or {}).get("cause"), "nearby")

    def test_r2_edit_six_above_keeps(self):
        _, s1, s2, hA = self._edit(4)
        self._assert_band(s1, hA, "warning")
        self._assert_band(s2, hA, "warning")
        rec = self._current(s2, hA)
        self.assertEqual(carry_state.decision_state(rec, s2), "current")
        self.assertNotIn("nearby_at", row_of(s2, hA)["snapshot"])

    def test_r8_guard_deleted_directly_above_reopens(self):
        """WR-02: the guard directly above a "guarded upstream" dismissal is
        deleted and nothing else changes. A deletion-only hunk has no new-side
        lines, so the changed range is the 30-collect-score.md mapping
        (`deletion_hunk_ranges`). Expected GREEN on the current scorer and
        state (the record relocates onto the deletion point, inside even the
        beneath-only window); what is red is the prose lock in
        test_nv_render.py, so this is a lock, not a reproduction. The
        `mapping dropped` subtest proves the fixture depends on the mapping."""
        L0 = base_file()
        s1, hA = pass1(L0, conf=STABLE_CONF)
        self.assertEqual(s1["decisions"][hA]["reason"], REASON)
        rec1 = self._current(s1, hA)
        self.assertEqual(rec1["line"], 10)
        self.assertEqual(carry_state.decision_state(rec1, s1), "current")
        L2 = list(L0)
        del L2[8]  # line 9, the guard directly above, deleted
        self.assertEqual(len(L2), len(L0) - 1)
        self.assertEqual(L2[8], L0[9])

        self._assert_band(s1, hA, "warning")
        s2, _ = run_pass(s1, L2, [], 2, deletion_hunk_ranges(F, 8),
                         decided=target_decided(s1))
        # The range's T + 1 end is the relocated flagged line itself, so the
        # scorer's changed-line scoring lifts the band (warning -> critical);
        # the nearby cause still outranks severity on the card.
        self._assert_band(s2, hA, "critical")
        rec = self._current(s2, hA)
        self.assertEqual(rec["stable_hash"], hA)
        self.assertEqual(rec["line"], 9)
        self.assertEqual(carry_state.decision_state(rec, s2), "stale")
        self.assertEqual(carry_state.stale_cause(rec, s2), "nearby")
        self.assertEqual(row_of(s2, hA)["snapshot"].get("nearby_at"), 2)
        self.assertNotEqual(e2e_gate(s2, {}), "write")
        self.assertIn(" — code next to it changed since your decision on "
                      "pass 1 (was: dismissed — false positive, guarded "
                      "upstream)", card_text_full(s2))

        with self.subTest("mapping dropped"):
            m2, _ = run_pass(s1, L2, [], 2, {F: []},
                             decided=target_decided(s1))
            self._assert_band(m2, hA, "warning")
            mrec = self._current(m2, hA)
            self.assertEqual(mrec["line"], 9)
            self.assertEqual(carry_state.decision_state(mrec, m2), "current")
            self.assertEqual(e2e_gate(m2, {}), "write")

    def test_nearby_at_carries_forward_on_quiet_pass(self):
        L2, s1, s2, hA = self._edit(11)
        self._assert_band(s1, hA, "warning")
        s2 = decide_on(s2, hA)
        s3, _ = run_pass(s2, L2, [], 3, {F: []})
        self._assert_band(s3, hA, "warning")
        rec = self._current(s3, hA)
        self.assertEqual(row_of(s3, hA)["snapshot"].get("nearby_at"), 2)
        self.assertEqual(carry_state.decision_state(rec, s3), "current")


class TestSeverityDirection(_Base):
    """D-05 refinement, D-06, D-07: a drop keeps the decision; a rise reopens
    only when a reviewer lane absent at decision time now reports it."""

    def test_r3b_band_drop_keeps_decision(self):
        for kind in ("dismiss", "defer"):
            with self.subTest(kind=kind):
                L0 = base_file()
                # conf 85 is capped at warning on pass 1 by the lone-lane
                # ceiling (critical needs a second opinion).
                s1, hA = pass1(L0, conf=85, kind=kind)
                self._assert_band(s1, hA, "warning")
                s2, _ = run_pass(s1, L0, [], 2, {F: []})
                self._assert_band(s2, hA, "warning")
                s2 = shift_band(s2, hA, -1)
                self._assert_band(s2, hA, "medium")
                rec = self._current(s2, hA)
                self.assertEqual(carry_state.decision_state(rec, s2),
                                 "current")

    def test_r3a_persistence_rise_without_new_lane_keeps(self):
        L0 = base_file()
        s1, hA = pass1(L0, conf=STABLE_CONF)
        self._assert_band(s1, hA, "warning")
        s2, _ = run_pass(s1, L0, [], 2, {F: []})
        # Observed: on these band-stable inputs the band does NOT rise
        # (warning -> warning), so the rise is forced on the persisted row
        # with its attribution unchanged, exercising the rule itself.
        self._assert_band(s2, hA, "warning")
        s2 = shift_band(s2, hA, +1)
        self._assert_band(s2, hA, "critical")
        rec = self._current(s2, hA)
        self.assertEqual(rec["attribution"], ["bugs"])
        self.assertEqual(carry_state.decision_state(rec, s2), "current")
        self.assertEqual(_gained(rec, s2), [])

    def test_r3a_rise_with_new_lane_reopens_and_names_it(self):
        s1, s2, hA = new_lane_scenario()
        self._assert_band(s1, hA, "warning")
        self._assert_band(s2, hA, "critical")
        rec = self._current(s2, hA)
        self.assertIn("security", rec["attribution"])
        self.assertEqual(carry_state.decision_state(rec, s2), "stale")
        self.assertEqual(carry_state.stale_cause(rec, s2), "severity")
        self.assertEqual(_gained(rec, s2), ["security"])
        row = card_row(s2, hA)
        self.assertIsNotNone(row)
        self.assertEqual((row["stale"] or {}).get("gained"), ["security"])

    def test_r3_decision_record_saves_attribution(self):
        L0 = base_file()
        s1, hA = pass1(L0, conf=STABLE_CONF)
        self._assert_band(s1, hA, "warning")
        s2, _ = run_pass(s1, L0, [], 2, {F: []})
        self._assert_band(s2, hA, "warning")
        self.assertEqual(s1["decisions"][hA].get("attribution"), ["bugs"])


class TestRegrouping(_Base):
    """D-08 (with the owner's 2026-10-26 refinement: a newcomer concern from
    an uncovered lane reopens the WHOLE decided row once, with the D-10
    note), D-09; DECN-02/03."""

    def test_r4_new_weaker_concern_on_decided_row_is_asked(self):
        s1, s2, hA = joined_scenario()
        self._assert_band(s1, hA, "warning")
        self._assert_band(s2, hA, "warning")
        row = row_of(s2, hA)
        b_members = [m for m in row["members"]
                     if (m["agent"], m["title"]) == ("security", TITLE_B)]
        # The fixture holds what it claims: B was absorbed into A's row as a
        # member with no obligation of its own (not a record today).
        self.assertEqual(len(b_members), 1, row["members"])
        self.assertNotIn("obligation", b_members[0])
        rec = self._current(s2, hA)
        self.assertEqual(carry_state.decision_state(rec, s2), "stale")
        self.assertEqual(carry_state.stale_cause(rec, s2), "joined")
        counts = carry_state.finalize_counts(s2, {})
        self.assertGreater(counts["outstanding_cw"]
                           + counts["unacknowledged_medium"]
                           + counts["undecided_nv"], 0)
        self.assertNotEqual(e2e_gate(s2, {}), "write")
        crow = card_row(s2, hA)
        self.assertIsNotNone(crow, "decided row not on the card")
        self.assertEqual((crow["stale"] or {}).get("cause"), "joined")

    def test_r4_covers_frozen_at_decision_time(self):
        s1, s2, hA = joined_scenario()
        self._assert_band(s1, hA, "warning")
        want = [{"agent": "bugs", "file": F, "title": TITLE_A,
                 "code": base_file()[9], "band": "warning",
                 "lanes": ["bugs"]}]
        self.assertEqual(s1["decisions"][hA].get("covers"), want)
        # Frozen: only a new record-decisions write may extend it.
        self.assertEqual(s2["decisions"][hA].get("covers"), want)

    def test_r5_fresh_duplicate_outranking_decided_record_keeps_its_obligation(
            self):
        L0 = base_file()
        s1, hA = pass1(L0, conf=60)
        self._assert_band(s1, hA, "medium")
        dup = fresh("bugs", 10, L0, TITLE_A, conf=100)
        c = fresh("security", 11, L0, TITLE_C, conf=100,
                  category="injection")
        # The code is unchanged (L0 on both passes), so pass 2's incremental
        # diff is empty: a change inside A's window (line 10 and the 5 beneath)
        # would rightly re-ask A (D-02, TestNearbyEdit) and confound this test.
        s2, r2 = run_pass(s1, L0, [dup, c], 2, {F: []})
        hC = score.stable_hash(F, L0[10], TITLE_C)
        # The fixture holds what it claims: C leads the group, and the fresh
        # duplicate shares the carried A's occurrence identity (so dedup meets
        # the carried record).
        self.assertEqual(r2["findings"][0]["stable_hash"], hC)
        self._assert_band(s2, hC, "warning")
        a_carried = dict(row_of(s1, hA), canonical_line_content=L0[9])
        self.assertEqual(score._finding_identity(dup),
                         score._finding_identity(a_carried))
        rec = self._current(s2, hA)  # today: obligation dropped by dedup
        self.assertEqual(carry_state.decision_state(rec, s2), "current")
        c_rec = self._current(s2, hC)
        self.assertIsNone(carry_state.decision_state(c_rec, s2))
        shown = [r["stable_hash"] for r in card_rows(s2)]
        self.assertIn(hC, shown)
        self.assertNotIn(hA, shown)

    def test_r6_split_member_inherits_decision(self):
        _, s1, s2, r2, hB, hA = split_scenario()
        row1 = s1["passes"][-1]["findings"]
        self.assertEqual(len(row1), 1)
        self.assertEqual(row1[0]["agent"], "security")
        a_members = [m for m in row1[0]["members"] if m["agent"] == "bugs"]
        self.assertEqual(len(a_members), 1)
        self.assertNotIn("obligation", a_members[0])
        self._assert_band(s1, hB, "warning")
        self.assertIn(hB, [x.get("stable_hash") for x in r2.get("resolved", [])])
        self.assertIsNone(record_of(s2, hB))
        self._assert_band(s2, hA, "warning")
        rec = self._current(s2, hA)
        self.assertIsNone(rec.get("absorbed_into"))
        self.assertEqual(carry_state.decision_state(rec, s2), "current")
        self.assertIsNone(carry_state.stale_cause(rec, s2))
        self.assertEqual(e2e_gate(s2, {}), "write")
        self.assertNotIn(hA, [r["stable_hash"] for r in card_rows(s2)])
        covering = getattr(carry_state, "covering_decision",
                           lambda r, s: None)(rec, s2)
        self.assertEqual(covering, (hB, s2["decisions"][hB]))

    def test_r6_split_member_whose_code_changed_is_asked(self):
        """Fail toward asking: a covered member whose own line changed is a
        different finding and is asked (green today; must stay green)."""
        L1, s1, s2, r2, hB, hA2 = split_scenario(edit_a=True)
        self._assert_band(s1, hB, "warning")
        self.assertNotEqual(hA2, score.stable_hash(F, base_file()[9], TITLE_A))
        rec = self._current(s2, hA2)
        self.assertIsNone(carry_state.decision_state(rec, s2))
        self.assertIn(hA2, [r["stable_hash"] for r in card_rows(s2)])

    def test_covers_cannot_be_injected_by_payload(self):
        """T-57-01: the decisions payload key set is exact, so a payload can
        never write `covers` (green today; must stay green)."""
        L0 = base_file()
        s1, hA = pass1(L0, conf=STABLE_CONF)
        self._assert_band(s1, hA, "warning")
        for extra in ({"covers": []}, {"attribution": ["security"]},
                      {"lanes": ["security"]}):
            with self.subTest(extra=sorted(extra)):
                entry = dict({"stable_hash": hA, "decision": "dismiss",
                              "reason": "x"}, **extra)
                self.assertIsNone(carry_state.record_decisions(
                    s1, {"at_pass": 1, "decisions": [entry]}))


class TestSplitPassNearby(_Base):
    """D-17 (57-VERIFICATION.md gap 1, 57-REVIEW-GAPS.md CR-01): when a
    covered or absorbed finding splits into its own row on the pass whose
    in-window edit caused the split, the new row is re-asked once with "code
    next to it changed"; a re-ask already owed before the split survives it.

    Expected on the unfixed scorer: s1, s2 and s3 fail at the split row's
    missing `nearby_at` stamp (score._snapshot_for stamps only a row that
    already holds a dict snapshot, and a split survivor has none). s4 is the
    negative and stays green: a fresh lead over a carried member is never
    stamped."""

    def test_s1_inherited_member_split_by_nearby_fix_is_reasked(self):
        _, s1, s2, r2, hB, hA = split_scenario(real_diff=True)
        rec = self._current(s2, hA)
        self.assertEqual(rec["snapshot"].get("nearby_at"), 2,
                         "split row snapshot has no nearby_at: %r"
                         % rec["snapshot"])
        self.assertEqual(rec["snapshot"]["at_pass"], 2)
        # Fixture self-check: the causing edit is inside A's D-14 window.
        self.assertTrue(score._nearby_changed(rec, {F: [[12, 12]]}))
        self.assertEqual(carry_state.decision_state(rec, s2), "stale")
        self.assertEqual(carry_state.stale_cause(rec, s2), "nearby")
        self.assertEqual(carry_state.covering_decision(rec, s2),
                         (hB, s2["decisions"][hB]))
        self.assertIn(hA, carry_state.finalize_counts(
            s2, {})["outstanding_cw_hashes"])
        self.assertNotEqual(e2e_gate(s2, {}), "write")
        crow = card_row(s2, hA)
        self.assertIsNotNone(crow, "re-asked split row not on the card")
        self.assertEqual((crow["stale"] or {}).get("cause"), "nearby")

    def test_s2_own_decision_absorbed_then_split_by_nearby_fix_is_reasked(
            self):
        s1, s2, s3, r3, hA, hB = absorbed_split_scenario()
        # Pass 2 holds what the fixture claims: A rides absorbed, current.
        absorbed = self._current(s2, hA)
        self.assertEqual(absorbed.get("absorbed_into"), hB)
        self.assertEqual(carry_state.decision_state(absorbed, s2), "current")
        rec = self._current(s3, hA)
        self.assertEqual(rec["snapshot"].get("nearby_at"), 3,
                         "split row snapshot has no nearby_at: %r"
                         % rec["snapshot"])
        self.assertIsNone(rec.get("absorbed_into"))
        self.assertEqual(carry_state.decision_state(rec, s3), "stale")
        self.assertEqual(carry_state.stale_cause(rec, s3), "nearby")
        self.assertIn(hA, carry_state.finalize_counts(
            s3, {})["outstanding_cw_hashes"])
        self.assertNotEqual(e2e_gate(s3, {}), "write")

    def test_s3_owed_stamp_survives_the_split(self):
        s1, s2, s3, r3, hA, hB = absorbed_split_scenario(
            owed_before_split=True)
        absorbed = self._current(s2, hA)
        self.assertEqual(absorbed["snapshot"].get("nearby_at"), 2)
        self.assertEqual(carry_state.decision_state(absorbed, s2), "stale")
        rec = self._current(s3, hA)
        self.assertEqual(rec["snapshot"].get("nearby_at"), 2,
                         "owed nearby_at lost at the split: %r"
                         % rec["snapshot"])
        self.assertIsNone(rec.get("absorbed_into"))
        self.assertEqual(carry_state.decision_state(rec, s3), "stale")
        self.assertEqual(carry_state.stale_cause(rec, s3), "nearby")
        self.assertIn(hA, carry_state.finalize_counts(
            s3, {})["outstanding_cw_hashes"])

    def test_s4_fresh_lead_over_a_carried_member_is_not_stamped(self):
        s1, s2, s3, r3, hA, hB = absorbed_split_scenario(
            owed_before_split=True)
        self.assertNotIn("nearby_at", row_of(s2, hB)["snapshot"])
        self.assertEqual(record_of(s2, hA)["snapshot"]["nearby_at"], 2)


class TestSameLaneRereport(_Base):
    """57-VERIFICATION.md re-verification 2 gap 1; 57-REVIEW-GAPS2.md CR-01
    and SA-01: a decided finding's OWN lane reports it again at a score that
    beats the carried copy (+15 persisted bonus), so the fresh copy leads the
    row. An edit next to the finding (D-02 / D-14), or a re-ask already owed,
    must still re-ask it: a same-lane re-report has no exemption (D-17).

    Root cause: the scorer reads carried-ness and the prior snapshot from the
    row's lead record only, and the carried twin sharing the fresh lead's
    occurrence identity is deduped away before its evidence is read.

    Expected on the unfixed scorer: a, a2, b, c and d fail at the row's
    missing `nearby_at`; the control (the carried copy still leads at conf
    75) is green and must stay green."""

    def _assert_reasked(self, state, hA, nearby_at):
        """The re-ask contract on the real chain, snapshot in every message."""
        rec = self._current(state, hA)
        snap = rec["snapshot"]
        self.assertEqual(snap.get("nearby_at"), nearby_at,
                         "re-reported row snapshot has no nearby_at: %r"
                         % snap)
        self.assertEqual(carry_state.decision_state(rec, state), "stale",
                         "snapshot %r" % snap)
        self.assertEqual(carry_state.stale_cause(rec, state), "nearby",
                         "snapshot %r" % snap)
        self.assertIn(hA, carry_state.finalize_counts(
            state, {})["outstanding_cw_hashes"], "snapshot %r" % snap)
        self.assertNotEqual(e2e_gate(state, {}), "write",
                            "snapshot %r" % snap)
        crow = card_row(state, hA)
        self.assertIsNotNone(crow, "re-asked row not on the card")
        self.assertEqual((crow["stale"] or {}).get("cause"), "nearby",
                         "snapshot %r" % snap)
        return rec

    def _assert_plain_led_by_fresh(self, s2, hA):
        row = row_of(s2, hA)
        self.assertIsNotNone(row, "no row for %s" % hA[:8])
        # Fixture self-check: the fresh same-lane copy leads, and the carried
        # twin was deduped into the lead's own member ref.
        self.assertEqual(row["status"], "new", row["snapshot"])
        self.assertEqual(row["agent"], "bugs")
        self.assertEqual(len(row["members"]), 1, row["members"])
        return row

    def test_a_plain_row_rereported_by_own_lane_at_conf_100(self):
        _, s2, hA = plain_rereport_scenario(100, "warning")
        self._assert_plain_led_by_fresh(s2, hA)
        self._assert_band(s2, hA, "warning")
        rec = self._assert_reasked(s2, hA, 2)
        self.assertEqual(rec["snapshot"]["at_pass"], 2, rec["snapshot"])

    def test_a2_plain_row_rereported_by_own_lane_at_higher_band(self):
        """The re-report also lifts the band to critical. A same-lane rise is
        not lane-backed (D-05) and nearby out-ranks severity in stale_cause,
        so the cause is still "code next to it changed"."""
        _, s2, hA = plain_rereport_scenario(100, "critical")
        self._assert_plain_led_by_fresh(s2, hA)
        self._assert_band(s2, hA, "critical")
        rec = self._assert_reasked(s2, hA, 2)
        self.assertEqual(rec["snapshot"]["at_pass"], 2, rec["snapshot"])

    def test_b_inherited_split_led_by_own_lane_rereport(self):
        _, s1, s2, r2, hB, hA = split_scenario(real_diff=True,
                                               rereport=(100, "warning"))
        row = row_of(s2, hA)
        self.assertIsNotNone(row, "no split row for %s" % hA[:8])
        self.assertEqual(row["status"], "new", row["snapshot"])
        self.assertIsNone(record_of(s2, hB))
        rec = self._assert_reasked(s2, hA, 2)
        self.assertEqual(carry_state.covering_decision(rec, s2),
                         (hB, s2["decisions"][hB]))

    def test_c_own_decision_absorbed_split_led_by_own_lane_rereport(self):
        s1, s2, s3, r3, hA, hB = absorbed_split_scenario(
            rereport=(100, "warning"))
        # Pass 2 holds what the fixture claims: A rides absorbed, current.
        absorbed = self._current(s2, hA)
        self.assertEqual(absorbed.get("absorbed_into"), hB)
        self.assertEqual(carry_state.decision_state(absorbed, s2), "current")
        row = row_of(s3, hA)
        self.assertIsNotNone(row, "no split row for %s" % hA[:8])
        self.assertEqual(row["status"], "new", row["snapshot"])
        rec = self._current(s3, hA)
        self.assertEqual(rec["snapshot"].get("nearby_at"), 3,
                         "re-reported split row snapshot has no nearby_at: %r"
                         % rec["snapshot"])
        self.assertIsNone(rec.get("absorbed_into"))
        self._assert_reasked(s3, hA, 3)

    def test_d_owed_stamp_survives_own_lane_rereport_on_quiet_pass(self):
        _, s2, s3, hA = owed_quiet_rereport_scenario(100, "warning")
        owed = self._current(s2, hA)
        self.assertEqual(owed["snapshot"].get("nearby_at"), 2)
        self.assertEqual(carry_state.stale_cause(owed, s2), "nearby")
        row = row_of(s3, hA)
        self.assertIsNotNone(row, "no row for %s" % hA[:8])
        self.assertEqual(row["status"], "new", row["snapshot"])
        self._assert_band(s3, hA, "warning")
        rec = self._assert_reasked(s3, hA, 2)
        # Band and canonical are unchanged, so the prior is kept, not
        # refreshed.
        self.assertEqual(rec["snapshot"]["at_pass"], 2, rec["snapshot"])

    def test_control_carried_copy_leads_at_conf_75(self):
        _, s2, hA = plain_rereport_scenario(STABLE_CONF, "warning")
        row = row_of(s2, hA)
        self.assertIsNotNone(row, "no row for %s" % hA[:8])
        self.assertEqual(row["status"], "persisted", row["snapshot"])
        self._assert_reasked(s2, hA, 2)


class TestWr01Guards(_Base):
    """57-REVIEW-GAPS2.md WR-01: the two guards in the touched region that had
    no real-chain fixture. w1 locks the `needs-recheck` arm of
    score._CARRIED_STATUSES; w2 locks the hash equality on the prior seed."""

    def test_w1_needs_recheck_split_row_keeps_its_hash_and_is_stamped(self):
        s1, s2, hA, hB = low_entropy_split_scenario()
        row = row_of(s2, hA)
        self.assertIsNotNone(row, "no split row for %s" % hA[:8])
        snap = row.get("snapshot")
        # Fixture self-checks: the widened compare flipped the status, the
        # `}`-keyed hash is unchanged.
        self.assertEqual(row["status"], "needs-recheck", snap)
        self.assertEqual(row["stable_hash"], score.stable_hash(F, "}", TITLE_A))
        rec = self._current(s2, hA)
        self.assertEqual(rec["snapshot"].get("nearby_at"), 2,
                         "needs-recheck split row not stamped: %r"
                         % rec["snapshot"])
        self.assertEqual(carry_state.decision_state(rec, s2), "stale",
                         "snapshot %r" % rec["snapshot"])
        self.assertEqual(carry_state.stale_cause(rec, s2), "nearby",
                         "snapshot %r" % rec["snapshot"])
        self.assertIsNotNone(carry_state.covering_decision(rec, s2))
        self.assertIn(hA, carry_state.finalize_counts(
            s2, {})["outstanding_cw_hashes"])
        self.assertNotEqual(e2e_gate(s2, {}), "write")

    def test_w2_edited_lead_member_does_not_inherit_the_old_stamp(self):
        s2, s3, hA, hA2 = edited_lead_member_scenario()
        # Fixture self-check: the old record owed a re-ask before the edit.
        self.assertEqual(record_of(s2, hA)["snapshot"].get("nearby_at"), 2,
                         record_of(s2, hA)["snapshot"])
        self.assertNotEqual(hA, hA2)
        row = row_of(s3, hA2)
        self.assertIsNotNone(row, "no row for the edited finding %s" % hA2[:8])
        snap = row["snapshot"]
        self.assertNotIn("kept_open", row, snap)
        self.assertEqual(snap["at_pass"], 3, snap)
        self.assertNotIn("nearby_at", snap,
                         "edited finding inherited a foreign stamp: %r" % snap)
        self.assertIsNone(carry_state.decision_state(record_of(s3, hA2), s3),
                          snap)


class TestPooledEvidence(_Base):
    """57-REVIEW-GAPS3.md CR-01 / CR-02 and D-19: every carried record of an
    identity is pooled BEFORE any filter; nearby is judged at every copy's
    line; the lead is deterministic by line.

    Expected on the unfixed scorer: p1 (conf 100), p2 (both orders), p3
    (min_confidence 80) and p4 fail; the controls (q1, q3) pass."""

    def _assert_reasked(self, state, hA, nearby_at=2):
        rec = self._current(state, hA)
        snap = rec["snapshot"]
        self.assertEqual(snap.get("nearby_at"), nearby_at,
                         "row snapshot has no owed nearby_at: %r" % snap)
        self.assertEqual(carry_state.decision_state(rec, state), "stale",
                         "snapshot %r" % snap)
        self.assertEqual(carry_state.stale_cause(rec, state), "nearby",
                         "snapshot %r" % snap)
        self.assertIn(hA, carry_state.finalize_counts(
            state, {})["outstanding_cw_hashes"], "snapshot %r" % snap)
        self.assertNotEqual(e2e_gate(state, {}), "write",
                            "snapshot %r" % snap)
        return rec

    def test_p1_cross_lane_same_hash_other_line_nearby_reasks(self):
        s2, _, hA = cross_lane_same_hash_scenario(100)
        row = row_of(s2, hA)
        self.assertIsNotNone(row, "no row for %s" % hA[:8])
        snap = row.get("snapshot")
        # Self-check: the fresh security copy leads at the other line.
        self.assertEqual(row["agent"], "security", snap)
        self.assertEqual(row["line"], 10, snap)
        self._assert_reasked(s2, hA)
        crow = card_row(s2, hA)
        self.assertIsNotNone(crow, "re-asked row not on the card")
        self.assertEqual((crow["stale"] or {}).get("cause"), "nearby",
                         "snapshot %r" % snap)

    def test_q1_control_carried_copy_leads(self):
        s2, _, hA = cross_lane_same_hash_scenario(60)
        row = row_of(s2, hA)
        self.assertIsNotNone(row, "no row for %s" % hA[:8])
        snap = row.get("snapshot")
        self.assertEqual(row["agent"], "bugs", snap)
        self.assertEqual(row["line"], 12, snap)
        self._assert_reasked(s2, hA)

    def test_p2_same_lane_arrival_order_does_not_pick_the_outcome(self):
        for order in ([10, 12], [12, 10]):
            with self.subTest(order=order):
                s2, _, hA = arrival_order_scenario(order)
                row = row_of(s2, hA)
                self.assertIsNotNone(row, "no row for %s" % hA[:8])
                snap = row.get("snapshot")
                # The lead is chosen by line, never by arrival order.
                self.assertEqual(row["line"], 10,
                                 "lead depends on arrival order %r; row %r"
                                 % (order, snap))
                self._assert_reasked(s2, hA)

    def test_p3_min_confidence_dropped_twin_keeps_the_reask(self):
        s2, r2, hA = min_conf_twin_scenario(80, 95)
        # Self-check: the carried twin was dropped before grouping.
        self.assertIn("below-min-confidence",
                      [f.get("reason") for f in r2["filtered"]],
                      r2["filtered"])
        row = row_of(s2, hA)
        self.assertIsNotNone(row, "no row for %s" % hA[:8])
        self.assertEqual(row["status"], "new", row.get("snapshot"))
        self._assert_reasked(s2, hA)

    def test_q3_controls_scored_twin_and_no_rereport(self):
        s2, _, hA = min_conf_twin_scenario(None, 95)
        row = row_of(s2, hA)
        self.assertIsNotNone(row, "no row for %s" % hA[:8])
        self.assertEqual(row["status"], "new", row.get("snapshot"))
        self._assert_reasked(s2, hA)
        s2, _, hA = min_conf_twin_scenario(80, None)
        row = row_of(s2, hA)
        self.assertIsNotNone(row, "no row for %s" % hA[:8])
        self.assertIn("kept_open", row, row.get("snapshot"))
        self._assert_reasked(s2, hA)

    def test_p4_far_twin_new_copy_is_not_evidence(self):
        """D-21 / D-01: a NEW identical copy is not new evidence on the pass it
        is first raised. The line-30 copy arrives fresh at pass 2 with a diff
        beside it; the change it is raised on is the code it is about, not a
        change since the decision, so the decided identity stays current at
        pass 2 and at the quiet pass 3. (The previous expectation here, a
        pass-2 stamp from the fresh copy, was round-4 CR-03 — an over-ask,
        not a defect.) Accepted residual (D-02): once the copy is carried
        (pass 3+), a later edit beside it re-asks."""
        s2, r2, s3, hA = far_twin_scenario()
        rows2 = sorted((f for f in r2["findings"] if f["stable_hash"] == hA),
                       key=lambda f: f["line"])
        # Pass-2 self-checks: two rows of one identity, nothing filtered.
        self.assertEqual([(f["line"], f["status"]) for f in rows2],
                         [(10, "persisted"), (30, "new")],
                         [f.get("snapshot") for f in rows2])
        self.assertEqual(r2["filtered"], [])
        self.assertNotIn("nearby_at", rows2[1]["snapshot"],
                         "fresh line-30 copy stamped: %r" % rows2[1]["snapshot"])
        for s in (s2, s3):
            rec = self._current(s, hA)
            self.assertEqual(carry_state.decision_state(rec, s), "current",
                             rec["snapshot"])
            self.assertEqual(e2e_gate(s, {}), "write", rec["snapshot"])


class TestStaleDecisions59(_Base):
    """57-REVIEW-GAPS4.md CR-01 (edit beside the second kept-open copy, and
    its multi-pass variant where the second copy is lost from tracking after
    a quiet pass), CR-02 (edit beside the second member sidecar) and CR-04
    (a removed guard beside a covered member): a change inside the D-14
    window of ANY copy or covered finding of a decided identity re-asks it;
    a change outside every window keeps it (STALE-04).

    Expected on the unfixed scorer: test_cr01_*, test_cr02_edit_* and
    test_cr04_* fail; the test_c59_* controls pass. test_cr02_pooled_* and
    the test_g59_/k59_/l59_/m59_/n59_ fixtures lock the producer-side pooling
    guards (each has a mutant in TestPhase57Mutants)."""

    def _assert_reasked(self, state, hA, nearby_at):
        rec = self._current(state, hA)
        snap = rec["snapshot"]
        self.assertEqual(snap.get("nearby_at"), nearby_at,
                         "row snapshot has no owed nearby_at: %r" % snap)
        self.assertEqual(carry_state.decision_state(rec, state), "stale",
                         "snapshot %r" % snap)
        self.assertEqual(carry_state.stale_cause(rec, state), "nearby",
                         "snapshot %r" % snap)
        # The re-ask lands in the gate list of the record's own band: the
        # CR-01 copies score medium (conf 60), the CR-04 row is critical.
        key = ("unacknowledged_medium_hashes" if rec.get("band") == "medium"
               else "outstanding_cw_hashes")
        self.assertIn(hA, carry_state.finalize_counts(state, {})[key],
                      "snapshot %r" % snap)
        self.assertNotEqual(e2e_gate(state, {}), "write",
                            "snapshot %r" % snap)
        return rec

    def test_cr01_edit_beside_the_second_copy_reasks(self):
        s2, _, hA = cr01_scenario(33)
        self._assert_reasked(s2, hA, 2)

    def test_cr01_multipass_second_copy_stays_tracked(self):
        s3, _, hA = cr01_scenario(33, quiet_first=True)
        # Pass 2 was quiet: both copies of the decided identity stay tracked.
        rows2 = [f for f in s3["passes"][-2]["findings"]
                 if f.get("stable_hash") == hA]
        self.assertEqual(sorted(f["line"] for f in rows2), [10, 30],
                         "pass-2 kept-open rows %r"
                         % [(f["line"], f.get("kept_open")) for f in rows2])
        for f in rows2:
            self.assertIn("kept_open", f, f.get("snapshot"))
        self._assert_reasked(s3, hA, 3)

    def test_c59_cr01_edit_at_45_keeps_decision(self):
        s2, _, hA = cr01_scenario(45)
        rec = self._current(s2, hA)
        self.assertEqual(carry_state.decision_state(rec, s2), "current",
                         rec["snapshot"])
        self.assertEqual(e2e_gate(s2, {}), "write", rec["snapshot"])

    def test_cr02_edit_beside_the_second_sidecar_reasks(self):
        s2, _, hA = cr02_scenario(33)
        rec = self._current(s2, hA)
        snap = rec.get("snapshot")
        # The decision state itself, not only the gate: the gate is already
        # outstanding because the two injection rows are undecided.
        self.assertEqual(carry_state.decision_state(record_of(s2, hA), s2),
                         "stale", "record %r" % snap)
        self.assertEqual(carry_state.stale_cause(rec, s2), "nearby",
                         "record %r" % snap)
        self.assertIn(hA, carry_state.finalize_counts(
            s2, {})["outstanding_cw_hashes"], "record %r" % snap)
        # The representative is still the line-10 sidecar (rows first, array
        # order); only its nearby stamp comes from the line-30 copy.
        self.assertEqual((rec["line"], snap.get("line"), snap.get("nearby_at")),
                         (10, 10, 2), "record %r" % snap)

    def _sidecar_obligations(self, state, h):
        """{line: obligation} of the stored member sidecars with hash `h`."""
        return {m.get("line"): m["obligation"]
                for f in state["passes"][-1]["findings"]
                for m in f.get("members") or []
                if isinstance(m.get("obligation"), dict)
                and m["obligation"].get("stable_hash") == h}

    def test_cr02_redecision_after_merge_reads_current(self):
        """The single writer reads the merged view: re-deciding after the
        re-ask stores the latest stamp, so the decision reads current."""
        s2, _, hA = cr02_scenario(33)
        s2b = decide_on(s2, hA)
        self.assertEqual(s2b["decisions"][hA]["evidence"].get("nearby_at"), 2,
                         s2b["decisions"][hA])
        self.assertEqual(carry_state.decision_state(record_of(s2b, hA), s2b),
                         "current", record_of(s2b, hA)["snapshot"])
        self.assertNotIn(hA, carry_state.finalize_counts(
            s2b, {})["outstanding_cw_hashes"])

    def test_cr02_merge_does_not_mutate_state(self):
        """The merge works on copies: reading the state leaves every stored
        sidecar snapshot exactly as score.py wrote it."""
        s2, _, hA = cr02_scenario(33)
        before = json.dumps(s2, sort_keys=True)
        obls = self._sidecar_obligations(s2, hA)
        # Self-check: the line-10 copy is unstamped, the line-30 copy owes it.
        self.assertEqual(sorted(obls), [10, 30], obls)
        self.assertNotIn("nearby_at", obls[10]["snapshot"], obls[10])
        self.assertEqual(obls[30]["snapshot"].get("nearby_at"), 2, obls[30])
        carry_state.open_findings(s2)
        carry_state.finalize_counts(s2, {})
        carry_state.decision_state(record_of(s2, hA), s2)
        self.assertNotIn("nearby_at",
                         self._sidecar_obligations(s2, hA)[10]["snapshot"])
        self.assertEqual(json.dumps(s2, sort_keys=True), before)

    def test_cr02_pooled_prior_carries_the_latest_owed_stamp(self):
        s3, r3, hA = pooled_prior_scenario()
        rows = sorted((f for f in r3["findings"] if f["stable_hash"] == hA),
                      key=lambda f: f["line"])
        # Self-checks: both copies split out below threshold, kept open.
        self.assertEqual([(f["line"], f.get("kept_open")) for f in rows],
                         [(10, "sub-threshold"), (30, "sub-threshold")],
                         [f.get("snapshot") for f in rows])
        # The @10 copy's own obligation carries no stamp; the pooled prior
        # took the @30 sidecar's pass-2 stamp.
        self.assertEqual(rows[0]["snapshot"].get("nearby_at"), 2,
                         "line-10 row lost the owed stamp: %r"
                         % rows[0]["snapshot"])

    def test_g59_kept_open_copy_from_another_identity_lends_no_stamp(self):
        s2, s3, hA, hB = foreign_copy_scenario()
        # Self-check: hB owed a re-ask before its line was edited, hA did not.
        self.assertEqual(record_of(s2, hB)["snapshot"].get("nearby_at"), 2,
                         record_of(s2, hB)["snapshot"])
        self.assertNotIn("nearby_at", record_of(s2, hA)["snapshot"])
        row = [f for f in s3["passes"][-1]["findings"]
               if f.get("stable_hash") == hA and f.get("line") == 10]
        self.assertEqual(len(row), 1, s3["passes"][-1]["findings"])
        self.assertIn("kept_open", row[0], row[0].get("snapshot"))
        self.assertNotIn("nearby_at", row[0]["snapshot"],
                         "hA inherited hB's stamp: %r" % row[0]["snapshot"])
        rec = self._current(s3, hA)
        self.assertEqual(carry_state.decision_state(rec, s3), "current",
                         rec["snapshot"])

    def test_k59_edited_kept_open_row_keeps_its_own_owed_stamp(self):
        s3, hA = edited_kept_open_scenario([])
        row = row_of(s3, hA)
        self.assertIsNotNone(row, "no kept-open row for %s" % hA[:8])
        self.assertIn("kept_open", row, row.get("snapshot"))
        # Its own obligation is the only prior source: the owed re-ask stays.
        self.assertEqual(row["snapshot"].get("nearby_at"), 2, row["snapshot"])

    def test_l59_edited_kept_open_row_is_judged_at_its_own_line(self):
        s3, hA = edited_kept_open_scenario([[13, 13]])
        row = row_of(s3, hA)
        self.assertIsNotNone(row, "no kept-open row for %s" % hA[:8])
        self.assertIn("kept_open", row, row.get("snapshot"))
        self.assertEqual(row["snapshot"].get("nearby_at"), 3, row["snapshot"])

    def test_m59_member_with_own_obligation_reasks_itself_not_the_row(self):
        s, r, hB = covered_scope_scenario(own_obligation=True)
        row = row_of(s, hB)
        self.assertIsNotNone(row, "no row for %s" % hB[:8])
        side = [m for m in row["members"] if m.get("agent") == "bugs"]
        # Self-check: A rides as a sidecar and its own decision is re-asked.
        self.assertEqual(len(side), 1, row["members"])
        self.assertEqual(side[0]["obligation"]["snapshot"].get("nearby_at"), 3,
                         side[0]["obligation"])
        self.assertNotIn("nearby_at", row["snapshot"],
                         "row re-asked by a member with its own decision: %r"
                         % row["snapshot"])

    def test_n59_fresh_member_is_not_evidence_for_the_row(self):
        s, r, hB = covered_scope_scenario(own_obligation=False)
        row = row_of(s, hB)
        self.assertIsNotNone(row, "no row for %s" % hB[:8])
        # Self-check: the fresh C rides on the decided row.
        self.assertIn(8, [m.get("line") for m in row["members"]],
                      row["members"])
        self.assertEqual(row["status"], "persisted", row["snapshot"])
        self.assertNotIn("nearby_at", row["snapshot"],
                         "fresh member's own line re-asked the row: %r"
                         % row["snapshot"])

    def test_cr04_removed_guard_beside_covered_member_reasks(self):
        _, s2, _, hB = cr04_scenario(6, 6)
        self._assert_reasked(s2, hB, 2)

    def test_c59_cr04_edit_at_line_20_keeps_decision(self):
        _, s2, _, hB = cr04_scenario(20, 20)
        rec = self._current(s2, hB)
        self.assertEqual(carry_state.decision_state(rec, s2), "current",
                         rec["snapshot"])
        self.assertEqual(e2e_gate(s2, {}), "write", rec["snapshot"])

    # D-04 / D-05: the spot the card names. `carry_state.stale_spots` is the
    # one reader; same-spot reopens name none.
    def _spots(self, state, h):
        rec = self._current(state, h)
        return carry_state.stale_spots(rec, state), rec["snapshot"]

    def test_sp59_cr01_spot_is_the_other_copy(self):
        s2, _, hA = cr01_scenario(33)
        spots, snap = self._spots(s2, hA)
        self.assertEqual(spots, {"line": 30, "kind": "copy", "others": 0}, snap)
        # The copy whose own line changed names no other spot.
        rows = sorted((f for f in s2["passes"][-1]["findings"]
                       if f.get("stable_hash") == hA), key=lambda f: f["line"])
        self.assertEqual([f["line"] for f in rows], [10, 30])
        self.assertNotIn("nearby_spots", rows[1]["snapshot"], rows[1]["snapshot"])

    def test_sp59_cr04_spot_is_the_grouped_member(self):
        _, s2, _, hB = cr04_scenario(6, 6)
        spots, snap = self._spots(s2, hB)
        self.assertEqual(spots, {"line": 10, "kind": "grouped", "others": 0}, snap)

    def test_sp59_cr02_merged_stamp_names_the_other_sidecar(self):
        s2, _, hA = cr02_scenario(33)
        spots, snap = self._spots(s2, hA)
        # The representative is the line-10 sidecar; the stamp and its spot
        # come from the line-30 copy at read time.
        self.assertEqual(snap.get("line"), 10, snap)
        self.assertEqual(spots, {"line": 30, "kind": "copy", "others": 0}, snap)
        self.assertNotIn("nearby_spots", json.dumps(s2["passes"]),
                         "the derived spot was persisted")

    def test_sp59_three_copies_lowest_line_plus_count(self):
        s2, _, hA = cr01_three_copies_scenario()
        spots, snap = self._spots(s2, hA)
        self.assertEqual(snap.get("line"), 10, snap)
        self.assertEqual(snap.get("nearby_spots"), [[30, "copy"], [50, "copy"]], snap)
        self.assertEqual(spots, {"line": 30, "kind": "copy", "others": 1}, snap)

    def test_sp59_quiet_pass_keeps_the_spots(self):
        s2, _, hA = cr01_scenario(33)
        s3, _ = run_pass(s2, _two_copy_lines(), [], 3, {F: []})
        spots, snap = self._spots(s3, hA)
        self.assertEqual(snap.get("nearby_at"), 2, snap)
        self.assertEqual(snap.get("nearby_spots"), [[30, "copy"]], snap)
        self.assertEqual(spots, {"line": 30, "kind": "copy", "others": 0}, snap)
        # The line-30 row may pool the line-10 copy's prior; a carried spot
        # at its own line is the row itself and is dropped.
        row30 = [f for f in s3["passes"][-1]["findings"]
                 if f.get("stable_hash") == hA and f.get("line") == 30]
        self.assertEqual(len(row30), 1, s3["passes"][-1]["findings"])
        self.assertNotIn([30, "copy"], row30[0]["snapshot"].get("nearby_spots") or [],
                         row30[0]["snapshot"])

    def test_sp59_malformed_spots_read_as_none(self):
        wf = carry_state._well_formed_spots
        for bad in ([[True, "copy"]], [["30", "copy"]], [[30, "elsewhere"]],
                    "x", [[0, "copy"]], [[30]], [(30, "copy")], None):
            self.assertIsNone(wf(bad), bad)
        self.assertEqual(wf([[50, "copy"], [30, "grouped"]]),
                         [[30, "grouped"], [50, "copy"]])
        self.assertEqual(wf([]), [])
        # A stale-by-nearby record whose stored spots are malformed reads as
        # no spot (today's wording), never as a crafted line.
        s2, _, hA = cr01_scenario(33)
        rec = self._current(s2, hA)
        self.assertEqual(carry_state.stale_cause(rec, s2), "nearby")
        for bad in ([[True, "copy"]], [["30", "copy"]], [[30, "elsewhere"]],
                    "x", []):
            forged = dict(rec, snapshot=dict(rec["snapshot"], nearby_spots=bad))
            self.assertIsNone(carry_state.stale_spots(forged, s2), bad)
        # A record that is not stale names no spot, whatever it carries.
        s45, _, h45 = cr01_scenario(45)
        cur = self._current(s45, h45)
        forged = dict(cur, snapshot=dict(cur["snapshot"], nearby_spots=[[30, "copy"]]))
        self.assertIsNone(carry_state.stale_spots(forged, s45))

    # D-04 / D-05 / D-06: the card states the reopen reason the scorer's own
    # chain produced (score.py -> state -> carry_state -> batch_card).
    _WAS = "(was: dismissed — "

    def test_cw59_cr01_card_names_the_other_copy(self):
        s2, _, _ = cr01_scenario(33)
        text = card_text_full(s2)
        self.assertIn("code next to line 30 (another copy of this line) "
                      "changed since your decision on pass 1 " + self._WAS,
                      text)
        self.assertIn("code next to line 30 (another copy of this line) "
                      "changed since your decision on pass 1",
                      card_text_compact(s2))

    def test_cw59_cr04_card_names_the_grouped_member(self):
        _, s2, _, _ = cr04_scenario(6, 6)
        text = card_text_full(s2)
        self.assertIn("code next to line 10 (a finding grouped here) changed "
                      "since your decision on pass 1 " + self._WAS, text)

    def test_cw59_cr02_card_names_the_other_sidecar(self):
        s2, _, _ = cr02_scenario(33)
        self.assertIn("code next to line 30 (another copy of this line) "
                      "changed since your decision on pass 1 " + self._WAS,
                      card_text_full(s2))

    def test_cw59_three_copies_card_names_lowest_line_and_count(self):
        s2, _, _ = cr01_three_copies_scenario()
        text = card_text_full(s2)
        self.assertIn("code next to line 30 and 1 other spot changed since "
                      "your decision on pass 1 " + self._WAS, text)
        self.assertNotIn("(another copy of this line)", text)

    def test_cw59_same_spot_reopen_keeps_the_plain_wording(self):
        # Line 12 is inside the line-10 copy's own window only: the reopen is
        # caused by the representative's own line, so no spot is named.
        s2, _, _ = cr01_scenario(12)
        text = card_text_full(s2)
        self.assertIn("code next to it changed since your decision on pass 1 "
                      + self._WAS, text)
        self.assertNotIn("code next to line", text)

    def test_cw59_dmc_card_keeps_the_deferred_member_visible(self):
        _, s2, _, hA, _ = deferred_covered_sub_threshold_scenario(
            "defer", min_confidence=45, member_conf=40)
        text = card_text_full(s2)
        self.assertIn(hA, [r["stable_hash"] for r in card_rows(s2)])
        self.assertIn("— below your min_confidence (45); still deferred",
                      text)
        self.assertIn("below your min_confidence (45); still deferred",
                      card_text_compact(s2))

    def test_cw59_card_reads_spots_from_carry_state(self):
        """Divergence mutant: with carry_state's spot reader silenced the
        card falls back to the plain wording, so the card renders the
        reader's data and never derives a spot of its own."""
        from unittest import mock
        s2, _, _ = cr01_scenario(33)
        with mock.patch.object(carry_state, "stale_spots",
                               lambda record, state: None):
            text = card_text_full(s2)
        self.assertIn("code next to it changed since your decision on pass 1",
                      text)
        self.assertNotIn("code next to line", text)


class TestPriorGate(_Base):
    """57-REVIEW-GAPS3.md IN-01: every prior source passes the one hash gate;
    a carried lead whose own line was edited does not carry its old stamp
    onto the new hash. Expected on the unfixed scorer: fails at the foreign
    `nearby_at`."""

    def test_in01_edited_carried_lead_does_not_carry_its_stamp_onto_the_new_hash(
            self):
        s2, s3, hA, hA2 = edited_carried_lead_scenario()
        # Self-check: the old record owed a re-ask before the edit.
        self.assertEqual(record_of(s2, hA)["snapshot"].get("nearby_at"), 2,
                         record_of(s2, hA)["snapshot"])
        self.assertNotEqual(hA, hA2)
        row = row_of(s3, hA2)
        self.assertIsNotNone(row, "no row for the edited finding %s" % hA2[:8])
        snap = row["snapshot"]
        self.assertEqual(row["status"], "needs-recheck", snap)
        self.assertNotIn("kept_open", row, snap)
        self.assertEqual(snap["at_pass"], 3, snap)
        self.assertNotIn("nearby_at", snap,
                         "edited finding inherited a foreign stamp: %r" % snap)
        self.assertIsNone(carry_state.decision_state(record_of(s3, hA2), s3),
                          snap)


class TestDeferredStaysOpen(_Base):
    """D-20 (57-REVIEW-GAPS3.md WR-02, defer variant): a DEFERRED finding
    stays on the owner's open list even when its split-out row scores below
    the reporting threshold; a DISMISSED one below threshold may drop.
    Expected on the unfixed scorer: the defer test fails (record orphaned);
    the dismiss lock passes and must stay green."""

    def test_deferred_covered_member_below_threshold_stays_open(self):
        _, s2, r2, hA, hB = deferred_covered_sub_threshold_scenario("defer")
        rec = self._current(s2, hA)
        snap = rec.get("snapshot")
        row = row_of(s2, hA)
        self.assertIsNotNone(row, "no row for %s; filtered %r"
                             % (hA[:8], r2["filtered"]))
        self.assertTrue(str(row.get("kept_open", "")).startswith(
            "sub-threshold"), "row %r" % row)
        self.assertEqual(carry_state.decision_state(rec, s2), "stale",
                         "snapshot %r" % snap)
        self.assertEqual(carry_state.stale_cause(rec, s2), "nearby",
                         "snapshot %r" % snap)
        self.assertEqual(carry_state.covering_decision(rec, s2)[0], hB,
                         "snapshot %r" % snap)
        self.assertIn(hA, carry_state.finalize_counts(
            s2, {})["outstanding_cw_hashes"], "snapshot %r" % snap)
        self.assertNotEqual(e2e_gate(s2, {}), "write", "snapshot %r" % snap)
        crow = card_row(s2, hA)
        self.assertIsNotNone(crow, "deferred row not on the card")
        self.assertEqual((crow["stale"] or {}).get("cause"), "nearby",
                         "snapshot %r" % snap)

    def test_dismissed_covered_member_below_threshold_may_drop(self):
        _, s2, r2, hA, _ = deferred_covered_sub_threshold_scenario("dismiss")
        self.assertEqual(r2["findings"], [], r2["filtered"])
        self.assertIn({"line": 10, "title": TITLE_A, "reason": "sub-threshold"},
                      [{k: f.get(k) for k in ("line", "title", "reason")}
                       for f in r2["filtered"]], r2["filtered"])
        self.assertIsNone(record_of(s2, hA), r2["filtered"])
        self.assertEqual(carry_state.finalize_counts(s2, {})["outstanding_cw"],
                         0, r2["filtered"])
        self.assertEqual(e2e_gate(s2, {}), "write", r2["filtered"])

    def test_deferred_kept_open_row_shape(self):
        """The kept-open row is the member under its OWN hash, at the band
        the owner deferred it at, naming the covering decision, stamped by
        the split pass's in-window edit (D-17)."""
        _, s2, r2, hA, hB = deferred_covered_sub_threshold_scenario("defer")
        self.assertEqual([f["stable_hash"] for f in r2["findings"]], [hA])
        row = row_of(s2, hA)
        self.assertIsNotNone(row, r2["filtered"])
        self.assertEqual(row["kept_open"], "sub-threshold; deferred-by: " + hB)
        self.assertIn(row["status"], ("persisted", "needs-recheck"))
        self.assertEqual(row["band"], "warning")
        self.assertEqual(row["stable_hash"], hA)
        self.assertEqual(row["snapshot"].get("nearby_at"), 2, row["snapshot"])
        self.assertEqual(row["orchestrator_score"], 65)
        self.assertNotIn("obligation", row)

    def test_deferred_kept_open_row_persists_on_the_next_pass(self):
        """On a quiet pass the kept-open row is carried like any kept-open
        row and stays open; only the owner's own decision closes it."""
        _, s2, _, hA, _ = deferred_covered_sub_threshold_scenario("defer")
        _, L1 = deferred_covered_lines()
        s3, r3 = run_pass(s2, L1, [], 3, {F: []})
        rec = self._current(s3, hA)
        row = row_of(s3, hA)
        self.assertIsNotNone(row, r3["filtered"])
        self.assertIn("kept_open", row, row)
        self.assertEqual(row["snapshot"].get("nearby_at"), 2, row["snapshot"])
        self.assertEqual(carry_state.decision_state(rec, s3), "stale")
        self.assertEqual(carry_state.stale_cause(rec, s3), "nearby")
        self.assertIn(hA, carry_state.finalize_counts(
            s3, {})["outstanding_cw_hashes"])
        s3 = decide_on(s3, hA, "dismiss")
        self.assertEqual(carry_state.decision_state(record_of(s3, hA), s3),
                         "current")
        self.assertNotIn(hA, carry_state.finalize_counts(
            s3, {})["outstanding_cw_hashes"])

    def test_envelope_without_deferred_hashes_scores_as_before(self):
        """An envelope without `deferred_hashes` (every archived replay
        envelope) synthesizes nothing: the member drops as before D-20."""
        _, s2, r2, hA, _ = deferred_covered_sub_threshold_scenario(
            "defer", deferred_hashes=None)
        self.assertEqual(r2["findings"], [], r2["filtered"])
        self.assertIsNone(record_of(s2, hA), r2["filtered"])
        self.assertEqual(e2e_gate(s2, {}), "write", r2["filtered"])

    def test_dmc_deferred_covered_member_below_min_confidence_stays_open(self):
        """DEFR-01: a valid `min_confidence` (45) drops the deferred covered
        member A (conf 40) before grouping; the deferral must keep it on the
        owner's open list, exactly as the sub-threshold drop does."""
        s1, s2, r2, hA, hB = deferred_covered_sub_threshold_scenario(
            "defer", min_confidence=45, member_conf=40)
        self.assertIn({"line": 10, "reason": "below-min-confidence"},
                      [{k: f.get(k) for k in ("line", "reason")}
                       for f in r2["filtered"]], r2["filtered"])
        row = row_of(s2, hA)
        self.assertIsNotNone(row, "no row for %s; filtered %r"
                             % (hA[:8], r2["filtered"]))
        # Exact shape, mirroring test_deferred_kept_open_row_shape: the
        # member under its own hash, at the band the owner deferred it at,
        # with the configured floor and the covering decision in the reason.
        self.assertEqual(row["kept_open"],
                         "below-min-confidence 45; deferred-by: " + hB)
        self.assertEqual(row["stable_hash"], hA)
        self.assertEqual(row["band"], row_of(s1, hB)["band"])
        self.assertEqual(row["orchestrator_score"], 0)
        self.assertNotIn("obligation", row)
        self.assertIn(hA, carry_state.finalize_counts(
            s2, {})["outstanding_cw_hashes"], r2["filtered"])
        self.assertNotEqual(e2e_gate(s2, {}), "write", r2["filtered"])

    def test_dmx_dismissed_covered_member_below_min_confidence_may_drop(self):
        """D-20 control: a DISMISSED covered member dropped by
        `min_confidence` may leave the open set."""
        _, s2, r2, hA, _ = deferred_covered_sub_threshold_scenario(
            "dismiss", min_confidence=45, member_conf=40)
        self.assertIsNone(row_of(s2, hA), r2["filtered"])
        self.assertEqual(e2e_gate(s2, {}), "write", r2["filtered"])


class TestRepro59Record(unittest.TestCase):

    def test_repro_59_record_is_complete(self):
        by_id = {r["id"]: r for r in REPRO_59}
        self.assertEqual(set(by_id), {"CR-01", "CR-01-multipass", "CR-02",
                                      "CR-04", "DEFR-01-min-confidence-45",
                                      "SA-02"})
        for row in REPRO_59:
            with self.subTest(id=row["id"]):
                self.assertEqual(set(row), {"id", "decision", "scenario",
                                            "probe_result", "disposition",
                                            "fixture"})
                self.assertTrue(row["scenario"].strip())
                self.assertTrue(row["probe_result"].strip())
        sa02 = by_id["SA-02"]
        self.assertTrue(sa02["disposition"].startswith(
            "did not reproduce on the real chain; dropped"))
        self.assertEqual(sa02["fixture"],
                         "test_nv_render.all_carryforward_bypass_holds")
        self.assertTrue(callable(getattr(
            test_nv_render, sa02["fixture"].split(".", 1)[1], None)))
        for row in REPRO_59:
            if row["id"] == "SA-02":
                continue
            with self.subTest(id=row["id"]):
                self.assertTrue(row["disposition"].startswith("reproduced"))
                fn = (getattr(TestStaleDecisions59, row["fixture"], None)
                      or getattr(TestDeferredStaysOpen, row["fixture"], None))
                self.assertTrue(callable(fn), row["fixture"])


class TestDidNotReproducePins(_Base):
    """GREEN on current code and for the whole phase: the behaviour each
    dropped path already has, which the fixes must not break."""

    def test_n1_far_edit_keeps_decision(self):
        for rereport in (False, True):
            with self.subTest(rereport=rereport):
                L0 = base_file()
                s1, hA = pass1(L0, conf=STABLE_CONF)
                self._assert_band(s1, hA, "warning")
                L1 = list(L0)
                L1[39] = "line_40 = 'changed'"
                finds = ([fresh("bugs", 10, L1, TITLE_A, conf=STABLE_CONF)]
                         if rereport else [])
                s2, _ = run_pass(s1, L1, finds, 2, {F: [[40, 40]]})
                self._assert_band(s2, hA, "warning")
                rec = self._current(s2, hA)
                self.assertEqual(carry_state.decision_state(rec, s2),
                                 "current")
                self.assertEqual(e2e_gate(s2, {}), "write")

    def test_n2_stronger_lead_keeps_decided_member(self):
        L0 = base_file()
        s1, hA = pass1(L0, conf=STABLE_CONF)
        self._assert_band(s1, hA, "warning")
        b = fresh("security", 11, L0, TITLE_C, conf=100, severity="critical",
                  category="injection")
        s2, r2 = run_pass(s1, L0, [b], 2, {F: [[30, 31]]})
        hC = score.stable_hash(F, L0[10], TITLE_C)
        self.assertEqual(r2["findings"][0]["stable_hash"], hC)
        a_members = [m for m in r2["findings"][0]["members"]
                     if m["agent"] == "bugs"]
        self.assertEqual(len(a_members), 1)
        self.assertEqual(a_members[0]["obligation"]["stable_hash"], hA)
        self._assert_band(s2, hA, "warning")
        rec = self._current(s2, hA)
        self.assertEqual(rec.get("absorbed_into"), hC)
        self.assertEqual(carry_state.decision_state(rec, s2), "current")
        shown = [r["stable_hash"] for r in card_rows(s2)]
        self.assertEqual(shown, [hC])

    def test_n3_edited_flagged_line_is_linked_not_closed(self):
        L0 = base_file()
        s1, hA = pass1(L0, conf=STABLE_CONF)
        self._assert_band(s1, hA, "warning")
        L1 = list(L0)
        L1[9] = "line_10 = 'edited'"
        s2, _ = run_pass(s1, L1, [fresh("bugs", 10, L1, TITLE_A,
                                        conf=STABLE_CONF)],
                         2, {F: [[10, 10]]})
        h2 = score.stable_hash(F, L1[9], TITLE_A)
        self.assertNotEqual(h2, hA)
        rec = self._current(s2, h2)
        self.assertIsNone(carry_state.decision_state(rec, s2))
        row = card_row(s2, h2)
        self.assertIsNotNone(row)
        self.assertEqual(row["stale"]["via"], "successor")
        self.assertEqual(row["stale"]["prior_hash"], hA)
        self.assertEqual(row["stale"]["cause"], "code")

    def test_n4_nv_rules_unchanged(self):
        """Reference pin: Needs-verification decisions compare file,
        canonical line, band and the code fingerprint, never the line. The
        behaviour is exercised by test_carry_state.py
        TestNeedsVerificationDecisionEvidence (test_nv_changed_body_re_asks_
        decision, test_nv_equal_window_keeps_decision, ...)."""
        self.assertEqual(carry_state._NV_EVIDENCE_KEYS,
                         ("file", "canonical_line_content", "band",
                          "current_code"))

    def test_n5_no_expiry_many_quiet_passes(self):
        """D-11; test_carry_state.py TestNoExpiry pins the absence of any age
        input. Here a deferral survives five quiet passes."""
        L0 = base_file()
        s, hA = pass1(L0, conf=STABLE_CONF, kind="defer")
        self._assert_band(s, hA, "warning")
        for n in range(2, 7):
            s, _ = run_pass(s, L0, [], n, {F: []})
        self.assertEqual(s["passes"][-1]["pass_number"], 6)
        self._assert_band(s, hA, "warning")
        rec = self._current(s, hA)
        self.assertEqual(carry_state.decision_state(rec, s), "current")
        self.assertEqual(e2e_gate(s, {}), "write")

    def test_n6_deferred_then_fixed_closes_normally(self):
        L0 = base_file()
        s1, hA = pass1(L0, conf=STABLE_CONF, kind="defer")
        self._assert_band(s1, hA, "warning")
        L1 = list(L0)
        L1[9] = "line_10 = 'fixed'"
        req = {"token": "TA", "agents": ["bugs"], "stable_hash": hA,
               "file": F, "line": 10, "agent": "bugs", "title": TITLE_A}
        verdict = {"source": "recheck", "token": "TA", "agent": "bugs",
                   "verdict": "resolved", "reason": "line rewritten"}
        s2, r2 = run_pass(s1, L1, [], 2, {F: [[10, 10]]},
                          recheck_requests=[req], verdicts=[verdict])
        self.assertIn(hA, [x.get("stable_hash")
                           for x in r2.get("resolved", [])])
        self.assertIsNone(record_of(s2, hA))
        self.assertEqual(carry_state.open_findings(s2), [])
        counts = carry_state.finalize_counts(s2, {})
        self.assertEqual((counts["outstanding_cw"],
                          counts["unacknowledged_medium"],
                          counts["undecided_nv"]), (0, 0, 0))
        self.assertEqual(e2e_gate(s2, {}), "write")


class TestPhase57EndToEnd(_Base):

    def test_owner_is_asked_exactly_when_evidence_changes(self):
        def shown(state):
            rows = card_rows(state)
            self.assertIsInstance(rows, list, rows)
            return rows

        # Pass 1: reported and dismissed -> the gate writes.
        L1, s1, s, hA = e2e_pass2()
        self._assert_band(s1, hA, "warning")
        self.assertEqual(e2e_gate(s1, {}), "write")
        self.assertEqual(shown(s1), [])

        # Pass 2: 3 lines inserted above; the decision follows the code.
        self._assert_band(s, hA, "warning")
        self.assertEqual(self._current(s, hA)["line"], 13)
        self.assertEqual(carry_state.decision_state(record_of(s, hA), s),
                         "current")
        self.assertEqual(e2e_gate(s, {}), "write")
        self.assertEqual(shown(s), [])

        # Pass 3: the line beneath the flagged one is edited -> asked.
        L2 = list(L1)
        L2[13] = "line_11 = 'edited'"
        s, _ = run_pass(s, L2, [], 3, {F: [[14, 14]]},
                        decided=target_decided(s))
        self._assert_band(s, hA, "warning")
        rec = self._current(s, hA)
        self.assertEqual(carry_state.stale_cause(rec, s), "nearby")
        self.assertNotEqual(e2e_gate(s, {}), "write")
        self.assertEqual([r["stable_hash"] for r in shown(s)], [hA])
        self.assertIn(" — code next to it changed since your decision on "
                      "pass 1 (was: dismissed — %s)" % REASON,
                      card_text_full(s))
        s = decide_on(s, hA)  # the owner re-dismisses on pass 3

        # Pass 4: quiet -> not asked; the stamp is carried.
        s, _ = run_pass(s, L2, [], 4, {F: []}, decided=target_decided(s))
        self._assert_band(s, hA, "warning")
        rec = self._current(s, hA)
        self.assertEqual(row_of(s, hA)["snapshot"].get("nearby_at"), 3)
        self.assertEqual(carry_state.decision_state(rec, s), "current")
        self.assertEqual(e2e_gate(s, {}), "write")
        self.assertEqual(shown(s), [])

        # Pass 5: `security` also reports it and the band rises -> asked,
        # naming the new lane (not the nearby edit already decided).
        sec = fresh("security", 13, L2, TITLE_A, conf=100,
                    severity="critical", category="injection")
        s, _ = run_pass(s, L2, [sec], 5, {F: []}, decided=target_decided(s))
        self._assert_band(s, hA, "critical")
        rec = self._current(s, hA)
        self.assertEqual(row_of(s, hA)["snapshot"].get("nearby_at"), 3)
        self.assertEqual(carry_state.stale_cause(rec, s), "severity")
        self.assertEqual(carry_state.gained_lanes(rec, s), ["security"])
        self.assertNotEqual(e2e_gate(s, {}), "write")
        rows = shown(s)
        self.assertEqual([r["stable_hash"] for r in rows], [hA])
        self.assertEqual(rows[0]["stale"]["gained"], ["security"])
        self.assertIn(" — severity rose (warning → critical) since your "
                      "decision on pass 3: security now also reports it "
                      "(was: dismissed — %s)" % REASON, card_text_full(s))
        s = decide_on(s, hA)  # dismissed again on pass 5

        # Pass 6: a different `compliance` concern is absorbed into the row
        # -> the whole row is asked once, with the D-10 note. The decision
        # covered one concern reported by two lanes (bugs and security),
        # which counts once (D-15).
        comp = fresh("compliance", 14, L2, TITLE_D, conf=COMPLIANCE_CONF,
                     severity="medium", category="compliance")
        s, _ = run_pass(s, L2, [comp], 6, {F: []}, decided=target_decided(s))
        self._assert_band(s, hA, "critical")
        row = row_of(s, hA)
        self.assertIn(("compliance", TITLE_D),
                      [(m["agent"], m["title"]) for m in row["members"]])
        rec = self._current(s, hA)
        self.assertEqual(carry_state.stale_cause(rec, s), "joined")
        self.assertNotEqual(e2e_gate(s, {}), "write")
        rows = shown(s)
        self.assertEqual([r["stable_hash"] for r in rows], [hA])
        self.assertEqual(rows[0]["stale"]["joined"], ["compliance"])
        self.assertIn(" — 1 finding here already dismissed (your reason: "
                      "%s); a new concern from compliance joined it" % REASON,
                      card_text_full(s))
        self.assertEqual(rows[0]["stale"]["covered"], 1)
        s = decide_on(s, hA)  # the owner dismisses the row on pass 6
        # The entry records the row band and the lanes reporting the
        # compliance concern: what an inherited decision is compared to.
        self.assertIn({"agent": "compliance", "file": F, "title": TITLE_D,
                       "code": L2[13], "band": "critical",
                       "lanes": ["compliance"]}, s["decisions"][hA]["covers"])

        # Pass 7: line 13 is rewritten and both lanes that reported it answer
        # their re-check `resolved`; the compliance member becomes a row of
        # its own under the row decision. The rewrite of line 13 is the
        # code next to it (line 14), so it is asked once with "code next to
        # it changed" (D-17: no exemption for the neighbour's own fix).
        L3 = list(L2)
        L3[12] = "line_10 = 'fixed'"
        reqs = [{"token": "TS", "agents": ["security"], "stable_hash": hA,
                 "file": F, "line": 13, "agent": "security",
                 "title": TITLE_A},
                {"token": "TB", "agents": ["bugs"], "stable_hash": None,
                 "file": F, "line": 13, "agent": "bugs", "title": TITLE_A}]
        verdicts = [{"source": "recheck", "token": t, "agent": a,
                     "verdict": "resolved", "reason": "line rewritten"}
                    for t, a in (("TS", "security"), ("TB", "bugs"))]
        s, r7 = run_pass(s, L3, [], 7, {F: [[13, 13]]},
                         decided=target_decided(s), recheck_requests=reqs,
                         verdicts=verdicts)
        self.assertIn(hA, [x.get("stable_hash") for x in r7["resolved"]])
        self.assertIsNone(record_of(s, hA))
        hD = score.stable_hash(F, L2[13], TITLE_D)
        self._assert_band(s, hD, "warning")
        rec = self._current(s, hD)
        self.assertNotIn(hD, s["decisions"])
        self.assertEqual(carry_state.covering_decision(rec, s),
                         (hA, s["decisions"][hA]))
        self.assertEqual(rec["snapshot"].get("nearby_at"), 7)
        self.assertEqual(carry_state.decision_state(rec, s), "stale")
        self.assertEqual(carry_state.stale_cause(rec, s), "nearby")
        self.assertNotEqual(e2e_gate(s, {}), "write")
        self.assertEqual([r["stable_hash"] for r in shown(s)], [hD])
        s = decide_on(s, hD)  # the owner dismisses the split row on pass 7

        # Pass 8: quiet -> not asked; the owner's own decision holds.
        s, _ = run_pass(s, L3, [], 8, {F: []}, decided=target_decided(s))
        self._assert_band(s, hD, "warning")
        rec = self._current(s, hD)
        self.assertIn(hD, s["decisions"])
        self.assertEqual(carry_state.decision_state(rec, s), "current")
        self.assertEqual(e2e_gate(s, {}), "write")
        self.assertEqual(shown(s), [])


class TestPhase57Mutants(_Base):
    """Guards that span modules: each mutant removes one link and the
    journey's assertion it protects fails."""

    def test_decided_read_returning_empty_loses_the_relocation(self):
        _, _, s2, hA = e2e_pass2()
        rec = self._current(s2, hA)
        self.assertEqual((rec["line"], carry_state.decision_state(rec, s2)),
                         (13, "current"))
        from unittest import mock
        with mock.patch.object(carry_state, "decided", lambda state: []):
            _, _, m2, mh = e2e_pass2()
        self.assertEqual(mh, hA)
        mrec = record_of(m2, hA)
        self.assertFalse(mrec is not None and mrec.get("line") == 13
                         and carry_state.decision_state(mrec, m2) == "current",
                         "the binding did not matter")
        # The stored-line read pins the row to line 10 (re-read code).
        self.assertEqual([f["line"] for f in m2["passes"][-1]["findings"]],
                         [10])

    def test_nearby_window_upper_bound_dropped_misses_offset_five(self):
        from unittest import mock
        from test_confirmed_fix import SCORE_PY, _mutant
        with open(SCORE_PY, "r", encoding="utf-8") as fh:
            src = fh.read()
        old = "range(max(1, line - _NEARBY_LINES), line + _NEARBY_LINES + 1)"
        self.assertEqual(src.count(old), 1, "mutation target not unique")
        mod = _mutant(SCORE_PY, "score_nearby_upper", old,
                      "range(max(1, line - _NEARBY_LINES), line + _NEARBY_LINES)")

        def offset_failures():
            res = unittest.TestResult()
            TestNearbyEdit("test_r2_edit_within_five_beneath_reopens").run(res)
            self.assertEqual(res.errors, [])
            return [str(t) for t, _ in res.failures]

        self.assertEqual(offset_failures(), [])
        with mock.patch.object(score, "_nearby_changed", mod._nearby_changed):
            failed = offset_failures()
        self.assertEqual(len(failed), 1, failed)
        self.assertIn("offset=5", failed[0])

    def test_nearby_window_lower_bound_dropped_misses_edits_above(self):
        """D-14: dropping the lower bound (the window starts at the pinned
        line again) loses every edit above it: offsets 1, 3 and 5 all fail."""
        from unittest import mock
        from test_confirmed_fix import SCORE_PY, _mutant
        with open(SCORE_PY, "r", encoding="utf-8") as fh:
            src = fh.read()
        old = "max(1, line - _NEARBY_LINES)"
        self.assertEqual(src.count(old), 1, "mutation target not unique")
        mod = _mutant(SCORE_PY, "score_nearby_lower", old, "line")

        def offset_failures():
            res = unittest.TestResult()
            TestNearbyEdit("test_r2_edit_within_five_above_reopens").run(res)
            self.assertEqual(res.errors, [])
            return [str(t) for t, _ in res.failures]

        self.assertEqual(offset_failures(), [])
        with mock.patch.object(score, "_nearby_changed", mod._nearby_changed):
            failed = offset_failures()
        self.assertEqual(len(failed), 3, failed)
        for offset in (1, 3, 5):
            self.assertTrue(any("offset=%d" % offset in f for f in failed),
                            (offset, failed))

    _SPLIT_TESTS = ("test_s1_inherited_member_split_by_nearby_fix_is_reasked",
                    "test_s2_own_decision_absorbed_then_split_by_nearby_fix_is_reasked",
                    "test_s3_owed_stamp_survives_the_split",
                    "test_s4_fresh_lead_over_a_carried_member_is_not_stamped")

    def _split_failures(self):
        """The TestSplitPassNearby fixtures that fail, by short prefix."""
        failed = set()
        for name in self._SPLIT_TESTS:
            res = unittest.TestResult()
            TestSplitPassNearby(name).run(res)
            self.assertEqual(res.errors, [])
            if res.failures:
                failed.add(name[:len("test_sN_")])
        return failed

    def test_split_pass_carried_arm_dropped_loses_the_split_edit(self):
        """D-17 guard: `_snapshot_for`'s carried arm stamps a split row whose
        lead record existed before this pass but has no top-level snapshot.
        Without it the inherited split (s1: no obligation to seed a prior
        from) loses the neighbour's fix; the owed stamp (s3, seeded prior) and
        the fresh-lead negative (s4) are unaffected."""
        from unittest import mock
        from test_confirmed_fix import SCORE_PY, _mutant
        with open(SCORE_PY, "r", encoding="utf-8") as fh:
            src = fh.read()
        old = "(isinstance(prior, dict) or carried)"
        self.assertEqual(src.count(old), 1, "mutation target not unique")
        mod = _mutant(SCORE_PY, "score_split_carried", old,
                      "isinstance(prior, dict)")
        self.assertEqual(self._split_failures(), set())
        with mock.patch.object(score, "_snapshot_for", mod._snapshot_for):
            failed = self._split_failures()
        self.assertIn("test_s1_", failed)
        self.assertNotIn("test_s3_", failed)
        self.assertNotIn("test_s4_", failed)

    def test_split_pass_lead_obligation_prior_not_seeded_loses_the_owed_stamp(
            self):
        """D-17 guard: the pooled prior — a row takes, as its prior, the
        pooled snapshot of the carried records under its own hash (here the
        lead member's own obligation), assigned by `survivor["snapshot"] =
        prior`. Without the assignment the re-ask owed before the split (s3)
        and the one owed before a same-lane re-report (d) are lost; the
        carried arm still stamps the split edit (s1) and the fresh-lead
        negative (s4) is unaffected."""
        failed = self._run_mutant(
            "score_split_seed", 'survivor["snapshot"] = prior', "pass")
        self.assertIn("test_s3_", failed)
        self.assertIn("test_d_", failed)
        self.assertNotIn("test_s1_", failed)
        self.assertNotIn("test_s4_", failed)


    _ROW_TESTS = (
        (TestSplitPassNearby,
         "test_s1_inherited_member_split_by_nearby_fix_is_reasked"),
        (TestSplitPassNearby, "test_s3_owed_stamp_survives_the_split"),
        (TestSplitPassNearby,
         "test_s4_fresh_lead_over_a_carried_member_is_not_stamped"),
        (TestSameLaneRereport,
         "test_b_inherited_split_led_by_own_lane_rereport"),
        (TestSameLaneRereport,
         "test_d_owed_stamp_survives_own_lane_rereport_on_quiet_pass"),
        (TestSameLaneRereport, "test_control_carried_copy_leads_at_conf_75"),
        (TestWr01Guards,
         "test_w1_needs_recheck_split_row_keeps_its_hash_and_is_stamped"),
        (TestWr01Guards,
         "test_w2_edited_lead_member_does_not_inherit_the_old_stamp"),
        (TestPooledEvidence,
         "test_p1_cross_lane_same_hash_other_line_nearby_reasks"),
        (TestPooledEvidence, "test_q1_control_carried_copy_leads"),
        (TestPooledEvidence,
         "test_p2_same_lane_arrival_order_does_not_pick_the_outcome"),
        (TestPooledEvidence,
         "test_p3_min_confidence_dropped_twin_keeps_the_reask"),
        (TestPooledEvidence,
         "test_p4_far_twin_new_copy_is_not_evidence"),
        (TestPriorGate,
         "test_in01_edited_carried_lead_does_not_carry_its_stamp_onto_the_new_hash"),
        (TestDeferredStaysOpen,
         "test_deferred_covered_member_below_threshold_stays_open"),
        (TestDeferredStaysOpen,
         "test_dismissed_covered_member_below_threshold_may_drop"),
        (TestDeferredStaysOpen,
         "test_dmc_deferred_covered_member_below_min_confidence_stays_open"),
        (TestDeferredStaysOpen,
         "test_dmx_dismissed_covered_member_below_min_confidence_may_drop"),
        (TestStaleDecisions59, "test_cr01_edit_beside_the_second_copy_reasks"),
        (TestStaleDecisions59, "test_cr01_multipass_second_copy_stays_tracked"),
        (TestStaleDecisions59, "test_c59_cr01_edit_at_45_keeps_decision"),
        (TestStaleDecisions59,
         "test_cr02_edit_beside_the_second_sidecar_reasks"),
        (TestStaleDecisions59,
         "test_cr02_redecision_after_merge_reads_current"),
        (TestStaleDecisions59, "test_cr02_merge_does_not_mutate_state"),
        (TestStaleDecisions59,
         "test_cr02_pooled_prior_carries_the_latest_owed_stamp"),
        (TestStaleDecisions59,
         "test_cr04_removed_guard_beside_covered_member_reasks"),
        (TestStaleDecisions59, "test_c59_cr04_edit_at_line_20_keeps_decision"),
        (TestStaleDecisions59,
         "test_g59_kept_open_copy_from_another_identity_lends_no_stamp"),
        (TestStaleDecisions59,
         "test_k59_edited_kept_open_row_keeps_its_own_owed_stamp"),
        (TestStaleDecisions59,
         "test_l59_edited_kept_open_row_is_judged_at_its_own_line"),
        (TestStaleDecisions59,
         "test_m59_member_with_own_obligation_reasks_itself_not_the_row"),
        (TestStaleDecisions59, "test_n59_fresh_member_is_not_evidence_for_the_row"),
        (TestStaleDecisions59, "test_sp59_cr01_spot_is_the_other_copy"),
        (TestStaleDecisions59, "test_sp59_cr04_spot_is_the_grouped_member"),
        (TestStaleDecisions59,
         "test_sp59_cr02_merged_stamp_names_the_other_sidecar"),
        (TestStaleDecisions59, "test_sp59_three_copies_lowest_line_plus_count"),
        (TestStaleDecisions59, "test_sp59_quiet_pass_keeps_the_spots"),
        (TestStaleDecisions59, "test_sp59_malformed_spots_read_as_none"),
        (TestStaleDecisions59, "test_cw59_cr01_card_names_the_other_copy"),
        (TestStaleDecisions59,
         "test_cw59_cr04_card_names_the_grouped_member"),
        (TestStaleDecisions59, "test_cw59_cr02_card_names_the_other_sidecar"),
        (TestStaleDecisions59,
         "test_cw59_three_copies_card_names_lowest_line_and_count"),
        (TestStaleDecisions59,
         "test_cw59_same_spot_reopen_keeps_the_plain_wording"),
        (TestStaleDecisions59,
         "test_cw59_dmc_card_keeps_the_deferred_member_visible"),
        (TestStaleDecisions59, "test_cw59_card_reads_spots_from_carry_state"),
    )

    def _failures(self):
        """The _ROW_TESTS that fail, by short prefix (`test_s1_`, `test_b_`,
        `test_w1_`, `test_control_`) and by full name; an error (not a
        failure) fails here."""
        failed = set()
        for cls, name in self._ROW_TESTS:
            res = unittest.TestResult()
            cls(name).run(res)
            self.assertEqual(res.errors, [], name)
            if res.failures:
                failed.add(name[:name.index("_", len("test_")) + 1])
                failed.add(name)
        return failed

    # The row tests that need carry_state's read-side merge (CR-02): red when
    # it is off, whatever the scorer does.
    _READ_MERGE_ONLY = frozenset((
        "test_cr02_",
        "test_cr02_edit_beside_the_second_sidecar_reasks",
        "test_cr02_redecision_after_merge_reads_current",
        "test_sp59_",
        "test_sp59_cr02_merged_stamp_names_the_other_sidecar",
        "test_cw59_",
        "test_cw59_cr02_card_names_the_other_sidecar"))

    def _run_mutant(self, name, old, new, read_merge=True):
        """Failures of _ROW_TESTS with the whole scorer run from `score.py`
        with `old` replaced by `new`; asserts `old` is unique and the row
        tests are green unmutated.

        With `read_merge=False` both runs read the state without
        carry_state's `_merge_nearby`, so a producer-side guard the read-side
        merge would also cover is measured on its own (defense in depth: each
        layer keeps its own lock). The baseline is then exactly
        _READ_MERGE_ONLY, which is subtracted from the result."""
        import contextlib
        from unittest import mock
        from test_confirmed_fix import CARRY_STATE_PY, SCORE_PY, _mutant
        with open(SCORE_PY, "r", encoding="utf-8") as fh:
            src = fh.read()
        self.assertEqual(src.count(old), 1, "mutation target not unique")
        mod = _mutant(SCORE_PY, name, old, new)
        if read_merge:
            reader, baseline = contextlib.nullcontext(), set()
        else:
            no_merge = _mutant(CARRY_STATE_PY, "cs_no_merge_" + name,
                               "records = _merge_nearby(records, rows + sidecars)",
                               "records = list(records)")
            reader = mock.patch.object(carry_state, "_check_state",
                                       no_merge._check_state)
            baseline = set(self._READ_MERGE_ONLY)
        with reader:
            self.assertEqual(self._failures(), baseline)
            with mock.patch.object(score, "run", mod.run):
                return self._failures() - baseline

    def test_deferral_kind_gate_keeps_a_dismissed_member_open(self):
        """D-20 / WR-02 kind gate: only a member covered by one of the
        owner's DEFERRED hashes is indexed. Without `stored_hash in
        deferred_hashes` a dismissed covered member below threshold is kept
        open too (dismissed lock trips); the deferred case is unaffected."""
        failed = self._run_mutant(
            "score_d20_no_kind_gate",
            "and stored_hash in deferred_hashes", "and True")
        self.assertIn("test_dismissed_", failed)
        self.assertNotIn("test_deferred_", failed)

    def test_no_synthesized_entry_drops_the_deferred_member(self):
        """D-20 / WR-02: without the synthesized carried_obligations entry
        the deferred covered member has no row and leaves the open set (the
        57-20 red returns); the dismiss lock and the split stamp (s1) are
        unaffected."""
        failed = self._run_mutant(
            "score_d20_no_entry",
            "carried_obligations[id(m)] = _covered_entry("
            "m, deferred_covered[id(m)], capped_by_id[id(m)])",
            "pass")
        self.assertIn("test_deferred_", failed)
        self.assertNotIn("test_dismissed_", failed)
        self.assertNotIn("test_s1_", failed)

    def test_min_confidence_no_synthesized_entry_drops_the_deferred_member(
            self):
        """D-20 / D-06 (DEFR-01): without the synthesized entry on the
        min_confidence branch, a deferred covered member below the floor has
        no row and leaves the open set; the dismiss control, a registered
        record's plain "below-min-confidence" row (p3) and the sub-threshold
        deferral are unaffected."""
        failed = self._run_mutant(
            "score_d20_min_conf_no_entry",
            "carried_obligations[id(m)] = _covered_entry("
            "m, deferred_covered[id(m)], 0)",
            # `continue` skips the paired append too: the member is filtered
            # and nothing keeps it, exactly the pre-D-20 drop.
            "continue")
        self.assertIn("test_dmc_", failed)
        self.assertNotIn("test_dmx_", failed)
        self.assertNotIn("test_p3_", failed)
        self.assertNotIn("test_deferred_", failed)

    def test_spots_not_recorded_loses_the_other_copy_line(self):
        """D-04 / D-05: without recording `nearby_spots` on the fresh stamp
        the card can no longer name the other copy (cr01), the grouped
        member (cr04), the lowest of several spots or the carried spot on a
        quiet pass. The re-asks themselves are unaffected (spots are
        presentation data), and so is CR-02's spot, which carry_state
        derives at read time from the lifted stamp."""
        failed = self._run_mutant(
            "score_spots_not_recorded", 'cur["nearby_spots"] = spots', "pass")
        self.assertIn("test_sp59_", failed)
        for name in ("test_sp59_cr01_spot_is_the_other_copy",
                     "test_sp59_cr04_spot_is_the_grouped_member",
                     "test_sp59_three_copies_lowest_line_plus_count",
                     "test_sp59_quiet_pass_keeps_the_spots"):
            self.assertIn(name, failed)
        self.assertNotIn("test_sp59_cr02_merged_stamp_names_the_other_sidecar",
                         failed)
        self.assertNotIn("test_sp59_malformed_spots_read_as_none", failed)
        # The card can no longer name those spots either; CR-02's derived
        # spot, the same-spot control and the deferred note are unaffected.
        self.assertIn("test_cw59_", failed)
        for name in ("test_cw59_cr01_card_names_the_other_copy",
                     "test_cw59_cr04_card_names_the_grouped_member",
                     "test_cw59_three_copies_card_names_lowest_line_and_count"):
            self.assertIn(name, failed)
        for name in ("test_cw59_cr02_card_names_the_other_sidecar",
                     "test_cw59_same_spot_reopen_keeps_the_plain_wording",
                     "test_cw59_dmc_card_keeps_the_deferred_member_visible"):
            self.assertNotIn(name, failed)
        self.assertNotIn("test_cr01_", failed)
        self.assertNotIn("test_cr04_", failed)

    def test_kept_open_covered_row_without_carried_is_not_stamped(self):
        """D-20 with D-17: the kept-open row of a deferred covered member
        has no prior snapshot, so only `carried` (some carried record hashes
        to the row; the covered member is itself one) lets the split pass's
        edit stamp it. Without it the row reads current, the deferral closes
        it and it is not outstanding; the dismiss lock and a real
        obligation's kept-open row (p3, prior snapshot) are unaffected."""
        failed = self._run_mutant(
            "score_d20_no_carried", "carried=bool(same))", "carried=False)")
        self.assertIn("test_deferred_", failed)
        self.assertNotIn("test_dismissed_", failed)
        self.assertNotIn("test_p3_", failed)

    def test_carried_statuses_without_needs_recheck_loses_the_low_entropy_split(
            self):
        """WR-01 arm 1: without `needs-recheck` in _CARRIED_STATUSES the
        hash-preserving needs-recheck split row (w1) is no longer carried, so
        the neighbour's fix is lost; a persisted split (s1) and the seed
        guard (w2) are unaffected."""
        failed = self._run_mutant(
            "score_carried_no_recheck",
            '_CARRIED_STATUSES = ("persisted", "needs-recheck")',
            '_CARRIED_STATUSES = ("persisted",)')
        self.assertIn("test_w1_", failed)
        self.assertNotIn("test_s1_", failed)
        self.assertNotIn("test_w2_", failed)

    def test_seed_without_hash_equality_inherits_a_foreign_stamp(self):
        """WR-01 arm 2 / IN-01: the one hash gate every prior source passes
        (`o.get("stable_hash") == survivor["stable_hash"]`). Without it the
        old record's owed stamp reaches the edited finding's new row, both
        through an edited lead member's obligation (w2) and through an edited
        carried lead's own snapshot (in01); the same-hash priors (s3, d) are
        unaffected."""
        failed = self._run_mutant(
            "score_seed_no_hash",
            'o.get("stable_hash") == survivor["stable_hash"]',
            "True")
        self.assertIn("test_w2_", failed)
        self.assertIn("test_in01_", failed)
        self.assertNotIn("test_s3_", failed)
        self.assertNotIn("test_d_", failed)

    def test_carried_from_lead_only_loses_the_same_lane_rereport(self):
        """Carried-from-any-copy: reading carried-ness off the lead only
        (the pre-fix rule) instead of `row_carried = bool(same_hash)` loses
        the inherited split led by a fresh same-lane re-report (b, nothing to
        seed); the carried-lead control and the seeded owed stamp (d) are
        unaffected."""
        failed = self._run_mutant(
            "score_carried_lead_only",
            "row_carried = bool(same_hash)",
            "row_carried = survivor.get(\"status\") in _CARRIED_STATUSES")
        self.assertIn("test_b_", failed)
        self.assertNotIn("test_control_", failed)
        self.assertNotIn("test_d_", failed)

    def test_index_read_after_filtering_loses_the_dropped_twin(self):
        """Index before every filter (57-REVIEW-GAPS3.md CR-02): when the row
        reads only the carried copies that reached scoring (the pre-fix rule,
        `same_hash` restricted to scored_members), the carried twin the
        min_confidence filter dropped takes its owed re-ask with it (p3); a
        twin that reaches scoring (d) and a split led by the obligation
        member itself (s3) are unaffected."""
        failed = self._run_mutant(
            "score_seed_lead_only",
            'same_hash = carried_by_hash.get(survivor["stable_hash"], ())',
            'same_hash = [e for e in carried_by_hash.get(survivor["stable_hash"], ()) '
            'if any(e[0] is t[1] for t in scored_members)]')
        self.assertIn("test_p3_", failed)
        self.assertNotIn("test_d_", failed)
        self.assertNotIn("test_s3_", failed)

    def test_nearby_judged_at_the_lead_only_loses_the_other_copy(self):
        """CR-01 / CR-04 nearby at every copy and covered member: judging
        nearby at the row's lead line only loses the edit beside a carried
        same-hash copy at another line across lanes (p1) and the removed
        guard beside a covered member (cr04); the control where the carried
        copy leads (q1) and the inherited split (s1) are unaffected. Measured
        without the read-side merge, which also lifts p1's other-copy stamp."""
        failed = self._run_mutant(
            "score_nearby_lead_only",
            "row_nearby = _any_nearby([r for r, _ in same_hash] + covered_m, "
            "stamp_ranges)",
            "row_nearby = _any_nearby([survivor], stamp_ranges)",
            read_merge=False)
        self.assertIn("test_p1_", failed)
        self.assertIn("test_cr04_", failed)
        self.assertNotIn("test_q1_", failed)
        self.assertNotIn("test_s1_", failed)

    def test_line_tie_break_dropped_makes_the_lead_arrival_dependent(self):
        """CR-01 arrival order: without the line as the member sort's final
        tie-break, two fully tied same-lane records of one identity are led by
        whichever arrived first, so the [12, 10] order leads at line 12 (p2's
        lead marker); the cross-lane copy (p1) and the dropped twin (p3) are
        unaffected."""
        failed = self._run_mutant(
            "score_no_line_tie_break",
            '_as_line(t[1].get("line")) or 0,',
            "0,")
        self.assertIn("test_p2_", failed)
        self.assertNotIn("test_p1_", failed)
        self.assertNotIn("test_p3_", failed)

    def test_prior_rank_first_wins_loses_the_latest_stamp(self):
        """D-19 latest stamp: the pooled prior is ranked, never positional.
        In the pooled-prior fixture's pass 3 the line-10 kept-open row's
        candidates arrive as [line-10 sidecar (unstamped), line-30 sidecar
        (nearby_at 2), its own obligation (unstamped)], so taking the first
        candidate hands the line-10 row — the record carry_state reads — no
        stamp; the dropped twin (p3) and the same-lane re-report (d) are
        unaffected."""
        failed = self._run_mutant(
            "score_prior_first_wins",
            "return min(candidates, key=_prior_rank)",
            "return candidates[0]")
        self.assertIn("test_cr02_pooled_prior_carries_the_latest_owed_stamp",
                      failed)
        self.assertNotIn("test_p3_", failed)
        self.assertNotIn("test_d_", failed)

    def test_kept_open_hash_dedup_loses_the_second_copy(self):
        """CR-01 multi-pass: kept-open rows are emitted once per dropped
        record, not once per hash. Marking each emitted hash visible again
        keeps only the first copy, so the second copy leaves tracking after a
        quiet pass (cr01); the deferred and dismissed kept-open locks are
        unaffected."""
        failed = self._run_mutant(
            "score_ko_hash_dedup",
            '        row["members"] = members\n        rows.append(row)\n',
            '        row["members"] = members\n'
            '        visible.add(obl["stable_hash"])\n        rows.append(row)\n')
        self.assertIn("test_cr01_multipass_second_copy_stays_tracked", failed)
        self.assertNotIn("test_deferred_", failed)
        self.assertNotIn("test_dismissed_", failed)

    def test_kept_open_own_line_only_loses_the_other_copy(self):
        """CR-01: a kept-open row is judged at every carried copy's line.
        Judging its own line only loses the edit beside the second copy
        (cr01); the edit outside both windows (c59) is unaffected. Measured
        without the read-side merge, which also lifts the line-30 row's
        stamp onto the line-10 representative."""
        failed = self._run_mutant(
            "score_ko_own_line_only",
            "_any_nearby([row] + [r for r, _ in same], changed_line_ranges)",
            "_any_nearby([row], changed_line_ranges)", read_merge=False)
        self.assertIn("test_cr01_edit_beside_the_second_copy_reasks", failed)
        self.assertNotIn("test_c59_", failed)

    def test_kept_open_copies_only_loses_an_edited_row_own_line(self):
        """A kept-open row whose working record re-hashed elsewhere (its own
        line was edited) has no carried copy under its hash; judging the
        copies only loses the change beside its own line (l59)."""
        failed = self._run_mutant(
            "score_ko_copies_only",
            "_any_nearby([row] + [r for r, _ in same], changed_line_ranges)",
            "_any_nearby([r for r, _ in same], changed_line_ranges)")
        self.assertIn("test_l59_", failed)
        self.assertNotIn("test_cr01_", failed)

    def test_kept_open_prior_not_pooled_loses_the_latest_stamp(self):
        """D-19 at the kept-open site: the row's prior is pooled over every
        carried copy. Reading its own obligation only loses the stamp owed
        at the other copy's sidecar (cr02 pooled)."""
        failed = self._run_mutant(
            "score_ko_prior_not_pooled",
            'row["snapshot"] = _pooled_prior(candidates)',
            'row["snapshot"] = obl.get("snapshot")')
        self.assertIn("test_cr02_pooled_prior_carries_the_latest_owed_stamp",
                      failed)
        self.assertNotIn("test_k59_", failed)

    def test_kept_open_own_obligation_not_a_candidate_loses_its_stamp(self):
        """The kept-open row's own obligation is always a prior candidate.
        Without it, a row whose record re-hashed elsewhere (no carried copy
        under its hash) loses the re-ask it already owed (k59)."""
        failed = self._run_mutant(
            "score_ko_own_not_candidate",
            '        if isinstance(obl.get("snapshot"), dict):\n'
            '            candidates.append(obl["snapshot"])\n',
            "")
        self.assertIn("test_k59_", failed)
        self.assertNotIn("test_cr02_pooled_prior_carries_the_latest_owed_stamp",
                         failed)

    def test_kept_open_seed_without_hash_equality_inherits_a_foreign_stamp(self):
        """IN-01 at the kept-open site: a copy whose own line was edited
        into the row's identity is a different finding; without the one
        hash gate its stored stamp reaches the decided row (g59); the
        same-hash pooled prior (cr02 pooled) is unaffected."""
        failed = self._run_mutant(
            "score_ko_seed_no_hash",
            'and o.get("stable_hash") == obl["stable_hash"]', "and True")
        self.assertIn("test_g59_", failed)
        self.assertNotIn("test_cr02_pooled_prior_carries_the_latest_owed_stamp",
                         failed)

    def test_covered_members_not_judged_loses_the_covered_guard(self):
        """CR-04: a row is judged at its covered members' lines. Without them
        the guard removed beside the covered finding is lost (cr04); the
        fresh-lead negative (s4), the cross-lane copy (p1) and the far edit
        (c59) are unaffected."""
        failed = self._run_mutant(
            "score_covered_not_judged",
            "+ covered_m, stamp_ranges)", "+ [], stamp_ranges)")
        self.assertIn("test_cr04_", failed)
        self.assertNotIn("test_s4_", failed)
        self.assertNotIn("test_p1_", failed)
        self.assertNotIn("test_c59_", failed)

    def test_covered_members_with_own_obligation_judged_reasks_the_row(self):
        """D-16 scope: a member carrying its own obligation is re-asked
        through its own sidecar, not through the row. Judging the row at it
        too re-asks the row decision (m59); CR-04 is unaffected."""
        failed = self._run_mutant(
            "score_covered_with_obligation",
            "if id(m) not in carried_obligations\n"
            "                     and m.get(\"status\")",
            "if True\n                     and m.get(\"status\")")
        self.assertIn("test_m59_", failed)
        self.assertNotIn("test_cr04_", failed)

    def test_fresh_members_judged_reasks_on_first_raise(self):
        """D-21 / D-01: a member first raised this pass is not new evidence.
        Judging the row at fresh members re-asks a decided row by the change
        the newcomer was raised on (n59); CR-04 is unaffected."""
        failed = self._run_mutant(
            "score_fresh_members_judged",
            'and m.get("status") in _CARRIED_STATUSES]', "and True]")
        self.assertIn("test_n59_", failed)
        self.assertNotIn("test_cr04_", failed)

    def test_survivor_own_line_judged_stamps_a_new_copy(self):
        """D-21 / D-01 lock: a FRESH survivor's own line is not judged, so a
        new identical copy raised beside a change does not re-ask the
        decision (p4); the covered-member guard (cr04) is unaffected."""
        failed = self._run_mutant(
            "score_survivor_judged",
            "_any_nearby([r for r, _ in same_hash] + covered_m",
            "_any_nearby([survivor] + [r for r, _ in same_hash] + covered_m")
        self.assertIn("test_p4_", failed)
        self.assertNotIn("test_cr04_", failed)


if __name__ == "__main__":
    unittest.main()

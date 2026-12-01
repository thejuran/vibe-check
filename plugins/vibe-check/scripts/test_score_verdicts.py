"""Scorer tests for the snapshot, pass-3 verdicts, kept-open leads,
needs-verification admission and carry, rollback compatibility, nearby_at and
obligation-preserving dedup.

Split out of test_score.py so no plugin file exceeds the 256 KiB size at which
the plugin directory review may hold a submission. The test classes are moved
unchanged; every helper, constant and fixture they use stays in test_score.py
and is imported from there by name.
"""

import copy
import io
import json
import os
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import carry_state  # noqa: E402
import replay  # noqa: E402
import score  # noqa: E402
import state_shape  # noqa: E402
import statepath  # noqa: E402
from test_score import (  # noqa: E402  (helpers stay in the host)
    GOLDEN_DIGEST,
    OLD_CARRY_STATE_BLOB,
    OLD_FINALIZE_GATE_BLOB,
    OLD_STATEPATH_BLOB,
    OLD_STATE_ALL_PROSE_BLOB,
    OLD_STATE_PROSE_BLOB,
    PRE_D05_SCORER_BLOB,
    PRE_SNAPSHOT_SCORER_BLOB,
    SCORE_PY,
    _ARCH_FILE,
    _ARCH_PASS1_HASH_PREFIX,
    _BUGS_FILE,
    _FUTURE_SCHEMA,
    _JOINED,
    _KO_RANGES,
    _KO_STORED,
    _NA_HIT,
    _NV_CODE,
    _NV_FILE,
    _NV_FIRST,
    _NV_OPEN,
    _NV_PHASE_ID,
    _NV_TITLE,
    _Q_RANGES,
    _SNAP_QUIET,
    _SNAP_RANGES,
    _arch_lead_rows,
    _blob_module,
    _blob_text,
    _carried,
    _decision_for,
    _downgrade_phase53,
    _downgrade_phase53_files,
    _hl,
    _hl_env,
    _ko_all_titles,
    _ko_find,
    _ko_next_cf,
    _ko_pass1,
    _ko_reasons,
    _ko_req,
    _ko_rows,
    _ko_scored,
    _na_forge,
    _na_keep_carry,
    _na_kept_open,
    _na_obligation,
    _na_pass1,
    _na_pass2,
    _na_refresh_carry,
    _na_row,
    _na_survivor_stamp,
    _nonempty,
    _nv,
    _nv_cf,
    _nv_counts,
    _nv_env,
    _nv_rows,
    _nv_state,
    _od_c,
    _od_check,
    _od_dup,
    _od_pass1,
    _od_scenario,
    _old_collect,
    _open_rows,
    _p45_carryforward,
    _p45_leads,
    _p45_next_cf,
    _p45_recheck,
    _p45_request,
    _pairs,
    _pass3_envelope,
    _pass_entry,
    _phase45_pass2,
    _q,
    _rows,
    _sha,
    _six,
    _snap_cf,
    _snap_run,
    _verdict_rejections,
    _write_json,
    make_finding,
)


class TestSnapshot(unittest.TestCase):

    def _row(self, result):
        self.assertEqual(len(result["findings"]), 1, result)
        return result["findings"][0]

    def _carried_with_snapshot(self, at_pass=1, canonical="  x = 1", env_over=None,
                               **cf_over):
        # Re-score once without a snapshot to learn this pass's band, then hand
        # the carried entry a pass-1 snapshot that equals this pass's values.
        probe = self._row(_snap_run([_snap_cf(canonical=canonical, **cf_over)],
                                    **(env_over or {})))
        snap = {"at_pass": at_pass, "file": probe["file"], "line": probe["line"],
                "canonical_line_content": probe["canonical_line_content"],
                "band": probe["band"]}
        return probe, snap

    def test_new_finding_gets_this_pass_snapshot(self):
        f = make_finding(id="n1", line=10, agent_confidence=65,
                         canonical_line_content="  x = 1",
                         source_window=["a", "b", "c", "d", "e"])
        row = self._row(_snap_run(findings=[f], pass_number=3))
        self.assertEqual(row["snapshot"], {
            "at_pass": 3, "file": row["file"], "line": row["line"],
            "canonical_line_content": row["canonical_line_content"],
            "band": row["band"]})
        self.assertEqual(row["snapshot"]["canonical_line_content"], "  x = 1")

    def test_new_finding_without_canonical_records_none(self):
        f = make_finding(id="n2", line=10, agent_confidence=65,
                         source_window=["a", "b", "c", "d", "e"])
        row = self._row(_snap_run(findings=[f], pass_number=1))
        self.assertIsNone(row["snapshot"]["canonical_line_content"])
        self.assertEqual(row["snapshot"]["at_pass"], 1)

    def test_unchanged_carried_keeps_older_snapshot(self):
        # A quiet pass: this pass's incremental diff does not reach line 10 or
        # the lines beneath it (a change there stamps `nearby_at`, TestNearbyAt).
        probe, snap = self._carried_with_snapshot(env_over=_SNAP_QUIET)
        self.assertEqual(probe["status"], "persisted")
        # The stored stable_hash is the row's own (an unchanged line keeps its
        # hash): a carried snapshot is a prior only under the row's hash.
        row = self._row(_snap_run([_snap_cf(snapshot=snap, stable_hash=probe["stable_hash"])],
                                  **_SNAP_QUIET))
        # The carried status is persisted (input said "new"): status is NOT a
        # snapshot component, band is.
        self.assertEqual(row["status"], "persisted")
        self.assertEqual(row["snapshot"], snap)
        self.assertEqual(row["snapshot"]["at_pass"], 1)

    def test_edited_line_refreshes_snapshot(self):
        _, snap = self._carried_with_snapshot()
        row = self._row(_snap_run([_snap_cf(canonical="  x = 2", snapshot=snap)]))
        self.assertEqual(row["snapshot"]["at_pass"], 2)
        self.assertEqual(row["snapshot"]["canonical_line_content"], "  x = 2")

    def test_band_move_refreshes_snapshot(self):
        probe, snap = self._carried_with_snapshot()
        moved = dict(snap, band="critical" if probe["band"] != "critical" else "warning")
        row = self._row(_snap_run([_snap_cf(snapshot=moved)]))
        self.assertEqual(row["snapshot"]["at_pass"], 2)
        self.assertEqual(row["snapshot"]["band"], row["band"])

    def test_moved_line_refreshes_snapshot(self):
        _, snap = self._carried_with_snapshot()
        row = self._row(_snap_run([_snap_cf(snapshot=dict(snap, line=11))]))
        self.assertEqual(row["snapshot"]["at_pass"], 2)
        self.assertEqual(row["snapshot"]["line"], 10)

    def test_malformed_prior_snapshot_refreshes(self):
        _, snap = self._carried_with_snapshot()
        bad = [["not", "a", "dict"], {k: v for k, v in snap.items() if k != "at_pass"},
               dict(snap, at_pass=True), dict(snap, at_pass="1"), None]
        for prior in bad:
            with self.subTest(prior=prior):
                row = self._row(_snap_run([_snap_cf(snapshot=prior)]))
                self.assertEqual(row["snapshot"]["at_pass"], 2)
                self.assertIsInstance(row["snapshot"], dict)

    def test_fragment_current_code_keeps_snapshot(self):
        # Pitfall 1: current_code quotes a fragment, so its first line never
        # equals HEAD and the carry status reads needs-recheck on an untouched
        # line. The snapshot keys on HEAD canonical, so it is kept.
        frag = dict(current_code="fragment of the line")
        probe, snap = self._carried_with_snapshot(env_over=_SNAP_QUIET, **frag)
        self.assertEqual(probe["status"], "needs-recheck")
        row = self._row(_snap_run([_snap_cf(snapshot=snap, **frag)], **_SNAP_QUIET))
        self.assertEqual(row["status"], "needs-recheck")
        self.assertEqual(row["snapshot"]["at_pass"], 1)

    def test_members_never_carry_snapshot(self):
        a = _hl("a", "security", "injection", 10, 80, "inj")
        b = _hl("b", "bugs", "logic-error", 11, 80, "logic")
        r = score.run(_hl_env([a, b], {"src/a.py": [[8, 14]]}, pass_number=1))
        row = r["findings"][0]
        self.assertIn("snapshot", row)
        self.assertEqual(len(row["members"]), 2)
        for m in row["members"]:
            self.assertNotIn("snapshot", m)
        self.assertNotIn("snapshot", score.MEMBER_KEYS)
        self.assertNotIn("kept_open", score.MEMBER_KEYS)

    def test_audit_rows_carry_snapshot(self):
        f = make_finding(id="aud", line=10, agent_confidence=90,
                         source_window=["a", "# vibe-ignore", "c", "d", "e"])
        r = _snap_run(findings=[f], pass_number=4)
        audits = [x for x in r["findings"] if x["status"] == "audit"]
        self.assertEqual(len(audits), 1)
        snap = audits[0]["snapshot"]
        self.assertEqual(snap["at_pass"], 4)
        self.assertIsNone(snap["canonical_line_content"])
        self.assertEqual(snap["band"], "low")
        self.assertEqual((snap["file"], snap["line"]), (audits[0]["file"], audits[0]["line"]))

    def test_bad_pass_number_gives_none_at_pass(self):
        f = make_finding(id="pn", line=10, agent_confidence=65,
                         source_window=["a", "b", "c", "d", "e"])
        for pn in (None, True, "3", 3.0):
            with self.subTest(pass_number=pn):
                row = self._row(_snap_run(findings=[dict(f)], pass_number=pn))
                self.assertIsNone(row["snapshot"]["at_pass"])
        env = {"command": "review", "changed_line_ranges": _SNAP_RANGES,
               "findings": [dict(f)]}
        self.assertIsNone(self._row(score.run(env))["snapshot"]["at_pass"])

    def test_carried_kept_open_marker_is_dropped(self):
        row = self._row(_snap_run([_snap_cf(kept_open="sub-threshold")]))
        self.assertNotIn("kept_open", row)


class TestSnapshotByteSafety(unittest.TestCase):
    """Apart from the added `snapshot`, output is byte-identical to the scorer
    before the snapshot/verdict change, and no `resolved` key appears."""

    @classmethod
    def setUpClass(cls):
        cls.old = replay.load_scorer("blob:" + PRE_SNAPSHOT_SCORER_BLOB)

    def _envelopes(self):
        out_shape = {"command": "review", "all_mode": False, "pass_number": 1,
                     "changed_line_ranges": {"src/a.py": [[8, 14]]}, "carryforward": [],
                     "findings": [make_finding(id="g-001", line=10,
                                               source_window=["a", "b", "c", "d", "e"])]}
        hl = _hl_env([_hl("a", "bugs", "logic-error", 77, 93, "logic"),
                      _hl("b", "security", "ssrf", 78, 82, "ssrf"),
                      _hl("c", "impact", "blast-radius", 80, 92, "blast")],
                     {"src/a.py": [[77, 85]]})
        golden = {"command": "review", "pass_number": 2,
                  "changed_line_ranges": {"src/a.py": [[8, 14]]},
                  "carryforward": [_snap_cf(), _snap_cf(id="gone", line=40, canonical=None)],
                  "findings": [make_finding(id="aud", line=12, agent_confidence=90,
                                            source_window=["a", "vibe-ignore", "c", "d", "e"])]}
        return {"output_shape": out_shape, "hl_env": hl, "carryforward": golden}

    def test_outputs_identical_except_snapshot(self):
        for name, env in self._envelopes().items():
            with self.subTest(envelope=name):
                new = score.run(json.loads(json.dumps(env)))
                old = self.old.run(json.loads(json.dumps(env)))
                self.assertNotIn("resolved", new)
                self.assertTrue(new["findings"])
                for f in new["findings"]:
                    self.assertIn("snapshot", f)
                    f.pop("snapshot")
                self.assertEqual(json.dumps(new, sort_keys=True),
                                 json.dumps(old, sort_keys=True))

    def test_golden_digest_unmoved(self):
        self.assertEqual(score.stable_hash("src/a.py", "  x = 1", "some bug"),
                         self.old.stable_hash("src/a.py", "  x = 1", "some bug"))


class TestVerdictPhase45Fixture(unittest.TestCase):
    """R1: the Phase-45 loop (both agents said RESOLVED, both rows re-surfaced
    as needs-recheck) no longer reproduces at the scorer."""

    def test_fixture_reproduces_the_loop_without_verdicts(self):
        leads = _p45_leads()
        self.assertEqual(sorted(leads), ["arch-001", "bugs-001"])
        self.assertEqual(leads["arch-001"]["band"], "warning")
        self.assertEqual(leads["bugs-001"]["band"], "medium")
        r = score.run(_pass3_envelope(verdicts=[]))
        self.assertNotIn("resolved", r)
        for lid in ("arch-001", "bugs-001"):
            lead = leads[lid]
            rows = [f for f in r["findings"] if f["stable_hash"] == lead["stable_hash"]]
            self.assertEqual(len(rows), 1, lid)
            self.assertEqual(rows[0]["status"], "needs-recheck")
            self.assertEqual(rows[0]["band"], lead["band"])

    def test_token_matched_verdicts_resolve_both_leads(self):
        leads = _p45_leads()
        r = score.run(_pass3_envelope())
        self.assertEqual(len(r["resolved"]), 2)
        by_hash = {x["stable_hash"]: x for x in r["resolved"]}
        self.assertEqual(set(by_hash), {leads["arch-001"]["stable_hash"],
                                        leads["bugs-001"]["stable_hash"]})
        arch = by_hash[leads["arch-001"]["stable_hash"]]
        self.assertEqual(arch["resolution"], {
            "source": "recheck", "agents": ["architecture"], "verdict": "resolved",
            "head_sha": "50f9932e", "at_pass": 3, "reason": "line rewritten by d2e6887"})
        self.assertEqual((arch["file"], arch["line"], arch["agent"], arch["band"]),
                         (_ARCH_FILE, 74, "architecture", "warning"))
        bugs = by_hash[leads["bugs-001"]["stable_hash"]]
        self.assertEqual(bugs["resolution"]["agents"], ["bugs"])
        self.assertEqual(bugs["resolution"]["reason"], "gate prose now matches")
        self.assertEqual(_verdict_rejections(r), [])
        for file, line in ((_ARCH_FILE, 74), (_BUGS_FILE, 38)):
            for row in _open_rows(r, file, line):
                self.assertFalse(row["band"] in ("critical", "warning", "medium")
                                 and row["status"] == "needs-recheck", row)

    def test_resolved_records_fit_the_persisted_schema(self):
        with open(_FUTURE_SCHEMA) as fh:
            schema = json.load(fh)
        r = score.run(_pass3_envelope())
        for rec in r["resolved"]:
            self.assertEqual(state_shape.check_resolved_record(rec, schema), [])

    def test_resolved_lead_does_not_take_its_members(self):
        # arch-001 absorbed a second architecture finding and a bugs finding at
        # the same line. Neither was asked about (R1 names the lead's identity,
        # R2 a different file), so both are still scored on their own facts.
        r = score.run(_pass3_envelope())
        resolved_titles = {x["title"] for x in r["resolved"]}
        members = [m for m in _p45_leads()["arch-001"]["members"]
                   if m["title"] != _p45_leads()["arch-001"]["title"]]
        self.assertEqual(len(members), 2)
        for m in members:
            self.assertNotIn(m["title"], resolved_titles)
            seen = ([f for f in r["findings"] if f["title"] == m["title"]]
                    + [x for x in r["filtered"] if x.get("title") == m["title"]]
                    + [x for x in r["fixed_since_last"] if x.get("title") == m["title"]])
            self.assertTrue(seen, m["title"])
            # Not folded into the resolved lead (the two members may still
            # group with each other at their shared line).
            lead_hash = _p45_leads()["arch-001"]["stable_hash"]
            self.assertFalse(any(x.get("reason") == "absorbed-into: " + lead_hash
                                 for x in seen))


class TestVerdictGuard(unittest.TestCase):
    """Every guard leg: a mutation of the fixture replay that must leave the
    lead open as needs-recheck AND report exactly one fixed reason."""

    def _arch_hash(self):
        return _p45_leads()["arch-001"]["stable_hash"]

    def _assert_rejected(self, env, reason, status="needs-recheck"):
        r = score.run(env)
        self.assertNotIn("resolved", r)
        rows = _arch_lead_rows(r)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], status)
        self.assertEqual([x["reason"] for x in _verdict_rejections(r)], [reason])
        return r

    def _arch_only(self, verdicts, requests=None, **over):
        return _pass3_envelope(
            recheck_requests=requests if requests is not None
            else [_p45_request("R1", "arch-001")],
            verdicts=verdicts, **over)

    def test_unrequested_token(self):
        r = self._assert_rejected(self._arch_only([_p45_recheck("R9", "architecture")]),
                                  "verdict: unrequested token")
        self.assertIsNone(_verdict_rejections(r)[0]["file"])

    def test_agent_not_asked(self):
        r = self._assert_rejected(self._arch_only([_p45_recheck("R1", "security")]),
                                  "verdict: agent not asked")
        rej = _verdict_rejections(r)[0]
        self.assertEqual((rej["file"], rej["line"]), (_ARCH_FILE, 74))

    def test_record_not_carried(self):
        req = _p45_request("R1", "arch-001", file="src/elsewhere.py", line=3)
        self._assert_rejected(self._arch_only([_p45_recheck("R1", "architecture")], [req]),
                              "verdict: record not carried")

    def test_stale_request_hash_is_not_the_carried_record(self):
        # Pitfall 2: the pass-1 hash (ddca…) is not the CARRIED record's hash.
        state = _phase45_pass2()
        old = [f["stable_hash"] for f in state["passes"][0]["findings"]
               if f["stable_hash"].startswith(_ARCH_PASS1_HASH_PREFIX)]
        self.assertEqual(len(old), 1)
        req = _p45_request("R1", "arch-001", stable_hash=old[0])
        self._assert_rejected(self._arch_only([_p45_recheck("R1", "architecture")], [req]),
                              "verdict: record not carried")

    def test_persisted_record_cannot_be_recheck_resolved(self):
        # canonical == current_code first line => persisted; A4: a persisted
        # line needs an owner decision or a fix-obsolete, not a recheck.
        lead = _p45_leads()["arch-001"]
        head = {"arch-001": lead["current_code"].splitlines()[0]}
        req = _p45_request("R1", "arch-001", stable_hash=None)
        self._assert_rejected(
            self._arch_only([_p45_recheck("R1", "architecture")], [req],
                            head_override=head),
            "verdict: record not needs-recheck", status="persisted")

    def test_still_applies_changes_nothing(self):
        r = score.run(self._arch_only([_p45_recheck("R1", "architecture",
                                                    verdict="still-applies")]))
        self.assertNotIn("resolved", r)
        self.assertEqual(_verdict_rejections(r), [])
        rows = _arch_lead_rows(r)
        self.assertEqual(rows[0]["status"], "needs-recheck")

    def test_still_applies_from_one_asked_agent_blocks_resolution(self):
        req = _p45_request("R1", "arch-001", agents=["architecture", "design"])
        self._assert_rejected(
            self._arch_only([_p45_recheck("R1", "architecture"),
                             _p45_recheck("R1", "design", verdict="still-applies")], [req]),
            "verdict: contradicted by still-applies")

    def test_malformed_verdicts(self):
        good = _p45_recheck("R1", "architecture")
        for bad in ({k: v for k, v in good.items() if k != "source"},
                    {k: v for k, v in good.items() if k != "token"},
                    dict(good, source="owner"), dict(good, verdict="maybe"),
                    dict(good, token=1), "resolved", None, ["R1"]):
            with self.subTest(verdict=bad):
                self._assert_rejected(self._arch_only([bad]), "verdict: malformed")

    def test_malformed_fix_verdicts(self):
        good = {"source": "fix-obsolete", "stable_hash": self._arch_hash(), "agent": "fix",
                "verdict": "obsolete", "at_pass": 2, "head_sha": "4a5ee6c0",
                "reason": "x", "verified_blob": "blob-a", "head_blob": "blob-a"}
        for bad in ({k: v for k, v in good.items() if k != "stable_hash"},
                    dict(good, at_pass=True), dict(good, at_pass="2"),
                    dict(good, verdict="resolved")):
            with self.subTest(verdict=bad):
                self._assert_rejected(self._arch_only([bad], requests=[]),
                                      "verdict: malformed")

    def test_malformed_request(self):
        req = _p45_request("R1", "arch-001")
        del req["title"]
        r = score.run(self._arch_only([_p45_recheck("R1", "architecture")], [req]))
        self.assertNotIn("resolved", r)
        self.assertEqual([x["reason"] for x in _verdict_rejections(r)],
                         ["verdict: malformed", "verdict: unrequested token"])

    def test_non_list_containers_fail_closed(self):
        for key in ("recheck_requests", "verdicts"):
            for bad in ({}, "R1", {"token": "R1"}, 3):
                with self.subTest(key=key, value=bad):
                    with self.assertRaises(TypeError):
                        score.run(_pass3_envelope(**{key: bad}))
            with self.subTest(key=key, value=None):
                r = score.run(_pass3_envelope(**{key: None}))
                self.assertNotIn("resolved", r)

    def test_non_int_pass_number_resolves_nothing(self):
        for pn in (None, "3", True):
            with self.subTest(pass_number=pn):
                r = score.run(_pass3_envelope(pass_number=pn))
                self.assertNotIn("resolved", r)
                self.assertEqual({x["reason"] for x in _verdict_rejections(r)},
                                 {"verdict: malformed"})


class TestVerdictFixObsolete(unittest.TestCase):
    """The previous pass's fix-agent `obsolete` verdict resolves its carried lead
    only while the file the fix agent verified is the file at HEAD."""

    def _fix(self, **over):
        v = {"source": "fix-obsolete", "stable_hash": _p45_leads()["arch-001"]["stable_hash"],
             "agent": "fix", "verdict": "obsolete", "at_pass": 2, "head_sha": "4a5ee6c0",
             "reason": "already rewritten", "verified_blob": "blob-a",
             "head_blob": "blob-a"}
        v.update(over)
        return v

    def _env(self, verdicts, **over):
        return _pass3_envelope(recheck_requests=[], verdicts=verdicts, **over)

    def _arch_rows(self, r):
        return _arch_lead_rows(r)

    def test_accepted_records_the_verified_revision(self):
        r = score.run(self._env([self._fix()]))
        self.assertEqual(len(r["resolved"]), 1)
        self.assertEqual(r["resolved"][0]["resolution"], {
            "source": "fix-obsolete", "agents": ["fix"], "verdict": "obsolete",
            "head_sha": "4a5ee6c0", "at_pass": 3, "reason": "already rewritten",
            "verified_blob": "blob-a"})
        self.assertEqual(self._arch_rows(r), [])
        self.assertEqual(_verdict_rejections(r), [])

    def test_null_reason_becomes_empty_string(self):
        r = score.run(self._env([self._fix(reason=None)]))
        self.assertEqual(r["resolved"][0]["resolution"]["reason"], "")

    def test_intervening_edit_rejects_the_verdict(self):
        good = self._fix()
        cases = [dict(good, head_blob="blob-b"), dict(good, head_blob=None),
                 {k: v for k, v in good.items() if k != "verified_blob"},
                 {k: v for k, v in good.items() if k != "head_blob"},
                 dict(good, verified_blob=7, head_blob=7), dict(good, verified_blob="",
                                                                head_blob="")]
        for v in cases:
            with self.subTest(verdict=v):
                r = score.run(self._env([v]))
                self.assertNotIn("resolved", r)
                self.assertEqual(len(self._arch_rows(r)), 1)
                self.assertEqual([x["reason"] for x in _verdict_rejections(r)],
                                 ["verdict: evidence changed since verification"])

    def test_stale_verdict_reported_as_stale_before_blob_check(self):
        for v in (self._fix(at_pass=1), self._fix(at_pass=1, head_blob="blob-b"),
                  self._fix(at_pass=3)):
            with self.subTest(verdict=v):
                r = score.run(self._env([v]))
                self.assertNotIn("resolved", r)
                self.assertEqual(len(self._arch_rows(r)), 1)
                self.assertEqual([x["reason"] for x in _verdict_rejections(r)],
                                 ["verdict: stale fix verdict"])

    def test_persisted_lead_resolves_by_fix_obsolete(self):
        lead = _p45_leads()["arch-001"]
        head = {"arch-001": lead["current_code"].splitlines()[0]}
        probe = score.run(self._env([], head_override=head))
        self.assertEqual(self._arch_rows(probe)[0]["status"], "persisted")
        r = score.run(self._env([self._fix()], head_override=head))
        self.assertEqual(len(r["resolved"]), 1)
        self.assertEqual(r["resolved"][0]["stable_hash"], lead["stable_hash"])

    def test_unknown_hash_is_not_carried(self):
        r = score.run(self._env([self._fix(stable_hash="f" * 64)]))
        self.assertNotIn("resolved", r)
        self.assertEqual([x["reason"] for x in _verdict_rejections(r)],
                         ["verdict: record not carried"])

    def test_fixed_since_last_lead_is_not_resolved(self):
        r = score.run(self._env([self._fix()], head_override={"arch-001": None}))
        self.assertNotIn("resolved", r)
        self.assertEqual(_verdict_rejections(r), [])
        self.assertTrue(any(x["title"] == _p45_leads()["arch-001"]["title"]
                            for x in r["fixed_since_last"]))

    def test_recheck_resolution_has_envelope_head_and_no_blob(self):
        r = score.run(_pass3_envelope())
        for rec in r["resolved"]:
            self.assertEqual(rec["resolution"]["head_sha"], "50f9932e")
            self.assertNotIn("verified_blob", rec["resolution"])


class TestVerdictMembers(unittest.TestCase):
    """Members resolve individually; fix-obsolete never reaches a member."""

    def _R(self):
        a = _hl("a", "security", "injection", 10, 80, "inj", code="a_line")
        b = _hl("b", "bugs", "logic-error", 11, 70, "logic", code="b_frag")
        r = score.run(_hl_env([a, b], {"src/a.py": [[8, 14]]}))
        self.assertEqual(len(r["findings"]), 1)
        R = r["findings"][0]
        self.assertEqual(R["agent"], "security")
        return R

    def _member_req(self, token="R1", **over):
        req = {"token": token, "agents": ["bugs"], "stable_hash": None,
               "file": "src/a.py", "line": 11, "agent": "bugs", "title": "logic"}
        req.update(over)
        return req

    def test_member_resolves_and_lead_stays(self):
        R = self._R()
        cf = _carried(R, {"security": "a_line", "bugs": "b_line_now"})
        env = _hl_env([], {"src/a.py": [[8, 14]]}, carryforward=[cf], pass_number=2,
                      head_sha="abc123", recheck_requests=[self._member_req()],
                      verdicts=[_p45_recheck("R1", "bugs")])
        r = score.run(env)
        self.assertEqual(len(r["resolved"]), 1)
        rec = r["resolved"][0]
        self.assertEqual((rec["agent"], rec["title"], rec["line"], rec["stable_hash"]),
                         ("bugs", "logic", 11, None))
        self.assertEqual(rec["resolution"]["at_pass"], 2)
        rows = [f for f in r["findings"] if f["agent"] == "security"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["stable_hash"], R["stable_hash"])
        self.assertEqual(_pairs(rows[0]), [("security", "inj")])

    def test_lead_hash_request_never_matches_a_member(self):
        R = self._R()
        cf = _carried(R, {"security": "a_line", "bugs": "b_line_now"})
        req = self._member_req(stable_hash=R["stable_hash"])
        env = _hl_env([], {"src/a.py": [[8, 14]]}, carryforward=[cf], pass_number=2,
                      recheck_requests=[req], verdicts=[_p45_recheck("R1", "bugs")])
        r = score.run(env)
        self.assertNotIn("resolved", r)
        self.assertEqual([x["reason"] for x in _verdict_rejections(r)],
                         ["verdict: record not carried"])

    def test_fix_obsolete_never_resolves_a_member(self):
        R = self._R()
        cf = _carried(R, {"security": "a_line", "bugs": "b_line_now"})
        member_hash = score.stable_hash("src/a.py", "b_line_now", "logic")
        v = {"source": "fix-obsolete", "stable_hash": member_hash, "agent": "fix",
             "verdict": "obsolete", "at_pass": 1, "head_sha": None, "reason": None,
             "verified_blob": "b", "head_blob": "b"}
        env = _hl_env([], {"src/a.py": [[8, 14]]}, carryforward=[cf], pass_number=2,
                      verdicts=[v])
        r = score.run(env)
        self.assertNotIn("resolved", r)
        self.assertEqual([x["reason"] for x in _verdict_rejections(r)],
                         ["verdict: record not carried"])


class TestVerdictByteSafety(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.old = replay.load_scorer("blob:" + PRE_SNAPSHOT_SCORER_BLOB)

    def _strip(self, result):
        for f in result["findings"]:
            f.pop("snapshot", None)
        # The Needs-verification count keys are a later, additive output (the
        # only difference the R7 allowance permits); every finding is compared.
        result.pop("nv_dropped", None)
        result.pop("nv_dropped_weak", None)
        return json.dumps(result, sort_keys=True)

    def test_no_verdict_keys_is_unchanged(self):
        env = _pass3_envelope()
        for k in ("recheck_requests", "verdicts", "head_sha"):
            env.pop(k)
        new = score.run(json.loads(json.dumps(env)))
        self.assertNotIn("resolved", new)
        self.assertEqual(self._strip(new),
                         json.dumps(self.old.run(json.loads(json.dumps(env))),
                                    sort_keys=True))

    def test_empty_verdicts_are_unchanged(self):
        env = _pass3_envelope(recheck_requests=[], verdicts=[])
        new = score.run(json.loads(json.dumps(env)))
        self.assertNotIn("resolved", new)
        self.assertEqual(self._strip(new),
                         json.dumps(self.old.run(json.loads(json.dumps(env))),
                                    sort_keys=True))

    def test_hl_env_pass1_unchanged(self):
        env = _hl_env([_hl("a", "security", "injection", 10, 80, "inj"),
                       _hl("b", "bugs", "logic-error", 11, 70, "logic")],
                      {"src/a.py": [[8, 14]]})
        new = score.run(json.loads(json.dumps(env)))
        self.assertNotIn("resolved", new)
        self.assertEqual(self._strip(new),
                         json.dumps(self.old.run(json.loads(json.dumps(env))),
                                    sort_keys=True))


class TestKeptOpen(unittest.TestCase):
    """Dropped carried LEADS stay open with their stored fields; they influence
    nothing and are never emitted for resolved, fixed or absorbed records."""

    @classmethod
    def setUpClass(cls):
        cls.future = state_shape.load_schema("future")

    def _one(self, result):
        rows = _ko_rows(result)
        self.assertEqual(len(rows), 1, result)
        return rows[0]

    def test_min_confidence_raise_keeps_the_lead_open(self):
        R1 = _ko_pass1(conf=60)
        self.assertEqual((R1["band"], R1["orchestrator_score"]), ("warning", 80))
        cf = _carried(R1, {"security": "a_line"})
        other = _ko_find("N", "bugs", 40, 95, "other", "n_line", file="src/b.py")
        r = score.run(_hl_env([json.loads(json.dumps(other))], _KO_RANGES,
                              carryforward=[cf], pass_number=2, min_confidence=70))
        row = self._one(r)
        self.assertEqual(row["kept_open"], "below-min-confidence")
        for k in _KO_STORED:
            self.assertEqual(row[k], R1[k], k)
        self.assertEqual(row["status"], "persisted")
        self.assertIsInstance(row["snapshot"], dict)
        self.assertIn("below-min-confidence", _ko_reasons(r, "inj A"))
        # No influence: every scored row is what it is without the carried record.
        base = score.run(_hl_env([json.loads(json.dumps(other))], _KO_RANGES,
                                 carryforward=[], pass_number=2, min_confidence=70))
        self.assertEqual(_ko_scored(r), _ko_scored(base))
        self.assertEqual([x for x in r["filtered"] if x.get("title") != "inj A"],
                         base["filtered"])

    def test_threshold_change_keeps_the_lead_open(self):
        R1 = _ko_pass1(conf=56)
        self.assertEqual((R1["band"], R1["orchestrator_score"]), ("medium", 76))
        deep = score.run(_hl_env([], {}, carryforward=[_carried(R1, {"security": "a_line"})],
                                 pass_number=2))
        self.assertEqual(_ko_rows(deep), [])
        self.assertEqual(len(deep["findings"]), 1)
        rev = score.run(_hl_env([], {}, carryforward=[_carried(R1, {"security": "a_line"})],
                                pass_number=2, command="review"))
        row = self._one(rev)
        self.assertEqual(row["kept_open"], "sub-threshold")
        self.assertEqual((row["band"], row["orchestrator_score"], row["stable_hash"]),
                         ("medium", 76, R1["stable_hash"]))
        self.assertIn("sub-threshold", _ko_reasons(rev, "inj A"))

    def test_lost_cross_confirmation_keeps_the_stored_row(self):
        h = score.stable_hash("src/a.py", "  x = 1", "xc")
        cf = make_finding(id="xc-1", agent="security", category="injection", line=10,
                          title="xc", agent_confidence=53, current_code="  x = 1",
                          canonical_line_content="  x = 1", canonical_window=None,
                          source_window=["a", "b", "c", "d", "e"],
                          orchestrator_score=82, band="warning",
                          attribution=["security", "codex-adversarial"],
                          stable_hash=h, status="persisted")
        r = score.run(_hl_env([], {}, carryforward=[cf], pass_number=2))
        row = self._one(r)
        self.assertEqual(row["kept_open"], "sub-threshold")
        self.assertEqual((row["orchestrator_score"], row["band"], row["stable_hash"],
                          row["attribution"]),
                         (82, "warning", h, ["security", "codex-adversarial"]))
        self.assertEqual(_ko_reasons(r, "xc"), ["sub-threshold"])

    def test_clearing_lead_has_no_marker(self):
        R1 = _ko_pass1(conf=60)
        for cf in (_carried(R1, {"security": "a_line"}),
                   _carried(R1, {"security": "a_line"}, kept_open="below-min-confidence")):
            with self.subTest(stale_marker="kept_open" in cf):
                r = score.run(_hl_env([], _KO_RANGES, carryforward=[cf], pass_number=2))
                self.assertEqual(len(r["findings"]), 1)
                self.assertNotIn("kept_open", r["findings"][0])

    def test_fragment_needs_recheck_lead_is_kept_open(self):
        R1 = _ko_pass1(conf=60)
        cf = _carried(R1, {"security": "a_line"}, current_code="fragment of a_line")
        r = score.run(_hl_env([], _KO_RANGES, carryforward=[cf], pass_number=2,
                              min_confidence=70))
        row = self._one(r)
        self.assertEqual(row["status"], "needs-recheck")
        self.assertEqual(row["kept_open"], "below-min-confidence")
        self.assertEqual(row["stable_hash"], R1["stable_hash"])

    def test_absorbed_lead_is_not_kept_open(self):
        R1 = _ko_pass1(conf=60)
        B = _ko_find("B", "bugs", 11, 90, "logic B", "b_line", category="logic-error")
        r = score.run(_hl_env([B], _KO_RANGES,
                              carryforward=[_carried(R1, {"security": "a_line"})],
                              pass_number=2))
        self.assertEqual(_ko_rows(r), [])
        self.assertEqual(len(r["findings"]), 1)
        self.assertEqual(_ko_reasons(r, "inj A"),
                         ["absorbed-into: " + r["findings"][0]["stable_hash"]])

    def _rebuild_cf(self):
        """Lead L with members [L_own, M1 (resolved), M2 (fixed), M3 (own row),
        M4 (dropped with L)]."""
        L = _ko_find("L", "security", 10, 50, "L", "l_line")
        recs = {
            "M1": _ko_find("M1", "bugs", 11, 80, "M1", "m1_line", category="logic-error"),
            "M2": _ko_find("M2", "impact", 12, 80, "M2", "m2_line", category="blast-radius"),
            "M3": _ko_find("M3", "architecture", 30, 95, "M3", "m3_line", category="coupling"),
            "M4": _ko_find("M4", "performance", 12, 40, "M4", "m4_line", category="perf"),
        }
        heads = {"security": "l_line", "bugs": "m1_line_now", "impact": None,
                 "architecture": "m3_line", "performance": "m4_line"}
        hl = score.stable_hash("src/a.py", "l_line", "L")
        cf = dict(L, orchestrator_score=80, band="warning", attribution=["security"],
                  stable_hash=hl, status="persisted", canonical_window=None)
        members = []
        for rec in [L] + list(recs.values()):
            m = score._member_ref(rec)
            m["canonical_line_content"] = heads[rec["agent"]]
            members.append(m)
        cf["members"] = members
        return cf, recs, heads, hl

    def test_lead_members_rebuilt_from_this_pass_only(self):
        cf, recs, heads, hl = self._rebuild_cf()
        env = _hl_env([], {}, carryforward=[cf], pass_number=2, head_sha="abc",
                      recheck_requests=[_ko_req("T1", recs["M1"])],
                      verdicts=[_p45_recheck("T1", "bugs")])
        r = score.run(env)
        row = self._one(r)
        self.assertEqual(row["stable_hash"], hl)
        self.assertEqual(row["kept_open"], "sub-threshold")
        self.assertEqual(_pairs(row), [("security", "L"), ("performance", "M4")])
        self.assertEqual(row["members"][0]["obligation"]["stable_hash"], hl)
        self.assertNotIn("obligation", row["members"][1])
        self.assertEqual(row["members"][1], score._member_ref(recs["M4"]))
        self.assertEqual([x["title"] for x in r["resolved"]], ["M1"])
        self.assertIn("M2", [x["title"] for x in r["fixed_since_last"]])
        # M3 is its own row (its row's members[0] is its own record), never
        # re-listed on L's row.
        self.assertNotIn("M3", [m["title"] for m in row["members"]])
        self.assertEqual([f["title"] for f in r["findings"] if f["title"] == "M3"], ["M3"])
        for f in r["findings"]:
            for m in f.get("members", []):
                self.assertNotIn("kept_open", m)
        # A further pass never brings the resolved or fixed member back.
        r2 = score.run(_hl_env([], {}, carryforward=_ko_next_cf(r, heads), pass_number=3))
        titles = _ko_all_titles(r2)
        self.assertNotIn("M1", titles)
        self.assertNotIn("M2", titles)
        self.assertIn("L", titles)

    def test_verdict_wins_over_min_confidence(self):
        R1 = _ko_pass1(conf=60)
        cf = _carried(R1, {"security": "a_line_edited"})
        r = score.run(_hl_env([], _KO_RANGES, carryforward=[cf], pass_number=2,
                              min_confidence=90, head_sha="abc",
                              recheck_requests=[_ko_req("T1", R1, R1["stable_hash"])],
                              verdicts=[_p45_recheck("T1", "security")]))
        self.assertEqual([x["stable_hash"] for x in r["resolved"]], [R1["stable_hash"]])
        self.assertEqual(r["findings"], [])

    def test_fixed_since_last_is_not_kept_open(self):
        R1 = _ko_pass1(conf=60)
        r = score.run(_hl_env([], _KO_RANGES, carryforward=[_carried(R1, {"security": None})],
                              pass_number=2, min_confidence=100))
        self.assertEqual(r["findings"], [])
        self.assertEqual([x["title"] for x in r["fixed_since_last"]], ["inj A"])

    def test_visible_hash_is_not_duplicated(self):
        # Two carried entries naming one stored hash: the clearing one is a row,
        # so the dropped one's obligation is already visible.
        R1 = _ko_pass1(conf=60)
        hi = _carried(R1, {"security": "a_line"}, agent_confidence=95)
        lo = _carried(R1, {"security": "a_line"}, agent_confidence=50, line=11)
        r = score.run(_hl_env([], _KO_RANGES, carryforward=[hi, lo], pass_number=2,
                              min_confidence=70))
        self.assertEqual(_ko_rows(r), [])
        self.assertEqual(json.dumps(r).count(R1["stable_hash"]), 1)

    def test_pass1_envelopes_carry_no_markers(self):
        audit = make_finding(id="aud", line=12, agent_confidence=90,
                             source_window=["a", "vibe-ignore", "c", "d", "e"])
        envs = {
            "hl_env": _hl_env([_hl("a", "security", "injection", 10, 80, "inj"),
                               _hl("b", "bugs", "logic-error", 11, 70, "logic")],
                              {"src/a.py": [[8, 14]]}),
            "golden": {"command": "review", "pass_number": 1,
                       "changed_line_ranges": {"src/a.py": [[8, 14]]},
                       "carryforward": [],
                       "findings": [make_finding(id="g-001", line=10,
                                                 source_window=["a", "b", "c", "d", "e"]),
                                    audit]},
        }
        for name, env in envs.items():
            for mc in (None, 101):
                with self.subTest(envelope=name, min_confidence=mc):
                    e = json.loads(json.dumps(env))
                    if mc is not None:
                        e["min_confidence"] = mc
                    r = score.run(e)
                    s = json.dumps(r)
                    self.assertEqual(s.count("kept_open"), 0)
                    self.assertNotIn('"obligation"', s)
                    if mc is not None:
                        self.assertTrue(all(f["status"] == "audit" for f in r["findings"]))

    def test_kept_open_row_shape(self):
        R1 = _ko_pass1(conf=60)
        r = score.run(_hl_env([], _KO_RANGES,
                              carryforward=[_carried(R1, {"security": "a_line"})],
                              pass_number=2, min_confidence=70))
        row = self._one(r)
        self.assertEqual(score._shape_finding(row), row)
        self.assertEqual(state_shape.check_finding(row, self.future), [])
        allowed = set(score.MEMBER_KEYS) | {"obligation"}
        for m in row["members"]:
            self.assertNotIn("kept_open", m)
            self.assertLessEqual(set(m), allowed)
        self.assertNotIn("obligation", score.MEMBER_KEYS)
        self.assertNotIn("kept_open", score.MEMBER_KEYS)

    def test_kept_open_row_carries_and_clears_next_pass(self):
        R1 = _ko_pass1(conf=60)
        r2 = score.run(_hl_env([], _KO_RANGES,
                               carryforward=[_carried(R1, {"security": "a_line"})],
                               pass_number=2, min_confidence=70))
        self.assertEqual(len(_ko_rows(r2)), 1)
        r3 = score.run(_hl_env([], _KO_RANGES,
                               carryforward=_ko_next_cf(r2, {"security": "a_line"}),
                               pass_number=3))
        self.assertEqual(len(r3["findings"]), 1)
        row = r3["findings"][0]
        self.assertNotIn("kept_open", row)
        self.assertEqual(row["stable_hash"], R1["stable_hash"])
        self.assertEqual(row["status"], "persisted")


class TestKeptOpenMembers(unittest.TestCase):
    """A once-a-row finding absorbed into a neighbour keeps its obligation
    identity (the `obligation` sidecar) and re-emerges under its own hash."""

    def _ab(self, confA=52):
        """Pass 1: A alone. Pass 2: A carried + a NEW B (bugs, 90) at one site."""
        R1 = _ko_pass1(conf=confA)
        cfA = _carried(R1, {"security": "a_line"})
        B = _ko_find("B", "bugs", 11, 90, "logic B", "b_line", category="logic-error")
        r2 = score.run(_hl_env([B], _KO_RANGES, carryforward=[cfA], pass_number=2))
        self.assertEqual(len(r2["findings"]), 1, r2)
        self.assertEqual(r2["findings"][0]["agent"], "bugs")
        return R1, cfA, B, r2

    def _sidecar(self, R1):
        return {"stable_hash": R1["stable_hash"],
                "orchestrator_score": R1["orchestrator_score"], "band": R1["band"],
                "attribution": R1["attribution"], "snapshot": R1["snapshot"]}

    def test_sidecar_attached_to_absorbed_once_a_row_member(self):
        R1, cfA, B, r2 = self._ab(confA=60)
        row = r2["findings"][0]
        self.assertEqual(_pairs(row), [("bugs", "logic B"), ("security", "inj A")])
        self.assertNotIn("obligation", row["members"][0])
        # B's line 11 is a pass-2 change inside A's nearby window (line 10 and
        # the 5 beneath), so A's sidecar snapshot is re-stamped at pass 2.
        self.assertEqual(row["members"][1]["obligation"],
                         dict(self._sidecar(R1),
                              snapshot=dict(R1["snapshot"], at_pass=2, nearby_at=2)))
        rest = {k: v for k, v in row["members"][1].items() if k != "obligation"}
        self.assertEqual(rest, score._member_ref(cfA))
        # The sidecar never feeds the row: same envelope without A's stored fields.
        bare = {k: v for k, v in cfA.items()
                if k not in _KO_STORED + ("snapshot",)}
        r_bare = score.run(_hl_env([B], _KO_RANGES, carryforward=[bare], pass_number=2))
        rb = r_bare["findings"][0]
        self.assertNotIn('"obligation"', json.dumps(r_bare))
        for k in ("stable_hash", "orchestrator_score", "band"):
            self.assertEqual(row[k], rb[k], k)

    def test_sidecar_passes_through_re_absorption(self):
        R1, cfA, B, r2 = self._ab()
        heads = {"security": "a_line", "bugs": "b_line"}
        # A quiet pass 3 (no change reaches A's window): the sidecar, including
        # its pass-2 `nearby_at`, passes through verbatim.
        r3 = score.run(_hl_env([], {}, carryforward=_ko_next_cf(r2, heads),
                               pass_number=3))
        self.assertEqual(_ko_rows(r3), [])
        self.assertEqual(len(r3["findings"]), 1)
        row = r3["findings"][0]
        self.assertEqual(row["agent"], "bugs")
        self.assertEqual(row["members"][1]["obligation"],
                         r2["findings"][0]["members"][1]["obligation"])
        self.assertEqual(json.dumps(r3).count(R1["stable_hash"]), 1)

    def test_sidecar_snapshot_refreshed_when_member_evidence_changes(self):
        # bugs-002: a re-absorbed member whose HEAD line changed must not keep
        # its pass-1 snapshot (carry_state.pending would call it unchanged).
        R1, cfA, B, r2 = self._ab()
        heads = {"security": "a_line_edited", "bugs": "b_line"}
        r3 = score.run(_hl_env([], _KO_RANGES, carryforward=_ko_next_cf(r2, heads),
                               pass_number=3))
        self.assertEqual(_ko_rows(r3), [])
        self.assertEqual(len(r3["findings"]), 1)
        row = r3["findings"][0]
        self.assertEqual(row["agent"], "bugs")
        obl = row["members"][1]["obligation"]
        # Stored identity and scored fields stay verbatim.
        for k in _KO_STORED:
            self.assertEqual(obl[k], R1[k], k)
        self.assertEqual(obl["snapshot"],
                         {"at_pass": 3, "file": R1["file"], "line": R1["line"],
                          "canonical_line_content": "a_line_edited",
                          "band": R1["band"], "nearby_at": 3})
        self.assertNotEqual(obl["snapshot"], R1["snapshot"])

    def _pass3(self, r2, a_head, **over):
        rowB = r2["findings"][0]
        heads = {"security": a_head, "bugs": "b_line_edited"}
        env = _hl_env([], {}, carryforward=_ko_next_cf(r2, heads), pass_number=3,
                      head_sha="abc",
                      recheck_requests=[_ko_req("TB", rowB, rowB["stable_hash"])],
                      verdicts=[_p45_recheck("TB", "bugs")])
        env.update(over)
        return score.run(env), heads

    def _assert_a_open(self, R1, r3, reason):
        rowB_title = "logic B"
        self.assertEqual([x["title"] for x in r3["resolved"]], [rowB_title])
        self.assertNotIn(R1["stable_hash"], [x["stable_hash"] for x in r3["resolved"]])
        rows = _ko_rows(r3)
        self.assertEqual(len(rows), 1, r3)
        a = rows[0]
        self.assertEqual(a["kept_open"], reason)
        for k in _KO_STORED:
            self.assertEqual(a[k], R1[k], k)
        self.assertIn(a["status"], ("persisted", "needs-recheck"))
        self.assertIn(reason, _ko_reasons(r3, "inj A"))
        self.assertEqual(_pairs(a), [("security", "inj A")])
        self.assertEqual(a["members"][0]["obligation"]["stable_hash"], R1["stable_hash"])
        return a

    def _pass4(self, R1, r3, heads):
        r4 = score.run(_hl_env([], _KO_RANGES, carryforward=_ko_next_cf(r3, heads),
                               pass_number=4))
        rows = [f for f in r4["findings"] if f["title"] == "inj A"]
        self.assertEqual(len(rows), 1, r4)
        self.assertNotIn("kept_open", rows[0])
        self.assertEqual(rows[0]["stable_hash"], R1["stable_hash"])

    def test_three_pass_lead_resolved_member_below_min_confidence(self):
        R1, cfA, B, r2 = self._ab()
        r3, heads = self._pass3(r2, "a_line", min_confidence=70)
        a = self._assert_a_open(R1, r3, "below-min-confidence")
        self.assertEqual(a["status"], "persisted")
        # A's snapshot was last refreshed at pass 2 (B's line 11 changed inside
        # A's window); quiet pass 3 keeps it, `nearby_at` included.
        r2_snap = r2["findings"][0]["members"][1]["obligation"]["snapshot"]
        self.assertEqual(a["snapshot"], r2_snap)
        self.assertEqual(a["snapshot"]["nearby_at"], 2)
        self._pass4(R1, r3, heads)

    def test_three_pass_lead_resolved_member_sub_threshold(self):
        R1, cfA, B, r2 = self._ab()
        r3, heads = self._pass3(r2, "a_line")
        self._assert_a_open(R1, r3, "sub-threshold")
        self._pass4(R1, r3, heads)

    def test_member_resolved_by_own_token_reports_its_hash(self):
        R1, cfA, B, r2 = self._ab()
        heads = {"security": "a_line_edited", "bugs": "b_line"}
        req = _ko_req("TA", R1)
        r3 = score.run(_hl_env([], _KO_RANGES, carryforward=_ko_next_cf(r2, heads),
                               pass_number=3, head_sha="abc", recheck_requests=[req],
                               verdicts=[_p45_recheck("TA", "security")]))
        self.assertEqual([(x["title"], x["stable_hash"]) for x in r3["resolved"]],
                         [("inj A", R1["stable_hash"])])
        self.assertEqual(_ko_rows(r3), [])
        self.assertNotIn("inj A", [f["title"] for f in r3["findings"]])

    def test_never_a_row_member_is_not_an_obligation(self):
        # Scope boundary: a member absorbed on the pass it first appeared was
        # never listed to the owner and has no stored row fields to keep open.
        A = _ko_find("A", "security", 10, 52, "inj A", "a_line")
        B = _ko_find("B", "bugs", 11, 90, "logic B", "b_line", category="logic-error")
        r1 = score.run(_hl_env([A, B], _KO_RANGES, pass_number=1))
        self.assertEqual(len(r1["findings"]), 1)
        rowB = r1["findings"][0]
        self.assertNotIn('"obligation"', json.dumps(r1))
        heads = {"security": "a_line", "bugs": "b_line_edited"}
        r2 = score.run(_hl_env([], _KO_RANGES, carryforward=_ko_next_cf(r1, heads),
                               pass_number=2, min_confidence=70, head_sha="abc",
                               recheck_requests=[_ko_req("TB", rowB, rowB["stable_hash"])],
                               verdicts=[_p45_recheck("TB", "bugs")]))
        self.assertEqual([x["title"] for x in r2["resolved"]], ["logic B"])
        self.assertEqual(r2["findings"], [])
        self.assertEqual(_ko_reasons(r2, "inj A"), ["below-min-confidence"])
        self.assertNotIn('"obligation"', json.dumps(r2))

    def test_malformed_sidecar_expands_as_plain_member(self):
        R1, cfA, B, r2 = self._ab()
        heads = {"security": "a_line", "bugs": "b_line"}
        plain = _ko_next_cf(r2, heads)
        del plain[0]["members"][1]["obligation"]
        want = json.dumps(score.run(_hl_env([], _KO_RANGES, carryforward=plain,
                                            pass_number=3)), sort_keys=True)
        for bad in ("x", ["a"], None, {"stable_hash": 5}, {"band": "warning"}):
            with self.subTest(sidecar=bad):
                cfs = json.loads(json.dumps(plain))
                cfs[0]["members"][1]["obligation"] = bad
                got = score.run(_hl_env([], _KO_RANGES, carryforward=cfs, pass_number=3))
                self.assertEqual(json.dumps(got, sort_keys=True), want)

    def test_pass1_members_never_carry_a_sidecar(self):
        A = _ko_find("A", "security", 10, 60, "inj A", "a_line")
        B = _ko_find("B", "bugs", 11, 90, "logic B", "b_line", category="logic-error")
        r = score.run(_hl_env([A, B], _KO_RANGES, pass_number=1))
        for f in r["findings"]:
            for m in f["members"]:
                self.assertNotIn("obligation", m)
        self.assertNotIn("obligation", score.MEMBER_KEYS)


class TestKeptOpenMultiPass(unittest.TestCase):
    """The scorer alone never expires an unresolved carried record under a
    confidence or threshold change across passes, with no influence on scored
    rows and no member resurrection (Phase-45 fixture, HEAD unchanged)."""

    @classmethod
    def setUpClass(cls):
        cls.future = state_shape.load_schema("future")
        cls.leads = _p45_leads()

    def _env(self, pass_number, carryforward=None, **over):
        env = _pass3_envelope(recheck_requests=[], verdicts=[], pass_number=pass_number)
        if carryforward is not None:
            env["carryforward"] = carryforward
        env.update(over)
        return env

    def _by_hash(self, result):
        return {f["stable_hash"]: f for f in result["findings"] if f["status"] != "audit"}

    def test_min_confidence_raise_never_expires(self):
        want = {self.leads[i]["stable_hash"]: self.leads[i]["band"]
                for i in ("arch-001", "bugs-001")}
        self.assertEqual(set(want.values()), {"warning", "medium"})
        r3 = score.run(self._env(3, min_confidence=100))
        rows3 = self._by_hash(r3)
        self.assertEqual(set(rows3), set(want))
        for h, band in want.items():
            self.assertEqual(rows3[h]["kept_open"], "below-min-confidence")
            self.assertEqual(rows3[h]["band"], band)
            self.assertEqual(rows3[h]["snapshot"]["at_pass"], 3)
        # Pass 4 is quiet (nothing reaches the pinned windows), so each
        # kept-open snapshot is kept verbatim.
        r4 = score.run(self._env(4, _p45_next_cf(r3), min_confidence=100,
                                 changed_line_ranges={}))
        rows4 = self._by_hash(r4)
        self.assertEqual(set(rows4), set(want))
        for h, band in want.items():
            self.assertEqual(rows4[h]["kept_open"], "below-min-confidence")
            self.assertEqual(rows4[h]["band"], band)
            self.assertEqual(rows4[h]["snapshot"], rows3[h]["snapshot"])
        r5 = score.run(self._env(5, _p45_next_cf(r4)))
        rows5 = self._by_hash(r5)
        self.assertEqual(set(rows5), set(want))
        for h, band in want.items():
            self.assertNotIn("kept_open", rows5[h])
            self.assertEqual(rows5[h]["band"], band)
            self.assertEqual(rows5[h]["status"], "needs-recheck")

    def test_threshold_change_never_expires(self):
        arch, bugs = (self.leads[i]["stable_hash"] for i in ("arch-001", "bugs-001"))
        r3 = score.run(self._env(3, command="review"))
        rows3 = self._by_hash(r3)
        self.assertNotIn("kept_open", rows3[arch])
        self.assertEqual(rows3[bugs]["kept_open"], "sub-threshold")
        self.assertEqual((rows3[bugs]["band"], rows3[bugs]["orchestrator_score"]),
                         ("medium", self.leads["bugs-001"]["orchestrator_score"]))
        r4 = score.run(self._env(4, _p45_next_cf(r3)))
        rows4 = self._by_hash(r4)
        self.assertEqual(set(rows4), {arch, bugs})
        self.assertNotIn("kept_open", rows4[bugs])
        self.assertNotIn("kept_open", rows4[arch])

    def test_fixture_members_ride_kept_open_rows_without_resurrection(self):
        lead = self.leads["arch-001"]
        others = [m for m in lead["members"] if m["title"] != lead["title"]]
        self.assertEqual(len(others), 2)
        gone = others[0]
        cfs = _p45_carryforward()
        for c in cfs:
            for m in c.get("members", []):
                if m["title"] == gone["title"] and m["agent"] == gone["agent"]:
                    m["canonical_line_content"] = None
        r = score.run(self._env(3, cfs, min_confidence=100))
        self.assertIn(gone["title"], [x["title"] for x in r["fixed_since_last"]])
        resolved_titles = [x["title"] for x in r.get("resolved", [])]
        fixed_titles = [x["title"] for x in r["fixed_since_last"]]
        for row in _ko_rows(r):
            src = self.leads["arch-001" if row["stable_hash"] == lead["stable_hash"]
                             else "bugs-001"]
            self.assertEqual((row["members"][0]["agent"], row["members"][0]["title"]),
                             (src["agent"], src["title"]))
            for m in row["members"]:
                self.assertNotIn("kept_open", m)
                self.assertNotIn(m["title"], resolved_titles)
                if m["title"] != src["title"]:
                    self.assertNotIn(m["title"], fixed_titles)
        arch_row = self._by_hash(r)[lead["stable_hash"]]
        self.assertEqual([(m["agent"], m["title"]) for m in arch_row["members"]],
                         [(lead["agent"], lead["title"]),
                          (others[1]["agent"], others[1]["title"])])
        # And the fixed member never comes back on a later pass.
        r4 = score.run(self._env(4, _p45_next_cf(r), min_confidence=100))
        self.assertNotIn(gone["title"], _ko_all_titles(r4))

    def test_no_influence_byte_check(self):
        other = make_finding(id="x-1", file="src/x.py", line=5, title="other",
                             agent_confidence=100, source_window=["a", "b", "c", "d", "e"])
        with_cf = score.run(self._env(3, findings=[dict(other)], min_confidence=100))
        without = score.run(self._env(3, [], findings=[dict(other)], min_confidence=100))
        self.assertTrue(_ko_scored(with_cf))
        self.assertEqual(_ko_scored(with_cf), _ko_scored(without))
        extra = [x for x in with_cf["filtered"] if x not in without["filtered"]]
        self.assertTrue(extra)
        self.assertEqual({x["reason"] for x in extra}, {"below-min-confidence"})
        self.assertEqual([x for x in with_cf["filtered"] if x in without["filtered"]],
                         without["filtered"])

    def test_kept_open_rows_pass_schema(self):
        for over in ({"min_confidence": 100}, {"command": "review"}):
            with self.subTest(**over):
                r = score.run(self._env(3, **over))
                rows = _ko_rows(r)
                self.assertTrue(rows)
                for row in [f for f in r["findings"] if f["status"] != "audit"]:
                    self.assertEqual(state_shape.check_finding(row, self.future), [])
                for row in rows:
                    sidecars = [m for m in row["members"] if "obligation" in m]
                    self.assertTrue(sidecars)
                    stripped = dict(row, members=[
                        {k: v for k, v in m.items() if k != "obligation"}
                        for m in row["members"]])
                    self.assertEqual(state_shape.check_finding(stripped, self.future), [])


class TestNeedsVerificationAdmission(unittest.TestCase):
    def _f(self, **over):
        f = {"file": "a.py", "line": 12,
             "needs_verification": {"trigger": "t" * 20, "path": "p" * 20,
                                    "consequence": "c" * 20}}
        nv_over = over.pop("nv", None)
        f.update(over)
        if nv_over is not None:
            f["needs_verification"] = dict(f["needs_verification"], **nv_over)
        return f

    def test_admitted_line_anchored(self):
        self.assertTrue(score.nv_admit(self._f()))

    def test_admitted_symbol_anchored(self):
        self.assertTrue(score.nv_admit(self._f(line=None, nv={"symbol": "load_config"})))

    def test_rejected_missing_file(self):
        self.assertFalse(score.nv_admit(self._f(file="")))
        f = self._f()
        del f["file"]
        self.assertFalse(score.nv_admit(f))

    def test_rejected_line_zero_without_symbol(self):
        self.assertFalse(score.nv_admit(self._f(line=0)))
        self.assertFalse(score.nv_admit(self._f(line=None)))

    def test_rejected_short_field(self):
        self.assertFalse(score.nv_admit(self._f(nv={"trigger": "short"})))

    def test_rejected_hedge(self):
        for hedge in ("may break", "May Break.", "might break compatibility",
                      "needs review", "UNVERIFIED"):
            with self.subTest(hedge=hedge):
                self.assertFalse(score.nv_admit(self._f(nv={"consequence": hedge})))

    def test_rejected_none_field(self):
        self.assertFalse(score.nv_admit(self._f(nv={"path": None})))

    def test_rejected_non_dict_marker(self):
        self.assertFalse(score.nv_admit(self._f(needs_verification="yes")))
        self.assertFalse(score.nv_admit(self._f(needs_verification=["a"])))

    def test_embedded_newline_single_lined_before_length_check(self):
        self.assertFalse(score.nv_admit(self._f(nv={"trigger": "short\n" + "x" * 40})))
        self.assertTrue(score.nv_admit(self._f(nv={"trigger": "x" * 20 + "\nmore"})))

    def test_never_raises_on_garbage(self):
        for junk in (7, None, [], "s", {"file": 3, "line": "x", "needs_verification": 9},
                     {"file": "a.py", "line": True, "needs_verification": {"trigger": 5}},
                     self._f(nv={"trigger": "y" * 10000}),
                     {"file": ["x"], "line": [1], "needs_verification": {"symbol": {}}}):
            with self.subTest(junk=repr(junk)[:40]):
                self.assertIn(score.nv_admit(junk), (True, False))
        self.assertTrue(score.nv_admit(self._f(nv={"trigger": "y" * 10000})))

    def test_admission_constants_fixed(self):
        self.assertEqual(score.NV_BAND, "needs-verification")
        self.assertEqual(score._NV_SCORE, 0)
        self.assertEqual(score._NV_KEYS, ("trigger", "path", "consequence"))
        self.assertEqual(score._NV_MIN, 12)
        self.assertEqual(score._NV_FIELD_CAP, 300)
        self.assertEqual(score._NV_UNLOCATED_STATUS, "needs-recheck")
        self.assertEqual(score._NV_MEMBER_OBLIGATION, "needs-verification")


class TestNeedsVerificationRoute(unittest.TestCase):
    def test_low_confidence_nv_is_never_confidence_or_threshold_filtered(self):
        f = _nv(conf=20)
        f["needs_verification"]["trigger"] = "  parse_limit set to 300   in a legacy config  "
        r = score.run(_nv_env([f], min_confidence=90))
        rows = _nv_rows(r)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["band"], "needs-verification")
        self.assertEqual(row["orchestrator_score"], 0)
        self.assertEqual(row["status"], "new")
        self.assertIn("snapshot", row)
        self.assertEqual(row["stable_hash"],
                         score.stable_hash(_NV_FILE, _NV_FIRST, _NV_TITLE))
        self.assertEqual(row["needs_verification"]["trigger"],
                         "parse_limit set to 300 in a legacy config")
        self.assertEqual(row["attribution"], ["bugs"])
        self.assertEqual([x for x in r["filtered"] if x["reason"] == "below-min-confidence"], [])

    def test_nv_fields_capped(self):
        f = _nv(consequence="z" * 1000)
        row = _nv_rows(score.run(_nv_env([f])))[0]
        self.assertEqual(len(row["needs_verification"]["consequence"]), score._NV_FIELD_CAP)

    def test_nv_row_carries_rollback_marker(self):
        row = _nv_rows(score.run(_nv_env([_nv()])))[0]
        self.assertEqual(len(row["members"]), 1)
        self.assertEqual(row["members"][0]["agent"], row["agent"])
        self.assertEqual(row["members"][0]["obligation"], score._NV_MEMBER_OBLIGATION)
        self.assertNotIn("needs_verification", row["members"][0])

    def test_rejected_nv_is_filtered_and_counted(self):
        f = _nv(consequence="may break")
        r = score.run(_nv_env([f]))
        self.assertEqual(r["findings"], [])
        self.assertEqual([x["reason"] for x in r["filtered"]], ["nv-not-admitted"])
        self.assertEqual(r["nv_dropped"], 1)

    def test_admission_is_load_bearing_mutation(self):
        f = _nv(consequence="may break")
        with mock.patch.object(score, "nv_admit", lambda *a, **k: True):
            r = score.run(_nv_env([f]))
        self.assertEqual(len(_nv_rows(r)), 1)
        self.assertNotIn("nv_dropped", r)

    def test_nv_never_corroborates_codex(self):
        cdx = make_finding(id="cdx", file=_NV_FILE, line=12, title="codex says",
                           category="adversarial", agent=score.CODEX_AGENT,
                           agent_confidence=70, severity="high",
                           current_code="    limit = raw['parse_limit']",
                           source_window=["a", "b", "c", "d", "e"])
        nv = _nv(agent="security", conf=95)
        r = score.run(_nv_env([cdx, nv], command="deep-review", codex={"status": "joined"}))
        rows = {f["id"]: f for f in r["findings"]}
        self.assertEqual((rows["cdx"]["orchestrator_score"], rows["cdx"]["band"]), (87, "warning"))
        self.assertEqual([m["agent"] for m in rows["cdx"]["members"]], [score.CODEX_AGENT])
        self.assertEqual(rows["nv-1"]["band"], "needs-verification")
        # Partner: the same security finding WITHOUT the marker corroborates.
        plain = dict(nv)
        del plain["needs_verification"]
        r2 = score.run(_nv_env([cdx, plain], command="deep-review", codex={"status": "joined"}))
        self.assertEqual(r2["findings"][0]["band"], "critical")

    def test_no_nv_keys_means_no_count_keys(self):
        r = score.run(_nv_env([make_finding(file=_NV_FILE, line=12,
                                            source_window=["a", "b", "c", "d", "e"])]))
        self.assertNotIn("nv_dropped", r)
        self.assertNotIn("nv_dropped_weak", r)

    def test_schema_keys_include_needs_verification(self):
        self.assertIn("needs_verification", score.FINDING_OPTIONAL_KEYS)
        self.assertIn("needs_verification", score._MEMBER_EXCLUDED_KEYS)
        self.assertNotIn("needs_verification", score.MEMBER_KEYS)


class TestNeedsVerificationPlaceholders(unittest.TestCase):
    """A fresh `needs_verification` dict whose fields are blank, `{}`, or wholly
    a placeholder (`N/A`, `none`, `-`) is not a Needs-verification claim: the
    finding scores exactly like the same finding without the key. A record with
    at least one real field must pass nv_admit and is never promoted."""

    _PLACEHOLDERS = {"trigger": "N/A", "path": "none", "consequence": "-"}

    def _proven(self, **nv_over):
        return _nv(conf=90, **nv_over)

    def _plain(self):
        p = self._proven()
        del p["needs_verification"]
        return p

    def _assert_scores_as_plain(self, f):
        r = score.run(_nv_env([f]))
        r_plain = score.run(_nv_env([self._plain()]))
        self.assertEqual(len(r_plain["findings"]), 1)
        self.assertEqual(len(r["findings"]), 1)
        row, plain = r["findings"][0], r_plain["findings"][0]
        self.assertEqual(row["band"], plain["band"])
        self.assertNotEqual(row["band"], score.NV_BAND)
        self.assertEqual(row["orchestrator_score"], plain["orchestrator_score"])
        self.assertEqual(r["filtered"], [])
        self.assertNotIn("nv_dropped", r)
        self.assertNotIn("needs_verification", row)

    def test_placeholder_values_score_as_normal_finding(self):
        self._assert_scores_as_plain(self._proven(**self._PLACEHOLDERS))
        for v in ("N/A", " none ", "NONE", "-", "n/a."):
            with self.subTest(value=v):
                self._assert_scores_as_plain(
                    self._proven(trigger=v, path=v, consequence=v))

    def test_blank_dict_bcd15ef_rule(self):
        blank_fields = self._proven(trigger="", path="  ", consequence="")
        self._assert_scores_as_plain(blank_fields)
        empty = self._proven()
        empty["needs_verification"] = {}
        self._assert_scores_as_plain(empty)

    def test_genuine_nv_still_takes_nv_route(self):
        r = score.run(_nv_env([_nv()]))
        rows = _nv_rows(r)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["band"], "needs-verification")
        self.assertEqual(len(r["findings"]), 1)

    def test_partial_placeholder_is_not_promoted(self):
        f = self._proven(path="none", consequence="-")   # real trigger only
        self.assertTrue(score._nv_marked(f))
        r = score.run(_nv_env([f]))
        self.assertEqual(r["findings"], [])
        self.assertEqual([x["reason"] for x in r["filtered"]], ["nv-not-admitted"])
        self.assertEqual(r["nv_dropped"], 1)

    def test_substantive_text_is_not_a_placeholder(self):
        text = "none of the callers validate the host header"
        self.assertEqual(score._nv_value(text), text)
        f = self._proven(trigger=text)
        rows = _nv_rows(score.run(_nv_env([f])))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["needs_verification"]["trigger"], text)

    def test_placeholder_set_is_exactly_locked(self):
        self.assertEqual(score._NV_PLACEHOLDERS, frozenset({"n/a", "none", "-"}))
        for v in ("na", "null", "—", "None given"):
            with self.subTest(value=v):
                self.assertEqual(score._nv_value(v), v)

    def test_carried_unaffected(self):
        p1 = _nv_rows(score.run(_nv_env([_nv()])))[0]
        # A fresh re-report carrying only placeholders does not disturb the carry.
        r = score.run(_nv_env([_nv(**self._PLACEHOLDERS)],
                              carryforward=[_nv_cf(p1, _NV_FIRST, _NV_CODE)],
                              pass_number=2))
        rows = _nv_rows(r)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "persisted")
        self.assertEqual(rows[0]["stable_hash"], p1["stable_hash"])
        self.assertNotIn("nv_dropped", r)
        # A carried record is trusted as written, placeholders included.
        cf = _nv_cf(p1, _NV_FIRST, _NV_CODE)
        cf["needs_verification"].update(self._PLACEHOLDERS)
        r = score.run(_nv_env([], carryforward=[cf], pass_number=2))
        rows = _nv_rows(r)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "persisted")
        self.assertNotIn("nv_dropped", r)

    def _assert_mutant_drops_placeholder(self, target, replacement):
        f = self._proven(**self._PLACEHOLDERS)
        # Pristine: scored as a normal finding.
        pristine = score.run(_nv_env([json.loads(json.dumps(f))]))
        self.assertEqual(len(pristine["findings"]), 1)
        self.assertNotIn("nv_dropped", pristine)
        # Mutant: the placeholder record is marked, fails admission and is dropped.
        with mock.patch.object(score, target, replacement):
            mutant = score.run(_nv_env([json.loads(json.dumps(f))]))
        self.assertEqual(mutant["findings"], [])
        self.assertEqual([x["reason"] for x in mutant["filtered"]], ["nv-not-admitted"])
        self.assertEqual(mutant["nv_dropped"], 1)

    def test_mutant_nv_value_reverted_to_nv_field(self):
        self._assert_mutant_drops_placeholder("_nv_value", score._nv_field)

    # -- whole-field only (owner ratification of S11) ----------------------- #
    _WHOLE_FIELD_VARIANTS = ("N/A", "n/a", " NONE ", "-", "N/A.", "none.", "-.",
                             "n/a..", "none..", "  None.  ", "N/A\n", "\n none \n",
                             "NONE...")
    _NOT_PLACEHOLDERS = ("none of the callers.", "None\nthe callers never validate",
                         "N/A\nreached from the public handler", "-\nsee below",
                         "na", "null", "—", "n.a.", "N / A", "n/a,", "'none'",
                         "None given")
    # Owner decision (fix-1 follow-ups, S11): trailing periods only. A leading
    # period makes the field real text.
    _LEADING_PERIOD = ("...none", ".n/a", ".-", ".none.", ".-.", "..N/A..")

    def test_owner_named_trailing_variants_match(self):
        for v in ("N/A.", "none..", "-."):
            with self.subTest(value=v):
                self.assertEqual(score._nv_value(v), "")

    def test_leading_periods_are_not_a_placeholder(self):
        for v in self._LEADING_PERIOD:
            with self.subTest(value=v):
                self.assertEqual(score._nv_value(v), v)

    def test_leading_period_field_is_judged_by_admission(self):
        """`...none` is not a placeholder, and "not a placeholder" is not "a
        valid claim": the record is a Needs-verification claim that must pass
        the normal admission rule (here: too short), so it is dropped as
        nv-not-admitted, never auto-admitted and never scored as a plain
        finding."""
        f = self._proven(trigger="...none", path="...none", consequence="...none")
        self.assertTrue(score._nv_marked(f))
        r = score.run(_nv_env([f]))
        self.assertEqual(r["findings"], [])
        self.assertEqual([x["reason"] for x in r["filtered"]], ["nv-not-admitted"])
        self.assertEqual(r["nv_dropped"], 1)
        # One leading-period field among two real ones: still admission's call.
        real = "the parser trusts the header length field"
        g = self._proven(trigger="...none", path=real, consequence=real)
        r = score.run(_nv_env([g]))
        self.assertEqual(r["findings"], [])
        self.assertEqual([x["reason"] for x in r["filtered"]], ["nv-not-admitted"])

    def test_mutant_surrounding_periods_trips(self):
        def surrounding(v):
            text = score._nv_field(v)
            whole = " ".join(v.split()) if isinstance(v, str) else ""
            if whole.lower().strip(".").strip() in score._NV_PLACEHOLDERS:
                return ""
            return text
        self.assertEqual(score._nv_value("...none"), "...none")
        with mock.patch.object(score, "_nv_value", surrounding):
            self.assertEqual(score._nv_value("...none"), "")
            f = self._proven(trigger="...none", path="...none",
                             consequence="...none")
            self.assertFalse(score._nv_marked(f))

    def test_whole_field_variants_are_placeholders(self):
        for v in self._WHOLE_FIELD_VARIANTS:
            with self.subTest(value=v):
                self.assertEqual(score._nv_value(v), "")

    def test_text_after_a_placeholder_line_is_not_a_placeholder(self):
        for v in self._NOT_PLACEHOLDERS:
            with self.subTest(value=v):
                self.assertNotEqual(score._nv_value(v), "")

    def test_placeholder_first_line_with_more_text_takes_admission(self):
        """`None` followed by real text is a real field, so the record is a
        Needs-verification claim judged by admission (never silently scored
        as if the claim were absent)."""
        v = "None\nthe callers never validate"
        f = self._proven(trigger=v, path=v, consequence=v)
        self.assertTrue(score._nv_marked(f))
        r = score.run(_nv_env([f]))
        # Judged on the complete field (qualifying evidence): an NV row,
        # never a normal finding and never dropped.
        self.assertEqual(len(_nv_rows(r)), 1)
        self.assertEqual(len(r["findings"]), 1)
        self.assertEqual(r["filtered"], [])

    def test_placeholder_first_line_then_qualifying_evidence_is_admitted(self):
        """A placeholder first line followed by evidence that qualifies on its
        own: admission judges the complete field, so the claim becomes a
        Needs-verification row instead of being dropped."""
        f = self._proven(
            trigger="N/A\nload_config() is called with the request's path param",
            path="None.\nhandler -> load_config -> open() with no allowlist check",
            consequence="-\nany readable file on the host is returned to the caller")
        self.assertTrue(score.nv_admit(f))
        r = score.run(_nv_env([f]))
        self.assertEqual(len(_nv_rows(r)), 1)
        self.assertEqual(r["filtered"], [])
        self.assertIn("load_config()", _nv_rows(r)[0]["needs_verification"]["trigger"])

    def test_placeholder_first_line_then_unsupported_text_not_promoted(self):
        """Complete-field admission never promotes unsupported text: a
        placeholder followed by a short or hedge-only line still fails."""
        f = self._proven(trigger="N/A\nunclear", path="None\nmay break",
                         consequence="-\nmight break")
        self.assertFalse(score.nv_admit(f))
        r = score.run(_nv_env([f]))
        self.assertEqual(_nv_rows(r), [])
        self.assertEqual([x["reason"] for x in r["filtered"]], ["nv-not-admitted"])

    def test_mutant_first_line_match_trips(self):
        def first_line_value(v):
            text = " ".join(v.splitlines()[0].split()) if v else ""
            if text.lower().strip().strip(".").strip() in score._NV_PLACEHOLDERS:
                return ""
            return text
        self.assertNotEqual(score._nv_value("None\nthe callers never validate"), "")
        with mock.patch.object(score, "_nv_value", first_line_value):
            self.assertEqual(score._nv_value("None\nthe callers never validate"), "")
            f = self._proven(trigger="None\nx", path="None\ny", consequence="None\nz")
            self.assertFalse(score._nv_marked(f))

    def test_mutant_empty_placeholder_set(self):
        self._assert_mutant_drops_placeholder("_NV_PLACEHOLDERS", frozenset())


class TestNeedsVerificationCarry(unittest.TestCase):
    """Multi-pass Needs-verification carry: identity is assigned once, the item
    stays open unless its WHOLE recorded snippet is confirmed at HEAD (O-2)."""

    def _pass1(self, **kw):
        r = score.run(_nv_env([_nv(**kw)]))
        rows = _nv_rows(r)
        self.assertEqual(len(rows), 1)
        return rows[0]

    def _pass2(self, cf, findings=(), **over):
        return score.run(_nv_env(list(findings), carryforward=[cf], pass_number=2, **over))

    def _assert_open_recheck(self, r, h, refreshed=None, stored=_NV_CODE):
        rows = _nv_rows(r)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["status"], "needs-recheck")
        self.assertEqual(row["stable_hash"], h)
        self.assertEqual(r["fixed_since_last"], [])
        self.assertEqual(row["current_code"], refreshed if refreshed is not None else stored)
        self.assertEqual(row["members"][0]["obligation"], "needs-verification")
        return row

    def test_unchanged_with_rereport_is_one_persisted_row(self):
        p1 = self._pass1()
        r = self._pass2(_nv_cf(p1, _NV_FIRST, _NV_CODE), findings=[_nv()])
        rows = _nv_rows(r)
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(r["findings"]), 1)
        row = rows[0]
        self.assertEqual(row["status"], "persisted")
        self.assertEqual(row["stable_hash"], p1["stable_hash"])
        self.assertEqual(row["snapshot"], p1["snapshot"])
        self.assertEqual(row["current_code"], _NV_CODE)
        self.assertEqual(row["members"][0]["obligation"], "needs-verification")
        self.assertEqual(r["filtered"], [])

    def test_carried_nv_is_not_readmitted(self):
        p1 = self._pass1()
        cf = _nv_cf(p1, _NV_FIRST, _NV_CODE)
        cf["needs_verification"]["consequence"] = "may break"   # stored as written
        r = self._pass2(cf)
        self.assertEqual(len(_nv_rows(r)), 1)
        self.assertNotIn("nv_dropped", r)

    def test_nv_unchanged_fingerprint_is_persisted_no_recheck(self):
        for kw in ({}, {"line": None, "symbol": "load_config"}):
            with self.subTest(**kw):
                p1 = self._pass1(**kw)
                r = self._pass2(_nv_cf(p1, _NV_FIRST, _NV_CODE))
                row = _nv_rows(r)[0]
                self.assertEqual(row["status"], "persisted")
                self.assertEqual(row["stable_hash"], p1["stable_hash"])
                self.assertEqual(row["line"], kw.get("line", 12))
                if "symbol" in kw:
                    self.assertEqual(row["needs_verification"]["symbol"], "load_config")
                self.assertEqual(r["fixed_since_last"], [])
                self.assertNotIn("resolved", r)

    def test_file_move_keeps_nv_open(self):
        p1 = self._pass1()
        self._assert_open_recheck(self._pass2(_nv_cf(p1, None, None)), p1["stable_hash"])

    def test_rename_keeps_nv_open(self):
        p1 = self._pass1()
        renamed = _NV_CODE.replace("load_config", "load_settings")
        self._assert_open_recheck(
            self._pass2(_nv_cf(p1, "def load_settings(path):", renamed)),
            p1["stable_hash"], refreshed=renamed)

    def test_reformat_keeps_nv_open(self):
        p1 = self._pass1()
        rewrapped = ("def load_config(path):\n    raw = read(\n        path)\n"
                     "    limit = raw['parse_limit']\n    return Config(limit)")
        self._assert_open_recheck(self._pass2(_nv_cf(p1, _NV_FIRST, rewrapped)),
                                  p1["stable_hash"], refreshed=rewrapped)

    def _changed_body(self):
        return _NV_CODE.replace("return Config(limit)", "return Config(min(limit, 100))")

    def test_nv_changed_body_same_first_line_is_recheck(self):
        for kw in ({}, {"line": None, "symbol": "load_config"}):
            with self.subTest(**kw):
                p1 = self._pass1(**kw)
                changed = self._changed_body()
                row = self._assert_open_recheck(
                    self._pass2(_nv_cf(p1, _NV_FIRST, changed)), p1["stable_hash"],
                    refreshed=changed)
                self.assertEqual(row["line"], kw.get("line", 12))

    def test_nv_fingerprint_compare_is_load_bearing_mutation(self):
        p1 = self._pass1()
        with mock.patch.object(score, "_nv_carry_status", score.carry_forward_status):
            r = self._pass2(_nv_cf(p1, _NV_FIRST, self._changed_body()))
        row = _nv_rows(r)[0]
        self.assertEqual(row["status"], "persisted")
        self.assertEqual(row["current_code"], _NV_CODE)

    _GUARDED = ("def view(req):\n    if req.user.is_admin:\n"
                "        return secret\n    return None")
    _MOVED = ("def view(req):\n    if req.user.is_admin:\n"
              "    return secret\n    return None")

    def _guarded_pass1(self):
        return self._pass1(code=self._GUARDED)

    def test_nv_guarded_statement_moved_out_is_recheck(self):
        p1 = self._guarded_pass1()
        self._assert_open_recheck(
            self._pass2(_nv_cf(p1, "def view(req):", self._MOVED)), p1["stable_hash"],
            refreshed=self._MOVED, stored=self._GUARDED)
        # A uniform re-indent of the whole snippet is not evidence.
        shifted = "\n".join("    " + ln for ln in self._GUARDED.split("\n"))
        r = self._pass2(_nv_cf(p1, "    def view(req):", shifted))
        row = _nv_rows(r)[0]
        self.assertEqual(row["status"], "persisted")
        self.assertEqual(row["current_code"], self._GUARDED)

    def test_nv_relative_indent_is_load_bearing_mutation(self):
        p1 = self._guarded_pass1()
        with mock.patch.object(score, "_nv_code_key",
                               lambda text: "\n".join(score._nonblank_lines(text))):
            r = self._pass2(_nv_cf(p1, "def view(req):", self._MOVED))
        row = _nv_rows(r)[0]
        self.assertEqual(row["status"], "persisted")
        self.assertEqual(row["current_code"], self._GUARDED)

    def test_deleted_definition_surviving_reference_is_recheck(self):
        # The collector could not locate the stored first line (the definition
        # is deleted, a call site still names the symbol): canonical and window
        # are null. The scorer is never told the name survived.
        p1 = self._pass1(line=None, symbol="load_config")
        self._assert_open_recheck(self._pass2(_nv_cf(p1, None, None)), p1["stable_hash"])

    def test_nv_window_absent_is_recheck(self):
        p1 = self._pass1()
        self._assert_open_recheck(self._pass2(_nv_cf(p1, _NV_FIRST, None)), p1["stable_hash"])

    def test_nv_empty_snippet_is_unconfirmed_recheck(self):
        p1 = self._pass1()
        cf = _nv_cf(p1, _NV_FIRST, _NV_CODE, current_code="")
        self._assert_open_recheck(self._pass2(cf), p1["stable_hash"], refreshed=_NV_CODE)

    def test_carried_nv_keeps_stored_hash_verbatim(self):
        p1 = self._pass1()
        stored = "ab" * 32
        self.assertNotEqual(stored, score.stable_hash(_NV_FILE, "x = 1", _NV_TITLE))
        r = self._pass2(_nv_cf(p1, "x = 1", "x = 1", stable_hash=stored))
        self.assertEqual(_nv_rows(r)[0]["stable_hash"], stored)
        fresh = _nv_rows(score.run(_nv_env([_nv()])))[0]
        self.assertEqual(fresh["stable_hash"], score.stable_hash(_NV_FILE, _NV_FIRST, _NV_TITLE))

    def _recheck(self, p1, verdict, agent="bugs", canonical=None, window=None):
        req = {"token": "T1", "agents": ["bugs"], "stable_hash": p1["stable_hash"],
               "file": _NV_FILE, "line": p1["line"], "agent": "bugs", "title": _NV_TITLE}
        v = {"source": "recheck", "token": "T1", "verdict": verdict,
             "reason": "limit is now clamped before use", "agent": agent}
        return self._pass2(_nv_cf(p1, canonical, window), recheck_requests=[req],
                           verdicts=[v], head_sha="c0ffee")

    def test_recheck_verdict_closes_with_evidence(self):
        p1 = self._pass1()
        r = self._recheck(p1, "resolved")
        self.assertEqual(_nv_rows(r), [])
        self.assertEqual(r["fixed_since_last"], [])
        self.assertEqual(len(r["resolved"]), 1)
        res = r["resolved"][0]
        self.assertEqual(res["stable_hash"], p1["stable_hash"])
        self.assertEqual(res["resolution"]["source"], "recheck")
        self.assertEqual(res["resolution"]["agents"], ["bugs"])
        self.assertEqual(res["resolution"]["head_sha"], "c0ffee")
        self.assertEqual(res["resolution"]["reason"], "limit is now clamped before use")

    def test_still_applies_keeps_nv_open(self):
        p1 = self._pass1()
        r = self._recheck(p1, "still-applies")
        self._assert_open_recheck(r, p1["stable_hash"])
        self.assertNotIn("resolved", r)

    def test_unasked_agent_cannot_close_nv(self):
        p1 = self._pass1()
        r = self._recheck(p1, "resolved", agent="security")
        self._assert_open_recheck(r, p1["stable_hash"])
        self.assertIn("verdict: agent not asked", [x["reason"] for x in r["filtered"]])
        self.assertNotIn("resolved", r)

    def test_persisted_nv_rejects_resolved(self):
        p1 = self._pass1()
        r = self._recheck(p1, "resolved", canonical=_NV_FIRST, window=_NV_CODE)
        row = _nv_rows(r)[0]
        self.assertEqual(row["status"], "persisted")
        self.assertIn("verdict: record not needs-recheck", [x["reason"] for x in r["filtered"]])
        self.assertNotIn("resolved", r)

    def test_symbol_only_nv_stable_across_passes(self):
        p1 = self._pass1(line=None, symbol="load_config")
        r = self._pass2(_nv_cf(p1, _NV_FIRST, _NV_CODE))
        row = _nv_rows(r)[0]
        self.assertEqual(row["status"], "persisted")
        self.assertEqual(row["stable_hash"], p1["stable_hash"])
        self.assertIsNone(row["line"])
        self.assertEqual(row["needs_verification"]["symbol"], "load_config")
        self.assertEqual(r["fixed_since_last"], [])

    def test_symbol_only_nv_removed_is_recheck_not_closed(self):
        p1 = self._pass1(line=None, symbol="load_config")
        row = self._assert_open_recheck(self._pass2(_nv_cf(p1, None, None)), p1["stable_hash"])
        self.assertIsNone(row["line"])

    def test_unlocated_nv_is_never_fixed_since_last_mutation(self):
        for kw in ({}, {"line": None, "symbol": "load_config"}):
            with self.subTest(**kw):
                p1 = self._pass1(**kw)
                with mock.patch.object(score, "_NV_UNLOCATED_STATUS", "fixed-since-last"):
                    r = self._pass2(_nv_cf(p1, None, None))
                self.assertEqual(_nv_rows(r), [])
                self.assertEqual(len(r["fixed_since_last"]), 1)


class TestWeakNoteDropped(unittest.TestCase):
    """R5/O-4: a weak note beside a qualifying lead is counted, never boosts."""

    def _run(self, findings):
        return score.run(_hl_env(findings, _Q_RANGES, codex=_JOINED))

    def test_weak_note_beside_qualifying_lead_is_counted(self):
        r = self._run([_q("cdx", score.CODEX_AGENT, 20, 99, "medium"),
                       _q("arch", "architecture", 20, 40, "low")])
        self.assertEqual(r["nv_dropped_weak"], 1)
        row = _rows(r)["cdx"]
        self.assertEqual(row["band"], "warning")
        self.assertIn("architecture", [m["agent"] for m in row["members"]])
        self.assertNotIn("nv_dropped", r)

    def test_two_qualifying_members_count_nothing(self):
        r = self._run([_q("sec", "security", 20, 88, "high"),
                       _q("bug", "bugs", 20, 70, "high")])
        self.assertEqual(len(r["findings"]), 1)
        self.assertNotIn("nv_dropped_weak", r)

    def _no_member_qualifies(self):
        return [_q("arch", "architecture", 20, 40, "low"),
                _q("bug", "bugs", 20, 35, "low")]

    def test_no_member_qualifies_counts_nothing(self):
        r = self._run(self._no_member_qualifies())
        self.assertEqual(r["findings"], [])
        self.assertNotIn("nv_dropped_weak", r)
        self.assertNotIn("nv_dropped", r)

    def test_weak_note_lead_precondition_mutation(self):
        # Remove the qualifies(lead) precondition from the REAL source and run it.
        import types
        with open(SCORE_PY, encoding="utf-8") as fh:
            src = fh.read()
        guard = "        if qualifies(best_member):\n"
        self.assertEqual(src.count(guard), 1)
        mutant = types.ModuleType("score_weak_mutant")
        exec(compile(src.replace(guard, "        if True:\n"), "score_weak_mutant", "exec"),
             mutant.__dict__)
        r = mutant.run(_hl_env(self._no_member_qualifies(), _Q_RANGES, codex=_JOINED))
        self.assertEqual(r["nv_dropped_weak"], 1)


class TestRollbackNeedsVerification(unittest.TestCase):
    """R10 across a plugin rollback: an undecided Needs-verification item never
    passes an older finalize and never vanishes through an older review."""

    @classmethod
    def setUpClass(cls):
        cls.OLD_CS = _blob_module(OLD_CARRY_STATE_BLOB, "old_carry_state")
        cls.OLD_GATE = _blob_module(OLD_FINALIZE_GATE_BLOB, "old_finalize_gate")
        cls.OLDSP = _blob_module(OLD_STATEPATH_BLOB, "old_statepath")
        cls.old_scorer = replay.load_scorer("blob:" + PRE_D05_SCORER_BLOB)

    # -- fixtures ------------------------------------------------------------ #
    def _row(self, **kw):
        rows = _nv_rows(score.run(_nv_env([_nv(**kw)])))
        self.assertEqual(len(rows), 1)
        return rows[0]

    def _symbol_row(self):
        return self._row(id_="nv-sym", line=None, symbol="load_config")

    def _line_row(self):
        return self._row(id_="nv-line", line=12, title="parse_limit 300 reaches Config")

    def _old_decide(self, state):
        counts = self.OLD_CS.finalize_counts(state)
        self.assertIsNotNone(counts)
        return counts, self.OLD_GATE.decide(_six(counts))["action"]

    def _shipped_review(self, state, head_files):
        """One ORDINARY review on the shipped plugin: carry the open last-pass
        rows, collect by the pre-53 rule, score with the shipped scorer, and
        append the pass entry. -> (scorer output, new state)."""
        last = state["passes"][-1]
        carry = [f for f in last["findings"] if f.get("status") in _NV_OPEN]
        n = last["pass_number"] + 1
        out = self.old_scorer.run({"command": "review", "all_mode": False, "pass_number": n,
                                   "changed_line_ranges": {}, "findings": [],
                                   "carryforward": _old_collect(carry, head_files)})
        new = json.loads(json.dumps(state))
        new["passes"].append(_pass_entry(n, out))
        return out, new

    def _neutralise_refusal(self):
        real = carry_state.finalize_counts

        def fake(state, head_blobs=None):
            return dict(real(state, head_blobs) or {}, undecided_nv=0, undecided_nv_hashes=[])
        return mock.patch.object(carry_state, "finalize_counts", fake)

    # -- the shipped reader ---------------------------------------------------- #
    def test_old_reader_approves_without_marker_reproduction(self):
        row = self._symbol_row()
        unmarked = dict(row)
        del unmarked["members"]
        counts, action = self._old_decide(_nv_state([unmarked]))
        self.assertEqual((counts["outstanding_cw"], counts["unacknowledged_medium"]), (0, 0))
        self.assertEqual(action, "write")

    def test_old_reader_refuses_open_nv_state(self):
        state = _nv_state([self._symbol_row()])
        before = json.dumps(state, sort_keys=True)
        self.assertIsNone(self.OLD_CS.finalize_counts(state))
        self.assertEqual(self.OLD_CS.state_reason(state), self.OLD_CS.REASON_OBLIGATION)
        self.assertEqual(json.dumps(state, sort_keys=True), before)
        # The old reader's own counts command (what its Finalize ran before
        # the gate) refuses: non-zero exit, no counts JSON, its one line on
        # stderr, so the old Finalize stops before the gate.
        err = io.StringIO()
        with mock.patch("sys.stderr", err):
            code, out = self.OLD_CS.run(["finalize-counts"], json.dumps(state))
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err.getvalue(), self.OLD_CS.REASON_OBLIGATION)
        self.assertEqual(json.dumps(state, sort_keys=True), before)

    def test_nv_marker_is_load_bearing_mutation(self):
        h = score.stable_hash(_NV_FILE, _NV_FIRST, _NV_TITLE)
        with mock.patch.object(score, "_NV_MEMBER_OBLIGATION",
                               {"stable_hash": h, "band": score.NV_BAND}):
            row = self._row(line=None, symbol="load_config")
        counts, action = self._old_decide(_nv_state([row]))
        self.assertEqual(counts["outstanding_cw"], 0)
        self.assertEqual(action, "write")

    def test_decided_nv_row_still_halts_old_reader(self):
        row = self._symbol_row()
        decisions = {row["stable_hash"]: _decision_for(row)}
        state = _nv_state([row], copy.deepcopy(decisions))
        self.assertIsNone(self.OLD_CS.finalize_counts(state))
        self.assertEqual(self.OLD_CS.state_reason(state), self.OLD_CS.REASON_OBLIGATION)
        self.assertEqual(state["decisions"], decisions)

    # -- the downgrade procedure ------------------------------------------------ #
    def test_downgrade_refuses_undecided_nv(self):
        sym, line = self._symbol_row(), self._line_row()
        state = _nv_state([sym, line], {line["stable_hash"]: _decision_for(line)})
        before = json.dumps(state, sort_keys=True)
        converted, message = _downgrade_phase53(state)
        self.assertIsNone(converted)
        self.assertIn(sym["stable_hash"], message)
        self.assertNotIn(line["stable_hash"], message)
        self.assertEqual(json.dumps(state, sort_keys=True), before)

    def test_downgrade_refusal_is_load_bearing_mutation(self):
        sym, line = self._symbol_row(), self._line_row()
        state = _nv_state([sym, line], {line["stable_hash"]: _decision_for(line)})
        with self._neutralise_refusal():
            converted, message = _downgrade_phase53(state)
        self.assertIsNone(message)
        rows = {f["stable_hash"]: f for f in converted["passes"][-1]["findings"]}
        self.assertEqual(rows[sym["stable_hash"]]["band"], "warning")
        self.assertIsNone(rows[sym["stable_hash"]]["line"])
        self.assertNotIn(sym["stable_hash"], converted["decisions"])

    def test_downgrade_decided_rows_convert_and_keep_decisions(self):
        sym, line = self._symbol_row(), self._line_row()
        decisions = {r["stable_hash"]: _decision_for(r) for r in (sym, line)}
        state = _nv_state([sym, line], copy.deepcopy(decisions))
        original = json.dumps(state, sort_keys=True)
        converted, message = _downgrade_phase53(state)
        self.assertIsNone(message)
        for f in converted["passes"][-1]["findings"]:
            self.assertEqual(f["band"], "warning")
            self.assertNotIn("needs_verification", f)
            self.assertNotIn("members", f)
        self.assertEqual(converted["decisions"], decisions)
        self.assertIsNotNone(self.OLD_CS.finalize_counts(converted))
        for f in converted["passes"][-1]["findings"]:
            self.assertEqual(self.OLD_CS.decision_state(f, converted), "stale")
        self.assertEqual(json.dumps(state, sort_keys=True), original)

    def test_downgrade_then_old_review_cannot_approve_undecided(self):
        sym, line = self._symbol_row(), self._line_row()
        head = {_NV_FILE: "import os\n\nCONFIG = None\n"}   # line 12 is gone
        decisions = {r["stable_hash"]: _decision_for(r) for r in (sym, line)}
        converted, message = _downgrade_phase53(_nv_state([sym, line], decisions))
        self.assertIsNone(message)
        out, after = self._shipped_review(converted, head)
        gone = {(e["file"], e["line"], e["title"]) for e in out["fixed_since_last"]}
        for r in (sym, line):
            self.assertIn((r["file"], r["line"], r["title"]), gone)
        _, action = self._old_decide(after)
        self.assertEqual(action, "write")
        for r in (sym, line):
            self.assertIn(r["stable_hash"], after["decisions"])
            self.assertTrue(after["decisions"][r["stable_hash"]]["reason"])

    def test_downgrade_then_old_review_undecided_harm_reproduced_mutation(self):
        sym, line = self._symbol_row(), self._line_row()
        head = {_NV_FILE: "import os\n\nCONFIG = None\n"}
        state = _nv_state([sym, line], {line["stable_hash"]: _decision_for(line)})
        with self._neutralise_refusal():
            converted, message = _downgrade_phase53(state)
        self.assertIsNone(message)
        _, after = self._shipped_review(converted, head)
        _, action = self._old_decide(after)
        self.assertEqual(action, "write")
        self.assertNotIn(sym["stable_hash"], after["decisions"])
        self.assertNotIn(sym["stable_hash"],
                         [f["stable_hash"] for f in after["passes"][-1]["findings"]])

    def test_old_scorer_rescoring_path(self):
        p1 = self._row(conf=85)
        env = _nv_env([], carryforward=[_nv_cf(p1, _NV_FIRST, _NV_CODE)], pass_number=2)
        old = self.old_scorer.run(json.loads(json.dumps(env)))
        self.assertEqual(len(old["findings"]), 1)
        row = old["findings"][0]
        self.assertNotIn("needs_verification", row)
        self.assertIn(row["band"], ("critical", "warning", "medium", "low"))
        self.assertGreater(row["orchestrator_score"], 0)
        self.assertFalse(any(isinstance(m.get("obligation"), str) for m in row.get("members", [])))
        cur = _nv_rows(score.run(json.loads(json.dumps(env))))
        self.assertEqual(len(cur), 1)
        self.assertEqual(cur[0]["members"][0]["obligation"], score._NV_MEMBER_OBLIGATION)

    # -- the separate Phase-53 state location ------------------------------------ #
    _CONTEXTS = (
        ("gsd", {"phase_id": "40-prose-diet-restructure-for-opus-5"}),
        ("default", {"repo": "triggarr", "branch": ""}),
        ("pr", {"repo": "r", "branch": "feat/x"}),
        ("range", {"repo": "r", "branch": "main"}),
        ("all", {"repo": "r", "branch": "main", "narrow": ""}),
        ("default", {"repo": "format-53", "branch": ""}),
        ("gsd", {"phase_id": "format-53-false-alarm"}),
    )

    def _prefix(self):
        return statepath.STATE_DIR + "/" + statepath.FORMAT_SUBDIR + "/"

    def test_shipped_resolver_never_reaches_phase53_location(self):
        for mode, kw in self._CONTEXTS:
            with self.subTest(mode=mode, **kw):
                old, _ = self.OLDSP.resolve(mode, **kw)
                new, _ = statepath.resolve_current(mode, **kw)
                self.assertIsInstance(old, str)
                self.assertFalse(old.startswith(self._prefix()))
                self.assertTrue(new.startswith(self._prefix()))
                self.assertNotEqual(old, new)
        self.assertEqual(self.OLDSP.resolve("default", repo="format-53", branch="")[0],
                         ".turingmind/state/format-53-.json")
        state_prose = _blob_text(OLD_STATE_PROSE_BLOB)
        self.assertIn('STATE_FILE=".turingmind/state/${PHASE_ID}.json"', state_prose)
        self.assertIn('STATE_FILE=".turingmind/state/$(git rev-parse --show-toplevel '
                      '| xargs basename)-${BRANCH_SLUG}.json"', state_prose)
        self.assertNotIn("format-53", state_prose)
        all_prose = _blob_text(OLD_STATE_ALL_PROSE_BLOB)
        self.assertIn(".turingmind/state/by-mode/all/", all_prose)
        self.assertNotIn("format-53", all_prose)

    def test_phase53_location_prefix_is_load_bearing_mutation(self):
        with mock.patch.object(statepath, "FORMAT_SUBDIR", ""):
            for mode, kw in self._CONTEXTS[:2]:
                with self.subTest(mode=mode):
                    self.assertEqual(self.OLDSP.resolve(mode, **kw)[0],
                                     statepath.resolve_current(mode, **kw)[0])

    def _paths(self, tmp):
        old = os.path.join(tmp, self.OLDSP.resolve("gsd", phase_id=_NV_PHASE_ID)[0])
        new = os.path.join(tmp, statepath.resolve_current("gsd", phase_id=_NV_PHASE_ID)[0])
        os.makedirs(os.path.dirname(old), exist_ok=True)
        os.makedirs(os.path.dirname(new), exist_ok=True)
        return old, new

    def _old_format_state(self):
        f = make_finding(id="w-1", file="src/other.py", line=3, title="unchecked read",
                         agent_confidence=90, severity="high", current_code="data = fh.read()",
                         canonical_line_content="data = fh.read()",
                         source_window=["a", "b", "c", "d", "e"])
        out = self.old_scorer.run({"command": "review", "all_mode": False, "pass_number": 1,
                                   "changed_line_ranges": {"src/other.py": [[1, 9]]},
                                   "carryforward": [], "findings": [f]})
        self.assertEqual(out["findings"][0]["band"], "warning")
        st = {"medium_acknowledgments": {}, "passes": [_pass_entry(1, out)]}
        st["decisions"] = {out["findings"][0]["stable_hash"]: {
            "decision": "dismiss", "reason": "bounded by the caller", "at_pass": 1}}
        return st

    _HEAD = {_NV_FILE: "import os\n", "src/other.py": "import io\n\ndata = fh.read()\n"}

    def _shipped_pipeline(self, old_path):
        """The ACTUAL 2.11.1 ordinary review + persist + finalize, against the
        path the shipped resolver gives. -> (scorer output, gate action)."""
        with open(old_path, encoding="utf-8") as fh:
            state = json.load(fh)
        out, new = self._shipped_review(state, self._HEAD)
        _write_json(old_path, new)
        with open(old_path, encoding="utf-8") as fh:
            _, action = self._old_decide(json.load(fh))
        return out, action

    def test_actual_2111_run_leaves_phase53_state_byte_unchanged(self):
        sym = self._symbol_row()
        with tempfile.TemporaryDirectory() as tmp:
            old_path, new_path = self._paths(tmp)
            self.assertNotEqual(old_path, new_path)
            _write_json(new_path, _nv_state([sym], {}))
            before = _sha(new_path)
            _write_json(old_path, self._old_format_state())
            old_before = _sha(old_path)
            _, action = self._shipped_pipeline(old_path)
            self.assertEqual(action, "write")
            self.assertEqual(_sha(new_path), before)
            self.assertNotEqual(_sha(old_path), old_before)
            with open(new_path, encoding="utf-8") as fh:
                counts = _nv_counts(json.load(fh))
            self.assertEqual(counts["undecided_nv"], 1)
            self.assertEqual(counts["undecided_nv_hashes"], [sym["stable_hash"]])

    def test_phase53_location_isolation_is_load_bearing_mutation(self):
        sym = self._symbol_row()
        collapse = lambda mode, **kw: statepath.resolve(mode, **kw)  # noqa: E731
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(statepath, "resolve_current", collapse):
            old_path, new_path = self._paths(tmp)
            self.assertEqual(old_path, new_path)
            _write_json(new_path, _nv_state([sym], {}))
            before = _sha(new_path)
            out, action = self._shipped_pipeline(old_path)
            self.assertNotEqual(_sha(new_path), before)
            self.assertIn((sym["file"], sym["line"], sym["title"]),
                          {(e["file"], e["line"], e["title"]) for e in out["fixed_since_last"]})
            with open(new_path, encoding="utf-8") as fh:
                after = json.load(fh)
            self.assertNotIn(sym["stable_hash"],
                             [f["stable_hash"] for f in after["passes"][-1]["findings"]])
            self.assertNotIn(sym["stable_hash"], after.get("decisions", {}))
            self.assertEqual(action, "write")

    def _downgrade_tree(self, tmp, decided=True, existing_old=True):
        sym, line = self._symbol_row(), self._line_row()
        rows = (sym, line) if decided else (line,)
        old_path, new_path = self._paths(tmp)
        _write_json(new_path, _nv_state([sym, line], {r["stable_hash"]: _decision_for(r)
                                                      for r in rows}))
        if existing_old:
            _write_json(old_path, self._old_format_state())
        return old_path, new_path

    def test_downgrade_writes_to_old_location_and_keeps_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_path, new_path = self._downgrade_tree(tmp)
            with open(new_path, "rb") as fh:
                original = fh.read()
            with open(old_path, "rb") as fh:
                prior_old = fh.read()
            self.assertIsNone(_downgrade_phase53_files(new_path, old_path))
            with open(new_path, "rb") as fh:
                self.assertEqual(fh.read(), original)
            with open(new_path + ".pre-downgrade.bak", "rb") as fh:
                self.assertEqual(fh.read(), original)
            with open(old_path + ".pre-downgrade.bak", "rb") as fh:
                self.assertEqual(fh.read(), prior_old)
            with open(old_path, encoding="utf-8") as fh:
                converted = json.load(fh)
            self.assertEqual(converted, _downgrade_phase53(json.loads(original))[0])
            self.assertTrue(all(f["band"] == "warning"
                                for f in converted["passes"][-1]["findings"]))

    def test_downgrade_refusal_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_path, new_path = self._downgrade_tree(tmp, decided=False)
            before = (_sha(new_path), _sha(old_path))
            message = _downgrade_phase53_files(new_path, old_path)
            self.assertTrue(message.startswith("refused:"))
            self.assertEqual((_sha(new_path), _sha(old_path)), before)
            self.assertFalse(os.path.exists(new_path + ".pre-downgrade.bak"))
            self.assertFalse(os.path.exists(old_path + ".pre-downgrade.bak"))

    def test_downgrade_backup_is_load_bearing_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_path, new_path = self._downgrade_tree(tmp)
            with open(old_path, "rb") as fh:
                prior_old = fh.read()
            with mock.patch.object(shutil, "copyfile", lambda *a, **k: None):
                self.assertIsNone(_downgrade_phase53_files(new_path, old_path))
            with open(old_path, "rb") as fh:
                self.assertNotEqual(fh.read(), prior_old)
            self.assertFalse(os.path.exists(old_path + ".pre-downgrade.bak"))


class TestNearbyAt(unittest.TestCase):

    def test_survivor_stamps_nearby_at_when_window_hit(self):
        R1, row = _na_survivor_stamp()
        self.assertEqual((R1["band"], row["band"]), ("warning", "warning"))
        self.assertNotIn("nearby_at", R1["snapshot"])
        self.assertEqual(row["snapshot"]["nearby_at"], 2)
        self.assertEqual(row["snapshot"]["at_pass"], 2)

    def test_survivor_window_edges(self):
        R1 = _na_pass1()
        # D-14: symmetric; 5 above hits, 6 above misses (same below).
        for at, hit in ((11, True), (13, True), (15, True), (16, False), (9, True),
                        (5, True), (4, False)):
            with self.subTest(at=at):
                row = _na_row(_na_pass2(R1, {"src/a.py": [[at, at]]}))
                self.assertEqual(row["band"], "warning")
                if hit:
                    self.assertEqual(row["snapshot"]["nearby_at"], 2)
                else:
                    self.assertNotIn("nearby_at", row["snapshot"])

    def test_survivor_no_stamp_outside_window(self):
        R1 = _na_pass1()
        # D-14: 6 below (16) and 6 above (4) are both outside the window.
        for ranges in ({"src/a.py": [[16, 16]]}, {"src/a.py": [[4, 4]]},
                       {"src/b.py": [[10, 10]]}):
            with self.subTest(ranges=ranges):
                row = _na_row(_na_pass2(R1, ranges))
                self.assertEqual((R1["band"], row["band"]), ("warning", "warning"))
                self.assertNotIn("nearby_at", row["snapshot"])
                self.assertEqual(row["snapshot"], R1["snapshot"])

    def test_survivor_carries_prior_nearby_at_on_keep_branch(self):
        row2, row3 = _na_keep_carry()
        self.assertEqual((row2["band"], row3["band"]), ("warning", "warning"))
        self.assertEqual(row3["snapshot"], row2["snapshot"])
        self.assertEqual(row3["snapshot"]["nearby_at"], 2)
        self.assertEqual(row3["snapshot"]["at_pass"], 2)

    def test_survivor_carries_prior_nearby_at_on_refresh_branch(self):
        row2, row3 = _na_refresh_carry()
        self.assertEqual((row2["band"], row3["band"]), ("warning", "warning"))
        self.assertEqual(row3["snapshot"]["at_pass"], 3)
        self.assertEqual(row3["snapshot"]["band"], "warning")
        self.assertEqual(row3["snapshot"]["nearby_at"], 2)

    def test_kept_open_row_stamps_and_carries(self):
        row2, row3 = _na_kept_open()
        self.assertEqual((row2["band"], row3["band"]), ("warning", "warning"))
        self.assertEqual(row2["kept_open"], "below-min-confidence")
        self.assertEqual(row3["kept_open"], "below-min-confidence")
        self.assertEqual(row2["snapshot"]["nearby_at"], 2)
        self.assertEqual(row3["snapshot"]["nearby_at"], 2)
        self.assertEqual(row3["snapshot"], row2["snapshot"])

    def test_obligation_member_stamps_and_carries(self):
        R1, lead3, obl3, obl4 = _na_obligation()
        self.assertEqual(lead3["band"], "critical")
        self.assertEqual(obl3["band"], R1["band"])
        # The change reached the MEMBER's line, not the lead's window.
        self.assertNotIn("nearby_at", lead3["snapshot"])
        self.assertEqual(obl3["snapshot"]["nearby_at"], 3)
        self.assertEqual(obl3["snapshot"]["at_pass"], 3)
        self.assertEqual(obl4["snapshot"], obl3["snapshot"])

    def test_independent_trigger_unchanged(self):
        rec = {"file": "src/a.py", "line": 10}
        cases = [
            (rec, {}, {"src/a.py": [[15, 15]]}),
            (rec, {}, {"src/a.py": [[16, 16]]}),
            (rec, {}, {"src/a.py": [[9, 9]]}),
            # D-14: the trigger widens with the window (5 above hits, 6 misses).
            (rec, {}, {"src/a.py": [[5, 5]]}),
            (rec, {}, {"src/a.py": [[4, 4]]}),
            # Line-1 clip: a line near the top still sees an edit above it.
            ({"file": "src/a.py", "line": 3}, {}, {"src/a.py": [[1, 1]]}),
            (rec, {}, {"src/b.py": [[10, 10]]}),
            (rec, {"src/a.py": []}, {}),
            (rec, {"tests/test_a.py": []}, {}),
            ({"file": "src/a.py", "line": None}, {}, {"src/a.py": [[1, 99]]}),
            ({"file": "", "line": 10}, {"": []}, {"": [[10, 10]]}),
            (rec, {}, None),
        ]
        for record, touched, ranges in cases:
            with self.subTest(record=record, touched=touched, ranges=ranges):
                want = (_nonempty(record.get("file"))
                        and (record["file"] in touched
                             or any(score._is_associated_test(p, record["file"])
                                    for p in touched)
                             or score._nearby_changed(record, ranges)))
                self.assertEqual(score._independent_trigger(record, touched, ranges),
                                 bool(want))
        with open(SCORE_PY, "r", encoding="utf-8") as fh:
            src = fh.read()
        self.assertEqual(src.count('status == "persisted" and not _independent_trigger('), 1)
        self.assertEqual(src.count("return _nearby_changed(record, changed_line_ranges)"), 1)

    def test_fresh_finding_cannot_forge_nearby_at(self):
        for ranges in ({"src/a.py": [[20, 20]]}, _NA_HIT):
            with self.subTest(ranges=ranges):
                row = _na_forge(ranges)
                self.assertEqual(row["status"], "new")
                self.assertNotIn("nearby_at", row["snapshot"])
                self.assertEqual(row["snapshot"]["at_pass"], 2)

    def test_snapshot_for_carried_arm(self):
        # A carried lead record (expanded member: no top-level snapshot) is
        # stamped on a nearby change; a fresh finding never is.
        bare = {"file": "src/a.py", "line": 10, "canonical_line_content": "a_line",
                "band": "warning"}
        snap = score._snapshot_for(dict(bare), 2, nearby=True, carried=True)
        self.assertEqual(snap, {"at_pass": 2, "file": "src/a.py", "line": 10,
                                "canonical_line_content": "a_line", "band": "warning",
                                "nearby_at": 2})
        self.assertNotIn("nearby_at",
                         score._snapshot_for(dict(bare), 2, nearby=True, carried=False))
        self.assertNotIn("nearby_at",
                         score._snapshot_for(dict(bare), 2, nearby=False, carried=True))
        prior = dict(bare, snapshot={"at_pass": 1, "file": "src/a.py", "line": 10,
                                     "canonical_line_content": "a_line",
                                     "band": "warning"})
        self.assertEqual(
            score._snapshot_for(prior, 2, nearby=True, carried=False).get("nearby_at"), 2)

    def test_hash_and_golden_digest_unchanged(self):
        self.assertEqual(score.stable_hash("a.py", "  x=1", "title"), GOLDEN_DIGEST)
        R1, row = _na_survivor_stamp()
        self.assertEqual(row["stable_hash"], R1["stable_hash"])


class TestPhase57Mutants(unittest.TestCase):
    """Each mutant removes one nearby-stamp or dedup guard from score.py; the
    real scorer passes the scenario and the mutant fails it."""

    @classmethod
    def setUpClass(cls):
        with open(SCORE_PY, "r", encoding="utf-8") as fh:
            cls.src = fh.read()

    def _mod(self, name, old, new):
        from test_confirmed_fix import _mutant
        self.assertEqual(self.src.count(old), 1, "mutation target not unique: %r" % old)
        return _mutant(SCORE_PY, name, old, new)

    def _trips(self, name, old, new, check):
        """`check(sc)` raises AssertionError when the guard is missing."""
        check(score)
        mod = self._mod(name, old, new)
        with self.assertRaises(AssertionError):
            check(mod)

    def test_m57_01_stamp_removed(self):
        def check(sc):
            _, row = _na_survivor_stamp(sc)
            assert row["snapshot"].get("nearby_at") == 2, row["snapshot"]
        self._trips("score_m57_01",
                    'cur["nearby_at"] = cur["at_pass"]\n',
                    "pass\n", check)

    def test_m57_02_keep_branch_carry_removed(self):
        def check(sc):
            _, row3 = _na_keep_carry(sc)
            assert row3["snapshot"].get("nearby_at") == 2, row3["snapshot"]
        self._trips("score_m57_02",
                    'kept["nearby_at"] = prior_nearby\n',
                    "pass\n", check)

    def test_m57_03_refresh_branch_carry_removed(self):
        def check(sc):
            _, row3 = _na_refresh_carry(sc)
            assert row3["snapshot"]["at_pass"] == 3, row3["snapshot"]
            assert row3["snapshot"].get("nearby_at") == 2, row3["snapshot"]
        self._trips("score_m57_03",
                    'cur["nearby_at"] = prior_nearby\n',
                    "pass\n", check)

    def test_m57_04_kept_open_stamp_removed(self):
        def check(sc):
            row2, _ = _na_kept_open(sc)
            assert row2["kept_open"] == "below-min-confidence", row2
            assert row2["snapshot"].get("nearby_at") == 2, row2["snapshot"]
        self._trips("score_m57_04",
                    'row["snapshot"] = _snapshot_for(row, pass_number, nearby=row_nearby,',
                    'row["snapshot"] = _snapshot_for(row, pass_number, nearby=False,',
                    check)

    def test_m57_05_obligation_stamp_removed(self):
        def check(sc):
            _, _, obl3, _ = _na_obligation(sc)
            assert obl3["snapshot"].get("nearby_at") == 3, obl3["snapshot"]
        self._trips("score_m57_05",
                    "return dict(obl, snapshot=_snapshot_for(basis, pass_number, "
                    "nearby=nearby))",
                    "return dict(obl, snapshot=_snapshot_for(basis, pass_number, "
                    "nearby=False))",
                    check)

    def test_m57_06_ingress_snapshot_scrub_removed(self):
        def check(sc):
            for ranges in ({"src/a.py": [[20, 20]]}, _NA_HIT):
                row = _na_forge(ranges, sc)
                assert "nearby_at" not in row["snapshot"], row["snapshot"]
        self._trips("score_m57_06",
                    'if k not in ("status", "members", "snapshot", "resolution", '
                    '"kept_open",',
                    'if k not in ("status", "members", "resolution", "kept_open",',
                    check)


    def test_m57_07_dedup_obligation_attach_removed(self):
        # The carried obligation is dropped when the fresh duplicate wins.
        self._trips("score_m57_07",
                    '                    ref_kept["obligation"] = _refreshed_obligation(\n',
                    '                    _refreshed_obligation(\n',
                    _od_check)

    def test_m57_08_carried_arm_removed(self):
        def check(sc):
            snap = sc._snapshot_for({"file": "src/a.py", "line": 10,
                                     "canonical_line_content": "a_line",
                                     "band": "warning"},
                                    2, nearby=True, carried=True)
            assert snap.get("nearby_at") == 2, snap
        self._trips("score_m57_08",
                    "(isinstance(prior, dict) or carried)",
                    "isinstance(prior, dict)", check)


class TestObligationPreservingDedup(unittest.TestCase):

    def test_fresh_duplicate_outranking_carried_keeps_obligation(self):
        R1, cf, dup, _ = _od_scenario()
        self.assertEqual(R1["band"], "medium")
        # The fixture exercises the dedup branch: the fresh duplicate and the
        # carried record share one occurrence identity.
        self.assertEqual(score._finding_identity(dup), score._finding_identity(cf))
        R1, row, obl = _od_check()
        self.assertEqual(row["band"], "critical")
        self.assertNotEqual(row["stable_hash"], R1["stable_hash"])
        for k in _KO_STORED:
            self.assertEqual(obl[k], R1[k], k)
        self.assertEqual(obl["snapshot"], R1["snapshot"])
        self.assertNotIn("obligation", row["members"][0])

    def test_lead_own_record_is_not_given_an_obligation(self):
        R1 = _od_pass1()
        cf = _carried(R1, {"bugs": "a_line"})
        r2 = score.run(_hl_env([_od_dup()], {}, carryforward=[cf], pass_number=2))
        self.assertEqual(len(r2["findings"]), 1, r2)
        row = r2["findings"][0]
        self.assertEqual(row["stable_hash"], R1["stable_hash"])
        self.assertEqual(len(row["members"]), 1)
        self.assertNotIn("obligation", row["members"][0])

    def test_dedup_without_carried_twin_unchanged(self):
        r2 = score.run(_hl_env([_od_dup(), _od_dup(conf=60, id_="A3"), _od_c()], {},
                               pass_number=2))
        self.assertEqual(len(r2["findings"]), 1, r2)
        row = r2["findings"][0]
        bugs = [m for m in row["members"] if m["agent"] == "bugs"]
        self.assertEqual(len(bugs), 1)
        self.assertNotIn('"obligation"', json.dumps(r2))

    def test_hash_and_golden_digest_unchanged(self):
        self.assertEqual(score.stable_hash("a.py", "  x=1", "title"), GOLDEN_DIGEST)
        R1, row, _ = _od_check()
        self.assertEqual(row["stable_hash"],
                         score.stable_hash("src/a.py", "c_line", "inj C"))


if __name__ == "__main__":
    unittest.main()

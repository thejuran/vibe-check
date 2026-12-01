"""Scorer tests for cross-confirm grouping, the idiom floor, the lone-lane
ceiling, H-lane site grouping, member corroboration and members across passes.

Split out of test_score.py so no plugin file exceeds the 256 KiB size at which
the plugin directory review may hold a submission. The test classes are moved
unchanged; every helper, constant and fixture they use stays in test_score.py
and is imported from there by name.
"""

import itertools
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS_DIR)

import config  # noqa: E402
import replay  # noqa: E402
import score  # noqa: E402
import state_shape  # noqa: E402
from test_score import (  # noqa: E402  (helpers stay in the host)
    GOLDEN_DIGEST,
    PRE_D05_SCORER_BLOB,
    PRE_HLANE_SCORER_BLOB,
    _JOINED,
    _MemberSpy,
    _Q_RANGES,
    _absorbed,
    _carried,
    _hl,
    _hl_env,
    _lone,
    _pairs,
    _q,
    _rows,
    _stub_expand,
    _unkept,
    make_finding,
)


# --------------------------------------------------------------------------- #
# cross_confirm_group (ROBUST-02): ORDER-INDEPENDENT category-domain confirm.
# Title is dropped as a match signal (D-01); two findings confirm iff same file
# AND |line| <= 2 AND their category DOMAINS overlap. `adversarial` bridges only
# an unambiguous single co-located native domain.
# --------------------------------------------------------------------------- #
class TestCrossConfirmGroup(unittest.TestCase):
    def test_different_file_not_grouped(self):
        # Same category-domain (both security) but different files -> not grouped.
        a = make_finding(id="a", file="src/a.py", line=10, category="injection")
        b = make_finding(id="b", file="src/b.py", line=10, category="auth")
        groups = score.cross_confirm_group([a, b])
        self.assertEqual(len(groups), 2)

    def test_line_distance_over_2_not_grouped(self):
        # Same domain, same file, but |10-13| = 3 > 2 -> not grouped.
        a = make_finding(id="a", file="src/a.py", line=10, category="injection")
        b = make_finding(id="b", file="src/a.py", line=13, category="auth")
        groups = score.cross_confirm_group([a, b])
        self.assertEqual(len(groups), 2)

    def test_single_finding_single_group_one_agent_attribution(self):
        a = make_finding(id="a", file="src/a.py", line=10, category="injection",
                         agent="bugs")
        groups = score.cross_confirm_group([a])
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["attribution"], ["bugs"])

    # --- Test 1: confirm, same domain ------------------------------------- #
    def test_same_domain_co_located_confirms(self):
        # line 10 & 12, injection + auth (both -> "security") => ONE group, attr 2.
        a = make_finding(id="a", file="src/a.py", line=10, category="injection",
                         agent="security")
        b = make_finding(id="b", file="src/a.py", line=12, category="auth",
                         agent="bugs")
        groups = score.cross_confirm_group([a, b])
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(groups[0]["attribution"]), 2)

    # --- Test 2: no-confirm, different domain ----------------------------- #
    def test_different_domain_co_located_is_one_site(self):
        # line 10 & 11, injection (security) + perf (impact) => ONE group.
        # v2.10 Wave 1 H-LANE (D-03): same site groups regardless of category
        a = make_finding(id="a", file="src/a.py", line=10, category="injection",
                         agent="security")
        b = make_finding(id="b", file="src/a.py", line=11, category="perf",
                         agent="impact")
        groups = score.cross_confirm_group([a, b])
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["attribution"], ["security", "impact"])

    # --- Test 3: title game is dead --------------------------------------- #
    def test_identical_title_different_domain_one_site_no_plus_ten(self):
        # IDENTICAL title, injection (security) + duplication (design) at one
        # site -> ONE group, but a shared title (or a shared site) between two
        # Claude lanes can NEVER fire the +10 (D-01): the row scores exactly as
        # the best lone lane.
        # v2.10 Wave 1 H-LANE (D-03): same site groups regardless of category
        a = make_finding(id="a", file="src/a.py", line=10, title="SQL injection",
                         category="injection", agent="security")
        b = make_finding(id="b", file="src/a.py", line=11, title="SQL injection",
                         category="duplication", agent="design")
        groups = score.cross_confirm_group([a, b])
        self.assertEqual(len(groups), 1)
        def env(fs):
            return {"command": "deep-review", "changed_line_ranges": {},
                                  "carryforward": [], "findings": fs}
        both = score.run(env([dict(a), dict(b)]))["findings"]
        alone = score.run(env([dict(a)]))["findings"]
        self.assertEqual(len(both), 1)
        self.assertEqual(both[0]["orchestrator_score"], alone[0]["orchestrator_score"])

    # --- Test 4: security <-> adversarial confirm ------------------------- #
    def test_security_and_adversarial_co_located_confirm(self):
        # auth (security) + adversarial at line 10 & 12 => ONE group, attr 2,
        # for EVERY input ordering (order-independent bridge).
        a = make_finding(id="a", file="src/a.py", line=10, category="auth",
                         agent="security")
        b = make_finding(id="b", file="src/a.py", line=12, category="adversarial",
                         agent="codex-adversarial")
        for perm in itertools.permutations([a, b]):
            groups = score.cross_confirm_group(list(perm))
            with self.subTest(perm=[f["id"] for f in perm]):
                self.assertEqual(len(groups), 1)
                self.assertEqual(len(groups[0]["attribution"]), 2)
                self.assertEqual(
                    sorted(groups[0]["attribution"]),
                    ["codex-adversarial", "security"],
                )

    def test_injection_and_adversarial_confirm_every_ordering(self):
        # injection (security) + adversarial co-located DO confirm (attr 2) for
        # every ordering (acceptance-criteria explicit case).
        a = make_finding(id="a", file="src/a.py", line=10, category="injection",
                         agent="security")
        b = make_finding(id="b", file="src/a.py", line=11, category="adversarial",
                         agent="codex-adversarial")
        for perm in itertools.permutations([a, b]):
            groups = score.cross_confirm_group(list(perm))
            with self.subTest(perm=[f["id"] for f in perm]):
                self.assertEqual(len(groups), 1)
                self.assertEqual(len(groups[0]["attribution"]), 2)

    # --- Test 5: D-02 missing category = NON-overlap ---------------------- #
    def test_missing_category_co_located_groups_by_site(self):
        # A missing/None/non-str category co-located with a native security
        # finding groups by site (category is not consulted). run() does not raise.
        # v2.10 Wave 1 H-LANE (D-03): same site groups regardless of category
        native = make_finding(id="sec", file="src/a.py", line=10,
                              category="injection", agent="security")
        def env(fs):
            return {"command": "deep-review", "changed_line_ranges": {},
                                  "carryforward": [], "findings": fs}
        for bad in (None, 12345, ["x"], {"k": "v"}):
            with self.subTest(bad=bad):
                other = make_finding(id="bad", file="src/a.py", line=11,
                                     category=bad, agent="bugs")
                groups = score.cross_confirm_group([native, other])
                self.assertEqual(len(groups), 1)
                score.run(env([dict(native), other]))
        # missing-key variant
        other = make_finding(id="nokey", file="src/a.py", line=11, agent="bugs")
        del other["category"]
        groups = score.cross_confirm_group([native, other])
        self.assertEqual(len(groups), 1)

    def test_unknown_category_co_located_groups_by_site(self):
        # An unknown category is no longer special: one site, one group.
        # v2.10 Wave 1 H-LANE (D-03): same site groups regardless of category
        native = make_finding(id="sec", file="src/a.py", line=10,
                              category="injection", agent="security")
        other = make_finding(id="unk", file="src/a.py", line=11,
                             category="totally-made-up-category", agent="bugs")
        groups = score.cross_confirm_group([native, other])
        self.assertEqual(len(groups), 1)

    def test_single_co_located_domain_adversarial_bridges_every_ordering(self):
        # A line 10 injection (security), B line 11 adversarial, C line 20
        # duplication (design, FAR away — not co-located with anything). B is
        # co-located with ONLY ONE native domain (A's security) => A<->B confirm
        # in EVERY ordering; C always emits alone.
        a = make_finding(id="A", file="src/a.py", line=10, category="injection",
                         agent="security", agent_confidence=85, severity="critical",
                         source_window=["a", "b", "c", "d", "e"])
        # D-05: corroboration needs the pair on the SAME line (the mechanical
        # "same defect" proxy), so B sits on A's line.
        b = make_finding(id="B", file="src/a.py", line=10, category="adversarial",
                         agent="codex-adversarial", agent_confidence=85,
                         severity="critical",
                         source_window=["a", "b", "c", "d", "e"])
        c = make_finding(id="C", file="src/a.py", line=20, category="duplication",
                         agent="design", agent_confidence=85, severity="critical",
                         source_window=["a", "b", "c", "d", "e"])
        for perm in itertools.permutations([a, b, c]):
            with self.subTest(perm=[f["id"] for f in perm]):
                groups = score.cross_confirm_group(list(perm))
                # Exactly one group has 2+ attribution: the A<->B confirm.
                confirmed = [g for g in groups if len(g["attribution"]) >= 2]
                self.assertEqual(len(confirmed), 1)
                self.assertEqual(
                    sorted(confirmed[0]["attribution"]),
                    ["codex-adversarial", "security"],
                )
                # Through run(): A is cross-confirmed (85 +10 = 95), C emits alone.
                envelope = {
                    "command": "deep-review",
                    "all_mode": False,
                    "pass_number": 1,
                    "changed_line_ranges": {},
                    "carryforward": [],
                    "findings": list(perm),
                    # The Codex pass joined (orchestrator-set block): the
                    # codex+native group is a verified second opinion, so the
                    # B-SEV lone-lane ceiling does not apply to it.
                    "codex": {"status": "joined"},
                }
                result = score.run(envelope)
                ids = {g["id"]: g for g in result["findings"]}
                # v2.10 Wave 1 H-LANE (D-03): the site is one row with the +10
                # (codex + Claude, D-01). A and B tie on band, score and
                # stable_hash (same title and line text), so the agent name is
                # the final tie-break: "codex-adversarial" < "security" => B
                # leads in every ordering, and A rides on the row as a member.
                self.assertIn("B", ids)
                self.assertNotIn("A", ids)
                self.assertEqual(ids["B"]["orchestrator_score"], 95)
                self.assertEqual(len(ids["B"]["attribution"]), 2)
                self.assertEqual([m["agent"] for m in ids["B"]["members"]],
                                 ["codex-adversarial", "security"])
                # C is unrelated, emits alone with no +10.
                self.assertIn("C", ids)
                self.assertEqual(ids["C"]["orchestrator_score"], 85)
                self.assertLess(len(ids["C"]["attribution"]), 2)

    # --- Test 7: defensive — category=None through run() ------------------ #
    def test_none_category_flows_through_run_without_raising(self):
        f = make_finding(id="none-cat", category=None, agent_confidence=85,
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
        ids = {g["id"]: g for g in result["findings"]}
        self.assertIn("none-cat", ids)


# --------------------------------------------------------------------------- #
# run() idiom_floor band cap — end-to-end (NOISE-01, D-01/D-02, A1, Findings
# #2 / NEW-2). Structural twin of TestRunMinConfidence.
# --------------------------------------------------------------------------- #
class TestIdiomFloor(unittest.TestCase):
    """Proves the `idiom_floor` envelope key caps `idiom`-category findings at a
    tunable max band via the SINGLE post-band adjustment: it only LOWERS, is
    scoped to category=='idiom', is ACTIVE BY DEFAULT at "medium" (absent key, A1),
    DISABLES only on the literal "off"/"none" sentinel (distinct from an absent
    key), treats an unknown value as the medium cap (fail-safe), writes literal
    "low" (keeping category=='idiom', Finding NEW-2), and leaves the byte-stable
    default path (GOLDEN_DIGEST / non-idiom bands / stable_hash) unchanged."""

    def _envelope(self, **over):
        # A single idiom finding at agent_confidence=100 that scores 100 -> would
        # band "critical" (well above medium), so the cap is observable when active.
        base = {
            "command": "deep-review",  # finalize cutoff 70 so a capped-to-medium
                                       # (score-70..79) idiom survives the sub-thr
                                       # filter and is inspectable in findings[].
            "all_mode": False,
            "pass_number": 1,
            "changed_line_ranges": {},
            "carryforward": [],
            "findings": [
                make_finding(id="if-base", agent_confidence=100,
                             severity="critical", category="idiom",
                             file="src/a.py", line=10),
            ],
        }
        base.update(over)
        return base

    def _only(self, result):
        self.assertEqual(len(result["findings"]), 1,
                         "expected exactly one survivor, got %r" % (result["findings"],))
        return result["findings"][0]

    # --- the cap only lowers ------------------------------------------------- #
    def test_cap_down_critical_to_medium(self):
        # idiom would be "critical"; floor "medium" lowers it to "medium".
        g = self._only(score.run(self._envelope(idiom_floor="medium")))
        self.assertEqual(g["band"], "medium")
        self.assertEqual(g["category"], "idiom")

    def test_cap_up_is_noop(self):
        # An idiom already at "warning" with floor "critical" is NEVER raised.
        # A conf-85 critical idiom scores 85 -> band "warning"; floor "critical"
        # is HIGHER, so the band is unchanged.
        g = self._only(score.run(self._envelope(
            idiom_floor="critical",
            findings=[make_finding(id="if-warn", agent_confidence=85,
                                   severity="critical", category="idiom",
                                   file="src/b.py", line=20)])))
        self.assertEqual(g["band"], "warning")

    def test_cap_at_floor_is_noop(self):
        # An idiom already AT the floor band is unchanged (strict `>` compare).
        g = self._only(score.run(self._envelope(
            idiom_floor="warning",
            findings=[make_finding(id="if-eq", agent_confidence=85,
                                   severity="critical", category="idiom",
                                   file="src/c.py", line=30)])))
        self.assertEqual(g["band"], "warning")

    # --- disable (the literal off/none sentinel) ----------------------------- #
    def test_off_disables_cap(self):
        # The literal "off" sentinel -> cap INERT; the idiom keeps its full band.
        g = self._only(score.run(self._envelope(idiom_floor="off")))
        # v2.10 Wave 1 B-SEV (D-02): lone lane, no second opinion -> capped at critical
        # floor - 1 (94); warning (not the default medium cap) proves "off" disabled it.
        self.assertEqual(g["band"], "warning")

    def test_none_sentinel_disables_cap(self):
        # The literal "none" string is ALSO a disable sentinel (config.py would
        # have normalized it to "off", but score.py accepts either spelling).
        g = self._only(score.run(self._envelope(idiom_floor="none")))
        # v2.10 Wave 1 B-SEV (D-02): lone lane, no second opinion -> capped at critical
        # floor - 1 (94); warning (not the default medium cap) proves "none" disabled it.
        self.assertEqual(g["band"], "warning")

    # --- scope: idiom category ONLY ------------------------------------------ #
    def test_non_idiom_not_capped(self):
        # A NON-idiom finding at the SAME (critical) band with floor "medium" is
        # untouched — the cap is scoped to category=='idiom' only (D-02).
        g = self._only(score.run(self._envelope(
            idiom_floor="medium",
            findings=[make_finding(id="if-dep", agent_confidence=100,
                                   severity="critical", category="dep-array",
                                   file="src/d.py", line=40)])))
        # v2.10 Wave 1 B-SEV (D-02): lone lane, no second opinion -> capped at critical
        # floor - 1 (94); warning, not medium, so the idiom cap left it alone.
        self.assertEqual(g["band"], "warning")
        self.assertEqual(g["category"], "dep-array")

    # --- default-active (A1): absent key still caps -------------------------- #
    def test_default_active_absent_key_caps_at_medium(self):
        # NO idiom_floor key -> score.py internally defaults the cap to "medium",
        # so a would-be-critical idiom is capped at "medium" (A1).
        g = self._only(score.run(self._envelope()))
        self.assertEqual(g["band"], "medium")
        self.assertEqual(g["category"], "idiom")

    def test_explicit_none_matches_absent(self):
        # envelope idiom_floor=None (explicit) is byte-identical to omitting it:
        # both default to the medium cap (A1).
        g = self._only(score.run(self._envelope(idiom_floor=None)))
        self.assertEqual(g["band"], "medium")

    # --- crash-safe: an unknown value is NOT the off sentinel ---------------- #
    def test_unknown_string_is_not_off_falls_back_to_medium_cap(self):
        # A bogus string is NOT the off sentinel -> treated as the medium cap
        # (fail-safe), so an idiom critical is still lowered to "medium".
        g = self._only(score.run(self._envelope(idiom_floor="bogus")))
        self.assertEqual(g["band"], "medium")

    def test_non_str_value_falls_back_to_medium_cap(self):
        # A non-str envelope value (int/dict/bool) -> the medium cap (never raises,
        # never disables). The scorer re-validates independent of config.py.
        for bad in (70, {"x": 1}, True, 3.5, ["off"]):
            g = self._only(score.run(self._envelope(idiom_floor=bad)))
            self.assertEqual(g["band"], "medium",
                             "malformed idiom_floor=%r must fall back to medium cap"
                             % (bad,))

    # --- Finding NEW-2: "low" writes literal "low", stays category=='idiom' --- #
    def test_low_floor_writes_literal_low_and_keeps_category(self):
        # idiom_floor "low" caps a would-be-critical idiom at the LITERAL "low"
        # band (NOT None), and the finding STAYS category=='idiom' (it is NOT
        # re-categorized to suppression — the render layer disambiguates by
        # category, Plan 03). Use /deep-review so a low-band finding still surfaces.
        g = self._only(score.run(self._envelope(idiom_floor="low")))
        self.assertEqual(g["band"], "low")
        self.assertEqual(g["category"], "idiom")

    # --- bugs-001: the cutoff judges the SITE's best score, not the lead's --- #
    def test_capped_idiom_cannot_sink_above_threshold_site(self):
        # The per-member idiom cap lowers the idiom member's BAND, so a
        # lower-scoring co-located bugs member leads the row (band-first sort).
        # The /review cutoff (80) must still judge the site's best uncapped
        # score (the idiom's 85), not the lead's 76 — otherwise the whole row
        # drops as sub-threshold and the above-threshold idiom vanishes.
        def env(floor):
            return self._envelope(
                command="review",
                idiom_floor=floor,
                changed_line_ranges={"a.py": [[1, 50]]},
                findings=[
                    make_finding(id="b1", file="a.py", line=10,
                                 agent_confidence=58, category="null-access",
                                 agent="bugs", in_diff=True,
                                 title="null deref"),
                    make_finding(id="p1", file="a.py", line=11,
                                 agent_confidence=65, category="idiom",
                                 agent="language-python", in_diff=True,
                                 title="idiom thing"),
                ])
        # Control: with the cap off the idiom leads and the row survives.
        self.assertEqual(len(score.run(env("off"))["findings"]), 1)
        result = score.run(env("low"))
        self.assertNotEqual(result["findings"], [],
                            "above-threshold site dropped because a lower-scored "
                            "member led the row: %r" % (result["filtered"],))
        self.assertFalse(any(f.get("reason") == "sub-threshold"
                             for f in result["filtered"]))
        # impact-001: the cutoff and the displayed row agree — the member that
        # cleared the /review cutoff LEADS the row (its own score and band),
        # not the sub-threshold band-first bugs member.
        row = self._only(result)
        self.assertEqual(row["agent"], "language-python")
        self.assertEqual(row["band"], "low")
        self.assertEqual(row["orchestrator_score"], 85)
        self.assertGreaterEqual(row["orchestrator_score"], 80)

    # --- byte-stable default path (non-idiom finding unchanged) -------------- #
    def test_byte_stable_default_non_idiom_unchanged(self):
        # A NON-idiom finding run with NO idiom_floor key has an unchanged band /
        # orchestrator_score / stable_hash vs a run where the key is absent — the
        # cap never touches a non-idiom finding, and the default path is stable.
        env = self._envelope(
            findings=[make_finding(id="if-stable", agent_confidence=100,
                                   severity="critical", category="bug",
                                   file="src/e.py", line=50)])
        g = self._only(score.run(env))
        # v2.10 Wave 1 B-SEV (D-02): lone lane, no second opinion -> capped at critical floor - 1 (94)
        self.assertEqual(g["band"], "warning")
        self.assertEqual(g["orchestrator_score"], 94)
        # A second identical run yields the SAME stable_hash (determinism intact).
        g2 = self._only(score.run(dict(env)))
        self.assertEqual(g["stable_hash"], g2["stable_hash"])

    def test_golden_digest_still_frozen(self):
        # The scoring math is byte-stable: the frozen digest is unmoved.
        self.assertEqual(score.stable_hash("a.py", "  x=1", "title"), GOLDEN_DIGEST)

    def test_band_boundaries_unchanged(self):
        # band_for is untouched by the cap (the cap is a POST-band adjustment).
        self.assertEqual(score.band_for(95), "critical")
        self.assertEqual(score.band_for(80), "warning")
        self.assertEqual(score.band_for(70), "medium")
        self.assertIsNone(score.band_for(69))

    # --- the helpers directly ------------------------------------------------ #
    def test_usable_idiom_floor_three_states(self):
        # absent/None -> "medium" (cap active, A1)
        self.assertEqual(score._usable_idiom_floor(None), "medium")
        # off/none -> None (disabled)
        self.assertIsNone(score._usable_idiom_floor("off"))
        self.assertIsNone(score._usable_idiom_floor("none"))
        self.assertIsNone(score._usable_idiom_floor("OFF"))
        # valid band (incl. low) -> that band
        for band in ("critical", "warning", "medium", "low"):
            self.assertEqual(score._usable_idiom_floor(band), band)
        self.assertEqual(score._usable_idiom_floor("LOW"), "low")
        # anything else -> "medium" (fail-safe, NOT None/disabled)
        for bad in ("bogus", "", 70, True, 3.5, {}, []):
            self.assertEqual(score._usable_idiom_floor(bad), "medium",
                             "malformed %r must fall back to medium" % (bad,))

    def test_cap_idiom_band_lowers_only_and_scoped(self):
        # Non-idiom is never capped regardless of floor.
        self.assertEqual(score._cap_idiom_band("bug", "critical", "medium"),
                         "critical")
        # idiom above floor -> lowered.
        self.assertEqual(score._cap_idiom_band("idiom", "critical", "medium"),
                         "medium")
        # idiom at/below floor -> unchanged.
        self.assertEqual(score._cap_idiom_band("idiom", "medium", "critical"),
                         "medium")
        self.assertEqual(score._cap_idiom_band("idiom", "low", "medium"), "low")
        # disabled sentinel -> unchanged.
        self.assertEqual(score._cap_idiom_band("idiom", "critical", "off"),
                         "critical")
        # a would-be-None idiom band is never raised to the cap.
        self.assertIsNone(score._cap_idiom_band("idiom", None, "medium"))


# --------------------------------------------------------------------------- #
# config.py -> envelope -> score.py provenance (Finding #2): explicit off reaches
# score.py as DISABLED and is DISTINCT from the zero-config default cap.
# --------------------------------------------------------------------------- #
class TestIdiomFloorEnvelopeIntegration(unittest.TestCase):
    """The end-to-end proof that `absent != off`: a real `[noise] idiom_floor =
    "off"` .vibe-check.toml resolves through config.load_config to the literal
    "off" sentinel, is injected on the score.py envelope, and DISABLES the cap;
    while the zero-config path (no toml -> the orchestrator OMITS the key) still
    caps the SAME idiom finding at "medium"."""

    def _idiom_env(self, **over):
        base = {
            "command": "deep-review",
            "all_mode": False,
            "pass_number": 1,
            "changed_line_ranges": {},
            "carryforward": [],
            "findings": [
                make_finding(id="int-idiom", agent_confidence=100,
                             severity="critical", category="idiom",
                             file="src/z.py", line=99),
            ],
        }
        base.update(over)
        return base

    def test_explicit_off_travels_from_config_and_disables(self):
        # 1) A real .vibe-check.toml with `[noise] idiom_floor = "off"`.
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, ".vibe-check.toml")
            with open(path, "w") as fh:
                fh.write('[noise]\nidiom_floor = "off"\n')
            values, warnings = config.load_config(path)
        # 2) config.py resolves it to the LITERAL "off" sentinel (NOT None).
        self.assertEqual(values["idiom_floor"], "off")
        self.assertEqual(warnings, [])
        # 3) The orchestrator INJECTS that sentinel on the envelope; the cap is
        #    DISABLED -> the idiom keeps its full band.
        result = score.run(self._idiom_env(idiom_floor=values["idiom_floor"]))
        g = result["findings"][0]
        # v2.10 Wave 1 B-SEV (D-02): lone lane, no second opinion -> capped at critical
        # floor - 1 (94); its full band is therefore warning (above the medium cap).
        self.assertEqual(g["band"], "warning")
        self.assertEqual(g["category"], "idiom")

    def test_zero_config_default_caps_the_same_finding(self):
        # No toml -> the orchestrator OMITS the key -> the SAME idiom finding IS
        # capped at "medium" (A1). This is what makes absent != off provable.
        result = score.run(self._idiom_env())  # no idiom_floor key
        g = result["findings"][0]
        self.assertEqual(g["band"], "medium")
        self.assertEqual(g["category"], "idiom")

    def test_absent_and_off_are_distinct_end_to_end(self):
        # Both paths in ONE assertion: absent -> "medium", explicit off -> full band.
        absent = score.run(self._idiom_env())["findings"][0]
        off = score.run(self._idiom_env(idiom_floor="off"))["findings"][0]
        self.assertEqual(absent["band"], "medium")
        # v2.10 Wave 1 B-SEV (D-02): lone lane, no second opinion -> capped at critical floor - 1 (94)
        self.assertEqual(off["band"], "warning")
        self.assertNotEqual(absent["band"], off["band"])


# --------------------------------------------------------------------------- #
# Lone-lane band ceiling (B-SEV, v2.10 Wave 1, D-01/D-02; templates/scoring.md
# § "Wave 1 (v2.10)"). A group with no second opinion — Codex-corroborated with
# the envelope's orchestrator-set `codex` block saying joined, or persisted —
# has its SCORE capped at the critical floor - 1 before band_for runs.
# --------------------------------------------------------------------------- #
class TestLoneLaneCeiling(unittest.TestCase):
    RANGES = {"src/a.py": [[8, 14]]}

    def _native(self, **over):
        defaults = dict(id="nat", file="src/a.py", line=10, category="null-access",
                        agent="bugs", agent_confidence=100, severity="critical",
                        source_window=["a", "b", "c", "d", "e"])
        defaults.update(over)
        return make_finding(**defaults)

    def _codex(self, **over):
        defaults = dict(id="cdx", file="src/a.py", line=11, category="adversarial",
                        agent="codex-adversarial", agent_confidence=100,
                        severity="critical", source_window=["a", "b", "c", "d", "e"])
        defaults.update(over)
        return make_finding(**defaults)

    def _run(self, findings, carryforward=None, **over):
        envelope = {
            "command": "review",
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

    def test_shipped_constants(self):
        self.assertEqual(score.LONE_LANE_BAND_CEILING, "warning")
        self.assertEqual(score.CODEX_AGENT, "codex-adversarial")

    def test_lone_lane_capped_at_default_floor_minus_one(self):
        g = self._by_id(self._run([self._native()]))["nat"]
        self.assertEqual(g["orchestrator_score"], 94)
        self.assertEqual(g["band"], "warning")

    def test_cap_respects_tuned_critical_floor(self):
        g = self._by_id(self._run(
            [self._native()],
            thresholds={"critical": 90, "warning": 80, "medium": 70}))["nat"]
        self.assertEqual(g["orchestrator_score"], 89)
        self.assertEqual(g["band"], "warning")

    def test_verified_codex_corroboration_reaches_critical(self):
        # D-05: a qualifying pair on the SAME line.
        res = self._run([self._native(), self._codex(line=10)], codex={"status": "joined"})
        g = self._by_id(res)["nat"]
        self.assertEqual(sorted(g["attribution"]), ["bugs", "codex-adversarial"])
        self.assertEqual(g["orchestrator_score"], 100)
        self.assertEqual(g["band"], "critical")

    def test_self_labelled_codex_without_verified_block_earns_nothing(self):
        # T1: the SAME self-labelled codex member — block absent, or the pass
        # skipped / off — is an unverified self-report and never lifts the cap.
        for label, over in (("absent", {}),
                            ("skipped", {"codex": {"status": "skipped"}}),
                            ("off", {"codex": {"status": "off"}})):
            with self.subTest(block=label):
                g = self._by_id(self._run([self._native(), self._codex()], **over))["nat"]
                self.assertEqual(g["orchestrator_score"], 94)
                self.assertEqual(g["band"], "warning")

    def test_claude_claude_agreement_is_not_a_second_opinion(self):
        twin = self._native(id="twin", agent="security", line=11)
        res = self._run([self._native(), twin], codex={"status": "joined"})
        survivor = res["findings"][0]
        self.assertEqual(len(survivor["attribution"]), 2)
        self.assertEqual(survivor["band"], "warning")
        self.assertEqual(survivor["orchestrator_score"], 94)

    def test_lone_codex_finding_is_capped_too(self):
        # A1: Codex with no Claude lane beside it has no second opinion either.
        g = self._by_id(self._run([self._codex()], codex={"status": "joined"}))["cdx"]
        self.assertEqual(g["orchestrator_score"], 94)
        self.assertEqual(g["band"], "warning")

    def test_persisted_lifts_the_cap(self):
        # conf 70 + in_diff 20 + persisted 15 = 105 -> clamp 100 -> critical.
        cf = make_finding(id="cf-p", file="src/a.py", line=10, title="t",
                          category="null-access", agent="bugs",
                          agent_confidence=70, severity="critical",
                          current_code="return q", canonical_line_content="return q",
                          source_window=["a", "b", "c", "d", "e"])
        res = self._run([], carryforward=[cf], pass_number=2)
        g = self._by_id(res)["cf-p"]
        self.assertEqual(g["status"], "persisted")
        self.assertEqual(g["orchestrator_score"], 100)
        self.assertEqual(g["band"], "critical")

    def test_agent_written_persisted_status_does_not_lift_the_cap(self):
        # Persistence is the carry-forward identity set, never the finding's own
        # `status` (Fable A5): a new finding claiming "persisted" stays capped.
        g = self._by_id(self._run([self._native(status="persisted")]))["nat"]
        self.assertEqual(g["band"], "warning")
        self.assertEqual(g["orchestrator_score"], 94)

    def test_ceiling_none_override_restores_critical(self):
        # The replay-only override path is live: None disables the ceiling.
        saved = score.LONE_LANE_BAND_CEILING
        try:
            score.LONE_LANE_BAND_CEILING = None
            g = self._by_id(self._run([self._native()]))["nat"]
            self.assertEqual(g["orchestrator_score"], 100)
            self.assertEqual(g["band"], "critical")
        finally:
            score.LONE_LANE_BAND_CEILING = saved
        g = self._by_id(self._run([self._native()]))["nat"]
        self.assertEqual(g["band"], "warning")

    def test_cap_never_drops_a_finding_under_a_low_tuned_floor(self):
        # critical 72 (config.py accepts it) -> cap 71, below the /review cutoff 80.
        # The cutoff judges the UNCAPPED score, so the finding stays reported.
        res = self._run([self._native()],
                        thresholds={"critical": 72, "warning": 71, "medium": 70})
        g = self._by_id(res)["nat"]
        self.assertEqual(g["orchestrator_score"], 71)
        self.assertEqual(g["band"], "warning")
        self.assertNotIn("sub-threshold", [x.get("reason") for x in res["filtered"]])

    def test_malformed_codex_block_never_raises_nor_lifts_the_cap(self):
        for label, bad in (("str", "joined"), ("list", []), ("int-status", {"status": 1}),
                           ("None", None), ("list-status", {"status": ["joined"]}),
                           ("upper", {"status": "JOINED"})):
            with self.subTest(codex=label):
                res = self._run([self._native(), self._codex()], codex=bad)
                ids = self._by_id(res)
                self.assertIn("nat", ids)   # the sibling survives
                self.assertEqual(ids["nat"]["band"], "warning")
                self.assertEqual(ids["nat"]["orchestrator_score"], 94)

    def test_non_str_agents_are_neither_codex_nor_claude(self):
        def yes(m):
            return True  # isolate the agent rule from qualification
        for bad_agent in (None, 7, ["codex-adversarial"], {"a": 1}):
            with self.subTest(agent=repr(bad_agent)):
                members = [{"agent": bad_agent, "line": 10},
                           {"agent": "codex-adversarial", "line": 10}]
                self.assertEqual(score._corroborated_members(members, True, yes), set())
        pair = [{"agent": "bugs", "line": 10}, {"agent": "codex-adversarial", "line": 10}]
        self.assertEqual(score._corroborated_members(pair, True, yes),
                         {id(pair[0]), id(pair[1])})
        self.assertEqual(score._corroborated_members(pair, False, yes), set())
        self.assertFalse(score._codex_joined("not-a-dict"))
        self.assertTrue(score._codex_joined({"codex": {"status": "joined"}}))


class TestSiteGroupingHLane(unittest.TestCase):
    """SCORER-04: one row per site across lanes; +10 only for Codex + Claude."""

    VAL = "triggarr/web/validation.py"

    def _exemplar(self):
        win = ["a", "b", "c", "d", "e"]
        return [
            _hl("a", "bugs", "logic-error", 77, 93, "logic", window=win, file=self.VAL),
            _hl("b", "security", "ssrf", 78, 82, "ssrf", window=win, file=self.VAL),
            _hl("c", "impact", "blast-radius", 80, 92, "blast", window=win, file=self.VAL),
        ]

    def test_cross_domain_co_located_collapse(self):
        r = score.run(_hl_env(self._exemplar(), {self.VAL: [[77, 85]]}))
        self.assertEqual(len(r["findings"]), 1)
        row = r["findings"][0]
        self.assertEqual(sorted(row["attribution"]), ["bugs", "impact", "security"])
        self.assertEqual(len(row["members"]), 3)
        self.assertEqual(row["members"][0]["agent"], row["agent"])
        self.assertEqual(row["band"], "warning")   # three Claude lanes: no second opinion
        self.assertEqual(len(_absorbed(r)), 2)

    def test_order_independent_all_permutations(self):
        chain = [_hl("f%d" % ln, agent, cat, ln, conf, "t%d" % ln)
                 for ln, agent, cat, conf in ((10, "bugs", "logic-error", 80),
                                              (12, "security", "ssrf", 80),
                                              (14, "impact", "perf", 75),
                                              (16, "design", "duplication", 70))]
        outs = set()
        for perm in itertools.permutations(chain):
            r = score.run(_hl_env([dict(f) for f in perm], {"src/a.py": [[8, 18]]}))
            self.assertEqual(len(r["findings"]), 1)
            row = r["findings"][0]
            outs.add((row["stable_hash"],
                      tuple((m["agent"], m["title"], m["line"]) for m in row["members"])))
        self.assertEqual(len(outs), 1, outs)

    def test_greedy_grouping_would_fail(self):
        # Mutation proof that the permutation test is not vacuous: a greedy
        # "anchor to the FIRST earlier finding within ±2" grouping depends on
        # input order for the chain a@10, b@12, c@14; union-find does not.
        a = _hl("a", "bugs", "x", 10, 80, "a")
        b = _hl("b", "security", "y", 12, 80, "b")
        c = _hl("c", "impact", "z", 14, 80, "c")

        def _greedy(findings):
            group_of = []
            groups = []
            for i, f in enumerate(findings):
                anchor = next((j for j in range(i) if score._line_close(findings[j], f)), None)
                if anchor is None:
                    group_of.append(len(groups))
                    groups.append([f["id"]])
                else:
                    group_of.append(group_of[anchor])
                    groups[group_of[anchor]].append(f["id"])
            return sorted(sorted(g) for g in groups)

        def _uf(findings):
            return sorted(sorted(m["id"] for m in g["members"])
                          for g in score.cross_confirm_group(findings))

        self.assertNotEqual(_greedy([a, c, b]), _greedy([a, b, c]))
        self.assertEqual(_uf([a, c, b]), _uf([a, b, c]))
        self.assertEqual(_uf([a, c, b]), [["a", "b", "c"]])

    def test_claude_claude_no_plus_ten(self):
        sec = _hl("s", "security", "injection", 10, 65, "inj")
        des = _hl("d", "design", "duplication", 11, 60, "dup")
        ranges = {"src/a.py": [[8, 14]]}
        pair = score.run(_hl_env([sec, des], ranges))["findings"]
        lone = score.run(_hl_env([dict(sec)], ranges))["findings"]
        self.assertEqual(len(pair), 1)
        self.assertEqual(pair[0]["orchestrator_score"], lone[0]["orchestrator_score"])
        self.assertEqual(pair[0]["orchestrator_score"], 85)
        self.assertEqual(pair[0]["band"], "warning")

    def _codex_pair(self, **over):
        sec = _hl("s", "security", "injection", 10, 65, "inj")
        # D-05: both qualify alone (65 + 20, 60 + 20 >= 70) on the SAME line.
        cdx = _hl("c", "codex-adversarial", "adversarial", 10, 60, "adv")
        return score.run(_hl_env([sec, cdx], {"src/a.py": [[8, 14]]}, **over))["findings"]

    def test_codex_plus_claude_plus_ten_with_block(self):
        rows = self._codex_pair(codex={"status": "joined"})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["orchestrator_score"], 95)   # 65 + 20 + 10
        self.assertEqual(rows[0]["band"], "critical")

    def test_codex_plus_claude_plus_ten_without_block_nothing(self):
        for over in ({}, {"codex": {"status": "skipped"}}, {"codex": "joined"}):
            with self.subTest(over=over):
                rows = self._codex_pair(**over)
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["orchestrator_score"], 85)
                self.assertEqual(rows[0]["band"], "warning")

    def test_members_shape(self):
        lead = _hl("s", "security", "injection", 10, 80, "inj", code="}\n    return x")
        other = _hl("b", "bugs", "logic-error", 11, 60, "logic", code="y = 2")
        solo = _hl("z", "impact", "perf", 40, 80, "slow")
        r = score.run(_hl_env([lead, other, solo], {"src/a.py": [[8, 42]]}))
        rows = {g["id"]: g for g in r["findings"]}
        required = {"file", "line", "title", "category", "severity", "agent",
                    "agent_confidence", "problem", "source_window"}
        forbidden = {"band", "stable_hash", "orchestrator_score", "status", "attribution",
                     "members", "in_diff", "silenced_marker_nearby",
                     "canonical_line_content", "canonical_window", "id"}
        for row in rows.values():
            self.assertIsInstance(row["members"], list)
            self.assertGreaterEqual(len(row["members"]), 1)
            for m in row["members"]:
                self.assertIsInstance(m, dict)
                self.assertLessEqual(set(m), set(score.MEMBER_KEYS))
                self.assertLessEqual(required, set(m))
                self.assertFalse(forbidden & set(m))
        self.assertEqual(len(rows["s"]["members"]), 2)
        self.assertEqual(rows["s"]["members"][0]["current_code"], "}\n    return x")
        self.assertEqual(rows["s"]["members"][1]["current_code"], "y = 2")
        self.assertEqual(len(rows["z"]["members"]), 1)
        self.assertEqual(
            score.MEMBER_KEYS,
            tuple(k for k in score.FINDING_REQUIRED_KEYS + score.FINDING_OPTIONAL_KEYS
                  if k not in score._MEMBER_EXCLUDED_KEYS))
        self.assertEqual(score.MEMBER_KEYS,
                         ("file", "line", "title", "category", "severity", "agent",
                          "agent_confidence", "problem", "source_window", "cwe",
                          "why_it_matters", "fix_hint", "current_code", "intent_doc_match"))

    def test_members_never_feed_stable_hash(self):
        lead = _hl("s", "security", "injection", 10, 80, "inj")
        ranges = {"src/a.py": [[8, 14]]}
        r1 = score.run(_hl_env([lead, _hl("b", "bugs", "x", 11, 50, "first")], ranges))
        r2 = score.run(_hl_env([dict(lead), _hl("b", "bugs", "x", 11, 50, "second")], ranges))
        self.assertNotEqual(_pairs(r1["findings"][0]), _pairs(r2["findings"][0]))
        self.assertEqual(r1["findings"][0]["stable_hash"], r2["findings"][0]["stable_hash"])

    def test_members_survive_output_shaping(self):
        shaped = score._shape_finding({"id": "x", "title": "t", "members": [{"agent": "a"}],
                                       "bogus": 1})
        self.assertEqual(shaped["members"], [{"agent": "a"}])
        self.assertNotIn("bogus", shaped)

    def test_non_str_member_fields_coerce_and_sibling_survives(self):
        lead = _hl("s", "security", "injection", 10, 90, "inj")
        for label, over in (("agent-int", {"agent": 7}), ("agent-none", {"agent": None}),
                            ("title-list", {"title": ["x"]}), ("title-int", {"title": 5})):
            with self.subTest(case=label):
                bad = dict(_hl("b", "bugs", "x", 11, 50, "t"), **over)
                r = score.run(_hl_env([dict(lead), bad], {"src/a.py": [[8, 14]]}))
                self.assertEqual(len(r["findings"]), 1)
                row = r["findings"][0]
                self.assertEqual(row["id"], "s")
                key = "agent" if label.startswith("agent") else "title"
                self.assertEqual(row["members"][1][key], "")

    def _idiom_case(self, idiom_floor):
        with mock.patch.object(score, "AGENT_CONFIDENCE_OFFSET", {}):
            idiom = _hl("i", "language-python", "idiom", 10, 100, "idiom")
            sec = _hl("s", "security", "injection", 11, 70, "injection")
            over = {} if idiom_floor is None else {"idiom_floor": idiom_floor}
            ranges = {"src/a.py": [[8, 14]]}
            ai = score.run(_hl_env([dict(idiom)], ranges, **over))["findings"][0]
            a_s = score.run(_hl_env([dict(sec)], ranges, **over))["findings"][0]
            # Fixture sanity: idiom alone OUTSCORES security alone yet bands lower.
            self.assertGreater(ai["orchestrator_score"], a_s["orchestrator_score"])
            cap = "medium" if idiom_floor is None else idiom_floor
            self.assertEqual(ai["band"], cap)
            self.assertEqual(a_s["band"], "warning")
            r = score.run(_hl_env([dict(idiom), dict(sec)], ranges, **over))
        rows = r["findings"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["agent"], "security")
        self.assertEqual(rows[0]["band"], "warning")
        self.assertEqual(score.band_for(rows[0]["orchestrator_score"]), rows[0]["band"])
        self.assertEqual(_pairs(rows[0])[0], ("security", "injection"))
        self.assertEqual([x["title"] for x in _absorbed(r)], ["idiom"])
        # Mutation proof: a representative picked by raw score with the cap keyed
        # on ITS category would have banded the row at the idiom cap.
        self.assertEqual(score._cap_idiom_band(
            "idiom", score.band_for(ai["orchestrator_score"]), idiom_floor), cap)
        self.assertNotEqual(cap, "warning")

    def test_idiom_cap_never_leaks_default_cap(self):
        self._idiom_case(None)

    def test_idiom_cap_never_leaks_low_cap(self):
        self._idiom_case("low")

    def test_effective_band_tie_falls_back_to_score_then_hash(self):
        ranges = {"src/a.py": [[8, 14]]}
        hi = _hl("h", "security", "injection", 10, 68, "high one")
        lo = _hl("l", "design", "duplication", 11, 65, "low one")
        for order in ([hi, lo], [lo, hi]):
            row = score.run(_hl_env([dict(f) for f in order], ranges))["findings"][0]
            self.assertEqual(row["id"], "h")          # 88 > 85, both warning
        t1 = _hl("t1", "security", "injection", 10, 65, "alpha")
        t2 = _hl("t2", "design", "duplication", 11, 65, "beta")
        h1 = score.stable_hash("src/a.py", "  x = 1", "alpha")
        h2 = score.stable_hash("src/a.py", "  x = 1", "beta")
        want = "t1" if h1 < h2 else "t2"
        for order in ([t1, t2], [t2, t1]):
            row = score.run(_hl_env([dict(f) for f in order], ranges))["findings"][0]
            self.assertEqual(row["id"], want)

    def test_capped_tie_keeps_highest_uncapped_leading(self):
        # With a tuned critical floor of 75 the lone-lane cap is 74 and equalizes
        # both members; the uncapped score breaks the tie so the /review cutoff
        # (80, judged on the uncapped score) still sees the group's best (85).
        # Titles are chosen so the stable_hash order would favour the 78 member —
        # without the uncapped key the row would lead with 78 and drop.
        ranges = {"src/a.py": [[8, 14]]}
        th = {"critical": 75, "warning": 72, "medium": 70}
        title = next(t for t in ("t%d" % i for i in range(200))
                     if score.stable_hash("src/a.py", "  x = 1", t)
                     < score.stable_hash("src/a.py", "  x = 1", "high"))
        hi = _hl("hi", "security", "injection", 10, 65, "high")
        lo = _hl("lo", "design", "duplication", 11, 58, title)
        for order in ([hi, lo], [lo, hi]):
            r = score.run(_hl_env([dict(f) for f in order], ranges, command="review",
                                  thresholds=th))
            self.assertEqual([g["id"] for g in r["findings"]], ["hi"])
            self.assertEqual(r["findings"][0]["orchestrator_score"], 74)

    def test_lone_lane_cap_unchanged_by_per_member_move(self):
        ranges = {"src/a.py": [[8, 14]]}
        def nat(**o):
            return dict(_hl("nat", "security", "null-access", 10, 100, "n"), **o)
        # D-05: the corroborating pair shares line 10 (same-line proxy).
        cdx = _hl("cdx", "codex-adversarial", "adversarial", 10, 100, "c")
        lone = score.run(_hl_env([nat()], ranges, command="review"))["findings"][0]
        self.assertEqual((lone["orchestrator_score"], lone["band"]), (94, "warning"))
        tuned = score.run(_hl_env([nat()], ranges, command="review",
                                  thresholds={"critical": 90, "warning": 80,
                                              "medium": 70}))["findings"][0]
        self.assertEqual((tuned["orchestrator_score"], tuned["band"]), (89, "warning"))
        both = score.run(_hl_env([nat(), dict(cdx)], ranges, command="review",
                                 codex={"status": "joined"}))["findings"][0]
        self.assertEqual((both["orchestrator_score"], both["band"]), (100, "critical"))
        cf = nat(id="cf", current_code="q = 1", canonical_line_content="q = 1")
        pers = score.run(_hl_env([], ranges, carryforward=[cf], command="review"))["findings"][0]
        self.assertEqual((pers["status"], pers["band"]), ("persisted", "critical"))


class TestSecondOpinionQualification(unittest.TestCase):
    """D-05: the +10 and the lone-lane cap release need a Codex member AND a
    Claude-lane member that each clear the cutoff ALONE and share one line."""

    def _run(self, findings, **over):
        over.setdefault("codex", _JOINED)
        return score.run(_hl_env(findings, _Q_RANGES, **over))

    def _weak_pair(self):
        # The archived should-quiet shape: codex 99/medium + architecture 40/low.
        return [_q("cdx", score.CODEX_AGENT, 20, 99, "medium"),
                _q("arch", "architecture", 20, 40, "low")]

    def test_weak_note_never_corroborates(self):
        self.assertLess(_lone(40, "low", "architecture"), score.THRESHOLDS["deep-review"])
        r = self._run(self._weak_pair())
        rows = _rows(r)
        self.assertEqual(list(rows), ["cdx"])
        row = rows["cdx"]
        self.assertEqual((row["orchestrator_score"], row["band"]), (94, "warning"))
        self.assertEqual(sorted(m["agent"] for m in row["members"]),
                         ["architecture", score.CODEX_AGENT])

    def test_mutation_always_qualifies_restores_old_promotion(self):
        # The helper is load-bearing: if every member qualified (the pre-D-05
        # rule), the weak note would promote Codex to critical again.
        with mock.patch.object(score, "_member_qualifies", lambda *a, **k: True):
            row = _rows(self._run(self._weak_pair()))["cdx"]
        self.assertEqual((row["orchestrator_score"], row["band"]), (100, "critical"))

    def _strong_pair(self, sec_line=20):
        # codex 70/high alone: 70 + 20 - 3 = 87; security 65/high alone: 82.
        # Both clear the deep-review cutoff 70 on their own.
        return [_q("cdx", score.CODEX_AGENT, 20, 70, "high"),
                _q("sec", "security", sec_line, 65, "high")]

    def test_qualifying_same_line_pair_corroborates(self):
        lone = _lone(70, "high", score.CODEX_AGENT)
        self.assertEqual(lone, 87)
        row = _rows(self._run(self._strong_pair()))["cdx"]
        self.assertEqual(row["orchestrator_score"], lone + 10)   # +10, cap released
        self.assertEqual(row["band"], "critical")

    def test_adjacent_line_is_not_the_same_defect(self):
        r = self._run(self._strong_pair(sec_line=21))
        self.assertEqual(len(r["findings"]), 1)          # still one site row
        row = r["findings"][0]
        self.assertEqual(row["id"], "cdx")
        self.assertEqual((row["orchestrator_score"], row["band"]), (87, "warning"))

    def test_skipped_codex_never_corroborates(self):
        row = _rows(self._run(self._strong_pair(), codex={"status": "skipped"}))["cdx"]
        self.assertEqual((row["orchestrator_score"], row["band"]), (87, "warning"))

    def test_persisted_member_is_still_a_second_opinion(self):
        # D-01's second arm is unchanged: no Codex, a carried row lifts the cap.
        cf = make_finding(id="cf", file="src/a.py", line=10, title="t", agent="bugs",
                          category="null-access", agent_confidence=70,
                          severity="critical", current_code="return q",
                          canonical_line_content="return q",
                          source_window=["a", "b", "c", "d", "e"])
        r = score.run(_hl_env([], _Q_RANGES, carryforward=[cf], pass_number=2))
        row = _rows(r)["cf"]
        self.assertEqual(row["status"], "persisted")
        self.assertEqual((row["orchestrator_score"], row["band"]), (100, "critical"))

    def test_member_qualifies_uses_the_lone_lane_score(self):
        f = _q("x", "impact", 10, 60, "critical")
        args = ({"src/a.py": [[1, 40]]}, set(), {}, False, set())
        # 60 - 12 (impact offset) + 20 = 68 < 70; without the offset it is 80.
        self.assertFalse(score._member_qualifies(f, *args, threshold=70))
        self.assertTrue(score._member_qualifies(f, *args, threshold=68))
        self.assertFalse(score._member_qualifies(f, *args, threshold=69))


class TestPerMemberCorroboration(unittest.TestCase):
    """D-05 / R5: corroboration credit goes to the two members of the qualifying
    same-line pair ONLY. A grouped row is a site, not a defect: an unrelated
    member two lines away is scored as a lone-lane finding."""

    def _run(self, findings, **over):
        over.setdefault("codex", _JOINED)
        return score.run(_hl_env(findings, _Q_RANGES, **over))

    def _pair(self):
        return [_q("cdx", score.CODEX_AGENT, 10, 70, "high"),   # alone 87, credited 97
                _q("sec", "security", 10, 65, "high")]           # alone 82, credited 92

    def _bugs(self, conf=100):
        # alone: 100 - 2 + 20 + 0 = 118 -> clamp 100 -> lone cap 94.
        return _q("bug", "bugs", 12, conf, "critical")

    def _assert_pair_leads(self, r):
        self.assertEqual(len(r["findings"]), 1)
        row = r["findings"][0]
        self.assertEqual(row["id"], "cdx")
        self.assertEqual((row["orchestrator_score"], row["band"]), (97, "critical"))
        self.assertIn("bugs", [m["agent"] for m in row["members"]])

    def test_three_member_regression(self):
        spy = _MemberSpy(self)
        r = self._run(self._pair() + [self._bugs()])
        # The bugs member's raw score (100) is HIGHER than the codex member's
        # (97), yet it earns no credit: it stays capped at warning, so the
        # credited pair leads.
        self._assert_pair_leads(r)
        self.assertEqual(spy.seen["bug"], (94, "warning"))
        self.assertEqual(spy.seen["cdx"], (97, "critical"))
        self.assertEqual(spy.seen["sec"], (92, "warning"))

    def test_control_without_the_pair_partner(self):
        spy = _MemberSpy(self)
        self._run(self._pair() + [self._bugs()])
        with_pair = spy.seen["bug"]
        spy.seen.clear()
        r = self._run([self._pair()[0], self._bugs()])
        self.assertEqual(spy.seen["bug"], with_pair)
        self.assertEqual(spy.seen["cdx"], (87, "warning"))   # no partner: lone
        self.assertEqual(r["findings"][0]["id"], "bug")

    def test_isolation_bug_alone_scores_the_same(self):
        spy = _MemberSpy(self)
        self._run(self._pair() + [self._bugs()])
        grouped = spy.seen["bug"]
        alone = _rows(self._run([self._bugs()]))["bug"]
        self.assertEqual((alone["orchestrator_score"], alone["band"]), grouped)

    def test_weak_member_listed_and_earns_nothing(self):
        spy = _MemberSpy(self)
        weak = _q("arch", "architecture", 10, 40, "low")
        r = self._run(self._pair() + [weak])
        row = r["findings"][0]
        self.assertEqual(row["id"], "cdx")
        self.assertEqual((row["orchestrator_score"], row["band"]), (97, "critical"))
        self.assertIn("architecture", [m["agent"] for m in row["members"]])
        self.assertEqual(spy.seen["arch"][0], _lone(40, "low", "architecture"))
        base = self._run(self._pair())["findings"][0]
        for k in ("id", "orchestrator_score", "band", "stable_hash"):
            self.assertEqual(row[k], base[k], k)

    def test_persistence_arm_is_a_row_property_unchanged(self):
        # D-01 second arm (outside R5): a carried member releases the cap for
        # the WHOLE row, exactly as the pre-53 scorer did. Pinned to the pre-53
        # value AND to the pre-53 blob so any change here is a visible
        # default-config difference.
        cf = make_finding(id="cf", file="src/a.py", line=10, title="carried",
                          agent="bugs", category="null-access", agent_confidence=60,
                          severity="critical", current_code="return q",
                          canonical_line_content="return q",
                          source_window=["a", "b", "c", "d", "e"])
        new = _q("new", "security", 11, 100, "critical", title="fresh")
        def env():
            return _hl_env([dict(new)], _Q_RANGES, carryforward=[dict(cf)],
                                      pass_number=2)
        r = score.run(env())
        row = r["findings"][0]
        self.assertEqual(row["id"], "new")
        self.assertEqual((row["orchestrator_score"], row["band"]), (100, "critical"))
        pre53 = replay.load_scorer("blob:" + PRE_D05_SCORER_BLOB)
        self.assertEqual(json.dumps(r, sort_keys=True),
                         json.dumps(pre53.run(env()), sort_keys=True))

    def test_mutation_row_wide_credit_flips_the_lead(self):
        # The pre-D-05 rule credited EVERY member of a corroborated row. Under
        # it the higher-raw bugs member is lifted to critical 100 and out-ranks
        # the pair, so the three-member assertion fails.
        real = score._corroborated_members

        def row_wide(members, codex_joined, qualifies):
            got = real(members, codex_joined, qualifies)
            return {id(m) for m in members} if got else got

        with mock.patch.object(score, "_corroborated_members", row_wide):
            r = self._run(self._pair() + [self._bugs()])
        row = r["findings"][0]
        self.assertEqual((row["id"], row["orchestrator_score"], row["band"]),
                         ("bug", 100, "critical"))
        with self.assertRaises(AssertionError):
            self._assert_pair_leads(r)


class TestLeadDecisionSurvival(unittest.TestCase):
    """D-06: the lead is the most severe qualifying member; a member demoted
    from lead keeps its own stable_hash (the decision target)."""

    def test_decision_target_survives_demotion(self):
        a = _q("A", "security", 10, 60, "critical", title="inj A", code="a_line")
        r1 = score.run(_hl_env([a], _Q_RANGES))
        R1 = r1["findings"][0]
        self.assertEqual(R1["id"], "A")
        cfA = _carried(R1, {"security": "a_line"})
        B = _q("B", "bugs", 11, 96, "critical", title="logic B", code="b_line")
        r2 = score.run(_hl_env([B], _Q_RANGES, carryforward=[cfA], pass_number=2))
        self.assertEqual(len(r2["findings"]), 1)
        row = r2["findings"][0]
        self.assertEqual(row["id"], "B")                       # B now leads
        self.assertNotEqual(row["stable_hash"], R1["stable_hash"])
        demoted = [m for m in row["members"] if m["agent"] == "security"]
        self.assertEqual(len(demoted), 1)
        self.assertEqual(demoted[0]["obligation"]["stable_hash"], R1["stable_hash"])

    def test_equal_members_lead_by_hash_then_agent_in_every_order(self):
        tied = [_q("t1", "security", 10, 80, "critical", title="alpha", code="  z()"),
                _q("t2", "bugs", 10, 82, "critical", title="beta", code="  z()"),
                _q("t3", "design", 11, 80, "critical", title="alpha", code="  z()")]
        # All three: alone >= 94 cap -> (94, warning, raw 100). Equal on band,
        # capped and raw; "alpha" twins share a stable_hash, so agent decides.
        leads = set()
        for perm in itertools.permutations(tied):
            r = score.run(_hl_env([dict(f) for f in perm], _Q_RANGES))
            self.assertEqual(len(r["findings"]), 1)
            row = r["findings"][0]
            leads.add((row["id"], row["stable_hash"],
                       tuple(m["agent"] for m in row["members"])))
        self.assertEqual(len(leads), 1, leads)
        lead_id, lead_hash, _ = leads.pop()
        hashes = {t["title"]: score.stable_hash(t["file"], score._canonical_for_hash(t),
                                                t["title"])
                  for t in tied}
        want_title = min(hashes, key=lambda k: hashes[k])
        want = sorted((t for t in tied if t["title"] == want_title),
                      key=lambda t: t["agent"])[0]
        self.assertEqual(lead_id, want["id"])


class TestMembersAcrossPasses(unittest.TestCase):
    """H-LANE carry-forward: every carried row is expanded into its members, each
    carried on its OWN HEAD read and scored on its own facts (codex passes 2-6)."""

    VAL = "triggarr/web/validation.py"
    VAL_RANGES = {VAL: [[77, 85]]}
    A_RANGES = {"src/a.py": [[8, 14]]}

    @classmethod
    def setUpClass(cls):
        cls.old = replay.load_scorer("blob:" + PRE_HLANE_SCORER_BLOB)

    def setUp(self):
        patcher = mock.patch.object(score, "AGENT_CONFIDENCE_OFFSET", {})
        patcher.start()
        self.addCleanup(patcher.stop)

    # --- fixtures ----------------------------------------------------------- #
    def _val_findings(self):
        return [
            _hl("b", "bugs", "logic-error", 77, 73, "logic", code="b_line",
                window=["b0", "b1", "b_line", "b3", "b4"], file=self.VAL),
            _hl("s", "security", "ssrf", 78, 62, "ssrf", code="s_line",
                window=["s0", "s1", "s_line", "s3", "s4"], file=self.VAL),
            _hl("i", "impact", "blast-radius", 80, 70, "blast", code="i_line",
                window=["i0", "i1", "i_line", "i3", "i4"], file=self.VAL),
        ]

    def _R(self):
        r = score.run(_hl_env(self._val_findings(), self.VAL_RANGES))
        self.assertEqual(len(r["findings"]), 1)
        R = r["findings"][0]
        self.assertEqual(R["agent"], "bugs")
        self.assertEqual(R["orchestrator_score"], 93)
        self.assertEqual([m["agent"] for m in R["members"]], ["bugs", "impact", "security"])
        return R

    def _pass2(self, entries, findings=None, ranges=None, **over):
        return score.run(_hl_env(findings or [], ranges or self.VAL_RANGES,
                                 carryforward=entries, **over))

    def _old_run(self, env):
        return self.old.run(env)

    def _alone(self, member, head, window=None, **over):
        e = dict(member, id="alone", canonical_line_content=head, canonical_window=window)
        e.update(over)
        return e

    def _ab(self, lead_conf, sec_conf, sec_code="s_line"):
        lead = _hl("b", "bugs", "logic-error", 10, lead_conf, "logic", code="b_line",
                   window=["l8", "l9", "b_line", "l11", "l12"])
        sec = _hl("s", "security", "ssrf", 12, sec_conf, "ssrf", code=sec_code,
                  window=["b_line", "l11", "s_line", "l13", "l14"])
        return lead, sec

    # --- two-pass union ----------------------------------------------------- #
    def test_members_survive_carryforward_without_rediscovery(self):
        R = self._R()
        p2 = self._pass2([_carried(R, {"bugs": "b_line", "security": "s_line",
                                       "impact": "i_line"})])
        self.assertEqual(len(p2["findings"]), 1)
        row = p2["findings"][0]
        self.assertEqual(row["status"], "persisted")
        self.assertEqual(set(_pairs(row)), set(_pairs(R)))
        self.assertEqual(_pairs(row)[0], (row["agent"], row["title"]))
        self.assertEqual(p2["fixed_since_last"], [])

    def test_members_union_deterministic_across_orderings(self):
        R = self._R()
        other = score.run(_hl_env([_hl("o", "design", "duplication", 5, 80, "other",
                                       code="o_line", file="src/o.py")],
                                  {"src/o.py": [[1, 9]]}))["findings"][0]
        o_entry = _carried(other, {"design": "o_line"})
        a_entry = _carried(R, {"bugs": "b_line", "security": "s_line", "impact": "i_line"})
        fresh = _hl("f", "bugs", "logic-error", 77, 60, "logic two", code="b_line",
                    file=self.VAL)
        rev = dict(a_entry, members=list(reversed(a_entry["members"])))
        ranges = dict(self.VAL_RANGES, **{"src/o.py": [[1, 9]]})
        seen = []
        for entries, fs in (([a_entry, o_entry], [fresh]), ([o_entry, a_entry], [fresh]),
                            ([rev, o_entry], [fresh]), ([a_entry, o_entry], [fresh])):
            r = self._pass2([dict(e) for e in entries], findings=[dict(f) for f in fs],
                            ranges=ranges)
            row = next(g for g in r["findings"] if g["file"] == self.VAL)
            seen.append([(m["agent"], m["title"], m["line"]) for m in row["members"]])
        self.assertEqual(len(seen[0]), 4)
        self.assertEqual(seen[0][0][:2], (row["agent"], row["title"]))
        for s in seen[1:]:
            self.assertEqual(s, seen[0])
        idents = [score._finding_identity(m) for m in row["members"]]
        self.assertEqual(len(set(idents)), 4)

    def test_agent_supplied_members_ignored(self):
        sec = _hl("s", "security", "injection", 11, 70, "injection")
        forged = dict(sec, members=[{"agent": "codex-adversarial", "title": "forged"}],
                      status="persisted")
        plain = score.run(_hl_env([dict(sec)], self.A_RANGES))["findings"][0]
        rf = score.run(_hl_env([forged], self.A_RANGES,
                               codex={"status": "joined"}))["findings"][0]
        self.assertEqual(_pairs(rf), [("security", "injection")])
        self.assertEqual(rf["orchestrator_score"], plain["orchestrator_score"])
        self.assertEqual(rf["band"], plain["band"])
        self.assertEqual(rf["status"], "new")

    def test_working_findings_never_carry_members(self):
        # The ingress strip (fresh findings) and the representative split
        # (carryforward) guarantee no working finding reaches grouping with a
        # `members` key — the group loop is the ONLY writer of `members`. The
        # rendered output alone cannot see this (the loop overwrites the key), so
        # the invariant is locked at the grouping boundary directly.
        R = self._R()
        forged = dict(_hl("f", "security", "ssrf", 30, 90, "forged row", file=self.VAL),
                      members=[{"agent": "codex-adversarial", "title": "forged"}])
        seen = []
        real = score.cross_confirm_group

        def spy(findings):
            seen.extend(findings)
            return real(findings)

        with mock.patch.object(score, "cross_confirm_group", spy):
            self._pass2([_carried(R, {"bugs": "b_line", "security": "s_line",
                                      "impact": "i_line"})], findings=[forged],
                        ranges={self.VAL: [[28, 85]]})
        self.assertEqual(len(seen), 4)
        self.assertEqual([f for f in seen if "members" in f], [])

    def test_malformed_member_entries_skipped(self):
        R = self._R()
        base = _carried(R, {"bugs": "b_line", "security": "s_line"})
        sec_ref = next(m for m in base["members"] if m["agent"] == "security")
        self.assertEqual(score._expand_members(dict(base, members="nope")), ([], []))
        self.assertEqual(len(self._pass2([dict(base, members="nope")])["findings"]), 1)
        messy = dict(base, members=["x", 7, dict(sec_ref, title=5), dict(sec_ref, agent=None),
                                    sec_ref])
        expanded, fixed = score._expand_members(messy)
        self.assertEqual([(e["agent"], e["title"]) for e in expanded], [("security", "ssrf")])
        self.assertEqual(fixed, [])
        r = self._pass2([messy])
        self.assertEqual(len(r["findings"]), 1)
        self.assertEqual(sorted(_pairs(r["findings"][0])), [("bugs", "logic"), ("security", "ssrf")])

    # --- expansion (codex pass 2/3 BLOCKERs) ---------------------------------- #
    def test_member_promoted_when_representative_fixed(self):
        R = self._R()
        entry = _carried(R, {"security": "s_line"})
        p2 = self._pass2([dict(entry)])
        self.assertEqual(len(p2["findings"]), 1)
        row = p2["findings"][0]
        self.assertEqual((row["agent"], row["title"], row["category"]),
                         ("security", "ssrf", "ssrf"))
        self.assertEqual(row["agent_confidence"], 62)
        self.assertEqual(row["status"], "persisted")
        self.assertEqual(row["band"], score.band_for(row["orchestrator_score"]))
        self.assertEqual(row["stable_hash"], score.stable_hash(self.VAL, "s_line", "ssrf"))
        self.assertEqual(_pairs(row), [("security", "ssrf")])
        self.assertEqual([x["title"] for x in p2["fixed_since_last"]], ["logic", "blast"])
        # MUTATION (i): no expansion -> the whole row vanishes with its lead.
        with mock.patch.object(score, "_expand_members", _stub_expand):
            m = self._pass2([dict(entry)])
        self.assertEqual(m["findings"], [])
        self.assertEqual(len(m["fixed_since_last"]), 1)
        # MUTATION (ii): the REAL pre-H-LANE scorer -> zero survivors, one fixed.
        old = self._old_run(_hl_env([], self.VAL_RANGES, carryforward=[dict(entry)]))
        self.assertEqual(old["findings"], [])
        self.assertEqual(len(old["fixed_since_last"]), 1)

    def test_member_survives_when_representative_silenced(self):
        lead, sec = self._ab(84, 70)
        r1 = score.run(_hl_env([lead, sec], self.A_RANGES))["findings"]
        self.assertEqual(len(r1), 1)
        R = r1[0]
        self.assertEqual((R["agent"], R["orchestrator_score"]), ("bugs", 94))
        self.assertEqual([m["source_window"] for m in R["members"]],
                         [lead["source_window"], sec["source_window"]])
        marked = ["x = 1  # noqa", "l9", "b_line", "l11", "l12"]
        entry = _carried(R, {"bugs": "b_line", "security": "s_line"}, source_window=marked)
        # Fixture sanity: the marked lead carried ALONE drops (84+20-50+15 = 69) ...
        alone = dict(entry)
        alone.pop("members")
        ra = self._pass2([alone], ranges=self.A_RANGES)
        self.assertEqual(_unkept(ra), [])
        self.assertEqual([f["kept_open"] for f in ra["findings"]], ["sub-threshold"])
        self.assertIn(("logic", "sub-threshold"),
                      [(x["title"], x["reason"]) for x in ra["filtered"]])
        # ... and survives without the marker (the marker is the cause) ...
        unmarked = dict(alone, source_window=lead["source_window"])
        self.assertEqual(len(self._pass2([unmarked], ranges=self.A_RANGES)["findings"]), 1)
        # ... while the security member carried ALONE is critical (70+20+15).
        sec_ref = R["members"][1]
        sa = self._pass2([self._alone(sec_ref, "s_line")], ranges=self.A_RANGES)["findings"]
        self.assertEqual(len(sa), 1)
        self.assertEqual(sa[0]["band"], "critical")
        # The collapsed entry keeps the security member on its own evidence.
        p2 = self._pass2([dict(entry)], ranges=self.A_RANGES)
        self.assertEqual(len(p2["findings"]), 1)
        row = p2["findings"][0]
        self.assertEqual((row["agent"], row["title"], row["status"], row["band"]),
                         ("security", "ssrf", "persisted", "critical"))
        self.assertEqual(row["orchestrator_score"], sa[0]["orchestrator_score"])
        self.assertEqual(row["stable_hash"], sa[0]["stable_hash"])
        self.assertEqual(_pairs(row)[0], ("security", "ssrf"))
        self.assertEqual([(x["title"], x["reason"]) for x in _absorbed(p2)],
                         [("logic", "absorbed-into: " + row["stable_hash"])])
        self.assertEqual(p2["fixed_since_last"], [])
        with mock.patch.object(score, "_expand_members", _stub_expand):
            self.assertEqual(_unkept(self._pass2([dict(entry)], ranges=self.A_RANGES)), [])
        old = self._old_run(_hl_env([], self.A_RANGES, carryforward=[dict(entry)]))
        self.assertEqual(old["findings"], [])

    def test_member_survives_when_representative_sub_threshold(self):
        lead, sec = self._ab(54, 52)
        r1 = score.run(_hl_env([lead, sec], {"src/a.py": [[10, 14]]}))["findings"]
        self.assertEqual(len(r1), 1)
        R = r1[0]
        self.assertEqual((R["agent"], R["orchestrator_score"], R["band"]),
                         ("bugs", 74, "medium"))
        moved = {"src/a.py": [[12, 14]]}
        entry = _carried(R, {"bugs": "b_line", "security": "s_line"})
        alone = dict(entry)
        alone.pop("members")
        ra = self._pass2([alone], ranges=moved)
        self.assertEqual(_unkept(ra), [])
        self.assertEqual([f["kept_open"] for f in ra["findings"]], ["sub-threshold"])
        self.assertIn(("logic", "sub-threshold"),
                      [(x["title"], x["reason"]) for x in ra["filtered"]])
        sa = self._pass2([self._alone(R["members"][1], "s_line")], ranges=moved)["findings"]
        self.assertEqual(len(sa), 1)
        self.assertEqual(sa[0]["band"], "warning")
        p2 = self._pass2([dict(entry)], ranges=moved)
        self.assertEqual(len(p2["findings"]), 1)
        row = p2["findings"][0]
        self.assertEqual((row["agent"], row["status"], row["band"]),
                         ("security", "persisted", "warning"))
        self.assertEqual(row["orchestrator_score"], sa[0]["orchestrator_score"])
        self.assertEqual(row["stable_hash"], sa[0]["stable_hash"])
        self.assertEqual([x["title"] for x in _absorbed(p2)], ["logic"])
        self.assertEqual(p2["fixed_since_last"], [])
        with mock.patch.object(score, "_expand_members", _stub_expand):
            self.assertEqual(_unkept(self._pass2([dict(entry)], ranges=moved)), [])
        old = self._old_run(_hl_env([], moved, carryforward=[dict(entry)]))
        self.assertEqual(old["findings"], [])

    def test_promoted_member_scores_on_own_evidence(self):
        R = self._R()
        row = self._pass2([_carried(R, {"security": "s_line"})])["findings"][0]
        sec_alone = self._pass2([self._alone(R["members"][2], "s_line")])["findings"][0]
        bugs_alone = self._pass2([self._alone(R["members"][0], "b_line")])["findings"][0]
        self.assertEqual((row["orchestrator_score"], row["band"]),
                         (sec_alone["orchestrator_score"], sec_alone["band"]))
        self.assertNotEqual(row["orchestrator_score"], bugs_alone["orchestrator_score"])

    def test_promotion_needs_recheck_when_member_line_changed(self):
        R = self._R()
        row = self._pass2([_carried(R, {"security": "s_line_edited"})])["findings"][0]
        alone = self._pass2([self._alone(R["members"][2], "s_line_edited")])["findings"][0]
        self.assertEqual(row["status"], "needs-recheck")
        self.assertEqual(row["orchestrator_score"], alone["orchestrator_score"])
        self.assertEqual(row["orchestrator_score"], 82)         # 62 + 20, no +15
        self.assertEqual(row["band"], "warning")
        self.assertEqual(row["canonical_line_content"], "s_line_edited")
        self.assertEqual(_pairs(row), [("security", "ssrf")])
        self.assertEqual(row["members"][0]["current_code"], "s_line")

    def test_two_alive_members_regroup_into_one_row(self):
        R = self._R()
        p2 = self._pass2([_carried(R, {"security": "s_line", "impact": "i_line"})])
        self.assertEqual(len(p2["findings"]), 1)
        row = p2["findings"][0]
        self.assertEqual(sorted(row["attribution"]), ["impact", "security"])
        self.assertEqual(_pairs(row), [("impact", "blast"), ("security", "ssrf")])
        self.assertEqual(len(_absorbed(p2)), 1)
        self.assertEqual([x["title"] for x in p2["fixed_since_last"]], ["logic"])
        # Chain: security@77 - bugs@79 - impact@81 group through bugs; with bugs
        # fixed the two survivors are 4 lines apart -> two honest rows.
        chain = [
            _hl("s", "security", "ssrf", 77, 62, "ssrf", code="s_line", file=self.VAL),
            _hl("b", "bugs", "logic-error", 79, 73, "logic", code="b_line", file=self.VAL),
            _hl("i", "impact", "blast-radius", 81, 70, "blast", code="i_line", file=self.VAL),
        ]
        C = score.run(_hl_env(chain, self.VAL_RANGES))["findings"]
        self.assertEqual(len(C), 1)
        self.assertEqual(C[0]["agent"], "bugs")
        p3 = self._pass2([_carried(C[0], {"security": "s_line", "impact": "i_line"})])
        self.assertEqual(len(p3["findings"]), 2)
        for row in p3["findings"]:
            self.assertEqual(_pairs(row), [(row["agent"], row["title"])])
        self.assertEqual(_absorbed(p3), [])

    def test_promoted_member_and_fresh_rediscovery_collapse_once(self):
        R = self._R()
        fresh = _hl("f", "security", "ssrf", 78, 62, "ssrf again", code="s_line",
                    file=self.VAL)
        p2 = self._pass2([_carried(R, {"security": "s_line"})], findings=[fresh])
        self.assertEqual(len(p2["findings"]), 1)
        self.assertEqual(_pairs(p2["findings"][0]),
                         [("security", "ssrf"), ("security", "ssrf again")])

    def test_promotion_requires_orchestrator_head_read(self):
        R = self._R()
        for heads in ({}, {"bugs": None, "security": None, "impact": None}):
            with self.subTest(heads=heads):
                p2 = self._pass2([_carried(R, heads)])
                self.assertEqual(p2["findings"], [])
                self.assertEqual([x["title"] for x in p2["fixed_since_last"]],
                                 ["logic", "blast", "ssrf"])
        p3 = self._pass2([_carried(R, {"bugs": "b_line"})])
        self.assertEqual(len(p3["findings"]), 1)
        self.assertEqual(p3["findings"][0]["agent"], "bugs")
        self.assertEqual(_pairs(p3["findings"][0]), [("bugs", "logic")])
        self.assertEqual([x["title"] for x in p3["fixed_since_last"]], ["blast", "ssrf"])
        bad = dict(_carried(R, {"bugs": "b_line"}), members="not a list")
        self.assertEqual(score._expand_members(bad), ([], []))
        self.assertEqual(len(self._pass2([bad])["findings"]), 1)

    # --- identity (codex passes 4, 5, 6) ------------------------------------ #
    def test_same_title_members_are_distinct_defects(self):
        # FIXTURE NOTE: different line text -> different stable_hash; this covers
        # the (agent, title) collapse only. Equal hashes: the next test.
        s1 = _hl("s1", "security", "injection", 10, 70, "inj", code="q1 = a",
                 window=["l8", "l9", "q1 = a", "l11", "l12"])
        s2 = _hl("s2", "security", "injection", 12, 68, "inj", code="q2 = b",
                 window=["q1 = a", "l11", "q2 = b", "l13", "l14"])
        R = score.run(_hl_env([s1, s2], self.A_RANGES))["findings"][0]
        self.assertEqual(R["line"], 10)
        self.assertEqual(len(R["members"]), 2)
        self.assertEqual(len({(m["agent"], m["title"]) for m in R["members"]}), 1)
        self.assertEqual([m["current_code"] for m in R["members"]], ["q1 = a", "q2 = b"])
        self.assertNotEqual(score._finding_identity(R["members"][0]),
                            score._finding_identity(R["members"][1]))
        e2a = _carried(R, {("security", 12): "q2 = b"})
        pa = self._pass2([dict(e2a)], ranges=self.A_RANGES)
        self.assertEqual([(r["line"], r["status"]) for r in pa["findings"]], [(12, "persisted")])
        self.assertEqual(pa["findings"][0]["stable_hash"],
                         score.stable_hash("src/a.py", "q2 = b", "inj"))
        self.assertEqual(len(pa["findings"][0]["members"]), 1)
        self.assertEqual([x["line"] for x in pa["fixed_since_last"]], [10])
        pb = self._pass2([_carried(R, {("security", 10): "q1 = a"})], ranges=self.A_RANGES)
        self.assertEqual([(r["line"], r["status"]) for r in pb["findings"]], [(10, "persisted")])
        self.assertEqual(len(pb["findings"][0]["members"]), 1)
        self.assertEqual([x["line"] for x in pb["fixed_since_last"]], [12])
        expanded, _ = score._expand_members(e2a)
        self.assertEqual([e["line"] for e in expanded], [12])
        # MUTATION (i): an (agent, title) dedup would have stored one record.
        collapsed = dict(e2a, members=[e2a["members"][0]])
        m = self._pass2([collapsed], ranges=self.A_RANGES)
        self.assertEqual(m["findings"], [])
        self.assertEqual(len(m["fixed_since_last"]), 1)
        # MUTATION (ii): no expansion.
        with mock.patch.object(score, "_expand_members", _stub_expand):
            self.assertEqual(self._pass2([dict(e2a)], ranges=self.A_RANGES)["findings"], [])

    def test_identical_text_members_at_different_lines(self):
        t1 = _hl("s1", "security", "injection", 10, 70, "inj", code="execute(query)",
                 window=["l8", "l9", "execute(query)", "l11", "l12"])
        t2 = _hl("s2", "security", "injection", 12, 68, "inj", code="execute(query)",
                 window=["execute(query)", "l11", "execute(query)", "l13", "l14"])
        R = score.run(_hl_env([t1, t2], self.A_RANGES))["findings"][0]
        h = score.stable_hash("src/a.py", "execute(query)", "inj")
        self.assertEqual(R["line"], 10)
        self.assertEqual([m["line"] for m in R["members"]], [10, 12])
        self.assertEqual(R["stable_hash"], h)
        i0, i1 = (score._finding_identity(m) for m in R["members"])
        self.assertEqual(i0[1], i1[1])
        self.assertNotEqual(i0, i1)
        e2a = dict(R, canonical_line_content=None, canonical_window=None,
                   members=[dict(R["members"][0]),
                            dict(R["members"][1], canonical_line_content="execute(query)")])
        pa = self._pass2([dict(e2a)], ranges=self.A_RANGES)
        self.assertEqual([(r["line"], r["status"]) for r in pa["findings"]], [(12, "persisted")])
        self.assertEqual(pa["findings"][0]["stable_hash"], h)
        self.assertEqual(len(pa["findings"][0]["members"]), 1)
        self.assertEqual([x["line"] for x in pa["fixed_since_last"]], [10])
        e2b = dict(R, canonical_line_content="execute(query)", canonical_window=None,
                   members=[dict(R["members"][0], canonical_line_content="execute(query)"),
                            dict(R["members"][1])])
        pb = self._pass2([e2b], ranges=self.A_RANGES)
        self.assertEqual([(r["line"], r["status"]) for r in pb["findings"]], [(10, "persisted")])
        self.assertEqual(len(pb["findings"][0]["members"]), 1)
        self.assertEqual([x["line"] for x in pb["fixed_since_last"]], [12])
        expanded, _ = score._expand_members(e2a)
        self.assertEqual([e["line"] for e in expanded], [12])
        # MUTATION (i): a stable_hash-only identity collapses the twins.
        def hash_only(x):
            return score.stable_hash(x.get("file"), score._canonical_for_hash(x),
                                                        x.get("title"))
        with mock.patch.object(score, "_finding_identity", hash_only):
            Rm = score.run(_hl_env([dict(t1), dict(t2)], self.A_RANGES))["findings"][0]
            self.assertEqual(len(Rm["members"]), 1)
            m = self._pass2([dict(e2a)], ranges=self.A_RANGES)
            self.assertEqual(m["findings"], [])
            self.assertEqual([x["line"] for x in m["fixed_since_last"]], [10])
        with mock.patch.object(score, "_expand_members", _stub_expand):
            self.assertEqual(self._pass2([dict(e2a)], ranges=self.A_RANGES)["findings"], [])
        self.assertEqual(score.stable_hash("a", "b", "c"), score.stable_hash("a", "b", "c"))
        self.assertEqual(GOLDEN_DIGEST,
                         "7a516d0120c0ff3110198c731f49a775d55dd06071e1831e4a554c7bff793124")

    def test_same_site_same_title_different_lanes_survive_min_confidence(self):
        code, win = "execute(query)", ["l8", "l9", "execute(query)", "l11", "l12"]
        lb = _hl("lb", "bugs", "logic-error", 10, 85, "dup", code=code, window=win)
        ls = _hl("ls", "security", "injection", 10, 100, "dup", code=code, window=win)
        Rb = score.run(_hl_env([dict(lb), dict(ls)], self.A_RANGES))["findings"][0]
        Rs = score.run(_hl_env([dict(ls), dict(lb)], self.A_RANGES))["findings"][0]
        for R in (Rb, Rs):
            self.assertEqual(R["agent"], "bugs")
            self.assertEqual([m["agent"] for m in R["members"]], ["bugs", "security"])
            self.assertEqual(R["stable_hash"], score.stable_hash("src/a.py", code, "dup"))
            i0, i1 = (score._finding_identity(m) for m in R["members"])
            self.assertEqual(i0[1:], i1[1:])
            self.assertNotEqual(i0, i1)
        self.assertEqual((Rb["agent"], Rb["stable_hash"],
                          [(m["agent"], m["line"]) for m in Rb["members"]]),
                         (Rs["agent"], Rs["stable_hash"],
                          [(m["agent"], m["line"]) for m in Rs["members"]]))
        heads = {("bugs", 10): code, ("security", 10): code}
        entry = _carried(Rb, heads)
        p2 = self._pass2([dict(entry)], ranges=self.A_RANGES, min_confidence=90)
        self.assertEqual(len(p2["findings"]), 1)
        row = p2["findings"][0]
        self.assertEqual((row["agent"], row["agent_confidence"], row["status"]),
                         ("security", 100, "persisted"))
        self.assertEqual(_pairs(row), [("security", "dup")])
        self.assertEqual([x["title"] for x in p2["filtered"]
                          if x.get("reason") == "below-min-confidence"], ["dup"])
        self.assertEqual(p2["fixed_since_last"], [])
        expanded, _ = score._expand_members(entry)
        self.assertEqual([e["agent"] for e in expanded], ["security"])
        def agentless(x):
            return (score.stable_hash(x.get("file"), score._canonical_for_hash(x),
                                                         x.get("title")),
                                       score._as_line(x.get("line")))
        with mock.patch.object(score, "_finding_identity", agentless):
            Rm = score.run(_hl_env([dict(lb), dict(ls)], self.A_RANGES))["findings"][0]
            self.assertEqual(Rm["agent"], "bugs")
            self.assertEqual(len(Rm["members"]), 1)
            self.assertEqual(_unkept(self._pass2([_carried(Rm, heads)], ranges=self.A_RANGES,
                                                 min_confidence=90)), [])
        with mock.patch.object(score, "_expand_members", _stub_expand):
            self.assertEqual(_unkept(self._pass2([dict(entry)], ranges=self.A_RANGES,
                                                 min_confidence=90)), [])
        self.assertEqual(score.stable_hash("", "", ""), score.stable_hash(None, None, None))

    def test_member_status_uses_own_canonical_window(self):
        lead, _ = self._ab(84, 70)
        brace = _hl("s", "security", "ssrf", 12, 70, "ssrf", code="}\n    return resp",
                    window=["b_line", "l11", "}", "    return resp", "l14"])
        R = score.run(_hl_env([lead, brace], self.A_RANGES))["findings"][0]
        self.assertEqual(R["agent"], "bugs")
        self.assertEqual(R["members"][1]["current_code"], "}\n    return resp")
        key = ("security", 12)
        changed = _carried(R, {key: "}"}, windows={key: "}\n    return other"})
        pw = self._pass2([dict(changed)], ranges=self.A_RANGES)
        rows = pw["findings"]
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["agent"], rows[0]["status"], rows[0]["band"],
                          rows[0]["orchestrator_score"]),
                         ("security", "needs-recheck", "warning", 90))
        self.assertEqual(rows[0]["members"][0]["current_code"], "}\n    return resp")
        self.assertEqual([x["title"] for x in pw["fixed_since_last"]], ["logic"])
        self.assertEqual(score.carry_forward_status(R["members"][1], "}",
                                                    "}\n    return other"), "needs-recheck")
        self.assertEqual(score.carry_forward_status({"current_code": "}"}, "}", None),
                         "persisted")
        same = _carried(R, {key: "}"}, windows={key: "}\n    return resp"})
        pc = self._pass2([same], ranges=self.A_RANGES)["findings"]
        self.assertEqual((pc[0]["status"], pc[0]["band"]), ("persisted", "critical"))
        # MUTATION (i): the member projected to a one-line snippet, no window.
        proj = dict(changed, members=[dict(changed["members"][0]),
                                      {k: v for k, v in dict(changed["members"][1],
                                                             current_code="}").items()
                                       if k != "canonical_window"}])
        pp = self._pass2([proj], ranges=self.A_RANGES)["findings"]
        self.assertEqual((pp[0]["status"], pp[0]["band"], pp[0]["orchestrator_score"]),
                         ("persisted", "critical", 100))
        # MUTATION (ii): the window dropped inside the member status call.
        real = score.carry_forward_status
        with mock.patch.object(score, "carry_forward_status",
                               lambda f, c, w=None: real(f, c, None)):
            pm = self._pass2([dict(changed)], ranges=self.A_RANGES)["findings"]
        self.assertEqual(pm[0]["status"], "persisted")


class TestRollbackStateCompat(unittest.TestCase):
    """Rollback of H-LANE is state-compatible: the REAL pre-H-LANE scorer reads a
    new-version state without crashing and emits an old-schema envelope; the
    absorbed-member evidence is lost (the accepted, measured downgrade)."""

    VAL = "triggarr/web/validation.py"
    RANGES = {VAL: [[77, 85]]}

    @classmethod
    def setUpClass(cls):
        # A load failure raises here -> the class ERRORS (a failure), never a skip.
        cls.old = replay.load_scorer("blob:" + PRE_HLANE_SCORER_BLOB)
        cls.future = state_shape.load_schema("future")
        cls.schema_without_members = dict(cls.future, finding_optional=[
            k for k in cls.future["finding_optional"] if k != "members"])

    def setUp(self):
        patcher = mock.patch.object(score, "AGENT_CONFIDENCE_OFFSET", {})
        patcher.start()
        self.addCleanup(patcher.stop)

    def _R(self):
        fs = [
            _hl("b", "bugs", "logic-error", 77, 73, "logic", code="b_line", file=self.VAL),
            _hl("s", "security", "ssrf", 78, 62, "ssrf", code="s_line", file=self.VAL),
            _hl("i", "impact", "blast-radius", 80, 70, "blast", code="i_line", file=self.VAL),
        ]
        R = score.run(_hl_env(fs, self.RANGES))["findings"][0]
        self.assertEqual(len(R["members"]), 3)
        return R

    def test_old_scorer_tolerates_new_version_state(self):
        entry = _carried(self._R(), {"bugs": "b_line", "security": "s_line",
                                     "impact": "i_line"},
                         windows={"bugs": "b_line\n  nextLine()"})
        out = self.old.run(_hl_env([], self.RANGES, carryforward=[entry]))
        self.assertEqual(len(out["findings"]), 1)
        row = out["findings"][0]
        self.assertEqual(row["status"], "persisted")
        self.assertNotIn("members", row)
        self.assertEqual(state_shape.check_finding(row, self.schema_without_members), [])

    def test_old_scorer_loses_absorbed_evidence_when_representative_fixed(self):
        entry = _carried(self._R(), {"security": "s_line"})
        out = self.old.run(_hl_env([], self.RANGES, carryforward=[entry]))
        self.assertEqual(out["findings"], [])
        self.assertEqual(len(out["fixed_since_last"]), 1)

    def test_current_schema_accepts_members_and_old_schema_rejects_it(self):
        row = self._R()
        self.assertIn("members", row)
        self.assertEqual(state_shape.check_finding(row, self.future), [])
        self.assertEqual(state_shape.check_finding(row, self.schema_without_members),
                         ["unknown key in finding: members"])

    def test_new_scorer_reads_old_version_state(self):
        cf = _hl("cf", "security", "ssrf", 78, 62, "ssrf", code="s_line", file=self.VAL)
        cf["canonical_line_content"] = "s_line"
        out = score.run(_hl_env([], self.RANGES, carryforward=[cf]))
        self.assertEqual(len(out["findings"]), 1)
        row = out["findings"][0]
        self.assertEqual(row["status"], "persisted")
        self.assertEqual(_pairs(row), [("security", "ssrf")])


class TestRetiredDomainCode(unittest.TestCase):
    """STEP B and CATEGORY_DOMAIN are gone; category never affects grouping."""

    def test_removed_names_absent(self):
        for name in ("CATEGORY_DOMAIN", "_category_domain", "_categories_overlap",
                     "_is_adversarial"):
            with self.subTest(name=name):
                self.assertFalse(hasattr(score, name))
        self.assertTrue(hasattr(score, "_titles_match"))   # the documented inert helper

    def test_category_never_affects_grouping(self):
        for ca, cb in (("injection", "perf"), ("logic-error", "ssrf"),
                       ("adversarial", "idiom"), (None, "suppression")):
            with self.subTest(pair=(ca, cb)):
                a = _hl("a", "security", ca, 10, 80, "a")
                b = _hl("b", "bugs", cb, 11, 80, "b")
                self.assertEqual(len(score.cross_confirm_group([a, b])), 1)
                far = dict(b, line=20)
                self.assertEqual(len(score.cross_confirm_group([a, far])), 2)


if __name__ == "__main__":
    unittest.main()

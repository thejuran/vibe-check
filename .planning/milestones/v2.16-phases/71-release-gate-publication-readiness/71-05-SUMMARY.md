---
phase: 71-release-gate-publication-readiness
plan: 05
subsystem: plugin manifest + listing icon
tags: [manifest, network-hosts, icon, version-bump, owner-checkpoint]
requires: [71-04]
provides:
  - plugin.json version 2.16.0, icon ./.claude-plugin/icon.png, network.hosts ["api.github.com"]
  - plugins/vibe-check/.claude-plugin/icon.png (owner-selected green tile)
  - test_package_limits png_problems / manifest_problems / make_png; test_readme_setup host_problems
affects: [71-06, 71-07, 71-11]
key-files:
  created:
    - plugins/vibe-check/.claude-plugin/icon.png
    - .planning/phases/71-release-gate-publication-readiness/71-ICON-SELECTION.md
  modified:
    - plugins/vibe-check/.claude-plugin/plugin.json
    - plugins/vibe-check/README.md
    - plugins/vibe-check/scripts/test_package_limits.py
    - plugins/vibe-check/scripts/test_readme_setup.py
key-decisions:
  - "Owner chose the icon: 'B: Green tile' (white checkmark on a #1F8A4C rounded-square tile)"
  - "Owner ruled the 2.15.0 export's README_MISSING failure a known 2.15.0 gap already fixed in Phase 70 (70-08): record and continue"
requirements-completed: [GATE-07]
duration: 4 min (wall clock from the plan-start record; owner answers included)
completed: 2026-12-01
status: complete
---

# Phase 71 Plan 05: Manifest network disclosure, listing icon and 2.16.0 Summary

**plugin.json now reads 2.16.0, declares `api.github.com` as its only network host (named in the plugin README with the GitHub Enterprise caveat) and carries the listing icon the owner chose — a white checkmark on a green rounded tile; the validator passes on a clean export with no findings.**

## Commits

- `21bfa517` test(71-05): manifest and icon checkers, README host lock (RED)
- `7996e87c` docs(71-05): owner icon selection (D-14) — 71-ICON-SELECTION.md
- `39ab6905` feat(71-05): network.hosts, listing icon and version 2.16.0 (D-13, D-14) (GREEN)

## RED

`png_problems(data)` (PNG signature, IHDR, square, 512–2048 px, under 2 MB, SVG/WebP refused) and `manifest_problems(data, plugin_dir)` (version 2.16.0, `network.hosts` exactly `["api.github.com"]`, icon present / relative / inside the plugin folder / file exists), `make_png` builds header-valid PNGs in memory (padded with an ancillary chunk for exact byte sizes). Boundaries: 511 / 512 / 1024 / 2048 / 2049 px, 2,097,151 vs 2,097,152 bytes, 1024x1023, bad signature, missing IHDR, SVG (xml and bare), WebP; hosts `[]`, `+api.openai.com`, `https://api.github.com`, `github.com`; icon missing / absolute / `../` / absent. README: `host_problems` — every declared host appears in "What it runs, sends and fetches"; mutants: host sentence reverted (reported), extra undisclosed host (reported).

RED run: package_limits 18 passed, 2 failed (TestLiveManifest only); readme_setup 76 passed, 1 failed (live host test only); 0 errors.

## Owner checkpoint (D-14)

Candidates drawn by a stdlib generator in the gitignored work area `71-icon-candidates/` (generator, contact sheets and previews stay untracked; shipped `.py` count still 38). Both clean under `png_problems`. The owner was shown both contact sheets (256 and 32 px, on white and #1E1E1E) and asked with AskUserQuestion in the main session, "Neither — redo" listed first.

- **Selection, verbatim:** B: Green tile
- Icon: 1024 x 1024 RGBA PNG, 16,502 bytes, sha256 `427c72d72de05e7a4cc260b4235fa358bb71f2388bffb4e3037955d508de0bce` — the committed `icon.png` is byte-identical (sha256 checked).

## GREEN

- plugin.json: `"version": "2.16.0"`, `"icon": "./.claude-plugin/icon.png"`, `"network": { "hosts": ["api.github.com"] }` after `version`, other keys unchanged.
- Plugin README: "Pull-request reviews call the GitHub CLI (`gh`) to fetch the pull request's diff from `api.github.com`, or from your GitHub Enterprise host if your repository lives there." Word-count, link and no-`python3` locks still pass.
- Tests: package_limits + readme_setup 97 passed on 3.14.5 and on the uv 3.11.14 venv; test_batchsnap, test_lane_gating (read plugin.json) and `.github/scripts` 297 passed; stdlib_only: 38 shipped .py files, third-party imports none.

## Validator comparison (for 71-REPLAY.md)

`claude plugin validate --profile directory [--json]` (Claude Code 2.1.333) on `git archive` exports:

| Revision | success | hosts declared | named hosts | directory findings |
|---|---|---|---|---|
| v2.15 (plugin folder export) | false | false | [] | README_MISSING (error, blocking), ICON_MISSING (warning) |
| v2.15 (full-tree export) | false | false | [] | README_MISSING, ICON_MISSING |
| HEAD 39ab6905 (plugin folder export) | true | true | api.github.com (declared) | none |
| HEAD (full-tree export) | true | true | api.github.com (declared) | none |

v2.15 plain output also prints "Hosts not declared: list what these parts reach under \"network.hosts\" in plugin.json"; HEAD prints "Hosts: api.github.com (declared)" and "✔ Validation passed". Both forms print "Hosts not read for: hooks (1), commands (2)" (informational: process-type parts are not inspected).

## Deviations from Plan

- **[Expectation mismatch — owner ruled] v2.15 validator `success` is false, not true.** The only blocking finding is README_MISSING: 2.15.0 shipped no README inside the plugin folder, and the root README is not counted even on a full-tree export. Phase 70 (70-08) added the standalone plugin README that fixes it. The D-10 reproduction holds (ICON_MISSING present and hosts undeclared on 2.15.0; both gone on HEAD). The plan said any other result is a stop; asked the owner, who chose "Record and continue".
- **[Design] `make_png` pads with an ancillary `zzPd` chunk** to hit exact byte sizes for the 2 MB boundary, since `png_problems` reads only the header.

**Total deviations:** 2. **Impact:** none on the shipped tree.

## Issues Encountered

None.

## Next

Ready for 71-06 (release labelling, known limits, candidate commit C, push and green CI).

## Self-Check: PASSED

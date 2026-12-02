# Phase 71 release candidate
candidate: 6a50a02ba0534d29130dfa617a79a1d50e5e27e0
parent: 05fd394f7f32aca97c8194dd969e0aecd583fb0c
version: 2.16.0
plugins/vibe-check tree: d3489e922b221c1b2e90b44cee6d24658ba31659
suite_on_edited_tree: 5635 passed, 0 failed, 3 skipped (pytest -q -p no:cacheprovider -rs plugins/vibe-check/scripts .github/scripts docs/design/lean-v2.15/tools, repo root, macOS)
ci: https://github.com/thejuran/vibe-check/actions/runs/46807035300 — offline (3.11) success, offline (3.14) success

Later gates read C from the `candidate:` line above (`sed -n 's/^candidate: //p'`). After C only `.planning` files may change.

## C

`git show --stat --format=%H%n%s 6a50a02ba0534d29130dfa617a79a1d50e5e27e0`:

```
6a50a02ba0534d29130dfa617a79a1d50e5e27e0
docs(71-06): README for release 2.16.0 with known limits (D-16)

 README.md                                          |  21 +++-
 .../scripts/test_helper_invocation_safe.py         |   2 +-
 plugins/vibe-check/scripts/test_public_claims.py   |  37 +++++-
 plugins/vibe-check/scripts/test_readme_setup.py    | 128 ++++++++++++++++++++-
 .../vibe-check/scripts/test_scope_bind_prose.py    |   2 +-
 5 files changed, 179 insertions(+), 11 deletions(-)
```

Local suite on the edited tree (before the commit that is C): `5635 passed, 3 skipped, 2 warnings, 10396 subtests passed in 1125.64s (0:18:45)`. The 3 skips are the recorded macOS non-UTF-8-folder skips:
- test_closeout_fresh.py:1630, test_closeout_fresh.py:1638, test_scope_trust.py:1204 — "this filesystem refuses a non-UTF-8 folder name (OSError)"

CI run 46807035300 on head C:

| Job | Python | Offline suite | Skip guard |
|---|---|---|---|
| offline (3.11) | 3.11.18 | 5631 passed, 2 skipped, 5 deselected, 2 warnings, 10415 subtests passed in 687.03s | skipped set matches the recorded 2 for Python 3.11 |
| offline (3.14) | 3.14.10 | 5631 passed, 2 skipped, 5 deselected, 2 warnings, 10415 subtests passed in 493.91s | skipped set matches the recorded 2 for Python 3.14 |

## Dependabot (before the bump)

Run 2026-12-01 in the main checkout before C was committed (HEAD `05fd394f7f32aca97c8194dd969e0aecd583fb0c`; plugin.json was already 2.16.0 from 71-05).

| Command | Exit | Output |
|---|---|---|
| `gh api repos/thejuran/vibe-check/dependabot/alerts` | 1 | `{"message":"Dependabot alerts are disabled for this repository.", … "status":"403"}` / `gh: Dependabot alerts are disabled for this repository. (HTTP 403)` (the CLI also notes it lacks the `admin:repo_hook` scope) |
| `gh pr list --repo thejuran/vibe-check --author app/dependabot --state open` | 0 | (no output: no open Dependabot pull requests) |
| `python3 -I .github/scripts/stdlib_only.py plugins/vibe-check` | 0 | `38 shipped .py files; third-party imports: none` |

Dependabot is disabled for this repository; the shipped scripts use only Python's standard library; no setting was changed.

## Earlier candidates

(none)

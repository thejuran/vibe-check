---
phase: 71-release-gate-publication-readiness
reviewed: 2026-12-07T00:00:00Z
depth: deep
scope: fix diff b8a09096..fc82a735 (71-09 guard fix, ruling L69-3-G; RED f44d26b5, fix fc82a735), excluding .planning
files_reviewed: 10
files_reviewed_list:
  - .github/scripts/test_stdlib_only.py
  - plugins/vibe-check/phases/review/05-state.md
  - plugins/vibe-check/phases/review/20-dispatch.md
  - plugins/vibe-check/phases/review/30-collect-score.md
  - plugins/vibe-check/phases/review/50-fix-loop.md
  - plugins/vibe-check/scripts/headblob.py
  - plugins/vibe-check/scripts/test_carry_state.py
  - plugins/vibe-check/scripts/test_headblob.py
  - plugins/vibe-check/scripts/test_helper_consumers.py
  - plugins/vibe-check/scripts/test_helper_invocation_safe.py
findings:
  critical: 0
  warning: 0
  info: 5
  total: 5
status: issues_found
---

# Phase 71: Code Review Report (fix round 6: headblob.py, ruling L69-3-G)

**Reviewed:** 2026-12-07
**Depth:** deep
**Files Reviewed:** 10
**Status:** issues_found (info only)

## Summary

I reviewed the fix against 71-GUARD-FIX.md and the L69-3-G ruling. I read `headblob.py` and the `finalize_inputs.py` primitives it imports (`_git`, `_ok`, `_toplevel`, `_guard_command_accepts`, `_up_to_top`, `_pathspec_for_blob`), plus `guard.main`/`guard.contained`. I also read the four site diffs, the new test file and the lock updates.

**No critical or warning findings. The fix does what the ruling asks.**

- **Validation runs before any read.**
  - `read_one` calls `_valid` first. `_valid` runs the shape check (PATH_RE, then no empty, `.` or `..` part) before it asks for the repo root.
  - The guard runs in-process on that root.
  - `rev-parse HEAD:<name>` and the two `diff --quiet` calls come only after `_valid` returns True.
  - Every git call is an argv list with no shell and a timeout, and a name only ever follows `HEAD:` or `--`.
- **The helper fails closed in every git state I tried.**
  - Outside a repo, `--show-toplevel` fails, so the root is `""`. `guard.contained` refuses an empty root, so every name comes back `valid: false`.
  - Unborn HEAD or a deleted file: blob null.
  - `--show-prefix` fails: the name is valid but has no reads.
  - Any exception escaping `head_blob_map`: exit 4 with nothing on stdout.
  - A missing or broken sibling module: an ImportError with exit 1 and nothing on stdout.
- **Symlinks:** `guard.contained` uses `realpath`, so a committed symlink that points out of the repo is refused. Inside HEAD, git looks paths up in the tree and does not follow symlinks.
- **Non-UTF-8 and odd names:** a JSON string with a lone surrogate, or any character outside `[A-Za-z0-9._/-]`, fails PATH_RE. `json.dumps` escapes every key on stdout. The one exception is a trailing newline (IN-01).
- **`-x` and other dash names:** `-x` is refused by guard's argparse (exit 2). `-1` and `-` get through argparse as values, but git only ever sees them as `HEAD:-1` or after `--`, so nothing is injected.
- **The four fences** are one text (locked by `test_the_four_fences_are_one_text`). Each is `if HEAD_BLOBS=$(python3 -E -s "$VC_ROOT/scripts/headblob.py" --paths-file "<paths-file>") && [ -n "$HEAD_BLOBS" ]; then … else printf 'HEAD_BLOBS={}\n'; …`.
  - A missing helper, an empty `$VC_ROOT` (giving `/scripts/headblob.py`), an empty or blank helper, a non-zero exit and empty output all take the `{}` arm.
  - The fence contains no git command, so no read can run when the helper is absent.
  - Quoting is correct under bash and zsh. `printf '%s'` keeps a `%` inside the output from being read as a format.
  - The `mktemp` + Write-tool list file follows the house pattern already used in 90-finalize.md and 50-fix-loop.md.
  - A missing list file gives exit 3, so the fence takes the fallback.
- **`python3 -E -s` is on every new call.**
- **Stdlib only:** the stdlib gate counts 39 files with no third-party imports. The tests pin the gate's real-tree count, which is now 39.
- **Spec mapping:**
  - 50-fix-loop maps `blob` (omitted when null) and `clean` as the spec says.
  - 20-dispatch takes all three of its reads from one step-1 call. That call covers leads, members and the `recheck_settled` fingerprint paths.
  - 30-collect-score's single call covers the `applied` files, `snapshot_blob` files, `test_paths` and fingerprint paths.
- **Tests:** `pytest -q -p no:cacheprovider` on `test_headblob.py`, `test_helper_invocation_safe.py`, `test_finalize_parity_grid.py`, `test_helper_consumers.py` and `test_carry_state.py` → 364 passed, 2631 subtests passed.
- **Mutation checks on a scratch copy** (the shipped files were not touched):

| Mutant | Result |
|---|---|
| `clean` computed with `or` instead of `and` | killed by ValidPath |
| subfolder lift dropped (`spec = name`) | killed by SubfolderParity |
| absolute names exempted from the shape check | **survives** (IN-05) |

  The file's own three mutants are also meaningful: reads before validating, skips the guard, and skips the shape check.

**Convention check:** no findings.

## Info

### IN-01: The PATH_RE check accepts a name ending in a newline, so the helper reports it `valid: true`

**File:** `plugins/vibe-check/scripts/headblob.py:86` (`PATH_RE.match`, pattern from `fixcommit.py:101`)
**Issue:**
- `^[A-Za-z0-9._/-]+$` used with `re.match` lets `$` match just before a final `\n`, so `"src/a.py\n"` passes the check.
- The shape check then splits the name into `["src", "a.py\n"]`, which it accepts, and guard reports it contained.
- **Reproduced:** in a scratch repo with a committed file literally named `src/nl⏎`, the list `["src/nl\n"]` printed `{"valid": true, "blob": "b680…", "clean": true, "head_blob": "b680…"}`.

**Why it is only info:**
- Git receives the name only as an argv element, so nothing is injected.
- `finalize_inputs._head_blobs` has the same behaviour, so the parity is intact.

**Why it still matters:**
- `valid: true` is now the authority 20-dispatch.md uses to let the model compose `git log -1 --format=%H "<anchor>..HEAD" -- "<file>"` for `fix_commit`.
- The 50-fix-loop prose promises the check means "no spaces, quotes or shell metacharacters", and a newline is a command separator.

**Fix:** In `_shape_ok`, use `PATH_RE.fullmatch(name)`, or add `if "\n" in name: return False`. Add `"a.py\n"` to `NO_GIT_NAMES`. `finalize_inputs` can stay as it is, since its parity grid does not include such a name.

### IN-02: The "never a traceback, stdout empty on every non-zero exit" contract does not hold on Python 3.9 or for `-h`

**File:** `plugins/vibe-check/scripts/headblob.py:157-161, 171-174`
**Issue:**
- **Deep nesting on Python 3.9:** `load_names` catches `OSError`, `ValueError` and `UnicodeError`. A balanced, deeply nested list such as `"["*100000 + "]"*100000` makes the 3.9 json decoder raise `RecursionError`. That escapes as a traceback with exit 1. Python 3.9 is macOS's `/usr/bin/python3`.
  - Reproduced on 3.9.6. On 3.14 the same file gives exit 3.
- **`-h`:** returns `EXIT_OK` with argparse's help text on stdout. A fence would then print `HEAD_BLOBS=usage: …`.
- **Usage errors:** these write two stderr lines, not the one the docstring promises.

Every one of these still fails closed: a non-zero exit takes the fence fallback, and a non-JSON value counts as invalid under the prose. None of them is reachable from the fixed fence text. But the spec says "Never raises a traceback to the caller for bad input", and the docstring states the contract without exceptions.
**Fix:** Add `RecursionError` to the `except` in `load_names`. Build the parser with `add_help=False`, or treat `exc.code == 0` as `EXIT_USAGE`. Correct the docstring's one-line stderr claim for usage errors.

### IN-03: 30-collect-score.md says the collect-time read is "below" when it is above

**File:** `plugins/vibe-check/phases/review/30-collect-score.md:48, 49`
**Issue:**
- The "Previous-pass fix verdicts" and "Collect-time blobs (`head_blobs`)" bullets both point at "the collect-time HEAD read **below**".
- That read is the bullet at line 34, before both of them.
- A model reading in order may look for a second read further down. When it finds none, the prose leaves it unclear whether the line-34 output is the one to use or whether it should run another read. The fail-closed fallback limits the damage. Note the line-34 bullet itself correctly says "the two bullets below".

**Fix:** Change "below" to "above" in both bullets, or say "the collect-time HEAD read (the bullet before)".

### IN-04: The spec asks for `GIT_LITERAL_PATHSPECS` "as there", but neither helper sets it

**File:** `plugins/vibe-check/scripts/finalize_inputs.py:120` (docstring), `:179-189` (`_git`); `headblob.py` reuses that `_git`
**Issue:**
- `finalize_inputs.py`'s docstring says pathspec magic "is not used: `GIT_LITERAL_PATHSPECS` turns it off".
- `_git` never sets that variable, and nothing else in the plugin does either (checked with grep).
- 71-GUARD-FIX.md step 1 asks for "`GIT_LITERAL_PATHSPECS` as there", so the helper inherits a claim that is not true.

There is no exploit today:
- PATH_RE leaves out `:`, so magic (`:/`, `:(glob)`) cannot be written.
- It also leaves out `*`, `?`, `[` and `\`, so no glob can be written either.
- Each pathspec is therefore literal in practice.

**Fix:** Either set `env={**os.environ, "GIT_LITERAL_PATHSPECS": "1"}` in `headblob`'s own git calls, or correct the `finalize_inputs.py` docstring to say PATH_RE is what rules magic out. Correcting the docstring leaves finalize's behaviour and its parity grid unchanged.

### IN-05: The rule that absolute names run no git has no test, so a mutant that lets them through survives

**File:** `plugins/vibe-check/scripts/test_headblob.py:216-221`
**Issue:**
- The helper's docstring says `/abs.py` is refused by the shape check (check 2) without running git.
- `NO_GIT_NAMES` contains `a b.py`, `$(touch X).py` and `src/../a.py`, but no absolute path. The only absolute name in the test is outside the repo, so guard refuses it anyway.
- **Mutant tried:** `name.startswith(("./", "../", "/"))` → `return True` in `_shape_ok`. `RejectedNames` still passes (2 passed).
- With that mutant, an absolute path *inside* the repo reaches `git rev-parse HEAD:/…/src/a.py`. Git fails that call, so nothing is read, but the documented "no git for it" rule is not enforced by any test.

**Fix:** Add an absolute in-repo name such as `os.path.join(repo, "src/a.py")` to the rejected list. Then either add it to `NO_GIT_NAMES` or assert that no git argv names it.

## Set aside (needs ruling)

### SA-01: Two prose-composed git reads on a file name from the reviewed diff remain outside the helper

**Where:**
- `plugins/vibe-check/phases/review/20-dispatch.md:110` (`fix_commit`: `git log -1 --format=%H "<anchor>..HEAD" -- "<file>"`). Since this fix it is gated on the helper having printed `"valid": true`.
- `plugins/vibe-check/phases/shared/90-finalize.md:293` (the best-effort fix-commit lookup). It still has the prose guard `if [ -f "$GUARD_PY" ]; then python3 -E -s "$GUARD_PY" … --path "<file>"; … fi` followed by `git log -L "<line>,<line>:<file>"`.

**Why excluded:**
- 71-GUARD-FIX.md and the L69-3-G ruling cover only "the three Git reads" (the HEAD blob plus the two cleanliness checks).
- The spec explicitly puts 90-finalize.md out of scope, because Close out runs the three reads inside `finalize_inputs.py`.
- Neither call is one of those three reads.

**Effect if left as is:**
- Both have the same shape the model got wrong in R1: the model decides from prose whether a git read may run on an attacker-authored name.
- At 20-dispatch the gate is now the helper's printed output. That is harder to collapse into one call. If the helper is missing, `valid: true` is never printed, so the instruction keeps the read from running.
- At 90-finalize the gate is still a prose guard command, as in R1. In Close out, the model could again compose the guard and the `git log -L` in one call without honouring the exit code.
- Either read is read-only, the name has passed PATH_RE, and the `<file>` is quoted, so the harm is the same kind L69-3-G ruled unacceptable (validation not enforced before a read), not code execution.
- An R2 Close out with a critical `fixed_since_last` entry would exercise the 90-finalize line under the L69-3 criterion.

**Needs:** a ruling from the owner. Either bring these two lookups into scope (move them behind a helper in the same way), or accept them as they are for 2.16.0 and record that.

---

_Reviewed: 2026-12-07_
_Reviewer: Claude (bm-code-reviewer)_
_Depth: deep_

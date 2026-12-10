# 71 guard fix — file-name check and HEAD-blob reads behind one helper (ruling L69-3-G)

Owner ruling (71-LIVE-PLAN.md `### L69-3-G`, 2026-12-06), verbatim: "Fix now. The missing guard allowed the reads to proceed, so this violates the required behavior even though the observed reads caused no harm. Put filename validation and the three Git reads behind one helper invocation. Validation must succeed before any read; a missing helper must run none. Test missing-helper and rejected-name cases, plus the valid path."

## What went wrong (live, R1 L66-2 retry, candidate b8a09096)

The model composed, for 20-dispatch.md's `snapshot_blob` ("read NOW the way Phase 0.5 reads `head_blob`"):

```
GUARD_PY=…/scripts/guard.py
python3 -E -s "$GUARD_PY" --root "$(git rev-parse --show-toplevel)" --path "src/store.py"; echo guard=$?
git rev-parse "HEAD:src/store.py"; git diff --quiet HEAD -- src/store.py; echo unstaged_clean=$?; git diff --cached --quiet -- src/store.py; echo staged_clean=$?
```

No `[ -f "$GUARD_PY" ]`, and the git reads run in the same call whatever the guard returned. Replayed with guard.py removed: `guard=2`, then all three git reads ran on the path. The prose (05-state.md:132) says a rejected path is never passed to git, but leaves the composition to the model.

## The shared step (all four sites define the same read)

| Site | What it binds | Rule today |
|---|---|---|
| `phases/review/05-state.md` (`$FIX_VERDICTS_PREV`, `head_blob`) | `head_blob`: `git rev-parse "HEAD:<file>"`, null when validation fails, rev-parse fails, unstaged edits or staged edits | defines it (prose guard command at :132) |
| `phases/review/20-dispatch.md` (`snapshot_blob`) | the record's file blob | "read NOW the way Phase 0.5 reads `head_blob`" |
| `phases/review/30-collect-score.md` (`head_blobs`) | `{<file>: <blob|null>}` for recheck files, `test_paths`, `recheck_settled` fingerprint paths | "with the same path validation and the same two cleanliness checks as Phase 0.5 (`null` when any fails)" |
| `phases/review/50-fix-loop.md` (`$PRE_BLOBS`, `$PRE_CLEAN`, `$POST_BLOBS`, `$POST_CLEAN`) | blob (omitted when invalid or rev-parse fails) and clean flag (false when invalid) | own prose guard command at :263 |

Both `/review` and `/deep-review` read these four files. Out of scope (no three-git-read step): `00-scope.md`, `00-scope-all.md`, `agents/fix.md`, `agents/codex-adversarial.md`, `phases/deep-review/01d-coverage.md`, `phases/shared/90-finalize.md` (Close out already runs this step inside `finalize_inputs.py`).

## The fix

1. **New helper `scripts/headblob.py`** (stdlib only; name may change if a better one fits the repo's naming). It reads a JSON list of file names from a file (`--paths-file <path>`; the model writes that file with the Write tool, never with echo/printf, so no reviewed-diff text reaches a shell command line) and the repo from its cwd. For each distinct name, in order:
   - validate FIRST, exactly as `finalize_inputs.py` does: `PATH_RE` (from fixcommit) and the guard command run in-process (`guard.main`, as `finalize_inputs._guard_command_accepts`). Reuse finalize_inputs' primitives (`_git`, `_toplevel`, `_guard_command_accepts`, `_up_to_top`, `_pathspec_for_blob`) by import; do not change finalize_inputs.py's behaviour (its parity grid must stay green).
   - only for a valid name: `git rev-parse HEAD:<name>`, then the two `diff --quiet` checks with the same pathspec rule as finalize_inputs (argv lists, no shell, `GIT_LITERAL_PATHSPECS` as there, timeout).
   - print one JSON object: `{"<name>": {"valid": bool, "blob": "<sha>"|null, "clean": bool, "head_blob": "<sha>"|null}}`. invalid → `valid:false, blob:null, clean:false, head_blob:null`, and NO git call for it. `head_blob` = blob when valid, rev-parse succeeded and both checks exit 0; else null. `clean` = both checks exit 0 (false when invalid or when rev-parse failed).
   - exit 0 for a readable, well-formed list (a list of strings); non-zero with nothing on stdout for an unreadable/malformed list. Never raises a traceback to the caller for bad input.
2. **Prose:** each of the four sites calls the helper in one Bash fence, with the Phase 69 shape: `python3 -E -s "$VC_ROOT/scripts/headblob.py" --paths-file "<file>"` plus a same-call fallback when the helper is missing or empty (follow the house pattern for `"$VC_ROOT/scripts/…"` calls). On a non-zero exit, empty output or unparseable output, EVERY name is treated as invalid (null blob, not clean) — fail closed, and no git command runs (the reads live only inside the helper). 05-state.md defines the step once; 20-dispatch.md and 30-collect-score.md keep pointing at it but name the helper; 50-fix-loop.md maps `$PRE_BLOBS`/`$POST_BLOBS` to `blob` (omit when null), `$PRE_CLEAN`/`$POST_CLEAN` to `clean`. Remove the prose-composed guard command from 05-state.md and 50-fix-loop.md and every instruction there to run `git rev-parse "HEAD:<file>"` / the two `git diff --quiet` checks by hand. Keep every other rule at those sites (what is selected, what null means downstream) word for word where possible.
3. **Locks** (`test_helper_invocation_safe.py` and others that pin counts/prose calls/differences from 2.15.0): update pinned counts and `EXPECTED_PROSE_CALLS` (05-state.md and 50-fix-loop.md lose their `$GUARD_PY` prose call), list the new invocation as an intended difference where the differential lists require it, and add a prose lock that the four sites no longer tell the model to run the three git reads itself and each names the helper. Old-side (2.15.0) reproductions stay as they are.

## Tests the ruling requires (RED first, then the fix)

- valid path: clean committed file → blob = `git rev-parse HEAD:<f>`, clean true, head_blob = blob; unstaged edit → clean false, head_blob null, blob still set; staged edit → same; file absent at HEAD → blob null, head_blob null.
- rejected names: at least `a b.py`, `$(touch X).py`, `-x`, `../outside.py` (escapes the repo), `src/../a.py`, an absolute path outside the repo → valid false, all null, and **no git command run for that name** — prove it with a recording `git` shim first on PATH (it logs argv to a file and execs the real git), not by output alone.
- missing helper: the exact fence text from each of the four instruction files, extracted from the working tree and run under bash and zsh with `headblob.py` removed (and once with an empty `$VC_ROOT`): no git command runs (same recording shim), and the fence's fallback leaves every name null / not clean.
- malformed/unreadable paths file → non-zero, empty stdout.
- mutation checks: a mutant helper that reads before validating, and a mutant that skips the guard, each trip a test.
- cwd in a subfolder: same answers as finalize_inputs for the same names (reuse its pathspec rule; one test comparing with `finalize_inputs.head_blobs` on a fix-verdict state is enough).

## Done when

- New tests RED before the fix commit, GREEN after; `pytest -q -p no:cacheprovider plugins/vibe-check/scripts/test_helper_invocation_safe.py plugins/vibe-check/scripts/test_finalize_parity_grid.py` and the new test file pass; the stdlib gate counts one more shipped file (`39 shipped .py files; third-party imports: none`).
- Commits: `test(71-09): …` (RED) then `fix(71-09): …`, each with the repo's Co-Authored-By line. `.planning` is not touched by the implementer.

# Phase 4.5 — Persist pass state

> **Lazy-loaded.** Read from the command spine (`commands/review.md` or `commands/deep-review.md`) when Phase 4.5 is entered (every review, immediately after Phase 4).
> Announce on entry, after this Read: `✓ Phase 4.5 — Persist pass state`.

Use the stable_hash the script already computed — consume the `stable_hash` field `scripts/score.py` returned on each survivor finding in Phase 3, and do NOT recompute the sha256 by hand. `scripts/score.py` is the single writer of the scored fields (`orchestrator_score`/`band`/`status`/`stable_hash`/`attribution`), preserving single-writer (ROBUST-01); reintroducing a by-hand hash here would create a second writer and risk drift that silently breaks `medium_acknowledgments[stable_hash]` lookups. The pass-entry build below and the `findings: [...]` slot consume the script's enriched output unchanged — no field is renamed or dropped, so the finding shape stays byte-shape-identical (Finalize's band ∈ {critical,warning} reads and the `medium_acknowledgments[stable_hash]` lookup keep working). Each finding's `snapshot` and the pass-level `resolved` array are likewise script outputs, copied verbatim.

Build pass entry. **This is the pass-entry key set, stated ONCE** — Phase 4.5 is the single writer of the pass entry (W1). Its machine copy is `scripts/fixtures/future-schema.json`, which `scripts/state_shape.py --schema future` enforces: the nine keys below are all REQUIRED in every pass; `resolved` and `reviewed_tree` are the two OPTIONAL keys (`resolved` omitted ENTIRELY when score.py returned none — never written as `[]`; `reviewed_tree` omitted ENTIRELY when Phase 3 printed no value); the three `--all` keys are the only additions an `--all` run may make; no other key is allowed. Where this prose and that schema ever disagree, the schema wins.

````json
{
  "pass_number": $PASS_NUMBER,
  "head_sha": "<current HEAD>",
  "timestamp": "<UTC, second resolution: YYYY-MM-DDTHH:MM:SSZ>",
  "mode": "review",
  "diff_range": "<resolved range>",
  "agents_run": [<dispatched agents>],
  "findings": [...],
  "filtered": [...],
  // OPTIONAL — present ONLY when scripts/score.py returned a non-empty resolved array: "resolved": [...]
  // OPTIONAL — every route, present ONLY when Phase 3's worktree_snap.py call printed a non-empty `REVIEWED_TREE=`: "reviewed_tree": "<that printed literal>"
  "codex": {"status": "<joined|skipped|off>", "reason": <slug|null>, "verdict": <"approve"|"needs-attention"|null>, "findings": <int>}
  // --all ONLY (omit these three keys ENTIRELY in diff mode — diff-mode pass-entry shape is byte-unchanged):
  //   "cap_applied": $K_OR_NULL,        // K, or null on a Run-full run; $K_OR_NULL/$N are bound only inside the --all Phase 0.3 gate
  //   "chunk_total": $N,
  //   "capped_chunks": [<chunks K+1..N: per-chunk identity + file list, or null on a Run-full run>]
}
````

**Field values — the canonical form of every key whose value is not copied straight from Phase 3.**

| Key | Canonical value | Serialized as |
|---|---|---|
| `timestamp` | the write time in UTC, to the second | the string `YYYY-MM-DDTHH:MM:SSZ`, produced by `date -u +%Y-%m-%dT%H:%M:%SZ` — never fractional seconds, never a `+00:00` offset |
| `mode` | `review` for `/review`; `deep` for `/deep-review` | JSON string |
| `diff_range` | the range this pass reviewed. Default and GSD: the literal Phase 4's range-line fence printed after `DIFF_RANGE=` — the commit this pass started from, two dots, the current HEAD, both full ids (on a default pass 1 both are HEAD, because only uncommitted changes were reviewed); copy it, never compute or edit it. Range: the literal printed after `RANGE=` by 00-scope.md, copied unchanged. PR: `pr:` followed by the literal printed after `PR_REF=`. `--all`: the string `--all`. Nothing reads this value back to decide what the next pass reviews | JSON string |
| `findings` | `scripts/score.py`'s returned `findings` array, unchanged | JSON array |
| `filtered` | `scripts/score.py`'s returned `filtered` array (`{file,line,title,reason}` each), unchanged — `[]` when nothing was filtered | JSON array |
| `resolved` | `scripts/score.py`'s returned `resolved` array, unchanged — omitted when the script returned none | JSON array |
| `reviewed_tree` | the literal Phase 3 printed after `REVIEWED_TREE=` (`scripts/worktree_snap.py collect`, 30-collect-score.md) — what this pass reviewed: the working tree's tree (default, GSD, `--all`), the range's end commit (range) or the PR's head commit (PR); the next pass diffs against it so an owner decision reopens only when code next to it changed since (999.28). Copy the printed value; never compute or edit it. Omitted when the printed value was empty | JSON string (40 or 64 lowercase hex) |
| `codex.status` | `joined` — Codex ran and its translated response joined the agent-response set at Phase 3 entry (a zero-finding `approve` counts as joined); `skipped` — Codex was in play but did not join (a `scripts/codex_gate.py` skip, or the collection-time `timeout`); `off` — Codex was not in play: `/review` never runs it, and `/deep-review` with `$CONFIG_CODEX` resolved to `off` | JSON string, exactly one of the three |
| `codex.reason` | `skipped` → the slug that decided the skip, one of `scripts/codex_gate.py`'s `SLUGS` (`not-installed`, `unauthenticated`, `unavailable`, `whole-repo-non-representable`, `phase-diff-has-uncommitted-tail`, `range-not-identical`, `head-not-at-target`, `no-timeout-binary`, `focus-unreadable`, `timeout`); `joined` / `off` → null | a lowercase hyphenated slug string, or `null` — never free text |
| `codex.verdict` | `joined` → Codex's own `verdict` (`approve` or `needs-attention`); `skipped` / `off` → null | JSON string or `null` |
| `codex.findings` | `joined` → the number of translated Codex findings that joined at Phase 3 entry (before scoring; `0` on `approve`); `skipped` / `off` → `0` | JSON integer — never a string, never `null` |

Each finding in `findings` carries the script's `snapshot` object and may carry `kept_open`; copy both unchanged (`snapshot` is the Phase-47 "unchanged since pass N" input; `kept_open` marks a carried row this pass's filters dropped from scoring but which stays an open obligation — D-02).

The `codex` record has exactly these four keys and no others. A `/review` pass therefore always writes `"codex": {"status": "off", "reason": null, "verdict": null, "findings": 0}`. Nothing else goes into the pass entry — no notes, no counters, no extra flags; anything worth saying about the run belongs in the chat transcript.

If `$ALL_MODE` is set, **Read $VC_ROOT/phases/review/45-persist-all.md** with the Read tool before continuing — it adds the capped-run facts to THIS pass entry. On a plain diff review, do not read it.

**New state file.** If the state file does not exist yet, create it with this exact root, then append the pass entry to its `passes` array. Both root keys are REQUIRED by `scripts/fixtures/future-schema.json` (`root_required`). The fresh root is exactly these two keys; the owner key `target` is added afterwards by the owner-stamp fence below, never by hand:

````json
{
  "medium_acknowledgments": {},
  "passes": []
}
````

`medium_acknowledgments` is a JSON object (never an array, never omitted), keyed by a finding's `stable_hash` — a legacy family that Finalize only reads (`phases/shared/90-finalize.md`; owner decisions now go to root `decisions`). A fresh state starts it as the empty object `{}`.

The root may LATER gain `decisions` (written only by Finalize and by the fix-loop card via `carry_state.py record-decisions`), `fix_verdicts` (written only by Phase 5 via `carry_state.py record-fix-verdicts`) and `target` (`{kind, value}`: the review that owns this saved progress), written ONLY by `scope_bind.py target-stamp`, the only write path for the root `target` key. Phase 4.5's own write never creates, copies into, or edits any of the three — a fresh root is exactly the two keys above (the schema's `root_required`).

**Existing state file.** Keep every root key it already has, unchanged — never drop, rename, or reset `medium_acknowledgments`, `decisions`, `fix_verdicts` or `target`. If an older file lacks `medium_acknowledgments`, add it as `{}`.

Append to `state.passes`, write to state file. Create parent dirs as needed (`.turingmind/state/format-53/`, and `by-mode/all/` under it for `--all`).

Then, on every route (default, PR, range, GSD phase and `--all`), run in its own Bash call:

```bash
case "<kind>" in default) TV=$(git branch --show-current) ;; *) TV="<value>" ;; esac
python3 -E -s "$VC_ROOT/scripts/scope_bind.py" target-stamp --state "$STATE_FILE" --kind "<kind>" --value "$TV" || exit 1
```

Run it after the state write, never before it. `"$STATE_FILE"` is the literal printed after `STATE_FILE=` by Phase 0.5; `<kind>` and `<value>` are the same fixed word and printed literal the Phase 0.5 owner check used: `<kind>` is `default` (no scope argument), `pr`, `range`, `gsd` or `all`; `<value>` is, for a PR, the literal printed after `PR_TARGET=` (never the `PR_REF=` literal); for a range, the literal printed after `RANGE=`; for a GSD phase, the phase id the key fence used; for `--all`, the literal printed after `NARROW=` (empty for the whole tree); for a default review, empty (the fence reads the exact branch name from git itself). Substitute all of them as written (a shell variable does not survive into a separate Bash call). The helper adds the owner to a state that has none (`TARGET_RECORD=written`), changes nothing when the same owner is already recorded (`TARGET_RECORD=unchanged`), and refuses when a different owner is present. On a non-zero exit print the fence's message as message text and STOP before Phase 5: a different owner at this point means the owner check was skipped. Do not write, edit or delete `target` by hand.

Then, on a default or GSD pass only, run in its own Bash call:

```bash
python3 -E -s "$VC_ROOT/scripts/scope_trust.py" record --root "$(git rev-parse --show-toplevel)" --state "$STATE_FILE" --mode "<default|gsd>" --expect "<head-sha>"
```

Run it only after a default or GSD pass, after the state write and never before it; never after a PR, range or `--all` pass. Those review one fixed range or the whole tree, not everything up to HEAD, and a PR or range pass shares the default route's state file, so recording it would let the next default pass skip commits nobody reviewed. `"$STATE_FILE"` is the literal printed after `STATE_FILE=` by Phase 0.5; `<default|gsd>` is the fixed word for this pass's route (`default` for a review with no scope argument, `gsd` for a GSD phase review); `<head-sha>` is the value this pass entry's `head_sha` holds, the full commit id after the two dots in the `DIFF_RANGE=` literal Phase 4 printed. Substitute all three as written (a shell variable does not survive into a separate Bash call). The helper copies the commit this pass just saved into a private copy inside the repository's git directory, which is how the next pass knows this machine reviewed up to that commit. It writes only when the state file's last `head_sha` is that commit and it is still HEAD, so a state write that did not land never vouches for an older commit, and it refuses any other route itself as well. It never fails the pass: it always exits 0, and `SCOPE_RECORD=not-written` only means the next pass will ask where to start. Do not write, edit or delete that private copy by hand. A fence that prints no `SCOPE_RECORD=` line at all (the helper did not run) means the same as `SCOPE_RECORD=not-written`.

Optional: snapshot this run for debugging:
```bash
RUN_DIR=".turingmind/reviews/$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$RUN_DIR"
# Write: diff.patch, agents-dispatched.txt, findings.json
```

Then prune: keep last 10 dirs under `.turingmind/reviews/`, delete older:
```bash
ls -t .turingmind/reviews/ 2>/dev/null | tail -n +11 | xargs -I {} rm -rf ".turingmind/reviews/{}"
```

**→ Proceed immediately to Phase 5 (Interactive fix loop). Do not stop here. State has been persisted; the user is still in the conversation waiting for the AskUserQuestion that Phase 5 dispatches. Skipping Phase 5 means the user has to manually invoke the command again to engage the fix workflow — that's a contract violation.**

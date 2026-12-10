# Phase 0.5 — Multi-pass state check

> **Lazy-loaded.** Read from the command spine (`commands/review.md` or `commands/deep-review.md`) when Phase 0.5 is entered (every mode, after Phase 0).
> Announce on entry, after this Read: `✓ Phase 0.5 — Multi-pass state check`.

State file path. Bind the resolved path to ONE canonical variable, `$STATE_FILE`, so every downstream consumer (Phase 4.5 persist, Finalize read/archive) reads the SAME handle regardless of mode — Finalize must NOT re-derive a path:
- GSD phase mode: `.turingmind/state/format-53/<$PHASE_ID>.json` where `$PHASE_ID` is the **full resolved directory name** from Phase 0 (e.g. `02-real-data-path`, NOT `02`). Use the resolved name verbatim — do NOT abbreviate to the prefix the user typed. Abbreviating means a second invocation looking for `02-real-data-path.json` won't find a state written as `02.json`, and carry-forward silently restarts from pass 1. Bind:
  ```bash
  [ -n "${PHASE_ID}" ] || { echo "Review halted — the phase id is empty; nothing was scored." >&2; exit 1; }
  LEGACY_STATE_FILE=".turingmind/state/${PHASE_ID}.json"
  STATE_FILE=".turingmind/state/format-53/${PHASE_ID}.json"
  case "$LEGACY_STATE_FILE$STATE_FILE" in *[\$\`\"\\$'\n\r']*) echo "Review halted — the state-file name (repo folder, branch or phase) holds \$, \`, \", \\ or a line break; nothing was scored." >&2; exit 1;; esac
  printf 'LEGACY_STATE_FILE=%s\n' "$LEGACY_STATE_FILE"
  printf 'STATE_FILE=%s\n' "$STATE_FILE"
  ```
  `${PHASE_ID}` is the literal printed after `PHASE_ID=` by `00-scope.md` — substitute it; a shell variable does not survive into a separate Bash call. An empty id stops the review here; same-named or ambiguous phases are refused at lookup (Phase 0), so a GSD state file is bound to one uniquely resolved folder name.
  `$LEGACY_STATE_FILE` is the shipped key, used ONLY by the forward migration (below), which copies it forward and then archives it.
  - ✓ Correct: `.turingmind/state/format-53/02-real-data-path.json`, `.turingmind/state/format-53/31-cache-invalidation-renderer-config-epoch-and-awaited-purge-a.json`
  - 🚫 Wrong: `.turingmind/state/format-53/02.json`, `.turingmind/state/format-53/31.json`
- Other modes (no args / PR / range): `.turingmind/state/format-53/<repo>-<branch-slug>.json`, where `<branch-slug>` is the current branch with every `/` replaced by `-`. **The slug step is MANDATORY (Fable A9/B1):** branch names legally contain `/` (`feat/x`, `release/1.2`), and interpolating the raw name (the old form) produced a SLASHED path — not "a FLAT filename directly under `.turingmind/state/`" — which (a) broke the flat-vs-`by-mode/` disjointness guarantee below (counter-example: repo `by`, branch `mode/all/<12hex>` collided byte-for-byte with the reserved `--all` key grammar), (b) ENOENT'd on write since Phase 0.7 only creates `.turingmind/state/` itself, and (c) diverged from the dash-named files actually on disk, silently restarting carry-forward from pass 1. Bind:
  ```bash
  BRANCH_SLUG=$(git branch --show-current | tr '/' '-')
  LEGACY_STATE_FILE=".turingmind/state/$(git rev-parse --show-toplevel | xargs basename)-${BRANCH_SLUG}.json"
  STATE_FILE=".turingmind/state/format-53/$(git rev-parse --show-toplevel | xargs basename)-${BRANCH_SLUG}.json"
  case "$LEGACY_STATE_FILE$STATE_FILE" in *[\$\`\"\\$'\n\r']*) echo "Review halted — the state-file name (repo folder, branch or phase) holds \$, \`, \", \\ or a line break; nothing was scored." >&2; exit 1;; esac
  printf 'LEGACY_STATE_FILE=%s\n' "$LEGACY_STATE_FILE"
  printf 'STATE_FILE=%s\n' "$STATE_FILE"
  ```

**Why `format-53/`.** Phase-53 state carries the needs-verification band and marker. A shipped 2.11.x plugin's resolver builds only a flat `<key>.json` or `by-mode/all/<12hex>.json` directly under `.turingmind/state/`, so it can never read or write anything under `format-53/` (structurally, like `by-mode/`): an older plugin's ordinary review cannot rescore an undecided item away, and an older finalize cannot approve over it. `scripts/statepath.py` (`current_path`) is the one rule; these two bindings are its transcription for the non-`--all` modes.

If `$ALL_MODE` is set, **Read $VC_ROOT/phases/review/05-state-all.md** with the Read tool before continuing — in `--all` mode it REPLACES the state-key resolution above with the reserved-subdirectory key and forces a fresh snapshot. On a plain diff review, do not read it.

**Forward migration (non-`--all` modes only).** In this and every later fence of this file, `"$LEGACY_STATE_FILE"` and `"$STATE_FILE"` are the literals printed after `LEGACY_STATE_FILE=` and `STATE_FILE=` above — substitute them; a shell variable does not survive into a separate Bash call. When `$ALL_MODE` is NOT set, run under bash before step 1:
```bash
if python3 -E -s "$VC_ROOT/scripts/review_archive.py" migrate --legacy "$LEGACY_STATE_FILE" --current "$STATE_FILE"; then
  :
else
  echo "Review stopped — the previous-format state could not be moved out of the old location (the line above says why). Both files are kept unchanged; re-run the review once the cause is fixed." >&2
  exit 1
fi
```
On a non-zero exit print the fence's message as message text and STOP the review: do not continue to step 1. Both files are kept unchanged, and re-running is safe.

What the helper does, in this order: when `$STATE_FILE` is absent, the old-location file is copied, the copy is verified byte for byte, and only then is the old file moved aside — under the no-clobber archive name `<key>.json.migrated-format-53` next to it (`-2`, `-3`, … when that name exists; a copy on filesystems without hard links). The old location is empty only after the archive exists. A 2.11.x plugin builds only the plain `<key>.json` name, so after a downgrade it can no longer resume this review or approve over it: it starts a fresh pass 1. The archive is the recoverable original (`fixtures/future-schema.json` `_rollback.phase53_nv_downgrade` says how to restore it). It prints one line when it migrated or archived something and nothing otherwise.
- A Phase-53 file always wins: when `$STATE_FILE` already exists it is never copied over; an old-location file found next to it (for example one a downgraded plugin wrote) is only archived. The one exception is a truncated copy left by an interrupted migration — a strict prefix of the old file, so it holds nothing the old file lacks — which is replaced by a verified copy.
- Once Finalize has archived a Phase-53 file for this key (`$STATE_FILE.archived-<date>` exists), the old-location file is never copied again (copying it would reopen a review that was closed); it is only archived.
- Any interruption is safe to retry: before the archive step the old file is still in place, and after it the archive holds its bytes.

After a copy, step 1 below sees "state file present" and the run continues as a carried review. The `--all` branch has no migration: every `--all` run is a fresh snapshot.

**Saved-progress owner check (every route; review and Close out runs).** Saved progress belongs to exactly one review: its kind (default, PR, range or GSD phase) plus the exact branch name, the pull request (its number in this repository, whether it was typed as a number or as this repository's web address), the range text as typed, or the phase folder name. The state filename alone does not tell them apart: `feat/a` and `feat-a`, or PR 12 and PR 13 on one branch, share one file. So after the forward migration above and before anything reads the state, run in its own Bash call, on every route and on `--finalize` runs too (in `--all` mode, `05-state-all.md` runs its own owner check instead of this one):
```bash
case "<kind>" in default) TV=$(git branch --show-current) ;; *) TV="<value>" ;; esac
python3 -E -s "$VC_ROOT/scripts/scope_bind.py" target-check --state "$STATE_FILE" --kind "<kind>" --value "$TV" --repo "$(git rev-parse --show-toplevel | xargs basename)" --finalize "<finalize-mode>" --command "<review|deep-review>" || exit 1
```
Every placeholder is a fixed word or a printed literal, substituted as written (a shell variable does not survive into a separate Bash call):
- `<kind>`: `default` (no scope argument), `pr`, `range` or `gsd`.
- `<value>`: for a PR, the literal printed after `PR_TARGET=` by 00-scope.md (the PR's identity: the number for this repository's PR however it was typed, or `<host>/<owner>/<repo>#<n>` for another repository's), never the `PR_REF=` literal; for a range, the literal printed after `RANGE=`; for a GSD phase, the same phase id substituted for `${PHASE_ID}` in the key fence above (the full resolved folder name); for a default review, leave it empty (the fence reads the exact branch name from git itself, so `feat/a` is never confused with `feat-a`).
- `<finalize-mode>`: the literal printed after `FINALIZE_MODE=` by Phase 0. Any other value (a placeholder left in place, for example) makes the helper refuse and the fence stop, so a Close out run is never treated as a review run by omission.
- `<review|deep-review>`: `review` when this run was invoked as `/review`, `deep-review` for `/deep-review`.
- `"$STATE_FILE"`: the literal printed after `STATE_FILE=` above.

What the check prints, and what to do:
- `TARGET=new`: there is no saved progress. Take step 1's "state file absent" branch.
- `TARGET=match` or `TARGET=adopt`: the saved progress belongs to this review (`adopt` is a GSD phase file saved before owners were recorded, whose identity the saved data proves). Take step 1's "state file present" branch; everything from there on is unchanged.
- `TARGET=set-aside`, with `SUPERSEDED=` and `NOTICE=`: the saved progress belonged to a different review. Print the text after `NOTICE=` to the user as message text; never substitute it into a command. The state file is no longer at its key, so take step 1's "state file absent" branch (pass 1).
- A non-zero exit: print the fence's message as message text and STOP. On a `--finalize` run this is the Close out refusal: do not read `90-finalize.md`, do not run `finalize_inputs.py`, write no report and archive nothing.

On a review run, a file that belongs to a different review is archived next to the state file under `<name>.superseded-<date>`; nothing is deleted. On a `--finalize` run nothing is archived or written: the run stops with a message that names the owner and both ways forward (close out the owner, or review this target, which archives that progress and starts at pass 1). Progress saved by an earlier version of vibe-check records no owner and is treated the same way, unless it is a GSD phase file whose identity the saved data proves. Never pick an owner by guessing.

1. If state file absent (also the branch to take after `TARGET=new` or `TARGET=set-aside`): pass 1, `$LAST_REVIEWED_SHA = null`. **Run Phase 0.6 (Resolve config) FIRST** (it is unconditional — the `$CONFIG_*` vars MUST be bound before any consumer), THEN proceed to Phase 0.7 (first-run setup will create `.turingmind/state/` if needed; Phase 4.5 creates `format-53/` parents), then to Phase 1. Skip the rest of Phase 0.5.

   If state file present (after `TARGET=match` or `TARGET=adopt`): skip Phase 0.7 (already initialized) and continue with step 2 below.

   **Phase 0.6 invariant (applies to EVERY Phase 0.5 exit).** Phase 0.6 (Resolve config) is unconditional and MUST run before ANY Phase 0.5 exit reaches Phase 0.7, Phase 1, or Phase 3 — so `$CONFIG_THRESHOLDS`/`$CONFIG_DISABLED`/`$CONFIG_TOP_MODEL`/`$CONFIG_MIN_CONFIDENCE`/`$CONFIG_IDIOM_FLOOR`/`$CONFIG_CODEX`/`$CONFIG_WARNINGS` are ALWAYS bound before any consumer (the Phase-2 Selection table, the Phase-3 score.py envelope, the Phase-4 config-health line, and `/deep-review`'s Phase-2c dispatch). This holds for the early-exit paths below (step 1's absent-state jump and step 5's carry-forward-only jump), NOT only the normal straight-through flow.

2. If present: parse it.
   - `$PASS_NUMBER = state.passes[-1].pass_number + 1`
   - `$LAST_REVIEWED_SHA` is the last pass's `head_sha`, bound ONLY through this fence:
     ```bash
     if [ "$FINALIZE_MODE" = "1" ]; then
       :  # Finalize reads the state file, not the diff; LAST_REVIEWED_SHA is never consumed on this run.
     else
       python3 -E -s "$VC_ROOT/scripts/scope_trust.py" check --root "$(git rev-parse --show-toplevel)" --state "$STATE_FILE"
       case $? in
         0|3) ;;
         *)
           echo "Review halted — the state file's last-pass head_sha is not a commit sha; nothing was scored. Set that pass's head_sha to the full 40-hex sha of the last reviewed commit (or restore the state file from git) and re-run; --finalize does not read this value and still works." >&2
           exit 1
           ;;
       esac
     fi
     ```
     A `FINALIZE_MODE=1` run skips this binding: substitute the literal Phase 0 printed after `FINALIZE_MODE=` for `"$FINALIZE_MODE"` (a shell variable does not survive into a separate Bash call); on `1` the fence binds nothing and prints no `LAST_REVIEWED_SHA=` line, because Finalize reads `$STATE_FILE`, not the diff, and never consumes this value; on `0`, or when the literal was not substituted, the helper validates `head_sha` before anything can reach a command. The helper first refuses anything that is not a 40- or 64-hex commit id, so a crafted value (for example one carrying `$(...)`) is refused before it can reach a command (60-REVIEW.md CR-01, unchanged); then it compares the saved commit with the private copy this machine wrote when it persisted the last pass. It prints one of two answers and the fence continues on both:
     - `LAST_REVIEWED_SHA=` with `SCOPE_BASIS=trusted` — the saved commit is the one this machine recorded: it is bound; continue with no prompt.
     - `SAVED_SHA=` with `SCOPE_STATUS=` (`no-record` or `mismatch`) — the saved starting point is unconfirmed and NOTHING is bound yet; see "Saved starting point unconfirmed" below.

     Any other exit halts the run. The halt names the way out: the owner sets the last pass's `head_sha` in `$STATE_FILE` to the full 40-hex sha of the last reviewed commit, or restores the file from git, and re-runs; a `--finalize` run is not affected. An edited `head_sha` is then unconfirmed (this machine never recorded it), so the next run asks the question below instead of trusting it. The value substituted for `<last-reviewed-sha>` in 30-collect-score.md, and the start of step 3's incremental range, is ONLY the literal printed after `LAST_REVIEWED_SHA=` by this fence (or by the confirm fence below) — never a value copied from the state JSON by hand; a shell variable does not survive into a separate Bash call, so carry the printed literal. Carry the printed `SCOPE_BASIS=` literal too (and, after a wider start, the printed `WIDER_LABEL=`): Phase 4's range line takes them as printed.
   - **Saved starting point unconfirmed (default and GSD modes; never on a `FINALIZE_MODE=1` run).** When the bind fence printed `SAVED_SHA=` and `SCOPE_STATUS=`, nothing is bound, and no reviewer may start until the owner chooses a starting point. PR and range modes never come here (see the paragraph before step 3). First work out the wider start and what the saved commit would skip:
     ```bash
     if ! python3 -E -s "$VC_ROOT/scripts/scope_trust.py" wider --root "$(git rev-parse --show-toplevel)" --mode "<default|gsd>" --saved "<saved-sha>" --phase-start "<phase-start-sha>"; then
       echo "Review halted — the wider starting point could not be worked out (the line above says why); nothing was scored." >&2
       exit 1
     fi
     ```
     Every placeholder is a printed literal, substituted as written: `<default|gsd>` is the mode of this run (`default` for a review with no arguments, `gsd` for a GSD phase); `<saved-sha>` is the literal printed after `SAVED_SHA=` by the bind fence; `<phase-start-sha>` is the literal printed after `PHASE_START=` by 00-scope.md, and an empty string in default mode or when it printed empty. In GSD mode an empty `PHASE_START=` is passed as an empty string and the helper then uses the branch point with the main branch; never substitute the current commit or any other commit for it. The fence prints `WIDER_START=`, `WIDER_LABEL=` (`branch-point`, `phase-start` or `none`), `WIDER_FILES=`, `SAVED_PRESENT=`, `SAVED_ON_BRANCH=`, `SKIP_COMMITS=` and `SKIP_FILES=`; every fact shown below comes from those lines. A non-zero exit halts the run.

     **Non-interactive stop — evaluated BEFORE any `AskUserQuestion`.** If `$TURINGMIND_NONINTERACTIVE` is set to a truthy value, print the saved commit (first 7 characters), the wider start and the skip counts (when `WIDER_LABEL=none`, print "No wider start exists" in place of the wider start and the counts), then print: "Non-interactive mode — the saved starting point of this review is unconfirmed and no one can be asked, so nothing was reviewed and no reviewer was started. To confirm it, run the review once interactively and choose a starting point (vibe-check then remembers it on this machine), or review an explicit range with `/vibe-check:review <commit>..HEAD`." and STOP: do not call `AskUserQuestion`, dispatch no agent, write no state, and never fall back to the wider start or to the saved commit on its own.

     **Ask the owner.** Otherwise ask ONE `AskUserQuestion` before any reviewer starts. Lead sentence, by the printed `SCOPE_STATUS=`:
     - `no-record`: "vibe-check cannot confirm where this review last stopped: this review started before vibe-check could confirm its starting point, or its saved state came from another machine, a fresh clone or the repository itself."
     - `mismatch`: "vibe-check cannot confirm where this review last stopped: the saved starting point is not the commit this machine recorded after your last review (the state file was edited, replaced or restored)."
     Then the facts from the wider fence. Always the saved commit (first 7 characters of `SAVED_SHA=`), and when `SAVED_PRESENT=0` that this commit is not in this copy of the repository. When `WIDER_LABEL` is `branch-point` or `phase-start`: when `SAVED_ON_BRANCH=1`, "starting there would skip {{SKIP_COMMITS}} commit(s) touching {{SKIP_FILES}} file(s)"; when `SAVED_PRESENT=1` and `SAVED_ON_BRANCH=0`, "the saved commit is not between {{wider label text}} and your current commit, so what it would skip cannot be stated". When `WIDER_LABEL=none`, say exactly "No wider start exists: there is no branch point with the main branch to review from (you are on the main branch, or no main branch was found), so vibe-check cannot count what the saved commit would skip." and name no wider start, no branch-point commit and no counts.
     Options, in this order and with these labels:
     - "Review from {{wider label text}} ({{first 7 of WIDER_START}}, {{WIDER_FILES}} files changed since)" — {{wider label text}} is "the branch point with the main branch" for `branch-point` and "the phase's first commit" for `phase-start`. There is no other label: a GSD phase with no start commit gets the branch point, and the current commit is never offered as a wider start.
     - "Use the saved commit anyway ({{first 7 of SAVED_SHA}})"
     - "Stop — review nothing"
     Drop the saved option when `SAVED_PRESENT=0`. When `WIDER_LABEL=none` the question offers only "Use the saved commit anyway" and "Stop — review nothing"; when the saved option is dropped too, ask nothing and stop with the stop text. Any other outcome — the question is dismissed, the answer is free text, or the question cannot be asked — is treated as Stop: nothing is bound, no fence runs and no paid reviewer starts. Stop text: "Stopped — nothing was reviewed and no state was written. To review a range you choose, run `/vibe-check:review <commit>..HEAD`." A stop leaves Phase 0's worktree snapshot temp directory behind (a known leftover; nothing here removes it).

     For the two answers that bind a starting point, run this fence (`<saved|wider>` is `saved` for "Use the saved commit anyway" and `wider` for "Review from …"; the other placeholders are the same literals as in the wider fence):
     ```bash
     if ! python3 -E -s "$VC_ROOT/scripts/scope_trust.py" confirm --root "$(git rev-parse --show-toplevel)" --state "$STATE_FILE" --choice "<saved|wider>" --saved "<saved-sha>" --mode "<default|gsd>" --phase-start "<phase-start-sha>"; then
       echo "Review halted — the starting point could not be bound (the line above says why); nothing was scored. Run the review again." >&2
       exit 1
     fi
     ```
     The `LAST_REVIEWED_SHA=` this fence prints is the bound base, used exactly like the bind fence's. Choosing the saved commit is remembered on this machine (the fence writes the private copy), so the next pass does not ask; the wider choice is remembered when this pass persists (Phase 4.5 records the commit it reviewed). The helper works out the wider start again itself and refuses when the saved commit changed since the question was asked. Carry the `SCOPE_BASIS=` literal the fence prints — `confirmed`, `widened`, or `chosen` when the start the owner picked does not reach further back than the saved commit — and, after the wider answer, the printed `WIDER_LABEL=`, exactly as printed: never write or infer "widened" by hand.
   - `$CARRYFORWARD = state.passes[-1].findings` filtered to status in `["new", "persisted", "needs-recheck"]`. **Do NOT add `"audit"` to this allowlist (impact-01):** the synthetic bare-`// vibe-ignore` "suppression" finding `score.py` emits carries `status: "audit"` precisely so it is EXCLUDED here — it is REGENERATED fresh each pass from the live window scan, so carrying it forward would double-count it and (with its empty `current_code`) mis-classify it as `needs-recheck`/`fixed-since-last`. Its absence from this allowlist is what makes it regenerated-not-carried; it still renders (the Suppression audit section selects by `category == "suppression"`, not status) and still passes the Phase 3/4 structural gates (which key on band/orchestrator_score/stable_hash, not status).
     A carried row carrying `kept_open` (score.py re-emitted it after this pass's filters dropped it) is carried like any persisted/needs-recheck row — its status is one of those, so the allowlist above does not change.
   - `$FIX_VERDICTS_PREV` = every entry of the root `fix_verdicts` object (absent ⇒ none) whose `verdict` is `obsolete` AND `at_pass == state.passes[-1].pass_number`, plus every entry whose `verdict` is `applied` AND whose `stable_hash` names a finding of `state.passes[-1].findings` (the same join `head_blob` below needs) — an `applied` entry is forwarded whatever its `at_pass`: the independent re-check retries on every later pass that dispatches an eligible reviewer, and score.py binds it to the repaired blob, never to its age. Each is forwarded as `{stable_hash: <its key>, verdict, commit_sha, at_pass, head_sha, verified_blob, reason, head_blob}` — `verdict` is `obsolete` or `applied` (a confirmed fix of a Needs-verification item, the only kind that carries `commit_sha`; absent ⇒ null; an `applied` entry also triggers Phase 2's independent re-check, `20-dispatch.md` step 3, and Phase 3 re-reads its `head_blob` at collect time). `head_blob` is read NOW for the finding's `file` (joined from `state.passes[-1].findings` by `stable_hash`) by **the HEAD-blob read** below — the `head_blob` value `headblob.py` prints for that file — and is `null` when ANY of these holds:
     - `<file>` fails path validation, checked BEFORE any git call on it (the finding's `file` comes from the reviewed diff and may be attacker-authored): it must match `^[A-Za-z0-9._/-]+$` (the PATH_RE pre-filter `agents/fix.md` step 0 uses) AND pass the `guard.py` containment check against the repository top. The helper runs both checks first; a rejected path is never passed to git;
     - the file is absent at HEAD (deleted or renamed);
     - the working tree differs from HEAD for it (unstaged edits);
     - the index differs from HEAD for it (staged edits).

     **The HEAD-blob read (`headblob.py`).** `20-dispatch.md` (`snapshot_blob`), `30-collect-score.md` (the collect-time re-reads) and `50-fix-loop.md` (`$PRE_BLOBS`, `$POST_BLOBS`) run this same read. The path validation and the three git reads (the HEAD blob and the two cleanliness checks) live ONLY inside `scripts/headblob.py`: never run `guard.py`, a `rev-parse` of `HEAD:<file>` or a `git diff` cleanliness check on a finding's file yourself. First create the list file under bash:
     ```bash
     if PATHSFILE=$(mktemp "${TMPDIR:-/tmp}/vc.XXXXXX"); then printf 'PATHSFILE=%s\n' "$PATHSFILE"; else echo "vibe-check: no list file — every HEAD blob is null" >&2; fi
     ```
     Write the JSON list of the files to read (`["<file>", …]`, each `file` exactly as stored, once) to the path printed after `PATHSFILE=` with the Write tool — never with echo or printf: a file name comes from the reviewed diff and never goes on a command line. Then run under bash, substituting that printed path for `<paths-file>`:
     ```bash
     if HEAD_BLOBS=$(python3 -E -s "$VC_ROOT/scripts/headblob.py" --paths-file "<paths-file>") && [ -n "$HEAD_BLOBS" ]; then
       printf 'HEAD_BLOBS=%s\n' "$HEAD_BLOBS"
     else
       printf 'HEAD_BLOBS={}\n'
       echo "vibe-check: headblob.py failed — every HEAD blob is null" >&2
     fi
     ```
     The printed `HEAD_BLOBS=` object maps each file to `{"valid", "blob", "clean", "head_blob"}`: `valid` is false for a rejected path (and then `blob` and `head_blob` are null and `clean` is false); `blob` is its HEAD blob, null when it is absent at HEAD; `clean` is true only when HEAD, the index and the working tree agree on it; `head_blob` is the blob only when it is valid, present and clean. Fail closed: a file missing from the object, `HEAD_BLOBS={}`, no `HEAD_BLOBS=` line (no list file, for example), or a value that is not a JSON object means every such file is invalid — `blob` and `head_blob` null, `clean` false. Never fill a gap by running the reads by hand.

     The two cleanliness checks are load-bearing (codex rewrite-3 high): the fix agent Reads the WORKING TREE and this very phase reviews staged + unstaged changes (step 3), so a HEAD blob only describes what the agent judged while the file is byte-identical across HEAD, index and working tree. A dirty file is reported as `null`, score.py rejects the verdict as changed evidence and the finding stays open for an ordinary recheck. `headblob.py` collects these facts; the scorer never runs git. `head_blob` is the current fingerprint of the code the fix agent judged: score.py accepts the verdict only while it equals `verified_blob` (an intervening edit — committed or not — re-opens the finding, codex high). An `obsolete` entry older than the last pass is ignored; an `applied` entry is never aged out — it stops being forwarded only when its item closes through `resolved[]` (its hash then names no finding of the last pass, so score.py never reports it as `verdict: record not carried`); the entry itself stays in `fix_verdicts` as history (only `carry_state.py record-fix-verdicts` writes that root, Phase 4.5 never edits it, and nothing prunes it). An owner decision does not stop it: a decided item is still carried, so its verdict is still forwarded and consumed. Phase 3 forwards `$FIX_VERDICTS_PREV` into the score.py envelope.
   - `$TOUCHED_PATHS` = a JSON object keyed by each carried LEAD's `stable_hash` (as carried in `$CARRYFORWARD`; members have none and inherit their lead's list) whose value is the list of paths changed between an anchor and HEAD. Anchor: when the carried row carries `recheck_settled`, its `head_sha` (a reviewer said it still applies there, so only changes since then count); otherwise the `head_sha` of the earliest pass whose `findings` contain a record with the same `file`, `agent` and `title` as the carried row (a Codex row with a null `current_code` re-hashes when the HEAD line moves, so the hash cannot anchor it; file + agent + title can). Before any git call the anchor must be a 7-40 character lowercase hex string AND `git rev-parse --verify --quiet "<anchor>^{commit}"` must exit 0; a missing anchor (for example after a rebase) yields `[]` for that row, which then relies on the nearby-change trigger or a later run. Run ONE `git diff --name-only "<anchor>..HEAD"` per distinct anchor (dedupe across rows). Every path git returns is untrusted text: keep only those matching `^[A-Za-z0-9._/-]+$` (PATH_RE) and drop the rest silently — a dropped path is never passed to any further git call. Forward the whole filtered list for the row: which entries are associated tests of the row's `file` is score.py's rule (`_is_associated_test`), not re-derived here. The prose collects these facts; neither the helper nor the scorer runs git. On the carry-forward-only path (step 5: empty incremental diff) `$TOUCHED_PATHS` is still computed — it looks back to the anchor, not to the last pass — but no agent is dispatched on that path, so no re-check runs on that run; the report's "Fix not yet confirmed" line says the retry rides the next run that reviews changes.
   - The state root may also carry `decisions` (written only by Finalize and by the fix-loop card via `carry_state.py record-decisions`). Phase 0.5 binds `$DECIDED_HASHES` from it — the JSON list of the rows and member obligations that hold a current decision; the helper decides which records are decided, the prose never compares evidence:
     ```bash
     if DECIDED_HASHES=$(python3 -E -s "$VC_ROOT/scripts/carry_state.py" decided < "$STATE_FILE"); then
       printf '%s\n' "$DECIDED_HASHES"   # ["<stable_hash>", ...]
     else
       echo "I'm uncertain about the carry-forward — carry_state.py decided failed; stopping before any HEAD read." >&2
       exit 1
     fi
     ```
     Any non-zero exit halts the run. Never bind `[]` on failure: an empty list silently reverts every decided row to the stored-line read. When there is no state file (pass 1), `$DECIDED_HASHES` is `[]` and the helper is not run. `30-collect-score.md` step 0 relocates each entry in this list by content before reading its canonical line. The binding moves no finding: an owner decision never removes a finding from `$CARRYFORWARD` (D-02: no expiry; closure is a Finalize-gate concept).

     Phase 0.5 also binds `$DEFERRED_HASHES` from the same family — the JSON list of the hashes the owner deferred (D-20: a deferral never leaves the open set on a score; only the owner closes it):
     ```bash
     if DEFERRED_HASHES=$(python3 -E -s "$VC_ROOT/scripts/carry_state.py" deferred < "$STATE_FILE"); then
       printf '%s\n' "$DEFERRED_HASHES"   # ["<stable_hash>", ...]
     else
       echo "I'm uncertain about the carry-forward — carry_state.py deferred failed; stopping before any HEAD read." >&2
       exit 1
     fi
     ```
     Any non-zero exit halts the run. Never bind `[]` on failure: an empty list lets a deferred finding that scores below threshold vanish from the open set. When there is no state file (pass 1), `$DEFERRED_HASHES` is `[]` and the helper is not run. `30-collect-score.md` step 4 forwards it as the envelope's `deferred_hashes`; the binding moves no finding and removes none.

   **Steps 3-5 apply to default and GSD modes only.** PR and range modes never use the saved commit to choose what is reviewed: they run the bind fence (so a malformed head_sha still halts) and then, whatever it printed, show no prompt, run neither the wider nor the confirm fence, skip steps 3, 4 and 5, and continue to Phase 0.6 and Phase 1 with the route's fixed diff from Phase 0 on every pass.

3. Narrow diff to incremental: `$LAST_REVIEWED_SHA..HEAD` + staged + unstaged.
   Range source for 30-collect-score: `git diff --no-color --no-ext-diff --no-textconv --no-relative --src-prefix=a/ --dst-prefix=b/ "<last-reviewed-sha>"` (the literal printed after `LAST_REVIEWED_SHA=` by the step-2 fence — substitute it; a shell variable does not survive into a separate Bash call; one diff, last reviewed commit vs working tree, so committed and uncommitted changes share working-tree line numbers).

4. Default and GSD modes only: if incremental diff empty AND `$CARRYFORWARD` empty AND Phase 0 printed `FINALIZE_MODE=0`: run the stop-line fence below and print the literal it printed after `STOP_LINE=` — "No new changes since pass {{$PASS_NUMBER - 1}} (compared <base>..<head> + uncommitted changes)." — and stop. A `FINALIZE_MODE=1` run never stops here: it continues to Phase 0.6 and Finalize (the spine's finalize flow), which reads `$STATE_FILE`, not the diff.
   ```bash
   python3 -E -s "$VC_ROOT/scripts/scope_trust.py" range-line --root "$(git rev-parse --show-toplevel)" --mode "<default|gsd>" --pass "<pass-number>" --basis "<scope-basis>" --base "<last-reviewed-sha>" --form stop
   ```
   Every placeholder is a printed literal: `<pass-number>` is `$PASS_NUMBER`, `<scope-basis>` the literal printed after `SCOPE_BASIS=` and `<last-reviewed-sha>` the one printed after `LAST_REVIEWED_SHA=`; add `--wider-label "<wider-label>"` (the literal printed after `WIDER_LABEL=`) only when the basis is `widened` or `chosen`. If the fence prints no `STOP_LINE=` line (a `refused:` line, Python's `can't open file`, or nothing), STOP: the line could not be made, and the "No new changes" line is never written by hand.

5. If incremental diff empty but `$CARRYFORWARD` non-empty: **run Phase 0.6 (Resolve config) FIRST** — so `$CONFIG_THRESHOLDS`/`$CONFIG_DISABLED`/`$CONFIG_TOP_MODEL`/`$CONFIG_MIN_CONFIDENCE`/`$CONFIG_IDIOM_FLOOR`/`$CONFIG_CODEX`/`$CONFIG_WARNINGS` are bound before Phase 3 sources `$CONFIG_THRESHOLDS` / `$CONFIG_MIN_CONFIDENCE` / `$CONFIG_IDIOM_FLOOR` into the score.py envelope and Phase 4 renders `$CONFIG_WARNINGS` — THEN skip agent dispatch and proceed directly to Phase 3 carry-forward check. (Without this, a repo WITH a valid `.vibe-check.toml` would silently drop its config on this carry-forward-only path, violating "reads config ONCE per run on EVERY mode".)

   **Then take Phase 1's git-safety snapshot here, in its own Bash call, before Phase 3** — this path skips Phase 1, where the snapshot is normally taken, and Phase 3's git-safety gate compares against it (without it the gate cannot confirm the git state and halts the pass). Run under bash:

   ```bash
   GREPO=$(git rev-parse --show-toplevel 2>/dev/null)
   if python3 -E -s "$VC_ROOT/scripts/gitsnap.py" take --root "$GREPO" --out "$GREPO/.turingmind/git-guard/before.json" && python3 -E -s "$VC_ROOT/scripts/gitguard.py" reset --root "$GREPO"; then
     echo "git-safety snapshot taken"
   else
     echo "git-safety snapshot could not be taken — review HALTED before any agent ran" >&2
   fi
   ```

   On the else branch, print `git-safety snapshot could not be taken — review HALTED before any agent ran` as message text and STOP the review: do not continue to Phase 3. Do not announce Phase 1 or dispatch any agent — only the snapshot is taken.

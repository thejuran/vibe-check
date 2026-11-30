# Phase 0.5 — `--all` state key (reserved subdirectory + fresh snapshot)

> **Lazy-loaded.** Read from `phases/review/05-state.md` when `$ALL_MODE` is set (bound by `00-scope-all.md`). A plain diff review never reads it.
> Part of Phase 0.5 — no announcement of its own. In `--all` mode, Read this file before Phase 0.5's `✓ Phase 0.5 — Multi-pass state check` line.

**Who owns what.** `scripts/statepath.py` is the ONE state-filename rule: it computes the `--all` key (and refuses an unsafe or missing component). This file calls it and binds `$STATE_FILE`; it never recomputes the key by hand.

(The `--all` branch needs NO slug: its `$BRANCH` feeds `shasum`, and a 12-hex digest never carries a slash.)

**`--all` mode (`$ALL_MODE` set) — reserved-subdirectory fresh-snapshot branch (additive; the two key lines in `05-state.md` are byte-untouched).** When `$ALL_MODE` is set, do BOTH of the following INSTEAD of the default state-key resolution and INSTEAD of Phase 0.5 steps 2-5:

  (i) **Structurally separate state key.** `--all` state lives under a RESERVED SUBDIRECTORY: `.turingmind/state/format-53/by-mode/all/<scope-hash>.json`. WHY a subdirectory and not a filename prefix: the default "other modes" key is a FLAT filename `<repo>-<branch>.json` directly under `.turingmind/state/`, so ANY flat all-mode filename — even `all-<hash>.json` — shares that grammar and CAN collide (a repo named `all` on branch `whole-tree` produces the default key `all-whole-tree.json`, byte-identical to a whole-tree `--all` key; git accepts both `whole-tree` and 12-hex branch names). A filename prefix is NOT a namespace. A subdirectory `by-mode/all/` can NEVER equal a flat filename no matter the repo/branch name, so the two namespaces are STRUCTURALLY disjoint. Define `<scope-hash>` so it (a) is a single deterministic value the code actually produces — comment and code must AGREE — and (b) includes repo+branch context so two repos sharing a `.turingmind/` (e.g. a mounted/NAS-shared state dir) do NOT collide on an identical `whole-tree` key. The scope-hash is ALWAYS a 12-hex digest of `<repo>:<branch>:<scope-token>` — there is no verbatim-`whole-tree` filename. `statepath.py` computes it as `SCOPE_HASH` = `printf '%s' "${REPO}:${BRANCH}:${SCOPE_TOKEN}" | shasum | cut -c1-12` (SHA-1); do not recompute it by hand. The fence below passes `SCOPE_TOKEN`: the narrow, or `:whole-tree` ONLY when no narrow was typed. That token holds `:`, which the narrow allowlist (`00-scope-all.md` stage (ii), `^[A-Za-z0-9._*/-]+$`) refuses, so no allowed narrow — not even a folder named `whole-tree` — can share the whole tree's key. (2.15.0 used the token `whole-tree` for the whole tree; a 2.15.0 whole-tree file therefore sits at the key `--all whole-tree` binds now, where the owner check below archives it on review and refuses it on Close out, and it is never deleted.)
  ```bash
  REPO=$(basename "$(git rev-parse --show-toplevel)")
  BRANCH=$(git branch --show-current)                    # hashed RAW — no slug (see the note above)
  SCOPE_TOKEN="<narrow>"                                 # the printed NARROW= literal; empty for the whole tree
  [ -n "$SCOPE_TOKEN" ] || SCOPE_TOKEN=":whole-tree"
  # Serialize the components with a JSON encoder from argv (never string-built): a branch name may carry a quote.
  if ALL_STATE_FILE=$(set -o pipefail
       python3 -I -c 'import json,sys; print(json.dumps({"mode":"all","repo":sys.argv[1],"branch":sys.argv[2],"narrow":sys.argv[3]}))' \
         "$REPO" "$BRANCH" "$SCOPE_TOKEN" \
       | python3 -E -s "$VC_ROOT/scripts/statepath.py" \
       | python3 -I -c 'import json,sys; r=json.load(sys.stdin); print(r["current_path"]) if r["current_path"] else sys.exit("statepath.py refused: " + r["reason"])'); then
    STATE_FILE="$ALL_STATE_FILE"      # the single canonical handle Finalize consumes (alias of the --all key)
    case "$STATE_FILE" in *[\$\`\"\\$'\n\r']*) echo "Review halted — the state-file name (repo folder, branch or phase) holds \$, \`, \", \\ or a line break; nothing was scored." >&2; exit 1;; esac
    printf 'STATE_FILE=%s\n' "$STATE_FILE"
    mkdir -p .turingmind/state/format-53/by-mode/all
  else
    echo "--all state key could not be resolved — review HALTED." >&2
    exit 1
  fi
  ```
  `"<narrow>"` is the literal printed after `NARROW=` by `00-scope-all.md`'s guard fence (the empty string for the whole tree; never `:whole-tree`, which only the fence's own line sets) — substitute it; a shell variable does not survive into a separate Bash call. After a Phase 0.3 Narrow re-entry, use the most recent `NARROW=` line.
  The resolved path is always `.turingmind/state/format-53/by-mode/all/<12hex>.json` (`statepath.py`'s `current_path`). `statepath.py`'s refusal reasons are fixed strings and never echo the offending value.

  Then check who owns the saved progress at this key, in its own Bash call, on review and `--finalize` runs alike:
  ```bash
  python3 -E -s "$VC_ROOT/scripts/scope_bind.py" target-check --state "$STATE_FILE" --kind all --value "<narrow>" --repo "$(basename "$(git rev-parse --show-toplevel)")" --finalize "<finalize-mode>" --command "<review|deep-review>" || exit 1
  ```
  `"<narrow>"` is the same `NARROW=` literal as above (empty for the whole tree); `"$STATE_FILE"` is the literal printed after `STATE_FILE=` by the fence above; `<finalize-mode>` and `<review|deep-review>` are as in `05-state.md`'s "Saved-progress owner check", which also says what to do with each answer (`TARGET=new`, `TARGET=match`, `TARGET=set-aside` with its notice, or a stop).
  (Hashing repo+branch+scope means a whole-tree `--all` in repo A and in repo B yield DIFFERENT keys even in a shared `.turingmind/`, and `statepath.py` produces one deterministic key, read and written the same way within a run.) **Reserved-path guard (state in prose, enforced structurally):** default-mode state resolution (the GSD-mode and "other modes" branches in `05-state.md`) MUST NOT read or write anything under `.turingmind/state/format-53/by-mode/` — that subtree is reserved for mode-scoped state — and conversely the `--all` branch MUST NOT read or write a flat `.turingmind/state/format-53/<repo>-<branch>.json` file. Because the default branches build a FLAT filename and the `--all` branch builds a `by-mode/all/` path, a plain `/review` can NEVER resolve INTO the `by-mode/all/` subtree (and `--all` can never resolve out of it). The disjointness is a structural property of the path grammar, restated here as the guard. `format-53/` is a second reserved subtree, reachable only through `current_path`, that no shipped-version mode resolves into.

  (ii) **Carry-forward bypass (fresh snapshot).** FORCE pass-1 / fresh-snapshot behavior UNCONDITIONALLY: `$PASS_NUMBER = 1`, `$LAST_REVIEWED_SHA = null`, `$CARRYFORWARD = []`, and SKIP Phase 0.5 steps 2-5 (parse / incremental-narrow / carry-forward) EVEN IF a `by-mode/all/<scope-hash>.json` file already exists from a prior run. This realizes design-spec §4 ("each `--all` run is a fresh snapshot — no carry-forward, no diff against a previous snapshot") and D-09's fresh-snapshot posture. The run still PROCEEDS to write its state file at `$ALL_STATE_FILE` in Phase 4.5 (so a same-run `--fix`/`--finalize` works), but it never diffs against a previous snapshot. A file at this key that belongs to a different `--all` scope, or that was saved before owners were recorded, is archived by the owner check first (review run) or stops the run (Close out); this run then writes a fresh file.

  **Net guarantee:** a plain `/review` run BEFORE and AFTER an `--all` run uses the SAME flat `<repo>-<branch>.json` file and the SAME carry-forward behavior it had before this feature — no cross-contamination in EITHER direction, and structurally impossible (not merely conventionally avoided) because the namespaces are a flat filename vs. a reserved subdirectory.

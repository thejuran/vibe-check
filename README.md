<div align="center">

# 🧠 vibe-check

**Catch bugs before they catch you.**

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) plugin for AI-powered code review of your uncommitted changes. Install from the marketplace, review instantly.

[![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Claude Code Plugin](https://img.shields.io/badge/Claude_Code-Plugin-blueviolet)](https://docs.anthropic.com/en/docs/claude-code)

[Quick Start](#-quick-start) • [Configuration](#%EF%B8%8F-configuration) • [Features](#-features) • [Examples](#-example-output)

</div>

---

## 📦 What is This?

A **Claude Code plugin** that adds two code-review slash commands — a fast pre-commit pass and a deep pre-PR pass. It runs specialized per-domain reviewer agents in parallel, scores and filters their findings, and shows you only what's worth your attention *in your diff* — not pre-existing tech debt.

It is GSD-aware: if your project uses [GSD](https://github.com/open-gsd/gsd-core) phase planning, it reads the phase's intent docs (`PLAN.md` / `SPEC.md` / `RESEARCH.md`) to judge implementation-vs-intent. If you don't use GSD, it falls back to plain git-diff review with zero setup.

> Adapted from the upstream [`turingmindai/turingmind-code-review`](https://github.com/turingmindai/turingmind-code-review) project, with real parallel agent dispatch, model tiering, intent-doc awareness, and a stateful multi-pass review loop.

---

## 📊 Measured Efficacy

**v2.16.0 (this release) — where a resumed review starts, and what each report covered.**
- vibe-check keeps a small note, inside your repository's `.git` folder on this machine, of the commit each review last covered. When you run the review again, it starts from that commit only if the saved review state matches the note.
- When they do not match, it asks you where to start before any reviewer runs, and shows what the saved starting point would skip. This happens on the first review after upgrading, in a fresh clone, on another machine, or when the saved state arrived with the repository.
- Scripted runs (with `TURINGMIND_NONINTERACTIVE` set) cannot be asked, so they stop instead and review nothing.
- Pull-request and range reviews always cover their whole range; the saved state never narrows them.
- Every report has a `Reviewed:` line under its summary that names what was reviewed, and says so when you chose or confirmed the starting point.
- Deleting the note is safe: the next review just asks again.

**Also in v2.16.0 — which phase and which saved progress a review binds to.**
- A GSD phase name that matches two folders with the same name stops the review and lists both folders. Review a commit range instead, or rename one of the folders.
- A short phase id that matches several phases stops the review and lists each match with where it lives. Retry with the full folder name.
- `phases`, `milestones` and milestone folder names such as `v1-phases` are not phases, and a review of them is refused.
- A range must be two branch names, tags or commit IDs joined by `..` or `...`, for example `main..feat`, `origin/main...HEAD`, `main~3..main` or `HEAD^..HEAD`. One-sided ranges such as `main..` and reflog forms such as `HEAD@{1}` are refused; use the commit ID instead.
- A pull request is given as its number or its web address. For a pull request in this repository the two are the same review: either one resumes the saved progress and either one can close it out. The address of one of the pull request's tabs (such as `.../pull/13/files`) works too. A web address for a pull request in a different repository is a separate review.
- A pull-request review runs only when the checked-out commit is the pull request's head commit. From any other commit it stops before anything is reviewed or saved, and says how to check out that commit (for example `gh pr checkout 13`, which also works for a pull request from a fork). Before, a later pass run from another commit could report a real finding as fixed. Saved progress stays tied to the branch it was saved on; `--finalize` is not affected.
- Saved progress belongs to one review: the branch for a plain review, the pull request, the range as typed, the GSD phase, or the `--all` path. A different review that finds it archives it next to the state file under a name ending `.superseded-<date>`, says so, and starts at pass 1. Nothing is deleted.
- Close out never closes another review's progress. It stops, writes no report, and names both commands: the one that closes out the owner's review, and the one that reviews this scope to archive that progress and start fresh.
- Branches named `feat/a` and `feat-a` are no longer mixed up. They still share one saved-progress file, so reviewing one archives the other's progress (kept under a name ending `.superseded-<date>`) and starts at pass 1.
- Each narrowed `--all` path keeps its own saved progress, separate from the whole tree, even a folder named `whole-tree`.
- After upgrading from 2.15.0: default, pull-request and range reviews that were in progress are archived the first time you review that scope again, and restart at pass 1, because 2.15.0 did not record which review its saved progress belonged to. Close out of such a review stops until you have reviewed it again, and the archived file is kept. A GSD phase review resumes as before when its phase name matches exactly one phase folder and does not begin with the repository folder's name followed by `-` (for example, phase `myrepo-fix` in a repository folder named `myrepo`); a phase name that begins that way is archived like the reviews above. `--all` progress saved by 2.15.0 is not picked up, because the whole tree and each narrowed path are now saved under new names: `--all --finalize` or `--all <path> --finalize` answers that there is nothing to close, and running `/review --all` or `/review --all <path>` again starts at pass 1. The 2.15.0 file stays where it is and is never deleted; only a review of a folder named `whole-tree` (`/review --all whole-tree`) reaches it, and that review archives it.
- Open findings in the archived progress are not carried forward, and a plain `/review` covers only uncommitted changes at pass 1, so run `/review <start>..HEAD` to re-review committed work.

**Also in v2.16.0 — helper and hook safety.**
- vibe-check prevents reviewed repositories from injecting Python startup code into its helpers and refuses helper calls with empty or missing paths. It trusts your Python interpreter and virtual environment, along with your Git and Node installations and configuration; it does not sandbox those prerequisites.
- vibe-check's helper scripts and its git-safety hook always ignore Python startup settings: `PYTHONPATH`, `PYTHONSTARTUP`, the other `PYTHON*` variables and your per-user site-packages folder. There is no switch to turn this off. `VIBE_CHECK_PLUGIN_ROOT` still works as before.
- If a review cannot find its own config reader, it now says so in one line and runs with default settings.
- The git-safety hook now runs as two small checks, and each one verifies the other's script. Bash, file-edit and agent calls in every session are blocked when either script is missing, is an empty (0-byte) file or is a directory, when the plugin folder is missing or empty, when the hook takes longer than 10 seconds, or when `python3` is not on your PATH. The calls stay blocked until the cause is fixed: reinstall the plugin (in a separate terminal run `claude plugin uninstall vibe-check@thejuran && claude plugin install vibe-check@thejuran`, then relaunch Claude Code) or install Python 3. One case is not caught: if both scripts are empty (0-byte) files, calls are not blocked. Blocking when the hook takes longer than 10 seconds or Python 3 is missing needs Claude Code 2.1.295 or later. These are the tested cases only; it is not a check of the scripts' contents.

**Also in v2.16.0 — packaging and wording.**
- A Codex pass that was started but did not finish is now reported as `✗ Codex failed` with what happened, never as skipped.
- The one Codex outcome line of a `/deep-review` (joined with its finding counts, skipped, failed or off) is now generated by a helper from the scored findings and shown in the report directly under the `Reviewed:` line. Before, the line depended on the model writing it and could be missing.
- The Codex lane is labelled "Codex (configured default)": vibe-check runs whatever model your Codex is configured to use and names no fixed model.
- The `--all` estimate no longer shows a dollar range; the dispatch counts and the time band stay.
- Codex's inline steps now work on Python 3.11. Before, below 3.14 the Codex pass was skipped before it started, with a misleading reason.
- The tested Python versions are 3.11 and 3.14, the versions CI runs on every pull request. See Setup below.
- An empty (0-byte) git-safety hook script now blocks calls the same way a missing one does, unless both of the hook's scripts are empty; before, it let them through.
- None of this was measured; it changes no reviewer, score or finding.

**Known limits in 2.16.0**
- If the Python 3 command is unavailable on your PATH, Bash, file-edit and agent calls in every session are blocked until Python 3 is installed or the plugin is disabled. This blocking needs Claude Code 2.1.295 or later.
- The git-safety hook cannot notice when both scripts are empty (0-byte) files: calls are then not blocked. Reinstalling the plugin restores the scripts.
- Default, pull-request, range and `--all` reviews left in progress by 2.15.0 are archived the first time you review them on 2.16.0 and restart at pass 1; their open findings do not carry over.
- In a GSD project, a digits-only argument such as `/review 12` is read as a pull-request number, not as phase 12, as in 2.15.0. Give the full phase folder name instead.
- Branches named `feat/a` and `feat-a` share one saved-progress file, so reviewing one archives the other's progress and starts it again at pass 1.
- For a three-dot range such as `main...feat` after `main` has moved, the `Reviewed:` line names `main`'s current tip, not the merge-base the review actually started from. The review itself covers the right changes; only that label is off.
- 2.16.0 was not B3- or holdout-measured; v2.11 remains the last measured result.

**v2.15.0 (previous release) — Close out works out its inputs in one tested helper. Not measured.** 2.15 is a lean-orchestration release. Close out (`--finalize`) used to have Claude run each of its fingerprint, counting and decision commands itself; one helper script now does that work and returns one result, and Claude acts on that result. It does not change what the reviewers look for, the scoring formula or any score (an archived replay of 170 past runs re-scores with no differences). It was not B3- or holdout-measured, so there are **no v2.15 false-alarm or catch numbers**; the last measured result is still v2.11's, below. It is covered by regression tests (4,126 passing at release).

Same behaviour as 2.14.1 except:
- If the saved-progress file cannot be read at all (for example because of its permissions), Close out shows its stop sentence on its own; the shell's "Permission denied" line no longer appears above it. The stop and the one automatic retry are unchanged.
- If a folder, branch or phase name that the review prints contains `$`, a backtick, `"`, `\` or a line break, the review stops before scoring anything, with one "Review halted" line.
- A GSD review that reaches the saved-progress step with an empty phase id stops there with one "Review halted" line.
- On a machine whose locale is C, POSIX or C.UTF-8 (common on Linux servers, not on a Mac), a saved-progress file that is not valid UTF-8 is refused with `state is not valid JSON` instead of a `malformed state` line. The refusal and the stop are unchanged.
- Each git call Close out makes to fingerprint a fixed file has a 60-second limit. If git is slower, that file is left out, so its finding stays open rather than closing.
- When Close out runs from a subfolder, a file with unsaved or staged edits is no longer fingerprinted, so a "fix obsolete" verdict no longer closes a finding on code that has changed.
- Inline Python commands in the review steps run in isolated mode, so a file such as `json.py` at the root of the reviewed repo no longer runs during a review (a security hole present in 2.14.1).

**What changed in size** (bytes of instruction files Claude loads, and counted steps Claude runs): Close out goes from 136,114 to 131,381 bytes and from 92 to 85 steps. Each review path grew by +0.5% to +0.9% in bytes and by +2 counted steps, from the safety and saved-progress-path fixes above: plain review +1,705 bytes (+0.89%), deep review +1,717 (+0.64%), plain review `--all` +1,954 (+0.69%), deep review `--all` +1,966 (+0.54%), fix loop +1,869 (+0.73%). These figures measure instruction-text size and step counts, not actual token usage or billing. Smaller numbers do not guarantee lower costs.

**v2.14.1 (earlier release) — unchanged decisions are no longer asked again. Not measured.** 2.14.1 is a patch release. It fixes the first 2.14.0 known limitation and the same problem on PR and range reviews; it does not change what the reviewers look for, the scoring formula or any score (an archived replay of 170 runs scores identically). Each change was first reproduced as a failing test on 2.14.0 and is covered by regression tests (3,886 passing at release).
- **A finding you deferred or dismissed is not asked again when nothing near it changed.** In 2.14.0 the default review re-asked every decision in code you had not committed yet on every pass, with the false reason "code next to it changed". PR and range reviews did the same for every decision inside the PR or range. Each pass now records exactly what it reviewed, and the next pass re-asks a decision only when code within five lines of it changed since then. A real nearby edit, a new commit on the PR, or a moved range end still re-asks.
- **Changes made while a review is running are never treated as reviewed.** If your working tree, the PR or the range end changes during a pass, that pass records nothing, so the next pass asks again rather than keeping a decision on code the reviewers did not see.

**v2.14.0 — decisions are re-asked when their code changes, and Close out completes. Not measured.** 2.14 is a decision-reliability release. It changes when a finding you already decided is asked again and how Close out (`--finalize`) carries its work between steps; it does not change what the reviewers look for or the scoring formula. It was not B3- or holdout-measured, so there are **no v2.14 false-alarm or catch numbers**; the last measured result is still v2.11's, below. Each change below was first reproduced as a failing test on the previous code and is covered by regression tests (3,821 passing at release).
- **Decided findings are asked again when their code changes.** 2.13 missed this in a few uncommon layouts: the same flagged code at two places with the edit next to the second copy (whether that copy was listed on its own or grouped under another finding), or an edit next to a finding that was grouped under another row rather than next to that row's lead. In these layouts a finding you deferred or dismissed is now asked again, so Finalize no longer writes `REVIEW.md` without asking.
- **Deferred findings no longer disappear under `min_confidence`.** With `min_confidence` set, a finding grouped under a row you deferred stays open with its own card and still blocks Finalize, instead of being dropped into the Filtered section.
- **The "nearby edit" window is the five lines the rules state.** Whether an edit is near a decided finding is now measured only from lines that were actually added or removed, not from the unchanged lines `git diff` shows around them. This applies on the default, GSD, range, PR and incremental review routes (`--all` keeps no decisions between runs, so it has no window). One exception in 2.14.0: code you have not committed yet counted as changed again on every pass, so a decided finding in or next to it was asked again each time (fixed in 2.14.1).
- **Close out completes.** Close out no longer loses its temporary file between steps. If a step fails or is refused, it stops without writing `REVIEW.md` or archiving anything, and running Close out again can complete after it re-checks that nothing changed.

**v2.13 — fixes close reliably, decisions stick, answers are acted on. Not measured.** 2.13 is a closure-and-recovery release. It changes how findings close and how your decisions carry between passes; it does not change what the reviewers look for or the scoring formula. It was not B3- or holdout-measured, so there are **no v2.13 false-alarm or catch numbers**; the last measured result is still v2.11's, below. Each change below was first reproduced as a failing test on the previous code and is covered by regression tests (3,588 passing at release).
- **Fixed findings close.** When a reviewer other than the one that raised a finding confirms your fix, the finding closes on that run. If the re-check can't happen or gets no answer, it is retried on the next run that reviews new changes (a run with nothing new re-checks nothing). This works for fixes that add code below the flagged line, fixes made only in tests (when the reviewer agrees the tests resolve the finding), and findings raised by Codex (which cannot re-check its own findings). You no longer need a dummy edit or a "fixed in <sha>" dismissal. Evidence from code that has changed since is rejected, a "still applies" verdict keeps the finding open, and a Needs-verification item closes this way only after its code changed. Under `/review`, a finding only a `/deep-review` agent raised either closes through another reviewer's re-check or says why it can't close there.
- **Your decisions stick.** A finding you deferred or dismissed keeps that decision when lines shift, when findings are regrouped, and when you edit unrelated code (but see Limitations for findings in code you have not committed yet). It is asked again when the flagged code or code next to it changes, when its severity rises because another reviewer now also reports it, or when a new concern joins its row, and the card says which. A deferred finding that later drops below the score threshold stays on your list instead of disappearing. After upgrading, decisions saved under 2.12 may be asked again once, when nearby code changes or their severity rises.
- **Clearer actions and recovery.** "Fix all" and "Apply all" name, by number, the Needs-verification rows they skip. When a re-check can't verify a fix, the report gives the reason with "Next run:" and "You can:" steps that match what the tool actually does.
- **Plain-English answers.** You can answer a decision card in your own words (for example "fix the retry issue, dismiss the other 7, they're already fixed, and close out"). Claude translates it into the card's commands, prints how it read your answer, and carries on without showing the card again. If part of the answer is unclear, it asks only about that part; if your reply is still unclear, it shows the full card again. Cards can also print a "Bottom line suggests:" line; typing `bottom line` applies its fixes and its medium-row dismiss/defer choices and notes anything it left for you.

**v2.12 (earlier release) — a reliability release; its noise target was not demonstrated.** 2.12 set out to cut false alarms without hiding uncertain findings. The release measurement campaign that would test that (B3 ×3, a sealed six-case holdout, and the accepted-fix runs) was not completed. Development rehearsals and spot checks ran, but they are not release evidence, so there are **no v2.12 release false-alarm or catch numbers**. Do not read this release as quieter than v2.11, and do not read it as shown to be worse: it was not release-measured. The milestone is recorded **UNMET — measurement incomplete**, and 2.12.0 ships under an owner waiver. The last measured result is still v2.11's, below. What 2.12 does contain (each change is covered by regression tests):
- **Scoring: uncertain findings are no longer silently dropped.** The v2.10 retune rule that treated a flaw in an unchanged helper as a pre-existing gap is replaced by a three-outcome reachability check (reported, quiet, or uncertain). Findings the reviewers cannot prove go into a **Needs verification** section that is never filtered away and that blocks Finalize until you confirm, dismiss or defer each item. Placeholder answers such as `N/A` or `none` in a reviewer's verification fields never discard a proven finding.
- **Fix loop and Finalize.**
  - The fix agent's git guard refuses fewer harmless commands and closes several bypasses: read-only `cd`, `grep` and `sed -n` are no longer refused.
  - New tags fetched mid-pass are allowed.
  - Fix commits with punctuated titles are no longer refused.
  - Fix-loop answers are parsed more reliably.
  - `--finalize` is matched as a whole word.
  - A one-row "Apply selected…" card now sends the row you picked.
  - A fixed Needs-verification item closes only after a reviewer other than the fixer re-checks it against the repaired code.
- **State preservation.**
  - 2.12 keeps review state under `.turingmind/state/format-53/`. On first run the old state file is copied, verified, then moved aside under a new name; it is never overwritten.
  - Archiving `REVIEW.md` and state never overwrites an earlier archive, with a copy fallback where hard links aren't supported.
  - If archiving still fails, the run stops visibly and keeps both the report and the live state.

Known limitations of this release are listed under [Limitations](#%EF%B8%8F-limitations).

**v2.11 (previous release — last measured).** v2.11 caught 15/15 issues (12/15 under a stricter reading of one diff's titles), but received a MISS verdict due to false alarms. 2.11 was re-measured on the same 12 sealed organic diffs × 3 (36 assistant-driven `/deep-review` runs on build `e6eafbd`) against the unchanged pre-registered bar: **false alarms ≤ 3/18 and catches 15/15**. **Result: false alarms 5/18 (sealed literal 8/21, never deciding), catches 15/15 (12/15 under a stricter reading of one diff's titles) — a MISS.** Every real defect was still caught; the miss is on the false-alarm side: one known weak spot (a setting that is declared but not read yet, flagged 3/3, predicted before any run) plus two one-off alarms on two other diffs. The one allowed retune was diagnosed but not applied. The owner chose to ship despite the miss; the reason is recorded in RESULTS-v2.11, which quotes the committed decision line (`ship-decision: ship-as-measured (owner, 2026-10-07T12:41:11-0400, verdict of record MISS 5/18 15/15)`). Decision cards on the declined fix-loop path stayed at 2.00 per fix-loop firing, the same as v2.10. Same small-N and three-own-repos caveats as v2.10. Full method: [`docs/efficacy/RESULTS-v2.11.md`](plugins/vibe-check/docs/efficacy/RESULTS-v2.11.md).

**Release not B3-measured.** The B3 result above was measured on build `e6eafbd`. 2.11.0 also contains `11c8afc` (the fix agent's commit helper no longer lets an error while silencing its output, such as a missing stdout, turn an already-published commit into a `refused` exit), made after that measurement and not re-measured, so the release itself is not B3-measured. The owner chose to ship it under a recorded release waiver.

**2.11.1 (patch).** 2.11.0 shipped with the fix-loop card's "Close out" and a typed `--finalize` broken outside `--all`: in GSD phase mode the review stopped with "Invalid phase id", and on a plain diff review with "Phase not found"; only `--all --finalize` worked. 2.11.1 fixes this in how Phase 0/0.5 handle `--finalize`: the token is no longer read as part of the review scope, and a clean tree after the fix loop no longer stops the run before Finalize (commits `410547f`, `6b854fb`, `57939a7`). No reviewer, scorer or detection path changed. The B3 result above was measured on build `e6eafbd`; `11c8afc`, `410547f`, `6b854fb` and `57939a7` were made after it and not re-measured, so the release itself is not B3-measured. The owner chose to ship 2.11.1 under a recorded release waiver.

**v2.10 (earlier release).** v2.10's numbers come from 45 `/deep-review` runs on the changed plugin: 36 first-pass runs (12 sealed organic diffs × 3) plus 9 retune re-runs (the 3 failed diffs × 3). The runs were assistant-driven via tmux, not owner-typed — one fresh `claude` session per run, a fixed keystroke set, no findings fed back (RESULTS limitation 11 / 43-CONTEXT D-13). They were scored against a pre-registered bar of **≤ 8/18** quiet runs firing **and 15/15** catches. **Untuned first pass: false alarms 6/18 (sealed literal 9/21), catches 13/15 — a MISS** on that bar (the false-alarm arm cleared it, the catch arm did not). Exact fractions, no rounding; the 18-run figure is the corrected cohort (one quiet diff excluded because it contains a real defect), the 21-run literal is printed beside it.

After the one retune the pre-registration allowed (prompts only, re-run on the 3 failed diffs) the **combined result is 3/18 (6/21) · 15/15 — a PASS**, but a weaker one than it sounds. The retune was written after seeing those exact diffs fail and was scored only on them; the other nine diffs were not re-run. The catch arm is self-scored and basis-sensitive: under a stricter reading of one diff's titles the combined arm is 14/15 (a MISS) and the untuned arm 12/15. Phases 40–42 were also designed while looking at this same set of diffs, so neither pass is a held-out test. The untuned first pass is the cleaner estimate of how the tool does on diffs it was not tuned against.

What was measured: a Fable 5.1 session with a 1M-token context window, with the Codex adversarial pass joined on all 45 runs. The default Opus top tier, a 200k context window, and setups without Codex installed were not measured. Small-N (one run moves a diff by 1/3; the catch arm has zero headroom), three repos all the owner's, organic-only — indicative, not a general accuracy claim. Full method, per-diff scoring, and honest limitations: [`docs/efficacy/RESULTS-v2.10.md`](plugins/vibe-check/docs/efficacy/RESULTS-v2.10.md), section "B3 v2.10 — Phase 43 post-change measurement".

**Disclosed post-measurement change (v2.10).** After the v2.10 measurement, commit `214c7df` changed when the Codex wait starts: it is now timed from the moment the Codex launch actually starts, not from the kickoff step a few seconds earlier. This can only turn a would-be timeout into a join, and Codex joined all 45 measured runs, so the v2.10 numbers are unaffected. The plugin that shipped as 2.10.0 differs from the measured snapshots in this one respect.

---

## 🚀 Quick Start

Open Claude Code and run:

```bash
# Step 1: Add the marketplace
/plugin marketplace add thejuran/marketplace
```

```bash
# Step 2: Install the plugin
/plugin install vibe-check@thejuran
```

Then use the commands:

```bash
# Quick review — fast, pre-commit check (Sonnet agents, Haiku triage)
/vibe-check:review

# Deep review — thorough pre-PR analysis (adds architecture, impact, test-sufficiency, and a Codex (configured default) adversarial pass when installed)
/vibe-check:deep-review
```

### Setup — required and optional

**Required**
- Claude Code 2.1.328 or later, installed and signed in.
- A git repository with changes to review.
- A Python 3 interpreter on your PATH. vibe-check's helper scripts and its git-safety hook run on it; nothing else needs installing (standard library only). If the Python 3 command is unavailable on your PATH, the safety hook cannot start and Claude Code blocks Bash, file-edit and agent calls in every session until Python 3 is installed or the plugin is disabled. This blocking needs Claude Code 2.1.295 or later. The plugin's network disclosure needs Claude Code 2.1.328 or later. Tested on Python 3.11 and 3.14 — the versions the project's CI runs on every pull request. Versions below 3.11 are not supported: there the `.vibe-check.toml` settings file is ignored, defaults apply, and each review shows a one-line notice.

**Optional**
- Codex second opinion (`/deep-review` only). Needs the `codex@openai-codex` Claude Code plugin, the Codex CLI installed and signed in (run `/codex:setup`, then `codex login` if it asks), Node.js 18.18 or later, and `timeout` or `gtimeout` from GNU coreutils for the 300-second watchdog (on macOS: `brew install coreutils`). When it runs, your diff is sent to OpenAI through your own Codex account, using whatever model your Codex is configured to use; vibe-check passes no model and reads no Codex settings. Codex usage is not included in anything vibe-check says about cost and is subject to your plan or billing arrangement. If any piece is missing, `/deep-review` continues without Codex and prints one line saying it was skipped or failed, and why.
- GitHub CLI (`gh`), signed in — only for reviewing a pull request by number or URL; it fetches the PR's diff.

#### Checking your Python version

To see which version your Python 3 command runs, use `python3 --version` in a terminal. If `python3` is unavailable on PATH, the safety hook cannot start and Bash, file-edit and agent calls are blocked in every session until Python 3 is installed or the plugin is disabled.

---

## ⚙️ Configuration

The plugin works out of the box with no configuration. One optional knob controls the **top model tier** used by the two judgment-gating agents (`bugs` and `architecture`) during `/deep-review`. The default is Opus (the `opus` alias); Fable is opt-in:

| Env var | Default | Values | Effect |
|---|---|---|---|
| `VIBE_CHECK_TOP_MODEL` | `opus` | `opus`, `fable` | Model used for the `bugs` + `architecture` agents in `/deep-review`. Only `opus` and `fable` are accepted; anything else falls back to `opus` with a one-line warning. |

- **Default (`opus`)** — Opus; works on every paid Claude tier with no delay. Leave it unset and you're fine.
- **`fable`** — opt up to Fable *only if your subscription includes Fable*. Set it in your shell or Claude Code env:

  ```bash
  export VIBE_CHECK_TOP_MODEL=fable
  ```

`/review` never uses the top tier: every reviewer agent runs on Sonnet with Haiku triage, regardless of this setting — it's tuned for cheap iteration. On very large diffs (>2000 changed lines) the language and framework agents are downgraded to Haiku in both commands; the core agents keep their model.

**What runs where.** `/review`: Sonnet for every reviewer agent, Haiku for triage. `/deep-review`: the top tier (Opus by default, Fable opt-in) for `bugs` + `architecture`; `impact` and `test-sufficiency` always on Opus; Sonnet for `security`, `compliance` and the language/framework agents; Haiku triage; plus the Codex (configured default) adversarial pass when Codex is installed, signed in and the diff can be represented. The interactive fix agent runs on Opus.

**What drives usage (not measured).** `/deep-review` uses more agents and stronger models than `/review`. The top-tier model on `bugs` and `architecture` is the main driver, and choosing Fable as the top tier (`VIBE_CHECK_TOP_MODEL=fable`) uses a more expensive model. `--all` shows exact dispatch counts and a time band and asks before dispatching. Actual cost depends on your plan or API pricing and provider, diff size and cache hits. Codex usage is excluded and subject to the user's plan or billing arrangement. No dollar figures are published because none could be recalculated from current models and pricing.

### `.vibe-check.toml` (repo-level config)

Drop a `.vibe-check.toml` at your repo root to tune reviews per project. **Every key is optional** — a repo with **no** `.vibe-check.toml` runs exactly as before on a supported Python (see Setup), with no warning and no behavior change. Any invalid key falls back to its default and surfaces a one-line note on the report's **config-health line** (near the top of the review), so a misconfiguration is never silently applied and never breaks the review.

```toml
# .vibe-check.toml  (repo root — all keys optional)

[review]
thresholds = { critical = 95, warning = 80, medium = 70 }  # band-label cutoffs (defaults shown)

[agents]
disabled = []          # agent names to skip dispatching (default: none)
top_model = "opus"     # opus | fable  (default: opus)

[noise]
idiom_floor = "medium"   # cap the `idiom` category at this max band (default: "medium")
                         #   band name (critical|warning|medium|low) to cap, or off|none to disable
codex = "auto"           # gate the /deep-review Codex (configured default) adversarial pass (default: "auto")
                         #   off | auto | on   (overridable per run with --codex)
# min_confidence = 30    # optional: drop NEW findings whose agent confidence is below this (int 0–49; unset = no filter)
                         #   values ≥ 50 are refused (they would also hide real criticals); per run: --min-confidence N
                         #   unresolved findings carried from an earlier pass are kept open, never dropped
```

| Key | Default | Values | Effect |
|---|---|---|---|
| `[review].thresholds` | `{ critical = 95, warning = 80, medium = 70 }` | three score floors, strictly descending, `medium ≥ 70` | The **band labels** a finding's score maps to (Critical / Warning / Medium). Absent ⇒ the built-in 95 / 80 / 70. |
| `[agents].disabled` | `[]` | list of agent names | Agents to skip dispatching. Disabling a **core** agent (`bugs`/`security`) is honored but **announced** on the config-health line (coverage reduced, never silent). |
| `[agents].top_model` | `opus` | `opus`, `fable` | Top-tier model for the two judgment-gating agents (`bugs` + `architecture`) in `/deep-review` — the toml equivalent of `VIBE_CHECK_TOP_MODEL`. |
| `[noise].idiom_floor` | `"medium"` | a band name (`critical` / `warning` / `medium` / `low`) or `off` / `none` to disable | Caps the **`idiom`** category's band at this max, so idioms never block finalize — **active by default at `medium`** (this is the one knob whose default is an active cap). `off` / `none` disables the cap (idioms may then reach any band). `"low"` caps idioms at the `low` band — a **supported** value, NOT a disable: a low-capped idiom still renders, in the report's **Low / Informational** listing. Applies ONLY to `category == "idiom"` and only ever LOWERS a band (never raises one). |
| `[noise].codex` | `"auto"` | `off`, `auto`, `on` (also settable per run via `--codex off\|auto\|on`) | Gates the **Codex (configured default) adversarial pass** in `/deep-review`. `off` never attempts Codex (short-circuits all Codex plumbing). `auto` (default) runs it when Codex is installed, authenticated, and the diff is representable — behavior unchanged from prior versions. `on` uses the same dispatch decision as `auto` but surfaces any skip or failure reason prominently. `/review` never runs Codex, so this knob only affects `/deep-review`, which prints one Codex outcome line per run (joined / skipped: reason / failed: reason / off via config). Orchestrator-only — never enters the score envelope. |
| `[noise].min_confidence` | unset (no filter) | int `0`–`49` (also per run via `--min-confidence N`) | Drops findings whose agent confidence is below N **before** scoring; dropped findings stay visible in the Filtered section (reason "below min_confidence"). Values ≥ 50 are refused — they would silently hide real criticals — and fall back to no filter with a config-health note. From 2.11 this applies to new findings only: a finding raised on an earlier pass that is still unresolved is never dropped by `min_confidence` or a raised threshold. It stays listed as a kept-open row and still blocks finalize until it is verified fixed or you decide on it. |

**Precedence (per knob):** `CLI flag` > `.vibe-check.toml` > built-in default. For `top_model` this reads concretely as **`VIBE_CHECK_TOP_MODEL` (env) > `top_model` (toml) > `opus`** — a shell override still wins over the repo config, coherent with the env-var table above.

**Two layers, don't conflate them.** `thresholds` tunes only the **band labels** — what counts as Critical vs Warning vs Medium. A *separate*, fixed layer decides which banded findings actually surface: `/review` shows findings scoring **≥ 80**, `/deep-review` shows **≥ 70**. This phase does not tune that per-command cutoff. So a band floor set below a command's cutoff (e.g. `critical = 72`) takes effect only under the command with the lower cutoff (`/deep-review`); under `/review` those findings are still banded but filtered out as sub-threshold. That's intended — the config is valid and accepted, not rejected.

#### The `// vibe-ignore` marker

To suppress a specific finding inline, add a **`// vibe-ignore: <reason>`** comment within ±2 lines of it. A `vibe-ignore` **with a reason** suppresses the nearby finding — it joins the existing silenced markers (`eslint-disable`, `# noqa`, `// nolint`, `@SuppressWarnings`, `#[allow(`) and rides the same suppression path.

**The reason is required** — that is what distinguishes `vibe-ignore` from the other markers. A **bare** `// vibe-ignore` (no reason after the colon, or no colon at all) does **NOT** suppress anything; instead it is itself surfaced as a low **suppression-without-reason** finding in the report's **Suppression (audit)** section, so every suppression stays auditable. Write `// vibe-ignore: false positive — validated upstream`, not a bare `// vibe-ignore`.

---

## ✨ Features

### Two Review Modes

| | Quick Review | Deep Review |
|---|---|---|
| **Command** | `/vibe-check:review` | `/vibe-check:deep-review` |
| **Speed** | ⚡ Fast | 🔍 Thorough |
| **Best for** | Pre-commit checks | Before PRs |
| **Top-tier agents** | — | `bugs` + `architecture` (Opus default, Fable opt-in); `impact` + `test-sufficiency` (Opus, always on) |
| **Models** | Sonnet agents, Haiku triage | Top tier above; Sonnet for the rest; Haiku triage; Codex (configured default) adversarial pass when installed |
| **Architecture analysis** | — | ✅ |
| **Impact / blast-radius analysis** | — | ✅ |
| **Intent-doc alignment (GSD)** | — | ✅ |

### What Gets Checked

<table>
<tr>
<td width="50%">

**🐛 Bugs & Logic**
- Null/undefined access
- Off-by-one errors
- Race conditions
- Resource leaks

</td>
<td width="50%">

**🔐 Security (OWASP Top 10)**
- SQL/Command injection
- XSS vulnerabilities
- Hardcoded secrets
- Auth bypass

</td>
</tr>
<tr>
<td>

**📐 Architecture** *(deep only)*
- Pattern consistency
- Abstraction violations
- Circular dependencies

</td>
<td>

**🎯 Project Rules**
- CLAUDE.md / AGENTS.md compliance
- Team conventions

</td>
</tr>
<tr>
<td>

**⚛️ Frameworks (8 agents)**
- React / React Native: hook rules, key prop, stale closures, list virtualization
- Vue, Angular, Express, Electron (security-weighted IPC/preload checks)
- FastAPI: DI misuse, async/blocking discipline, Pydantic gaps, `response_model` exposure
- Claude Agent Skills: SKILL.md quality and plugin wiring

</td>
<td width="50%"></td>
</tr>
</table>

### Smart Filtering

Findings are confidence-scored and filtered so you don't drown in noise:
- ❌ Pre-existing issues (not introduced by your diff)
- ❌ Linter territory (let ESLint handle it)
- ❌ Pedantic nitpicks
- ❌ Intentional changes near `// review-silenced`-style markers

Filtered findings stay visible in a transparency section — nothing is dropped silently.

---

## 📸 Example Output

### Quick Review

```
## Code Review

**Summary:** Reviewed 3 files, 47 lines changed

### Critical (95-100) 🔴
Must fix before committing:

1. **api/auth.ts:23** - SQL injection vulnerability

   User input directly interpolated into SQL query.

   ```diff
   - const query = `SELECT * FROM users WHERE email = '${email}'`;
   + const query = `SELECT * FROM users WHERE email = $1`;
   + const result = await db.query(query, [email]);
   ```

### Warning (80-94) 🟠
Should fix:

1. **utils/parse.ts:15** - Unchecked null access

   `data.user.name` accessed without null check. Will throw if user is undefined.

   Suggested fix: `data.user?.name ?? 'Unknown'`
```

### Deep Review

Includes everything above, plus:

```
### Architectural Notes 📐
- Pattern consistency: ✅ Follows existing patterns
- Test coverage: ⚠️ No tests for new `validateEmail` function

### Impact Analysis 💥
- **Affected files:** `routes/login.ts`, `middleware/auth.ts`
- **Blast radius:** Auth flow — high business impact
- **Breaking changes:** None detected
```

The deep review then runs an **interactive fix loop**: accept a finding and a dedicated fix agent applies the change semantically and commits it atomically.

---

## 🏗️ Architecture

```text
plugins/vibe-check/
├── commands/               # Entry points (/review, /deep-review)
│   ├── review.md
│   └── deep-review.md
├── phases/                 # Orchestration steps shared by both commands (review/, deep-review/, shared/)
├── agents/                 # Specialized parallel reviewers
│   ├── triage.md           # Haiku — fast diff classification
│   ├── bugs.md             # Sonnet; top tier in /deep-review
│   ├── security.md
│   ├── compliance.md
│   ├── architecture.md     # deep only — top tier
│   ├── impact.md           # deep only — Opus
│   ├── test-sufficiency.md # deep only — Opus
│   ├── codex-adversarial.md # deep only — contract for the Codex (configured default) pass
│   ├── fix.md              # applies accepted fixes (Opus)
│   └── language-*.md / framework-*.md
├── scripts/                # stdlib-Python scoring, config, guard and state helpers (pytest-covered)
└── templates/              # Output schema, scoring, false-positive rules
```

The plugin reads from `.planning/` (GSD intent docs) and the repo, but **only writes to `.turingmind/`** — it never touches the `.planning/` namespace. `.turingmind/` is gitignored by default; copy `REVIEW.md` somewhere persistent if you want it tracked.

### Extending

Add a language: copy an existing `agents/language-*.md` and adjust its checklist. Tune detection by editing the relevant agent prompt; tune noise via `templates/false-positive-rules.md`.

---

## ⚠️ Limitations

This is **AI-assisted** code review. It's powerful, but:

- 🔧 **Complements, doesn't replace** SAST tools (Semgrep, CodeQL, Snyk)
- 🔗 Can't trace every complex multi-file data flow
- 🧪 Doesn't run your test suite or type checker as a gate (review agents can run shell commands while investigating — see the next item)
- ✅ **Fixed in 2.11 (known issue in 2.10):** a review agent (`compliance`) was once observed running `git stash pop` in the repo under review. From 2.11, review agents cannot change your repo's git state. A guard refuses any command from a review agent that it cannot prove read-only, across shell, sub-agent, file-edit, notebook and worktree tools. Each review also fingerprints your repo's git state (HEAD, staged changes, stashes, branches/tags, reflog, merge/rebase state) before and after the agents run, and halts the pass without saving anything if it changed. The only agent that commits is the fix agent, and it acts only on fixes you accept. WebFetch and MCP are outside the git-state guard's scope by decision (D-02): the guard protects the reviewed repo's git state only; those tools cannot change it, and their output is treated as untrusted review input like any file content. If you also edit the repo in another window during a review, the pass halts, because the fingerprint cannot tell who changed it.
- ℹ️ **Changed in 2.12 (known tradeoff in v2.10–2.11):** the retune's second rule treated a security bypass inside an unchanged helper your change only calls as a pre-existing gap: counted in the Filtered summary, not listed as a finding. 2.12 replaces it with a three-outcome reachability check:
  - reported when your change newly makes the flaw reachable;
  - sent to Needs verification when reachability can't be established;
  - left out of the findings only when your change adds no new exposure.

  If you are changing auth or validation call sites, still read the Filtered section.
- ⚠️ **Known limitation (v2.12+):** a Needs-verification item you had fixed is re-checked automatically on every later run that reviews changes while the repaired code is unchanged. If a run cannot verify it (no eligible reviewer, no answer, or the file changed again), the report says what happens next run and what you can do; the item stays open until a reviewer confirms the fix or you decide it.
- ✅ **Fixed in 2.14.1 (known limitation in 2.14.0):** a finding you deferred or dismissed in code you had not committed yet, or inside a PR or range review, was asked again on every pass even when nothing changed. It is now asked again only when code near it changed since the last pass reviewed it.
- ⚠️ **Known limitations (2.15.0):**
  - Only the default review and Close out (`--finalize`) were in scope for a live check for 2.15.0; GSD, range, PR, incremental, `--all` and the fix loop are covered by tests only. The release notes say how the live check went.
  - During Close out, a git call slower than 60 seconds leaves that file out of the fingerprints, so a "fix obsolete" verdict on it closes nothing and the finding stays open. Each `--finalize` run fingerprints again from scratch.
  - If the Close out helper itself fails, the message is "I'm uncertain about Finalize mode — finalize_gate.py failed; nothing was written or archived.", and no detail about the failure is recorded anywhere.
  - The unsafe-name stop covers `$`, a backtick, `"`, `\` and line breaks only. Names containing `;`, `&` or `'` are not stopped; this is safe only as long as every pasted name stays inside double quotes.
  - Downgrading from 2.15.0 to 2.14.1 has not been tested. 2.15.0 adds no saved-progress field (`carry_state.py` and `score.py` are unchanged since 2.14.1), so no effect is expected.
- ⚠️ **Known limitations (2.14.1):**
  - The first pass after upgrading from 2.14.0 can still ask each existing decision once more, because reviews saved by 2.14.0 have no record of what they reviewed.
  - On a PR review, if the PR's head moved and its previous head commit is not on your machine, decided findings in the PR are asked again on the next pass.
  - If your working tree, the PR or the range end changes while a review is running, that pass records nothing, so its decisions may be asked once more on the next pass.
  - Each default or GSD review adds a small snapshot of the changed files under `.turingmind/worktree-snap/`, which is never cleaned up. You can delete that folder at any time; the next pass then asks decided findings once more. A review that stops early (for example "No changes to review.") can also leave a small `vc-worktree-snap-*` folder in your system temp directory; no later review uses it.
  - With Git LFS (or another configured clean filter), taking that snapshot runs the filter as `git diff` does, so LFS may store content under `.git/lfs/`.
  - If a reviewer re-reports a finding you already decided under a reworded title, the reworded version is shown as a new finding; your decision on the original is kept.
  - Only the default review was checked live for 2.14.1: a deferral was kept on an unchanged working tree and asked again after an edit 3 lines above it. The GSD, PR and range routes are covered by tests only.
- ⚠️ **Known limitations (2.14):**
  - Plain-English answers name a row only when its title contains every word you used. Wordier references (e.g. "the Browse recovery issue from earlier") get one follow-up question with the likely row as a button.
  - Plain-English answer handling is covered by tests of everything after Claude reads your answer; Claude's own reading of a free-text answer in a live session has not been release-tested.
  - A finding in a new file that git does not track yet is not asked again after you edit near it: `git diff` does not show untracked files, so no edit there counts as nearby.
  - PR reviews stop with an error on PRs above GitHub's diff size limits (about 300 files or 20,000 changed lines) instead of reviewing part of the PR.
  - `--all` reviews do not keep your decisions between runs; each `--all` run starts fresh.
  - After upgrading from 2.13, a finding you already decided may be asked again once, the next time code near it changes.
  - Of the review routes, only the default review and Close out are in scope for a live check this release. The GSD, range, PR, incremental and `--all` routes are covered by tests only, and the PR diff fetch is tested on a saved real PR diff. Whether a live check ran, and its outcome, is stated in the release notes.
  - Downgrading from 2.14.1 to 2.14.0 has not been tested. 2.14.0 ignores the `reviewed_tree` field 2.14.1 adds, so the expected effect is the 2.14.0 re-ask behaviour, not lost data.
  - Downgrading from 2.14 to 2.13 has not been tested. 2.13 ignores the state fields 2.14 adds (for example `nearby_spots`), so the expected effect is that some decided findings are asked again, not lost data.
- ⚠️ **Downgrading from 2.12:** after a 2.12 run, the pre-2.12 state file has been moved aside. Reinstalling 2.11.x starts that review from a fresh pass 1, and a 2.11.x Finalize can still overwrite `REVIEW.md` by its own rules.

For security-critical code, layer this with dedicated security scanners.

---

## 📄 License

MIT — adapted from [`turingmindai/turingmind-code-review`](https://github.com/turingmindai/turingmind-code-review) (also MIT). See [LICENSE](LICENSE).

---

<div align="center">

**[⬆ Back to top](#-vibe-check)**

</div>

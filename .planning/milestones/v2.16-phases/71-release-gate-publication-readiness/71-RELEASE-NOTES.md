Publication-readiness release. 2.16.0 makes Close out and review scope trustworthy (a resumed review asks before it skips anything, every report says what it covered, and saved progress belongs to exactly one review), makes helper and hook start-up safer, and tidies packaging and wording. Reviewers, the scoring formula and scores are unchanged: an archived replay of 170 past runs re-scores with no differences. Not measured: no B3 or holdout run, so there are no 2.16 false-alarm or catch numbers. v2.11 (5/18 · 15/15, MISS) remains the last measured result.

Same behaviour as 2.15.0 except:
- vibe-check keeps a small note, inside your repository's `.git` folder, of the commit each review last covered. A resumed review starts from that commit only if the saved review state matches the note; otherwise it asks you where to start before any reviewer runs and shows what the saved starting point would skip. Scripted runs (with `TURINGMIND_NONINTERACTIVE` set) cannot be asked, so they stop and review nothing.
- Every report has a `Reviewed:` line under its summary that names what was reviewed. Pull-request and range reviews always cover their whole range; saved state never narrows them.
- A GSD phase name that matches two folders, or a short phase id that matches several phases, stops the review and lists the matches. `phases`, `milestones` and milestone folders such as `v1-phases` are refused as phases.
- A range must be two branch names, tags or commit IDs joined by `..` or `...`. One-sided ranges such as `main..` and reflog forms such as `HEAD@{1}` are refused.
- A pull request can be given by number or by web address, and for this repository the two are the same review. A pull-request review runs only when the checked-out commit is the pull request's head; from any other commit it stops before anything is reviewed and says how to check out that commit (for example `gh pr checkout 13`).
- Saved progress belongs to one review: the branch, the pull request, the range as typed, the GSD phase or the `--all` path. A different review that finds it archives it under a name ending `.superseded-<date>`, says so and starts at pass 1. Nothing is deleted, and Close out never closes another review's progress.
- Branches named `feat/a` and `feat-a` are no longer mixed up, and each narrowed `--all` path keeps its own saved progress.
- vibe-check's helper scripts and its git-safety hook ignore Python startup settings (`PYTHONPATH`, `PYTHONSTARTUP`, the other `PYTHON*` variables and per-user site-packages), so a reviewed repository cannot inject Python start-up code into them. Helper calls with an empty or missing path are refused.
- If a review cannot find its own config reader, it says so in one line and runs with default settings.
- The git-safety hook runs as two small checks that verify each other's script. Bash, file-edit and agent calls are blocked when either script is missing, is an empty file or is a directory, when the plugin folder is missing, when the hook takes longer than 10 seconds, or when `python3` is not on your PATH, until you reinstall the plugin or install Python 3.
- A Codex pass that started but did not finish is reported as `✗ Codex failed` with what happened, never as skipped. The one Codex outcome line of a `/deep-review` is now generated from the scored findings and shown directly under the `Reviewed:` line; before, it could be missing. Its counts cover only the findings Codex reported on this pass. The Codex lane is labelled "Codex (configured default)", and Codex's inline steps now work on Python 3.11.
- The `--all` estimate no longer shows a dollar range; the dispatch counts and the time band stay.
- vibe-check needs Claude Code 2.1.328 or later. The tested Python versions are 3.11 and 3.14.

Known limits:
- If the Python 3 command is unavailable on your PATH, Bash, file-edit and agent calls in every session are blocked until Python 3 is installed or the plugin is disabled. This blocking needs Claude Code 2.1.295 or later.
- The git-safety hook cannot notice when both scripts are empty (0-byte) files: calls are then not blocked. Reinstalling the plugin restores the scripts.
- vibe-check needs Claude Code 2.1.328 or later.
- Default, pull-request, range and `--all` reviews left in progress by 2.15.0 are archived the first time you review them on 2.16.0 and restart at pass 1; their open findings do not carry over.
- In a GSD project, a digits-only argument such as `/review 12` is read as a pull-request number, not as phase 12, as in 2.15.0. Give the full phase folder name instead.
- Branches named `feat/a` and `feat-a` share one saved-progress file, so reviewing one archives the other's progress and starts it again at pass 1.
- For a three-dot range such as `main...feat` after `main` has moved, the `Reviewed:` line names `main`'s current tip, not the merge-base the review actually started from. The review itself covers the right changes; only that label is off.
- 2.16.0 was not B3- or holdout-measured; v2.11 remains the last measured result.
- The plugin declares `api.github.com` as the network host it reaches. A GitHub Enterprise host that pull-request reviews reach through `gh` is not declared. (This limit is listed only in these notes.)
- When a review archives another review's saved progress, the notice appears in the closing summary after the reviewers have run, and it does not suggest re-reviewing. (This limit is listed only in these notes.)
- On a later pass of a pull-request review, a finding that is still present can be labelled new instead of still present when a different reviewer reports it this time. The finding stays open. (This limit is listed only in these notes.)
- A plain `/review` on a clean working tree says there is nothing to review, even when commits were made since the last review; those commits are reviewed only together with uncommitted changes. Run `/review <start>..HEAD` to cover them. This is unchanged from 2.15.0. (This limit is listed only in these notes.)
- Running a plain `/review` again on uncommitted changes that were already reviewed runs the reviewers again instead of saying nothing changed. (This limit is listed only in these notes.)
- On a second or later `/deep-review` pass, the count in the Codex outcome line can be off by one in rare cases: a "Needs verification" Codex finding whose code changed or moved, or a kept-open finding Codex reports again. Only that count is affected; the findings themselves are reported as usual. (This limit is listed only in these notes.)
- A pull-request review checks that the checked-out commit is the pull request's head, but not that the working tree is clean. On a later pass with uncommitted edits to a file that has a saved finding, that finding can be reported as fixed. Commit or stash local edits before re-reviewing a pull request. (This limit is listed only in these notes.)

Each fix has a reproduction against 2.15.0 and was verified on 2.16.0 by offline tests and in a real Claude Code session; the Codex outcome line's counting rule on later passes is verified by offline tests only.

Full list in the README.

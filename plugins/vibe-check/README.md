# vibe-check

vibe-check adds two code-review commands to Claude Code. Each review runs several specialist reviewers in parallel, scores and filters their findings so only well-supported ones reach you, and applies a fix only when you accept it.

## Install

Claude Code 2.1.275 or later can install it in one step:

```
/plugin install vibe-check --marketplace thejuran/marketplace
```

On any version you can add the marketplace first, then install:

```
/plugin marketplace add thejuran/marketplace
/plugin install vibe-check@thejuran
```

## Commands

- `/vibe-check:review` — a fast review before you commit. It reviews your uncommitted changes by default, or a commit range you name.
- `/vibe-check:deep-review` — a thorough review before you open a pull request. It adds architecture, impact and test-sufficiency reviewers and, when set up, an optional Codex second opinion.

## Setup — required and optional

**Required**
- Claude Code 2.1.328 or later, installed and signed in.
- A git repository with changes to review.
- A Python 3 interpreter on your PATH. vibe-check's helper scripts and its git-safety hook run on it; nothing else needs installing (standard library only). If the Python 3 command is unavailable on your PATH, the safety hook cannot start and Claude Code blocks Bash, file-edit and agent calls in every session until Python 3 is installed or the plugin is disabled. This blocking needs Claude Code 2.1.295 or later. The plugin's network disclosure needs Claude Code 2.1.328 or later. Tested on Python 3.11 and 3.14 — the versions the project's CI runs on every pull request. Versions below 3.11 are not supported: there the `.vibe-check.toml` settings file is ignored, defaults apply, and each review shows a one-line notice.

**Optional**
- Codex second opinion (`/deep-review` only). Needs the `codex@openai-codex` Claude Code plugin, the Codex CLI installed and signed in (run `/codex:setup`, then `codex login` if it asks), Node.js 18.18 or later, and `timeout` or `gtimeout` from GNU coreutils for the 300-second watchdog (on macOS: `brew install coreutils`). When it runs, your diff is sent to OpenAI through your own Codex account, using whatever model your Codex is configured to use; vibe-check passes no model and reads no Codex settings. Codex usage is not included in anything vibe-check says about cost and is subject to your plan or billing arrangement. If any piece is missing, `/deep-review` continues without Codex and prints one line saying it was skipped or failed, and why.
- GitHub CLI (`gh`), signed in — only for reviewing a pull request by number or URL; it fetches the PR's diff.

## What it runs, sends and fetches

vibe-check runs local Python helper scripts and git commands in your repository. It installs a PreToolUse hook that limits vibe-check's own review agents to read-only git: they may not write files, spawn agents or switch worktrees.

When the plugin is installed correctly the hook never affects the main session or other plugins' agents. When either of the hook's two scripts is missing, is an empty file or is a directory, when the plugin folder is missing or empty, when the hook takes longer than 10 seconds, or when the Python 3 command is not on your PATH, Bash, file-edit and agent calls in every session are blocked until the plugin is reinstalled or Python 3 is installed; the full documentation gives the reinstall steps. If both scripts are empty files, calls are not blocked. Blocking when the hook takes longer than 10 seconds or Python 3 is missing needs Claude Code 2.1.295 or later. These are the tested cases only; it is not a check of the scripts' contents.

`/deep-review` may run the optional Codex companion, which sends the diff under review to OpenAI through your own Codex account. Pull-request reviews call the GitHub CLI (`gh`) to fetch the pull request's diff from `api.github.com`, or from your GitHub Enterprise host if your repository lives there. Nothing else is sent anywhere by the plugin itself; the reviewers run as Claude Code agents in your own session.

## Helper safety and prerequisites

vibe-check prevents reviewed repositories from injecting Python startup code into its helpers and refuses helper calls with empty or missing paths. It trusts your Python interpreter and virtual environment, along with your Git and Node installations and configuration; it does not sandbox those prerequisites.

## More

- [Full documentation](https://github.com/thejuran/vibe-check#readme)
- [Measured results for v2.11](https://github.com/thejuran/vibe-check/blob/main/plugins/vibe-check/docs/efficacy/RESULTS-v2.11.md)
- [Issues](https://github.com/thejuran/vibe-check/issues)

The last measured release is v2.11; the current release has not been measured.

## License

MIT

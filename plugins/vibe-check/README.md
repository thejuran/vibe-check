# vibe-check

A Claude Code plugin that adds two code-review slash commands — a fast pre-commit pass and a deep pre-PR pass.

## Helper safety and prerequisites

vibe-check prevents reviewed repositories from injecting Python startup code into its helpers and refuses helper calls with empty or missing paths. It trusts your Python interpreter and virtual environment, along with your Git and Node installations and configuration; it does not sandbox those prerequisites.

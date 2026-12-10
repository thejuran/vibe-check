# Phase 69 deferred items (out of scope, logged during execution)

## 69-04

- **agents/fix.md sibling fence reads `$GUARD_PY` and `$GREPO` bound in the step-0 fence.** The "Siblings discovered later" fence (`if [ -f "$GUARD_PY" ] && python3 -E -s "$GUARD_PY" --root "$GREPO" --path "<sibling-path>"`) has no resolver lines of its own, so in a fresh Bash call both variables are empty and the fence refuses (fail closed: guard.py's `refused: empty root`, or the `[ -f ]` arm). Safe, but a multi-site fix whose sibling is found after step 0 is always recorded `errored`. Agent files are outside `test_cross_call_vars.py`'s scan (its KNOWN_LIMITS), which is why this was not flagged. Found while building the BoundVarBehavior usable-path row (the test sets `GREPO` and `GUARD_PY` in the environment to exercise the fence's own logic). Not a HELP-02 defect; candidate backlog item.

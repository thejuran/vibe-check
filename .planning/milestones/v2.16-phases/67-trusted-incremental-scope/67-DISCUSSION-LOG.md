# Phase 67: Trusted incremental scope - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in 67-CONTEXT.md.

**Date:** 2026-11-19
**Phase:** 67-trusted-incremental-scope
**Areas discussed:** How trust is established, Untrusted saved commit, Upgrading open reviews, Showing the range

## How trust is established
| Question | Options | Selected |
|---|---|---|
| How to decide a saved commit is genuine? | Private copy in .git (rec) / Ask on every resume / Distrust only if committed | Private copy in .git |

## Untrusted saved commit
| Question | Options | Selected |
|---|---|---|
| What happens when the saved commit is unconfirmed? | Stop and ask (rec) / Auto-widen then tell / Refuse with instructions | Stop and ask |
| Does "use saved anyway" persist? | Yes, remember it (rec) / No, ask each time | Yes, remember it |
| Default-mode wider choice | Branch point with main (rec) / Start a fresh pass 1 / Offer both | Branch point with main |

## Upgrading open reviews
| Question | Options | Selected |
|---|---|---|
| First post-upgrade pass on an open review | Ask once like any untrusted state (rec) / Trust once then protect / Start over at pass 1 | Ask once |

## Showing the range
| Question | Options | Selected |
|---|---|---|
| Where to show the range | Every review, one line (rec) / Only resumed passes / Resumed + card | Every review, one line |
| Say why when non-normal? | Yes, short reason (rec) / No, just the range | Yes, short reason |

## Claude's Discretion
Private-copy location/format/keying, exact wording, main-branch detection and the branch-point-equals-HEAD edge, and whether the range is persisted beyond `diff_range`.

## Deferred Ideas
None.

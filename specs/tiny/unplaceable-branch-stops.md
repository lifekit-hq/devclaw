# TinySpec: a goal whose branch cannot be placed stops with the fact

**Branch**: fm/iss-dc-1159
**Date**: 2026-12-13
**Status**: in review
**Complexity**: small (one task-row read, one condition on the existing stop, no schema change)
**Issue**: #1159 (found while shaping #1155, refs #1152)

## North-star case

- **Failure moved**: *stopped when it shouldn't* (idle for ever, silently).
- **Number that shows it**: goals with 4 or more consecutive
  `workspace prep failed` rows and no `block` record; target zero.
- **Cut when**: live rows show no run of 4 in the last 30 days. Not measured
  when this was built: no live data was read, so there is no baseline.

### Verdict (north-star): ADMIT

- axis: stopped. Owner after: fewer actions. They no longer have to find the
  idle goal; they get one ping, and none when fleet-policy resolves it.
- domain: protocol (the existing stop). Order: a fact on the thread; no
  instruction can help, because no session runs.
- class: a retry of work that never reaches the worker has no end, so nothing
  says it is stuck. Boundary: the workspace breaker, the INTERRUPTED retry, the
  `unleased` stall and the stop path already sit there, so this adds none: the
  retry ends in the existing `_block`.
- weight: one constant, one read, one stall kind; no table, column, counter or
  env var; reversible in one PR.
- SE: the store reads its own rows, the goal layer decides. AI-eng: no new
  cognition, no prompt line, zero sessions once blocked.
- next week: a goal that cannot be placed has a `devclaw:block` comment with the
  git or treehouse error instead of a growing run of identical rows.

## What

When the newest 4 task rows of a goal all failed `workspace prep failed`, the
tick stops it through `_block`: the error posted, `fleet-policy decide` filed,
one ping.

## Context

A branch that cannot be placed ends as `INTERRUPTED`, and an interrupted session
is followed by a fresh one. The breaker only spaces the attempts out, so a
leftover lock file failed for ever with no comment, ping or stall.

## Requirements

1. The stop fires on the 4th consecutive row: the 3 that trip the breaker plus
   the first after its hold. Lease failures carry the same prefix and count too.
2. The count is read from task rows. Any other outcome among the newest 4 means
   no stop.
3. A resume keeps the session's kind: an unplaced review stays a review.
4. `workspace prep failed` is in `OWNER_STALLS`.
5. After the owner answers, one more failed placement stops again at once: the
   run of failures was never broken.
6. `devclaw/goal` plus `devclaw/prompts` stays within 1,500 lines.

## Plan

`state_store/goals.py` reads the rows; `goal/tick.py` asks before it retries an
interrupted session.

## Rejected

- A counter or column on the goal: the rows already say it (pillar 5).
- Ending the breaker's hold in a stop: it is keyed by workspace and lives in the
  queue, which does not post or file.
- Removing the leftover lock: that is #1155, a separate change.

## Tasks

- [x] The row read and the stop.
- [x] Tripwires in `tests/test_goal_tick.py`.
- [x] `docs/architecture.md`, `docs/flows/task-execution.md` and their index rows.

## Done when

The `## Done when` list of #1159.

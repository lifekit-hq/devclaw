# TinySpec: a tick that cannot read an issue or its thread does nothing

**Branch**: fm/iss-dc-1151
**Date**: 2026-12-13
**Status**: in review
**Complexity**: small (one reader contract, the tick's handling of it, no schema change)
**Issue**: #1151 (shaped under #1098)

## North-star case

- **Failure moved**: *ran and produced garbage* (a merge without the owner's
  word; sessions on an unchanged world).
- **Number that shows it**: with `gh` answering HTTP 502 for the issue or its
  thread, `merges=[]`, no new comment or ping, and 1 session.
- **Cut when**: it needs stored state, a retry counter or a new mechanism.

## What

The world read returns the whole world or raises `IssueError`: a failed issue
or comment read is never read as empty. The tick ends `unreadable`; a queued
row requeues.

## Context

An empty issue list made a hard-to-reverse contract classify as reversible, an
empty thread posted a stop twice and counted the fleet and fix-round bounds as
zero, and one blip cost two sessions (the fingerprint moved, then moved back).

## Requirements

1. A tick where any read fails spawns, posts, files and merges nothing, leaves
   `last_seen` unchanged and records the `unreadable` stall; a stall that waits
   for the owner is kept instead.
2. `brief_for` refuses on a failed comment read as on a failed issue read.
3. A re-read that fails after the tick posted a record spawns nothing on that
   tick. The next tick starts the session the record owes, posting and filing
   nothing again; a NOT-achieved verdict still hands over its unmet clauses. An
   owner instruction newer than the record makes that session a coding session,
   never a review.
4. `devclaw/goal` plus `devclaw/prompts` stays within 1,500 lines.

## Plan

`goal/world.py` and `goal/github.py` raise; `goal/tick.py` catches once, around
the whole tick. A `decided` or `scope` record that names the last session and
the current head means no session ran since it was posted: the thread already
says so, so nothing is stored.

## Rejected

- A `strict` flag per caller: an empty thread is never a safe answer, so there
  is one behaviour.
- Leaving the next tick as it was after a failed re-read: it files the stop
  again, or blocks `SCOPE_EXCEEDED` before the one correction was delivered.

## Tasks

- [x] Strict reads, one catch in the tick.
- [x] The owed session and the already-posted refusal.
- [x] Tripwires in `tests/test_goal_tick.py`.

## Done when

The `## Done when` list of #1151.

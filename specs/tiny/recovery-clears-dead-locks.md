# TinySpec: recovery clears the dead process's git locks

**Branch**: fm/iss-dc-1155-fix
**Date**: 2026-12-13
**Status**: in review
**Complexity**: small (one startup step, one `git add` flag)
**Issue**: #1155

## North-star case

- **Failure moved**: *stopped when it shouldn't* — a goal stuck on a dead
  process's lock.
- **Number that shows it**: task rows failing `workspace prep failed` with a
  `.lock` in the message after a restart; target zero. No baseline.
- **Cut when**: a goal that cannot be placed stops loudly (#1159) and the rows
  show no such failure in 30 days.

## What

- `recover()` removes `index.lock`, `HEAD.lock` and
  `refs/heads/<target_branch>.lock` for every orphaned row with a target branch,
  review rows included, before any snapshot, and logs each path removed.
- A snapshot commits every file git can add and logs what it skips.

## Context

A restart during a git write leaves a lock. Placement under it fails for every
fresh session and tells nobody, and removing a `HEAD` or ref lock by hand then
drops the uncommitted work. The host runs one devclaw container, so a restart
leaves no live git process (`deploy/entrypoint.sh` clears stale no-mistakes
files on the same reasoning). Owner call: yes, at startup only.

## Requirements

- Paths come from `git rev-parse --git-path`: in a linked worktree the index and
  HEAD locks are per-worktree and the ref lock is in the shared git dir.
- Nothing else in the host removes a lock.
- `git add -A --ignore-errors` exiting 1 is a partial stage, not a failure.

## Rejected

- Refusing placement and never cleaning an unsnapshotted tree: the goal stays
  stuck until someone removes the lock by hand.
- Removing locks before every placement: while the server is up, a dead session
  does not prove its git commands are dead.

## Consequence accepted

- An unreadable file can still be lost.
- A second devclaw process started against the same state could lose a live
  lock; `recover()` already resets its rows.

## Tasks

- [x] `task_git.py`: lock removal; snapshot past paths git cannot add.
- [x] `task_queue.py`: remove locks before the startup snapshots.
- [x] `tests/test_unpushed_work_survives.py`: real git.
- [x] `docs/architecture.md`, the #1152 tinyspec.

## Done when

- With each of the three locks planted, the next session after `recover()` sees
  the tracked edit and the untracked file.

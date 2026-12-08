# TinySpec: goal stops reach the owner through fleet-policy `decide`

**Branch**: fm/iss-dc-1064
**Date**: 2026-12-08
**Status**: in review
**Complexity**: small (one new module, the tick's one stop function, deploy wiring)
**Issue**: #1064 — goal blocks reach the owner through fleet-policy decide with matrix rows

## North-star case

- **Failure moved**: *ran but needed the owner*. Every goal stop pinged the
  owner with "reply on the thread or decide()", including stops the fleet's
  decision matrix already answers (a red CI is a fleet fix under M7/M8; an
  out-of-scope file inside an approved goal is an implementation choice under
  M17). W45: 6 blocked sessions and 4 owner decisions; W46–W48: 0. The stops
  had not gone away; they just went unanswered.
- **Number that shows it**: owner pings per goal stop. Before: 1 for every
  stop. After: 0 for a `recorded` or `refused-ruled` verdict, and 1 (with the
  call id and rows) only for a boundary, a conflict or a no-row call. Each stop
  leaves one `p16.jsonl` line with actor `devclaw`.
- **Cut when**: rulings resume goals that then stop again on the same kind
  twice in a row on most goals, which means the matrix answer is wrong for
  devclaw. The resume bound already turns the third stop into an owner call.

## What

- `devclaw/fleet.py` files a stop with `fleet-policy decide` through the
  kit-relay `devclaw` sender (lifekit-stack#727). It runs
  `ssh -F $DEVCLAW_DECIDE_RELAY relay decide <rid>`, sends a JSON envelope on
  stdin and gets one `kit-relay-decide.v1` verdict line back.
- `_block` in `tick.py` calls it for every stop:
  - `recorded` and `refused-ruled` post a `decided` record
    linking the call and spawn the session the stop would have waited for.
  - Anything else blocks as before, with the call id and rows in the block and
    the ping.
- The H1 merge-edge classification moves out of `goal/blast.py` into
  `fleet.py` and honours H1's verified-result deletion: a clause whose whole
  text deletes the dead code, the backup copies or the merged branches is not
  hard. A clause ends only where an unindented list item or a blank line
  starts, so a same-line sentence or a wrapped line stays in the clause and
  keeps it hard. Every migration word and every migration path stays hard, an additive
  migration with a down step included (narrowed by the firstmate ruling, M6).
  In doubt the change is hard.

## Decisions

- **Rows per stop:**
  - Self records under M7 and M8: a red CI after a green local verify, DONE
    without a PR, and an unreadable review.
  - A call under `fleet.implementation-choice`: SCOPE_EXCEEDED, with rows M17
    and M4.
  - A boundary call on H1, which never resumes on a ruling: a hard-to-reverse
    merge.
  - A no-row call naming the rows looked at: everything else (a session
    question, a done-gate question, a refusal after the fix rounds). A done-gate
    question never resumes on a ruling: a fresh review cannot see it.
- **Bounded:**
  - At most `FIX_ROUNDS` (2) fleet resumes per stop kind since the owner last
    spoke, counted from the `decided` records on the thread (pillar 5, the
    thread is the counter).
  - The next stop of that kind is filed as a no-row call and waits for the
    owner.
- **Fail closed:**
  - An unset relay, a missing ssh_config, an ssh failure, a refusal or an
    unreadable line all block exactly as before.
  - Only a well-formed `recorded` or `refused-ruled` verdict resumes a goal. A
    `refused-repeat` may be a question still open with the owner, so it stops.
- **Request id:**
  - Format: `dc-<goal>-<why>-<n>`, where n counts this kind's records on the
    thread.
  - A replay of the same stop gets the relay's recorded verdict.
  - The subject carries a number derived from the rid. fleet-policy's repeat
    check treats subjects with different numbers as different things, so one
    goal's ruling never answers another's stop.
- **Credential:** `DEVCLAW_DECIDE_RELAY` is host-only (`agent=False`), so it is
  stripped from the session env and never moves the fingerprint.
- **Rejected alternative:** calling fleet-policy directly. devclaw runs in a
  container with no route to the host CLI. The kit-relay forced command is the
  narrowest door, and it accepts only `decide`.

## Tasks

- [x] `devclaw/fleet.py`: classify with H1's verified-result deletion, envelope, decide, Ruling
- [x] `_block`: file, resume on a ruling (bounded), else block with the call line
- [x] `World.blocked` counts a `decided` record; `World.decided(why)`
- [x] The scope gate skips a head the fleet ruled on
- [x] Deploy: openssh-client, the key dir mount, `host.docker.internal`, `DEVCLAW_DECIDE_RELAY`
- [x] Tripwires:
  - verdict → resume or stop
  - the resume bound
  - a fail-closed relay read
  - H1 exceptions merge
  - the host-only credential
- [x] Docs:
  - AGENTS.md and the constitution (red CI no longer stops outright)
  - architecture
  - delivery
  - CONTEXT
  - env-vars
  - the self-deploy runbook

## Done when

- Each block calls `decide` through the kit-relay `devclaw` sender with the
  rows it rests on.
- A refused-ruled or self verdict resumes the goal and links the record. Red CI
  and DONE without a PR are fleet fixes (M7, M8). SCOPE_EXCEEDED inside the
  goal is `fleet.implementation-choice`.
- Only a boundary, conflict or no-row verdict pings the owner, with the call id
  and rows.
- `blast` "hard" honours H1's verified-result deletion; the additive-migration
  exception was dropped by ruling, so every migration waits for the owner.
- On the server, a blocked goal replayed on the shakedown project leaves a
  `p16.jsonl` line with actor `devclaw` and rows. This is the operator step in
  the self-deploy runbook.

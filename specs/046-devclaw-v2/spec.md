# Feature Specification: devclaw v2 — thin Python, model reasoning

**Feature Branch**: `046-devclaw-v2`

**Created**: 2026-09-13

**Status**: DRAFT — owner: Denys, date: 2026-09-27 — direction ruled 2026-09-10/13; the build is the one 2.0.0 PR. Eight pillars confirmed. This page is
the whole spec: Denys reads it before any Python exists. No plan.md/tasks.md — the build is
ONE big-bang PR whose review is this page.

**Input**: Denys, 2026-09-10: "It should be simple, but it should be sharp. Clear separation
between programmatic things which are determined, and things that can be reasoned by a
model. Some Python and some reasoning. That's it." And 2026-09-13: "we rely too much on
Python and too little on model reasoning — it should be a thin layer of software and the
heavyweight should be model reasoning."

## North-star case *(mandatory — constitution 2.9.0)*

- **Failure moved**: **ran but needed the owner** first, **stopped when it shouldn't**
  second. Both are produced by the same thing: a host that classifies a failed night into a
  typed hold and waits, instead of handing the night back to an engineer.
- **Number that shows it**: owner verbs per achieved goal **3.24** and clean cycles **4 of
  11** (`get_scorecard_metrics`, 2026-09-07); fs-431: **13 blocks, 5 owner verbs in 8 days**,
  closed by hand 2026-09-10. Fix commits per week **2 → 16 → 16 → 23 → 27** (git, weeks
  ending 2026-08-14 → 2026-09-11) while the goal layer grew **350 → 17,022 lines**; the
  2026-08-18 amputation (−2.4k) regrew +5.6k in three weeks. A converging system shows the
  opposite curve.
- **Cut when**: after 14 nights on v2, owner verbs per achieved goal or wedges are not
  below v1's last read → the VPS rolls back to tag `v1.2.0` and this spec is marked FAILED
  with the reason. A second cut: the v2 goal layer exceeds its size guard → the PR that
  grew it is the defect, not the guard.

## The root, named once

The host grew a **second brain**. August cut the eight LLM brains; a **mechanical** one
regrew in their place — twelve `blocked_kind`s, heal budgets, backoffs, holds, churn and
progress counters, conflict routing, typed Problems — because every failed night became a
host type (the line moved 2026-07-13, harden-loop #228–#238). Each type is a **copy of a
fact GitHub, CI or the worker already holds**, and every copy drifts (spec 045 fixed one
drift at four call sites). v2 has one actor that reasons — the session — and a host that
reads the world fresh and holds nothing it concluded.

## The pillars (confirmed 2026-09-13)

1. **Two actors, one line.** Python decides what is determined; the model reasons everything
   else. The line is written down in one place (this page + the session prompt); the layer
   that holds it fits one afternoon of Denys's reading. A size guard fails the build when it
   stops fitting.
2. **Software owns five things.** Safety (sandbox, credential strip). Money (quota pause and
   resume; a per-goal daily session cap read from task rows). State (single writer, CAS).
   Verdict (CI green on the delivered head + one grounded done-gate). Protocol (issue in,
   PR out; `decide`, `cancel`). Python outside these five needs a written reason.
3. **The issue is the contract.** One schema, end to end, done-gate included. The host never
   triages, grades or rewrites it.
4. **The session is the engineer.** One generic prompt. The REPOSITORY's own planning
   harness, read from `.devclaw/workflow.md` and derived from the repo on the first run —
   devclaw bakes no scaffold and names no planning tool (ruled 2026-09-14). Recovery
   = read the repo, the PR and the CI, and continue, the way a developer does on Monday. The
   only exits are a delivery, a done proposal, or `BLOCKED` with one question.
5. **The host holds no derived state.** It stores decisions, the quota pause, and the
   **last-seen world fingerprint per goal** — nothing else. A fingerprint is an observation
   (losing it costs one session), never a judgment (losing a hold cost fs-431 days). No
   failure kinds, no budgets, no holds, no counters. The day the fingerprint needs a field
   that encodes meaning ("conflict seen twice"), it is a hold again.
6. **Zero tokens when nothing changed.** Reading the world is free. A session is spawned
   only when the fingerprint moved.
7. **Done is never the agent's word.** The one place fail-closed survives.
8. **The owner acts only on decisions.** A failed night becomes a fact handed to the session
   or a line in its prompt — never a host mechanism, never an owner verb.

## 1. The tick rule (the whole control plane)

Every ~15 min, for every goal that is not closed or cancelled:

```
if account quota is paused           → nothing            (money)
if a session is running for the goal → nothing
if sessions today ≥ cap (task rows)  → nothing, log once  (money; the ONE brake)
world = fingerprint(
    PR: exists?, head sha, state (open|merged|conflicting),
    CI rollup for that head (green|red|pending|none),
    last comment id on the issue/PR that MENTIONS @devclaw, ← the owner's ONE input channel
    the PR's check history (red rollups per head),      ← the one-retry rule reads this
    credentials the registry probes green)             ← an env gap wakes on the fix, no verb
last = last session's exit line (task row: DELIVERED | DONE | BLOCKED | NOTHING | INTERRUPTED)

if PR merged                         → close the goal      (protocol)
if last == INTERRUPTED               → spawn               (quota/timeout: resume, no wait)
if last == DONE:
    CI pending                       → nothing             (the world will move)
    CI green, no verdict yet for sha → done-gate: evaluator over the repo vs the contract
                                       achieved → squash-merge (spec 025 stands) → close
                                       not achieved → BLOCKED with the finding (no retry)
if CI red on the delivered head      → BLOCKED with the CI log vs what ran locally (no retry)
if last == BLOCKED                   → lane released to the next goal; nothing until a
                                       @devclaw comment arrives (the night goes on elsewhere)
if world == goal.last_seen           → nothing            (pillar 6; BLOCKED waits here)
else                                 → spawn ONE session with the world as facts
                                       goal.last_seen = world  (written at spawn)
```

That is the entire state machine. **GitHub is the state**: gate verdicts are PR comments,
`BLOCKED` questions are issue comments, `decide` writes an issue comment. The host never
routes on *why* the world changed — the session reads why.

What v1 typed, v2 reasons: a red CI, a conflicting PR, a dependabot bump in the range, a
partial implementation, a lost branch, a repeated failure. A `BLOCKED` with no answer yet
is an unchanged fingerprint: zero tokens for as long as it takes, and the owner's answer is
the one thing that wakes it.

**No retries — fix the system, not the attempt** (ruled 2026-09-13, Denys: "why does the
agent push something that is going to be red?"). The sandbox runs what CI runs BEFORE the
push: the host installs a git `pre-push` hook in the goal checkout that runs `.devclaw/verify`,
and the session derives that script from the project's own CI workflows on its first run and
commits it (repo memory; reviewed in the PR). A push that fails it never leaves the sandbox —
the session sees the errors and fixes them as its own work. So a red CI on a delivered head is
by definition an ENVIRONMENT gap (a secret, a service, an OS difference the sandbox lacks):
nothing a second session in the same sandbox can fix → the goal blocks at once with the CI log
next to what ran locally, and the owner decides. Same shape for the done-gate: the session
runs the evaluator's rubric over its own repo before proposing `DONE` (the pre-push of done);
a NOT-achieved verdict gets no blind retry: a bounded correction round per verdict, briefed with
its unmet clauses (at most 2 since the owner last spoke), then the goal blocks with the finding. Both stops are Python (verdict/money domain) read from the PR,
never a counter. **The number**: red CI after a green local verify, per delivery — every one
is a gap in `.devclaw/verify` or the sandbox image, fixed once for the repo.

**A blocked goal never blocks the night** (ruled 2026-09-13): `BLOCKED` releases the project
lane to the next queued goal, and the session is told to take a stated default for any
reversible choice and block only on scope or irreversible design.

**The owner's one channel is a mention** (ruled 2026-09-13): only a comment that mentions
`@devclaw` on the issue or PR is an instruction; `decide` writes one. Other comments are
discussion the session may read but nothing wakes on.

The exit line is NOT in the fingerprint: a session that pushed nothing and said DELIVERED
changed nothing, so nothing spawns — the world, not the session's word, is the trigger.
On every session end, however it ended, the host commits what is left in the checkout
(the span, spec 013/045) so an interrupted session's WIP is the next session's starting
point.

**Measured at this seam**: a session that starts and finds nothing to do (exit line
`NOTHING`) is a fingerprint defect. It is the seam's only number.

## 2. The session prompt (one markdown file, the only instruction the host gives)

```
You are the engineer on this goal. Contract: issue #{issue} (full text below). Repo: ./
on branch {branch}. PR: {pr_state} (#{pr} at {sha}; CI {ci}; failing checks: {checks}).
Since the last session: {@devclaw comments — owner decisions, gate verdicts, CI log}.
Last session ended: {exit line}.

Do the next thing a developer would: if the PR conflicts or CI is red, fix that first;
read .devclaw/workflow.md and follow it — if it does not exist this is the first run on
the repository, so derive it from the repository and commit it; otherwise continue what
THIS branch added and take the next unfinished piece. Read .devclaw/ first and
leave your notes there. Verify locally before pushing. Do not merge. Do not edit CI or
gate inputs. Do not ask for anything you can find in the repo. For a reversible choice take the
sensible default, say so in the PR, and continue; BLOCK only on scope or irreversible
design. Before you push, `.devclaw/verify` must pass — it runs what CI runs, and on your first run
you derive it from the CI workflows and commit it. Before you say DONE, review the repo
against the contract the way the done-gate will. A red CI or a gate refusal after that is
not yours to retry: the goal stops and the owner decides.

End with exactly one line:
  DELIVERED: <what landed on the branch>
  DONE: <why the contract is met>          (a proposal; the done-gate decides)
  BLOCKED: <the one question the owner must answer> — and the default you would take
  NOTHING: <why there was nothing to do>   (this is a devclaw defect; say why)
```

## 3. The delete list — and what earns its way back

**Start from an empty package.** Nothing from v1 is kept by default; a file is copied in
only when a pillar names its job **and Denys has read it**.

| v1 (lines) | v2 | Pillar |
|---|---|---|
| `devclaw/goal/` 17,022 — tick, guards, settle, done-gate routing, problems, decisions, pins, churn, holds, admission lint, intake grading | **rewritten**, target ≤ 1,500 (size guard) — create/cancel/decide, the tick rule, done-gate call, fingerprint | 1, 5 |
| `devclaw/queue/` settle routing 2,045 | execute + settle to a task row; no routing | 2 (state) |
| `devclaw/server/` 5,056 · 48 tools | ~12 tools: `create_goal` `cancel_goal` `decide` `get_goal` `list_goals` `get_status` `get_events` `register_project` `list_projects` `doctor` `set_run_schedule` `clear_usage_pause`. Gone: steer/resume/correct/strictness/verify_cmd/intake grading/scorecard/loop_health/problems/holds | 2 (protocol), 8 |
| tables: 27 (`goal_*` ×12, problems, pins, spans, ledgers) | `goals`, `decisions`, `tasks`, `events`, `usage_pause` | 5 |
| `devclaw/doctor/` 2,133 | only checks on state that still exists | 2 |
| `specs/` 41 numbered + 74 tiny | leave the tree (git keeps them); this page + the constitution rewritten | "in the tree = alive" (#905) |
| `tests/` 99 files, 29,626 lines | tripwires for the five domains only; the ratchet is symmetric | testing rule |

**Expected survivors** (whitelist candidates, byte-for-byte unless Denys strikes them):
`engine/` (sandcastle, host, workspace) · `runner/` (ACP runner, skills) · `credentials.py`
· `task_change.py` (the span) · `state_store/` (event log, CAS) · `delivery/` · `llm_call.py`
+ `cognition.py` (the OAuth strip) · `prompts/goal-evaluator.md` · `quality/` only the
always-hard `change_class` · `loom/limits` (quota pause) · `config.py` · `server/http`,
`lifecycle`, auth · self-deploy.

## 4. The cutover

1. Merge release PR #862 → **`v1.2.0` is the freeze**: the VPS rollback point and the
   historical record. Nothing after it touches the old goal layer, not even a fix; a night
   that fails before cutover waits.
2. **One branch, one PR**, `BREAKING CHANGE:` footer → release-please cuts **2.0.0**.
   `CLAUDE.md`, `AGENTS.md`, `ARCHITECTURE.md`, the constitution and `docs/` rewritten in
   the same PR to the new shape.
3. **Live**: one self-deploy of 2.0.0; open goals recreated as pointers against the new
   tables (the "goals are durable, cancel + recreate" doctrine). The v1 DB stays on disk
   under the tag for 7 days, then goes.
4. **After** (the discipline that makes it stick): a failed night becomes a fact in the
   prompt or a line in the skill — never a host type. Two guards fail the build: the goal
   layer's size, and any new column that names a failure kind, budget or counter.

## 5. Use cases — the expectation for each (the shakedown, 2026-09-13)

Every case names: what happens when it goes well · what happens when it does not · what the
owner sees and does · tokens. "Owner: none" is the design target; an owner action that is not
a decision is a defect.

| # | Case | Goes well | Goes wrong | Owner | Tokens |
|---|---|---|---|---|---|
| 1 | **Create a goal** from an issue | goal row + lane; first tick spawns | no repo/project registered → refused at create; issue unreadable or no done section → the SESSION blocks with the question, the host never grades | decide only | 0 until spawn |
| 2 | **First session** (plan) | `.devclaw/workflow.md` derived from the repo and committed (with `.devclaw/` un-ignored if it was), increment 1 landed, host opens the PR, `DELIVERED` | undecided design choice in the contract → `BLOCKED: <question> — default: <x>` before any implementation | `decide` (or "take your default") | 1 session |
| 3 | **Next increments** | each session takes the next unfinished task; `DELIVERED`; CI runs in parallel | session times out / context exhausted → host commits WIP, `INTERRUPTED`, next tick resumes from the repo notes | none | 1 session each |
| 4 | **CI red** on the delivered head | should not happen: the pre-push hook ran CI's checks in the sandbox | host blocks the goal at once with the CI log next to the local run — an environment gap, fixed once per repo (verify script or image), never retried | decide: fix the gap, then `@devclaw` | 0 |
| 5 | **Merge conflict** with main | `conflicting` → session merges main, resolves, pushes; the span excludes main's paths (spec 045) | a conflict the contract does not settle → `BLOCKED` | decide | 1 session |
| 6 | **Done proposal** | the branch ships through no-mistakes, the one review gate, first; `DONE` + CI green → evaluator once for that sha → achieved → squash-merge → close; one "closed" notification | not achieved → a bounded correction round per verdict (at most 2 since the owner last spoke), briefed with its unmet clauses; still refused → host blocks with the finding for the owner | read the merged PR; `@devclaw` on a block | 1 eval call |
| 7 | **Gate-input edit / binary** (`change_class`) | never happens: the prompt forbids it and the pre-push hook refuses it | a push that touches CI inputs never leaves the sandbox; the session sees why | none | 0 |
| 8 | **Quota / rate limit** mid-session | pause until reset, WIP committed, `INTERRUPTED`; resumes on the first tick after reset; one ping | — | none | 0 while paused |
| 9 | **Auth expired** | same pause, "re-login" ping, fixed 15-min re-probe, auto-resume | — | re-login (a credential is a fact, not a verb) | 0 |
| 10 | **Provider outage** (529 / server_error) | same pause, re-probe every tick, no escalation, ends on the first productive session | — | none | ~0 |
| 11 | **BLOCKED, waiting** | issue comment + one ping; the LANE moves on to the next goal so the night continues; zero tokens for this goal until a `@devclaw` reply | reversible choices never block (the session takes a stated default); a goal blocked on scope shows the question AND the default in `list_goals` | `@devclaw` reply / cancel | 0 |
| 12 | **Env gap** (`BLOCKED: env — needs <credential>`) | credential added → registry probe green → fingerprint moved → wakes, no verb | gap names nothing probeable → owner decides | add the credential | 0 while waiting |
| 13 | **Nothing changed** | zero sessions, zero tokens | a session spawns and exits `NOTHING` → counted; a devclaw defect, never a goal problem | none | 0 |
| 14 | **Run window** | outside the window no spawn; in-flight sessions finish | — | none | 0 |
| 15 | **Concurrency** | one session per goal, one goal per project checkout, one global cap; a second goal on the project queues | — | none | — |
| 16 | **Daily session cap** hit | goal stops for the calendar day; visible in `get_goal`; morning brief shows it | cap hit with nothing delivered = the "ran and produced garbage" axis, read in the morning | read; decide if the thread asks | bounded |
| 17 | **Owner mentions `@devclaw`** on the issue/PR (or pushes to the branch) | world moved → next session reads it as an instruction — this REPLACES `steer_goal`/`resume_goal`/`correct_implementation`; a plain comment is discussion, nothing wakes | — | a `@devclaw` comment | 1 session |
| 18 | **Owner cancels** | running session killed, branch and PR left with a "cancelled" comment, lane released | — | cancel | 0 |
| 19 | **devclaw restarts / redeploys** | merge-to-main redeploy waits for quiescence (#902); on start every "running" task row becomes `INTERRUPTED` → resumes — this REPLACES `lost_ref` | — | none | 1 session |
| 20 | **Referenced issue edited or closed** by someone else | the contract is read live; issue state is in the fingerprint → session reads the change | closed with the work unmerged → session proposes `DONE` or blocks | decide | 1 session |

What is NOT a case in v2 because it is no longer a thing: `mechanical:*` kinds, heal
budgets, churn/progress counters, Problem timeboxes and defaulted decisions, intake grading,
admission lint, `steer_goal` / `resume_goal` / `correct_implementation`, strictness dials.

## Rejected alternatives (direction memory)

- **New repo / from-scratch v2 elsewhere** — throws away 15k hardened lines (sandbox fence,
  OAuth strip, CAS, span, runner, delivery), CI, release, image build, self-deploy, and the
  history that is the CV; the summer v2 attempt was abandoned exactly this way.
- **Seam-by-seam demolition** — weeks of tokens on a 1,800-line tick, and August proved it
  regrows faster than it is cut.
- **Adopt or fork OpenHands** (2026-09-10 code-level teardown) — their automation has the
  shape and lacks the verdict (done = the agent's transcript) and pause-and-resume (quota
  disables the job); a solo fork of 144k lines at 100 commits/month is the demolition tax
  on someone else's code. Borrow: the five stuck patterns as an in-session brake, ACP
  token-usage extraction, subject-keyed threads. Keep the ACP seam as is — it is where their
  SDK could become the worker later. Re-read 2026-12-10.
- **Typed holds with better heuristics** — every hold is a copy of a fact the world already
  holds; better copies still drift. The fingerprint stores what was *seen*, never what was
  *concluded* — that is the whole difference.

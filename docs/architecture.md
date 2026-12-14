# devclaw architecture (spec 046)

Some Python for what is determined, a model for what is reasoned, and one line
between them. This page is the mental model plus the locked contracts. The
design with its use cases is [`../specs/046-devclaw-v2/spec.md`](../specs/046-devclaw-v2/spec.md).

## Part I — the mental model

### Four layers, one direction: what the re-cut kept and replaced

```
MCP client ─► MCP tools                 devclaw/server/       KEPT   tools, routes, the console, auth
                 │
                 ▼
           the goal layer               devclaw/goal/         KEPT   the tick rule, the world, the two prompts, the done-gate
                 │  submit / pump
                 ▼
           queue + engine               devclaw/task_queue.py, queue/, engine/
                 │                                            KEPT   one session: place the branch, run, settle the exit; the quota pause
                 │  claude -p (stream-json, --resume)
                 ▼
           the session engine           engine/claude.py      NEW    replaces runner/ (an ACP worker on a 60-minute wall clock):
                 │                                                   the stream, its silence watchdog, skills, the verify loop
                 │  in the goal's worktree
                 ▼
           a treehouse worktree         engine/workspace.py   NEW    replaces the per-task docker sandbox and the .goals/<id> clones:
                 │                                                   one lease per goal, returned on close; not a sandbox
                 │  no-mistakes axi run
                 ▼
           no-mistakes                  (an external tool)    NEW    replaces the home-built gates and delivery/:
                                                                     review, test, lint, push, PR
```

KEPT is devclaw's own part: the supervision, the done-gate and the owner's
channel. NEW is a thin seam over an off-the-shelf single-purpose tool —
`claude -p`, treehouse, no-mistakes — where home-built machinery ran before
the re-cut (#952, #953, #954). Any MCP client (Claude Code, a chat agent)
drives the tools; the console reads the same state over HTTP.

The import order is declared in `pyproject.toml` (`[tool.importlinter]`) and
`lint-imports` fails a new upward edge. Only the goal layer reads GitHub as
state, with two exceptions. `devclaw/plan/` (beside the goal layer) reads its
own parent issue (body, comments, sub-issues and their `blocked_by` edges), so an
approval can resume and an executing plan can advance as sub-issues close.
`devclaw/intake.py` (above the goal layer) reads the open `ready` issues of
registered projects read-only and creates goals only through
`GoalService.create_goal` (and `create_plan_goal` for a planning goal, which the sweep ticks with a read-only session).

### The tick rule

Every `DEVCLAW_GOAL_TICK_SECONDS` (default 15 min), and at once when a session
settles or a webhook arrives, for every open goal (`devclaw/goal/tick.py`) —
except a plan goal (one with a parent issue), which `devclaw/plan/` plans while it is `clarifying` (one read-only session per answered round) and `advance.py`
advances once it executes, and which never spawns a coding session:

1. A session running for the goal → nothing. Dispatch held (quota pause,
   operator hold, run window) → nothing. Sessions today ≥ the cap → nothing.
2. Read the world (`devclaw/goal/world.py`): the PR for `goal/<id>` (head,
   state, mergeability, the check rollup and failing logs), each referenced
   issue, every comment on the issue and the PR, the credentials that probe
   green. Each issue's labels are read live: one without `ready` gets a single
   `<!-- devclaw:notice -->` comment and the goal keeps running; `create_goal`
   refuses such an issue outright. It also refuses an issue already carrying
   `devclaw:claimed`, sets that label before it inserts the goal (`devclaw/claim.py`),
   and the `goal_issues` primary key (repo, issue) lets one open goal hold an
   issue; a close or cancel clears the label, and a failed create clears only the
   labels no open goal holds.
3. PR merged → close the goal `achieved`.
4. The last session ended `BLOCKED` and its question is not on the thread yet →
   file it with the fleet (below) and, unless the fleet resumes it, post it (a
   `<!-- devclaw:block -->` record) and ping once.
5. Blocked — a devclaw stop newer than the owner's last instruction → nothing. A tick that leaves the goal waiting with nothing in flight (CI pending, GitHub unreadable, no worktree to lease) records that as the goal's `stall`.
6. Red CI on a delivered head, not yet recorded → file the failing logs with
   the fleet: a fix session under M7/M8, at most twice, then a block and ping
   (the session already ran what CI runs; a red CI is an environment gap).
7. Last exit `INTERRUPTED` → spawn a fresh session of the same kind (a code
   session continues the unfinished work from the goal branch; an interrupted
   review is a review again). When the newest four
   task rows all failed to place the branch (`workspace prep failed`), no
   session can run: the stop is filed and posted like any other (#1159).
8. Last exit `REVIEW` on the head the review read → post the verdict once;
   achieved → squash-merge and close (a hard-to-reverse change first posts a
   `hard_to_reverse` block and merges only after the owner answers `merge`);
   refused → a fix session from the unsatisfied clauses (two rounds, then one block; a fix session that ends without moving the head also blocks), unreadable or a question → blocked until the owner answers. A PR that moved since the review read it falls through.
9. Last exit `DONE` → CI pending: wait; CI green and no verdict for this head:
   spawn the read-only review session.
10. Fingerprint unchanged since the last session was given it → nothing.
11. Otherwise → spawn ONE session with the world as facts, and record the
    fingerprint in the same transaction.

One session per project at a time: a project whose goal has a live task is
skipped; a blocked goal does not hold the lane.

A failed read of the PR, an issue or a thread ends the tick `unreadable`, on the
first read or a later one: nothing more is spawned, posted, filed or merged, and
the goal's `stall` records it, unless it already holds a stop waiting for the
owner, which is kept (#1151). If the tick had already posted a `decided` or
`scope` record, the next tick starts the session that record owes (it names the
last session and the current head) and posts and files nothing again; if the
owner has spoken since the record, that session is a coding session, never a
review. A posted `verdict` still hands its unmet clauses to the fix session.

### The world fingerprint

`{pr state, head sha, ci state, newest instruction id, newest devclaw record
id, green credentials, issue states}`. Stored on the goal row as `last_seen`
— an observation whose loss costs one session. The session's exit line is NOT
in it: a session that pushed nothing changed nothing.

### The owner's one channel

A comment on the issue or PR that mentions `@devclaw` (`DEVCLAW_MENTION`).
The `decide` tool posts one and records a Decision. Everything devclaw writes
on a thread carries `<!-- devclaw:<kind> k=v -->` and is a fact, never an
instruction: `block` (task, head, why — `hard_to_reverse` is the merge wait), `decided` (why, head, task, call —
a fleet ruling that resumed a stop) and `verdict` (head, task, achieved, unreadable).

### Stops go to the fleet first (#1064)

Every stop (`_block` in `tick.py`) is filed with fleet-policy `decide` through
the kit-relay `devclaw` sender (`devclaw/fleet.py`: `ssh -F $DEVCLAW_DECIDE_RELAY
relay decide <rid>`, a JSON envelope on stdin, one `kit-relay-decide.v1`
verdict line back), citing the decision-matrix rows it rests on. A red CI, a
`DONE` without a PR and an unreadable review are a `self` record (M7, M8); a
`SCOPE_EXCEEDED` excess is a call under `fleet.implementation-choice` (M17, M4);
a hard-to-reverse merge is a call on boundary H1; a question the contract does
not settle is a no-row call. `recorded` and `refused-ruled` resume the goal: a
`decided` record linking the call id, then the session the stop would have
waited for. At most 2 resumes per stop kind since the owner last spoke; the
third is filed as a no-row call. A filed call, a refusal, an error or an unset
relay stops the goal as before, and the ping carries the call id and rows. A
hard-to-reverse merge and a done-gate question never resume on a ruling (a
fresh review cannot see the ruling).

### One session

`devclaw/queue/settle.py`. Place the goal branch in the goal's own treehouse
worktree (leased per goal, returned when the goal closes), capture the pre-run
sha, run the engine once, then classify how it ended.

Placing the branch keeps the next session's starting point (#1152): a local goal
branch strictly ahead of `origin/<branch>`, or with commits of its own while
origin has no such branch, is kept; behind or diverged, origin's tip wins. A
review reads origin's tip on a detached HEAD and leaves the local branch alone.
A branch whose PR merged is re-seeded (#394), never by a review: while origin
still has it, the re-seed rebases origin's commits past the merged head onto the
default branch (or deletes the branch when there are none) and replays unpushed
local commits on top without pushing them (#1156). A conflict, a refused push or
a merge commit among the unpushed ones stops the re-seed with neither branch
moved, and the placement above applies. Once origin has dropped the branch,
local commits from before the merge are spent and those built on the merge
commit are kept. Dirty work reaches the branch as a `wip(devclaw)` commit when a
session is interrupted or blocked, and at startup for each implement row a
restart orphaned; that row reruns in a fresh session. A snapshot keeps every
file git can add and logs the ones it cannot. Before those startup snapshots,
recovery removes the `index.lock`, `HEAD.lock` and goal-branch ref lock of every
orphaned row with a goal branch, review rows included, and logs each path
(#1155): the restart left no live git process. That is the only place the host
removes a git lock; while the server stays up, placement under a leftover lock
fails and deletes nothing.

| Result | Exit | Row |
|---|---|---|
| quota / auth / outage | (requeued) | account paused, work snapshotted (a read-only review is not), `pause_count` +1; the tree is kept and the row `--resume`s its own session |
| stream silence (`DEVCLAW_FIRST_FRAME_S` / `DEVCLAW_SILENCE_S`), harness error, red local verify, a hand-off that did not ship | `INTERRUPTED` | failed, work snapshotted — next tick a fresh session runs on the kept goal branch (never `--resume`) |
| the session said `BLOCKED` | `BLOCKED` | done — the question goes on the thread |
| ok, branch shipped through no-mistakes (or nothing to ship) | `DELIVERED` / `DONE` / `NOTHING` (the session's own line) | done, with the PR url |
| a review session | `REVIEW` | done — the verdict JSON in the result; failed when it moved HEAD or changed a tracked file (read-only is checked, never trusted) |

### The done-gate

A `DONE` proposal with green CI is first scope-checked (`_scope_gate` in
`goal/tick.py`): the PR's changed files (`gh pr diff --name-only`) must each be
named — by path, directory, file name, or a test or spec sharing a named file's
stem — in the issues or the owner's comments (an issue with a `## Scope`
section that names at least one file contributes only that section's text, any
other issue contributes its whole body; a token
counts as a file only with a `/` or if the base tree has it, so `Node.js` is
prose; `.devclaw/`, `docs/` and a lockfile whose manifest is named or changed
are always in scope; text naming no file states no scope). A file named nowhere
posts a `scope` record and spawns one correction session; a second excess
stops the goal with `SCOPE_EXCEEDED`; the owner's newer comment waives that head only; an
unreadable file list never passes. Then it spawns a `review_repository` session over the
delivered head with `devclaw/prompts/done-gate.md`: decompose the contract
into clauses, cite evidence per clause, answer in JSON. `devclaw/goal/donegate.py`
validates it mechanically — achieved only when every clause is satisfied with
evidence and no question is open; no readable JSON is `unreadable` and never
passes. A `CONSTRAINT:` line the PR adds to `.devclaw/workflow.md` (a session's
proven constraint, #980) with no clause or test behind it is a concern the review
names; the line reaches `main` only through the squash-merge below, so the next
goal's sessions read it only after an achieved goal. The verdict is posted on the PR; achieved squash-merges
(`gh pr merge --squash --match-head-commit <the judged head>`) and closes
the goal.

The merge has one more rule (#979, `classify` in `devclaw/fleet.py`): at the merge edge
the goal is classified live, with no model call, as `hard` / `wide` /
`reversible` from the issues' `## Done when` text (migrate, delete, drop table,
purge, production data …) and the PR's changed paths (`migrations/`,
`alembic/`, `*.sql`). H1's additive-migration exception is proven from the
PR's diff, for the path it excuses (#1064): a new `.sql` migration whose up
step only creates tables, nullable columns and indexes and whose down step (a
`-- down` marker, or an added `up.sql`/`down.sql` pair) drops exactly those. The
text's hard words are excused only when every changed path is such a migration;
an unreadable diff proves nothing. H1's deletion exception (a deletion after a
verified result) is not implemented: `git revert` restores the file, not what
deploying the deletion destroyed (a deleted Terraform file destroys its resource
on apply, a pruned manifest deletes its volume, an ORM entity file drops its
table), so a deletion the text names waits for the owner's `merge`. Only `hard` changes the outcome: it posts a `block`
record (`why=hard_to_reverse`) and waits for a comment mentioning the bot
whose whole text is `merge` (`decide(goal, "merge")`), newer than that record
and written by the account the host's own `gh` credential acts as (the one
`decide` posts through; `gh api user`, read when needed, no config) or whose
`author_association` is `OWNER`; any other or missing author does not release
it, and an unreadable host identity leaves only `OWNER`. While it waits, each
newer instruction that is not that answer is not applied: the block notice is
posted again once for it, with no session spawned. The class is never stored
(pillar 5); a moved head asks again.

## Part II — the locked contracts

### What software owns (pillar 2)

| Domain | Where |
|---|---|
| Safety | one treehouse worktree per goal (`engine/workspace.py`, leased at the first spawn, returned on close) — **not a filesystem sandbox**; the credential strip at every spawn site (`credentials.session_env`), `credentials.py` as the one registry |
| Money | the pause classifier (`loom/limits.py`) + `set_global_pause`; `DEVCLAW_GOAL_SESSIONS_PER_DAY`; `DEVCLAW_MAX_CONCURRENT`; the workspace breaker (`queue/admission.py`); planning sessions run inline in the sweep and are exempt from the last two — they are bounded by owner replies, at most 3 rounds per plan |
| State | `state_store/`: only the TaskQueue mutates task rows; the goal layer writes goals, decisions and `last_seen`; one `transaction()`; `goal_issues` keys each open goal's issues, so a second goal on one issue fails |
| Verdict | the project's CI on the delivered head (`goal/github.py`), the session's verify run, the passed no-mistakes run the engine requires before a hand-off counts (`engine/claude.py`), the done-gate validator |
| Protocol | the engine request (`engine/__init__.py`), the four exit lines, the review JSON, the MCP tools |

### What the host stores (pillar 5)

`goals` (identity, `last_seen`, outcome, `size`: S/M/L, set once at goal start, `plan_state`: clarifying → planned (→ clarifying to reopen) → approved → executing → done, any other move raises; a goal `create_goal` starts is already `executing` and an achieved close moves it to `done`, and the `parent_issue` link: repo + number, and the goal's `stall`: the kind, text and `since` of a non-progressing state the last tick left it in — `ci pending`, `unreadable`, `unleased`, or an owner-waiting host stop — `hard to reverse`, `SCOPE_EXCEEDED`, `DONE without a PR`, `done-gate unreadable twice` / `unreadable` / `question` / `refused`, `red CI after a green local verify`, `workspace prep failed` (the newest four task rows all failed to place the branch) (`OWNER_STALLS`; only a session's own `BLOCKED` question is not stored, the export reads it from the last exit; #1072) — rewritten or cleared by every tick (`records_stall` in `state_store/goals.py`; `since` is kept while the kind repeats; a running, held, capped or blocked tick leaves it as it was, except that a blocked one clears a leftover `unreadable`). The console's attention row and the `devclaw tasks --json` envelope read it, #1066), `decisions`, `tasks` + `events`
(the execution record), `meta` (the pause, the hold, the window, the dial,
the deploy intent, the ping outbox: pings the relay refused, re-sent at the
start of each tick, `loom/outbox.py`), and `user_preferences`: the console's appearance per gate
identity (the `X-Auth-Request-Email` the sso forwardAuth sets), written only by
`PATCH /api/me/preferences`. It is a record of what a user chose, never a
judgment.
`GET /api/goals/<id>/graph` (`plan/graph.py`) reads a planned goal's graph live from
GitHub — parent, sub-issue nodes with labels and PR, `blocked_by` edges — and
stores nothing; the console's goal page draws it as a task graph for a goal with a
parent issue (`frontend/src/app/goals/goal-graph.component.ts`). The final planning round also posts the drafted sub-issue graph on the parent as one
`devclaw:plan_graph` comment (`plan/draft.py`, lint-clean or never written); `GET /api/goals/<id>/plan`,
`POST …/plan/reply` and `POST …/plan/approve` (`server/routes/plan.py`) serve the round and graph, post the
owner's reply on the parent, and call `plan.approve`; the console's goal page shows them as its Planning section (the question round with a reply box, then the drafted graph with Approve, #1091). `tests/test_goal_layer_stays_readable.py` fails the build
on a judgment column and on a goal layer past 1,500 lines.

A goal row holds issue numbers, not issue text, and a decision's `comment_url`
is its record. `goals.objective` and `decisions.text` are display-only copies
that no tick, gate or merge path reads: `server/display.py` reads an open
goal's issue titles and its decisions' comment bodies live for the console and
the MCP read tools, and a closed goal shows the stored copies (#1058).

### The session runs what CI runs

The engine (`engine/claude.py`) runs `.devclaw/verify` after the agent's turn
and hands a red run back to the same session (`--resume`), up to `DEVCLAW_VERIFY_ROUNDS`;
a code-writing session that leaves no script after being asked ends with a
failed verify. The host then fails a red run closed (`queue/settle.py`:
`INTERRUPTED`; the next session starts fresh on the goal branch, that work kept).

Two host facts reach the session instead of being found at the end of it (#987).
Before a code session's first turn, a repository that drives a browser
(`playwright.config.*`) on a host whose Chromium cannot load a shared library
(`ldd`) gets one `Host preflight:` paragraph at the top of its prompt and a
`Preflight` event; an inconclusive check is silent. The worker image installs
Playwright's Chromium system libraries as root and carries the toolchains a
project's `.devclaw/verify` needs and cannot install — the .NET SDK 10 that
finance-sentry's `.devclaw/verify` and lifekit-dashboard's gates run (#987) and
the PostgreSQL 17 server binaries a verify starts its own database with
(#1080), both majors asserted at build time as `node`
([runbook](./runbooks/worker-image.md)) — so that preflight fires only on a
stale build. Chromium cannot build its own
sandbox in the container (Docker's default seccomp profile withholds user
namespaces; widening it was refused, ruled 2026-11-06): Playwright's Chromium runs
because Playwright starts it with `--no-sandbox`, and a browser a test launches
itself from one executable path (the route scan's impeccable design
judge, wired in `frontend/playwright.config.ts`) goes through `/usr/local/bin/chromium-no-sandbox`,
a wrapper that adds the flag. The image alone sets
`DEVCLAW_CHROMIUM_NO_SANDBOX` to it; CI and local runs never see it, so the
committed Playwright config leaves the scan on the page's own Chromium there. The container is the boundary and only the project's own
test pages load.
And when the branch's whole diff against its base is documentation
(`is_doc_path`), the verify run's env carries `DEVCLAW_DOCS_ONLY=1`; the browser e2e is left out only if the
repository's existing script already honours it (a script without the guard still
runs the e2e — follow-up), and a missing base, an empty diff or a mixed one fails
closed (e2e stays in).

A green run is not yet a pass. The engine then checks that the first-run
manifest — `.devclaw/verify` and `.devclaw/workflow.md`, how the repo verifies
and how it plans — is TRACKED in the git index, not merely present in the
working tree. A repository whose `.gitignore` swallows `.devclaw/` would
otherwise deliver a branch carrying neither, and every later session would
re-derive from scratch with nothing able to notice. The untracked path is named
back to the session, which un-ignores and commits it.

### Size, tests first, one mutation (#1053, spec 048)

Three practices ride the same loop, all in `engine/practices.py`. Each one is
a mechanical check on a choice the model makes.

**Size** is set once, when `create_goal` reads the issues (`size_of`), and
stored as `goals.size`. `get_goal` and `list_goals` show it. The rules:

- **L**: the title or the `## Done when` / `## Acceptance` section (the whole
  body when there is none) names money (payment, billing, invoice, refund,
  price), auth (auth, login, password, credential, OAuth, a user, role,
  access or admin permission), a data migration (a data, database or schema
  migration), or a breaking change ("no", "not", "without" or "non-" breaking
  is not one). L wins over everything.
- **S**: one issue names exactly one file (a code span with a path or an
  extension) and says "no behaviour change".
- **M**: everything else. An issue cannot declare its own size.

The session's prompt opens with its size. The stages an S goal skips are the
test pass, the one-mutation check, and the optional stages `.devclaw/workflow.md`
names (a spec, a plan, a design review). M leaves the workflow's optional
stages to the session. L skips none.

**Tests first.** This runs on an M or L goal whose brief carries `## Done when`
criteria, when the branch has no test pass of its own yet and no commit beyond
its merge-base with the default branch other than the host's `wip(devclaw):`
snapshots. A branch that already carries work and no record (a goal in flight
when this shipped) skips the test pass. A session paused by the quota mid-pass
restarts as a test writer, never as the engineer, and its snapshotted partial
tests count as the pass's files:

1. A fresh test-writer session writes tests from the criteria and no product
   code beyond the minimum stub the tests need to fail for the right reason.
2. `.devclaw/verify` must then run red. If it is green, the run stops `BLOCKED`
   with "the tests written from the contract pass before any code is written".
   A test pass that writes nothing, or leaves no verify script, also stops
   `BLOCKED`.
3. The engine commits everything the writer changed. The trailers
   `Devclaw-Test-Pass: <branch> …`, `Devclaw-Contract: <hash of the criteria>`
   and one `Devclaw-Test-File: <path>` per file named like a test (under a
   `tests/`, `test/`, `spec/` or `__tests__/` directory or a `.Tests` project,
   `test_*`, `*_test.*`, `*_spec.*`, `*.test.*` or `*.spec.*`, in any case) or
   runner config are the record; git holds it, not the host. A stub, a manifest
   or a lock file the writer touched is committed but not frozen. When no file
   the writer wrote is named like a test (tests in a layout the rule does not
   know), the run is not stopped: the red-first check still applies, no test is
   frozen (runner config the writer touched still is), and every later session
   on the branch says so; the goal thread is told once that no test file was
   recognised.
4. The code pass is a second fresh session, told which files are frozen.

The frozen set is the listed test files plus, when there is one, the files that
decide which tests run and are collected, when they exist at the test-pass commit:
`.devclaw/verify`, any `conftest.py`, `pytest.ini`, and `jest.config.*` /
`vitest.config.*`. Runner config the goal's issue names (its path; a config
file's own name also counts, `.devclaw/verify` only by its path) is in scope and
not frozen; nothing else is exempt. At every gate after that, a diff that edits
or deletes one of the frozen files is refused with the file named. So is a branch that no longer
contains the commit. The check runs once more on the head the no-mistakes
hand-off shipped, because the pipeline's fixes land after the gate: a shipped
head that touches a frozen file ends the task `BLOCKED` naming the file, and the
pull request is left as pushed — not reverted, and not merged by the done-gate. The diff is taken against the test-pass commit with the
default branch merged in, so a change that arrives through a merge of the base
is not the code pass's. A frozen file the default branch and the test pass
changed in conflict is accepted in whatever resolution the branch holds, and
that is noted on the goal thread.

When the `## Done when` criteria change, their hash no longer matches the
record. The next session runs the test pass again: the writer revises the
tests, red is not asked (the code exists), and the engine commits a new record
that refreezes the set. A brief missing one of the goal's issues (a failed
read) is not a change. Nothing else invalidates a record. The session gets the refusal through the usual
verify round, and when the rounds run out the task is `INTERRUPTED`. Tests the
code pass adds in new files are allowed. The trailer names the branch, because
a squash-merge copies an earlier goal's trailer onto the default branch.

**One mutation.** A criterion is critical when it is tagged `(critical)`,
`[critical]`, `**critical**` or `critical:`.

1. On an M or L goal, the session names one single-line mutation per critical
   criterion in a fenced json `mutations` block: the file, the exact line, and
   that line with the condition broken.
2. The engine makes a scratch copy: a detached `git worktree` of HEAD with the
   working tree's changes applied, removed afterwards. Ignored files (a
   `.venv`, `node_modules`) are not in it and are not rebuilt.
3. Verify runs there unmutated first. If it is red, the check could not run
   here: nothing is counted against the branch, but it is said out loud — the
   `MutationCheck` event and a `notice` record the goal layer posts on the
   goal thread (the engine result's `notes`) — once per goal: each note is
   compared on its own, its text names the command and not its output (that
   stays on the event), so a later session with the same note posts nothing.
   The pull request description does not carry it.
4. It applies each mutation in the copy and requires verify to go red.
5. A mutation every test survives fails the gate with the criterion named. So
   does a missing or invalid mutation: a file the test pass froze, a file named
   like a test (the same rule as the test pass's), a `.devclaw/` file, or a
   line that does not occur exactly once.
6. The newest mutations block the session sent in this run counts; a later turn
   that omits it keeps the earlier one.
7. A goal with no critical criterion skips the check. The real tree is never
   mutated. The check runs before the hand-off only; the pushed head is not
   mutated again.

### The branch ships through no-mistakes

The pipeline exists before the session does: the engine runs `no-mistakes init`
first thing for a code task that hands off (a session that finds no gate reads
the hand-off as impossible and ends `BLOCKED`; a pipeline that cannot start
fails the row before a session is spent), and its home (`NM_HOME`) is on the
`devclaw-state` volume so a redeploy keeps the gates
([runbook](./runbooks/no-mistakes-in-container.md)). After a green verify on a
branch its remote has not seen, the engine runs `no-mistakes init` again (it
starts the daemon under the host env, which keeps the GitHub credential: the
daemon pushes and opens the PR) and resumes
the SAME session with one hand-off prompt: write the contract to an intent
file, `no-mistakes axi run --intent-file … --skip ci --closes <issue>`, answer
each gate (fix, approve, or a reviewer question from the contract; anything
only the owner can settle ends `BLOCKED`). The session never pushes. CI is
skipped in the pipeline because the tick reads it: a red CI is filed with the
fleet with the failing log (above). The engine takes nobody's word for the
outcome: the branch's newest run must carry the session's head and have
passed, or the row is `INTERRUPTED`. "Carries" is read from `axi status`: the
head the run was submitted at while it is pre-push, else (once it has pushed or
finished, when status prints only the run's own `head_sha`) that head after a
`git fetch no-mistakes`, which must descend from the session's. A green verify
that leaves uncommitted changes and no commit is `INTERRUPTED` too that leaves
uncommitted changes and no commit. Fix commits the pipeline pushes are on
the remote branch the next session resets to. One session runs one pipeline,
so `DEVCLAW_MAX_CONCURRENT` (default 2) bounds no-mistakes load too.

### Failure is loud

A gate crash fails closed. A hand-off that did not ship fails the row. A
missing skill bundle refuses to run. An unreadable verdict never passes. A
world the host cannot read (`gh` down) does nothing and says so.

## The code map

```
devclaw/server/      tools/ (goals, projects, control, intake, doctor) · routes/ (health, control, goals, plan, projects, tasks, webhooks, me, console) · display.py · lifecycle.py
devclaw/goal/        tick.py · world.py · prompts.py · donegate.py · github.py · service.py · notify.py · self_deploy.py
devclaw/prompts/     session.md · done-gate.md
devclaw/task_queue.py · queue/settle.py · queue/admission.py
devclaw/engine/      claude.py · practices.py (size, tests first, one mutation) · stub.py · workspace.py
devclaw/skills/      the worker-kind instructions the engine prepends (_common.md, _writes-code/, <kind>/, craft/)
devclaw/state_store/ core.py · schema.py · rows.py · control.py · events.py · goals.py · preferences.py
devclaw/plan/        lint.py (four checks a drafted sub-issue passes before it is filed; pure, #1086) · approve.py + writer.py (files the linted graph as sub-issues + blocked_by edges, resumable from the parent's marked sub-issues, labels leaves ready last — at most `DEVCLAW_GRAPH_PARALLEL` of them, lowest number first, `advance.py` frees the rest — planned → executing, #1089) · advance.py (each sweep: labels an open sibling ready once its blockers close, while fewer than `DEVCLAW_GRAPH_PARALLEL` siblings carry it, lowest number first; the last close closes the parent and the goal, #1090) · graph.py (read_graph: a planned goal's parent, sub-issue nodes with labels and PR, and `blocked_by` edges in one GraphQL read, served by `GET /api/goals/<id>/graph`, #1088) · session.py + plan.md (one planning tick for a `clarifying` goal: numbered question rounds on the parent issue, the owner reply read as answers, the plan written into the parent body, then `planned`; an unanswered round, or a thread a failed attempt already saw, spawns no session; the sweep ticks every `clarifying` plan goal with `runner.py`, a read-only `claude -p` that has only `Read`/`Grep`/`Glob`, and `create_plan_goal` starts one, #1087, #1115) · draft.py (the final round's sub-issue graph: parsed strictly, lint-clean or never written, posted on the parent as one `devclaw:plan_graph` comment, read back by `/api/goals/<id>/plan` and Approve, #1110)
devclaw/loom/        limits.py · untrusted.py · outbox.py (a ping the relay refused is kept in `meta` and re-sent at the start of the next tick; at most 50 queued, one dropped after 20 refused attempts)
devclaw/credentials.py · probes.py · config.py · project_registry.py · doctor/ · cli.py · claim.py (the `devclaw:claimed` label verbs `create_goal` and a goal's close call, #1065) · envelopes.py (read-only `devclaw tasks --json` export of open goals and tasks; each envelope also carries the 0016/0019 item pointers `origin`, `fingerprint` (a SHA-256 of the goal's `last_seen`), `acceptance` (the issue URL whose `## Done when` is the contract), `thread` (the parent issue) and `profile`, each null when unknown, #1061, #1124) · scorecard/ (`devclaw scorecard --since`: devclaw vs firstmate merge rate, issue-to-merge hours, interventions, 14-day reverts, read from merged PRs as a report, never as state; a PR is attributed by its branch prefix only, `goal/` devclaw and `fm/` firstmate, never by a marker quoted in its body, #1096, #1114)
                     · intake.py (autonomous issue intake before each goal sweep, only an executing plan goal's sub-issues unless `DEVCLAW_LEGACY_INTAKE`, #1075)
                     · fleet.py (files a goal's stop with fleet-policy `decide` through the kit-relay, and the H1 merge-edge `classify`, #1064)
frontend/            the console: an Angular PWA on @lifekit-hq/ui, built into devclaw/server/console_dist and served at /console
```

# devclaw — AGENTS.md (harness contract)

The first doc an agent reads before touching this repo. [`README.md`](./README.md)
is the narrative; this file is the working contract. When the two disagree, the
code wins — cross-check before you trust either.

## What devclaw is

**Some Python for what is determined, a model for what is reasoned, and one
line between them** (spec 046, ruled by Denys 2026-09-10/13). You hand devclaw
a GitHub issue; a session — `claude -p` in the goal's treehouse worktree — reads
the issue as the contract, plans the repository's own way
(`.devclaw/workflow.md`, derived on the first run), lands one
reviewable increment on the goal's branch, and hands back one exit line. The
host reads the world (the PR, its CI, the threads) every ~15 minutes and spawns
a session only when the world moved. Done is never the agent's word: a proposal
gets a fresh read-only review session judged mechanically, and a confirmed
close squash-merges the goal's one PR. It sits behind MCP; any MCP client
calls its tools. Cognition is `claude` over Pro/Max OAuth — no
API key, no metered billing.

## The north star

**devclaw runs 24/7 on planned work, nights come out clean, and it stops on
facts instead of waiting for the owner.** It fails three ways — *stopped when it
shouldn't*, *ran and produced garbage*, *ran but needed the owner* — and every
change names the one it moves. **The owner acts only on decisions**: a
`decide`, or a comment mentioning the bot on the issue or PR. Any other owner
action a change adds is a defect. The checklist is `.claude/rules/north-star.md`.

## The eight pillars (spec 046 — the direction memory)

1. **Two actors, one line.** Python decides what is determined; the model
   reasons everything else. The goal layer fits one afternoon of reading —
   `tests/test_goal_layer_stays_readable.py` fails the build past 1,500 lines.
2. **Software owns five things.** Safety (one worktree per goal, credential strip). Money
   (quota pause, sessions-per-day). State (single writer, one transaction).
   Verdict (CI green on the delivered head + one done-gate). Protocol (issue in,
   PR out, `decide`, `cancel`). Python outside these needs a written reason.
3. **The issue is the contract.** Its `## Done when` / `## Acceptance` section
   is what the done-gate judges, read live. The host never grades or rewrites it.
4. **The session is the engineer.** One prompt (`devclaw/prompts/session.md`),
   the REPOSITORY's own planning harness — devclaw bakes none and names none.
   The first run on a repo derives `.devclaw/workflow.md` from it; every later
   session reads it. Recovery = read the repo, the PR, the CI and continue.
   Exits: `DELIVERED` / `DONE` / `BLOCKED` / `NOTHING`.
5. **The host holds no derived state.** Goals, decisions, the quota pause, and
   the last world fingerprint each session was given. No failure kinds, budgets,
   holds or counters — a fingerprint is an observation, a hold was a judgment.
6. **Zero tokens when nothing changed.** A session spawns only when the
   fingerprint moved (`tests/test_goal_tick.py` asserts zero sessions on idle).
7. **Done is never the agent's word.** The review session's JSON is validated
   mechanically: every clause satisfied with evidence, or not achieved.
8. **The owner acts only on decisions.** A failed night becomes a fact in the
   prompt or a line in a skill — never a host mechanism, never an owner verb.

## The layer map

| Layer | Code | A change belongs here if it is about… |
|---|---|---|
| MCP surface | `devclaw/server/` | a tool, a route, auth, the console — pure protocol |
| Goal layer | `devclaw/goal/` | the tick rule, the world fingerprint, the two prompts, the done-gate, GitHub reads/verbs |
| Queue + engine | `devclaw/task_queue.py`, `devclaw/queue/`, `devclaw/engine/` | one session: place the branch, run, classify the exit |
| Session engine | `devclaw/engine/claude.py`, `devclaw/skills/` | the `claude -p` stream and its silence watchdog, the skill bundle, the in-session verify loop over `--resume`, the no-mistakes hand-off |

The import order is a declared fact: `[tool.importlinter]` in `pyproject.toml`
states it and `lint-imports` fails a new upward edge in CI. Only the goal layer
reads GitHub as state, with two sanctioned exceptions. `devclaw/plan/` (beside
the goal layer) reads its own parent issue — body, comments, sub-issues and their
`blocked_by` edges. `devclaw/intake.py` (above the goal layer)
reads the open `ready` issues of registered projects, read-only, and creates
goals only through `GoalService.create_goal`.

## Load-bearing invariants — DO NOT VIOLATE

- **OAuth only.** `ANTHROPIC_API_KEY` / `ANTHROPIC_AUTH_TOKEN` are stripped from
  every session's environment (`credentials.session_env`, used by
  `devclaw/engine/claude.py`), and so is every host-only credential. Every
  credential that crosses a hop lives in ONE registry, `devclaw/credentials.py`.
- **A worktree is not a sandbox.** Each goal leases one treehouse worktree on
  the host, returned on close; the session runs there with the host's tools and
  filesystem. Nothing seals it — the credential strip is the boundary.
- **Plain-markdown worker layer.** Skills are plain markdown in
  `devclaw/skills/` (one home); the agent command is `DEVCLAW_CLAUDE_BIN`. A
  missing bundle fails LOUD.
- **The worktree runs what CI runs before the session ends.** `.devclaw/verify`
  is derived by the session from the project's workflows on its first run; the
  engine hands a red run back to the same session over `--resume`
  (`DEVCLAW_VERIFY_ROUNDS`).
  A red CI on a delivered head is therefore an environment gap: it is filed
  with fleet-policy and comes back as a bounded fleet fix, never a blind retry (#1064).
- **The first run on a repository leaves a manifest, in git.** `.devclaw/verify`
  (how it verifies) and `.devclaw/workflow.md` (how it plans, builds and ships)
  are derived from the repository itself and must be TRACKED when the session
  ends — the engine reads the git index, not the working tree, so a `.gitignore`
  that swallows `.devclaw/` fails the gate instead of silently discarding the
  manifest (ruled 2026-09-14). devclaw bakes no planning scaffold and names no
  planning tool; a repo with no harness gets an explicit `none`.
- **The branch ships through no-mistakes** (#953). After a green verify the
  same session runs `no-mistakes axi run --skip ci` (review, test, document,
  lint, push, PR) and answers its gates; the engine accepts the hand-off only
  when the branch's newest run carries the session's head and passed. CI stays
  the goal layer's read. The no-mistakes daemon runs under the host env (it
  pushes and opens the PR, so it holds the GitHub credential); its gate agents
  inherit it, the session itself never does.
- **Single writer to state.** Only the TaskQueue mutates task rows; the goal
  layer writes goals, decisions and `last_seen` and submits tasks inside one
  store transaction. GitHub carries everything else: devclaw's own records on a
  thread are marked `<!-- devclaw:<kind> … -->` and are never instructions.
- **No blind retries.** Every stop is filed with fleet-policy `decide` through
  the kit-relay (`devclaw/fleet.py`, #1064): a self record or a ruling resumes
  the goal with a `decided` record linking the call (at most 2 per stop kind since
  the owner last spoke); a filed call, a refusal or an unreachable relay stops it
  with the fact posted and the call id and rows in the ping. A NOT-achieved done-gate verdict gets a bounded correction round
  whose brief is that verdict's unmet clauses (at most 2 since the owner last
  spoke), then the goal stops with the fact posted; a blocked goal releases its project lane; only a newer
  comment mentioning the bot (or `decide`) wakes it. `INTERRUPTED` (stream
  silence, red local verify, a hand-off that did not ship) is followed by a fresh session on the goal
  branch, unpushed work kept; `--resume` is only for a quota-paused row (tree kept) and the
  in-session verify loop.
- **Usage limits pause-and-resume.** A quota, auth or provider-outage failure
  pauses the account, snapshots the work and requeues (`devclaw/loom/limits.py`).
  Only agent- or harness-origin text is classified; a session's own words never.
- **Fail loud, never silent.** A hand-off that did not ship is a failure; an
  unreadable review verdict never passes.

## Run the tests

```bash
pip install -e ".[dev]"
TMPDIR=$(mktemp -d) python -m pytest -q   # the tripwire suite, all stubbed — no claude, no treehouse
ruff check .   # pyflakes + syntax errors; CI gates it
mypy           # zero-error baseline; CI gates it
lint-imports   # the layer order as a contract; CI gates it
```

```
devclaw/
├── server/          MCP surface — tools/ (@mcp.tool), routes/, lifecycle.py (auth + serve), http.py
├── goal/            tick.py (the rule) · world.py (the fingerprint) · prompts.py · donegate.py · github.py · service.py
├── prompts/         session.md + done-gate.md — the two prompts the host writes
├── queue/           settle.py (one session, executed and settled) · admission.py (the breaker)
├── engine/          claude.py (claude -p, the watchdog, --resume, the no-mistakes hand-off), stub.py, workspace.py (one goal, one treehouse lease)
├── skills/          the one home of worker instructions — plain markdown, prepended to every session
├── state_store/     tasks · events · goals · decisions · meta (the control flags) · user_preferences (appearance per gate identity)
├── loom/            limits (the pause classifier), untrusted (the prompt fence)
├── credentials.py · probes.py · config.py · task_queue.py · project_registry.py · doctor/ · cli.py
tests/               pytest — fully stubbed
```

## Conventions

- **Speckit first** for behaviour-changing work (`.claude/rules/speckit-workflow.md`);
  every spec names its north-star case. Docs-only and test-only changes need no artifact.
- **Conventional commits**; branch per change; squash merges; the PR's own CI
  green before merge (`.claude/hooks/merge-verdict-guard.py`).
- **The suite is a tripwire net**, not a coverage instrument
  (`.claude/rules/testing.md`): a PR ships a test only when it touches an
  autonomous-operation invariant, and a PR that removes behaviour removes its tests.
- **Keep `docs/` honest**: a diff that makes a doc wrong fixes it in the same PR
  and updates its currency tag in `docs/INDEX.md`.

## The dev harness (`.claude/`)

`.claude/rules/` (auto-loaded: testing · git-workflow · cognition-prompts ·
speckit-workflow · north-star), `.claude/commands/ship.md` (the pre-PR ritual
as `/ship`), `.claude/hooks/` (the main-branch guard, the north-star-case guard
at `gh pr create`, the merge-verdict guard at `gh pr merge`, the docs
reminder), and `.claude/skills/` (north-star, root-cause, docs-audit, the
vendored speckit-* commands).

## Where to look next

- [`specs/046-devclaw-v2/spec.md`](./specs/046-devclaw-v2/spec.md) — the design: pillars, the tick rule, the prompts, twenty use cases.
- [`docs/INDEX.md`](./docs/INDEX.md) — every doc, one-line purpose, currency tag.
- [`docs/architecture.md`](./docs/architecture.md) — the mental model and the locked contracts.

## Memory (vault)

Durable knowledge about this project lives in the vault, not in provider memory: `~/memory/projects/devclaw/` - `plan.md` (facts), `STATUS.md` (in-flight, only while parked), `log.md` (dated events). Read `plan.md` + `STATUS.md` when starting work here; verify live state live (`gh`, `docker ps`). Write durable decisions and gotchas back to those pages in the same session (contract: `~/memory/README.md`). Claude Code auto-memory is disabled by policy (`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`); Codex/other agents follow the same pointer via `AGENTS.md`.

## Platform first

Use the framework's or platform's standard mechanism before writing a bespoke one, and name it in the PR.
Already in use here, do not reimplement:

- Python: Starlette `FileResponse` for serving the console bundle, no hand-rolled static server.
- Angular (the console): standalone components, signals and zoneless change detection; `provideRouter` with lazy `loadComponent`; `HttpClient` (`provideHttpClient(withFetch())`) for requests; `inject()` for DI; `toSignal` for observables; `poll()` from `@lifekit-hq/core` for refresh; `CmnDialogService` and `ThemeService` from `@lifekit-hq/ui` for dialogs and theme; `@angular/service-worker` with `@lifekit-hq/core/pwa` for the PWA.

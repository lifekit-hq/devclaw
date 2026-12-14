"""The tick rule (spec 046) — the zero-session invariants and the stops.

Driven with a fake world reader, a stub engine that never runs, and a
recording comment/merge seam. The number of task rows submitted IS the
quota assertion: an unchanged world spawns nothing, a blocked goal spawns
nothing, a red CI stops with the fact and is never retried blind — only a fleet
ruling resumes it, a bounded number of times (#1064)."""

from __future__ import annotations

import json
import subprocess
from dataclasses import replace

import pytest

from devclaw import fleet
from devclaw.goal import github as gh
from devclaw.goal.donegate import parse_verdict, scope_extras
from devclaw.goal.service import GoalService
from devclaw.goal.tick import TickContext, _scope_gate, tick_goal
from devclaw.goal.world import WorldReader
from devclaw.state_store import EXIT_DELIVERED, EXIT_DONE, EXIT_REVIEW, StateStore
from devclaw.state_store.goals import OWNER_STALLS
from devclaw.task_queue import TaskQueue

REPO = "https://github.com/o/r"


def _lease_in_place(project_ws, repo_url, goal_id):
    """No treehouse in the stubbed suite: the goal's worktree is the project dir."""
    async def leased():
        return project_ws
    return leased()


BASE_TREE = frozenset({"devclaw/goal/donegate.py", "devclaw/goal/world.py", "devclaw/engine/claude.py", "docs/flows",
                       "docs/flows/delivery.md", "docs/INDEX.md", "pyproject.toml", "uv.lock"})


class FakeWorld:
    def __init__(self, *, pr=None, issues=None, comments=None, creds=(), files=(), tree=BASE_TREE, login="host", diff=None):
        self.pr = pr or gh.PrFacts("none")
        self.issues = issues or [gh.Issue(1, "Add /health", "## Done when\n- /health returns 200", "open", ("ready",))]
        self.comments = comments or []
        self.creds = creds
        self.files = files  # what the PR changes; None = unreadable
        self.diff = diff  # the PR's unified diff; None = unreadable
        self.tree = tree  # the base branch's paths; None = unreadable
        self.login = login  # the account the host's gh acts as; "" = unreadable

    def reader(self) -> WorldReader:
        async def pr(repo_url, branch):
            return self.pr

        async def issue(repo_url, n):
            return next(i for i in self.issues if i.number == n)

        async def comments(repo_url, n):
            return [c for c in self.comments if c.number == n]

        async def files(repo_url, number):
            return self.files

        async def tree(repo_url, base):
            return self.tree

        async def diff(repo_url, number):
            return self.diff

        async def login():
            return self.login

        return WorldReader(pr=pr, issue=issue, comments=comments, credentials=lambda: tuple(self.creds),
                           files=files, tree=tree, login=login, diff=diff)


class Recorder:
    def __init__(self, merge_outcome=("merged", "")):
        self.comments: list[tuple[int, str]] = []
        self.merges: list[tuple[str, str]] = []
        self.pings: list[str] = []
        self.merge_outcome = merge_outcome
        self._next_id = 1000

    async def post_comment(self, repo_url, number, body):
        self._next_id += 1
        self.comments.append((number, body))
        return f"https://github.com/o/r/issues/{number}#issuecomment-{self._next_id}"

    async def merge(self, repo_url, pr_url, head):
        self.merges.append((pr_url, head))
        return self.merge_outcome

    async def send(self, text):
        self.pings.append(text)
        return True


def _comment(id_, number, body, marker_kind="", author="denys", association="", **fields):
    if marker_kind:
        body = gh.marker(marker_kind, **fields) + "\n" + body
    kind, fs = gh.parse_marker(body)
    return gh.Comment(id=id_, number=number, author=author, body=body, url="", created_at="2026-09-13",
                      marker=kind, marker_fields=fs, association=association)


@pytest.fixture
def harness(tmp_path):
    store = StateStore(str(tmp_path / "t.db"))

    async def never(req):  # the engine must not run in these tests
        raise AssertionError("engine ran")

    queue = TaskQueue(store, runner=never)
    rec = Recorder()
    ws = tmp_path / "proj"
    ws.mkdir()
    goal = store.create_goal(id="g1", project_id="p", workspace_dir=str(ws), repo_url=REPO,
                             objective="o", issues=[1], branch="goal/g1")

    def ctx(world: FakeWorld, decide=None) -> TickContext:
        return TickContext(store=store, queue=queue, world=world.reader(), notifier=rec,
                           post_comment=rec.post_comment, merge=rec.merge, lease=_lease_in_place,
                           **({"decide": decide} if decide else {}))

    return store, queue, rec, goal, ctx


def _sessions(store, goal_id):
    return store.list_tasks(parent_goal_id=goal_id, limit=50)


async def test_a_fresh_goal_spawns_one_session_and_records_the_world(harness):
    store, queue, rec, goal, ctx = harness
    world = FakeWorld()
    assert await tick_goal(goal, ctx(world)) == "spawned"
    tasks = _sessions(store, goal.id)
    assert len(tasks) == 1 and tasks[0].kind == "implement_feature"
    assert store.get_goal(goal.id).last_seen_json == json.dumps(
        {"pr": "none", "head": "", "ci": "none", "instruction": 0, "record": 0,
         "credentials": [], "issues": [[1, "open"]]}, sort_keys=True)


async def test_an_unchanged_world_spawns_nothing(harness):
    """Pillar 6: reading the world is free; a session spawns only when it moved."""
    store, queue, rec, goal, ctx = harness
    world = FakeWorld()
    await tick_goal(goal, ctx(world))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", exit="NOTHING", exit_detail="nothing to do")
    for _ in range(3):
        assert await tick_goal(store.get_goal(goal.id), ctx(world)) == "idle"
    assert len(_sessions(store, goal.id)) == 1


async def test_a_running_session_holds_the_goal(harness):
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    assert await tick_goal(goal, ctx(FakeWorld(pr=gh.PrFacts("open", 5, "u", "abc", ci="green")))) == "running"
    assert len(_sessions(store, goal.id)) == 1


async def test_a_blocked_session_posts_its_question_once_and_waits(harness):
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", exit="BLOCKED", exit_detail="Postgres or SQLite? — default: SQLite")
    assert await tick_goal(goal, ctx(FakeWorld())) == "blocked"
    assert len(rec.comments) == 1 and "devclaw:block" in rec.comments[0][1]
    assert "SQLite" in rec.comments[0][1] and len(rec.pings) == 1
    # the block is now on the thread: still blocked, nothing posted twice, nothing spawned
    world = FakeWorld(comments=[_comment(10, 1, "q", "block", task=t.id, head="-", why="session_blocked")])
    assert await tick_goal(goal, ctx(world)) == "blocked"
    assert len(rec.comments) == 1 and len(_sessions(store, goal.id)) == 1


async def test_an_owner_instruction_newer_than_the_block_wakes_the_goal(harness):
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", exit="BLOCKED", exit_detail="which db?")
    world = FakeWorld(comments=[
        _comment(10, 1, "q", "block", task=t.id, head="-", why="session_blocked"),
        _comment(11, 1, "@devclaw use SQLite"),
    ])
    assert await tick_goal(goal, ctx(world)) == "spawned"
    assert len(_sessions(store, goal.id)) == 2


async def test_a_plain_comment_is_not_an_instruction(harness):
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", exit="BLOCKED", exit_detail="which db?")
    world = FakeWorld(comments=[
        _comment(10, 1, "q", "block", task=t.id, head="-", why="session_blocked"),
        _comment(11, 1, "I think SQLite, will decide tomorrow"),
    ])
    assert await tick_goal(goal, ctx(world)) == "blocked"
    assert len(_sessions(store, goal.id)) == 1


async def test_a_red_ci_on_a_delivered_head_stops_and_is_never_retried(harness):
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DELIVERED, exit_detail="x")
    red = gh.PrFacts("open", 5, "u", "abc123", ci="red", ci_detail="1 failing: tests",
                     failing_names=("tests",), failing_logs=(("tests", "FAILED test_x"),))
    assert await tick_goal(goal, ctx(FakeWorld(pr=red))) == "blocked"
    assert "FAILED test_x" in rec.comments[0][1] and "head=abc123" in rec.comments[0][1]
    world = FakeWorld(pr=red, comments=[_comment(20, 5, "r", "block", task=t.id, head="abc123", why="red_ci")])
    for _ in range(3):
        assert await tick_goal(goal, ctx(world)) == "blocked"
    assert len(_sessions(store, goal.id)) == 1 and len(rec.comments) == 1


class FakeFleet:
    """``fleet.decide`` answering every stop with one verdict, recording what was filed."""

    def __init__(self, verdict):
        self.verdict, self.calls = verdict, []

    async def __call__(self, goal_id, why, **kw):
        self.calls.append((why, kw))
        return fleet.Ruling(self.verdict, fleet.request_id(goal_id, why, kw["seq"]), "M7,M8", "x")


RED = gh.PrFacts("open", 5, "u", "abc123", ci="red", ci_detail="1 failing: tests",
                 failing_names=("tests",), failing_logs=(("tests", "FAILED test_x"),))


async def _delivered(store, goal, ctx):
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DELIVERED, exit_detail="x")
    return t


@pytest.mark.parametrize("verdict, resumes", [
    ("recorded", True), ("refused-ruled", True), ("filed", False), ("refused-repeat", False), ("refused", False), ("error", False), ("off", False),
])
async def test_a_stop_reaches_the_owner_only_when_the_fleet_files_it(harness, verdict, resumes):
    """#1064: every stop is filed with fleet-policy decide. A self record or a
    ruling resumes the goal with the record linked on the thread and no ping; a
    filed call, a refusal, a failed or absent relay stops it — one ping naming
    the call and its rows, nothing spawned."""
    store, queue, rec, goal, ctx = harness
    await _delivered(store, goal, ctx)
    decide = FakeFleet(verdict)
    rid = "dc-g1-red_CI_after_a_green_local_verify-0"
    outcome = await tick_goal(goal, ctx(FakeWorld(pr=RED), decide))
    assert [c[0] for c in decide.calls] == ["red_CI_after_a_green_local_verify"]
    if resumes:
        assert outcome == "resumed" and rec.pings == [] and len(_sessions(store, goal.id)) == 2
        assert "devclaw:decided" in rec.comments[0][1] and f"call={rid}" in rec.comments[0][1]
    else:
        assert outcome == "blocked" and len(rec.pings) == 1 and len(_sessions(store, goal.id)) == 1
        assert "devclaw:block" in rec.comments[0][1]
        assert verdict == "off" or (rid in rec.pings[0] and "M7,M8" in rec.pings[0])


async def test_fleet_resumes_are_bounded_then_the_owner_is_asked(harness):
    """No blind retries (#1064): after FIX_ROUNDS fleet resumes of one stop since
    the owner last spoke, the stop is filed as a call and the goal waits for him."""
    store, queue, rec, goal, ctx = harness
    t = await _delivered(store, goal, ctx)
    resumed = [_comment(20 + i, 5, "d", "decided", why="red_CI_after_a_green_local_verify", head=f"h{i}", task=t.id, call="x")
               for i in range(2)]
    decide = FakeFleet("recorded")
    assert await tick_goal(goal, ctx(FakeWorld(pr=RED, comments=resumed), decide)) == "blocked"
    assert decide.calls[0][1]["again"] == 2 and len(rec.pings) == 1 and len(_sessions(store, goal.id)) == 1
    spoke = [*resumed, _comment(30, 5, "@devclaw try once more")]
    assert await tick_goal(goal, ctx(FakeWorld(pr=RED, comments=spoke), decide)) == "resumed"
    assert decide.calls[1][1]["again"] == 0 and len(_sessions(store, goal.id)) == 2


@pytest.mark.parametrize("stdout, code", [
    ('{"schema":"kit-relay-decide.v1","verdict":"recorded","id":"dc-g1-DONE_without_a_PR-0","rows":["M7","M8"]}', 0),
    ("", 255), ("kit-relay: refused: bad envelope", 65), ('{"verdict":"maybe"}', 0),
])
async def test_only_a_readable_relay_verdict_resumes_a_goal(tmp_path, monkeypatch, stdout, code):
    """Fail closed (#1064): an ssh failure, a relay refusal or a line that is not
    a kit-relay-decide.v1 verdict is an ``error`` — the goal stops, never resumes."""
    cfg, ssh = tmp_path / "ssh_config", tmp_path / "bin" / "ssh"
    cfg.write_text("Host relay\n")
    ssh.parent.mkdir()
    ssh.write_text(f"#!/bin/sh\ncat >/dev/null\necho '{stdout}'\nexit {code}\n")
    ssh.chmod(0o755)
    monkeypatch.setenv("PATH", f"{ssh.parent}:/usr/bin:/bin")
    monkeypatch.setenv("DEVCLAW_DECIDE_RELAY", str(cfg))
    r = await fleet.decide("g1", "DONE_without_a_PR", seq=0, text="t", url="https://github.com/o/r/issues/1")
    assert r.resumes == (stdout.startswith('{"schema"')) and r.verdict in ("recorded", "error")
    assert r.rid == "dc-g1-DONE_without_a_PR-0"
    monkeypatch.delenv("DEVCLAW_DECIDE_RELAY")
    assert (await fleet.decide("g1", "x", seq=0, text="t", url="")).verdict == "off"


async def test_done_with_green_ci_spawns_the_review_session_once(harness):
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE, exit_detail="all clauses met")
    green = gh.PrFacts("open", 5, "u", "abc123", ci="green")
    assert await tick_goal(goal, ctx(FakeWorld(pr=gh.PrFacts("open", 5, "u", "abc123", ci="pending")))) == "ci pending"
    assert await tick_goal(goal, ctx(FakeWorld(pr=green))) == "gate"
    tasks = _sessions(store, goal.id)
    assert len(tasks) == 2 and tasks[0].kind == "review_repository" and not tasks[0].deliver


SCOPED = gh.Issue(1, "Fix the gate", "Touch `devclaw/goal/donegate.py` and `docs/flows/`.\n## Done when\n- it holds", "open", ("ready",))


async def test_a_named_scope_section_is_the_whole_scope(harness):
    """The issue's `## Scope` replaces the prose: a change inside its paths passes, anything outside is flagged; no section keeps the prose rule."""
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE)
    green = gh.PrFacts("open", 5, "u", "abc123", ci="green")
    body = "Edit `devclaw/goal/world.py` first.\n## Done when\n- it holds\n\n## Scope\ndevclaw/engine/, tests/\n\n## Size\nS"
    relay = gh.Issue(1, "Fix relay", body, "open", ("ready",))
    inside = FakeWorld(issues=[relay], pr=green, files=("devclaw/engine/claude.py", "tests/test_x.py"), tree=BASE_TREE | {"devclaw/engine", "tests"})
    outside = FakeWorld(issues=[relay], pr=green, files=("devclaw/engine/claude.py", "devclaw/goal/world.py"), tree=BASE_TREE | {"devclaw/engine", "tests"})
    assert await tick_goal(goal, ctx(outside)) == "resumed" and "`devclaw/goal/world.py`" in rec.comments[-1][1]
    assert await _scope_gate(ctx(inside), goal, await ctx(inside).world.read(goal), t) is None


@pytest.mark.parametrize("scope", ["The relay module only.", "```\n# not a heading\ndevclaw/engine/\n```"])
async def test_a_scope_section_naming_no_path_falls_back_to_the_body(harness, scope):
    """A `## Scope` that names no path (prose, or a fence cut short by a `# ` line) never weakens the check: the body still names the scope."""
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE)
    green = gh.PrFacts("open", 5, "u", "abc123", ci="green")
    relay = gh.Issue(1, "Fix relay", f"Edit `devclaw/goal/world.py`.\n## Scope\n{scope}\n", "open", ("ready",))
    world = FakeWorld(issues=[relay], pr=green, files=("devclaw/goal/world.py", "devclaw/engine/claude.py"), tree=BASE_TREE)
    assert await tick_goal(goal, ctx(world)) == "resumed"
    assert "`devclaw/engine/claude.py`" in rec.comments[-1][1] and "`devclaw/goal/world.py`" not in rec.comments[-1][1]


async def test_the_scope_gate_fails_closed_before_any_review_runs(harness):
    """Fail-closed gate: a PR changing a file the issue and the owner name
    nowhere never reaches a review session. An unreadable file list never
    passes; the first excess gets ONE correction session, the second stops the
    goal; the owner's newer word waives. A named file, its test, a named
    directory and the .devclaw manifest are in scope; text naming no file
    states no scope."""
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld(issues=[SCOPED])))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE)
    green = gh.PrFacts("open", 5, "u", "abc123", ci="green")
    inside = ("devclaw/goal/donegate.py", "tests/test_donegate.py", "docs/flows/delivery.md", "docs/INDEX.md", ".devclaw/verify")
    over = inside + ("devclaw/goal/world.py",)

    assert await tick_goal(goal, ctx(FakeWorld(issues=[SCOPED], pr=green, files=None))) == "unreadable"
    assert await tick_goal(goal, ctx(FakeWorld(issues=[SCOPED], pr=green, files=over, tree=None))) == "unreadable"
    assert len(_sessions(store, goal.id)) == 1

    assert await tick_goal(goal, ctx(FakeWorld(issues=[SCOPED], pr=green, files=over))) == "resumed"
    correction = _sessions(store, goal.id)[0]
    assert correction.kind == "implement_feature" and "SCOPE_EXCEEDED" in rec.comments[-1][1]
    assert "devclaw/goal/world.py" in rec.comments[-1][1] and "donegate.py" not in rec.comments[-1][1].split("nowhere:")[1]
    store.claim_pending(correction.id)
    store.mark_done(correction.id, "{}", pr_url="u", exit=EXIT_DONE)

    record = _comment(40, 5, "x", "scope", head="abc123", task=t.id)
    assert await tick_goal(goal, ctx(FakeWorld(issues=[SCOPED], pr=green, files=over, comments=[record]))) == "blocked"
    assert "SCOPE_EXCEEDED" in rec.comments[-1][1] and len(_sessions(store, goal.id)) == 2

    # the waiver is per head: a later owner comment never disables the check for a new head
    h3 = gh.PrFacts("open", 5, "u", "def456", ci="green")
    later = FakeWorld(issues=[SCOPED], pr=h3, files=over, comments=[record, _comment(41, 5, "@devclaw also fix Y")])
    assert await tick_goal(goal, ctx(later)) == "blocked" and "SCOPE_EXCEEDED" in rec.comments[-1][1]
    # ...while an owner reply to the SCOPE_EXCEEDED block waives the head that block was posted on
    block = _comment(50, 5, "x", "block", task="t", head="def456", why="SCOPE_EXCEEDED")
    replied = FakeWorld(issues=[SCOPED], pr=h3, files=over, comments=[record, block, _comment(51, 5, "@devclaw ok")])
    assert await _scope_gate(ctx(replied), goal, await ctx(replied).world.read(goal), correction) is None

    answered = FakeWorld(issues=[SCOPED], pr=green, files=over,
                         comments=[record, _comment(41, 5, "@devclaw those are fine")])
    assert await tick_goal(goal, ctx(answered)) == "gate"  # the owner's word waives the check

    assert scope_extras(over, "no file is named here", BASE_TREE) == []
    # prose that merely looks like a file, or a directory that is not in the tree, names no scope
    claude = ("devclaw/engine/claude.py",)
    for prose in ("Bug in Node.js handling", "Upgrade Next.js and Vue.js", "use a layout like foo/bar/ here",
                  "see https://docs.python.org/3/library/json.html and https://github.com/o/r/blob/main/README.md"):
        assert scope_extras(claude, prose, BASE_TREE) == []
    # a real file: by '/' (even a new one), or by existing in the base tree; a tree directory counts
    assert scope_extras(claude, "Fix new/thing.py", BASE_TREE) == list(claude)
    assert scope_extras(claude, "Fix world.py", BASE_TREE) == list(claude)
    # any extension names a file, not a closed list: .go, .csproj, .razor
    for name in ("cmd/server/main.go", "src/Api/Api.csproj", "src/Pages/Index.razor"):
        assert scope_extras((name, "devclaw/x.py"), f"Fix the handler in {name}; see docs.", BASE_TREE) == ["devclaw/x.py"]
    assert scope_extras(("main.go",), "Fix main.go.", BASE_TREE | {"main.go"}) == []
    assert scope_extras(("docs/flows/x.md",), "see docs/flows/ and tick.py", BASE_TREE | {"tick.py"}) == []
    # docs, the spec/test of a named file and a lockfile of a named or changed manifest ride along
    named = "Edit devclaw/goal/tick.py and frontend/src/a/foo.ts"
    companions = ("docs/INDEX.md", "frontend/src/a/foo.spec.ts", "tests/test_tick.py", "frontend/package-lock.json")
    assert scope_extras(("devclaw/goal/tick.py",) + companions, named, BASE_TREE) == ["frontend/package-lock.json"]
    assert scope_extras(("frontend/package.json",) + companions[-1:], named + " and frontend/package.json", BASE_TREE) == []
    assert scope_extras(("frontend/package.json", "frontend/package-lock.json", "devclaw/x.py"), named, BASE_TREE) == [
        "frontend/package.json", "devclaw/x.py"]


def _deleted(path):
    return f"diff --git a/{path} b/{path}\ndeleted file mode 100644\nindex 1a2b3c4..0000000\n--- a/{path}\n+++ /dev/null\n@@ -1,2 +0,0 @@\n-x = 1\n-y = 2\n"


def _added(path, *lines):
    return (f"diff --git a/{path} b/{path}\nnew file mode 100644\nindex 0000000..1a2b3c4\n--- /dev/null\n+++ b/{path}\n"
            f"@@ -0,0 +1,{len(lines)} @@\n" + "".join(f"+{ln}\n" for ln in lines))


def _edited(path):
    return f"diff --git a/{path} b/{path}\nindex 1a2b3c4..5d6e7f8 100644\n--- a/{path}\n+++ b/{path}\n@@ -1,2 +1,2 @@\n x = 1\n-y = 2\n+y = 3\n"


#: an additive migration with a down step (H1's exception): a nullable column and its index, dropped again below the marker
ADDITIVE = ("-- +goose Up", "ALTER TABLE users ADD COLUMN nickname text;", "CREATE INDEX users_nickname ON users (nickname);",
            "-- +goose Down", "DROP INDEX users_nickname;", "ALTER TABLE users DROP COLUMN nickname;")


@pytest.mark.parametrize("body, files, diff", [(b, f, None) for b, f in [
    ("## Done when\n- /health returns 200", ()),
    # a deletion whose only paths are tests and docs is reversible (#996): it
    # trips neither the contract's destructive vocabulary nor a migration path,
    # so it merges on the verdict alone and never asks the owner to decide
    ("## Done when\n- the suite no longer ships the retired snapshot fixtures",
     ("tests/test_legacy_snapshot.py", "docs/legacy.md")),
]] + [
    # H1's additive-migration exception (#1064), proven by the PR's own diff: a new SQL migration whose
    # down step drops exactly what it adds
    ("## Done when\n- the migration 0004_add_nickname.sql adds a nullable `nickname` column to users, with a down step",
     ("db/migrations/0004_add_nickname.sql",), _added("db/migrations/0004_add_nickname.sql", *ADDITIVE)),
    ("## Done when\n- /health returns 200", ("db/migrations/0004_add_nickname.sql", "app/users.py"),
     _added("db/migrations/0004_add_nickname.sql", *ADDITIVE) + _edited("app/users.py")),
    ("## Done when\n- an audit table exists", ("migrations/0005_audit.up.sql", "migrations/0005_audit.down.sql"),
     _added("migrations/0005_audit.up.sql", "CREATE TABLE audit (id serial PRIMARY KEY, at timestamp NOT NULL);",
            "CREATE INDEX audit_at ON audit (at);") + _added("migrations/0005_audit.down.sql", "DROP TABLE audit;")),
])
async def test_an_achieved_verdict_merges_and_closes(harness, body, files, diff):
    store, queue, rec, goal, ctx = harness
    issues = [gh.Issue(1, "t", body, "open", ("ready",))]
    await tick_goal(goal, ctx(FakeWorld(issues=issues, files=files, diff=diff)))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE)
    green = gh.PrFacts("open", 5, "u", "abc123", ci="green")
    await tick_goal(goal, ctx(FakeWorld(pr=green, issues=issues, files=files, diff=diff)))
    review = _sessions(store, goal.id)[0]
    store.claim_pending(review.id)
    verdict = '```json\n{"achieved": true, "clauses": [{"clause": "/health returns 200", "satisfied": true, "evidence": "app.py:health, tests/test_health.py"}], "summary": "ok"}\n```'
    store.mark_done(review.id, json.dumps({"agent_output": verdict}), exit=EXIT_REVIEW)
    assert await tick_goal(goal, ctx(FakeWorld(pr=green, issues=issues, files=files, diff=diff))) == "closed"
    assert rec.merges == [("u", "abc123")] and "achieved=1" in rec.comments[0][1]
    # no hard_to_reverse block was posted: the verdict record is the only comment
    assert len(rec.comments) == 1 and "devclaw:verdict" in rec.comments[0][1]
    assert store.get_goal(goal.id).outcome == "achieved"


@pytest.mark.parametrize("body, files, diff", [(b, f, None) for b, f in [
    # a migration: named by the contract, then named only by the PR's paths
    ("## Done when\n- the users table migration runs on deploy", ()),
    ("## Done when\n- /health returns 200", ("db/migrations/0003_add_col.sql",)),
    # a deletion (#996). The host reads the contract's words and the PR's path
    # names, never the diff body, so a deletion is hard three ways: the contract
    # says files are deleted, the contract carries a destructive statement, or
    # the PR touches a `.sql` file outside any migrations/ directory.
    ("## Done when\n- the retired devclaw/legacy/v1.py handler is deleted", ("devclaw/legacy/v1.py",)),
    ("## Done when\n- the orphaned rows are gone: DROP TABLE legacy_sessions", ()),
    ("## Done when\n- /health returns 200", ("db/teardown.sql",)),
    # every migration stays hard, an additive one with a down step included
    ("## Done when\n- a migration adds a nullable column to users", ("db/migrations/0004.sql",)),
    ("## Done when\n- the migration 0004_add_nickname.sql adds a nullable `nickname` column to users, with a down step",
     ("db/migrations/0004_add_nickname.sql",)),
    ("## Done when\n- a migration adds a column with a down step and DROP TABLE legacy", ("db/migrations/0004.sql",)),
    ("## Done when\n- migrate: add a new table orders_archive and move old orders into it, with a rollback", ()),
    ("## Done when\n- migrate: add a new table orders_archive and insert old orders into it, with a rollback", ()),
    ("## Done when\n- migrate: add a new column status and populate it from orders, with a down step", ()),
    ("## Done when\n- add an index on users.email\n- migrate payments to remove the legacy column, with a rollback script",
     ("db/migrations/0005.sql",)),
    # with no diff read, H1's exceptions are never proven (#1064): every deletion waits for the owner's merge
    ("## Done when\n- delete the backup copies", ()),
    ("## Done when\n- delete the merged branches", ()),
    ("## Done when\n- delete the dead code", ("devclaw/legacy/v1.py",)),
    ("## Done when\n- the dead code is deleted from the production database", ()),
    ("## Done when\n- delete the inactive customer rows from the database\n- remove the unused helper", ()),
    ("## Done when\n- delete unused customer accounts older than two years", ()),
    ("## Done when\n- the nightly job deletes unreferenced uploads from the bucket", ()),
    ("## Done when\n- delete the legacy_sessions table and the dead code that wrote to it", ()),
    ("## Done when\n- delete stale user rows and their backup copies", ()),
    ("## Done when\n- delete the dead code with its legacy_sessions table", ()),
    ("## Done when\n- delete the dead code. Also the customer records older than two years.", ()),
    ("## Done when\n- delete the backup copies; and the users table too", ()),
    ("## Done when\n- delete the merged branches\n and the customer rows they referenced", ()),
    ("## Done when\n- delete the dead code\n\n and the legacy_sessions table it wrote to", ()),
]] + [
    # H1's deletion exception is not implemented (#1064): a proven whole-file deletion still waits for the merge
    ("## Done when\n- delete the dead code", ("devclaw/legacy/v1.py",), _deleted("devclaw/legacy/v1.py")),
    ("## Done when\n- delete the backup copies", ("config.yml.bak", "docs/old.md.orig"), _deleted("config.yml.bak") + _deleted("docs/old.md.orig")),
    ("## Done when\n- delete the staging database", ("infra/staging_db.tf",), _deleted("infra/staging_db.tf")),
    # an exception excuses only the object the diff proves it for (#1064): one unproven path, and the PR is hard
    ("## Done when\n- delete the dead code", ("devclaw/legacy/v1.py", "devclaw/users.py"),
     _deleted("devclaw/legacy/v1.py") + _edited("devclaw/users.py")),
    ("## Done when\n- delete the dead code", ("devclaw/legacy/v1.py", "devclaw/users.py"), _deleted("devclaw/legacy/v1.py")),
    ("## Done when\n- delete the merged branches", ("docs/branches.md",), _edited("docs/branches.md")),
    ("## Done when\n- delete the old migration", ("db/migrations/0001.sql",), _deleted("db/migrations/0001.sql")),
    ("## Done when\n- delete the dead code", ("a.py",), "diff --git a/a.py b/b.py\nsimilarity index 90%\nrename from a.py\nrename to b.py\n"),
    ("## Done when\n- /health returns 200", ("db/migrations/0003.sql",), _edited("db/migrations/0003.sql")),
    ("## Done when\n- /health returns 200", ("migrations/0005_x.py",), _added("migrations/0005_x.py", "def upgrade(): pass", "def downgrade(): pass")),
    ("## Done when\n- /health returns 200", ("migrations/0005.up.sql",), _added("migrations/0005.up.sql", "CREATE TABLE audit (id int);")),
    ("## Done when\n- /health returns 200", ("migrations/0005.up.sql", "migrations/0005.down.sql"),
     _added("migrations/0005.up.sql", "CREATE TABLE audit (id int);") + _added("migrations/0005.down.sql", "DROP TABLE audit;", "DROP TABLE users;")),
    *[("## Done when\n- /health returns 200", ("db/migrations/0004.sql",), _added("db/migrations/0004.sql", *up, "-- down", *down)) for up, down in [
        (["ALTER TABLE users ADD COLUMN plan int NOT NULL;"], ["ALTER TABLE users DROP COLUMN plan;"]),
        (["ALTER TABLE users ADD COLUMN plan int;", "UPDATE users SET plan = 1;"], ["ALTER TABLE users DROP COLUMN plan;"]),
        (["CREATE TABLE archive (id int);", "INSERT INTO archive SELECT id FROM orders;"], ["DROP TABLE archive;"]),
        (["CREATE TABLE a (x text DEFAULT '--'); DROP TABLE users; --", ");"], ["DROP TABLE a;"]),
        (["CREATE TABLE IF NOT EXISTS users (id int);"], ["DROP TABLE users;"]),
        (['CREATE TABLE "Users" (id int);'], ["DROP TABLE users;"]),
        (['create table "q(a int);create table users(id int);create table x"(b int);'],
         ['drop table if exists "q;drop table x";', "drop table users;"]),
        (["create table t([a);create table users(id int);create table x(b] int);"],
         ["drop table t;", "drop table users;", "drop table x;"]),
        (["ALTER TABLE users ADD COLUMN plan int, DROP COLUMN legacy;"], ["ALTER TABLE users DROP COLUMN plan;"]),
        (["ALTER TABLE users ADD COLUMN plan int;"], []),
    ]],
])
async def test_a_hard_to_reverse_change_never_merges_without_the_owners_merge(harness, body, files, diff):
    """Issue 979, fail-closed: an achieved verdict on a migration/deletion/data
    change posts one decision and waits; only the owner's `merge` after it
    squash-merges. Nothing else spawns a session or merges."""
    store, queue, rec, goal, ctx = harness
    issues = [gh.Issue(1, "t", body, "open", ("ready",))]
    await tick_goal(goal, ctx(FakeWorld(issues=issues)))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE)
    green = gh.PrFacts("open", 5, "u", "abc123", ci="green")
    await tick_goal(goal, ctx(FakeWorld(pr=green, issues=issues, files=files, diff=diff)))
    review = _sessions(store, goal.id)[0]
    store.claim_pending(review.id)
    verdict = '```json\n{"achieved": true, "clauses": [{"clause": "c", "satisfied": true, "evidence": "x"}]}\n```'
    store.mark_done(review.id, json.dumps({"agent_output": verdict}), exit=EXIT_REVIEW)
    ruled = FakeFleet("refused-ruled")  # not even a ruling releases a merge across H1 (#1064)
    assert await tick_goal(goal, ctx(FakeWorld(pr=green, issues=issues, files=files, diff=diff), ruled)) == "blocked"
    assert rec.merges == [] and "why=hard_to_reverse" in rec.comments[-1][1] and "merge" in rec.pings[-1]
    assert [c[0] for c in ruled.calls] == ["hard_to_reverse"] and len(_sessions(store, goal.id)) == 2
    records = [_comment(30, 5, "v", "verdict", head="abc123", task=review.id, achieved="1", unreadable="0"),
               _comment(31, 5, "b", "block", task="-", head="abc123", why="hard_to_reverse")]

    def world(*owner, login="host"):
        return FakeWorld(pr=green, issues=issues, files=files, comments=[*records, *owner], login=login, diff=diff)
    assert await tick_goal(goal, ctx(world())) == "blocked"
    assert len(rec.comments) == 2
    ask = _comment(33, 5, "b", "block", task="-", head="abc123", why="hard_to_reverse")
    for i, answer in enumerate(("@devclaw looks fine", "@devclaw do not merge", "@devclaw merge it later")):
        before = len(rec.comments)
        assert await tick_goal(goal, ctx(world(_comment(32, 5, answer)))) == "blocked"
        assert len(rec.comments) == before + 1 and "waits for a merge decision" in rec.comments[-1][1]
        assert await tick_goal(goal, ctx(world(_comment(32, 5, answer), ask))) == "blocked"  # answered once, never again
        assert len(rec.comments) == before + 1
    assert rec.merges == [] and len(_sessions(store, goal.id)) == 2
    assert await tick_goal(goal, ctx(world(_comment(29, 5, "@devclaw merge", author="o", association="OWNER")))) == "blocked"  # older than the ask
    for stranger in (dict(author="mallory", association="NONE"), dict(author="", association=""),
                     dict(author="mallory", association="MEMBER"), dict(author="mallory", association="COLLABORATOR")):
        before = len(rec.comments)
        assert await tick_goal(goal, ctx(world(_comment(34, 5, "@devclaw merge", **stranger)))) == "blocked"
        assert len(rec.comments) == before + 1
    assert await tick_goal(goal, ctx(world(_comment(34, 5, "@devclaw merge", author="host"), login=""))) == "blocked"
    assert "OWNER" in rec.comments[-1][1] and rec.merges == []
    for releaser, login in ((dict(author="host", association="MEMBER"), "host"), (dict(author="HOST", association="MEMBER"), "host"),
                            (dict(author="denys", association="OWNER"), "host"), (dict(author="denys", association="OWNER"), "")):
        assert await tick_goal(goal, ctx(world(_comment(34, 5, "@devclaw decide: merge", **releaser), login=login))) == "closed"
        assert rec.merges == [("u", "abc123")]
        rec.merges.clear()
    notice = _comment(34, 5, "b", "block", task="-", head="abc123", why="hard_to_reverse")  # posted while the owner's merge (33) landed
    assert await tick_goal(goal, ctx(world(_comment(32, 5, "@devclaw rename it"), _comment(33, 5, "@devclaw merge", author="denys", association="OWNER"), notice))) == "closed"
    assert rec.merges == [("u", "abc123")]


REFUSED = '```json\n{"achieved": false, "clauses": [{"clause": "/health returns 200", "satisfied": false, "evidence": "route missing"}, {"clause": "docs updated", "satisfied": true, "evidence": "docs/a.md"}]}\n```'
GREEN = gh.PrFacts("open", 5, "u", "abc123", ci="green")


async def _reviewed(store, goal, ctx, agent_output, failed=False):
    """Drive a goal to a finished review session whose output is ``agent_output``."""
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE)
    await tick_goal(goal, ctx(FakeWorld(pr=GREEN)))
    review = _sessions(store, goal.id)[0]
    store.claim_pending(review.id)
    if failed:
        store.mark_failed(review.id, "the review session moved HEAD", exit=EXIT_REVIEW, result_json=json.dumps({"agent_output": agent_output}))
    else:
        store.mark_done(review.id, json.dumps({"agent_output": agent_output}), exit=EXIT_REVIEW)
    return review


ACHIEVED = '```json\n{"achieved": true, "clauses": [{"clause": "c", "satisfied": true, "evidence": "x"}]}\n```'
CONTRADICTORY = '```json\n{"achieved": false, "clauses": [{"clause": "c", "satisfied": true, "evidence": "x"}]}\n```'


@pytest.mark.parametrize("output, unreadable, failed", [
    ("Looks good to me.", "1", False),
    ('```json\n{"achieved": false, "clauses": [{"clause": "c", "satisfied": false, "evidence": "x"}], "question": "which?"}\n```', "0", False),
    (ACHIEVED, "1", True),
    (CONTRADICTORY, "0", False),
])
async def test_an_unreadable_or_questioning_verdict_stops_the_goal(harness, output, unreadable, failed):
    """No fix session without readable, answerable clauses: only the owner's answer wakes the goal."""
    store, queue, rec, goal, ctx = harness
    review = await _reviewed(store, goal, ctx, output, failed)
    assert (await tick_goal(goal, ctx(FakeWorld(pr=GREEN)))) in ("blocked", "gate unreadable")
    assert rec.merges == [] and f"unreadable={unreadable}" in rec.comments[0][1] and "fix=0" in rec.comments[0][1]
    record = _comment(30, 5, "v", "verdict", head="abc123", task=review.id, achieved="0", unreadable=unreadable, fix="0")
    assert await tick_goal(goal, ctx(FakeWorld(pr=GREEN, comments=[record]))) == "blocked"
    assert len(_sessions(store, goal.id)) == 2
    answered = FakeWorld(pr=GREEN, comments=[record, _comment(31, 5, "@devclaw keep going")])
    assert await tick_goal(store.get_goal(goal.id), ctx(answered)) == "spawned"


async def test_a_ruled_unreadable_review_resumes_with_a_fresh_review(harness):
    """#1064: a fleet ruling on an unreadable verdict reviews the head again; a done-gate
    question stops for the owner even on a ruling, since a fresh review cannot see it."""
    store, queue, rec, goal, ctx = harness
    await _reviewed(store, goal, ctx, "Looks good to me.")
    assert await tick_goal(goal, ctx(FakeWorld(pr=GREEN), FakeFleet("refused-ruled"))) == "gate"
    assert _sessions(store, goal.id)[0].kind == "review_repository" and rec.pings == []


async def test_a_ruled_done_gate_question_still_reaches_the_owner(harness):
    store, queue, rec, goal, ctx = harness
    question = '```json\n{"achieved": false, "clauses": [{"clause": "c", "satisfied": false, "evidence": "x"}], "question": "which?"}\n```'
    await _reviewed(store, goal, ctx, question)
    assert await tick_goal(goal, ctx(FakeWorld(pr=GREEN), FakeFleet("refused-ruled"))) == "blocked"
    assert len(_sessions(store, goal.id)) == 2 and "which?" in rec.pings[-1] and "devclaw:decided" not in rec.comments[-1][1]


@pytest.mark.parametrize("exit_", [EXIT_DONE, "NOTHING", "DELIVERED"])
async def test_a_not_achieved_verdict_starts_a_fix_session_then_stops_after_two_rounds(harness, exit_):
    """A refusal is work, never an idle goal: the fix session's brief lists the unsatisfied
    clauses; the third refusal stops with what remains."""
    store, queue, rec, goal, ctx = harness
    review = await _reviewed(store, goal, ctx, REFUSED)
    assert await tick_goal(goal, ctx(FakeWorld(pr=GREEN))) == "spawned"
    fix = _sessions(store, goal.id)[0]
    assert fix.kind == "implement_feature" and rec.merges == [] and "fix=1" in rec.comments[0][1]
    assert fix.goal == "o/r#1" and "route missing" in fix.refused and "docs updated" not in fix.refused
    store.claim_pending(fix.id)
    store.mark_done(fix.id, "{}", pr_url="u", exit=exit_)
    refusal = _comment(29, 5, "v", "verdict", head="abc123", task=review.id, achieved="0", unreadable="0", fix="1")
    assert await tick_goal(store.get_goal(goal.id), ctx(FakeWorld(pr=GREEN, comments=[refusal]))) == "blocked"
    assert "without moving the head" in rec.comments[-1][1]
    # the read after posting carries the new record: the count is the thread's, never the host's
    from devclaw.goal.tick import _settle_review
    review = store.get_task(review.id)
    refusals = [_comment(30 + i, 5, "v", "verdict", head="abc123", task=f"t{i}", achieved="0", unreadable="0", fix="1") for i in range(3)]
    for n, outcome in ((2, "spawned"), (3, "blocked")):
        world = FakeWorld(pr=GREEN, comments=refusals[:n])
        assert await _settle_review(ctx(world), goal, await ctx(world).world.read(goal), review) == outcome
    assert "Still unsatisfied" in rec.comments[-1][1] and "/health returns 200" in rec.comments[-1][1]


async def test_a_verdict_counts_only_for_the_head_it_read(harness):
    """The PR moved while the review ran: its achieved verdict is about a head
    that is no longer delivered, so nothing merges and a fresh session starts."""
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE)
    await tick_goal(goal, ctx(FakeWorld(pr=gh.PrFacts("open", 5, "u", "abc123", ci="green"))))
    review = _sessions(store, goal.id)[0]
    store.claim_pending(review.id)
    store.set_task_pre_run_sha(review.id, "abc123")
    verdict = '```json\n{"achieved": true, "clauses": [{"clause": "c", "satisfied": true, "evidence": "x"}]}\n```'
    store.mark_done(review.id, json.dumps({"agent_output": verdict}), exit=EXIT_REVIEW)
    moved = gh.PrFacts("open", 5, "u", "def456", ci="green")
    assert await tick_goal(store.get_goal(goal.id), ctx(FakeWorld(pr=moved))) == "spawned"
    assert rec.merges == [] and rec.comments == []


def test_the_verdict_claim_never_beats_the_clauses():
    """Pillar 7, mechanically: 'achieved' with an unsatisfied clause is not achieved,
    a question is not an achievement, no JSON is unreadable (fails closed) — and a
    valid verdict is READ whatever prose or extra JSON surrounds it (#1013)."""
    assert not parse_verdict('```json\n{"achieved": true, "clauses": [{"clause": "c", "satisfied": true, "evidence": ""}]}\n```').achieved
    assert not parse_verdict('```json\n{"achieved": true, "clauses": [{"clause": "c", "satisfied": true, "evidence": "x"}], "question": "which?"}\n```').achieved
    assert parse_verdict("I think it is fine.").unreadable
    assert parse_verdict('```json\n{"achieved": true, "clauses": []}\n```').unreadable
    assert parse_verdict('```json\n{"achieved": true, "clauses": [{"clause": "c", "satisfied": true, "evidence": "x"}]}\n```').achieved
    # a valid bare verdict with brace-carrying prose on both sides is read
    noisy = ('The contract says {Done when} names one clause; my read follows.\n'
             '{"achieved": true, "clauses": [{"clause": "c", "satisfied": true, "evidence": "x"}]}\n'
             'Out of scope: the set {a, b}. Nothing else changed.')
    assert parse_verdict(noisy).achieved and not parse_verdict(noisy).unreadable
    # trailing text after a bare object, and a trailing non-verdict object
    assert parse_verdict('{"achieved": true, "clauses": [{"clause": "c", "satisfied": true, "evidence": "x"}]}\nThanks!').achieved
    assert parse_verdict('{"achieved": true, "clauses": [{"clause": "c", "satisfied": true, "evidence": "x"}]}\n{"status": "done"}').achieved
    # of two fenced blocks the LAST valid verdict wins
    two = ('```json\n{"achieved": true, "clauses": [{"clause": "c", "satisfied": true, "evidence": "x"}]}\n```\n'
           'On a second read the evidence was missing:\n'
           '```json\n{"achieved": true, "clauses": [{"clause": "c", "satisfied": false, "evidence": "missing"}]}\n```')
    assert not parse_verdict(two).achieved and not parse_verdict(two).unreadable
    # still unreadable: a non-object, and an object that names no clauses
    assert parse_verdict("[1, 2]").unreadable
    assert parse_verdict('```json\n{"note": "looks fine"}\n```').unreadable


async def test_a_merged_pr_closes_the_goal(harness):
    store, queue, rec, goal, ctx = harness
    assert await tick_goal(goal, ctx(FakeWorld(pr=gh.PrFacts("merged", 5, "u", "abc")))) == "closed"
    assert store.get_goal(goal.id).outcome == "achieved" and len(_sessions(store, goal.id)) == 0


async def test_the_daily_session_cap_is_read_from_the_rows(harness, monkeypatch):
    from devclaw import config as _config

    monkeypatch.setattr(_config, "sessions_per_day", lambda: 1)
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_failed(t.id, "timeout", exit="INTERRUPTED", exit_detail="timeout")
    assert await tick_goal(goal, ctx(FakeWorld())) == "capped"
    assert len(_sessions(store, goal.id)) == 1


@pytest.mark.parametrize("kind, outcome", [("implement_feature", "resumed"), ("review_repository", "gate")])
async def test_an_interrupted_session_resumes_without_a_world_change(harness, kind, outcome):
    """A fresh session of the same kind: an interrupted review is a review again,
    never a code session that could propose DONE past the gate."""
    store, queue, rec, goal, ctx = harness
    world = FakeWorld()
    tid = queue.submit(kind=kind, workspace_dir=goal.workspace_dir, goal="g", parent_goal_id=goal.id, pump=False)
    store.claim_pending(tid)
    store.mark_failed(tid, "timeout", exit="INTERRUPTED", exit_detail="timeout")
    assert await tick_goal(store.get_goal(goal.id), ctx(world)) == outcome
    tasks = _sessions(store, goal.id)
    assert len(tasks) == 2 and tasks[0].kind == kind


async def test_a_green_credential_wakes_a_goal_blocked_on_it(harness):
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", exit="NOTHING")
    assert await tick_goal(store.get_goal(goal.id), ctx(FakeWorld())) == "idle"
    assert await tick_goal(store.get_goal(goal.id), ctx(FakeWorld(creds=("NODE_AUTH_TOKEN",)))) == "spawned"


async def test_one_session_per_project_lane(tmp_path):
    from devclaw.goal.service import GoalService

    store = StateStore(str(tmp_path / "t.db"))

    async def never(req):
        raise AssertionError("engine ran")

    queue = TaskQueue(store, runner=never)
    rec = Recorder()
    ws = tmp_path / "proj"
    ws.mkdir()
    for gid in ("a", "b"):
        store.create_goal(id=gid, project_id="p", workspace_dir=str(ws), repo_url=REPO,
                          objective="o", issues=[1 if gid == "a" else 2], branch=f"goal/{gid}")
    world = FakeWorld(issues=[gh.Issue(1, "one", "x", "open", ("ready",)), gh.Issue(2, "two", "y", "open", ("ready",))])
    svc = GoalService(queue, store, notifier=rec, world_reader=world.reader(),
                      post_comment=rec.post_comment, merge=rec.merge, lease=_lease_in_place, tick_seconds=900)
    outcomes = await svc.tick_all()
    assert outcomes == {"a": "spawned", "b": "lane busy"}
    assert len(store.list_tasks(limit=10)) == 1


# ---- the ready gate: an unshaped issue never starts, and never silently continues ----

async def _create(tmp_path, issue_labels):
    store = StateStore(str(tmp_path / "r.db"))
    world = FakeWorld(issues=[gh.Issue(1, "t", "## Done when\n- x", "open", issue_labels)])
    svc = GoalService(TaskQueue(store, runner=None), store, notifier=Recorder(), world_reader=world.reader(),
                      lease=_lease_in_place, tick_seconds=900)
    return svc, store


async def test_create_goal_refuses_an_issue_without_the_ready_label(tmp_path):
    svc, store = await _create(tmp_path, ())
    with pytest.raises(ValueError, match=r"#1 .*'ready'"):
        await svc.create_goal("g", project_id="p", workspace_dir=str(tmp_path), repo_url=REPO, issues=[1])
    assert store.get_goal("g") is None


async def test_create_goal_accepts_a_ready_issue(tmp_path):
    svc, store = await _create(tmp_path, ("ready",))
    out = await svc.create_goal("g", project_id="p", workspace_dir=str(tmp_path), repo_url=REPO, issues=[1])
    assert out["id"] == "g"


async def test_an_issue_without_ready_is_reported_once_and_the_goal_keeps_running(harness):
    store, queue, rec, goal, ctx = harness
    world = FakeWorld(issues=[gh.Issue(1, "t", "## Done when\n- x", "open", ())])
    assert await tick_goal(goal, ctx(world)) == "spawned"
    assert len(_sessions(store, goal.id)) == 1
    assert len(rec.comments) == 1 and "devclaw:notice" in rec.comments[0][1] and "devclaw:block" not in rec.comments[0][1]
    assert "#1" in rec.comments[0][1] and "`ready`" in rec.comments[0][1] and not rec.pings
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", exit="NOTHING", exit_detail="nothing to do")
    world.comments = [_comment(2000, 1, "note", "notice", why="issue_not_ready", issue=1)]
    for _ in range(3):  # the note is a fact on the thread: not repeated, and it wakes nothing
        assert await tick_goal(store.get_goal(goal.id), ctx(world)) == "idle"
    assert len(rec.comments) == 1 and len(_sessions(store, goal.id)) == 1


async def test_what_a_gate_could_not_check_is_said_once_on_the_thread_and_wakes_nothing(harness):
    """#1053: a mutation check that could not run passes the gate, loudly — the
    engine's ``notes`` become one notice record per goal, never repeated by a
    later session with the same note, never a session."""
    store, queue, rec, goal, ctx = harness
    world = FakeWorld()
    assert await tick_goal(goal, ctx(world)) == "spawned"
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, json.dumps({"status": "ok", "notes": ["the one-mutation check did not run: no venv"]}),
                    exit="NOTHING", exit_detail="nothing to do")
    world.comments = [_comment(1999, 1, "**devclaw note:** the one-mutation check did not run: no venv",
                               "notice", why="unchecked", task="an-earlier-session")]
    assert await tick_goal(store.get_goal(goal.id), ctx(world)) == "idle"
    assert not rec.comments  # the same note an earlier session posted is not said again
    world.comments = [_comment(1999, 1, "**devclaw note:** the one-mutation check did not run: elsewhere",
                               "notice", why="unchecked", task="an-earlier-session")]
    assert await tick_goal(store.get_goal(goal.id), ctx(world)) == "idle"
    assert len(rec.comments) == 1 and rec.comments[0][0] == 1
    assert "devclaw:notice" in rec.comments[0][1] and "did not run: no venv" in rec.comments[0][1]
    rec.comments.clear()
    store.mark_done(t.id, json.dumps({"status": "ok", "notes": ["no test file was recognised",
                                                                "the one-mutation check did not run: no venv"]}),
                    exit="NOTHING", exit_detail="nothing to do")
    assert await tick_goal(store.get_goal(goal.id), ctx(world)) == "idle"
    assert len(rec.comments) == 1 and "did not run: no venv" in rec.comments[0][1]
    world.comments = [_comment(1999, 1, "**devclaw note:** no test file was recognised; the one-mutation check "
                               "did not run: no venv", "notice", why="unchecked", task="an-earlier-session")]
    store.mark_done(t.id, json.dumps({"status": "ok", "notes": ["the one-mutation check did not run: no venv"]}),
                    exit="NOTHING", exit_detail="nothing to do")
    rec.comments.clear()
    assert await tick_goal(store.get_goal(goal.id), ctx(world)) == "idle"
    assert not rec.comments  # each note is deduped on its own, not as the joined line
    world.comments = [_comment(2000, 1, "note", "notice", why="unchecked", task=t.id)]
    for _ in range(2):
        assert await tick_goal(store.get_goal(goal.id), ctx(world)) == "idle"
    assert not rec.comments and len(_sessions(store, goal.id)) == 1


async def test_a_label_removed_after_creation_is_reported_on_the_next_round_and_the_goal_continues(harness):
    store, queue, rec, goal, ctx = harness
    world = FakeWorld()
    assert await tick_goal(goal, ctx(world)) == "spawned" and not rec.comments
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", exit="NOTHING", exit_detail="nothing to do")
    world.issues = [gh.Issue(1, "Add /health", "## Done when\n- /health returns 200", "open", ())]
    assert await tick_goal(store.get_goal(goal.id), ctx(world)) == "idle"
    assert len(rec.comments) == 1 and "devclaw:notice" in rec.comments[0][1]
    world.comments = [_comment(2000, 1, "note", "notice", why="issue_not_ready", issue=1)]
    world.pr = gh.PrFacts("open", 5, "u", "abc", ci="green")
    assert await tick_goal(store.get_goal(goal.id), ctx(world)) == "spawned"
    assert len(rec.comments) == 1


# ---- #1066: a goal that waits with nothing in flight says so ------------------------------------

async def _stalled(harness, case):
    """Drive a goal to the brink of one non-progressing state; return the context of the tick that stalls it."""
    store, queue, rec, goal, ctx = harness
    if case == "unleased":
        async def no_lease(*_a):
            raise RuntimeError("pool exhausted")
        c = ctx(FakeWorld())
        c.lease = no_lease
        return c
    await tick_goal(goal, ctx(FakeWorld(issues=[SCOPED])))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE)
    green = gh.PrFacts("open", 5, "u", "abc123", ci="green")
    if case == "ci pending":
        return ctx(FakeWorld(pr=gh.PrFacts("open", 5, "u", "abc123", ci="pending")))
    if case == "unreadable":
        return ctx(FakeWorld(pr=gh.PrFacts("unknown", ci_detail="gh down")))
    if case == "SCOPE_EXCEEDED":
        over = ("devclaw/goal/donegate.py", "devclaw/goal/world.py")
        record = _comment(40, 5, "x", "scope", head="abc123", task="earlier")  # its correction already ran
        return ctx(FakeWorld(issues=[SCOPED], pr=green, files=over, comments=[record]))
    body = "## Done when\n- the migration drops the old table"
    issues = [gh.Issue(1, "t", body, "open", ("ready",))]
    await tick_goal(goal, ctx(FakeWorld(pr=green, issues=issues, files=("a.py",))))
    review = _sessions(store, goal.id)[0]
    store.claim_pending(review.id)
    verdict = '```json\n{"achieved": true, "clauses": [{"clause": "c", "satisfied": true, "evidence": "x"}]}\n```'
    store.mark_done(review.id, json.dumps({"agent_output": verdict}), exit=EXIT_REVIEW)
    return ctx(FakeWorld(pr=green, issues=issues, files=("migrations/0001.sql",)))


_STALL_OUTCOME = {"ci pending": "ci pending", "unreadable": "unreadable", "unleased": "unleased",
                  "SCOPE_EXCEEDED": "blocked", "hard to reverse": "blocked"}


@pytest.mark.parametrize("case", list(_STALL_OUTCOME))
async def test_a_goal_waiting_with_nothing_in_flight_shows_an_attention_row_with_since(harness, case):
    """Fail-loud: every non-progressing state records a stall the console's
    attention row and the #1061 export both carry, `since` kept across repeat
    ticks and cleared the moment a tick moves the goal."""
    from devclaw.envelopes import _goal_envelope
    from devclaw.server.routes._attention import attention

    store, queue, rec, goal, ctx = harness
    stalling = await _stalled(harness, case)
    assert await tick_goal(goal, stalling) == _STALL_OUTCOME[case]
    g = store.get_goal(goal.id)
    assert g.stall_kind == case and g.stall_since
    last = store.latest_task_for_goal(goal.id)
    row = attention(g.to_dict(), last, [], json.loads(g.last_seen_json or "null"), {})  # the fingerprint as the spawn left it
    assert row and row["kind"] == case and row["since"] == g.stall_since and row["question"]
    env = _goal_envelope(g, last)
    assert env["detail"] == case and env["since"].startswith("20")
    assert (env["state"] == "input-required") == (case in ("SCOPE_EXCEEDED", "hard to reverse"))

    store._db.execute("UPDATE goals SET stall_since = 1 WHERE id = ?", (goal.id,))
    store._db.commit()
    assert await tick_goal(store.get_goal(goal.id), stalling) == _STALL_OUTCOME[case]
    assert store.get_goal(goal.id).stall_since == 1  # a repeat stall is one long wait

    moving = FakeWorld(pr=gh.PrFacts("open", 5, "u", "abc123", ci="green")) if case != "unleased" else FakeWorld()
    assert await tick_goal(store.get_goal(goal.id), ctx(moving)) in ("spawned", "gate", "resumed", "closed")
    assert store.get_goal(goal.id).stall_kind is None


async def test_a_new_goal_whose_first_read_fails_shows_an_attention_row(harness):
    """Review-1 of #1066: the row exists before any session ran."""
    from devclaw.server.routes._attention import attention

    store, queue, rec, goal, ctx = harness
    assert await tick_goal(goal, ctx(FakeWorld(pr=gh.PrFacts("unknown", ci_detail="gh down")))) == "unreadable"
    g = store.get_goal(goal.id)
    assert store.latest_task_for_goal(goal.id) is None
    row = attention(g.to_dict(), None, [], None, {})
    assert row and row["kind"] == "unreadable" and row["since"] == g.stall_since


# ---- #1072: every stop that waits only for the owner exports as input-required ---------------------

async def _waiting_on_the_owner(harness, case):
    """Drive a goal into one host stop; return the tick outcome."""
    store, queue, rec, goal, ctx = harness
    if case == "DONE without a PR":
        await tick_goal(goal, ctx(FakeWorld()))
        t = _sessions(store, goal.id)[0]
        store.claim_pending(t.id)
        store.mark_done(t.id, "{}", exit=EXIT_DONE)
        return await tick_goal(store.get_goal(goal.id), ctx(FakeWorld()))
    if case == "workspace prep failed":
        stalling = await _stalled(harness, "unleased")
        for _ in range(4):
            assert await tick_goal(store.get_goal(goal.id), stalling) == "unleased"
        return await tick_goal(store.get_goal(goal.id), ctx(FakeWorld()))
    if case == "red CI after a green local verify":
        await _delivered(store, goal, ctx)
        return await tick_goal(store.get_goal(goal.id), ctx(FakeWorld(pr=RED)))
    if case in ("SCOPE_EXCEEDED", "hard to reverse"):
        return await tick_goal(store.get_goal(goal.id), await _stalled(harness, case))
    if case == "done-gate unreadable twice":
        await tick_goal(goal, ctx(FakeWorld()))
        t = _sessions(store, goal.id)[0]
        store.claim_pending(t.id)
        store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE)
        records = [_comment(30 + i, 5, "v", "verdict", head="abc123", task=f"r{i}", achieved="0", unreadable="1", fix="0") for i in (0, 1)]
        records.append(_comment(40, 5, "@devclaw keep going"))  # the owner has answered the first stop; the second review fails again
        return await tick_goal(store.get_goal(goal.id), ctx(FakeWorld(pr=GREEN, comments=records)))
    question = '```json\n{"achieved": false, "clauses": [{"clause": "c", "satisfied": false, "evidence": "x"}], "question": "which?"}\n```'
    if case in ("done-gate question", "done-gate unreadable"):
        await _reviewed(store, goal, ctx, question if case == "done-gate question" else "Looks good to me.")
        return await tick_goal(store.get_goal(goal.id), ctx(FakeWorld(pr=GREEN)))
    assert case == "done-gate refused"  # the fix session ended without moving the head
    review = await _reviewed(store, goal, ctx, REFUSED)
    await tick_goal(store.get_goal(goal.id), ctx(FakeWorld(pr=GREEN)))
    fix = _sessions(store, goal.id)[0]
    store.claim_pending(fix.id)
    store.mark_done(fix.id, "{}", pr_url="u", exit=EXIT_DONE)
    refusal = _comment(29, 5, "v", "verdict", head="abc123", task=review.id, achieved="0", unreadable="0", fix="1")
    return await tick_goal(store.get_goal(goal.id), ctx(FakeWorld(pr=GREEN, comments=[refusal])))


OWNER_WAITING_STOPS = ["hard to reverse", "SCOPE_EXCEEDED", "DONE without a PR", "done-gate unreadable twice",
                       "done-gate unreadable", "done-gate question", "done-gate refused",
                       "red CI after a green local verify", "workspace prep failed"]


def test_every_owner_waiting_stop_has_a_case():
    assert set(OWNER_WAITING_STOPS) == OWNER_STALLS


@pytest.mark.parametrize("case", OWNER_WAITING_STOPS)
async def test_a_goal_the_host_stops_for_the_owner_exports_input_required(harness, case):
    """#1072: a stop only the owner can answer is stored as the goal's stall, so the export
    says `input-required`/`owner` whatever the last task's exit was; the next tick that moves the goal clears it."""
    from devclaw.envelopes import _goal_envelope

    store, queue, rec, goal, ctx = harness
    assert await _waiting_on_the_owner(harness, case) == "blocked"
    g = store.get_goal(goal.id)
    env = _goal_envelope(g, store.latest_task_for_goal(goal.id))
    assert (env["state"], env["owner"], env["detail"]) == ("input-required", "owner", case)


async def test_the_green_done_path_stays_working_while_the_automatic_done_gate_runs(harness):
    from devclaw.envelopes import _goal_envelope

    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE)
    for outcome in ("gate", "running"):  # the review is spawned, then holds the goal
        assert await tick_goal(store.get_goal(goal.id), ctx(FakeWorld(pr=GREEN))) == outcome
        env = _goal_envelope(store.get_goal(goal.id), store.latest_task_for_goal(goal.id))
        assert (env["state"], env["owner"]) == ("working", "devclaw")


# ---- #1151: a world that cannot be read is not an empty one --------------------------------------

@pytest.mark.parametrize("broken", ["issue", "comments"])
@pytest.mark.parametrize("case", ["merge gate", "blocked goal", "idle goal"])
async def test_a_tick_that_cannot_read_an_issue_or_its_thread_does_nothing(harness, monkeypatch, case, broken):
    """A failed ``gh`` read once merged a hard-to-reverse change (no issue, no words), posted a second stop (no
    thread) and cost two sessions per blip. The tick is ``unreadable``: nothing spawned, posted, filed or merged."""
    store, queue, rec, goal, ctx = harness
    world = FakeWorld()
    if case == "merge gate":
        issues = [gh.Issue(1, "t", "## Done when\n- delete the legacy billing records", "open", ("ready",))]
        await _reviewed(store, goal, ctx, ACHIEVED, issues)
        world = FakeWorld(pr=GREEN, issues=issues, files=("app/billing.py",))
    else:
        await tick_goal(goal, ctx(world))
        t = _sessions(store, goal.id)[0]
        store.claim_pending(t.id)
        store.mark_done(t.id, "{}", exit="BLOCKED" if case == "blocked goal" else "NOTHING", exit_detail="which db?")
        if case == "blocked goal":
            world = FakeWorld(comments=[_comment(10, 1, "q", "block", task=t.id, head="-", why="session_blocked")])
    sessions, seen = len(_sessions(store, goal.id)), store.get_goal(goal.id).last_seen_json

    async def down(*args, **kwargs):
        return 1, "HTTP 502: Bad Gateway"

    monkeypatch.setattr(gh, "gh", down)
    decide = FakeFleet("recorded")
    failing = ctx(world, decide)  # the PRODUCTION reader for the broken half
    failing.world = replace(failing.world, **{broken: getattr(WorldReader(), broken)})
    assert await tick_goal(store.get_goal(goal.id), failing) == "unreadable"
    assert (rec.comments, rec.pings, rec.merges, decide.calls) == ([], [], [], [])
    assert len(_sessions(store, goal.id)) == sessions and store.get_goal(goal.id).last_seen_json == seen
    assert store.get_goal(goal.id).stall_kind == "unreadable"
    assert await tick_goal(store.get_goal(goal.id), ctx(world)) == {"merge gate": "blocked", "blocked goal": "blocked", "idle goal": "idle"}[case]
    assert len(_sessions(store, goal.id)) == sessions and rec.merges == []


def _reads_once(ctx: TickContext) -> TickContext:
    """The tick's first read (the issue's thread and the PR's) succeeds, every read after it fails."""
    real, calls = ctx.world.comments, []

    async def comments(repo_url, n):
        if len(calls) >= 2:
            raise gh.IssueError("gh down")
        calls.append(n)
        return await real(repo_url, n)

    ctx.world = replace(ctx.world, comments=comments)
    return ctx


class _Thread(FakeWorld):
    """A world whose comments are what the tick has posted."""

    def __init__(self, rec, **kw):
        super().__init__(**kw)
        self.rec = rec

    def reader(self) -> WorldReader:
        async def comments(repo_url, n):
            posted = [_comment(1000 + i, number, body) for i, (number, body) in enumerate(self.rec.comments, 1)]
            return [c for c in [*posted, *self.comments] if c.number == n]

        return replace(super().reader(), comments=comments)


@pytest.mark.parametrize("record", ["decided", "scope", "verdict", "answered review"])
async def test_a_failed_reread_spawns_nothing_and_the_next_tick_delivers_what_the_record_owes(harness, record):
    """#1151: the tick posted a record, then could not read the thread back. No session that tick; the next one
    starts the session that record promised, with no second comment, filing or ping. An owner who spoke in between
    gets a session that reads them, never a review that could merge over their word."""
    store, queue, rec, goal, ctx = harness
    decide = FakeFleet("recorded")
    if record == "decided":
        await _delivered(store, goal, ctx)
        world = _Thread(rec, pr=RED)
    elif record == "scope":
        await tick_goal(goal, ctx(FakeWorld(issues=[SCOPED])))
        t = _sessions(store, goal.id)[0]
        store.claim_pending(t.id)
        store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE)
        world = _Thread(rec, pr=GREEN, issues=[SCOPED], files=("devclaw/goal/donegate.py", "devclaw/goal/world.py"))
    else:
        await _reviewed(store, goal, ctx, REFUSED if record == "verdict" else "Looks good to me.")
        world = _Thread(rec, pr=GREEN)
    sessions = len(_sessions(store, goal.id))
    assert await tick_goal(store.get_goal(goal.id), _reads_once(ctx(world, decide))) == "unreadable"
    assert len(_sessions(store, goal.id)) == sessions
    posted, filed = len(rec.comments), len(decide.calls)
    if record == "answered review":
        world.comments.append(_comment(2000, 5, "@devclaw do not merge, fix the route first"))
    assert await tick_goal(store.get_goal(goal.id), ctx(world, decide)) in ("spawned", "resumed")
    assert len(rec.comments) == posted and len(decide.calls) == filed and rec.pings == []
    newest = _sessions(store, goal.id)[0]
    assert len(_sessions(store, goal.id)) == sessions + 1 and newest.kind == "implement_feature"
    assert (record == "verdict") == bool(newest.refused)


@pytest.mark.parametrize("stop, waits", [("hard to reverse", "hard to reverse"), ("session blocked", None)])
async def test_one_failed_read_neither_erases_an_owner_stall_nor_outlives_the_recovery(harness, stop, waits):
    """#1151: an unreadable tick observes nothing, so a goal waiting on the owner still says so afterwards, and
    "unreadable" does not stick to a blocked goal once it is read again."""
    store, queue, rec, goal, ctx = harness
    if stop == "hard to reverse":
        assert await tick_goal(goal, await _stalled(harness, stop)) == "blocked"
        world = FakeWorld(pr=GREEN, comments=[_comment(50, 5, "b", "block", task="-", head="abc123", why="hard_to_reverse")])
    else:
        await tick_goal(goal, ctx(FakeWorld()))
        t = _sessions(store, goal.id)[0]
        store.claim_pending(t.id)
        store.mark_done(t.id, "{}", exit="BLOCKED", exit_detail="which db?")
        world = FakeWorld(comments=[_comment(10, 1, "q", "block", task=t.id, head="-", why="session_blocked")])
    failed = ctx(FakeWorld(pr=gh.PrFacts("unknown", ci_detail="gh down")))
    assert await tick_goal(store.get_goal(goal.id), failed) == "unreadable"
    assert await tick_goal(store.get_goal(goal.id), ctx(world)) == "blocked"
    assert store.get_goal(goal.id).stall_kind == waits


# ---- #1159: a goal whose branch cannot be placed stops with the fact ------------------------------

async def test_a_branch_that_cannot_be_placed_stops_on_the_fourth_row(harness, tmp_path):
    """Fail-loud: placement failing for real (an unfetchable origin) is retried until the breaker's 3 rows plus
    the first after its hold, then stops once — the fact posted, filed with the fleet, one ping."""
    store, queue, rec, goal, ctx = harness
    subprocess.run(["git", "init", "-q", goal.workspace_dir], check=True)
    subprocess.run(["git", "-C", goal.workspace_dir, "remote", "add", "origin", str(tmp_path / "gone")], check=True)
    decide, world = FakeFleet("filed"), _Thread(rec)

    async def tick():
        outcome = await tick_goal(store.get_goal(goal.id), ctx(world, decide))
        await queue.drain()
        return outcome

    assert [await tick() for _ in range(4)] == ["spawned", "resumed", "resumed", "resumed"]
    assert _sessions(store, goal.id)[0].status == "pending" and rec.comments == []  # the breaker holds the 4th
    store.clear_workspace_break(goal.workspace_dir)
    queue.pump()
    await queue.drain()
    assert [await tick(), await tick()] == ["blocked", "blocked"]
    assert len(_sessions(store, goal.id)) == 4 and len(rec.comments) == len(rec.pings) == len(decide.calls) == 1
    assert "devclaw:block" in rec.comments[0][1] and "fetch failed" in rec.comments[0][1]
    world.comments.append(_comment(2000, 1, "@devclaw the remote is back"))
    assert await tick() == "resumed" and len(_sessions(store, goal.id)) == 5


async def test_a_placement_failure_that_clears_earlier_never_blocks(harness):
    store, queue, rec, goal, ctx = harness
    stalling = await _stalled(harness, "unleased")
    for _ in range(2):
        for _ in range(3):
            assert await tick_goal(store.get_goal(goal.id), stalling) == "unleased"
        assert await tick_goal(store.get_goal(goal.id), ctx(FakeWorld())) == "resumed"  # placed this time
        t = _sessions(store, goal.id)[0]
        store.claim_pending(t.id)
        store.mark_failed(t.id, "x", exit="INTERRUPTED", exit_detail="engine error: silent stream")
    assert rec.comments == [] and rec.pings == []


async def test_an_unplaced_review_the_fleet_resumes_stays_a_review(harness):
    """The resume keeps the kind, also when the re-read behind the ruling fails and the next tick owes it."""
    store, queue, rec, goal, ctx = harness
    await tick_goal(goal, ctx(FakeWorld()))
    t = _sessions(store, goal.id)[0]
    store.claim_pending(t.id)
    store.mark_done(t.id, "{}", pr_url="u", exit=EXIT_DONE)
    stalling = await _stalled(harness, "unleased")
    stalling.world = FakeWorld(pr=GREEN).reader()
    for _ in range(4):
        assert await tick_goal(store.get_goal(goal.id), stalling) == "unleased"
    world, decide = _Thread(rec, pr=GREEN), FakeFleet("recorded")
    assert await tick_goal(store.get_goal(goal.id), _reads_once(ctx(world, decide))) == "unreadable"
    assert await tick_goal(store.get_goal(goal.id), ctx(world, decide)) == "gate"
    assert _sessions(store, goal.id)[0].kind == "review_repository" and len(decide.calls) == 1

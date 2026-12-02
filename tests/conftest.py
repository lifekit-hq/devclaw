"""Shared test fixtures + hermeticity guards."""

import asyncio
import os
import pathlib
import tempfile

import pytest

# Give the suite its own devclaw.db. `devclaw.server._state` builds a real
# StateStore/ProjectRegistry AT IMPORT TIME against DEVCLAW_DB, which defaults
# to `devclaw.db` relative to CWD — so any test importing `devclaw.server.tools`
# wrote a live database into the repo root. Under `-n auto` that one file is
# shared by every worker, which is how a schema migration became a race. One
# path per worker process (PYTEST_XDIST_WORKER is set before conftest imports;
# empty when running -n0). Module-level, not a fixture: import-time side
# effects need the env var already in place.
# SET, never setdefault — for TWO reasons, and setdefault defeated both.
#
# 1. Inheritance. Under `-n auto` the xdist CONTROLLER imports this file first
#    and execnet spawns every worker with the controller's os.environ, so a
#    worker's own setdefault sees the value already present and does nothing.
#    Every worker then opened the CONTROLLER's database — the suffix below read
#    `main`, never `gw3`, and the per-worker path this pin promises was dead
#    code. Sixteen processes sharing one file, while `devclaw.server._state`
#    builds a real StateStore AT IMPORT TIME, means sixteen concurrent
#    `PRAGMA journal_mode = WAL` on it: a lock race a quiet dev box wins and the
#    loaded VPS runner loses. The loser fails to IMPORT the module, its tests
#    vanish from that worker's collection, and xdist aborts the whole run on the
#    mismatch — which is what painted CI red from 2026-09-08 17:45 onward with
#    no commit responsible, tracking instance load instead.
# 2. Ambience. CI runs on the deploy host; an ambient DEVCLAW_DB would be
#    adopted and point the suite at a real database (same reasoning as
#    DEVCLAW_SELF_REPO below, which already got this right).
#
# mkdtemp is unique per process, so once the value is no longer inherited each
# worker gets its own file; the worker suffix stays as legible belt-and-braces.
os.environ["DEVCLAW_DB"] = str(
    pathlib.Path(tempfile.mkdtemp(prefix="devclaw-suite-"))
    / f"devclaw-{os.environ.get('PYTEST_XDIST_WORKER', 'main')}.db"
)

# The instance's OWN repo slug. Since spec 038 this is load-bearing on a path
# the suite drives: a worker-reported environment deficiency files the gap
# through the issue doorway at the hold, and unset is what makes that a stated
# no-op that spawns nothing (FR-006). Inherited from the ambient environment it
# would flip a stubbed settle into a real `gh issue create` against a real
# repository — and CI runs on the same host devclaw is deployed to, so the
# suite would behave one way there and another in a sandbox. Cleared, never
# defaulted: tests that need it set it explicitly with monkeypatch.
os.environ.pop("DEVCLAW_SELF_REPO", None)

from devclaw import config as _config
from devclaw.engine import workspace as _workspace_mod


@pytest.fixture(autouse=True)
def _no_credential_probes(monkeypatch):
    """The world fingerprint probes GitHub for live credentials; the suite
    never reaches the network."""
    from devclaw import probes as _probes

    monkeypatch.setattr(_probes, "probe_github_token", lambda token, timeout_s=5.0: None)


#: Program basenames a test process must NEVER spawn for real.
_CONTAINER_BINARIES = frozenset(("docker", "tailscale"))

#: The cognition binary — the quota. A test that reaches it burns a real
#: `claude --print` call on an authenticated dev machine and fails in CI
#: (no binary), and the two outcomes disagree, which is how a silent skip
#: turned fail-closed hid for a day (2026-09-06: the admission lint's judge).
#: Injected fakes (``FakeClaude``, a patched ``_judge_undecided``) never reach
#: the spawn; the opt-in live cognition evals lift the guard themselves.
_COGNITION_BINARIES = frozenset(("claude", os.path.basename(_config.CLAUDE_BIN)))

#: ``gh <noun> <verb>`` verbs that only READ. Everything else is treated as a
#: write, because this guard must fail CLOSED like every other brake in the
#: system: a denylist of mutating verbs silently admits the next one anybody
#: adds (`secret set`, `workflow run`, `release upload`), and the cost of being
#: wrong is a change to a live repository that outlives the test that made it.
#: The price of the allowlist is that a NEW read has to be named here — a
#: loud, one-line failure with the fix in the message.
_GH_READ_VERBS = frozenset(("view", "list", "status", "checks", "diff"))

#: ``gh api`` flags that turn the default GET into a POST. `gh` does this
#: implicitly whenever a field is supplied, so a method flag is not the only
#: tell.
_GH_API_WRITE_FLAGS = ("-f", "-F", "--field", "--raw-field", "--input")

_GH_GUARD_HINT = (
    "The pytest suite is fully stubbed — a test must NEVER perform a real "
    "GitHub write (it lands in a live repository and outlives the test). Stub "
    "the seam your test reaches: inject a fake `post_comment` / `merge` into "
    "the GoalService. "
    "If this really is a READ, add its verb to _GH_READ_VERBS in conftest."
)


def _is_gh_write(base: str, args: tuple) -> bool:
    """True unless this ``gh`` invocation is a recognised read."""
    if base != "gh":
        return False
    strings = [str(a) for a in args]
    if not strings:
        return False  # bare `gh` prints help
    if strings[0] == "api":
        for i, a in enumerate(strings):
            if a.startswith("--method="):
                return a.split("=", 1)[1].upper() != "GET"
            if a.startswith("-X") and len(a) > 2:  # glued: -XPOST
                return a[2:].upper() != "GET"
            if a in ("-X", "--method") and i + 1 < len(strings):
                return strings[i + 1].upper() != "GET"
            if a in _GH_API_WRITE_FLAGS or a.startswith(("-f=", "-F=")):
                return True
        return False
    return not (len(strings) >= 2 and strings[1] in _GH_READ_VERBS)


_COGNITION_GUARD_HINT = (
    "The pytest suite is fully stubbed — a test must NEVER spawn the real "
    "`claude` CLI (it is the account's quota, and CI has no binary). Inject a "
    "fake engine (`TaskQueue(store, runner=...)`)."
)

_GUARD_HINT = (
    "The pytest suite is fully stubbed — a test must NEVER launch real "
    "docker/tailscale (a 2026-07-14 pytest run leaked a live, "
    "restart-unless-stopped `devclaw-deploy-g` container on two hosts). "
    "Stub the chokepoint your test actually reaches instead: inject a fake "
    "engine or runner."
)

_TREEHOUSE_GUARD_HINT = (
    "The pytest suite is fully stubbed — a test must NEVER lease or return a "
    "real treehouse worktree (the pool is shared with live sessions). Inject a "
    "`lease` into TickContext / GoalService, or patch "
    "`devclaw.engine.workspace._treehouse_sync`."
)


@pytest.fixture(autouse=True)
def _block_real_docker(monkeypatch):
    """Suite-wide hermeticity guard: any attempt to spawn a real ``docker`` or
    ``tailscale`` subprocess fails the test LOUDLY.

    The guard sits at the process-spawn chokepoint (``asyncio.create_subprocess_exec``
    plus the workspace's sync ``_treehouse_sync`` seam) rather than at each caller, so a
    NEW escape hatch is caught too. It raises via ``pytest.fail`` — a BaseException —
    on purpose: best-effort paths like ``tick_donegate._auto_deploy`` swallow
    ``Exception`` by design, which is exactly how the deploy leak stayed silent.

    Tests that inject fake runners (``deploy._run``, ``_treehouse_sync``) replace
    the guarded seam and never reach this wrapper; pure helpers (``deploy_name``,
    ``_build_run_args``, ``deploy_port``) spawn nothing and stay testable; every
    other subprocess (git, gh, python) passes through untouched.
    """
    real_exec = asyncio.create_subprocess_exec

    live_cognition = os.environ.get("DEVCLAW_RUN_COGNITION_EVALS", "0") not in ("0", "", "false", "False")

    async def guarded_exec(program, *args, **kwargs):
        base = os.path.basename(str(program))
        if base in ("sh", "bash") and len(args) > 3 and args[0] == "-c":
            base = os.path.basename(str(args[3]))
        if base in _CONTAINER_BINARIES:
            pytest.fail(
                f"BLOCKED: test tried to spawn a real container-daemon subprocess: "
                f"{program} {' '.join(str(a) for a in args[:8])} ...\n{_GUARD_HINT}"
            )
        if base in _COGNITION_BINARIES and not live_cognition:
            pytest.fail(
                f"BLOCKED: test tried to spawn the real cognition binary: "
                f"{program} {' '.join(str(a) for a in args[:6])} ...\n{_COGNITION_GUARD_HINT}"
            )
        if _is_gh_write(base, args):
            pytest.fail(
                f"BLOCKED: test tried to perform a real GitHub write: "
                f"{program} {' '.join(str(a) for a in args[:6])} ...\n{_GH_GUARD_HINT}"
            )
        return await real_exec(program, *args, **kwargs)

    def guarded_treehouse(project_workspace, *args):
        pytest.fail(
            f"BLOCKED: test tried to run real `treehouse {' '.join(str(a) for a in args[:6])}` "
            f"in {project_workspace}.\n{_TREEHOUSE_GUARD_HINT}"
        )

    monkeypatch.setattr(asyncio, "create_subprocess_exec", guarded_exec)
    monkeypatch.setattr(_workspace_mod, "_treehouse_sync", guarded_treehouse)


@pytest.fixture(autouse=True)
def claim_calls(monkeypatch):
    """The claim label's GitHub writes (#1065) are stubbed suite-wide; the list records
    ``("claim" | "release", issue)`` in order. A test that needs a refusal flips ``.refuse`` (all) or sets ``.refuse_on`` (one issue)."""
    from devclaw import claim

    class Calls(list):
        refuse = False
        refuse_on = None

    calls = Calls()

    async def claim_issue(repo_url, number):
        calls.append(("claim", number))
        return not (calls.refuse or number == calls.refuse_on)

    async def release_issue(repo_url, number):
        calls.append(("release", number))

    monkeypatch.setattr(claim, "claim_issue", claim_issue)
    monkeypatch.setattr(claim, "release_issue", release_issue)
    return calls

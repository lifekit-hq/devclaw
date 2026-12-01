"""The worker image carries the toolchains a project's `.devclaw/verify` runs,
and proves it at build time as the user a session actually is (#1080).

Tripwire, not coverage: a session is `claude -p` inside this one container with
NO Docker socket (ruled: the per-session docker sandbox is gone, #952), so a
repository whose verify needs a toolchain devclaw's image lacks cannot be
verified at all — the goal stops on an environment gap the owner has to close.
That is the "stopped when it shouldn't" axis, and the image is the only place
it can be closed.

Checking the toolchain is present is not enough: a toolchain can be present at
the WRONG major (a .NET 9 SDK cannot build a net10.0 solution; PostgreSQL 16
server binaries cannot open a 17 data directory), and the failure surfaces a
layer away, inside a session's verify, as a confusing compile or `initdb`
error. So the image build itself asserts the majors, and it asserts them under
`USER node` — the unprivileged user every session runs as — because a binary
root can reach and `node` cannot is not a toolchain a session has.

The build-time check lives in ONE committed script, `deploy/assert-image-toolchains`,
invoked by one `RUN` layer (precedent: `deploy/chromium-no-sandbox`, a committed
script the image wires in and `tests/test_worker_image_runs_a_browser.py`
exercises with a fake binary). A script is what makes the check testable
here at all: this suite is fully stubbed — no docker, no image build
(`tests/test_suite_docker_guard.py`) — so the only way to prove the check
REFUSES a wrong version, rather than merely that some version string is
mentioned in a Dockerfile, is to run it against stub binaries that report one.
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
DEPLOY = ROOT / "deploy"
COMPOSE = DEPLOY / "docker-compose.devclaw.yml"

#: The one build-time toolchain check. Contract (no arguments, POSIX sh):
#: exit 0 only when `dotnet --version` reports a 10.x SDK, the three
#: PostgreSQL SERVER binaries (`initdb`, `pg_ctl`, `postgres`) all resolve on
#: PATH, and `pg_ctl --version` reports 17; otherwise exit non-zero with a
#: message on stderr naming the binary at fault.
SCRIPT_REL = "deploy/assert-image-toolchains"
SCRIPT = ROOT / SCRIPT_REL

#: The server binaries a project's verify needs to run its own PostgreSQL —
#: `initdb` to create the cluster, `pg_ctl` to start it, `postgres` because
#: `pg_ctl` execs it. The client libraries alone (libpq, psql) are not these.
PG_SERVER_BINARIES = ("initdb", "pg_ctl", "postgres")

#: Utilities a stub-only PATH still has to offer the script under test. The
#: stub PATH deliberately EXCLUDES the host's real toolchains — this host and
#: the CI runner both carry a `dotnet` that would otherwise answer an
#: "absent binary" case and make the check look like it passed.
_SHELL_UTILITIES = ("sh", "env", "cat", "cut", "tr", "sed", "grep", "awk", "expr")


def test_the_container_memory_limit_is_unmoved():
    """#1080 forbids moving it: the toolchains' cost is measured, not paid for
    by a quiet bump that every concurrent session then has to share."""
    svc = yaml.safe_load(COMPOSE.read_text())["services"]["devclaw-mcp"]
    assert svc["deploy"]["resources"]["limits"]["memory"] == "${DEVCLAW_MCP_MEMORY:-3g}"


# --------------------------------------------------------------------------
# The build-time check itself, against stub binaries
# --------------------------------------------------------------------------
def _script() -> Path:
    assert SCRIPT.is_file(), f"{SCRIPT_REL} does not exist"
    assert os.access(SCRIPT, os.X_OK), f"{SCRIPT_REL} is not executable"
    return SCRIPT


def _stub_path(tmp_path: Path, versions: dict[str, str | None]) -> str:
    """A PATH carrying only the named stubs plus ordinary shell utilities.

    `None` means the binary is ABSENT — the stub is simply not created, and
    the real one on this host is out of reach because the host's bin
    directories are not on this PATH.
    """
    stubs, tools = tmp_path / "stubs", tmp_path / "tools"
    stubs.mkdir()
    tools.mkdir()
    for name, output in versions.items():
        if output is None:
            continue
        stub = stubs / name
        stub.write_text(f"#!/bin/sh\nprintf '%s\\n' {output!r}\n")
        stub.chmod(0o755)
    for utility in _SHELL_UTILITIES:
        found = shutil.which(utility)
        if found:
            (tools / utility).symlink_to(found)
    return f"{stubs}:{tools}"


def _versions(dotnet: str | None = "10.0.403",
              postgres: str | None = "17.2") -> dict[str, str | None]:
    out: dict[str, str | None] = {"dotnet": dotnet}
    for name in PG_SERVER_BINARIES:
        out[name] = None if postgres is None else f"{name} (PostgreSQL) {postgres}"
    return out


def _run(tmp_path: Path, versions: dict[str, str | None]):
    return subprocess.run(
        [str(_script())],
        env={"PATH": _stub_path(tmp_path, versions), "HOME": str(tmp_path)},
        capture_output=True, text=True,
    )


def test_the_check_passes_on_a_10x_sdk_and_17_server_binaries(tmp_path):
    done = _run(tmp_path, _versions())
    assert done.returncode == 0, done.stderr + done.stdout


@pytest.mark.parametrize("versions, named", [
    pytest.param(_versions(dotnet="9.0.305"), "dotnet", id="sdk-one-major-behind"),
    pytest.param(_versions(dotnet="11.0.100"), "dotnet", id="sdk-one-major-ahead"),
    pytest.param(_versions(dotnet=None), "dotnet", id="sdk-absent"),
    pytest.param(_versions(postgres="16.4"), "pg_ctl", id="server-one-major-behind"),
    pytest.param(_versions(postgres="18.1"), "pg_ctl", id="server-one-major-ahead"),
    pytest.param(_versions(postgres=None), "initdb", id="server-absent"),
])
def test_the_check_refuses_a_wrong_or_missing_toolchain(tmp_path, versions, named):
    """Fail LOUD: the wrong major and the missing binary are the same verdict,
    and the message names what is wrong — the build log is the only reader."""
    done = _run(tmp_path, versions)
    assert done.returncode != 0, (
        f"the check passed with {versions}; the image would ship it"
    )
    assert named in done.stderr + done.stdout, (
        f"the check's message must name {named!r}; got: {done.stderr + done.stdout!r}"
    )


@pytest.mark.parametrize("absent", PG_SERVER_BINARIES)
def test_the_check_refuses_a_client_only_postgres(tmp_path, absent):
    """A server binary missing one at a time: `initdb`, `pg_ctl` and `postgres`
    each have to be there — a verify that starts its own cluster needs all three,
    and the client packages ship none of them."""
    versions = _versions()
    versions[absent] = None
    done = _run(tmp_path, versions)
    assert done.returncode != 0, f"the check passed with {absent} missing"
    assert absent in done.stderr + done.stdout

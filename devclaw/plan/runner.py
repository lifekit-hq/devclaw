"""The planning session: one read-only ``claude -p`` run in the project's checkout.

``plan_tick`` takes a ``run_session(prompt) -> text``; this is the production one.
The engine's read-only mode leaves the session only ``Read``, ``Grep`` and ``Glob`` —
no shell, no edit, no MCP server — so the plan cannot touch the repository.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone

from devclaw.engine import EngineRequest
from devclaw.engine.claude import run_turn
from devclaw.loom.limits import classify_failure, pause_seconds
from devclaw.plan.session import RunSession
from devclaw.state_store import StateStore, _now_ms


class PlanPaused(Exception):
    """A usage / auth / outage failure: the account is paused and nothing was recorded on the thread."""


def read_only_session(store: StateStore, workspace_dir: str) -> RunSession:
    async def run(prompt: str) -> str:
        req = EngineRequest(kind="review_repository", workspace_dir=workspace_dir, goal=prompt, read_only=True)
        turn = await run_turn(req, prompt, resume=None)
        if turn.ok:
            return turn.text
        cls = classify_failure(turn.error, now_utc=datetime.now(timezone.utc))
        if cls.is_pausing:  # the same account-wide pause the queue sets; the tick retries once it lifts
            backoff = pause_seconds(cls.retry_after_s, stated=cls.stated, kind=cls.kind)
            store.set_global_pause(_now_ms() + backoff * 1000, f"{cls.kind.value}: {turn.error[:160]}")
            raise PlanPaused(turn.error)
        sys.stderr.write(f"plan: session failed ({cls.kind.value}): {turn.error[:300]}\n")
        return ""  # an unreadable answer: plan_tick records the thread and waits for it to move
    return run

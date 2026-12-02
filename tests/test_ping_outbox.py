"""A ping the relay refused is kept and re-sent on the next tick (north star: ran but needed the owner)."""

from __future__ import annotations

from devclaw.goal.service import GoalService
from devclaw.loom.outbox import CAP, OutboxNotifier
from devclaw.state_store import StateStore
from devclaw.task_queue import TaskQueue


class Relay:
    def __init__(self) -> None:
        self.up, self.got = False, []

    async def send(self, text):
        if self.up:
            self.got.append(text)
        return self.up


async def test_a_failed_ping_is_retried_until_sent(tmp_path):
    store, relay = StateStore(str(tmp_path / "t.db")), Relay()
    box = OutboxNotifier(relay, store)
    assert await box.send("⛔ g1 stopped") is False
    await box.send("✅ g2 achieved")
    assert box.pending() == ["⛔ g1 stopped", "✅ g2 achieved"]  # survives in the store, not the process
    assert OutboxNotifier(relay, store).pending() == box.pending()
    await box.flush()  # relay still down: nothing lost
    assert len(box.pending()) == 2
    relay.up = True
    await box.flush()
    assert relay.got == ["⛔ g1 stopped", "✅ g2 achieved"] and box.pending() == []
    await box.flush()
    assert len(relay.got) == 2  # sent once, never again


async def test_the_next_tick_flushes_the_outbox(tmp_path):
    store, relay = StateStore(str(tmp_path / "t.db")), Relay()
    box = OutboxNotifier(relay, store)
    await box.send("⛔ g1 stopped")
    relay.up = True
    svc = GoalService(TaskQueue(store, runner=None), store, notifier=box, world_reader=object(), tick_seconds=900)
    await svc.tick_all()
    assert relay.got == ["⛔ g1 stopped"]


async def test_a_long_outage_drops_the_oldest_pings(tmp_path):
    store, box = StateStore(str(tmp_path / "t.db")), None
    box = OutboxNotifier(Relay(), store)
    for i in range(CAP + 5):
        await box.send(f"p{i}")
    assert len(box.pending()) == CAP and box.pending()[-1] == f"p{CAP + 4}"

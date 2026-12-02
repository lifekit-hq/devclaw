"""A ping the relay refused is kept and re-sent on the next tick (north star: ran but needed the owner)."""

from __future__ import annotations

from devclaw.goal.service import GoalService
from devclaw.loom.outbox import CAP, MAX_ATTEMPTS, OutboxNotifier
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


class PickyRelay:
    def __init__(self, bad) -> None:
        self.bad, self.got = bad, []

    async def send(self, text):
        if text == self.bad:
            return False
        self.got.append(text)
        return True


async def test_a_permanently_refused_ping_never_holds_back_the_others(tmp_path):
    store, relay = StateStore(str(tmp_path / "t.db")), PickyRelay("bad")
    box = OutboxNotifier(relay, store)
    await box.send("bad")
    await box.send("good-1")
    await box.send("good-2")
    assert relay.got == ["good-1", "good-2"] and box.pending() == ["bad"]
    for _ in range(MAX_ATTEMPTS - 1):
        await box.flush()
    assert box.pending() == ["bad"]  # MAX_ATTEMPTS - 1 refused ticks: still kept
    await box.flush()
    assert box.pending() == [] and relay.got == ["good-1", "good-2"]


async def test_attempts_count_ticks_not_sends(tmp_path):
    store, relay = StateStore(str(tmp_path / "t.db")), Relay()
    box = OutboxNotifier(relay, store)
    await box.send("⛔ g1 stopped")
    for i in range(MAX_ATTEMPTS):  # sends within a tick never age the queued ping
        await box.send(f"noise-{i}")
    assert box.pending()[0] == "⛔ g1 stopped"
    relay.up = True
    await box.flush()
    assert relay.got[0] == "⛔ g1 stopped"

"""A durable ping outbox: a ping the relay did not accept is kept and re-sent
on the next tick, so an outage never leaves a blocked goal unannounced.

A leaf: it holds a notifier (anything with ``async send(text) -> bool``) and a
store (anything with ``get_meta`` / ``set_meta``), and imports neither."""

from __future__ import annotations

import json
import sys

_KEY = "ping_outbox"
#: a long outage drops the OLDEST pings, never grows without bound
CAP = 50
#: a ping the relay refuses this many times is dropped, so one bad ping never holds back the rest
MAX_ATTEMPTS = 20


class OutboxNotifier:
    def __init__(self, inner, store) -> None:
        self._inner = inner
        self._store = store

    def _load(self) -> "list[list]":
        try:
            return [[str(t), int(n)] for t, n in json.loads(self._store.get_meta(_KEY) or "[]")]
        except (ValueError, TypeError):
            return []

    def _save(self, entries: "list[list]") -> None:
        self._store.set_meta(_KEY, json.dumps(entries[-CAP:]))

    def pending(self) -> "list[str]":
        return [t for t, _ in self._load()]

    async def send(self, text: str) -> bool:
        """Try the ping once; a refused one is queued for the next tick's flush."""
        try:
            ok = await self._inner.send(text)
        except Exception:  # noqa: BLE001 — a ping never breaks a tick
            ok = False
        if not ok:
            self._save([*self._load(), [text, 0]])
        return ok

    async def flush(self) -> None:
        """The tick-start retry, the one place an attempt is counted: try every queued
        ping in order, keep the refused ones, drop one past MAX_ATTEMPTS."""
        queue = self._load()
        kept = []
        for text, attempts in queue:
            try:
                ok = await self._inner.send(text)
            except Exception:  # noqa: BLE001 — a ping never breaks a tick
                ok = False
            if ok:
                continue
            if attempts + 1 >= MAX_ATTEMPTS:
                print(f"devclaw: ping dropped after {MAX_ATTEMPTS} refused attempts: {text[:80]!r}", file=sys.stderr)
                continue
            kept.append([text, attempts + 1])
        if kept != queue:
            # pings queued while we awaited stay behind the ones just tried
            self._save([*kept, *self._load()[len(queue) :]])

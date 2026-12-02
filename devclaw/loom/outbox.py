"""A durable ping outbox: a ping the relay did not accept is kept and re-sent
on the next tick, so an outage never leaves a blocked goal unannounced.

A leaf: it holds a notifier (anything with ``async send(text) -> bool``) and a
store (anything with ``get_meta`` / ``set_meta``), and imports neither."""

from __future__ import annotations

import json

_KEY = "ping_outbox"
#: a long outage drops the OLDEST pings, never grows without bound
CAP = 50


class OutboxNotifier:
    def __init__(self, inner, store) -> None:
        self._inner = inner
        self._store = store

    def pending(self) -> "list[str]":
        try:
            return [str(t) for t in json.loads(self._store.get_meta(_KEY) or "[]")]
        except ValueError:
            return []

    def _save(self, texts: "list[str]") -> None:
        self._store.set_meta(_KEY, json.dumps(texts[-CAP:]))

    async def send(self, text: str) -> bool:
        """Queue the ping, then try to deliver everything queued, oldest first."""
        self._save([*self.pending(), text])
        await self.flush()
        return text not in self.pending()

    async def flush(self) -> None:
        """Re-send unsent pings in order; stop at the first the relay refuses."""
        sent = 0
        queue = self.pending()
        for text in queue:
            try:
                ok = await self._inner.send(text)
            except Exception:  # noqa: BLE001 — a ping never breaks a tick
                ok = False
            if not ok:
                break
            sent += 1
        if sent:
            # pings queued while we awaited stay behind the ones just sent
            self._save(self.pending()[sent:])

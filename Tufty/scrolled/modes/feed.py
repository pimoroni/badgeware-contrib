# Modalita' "feed": testo che scorre preso da internet (feeds.py, net.py).
# Finche' non arriva il primo dato si vede "text" (di solito "..."). Quando il
# testo cambia, l'insegna continua a scorrere dalla stessa posizione.

import feeds
from modes.text import TextMode


class FeedMode:
    def __init__(self, slot, matrix, store):
        self.slot, self.m, self.store = slot, matrix, store
        self.key = feeds.key(slot)
        self.speed = slot["speed"]
        self.text = None
        self.tm = None
        self._refresh()

    def _refresh(self):
        txt = self.store.get(self.key) or self.slot["text"] or "..."
        if txt == self.text:
            return
        old = self.tm
        s = dict(self.slot)
        s["text"], s["speed"] = txt, self.speed
        self.tm = TextMode(s, self.m)
        if old is not None:
            self.tm.paused = old.paused
            if self.slot["direction"] != "static":
                self.tm.x = old.x
        self.text = txt

    def set_speed(self, v):
        self.speed = v
        self.tm.set_speed(v)

    def toggle(self):
        return self.tm.toggle()

    def update(self, dt):
        self._refresh()
        self.tm.update(dt)

    def draw(self, t):
        self.tm.draw(t)

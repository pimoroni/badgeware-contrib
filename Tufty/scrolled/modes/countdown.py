# Modalita' "countdown": conto alla rovescia, poi il messaggio finale.
#
# - "duration": parte appena si apre l'insegna; B mette in pausa e riprende,
#   a fine conteggio B ricomincia da capo. Non serve l'ora del badge.
# - "target": tempo che manca a una data e ora (orologio del badge); B non
#   fa niente. Con l'ora mai impostata si vedono dei trattini.
# Il messaggio finale lampeggia; se non entra nello schermo scorre.

import timefmt as T
from ledtext import LedText
from modes.fixed import FixedText
from modes.text import TextMode

BLINK_MS = 500
END_SPEED = 25


class CountdownMode:
    speed = None

    def __init__(self, slot, matrix):
        self.slot, self.m = slot, matrix
        self.ft = FixedText(slot, matrix)
        self.duration = slot.get("duration")
        self.target = slot.get("target")
        self.left_ms = self.duration * 1000 if self.duration else 0
        self.paused = False
        self.end = None

    def remaining(self):
        # secondi che mancano, None se l'orologio del badge non e' impostato
        if self.duration:
            return (self.left_ms + 999) // 1000
        now = rtc.datetime()
        if now[0] < T.MIN_YEAR:
            return None
        return max(0, T.seconds_until(now, self.target))

    def _end_text(self):
        if self.end is None:
            s = dict(self.slot)
            s["text"] = self.slot["end_message"]
            w = LedText(s, self.m).measure(s["text"])
            s["direction"] = "static" if w <= self.m.w - 2 else "rtl"
            s["speed"] = END_SPEED
            self.end = TextMode(s, self.m)
        return self.end

    def update(self, dt):
        if self.duration and not self.paused:
            self.left_ms = max(0, self.left_ms - dt)
        if self.end is not None:
            self.end.update(dt)

    def toggle(self):
        if not self.duration:
            return None
        if self.left_ms == 0:  # finito: si ricomincia
            self.left_ms = self.duration * 1000
            self.paused = False
            self.end = None
            return False
        self.paused = not self.paused
        return self.paused

    def draw(self, t):
        r = self.remaining()
        if r is None:
            self.ft.draw("--:--", t)
        elif r > 0:
            self.ft.draw(T.span(r), t)
        elif (t // BLINK_MS) % 2 == 0:
            if self.slot["end_message"].strip():
                self._end_text().draw(t)
            else:
                self.ft.draw("00:00", t)

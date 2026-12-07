# Modalita' "count": contatore di secondi che sale (cronometro) o scende.
# Parte appena si apre l'insegna; B mette in pausa e riprende. Scendendo si
# ferma a zero e lampeggia; allora B riparte dal valore iniziale.

import timefmt as T
from modes.fixed import FixedText

BLINK_MS = 500


class CountMode:
    speed = None

    def __init__(self, slot, matrix):
        self.ft = FixedText(slot, matrix)
        self.start = slot["start"]
        self.up = slot["up"]
        self.ms = self.start * 1000
        self.paused = False

    def update(self, dt):
        if self.paused:
            return
        if self.up:
            self.ms += dt
        else:
            self.ms = max(0, self.ms - dt)

    def toggle(self):
        if not self.up and self.ms == 0:
            self.ms = self.start * 1000
            self.paused = False
            return False
        self.paused = not self.paused
        return self.paused

    def draw(self, t):
        if self.up:
            sec = self.ms // 1000
        else:
            sec = (self.ms + 999) // 1000
            if sec == 0 and (t // BLINK_MS) % 2:
                return
        self.ft.draw(T.span(sec), t)

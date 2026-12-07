# Modalita' "clock": ora del badge (rtc), 24 o 12 ore, con o senza secondi.
# L'ora si imposta con l'app Clock del firmware (NTP): se non e' mai stata
# impostata si vedono dei trattini.

import timefmt as T
from modes.fixed import FixedText


class ClockMode:
    speed = None

    def __init__(self, slot, matrix):
        self.ft = FixedText(slot, matrix)
        self.h24 = slot["h24"]
        self.seconds = slot["seconds"]

    def update(self, dt):
        pass

    def toggle(self):
        return None  # B non fa niente

    def draw(self, t):
        s, colon = T.clock(rtc.datetime(), self.h24, self.seconds)
        self.ft.draw(s, t, None if colon else s.find(":"))

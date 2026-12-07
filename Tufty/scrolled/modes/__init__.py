# Modalita' delle insegne. Ogni modalita' e' una classe con:
#   __init__(slot, matrix)  prepara (font, colori, posizioni)
#   update(dt)              avanza di dt millisecondi
#   draw(t)                 disegna nella matrice; t = badge.ticks
#   speed / set_speed(v)    velocita' regolabile con SU/GIU (speed None se non serve)
#   toggle()                tasto B: True = in pausa, False = riparte, None = niente

from modes.clock import ClockMode
from modes.count import CountMode
from modes.countdown import CountdownMode
from modes.feed import FeedMode
from modes.pixelart import PixelArtMode
from modes.text import TextMode

MODES = {"text": TextMode, "clock": ClockMode, "countdown": CountdownMode,
         "count": CountMode, "pixelart": PixelArtMode}


def make_mode(slot, matrix, store):
    # store: testi scaricati da internet (chiave feeds.key -> testo)
    if slot["mode"] == "feed":
        return FeedMode(slot, matrix, store)
    return MODES[slot["mode"]](slot, matrix)

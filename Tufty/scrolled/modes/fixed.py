# Numeri fermi al centro (orologio, countdown, contatore).
#
# Le cifre dei font bitmap hanno larghezze diverse: disegnate di seguito, il
# testo cambierebbe larghezza a ogni secondo e "ballerebbe". Qui ogni cifra
# sta in una cella larga quanto la cifra piu' larga, centrata nella cella.
# Le celle si misurano sui LED davvero accesi (ledtext.ink) piu' GAP LED di
# spazio: lo spazio che il font mette dopo ogni lettera e' troppo largo per i
# numeri e li costringerebbe a una scala piu' piccola.
# La scala e' la piu' grande che entra in larghezza; si calcola una volta per
# ogni "forma" del testo (es. "00:00" e "0:00:00") e si tiene in memoria.

from effects import fx
from ledtext import LedText, ink

DIGITS = "0123456789"
GAP = 1        # LED tra un carattere e l'altro, a scala 1
SPACE_W = 2    # larghezza di uno spazio, a scala 1


def pattern(s):
    return "".join("0" if c in DIGITS else c for c in s)


class FixedText:
    def __init__(self, slot, matrix):
        self.m = matrix
        self.lt = LedText(slot, matrix)
        self.full = self.lt.scale
        self.effect = slot["effect"]
        self.fx_speed = slot["effect_speed"]
        name = self.lt.fname
        self.dw = max(ink(name, d)[1] for d in DIGITS)
        self.inks = {}
        self.layouts = {}  # forma -> (scala, larghezza totale)

    def _ink(self, c):
        if c not in self.inks:
            self.inks[c] = (0, SPACE_W) if c == " " else ink(self.lt.fname, c)
        return self.inks[c]

    def _cell(self, c):
        # larghezza della cella a scala 1 (c e' gia' "0" per le cifre)
        return (self.dw if c == "0" else self._ink(c)[1]) + GAP

    def _layout(self, pat):
        lay = self.layouts.get(pat)
        if lay:
            return lay
        units = sum(self._cell(c) for c in pat) - GAP
        scale = self.full
        while scale > 1 and units * scale > self.m.w:
            scale -= 1
        lay = (scale, units * scale)
        self.layouts[pat] = lay
        return lay

    def draw(self, s, t, hide=None):
        # hide: indice di un carattere da non accendere (due punti che lampeggiano)
        pat = pattern(s)
        scale, total = self._layout(pat)
        lt = self.lt
        if lt.scale != scale:
            lt.set_scale(scale)
        x = (self.m.w - total) // 2
        lt.paint(x, total, t)
        img = self.m.img
        n = len(s)
        for i, c in enumerate(s):
            cw = self._cell(pat[i]) * scale
            if c != " " and i != hide:
                dy, vis = fx(self.effect, i, n, t, self.fx_speed, scale)
                if vis:
                    left, w = self._ink(c)
                    img.text(c, x + (cw - GAP * scale - w * scale) // 2 - left * scale, lt.y + dy, scale)
            x += cw

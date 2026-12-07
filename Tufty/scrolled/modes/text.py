# Modalita' "text": testo che scorre (rtl / ltr) o fermo al centro (static).
# Velocita' in LED al secondo. Il testo esce del tutto da un lato prima di
# rientrare dall'altro, come in un'insegna a scorrimento.
#
# Il testo si divide in pezzi con la loro posizione: pezzi di testo e icone
# "[nome]" (icons.py). Con un effetto (effects.py) ogni lettera e ogni icona e'
# un pezzo a se'. I pezzi fuori dallo schermo si saltano.
# Le icone hanno i loro colori; alte quanto le lettere (fattore intero).

import icons
from effects import fx
from ledtext import LedText
from matrix import rgb

_icon_cache = {}  # nome -> (larghezza, altezza, [(pen, rettangoli)])


def _hex(c):
    return (int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16))


def _icon(name):
    if name not in _icon_cache:
        w, h = icons.size(name)
        _icon_cache[name] = (w, h, [(rgb(_hex(c)), r) for c, r in icons.runs(name)])
    return _icon_cache[name]


class TextMode:
    def __init__(self, slot, matrix):
        self.m = matrix
        self.text = slot["text"]
        self.dir = slot["direction"]
        self.speed = slot["speed"]
        self.effect = slot["effect"]
        self.fx_speed = slot["effect_speed"]
        self.lt = LedText(slot, matrix)
        self.parts = icons.split(self.text)
        self.simple = self.effect == "none" and all(k == "t" for k, _ in self.parts)
        self._layout()
        if self.dir == "static":
            while self.lt.scale > 1 and self.w > matrix.w - 2:
                self.lt.set_scale(self.lt.scale - 1)
                self._layout()
        self.paused = False
        self.reset()

    def _layout(self):
        # pezzi: (x relativa, larghezza, testo oppure None, icona oppure None)
        lt = self.lt
        if self.simple:
            self.w = lt.measure(self.text)
            self.pieces = None
            return
        sc = lt.scale
        k = max(1, (lt.gh + 2) // icons.ICON_H)  # fattore delle icone
        top = lt.y + lt.box[0] * sc
        self.k = k
        pieces, x = [], 0
        per_char = self.effect != "none"
        for kind, v in self.parts:
            if kind == "i":
                iw, ih, _ = _icon(v)
                pieces.append((x, iw * k, None, v, top + (lt.gh - ih * k) // 2))
                x += iw * k + sc
            elif per_char:
                for c in v:
                    cw = lt.measure(c)
                    if c != " ":
                        pieces.append((x, cw, c, None, 0))
                    x += cw
            else:
                cw = lt.measure(v)
                pieces.append((x, cw, v, None, 0))
                x += cw
        self.pieces = pieces
        self.w = x

    def reset(self):
        if self.dir == "rtl":
            self.x = float(self.m.w)
        elif self.dir == "ltr":
            self.x = float(-self.w)
        else:
            self.x = float((self.m.w - self.w) // 2)

    def set_speed(self, v):
        self.speed = v

    def toggle(self):
        self.paused = not self.paused
        return self.paused

    def update(self, dt):
        if self.paused or self.dir == "static":
            return
        step = self.speed * dt / 1000
        if self.dir == "rtl":
            self.x -= step
            if self.x < -self.w:
                self.x += self.m.w + self.w
        else:
            self.x += step
            if self.x > self.m.w:
                self.x -= self.m.w + self.w

    def draw(self, t):
        x = int(self.x)
        lt = self.lt
        if self.simple:
            lt.draw(self.text, x, t, self.w)
            return
        lt.paint(x, self.w, t)
        img, mw, k, sc = self.m.img, self.m.w, self.k, lt.scale
        n = len(self.pieces)
        effect = self.effect
        for i, (px, pw, s, icon, iy) in enumerate(self.pieces):
            cx = x + px
            if cx >= mw or cx + pw < 0:
                continue
            dy, vis = (0, True) if effect == "none" else fx(effect, i, n, t, self.fx_speed, sc)
            if not vis:
                continue
            if s is not None:
                img.text(s, cx, lt.y + dy, sc)
                continue
            for pen, rects in _icon(icon)[2]:
                img.pen = pen
                for rx, ry, rw, rh in rects:
                    img.rectangle(cx + rx * k, iy + dy + ry * k, rw * k, rh * k)
            img.pen = lt.pen

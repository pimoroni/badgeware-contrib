# Testo sulla matrice LED: font, dimensione automatica e colori.
#
# L'altezza dichiarata da un font bitmap e' piu' grande delle lettere vere
# (sopra e sotto c'e' spazio vuoto): per riempire la matrice si misurano le
# righe davvero accese di "HELO" e si sceglie la scala intera piu' grande che
# sta nella frazione "fill" dell'altezza.
#
# Colori: uno solo, oppure un gradiente lungo il testo. Con il gradiente in
# movimento i colori si ripetono in ciclo (A B C A) e la sequenza e'
# raddoppiata, cosi' spostando l'asse di un periodo non si vede mai la cucitura.
# Il gradiente scorre a GRADIENT_SPEED LED al secondo (da rifinire sul badge).

from matrix import rgb

BLACK = color.rgb(0, 0, 0)
WHITE = color.rgb(255, 255, 255)
FALLBACK_FONT = "sins"
GRADIENT_SPEED = 12  # LED al secondo

_boxes = {}  # nome font -> (riga del primo pixel acceso, altezza delle lettere)


def glyph_box(name):
    if name not in _boxes:
        probe = image(60, 40)
        probe.antialias = image.OFF
        probe.pen = BLACK
        probe.clear()
        probe.font = getattr(font, name)
        probe.pen = WHITE
        probe.text("HELO", 0, 0, 1)
        top = bottom = None
        for y in range(40):
            for x in range(60):
                if probe.get(x, y).r > 128:
                    if top is None:
                        top = y
                    bottom = y
                    break
        _boxes[name] = (0, 8) if top is None else (top, bottom - top + 1)
    return _boxes[name]


_inks = {}  # (nome font, carattere) -> (prima colonna accesa, larghezza accesa)


def ink(name, c):
    # Larghezza vera di un carattere a scala 1, senza lo spazio che il font
    # aggiunge dopo ogni lettera (serve a stringere le cifre dei numeri).
    k = (name, c)
    if k not in _inks:
        probe = image(40, 40)
        probe.antialias = image.OFF
        probe.pen = BLACK
        probe.clear()
        probe.font = getattr(font, name)
        probe.pen = WHITE
        probe.text(c, 0, 0, 1)
        left = right = None
        for x in range(40):
            for y in range(40):
                if probe.get(x, y).r > 128:
                    if left is None:
                        left = x
                    right = x
                    break
        _inks[k] = (0, 0) if left is None else (left, right - left + 1)
    return _inks[k]


def font_name(name):
    # -> (nome usabile, True se e' quello richiesto)
    if name and hasattr(font, name):
        return name, True
    return FALLBACK_FONT, False


class LedText:
    def __init__(self, style, matrix):
        self.m = matrix
        self.fname, self.font_ok = font_name(style["font"])
        self.font = getattr(font, self.fname)
        top, gh = glyph_box(self.fname)
        if style["size"] == "auto":
            self.scale = max(1, int(matrix.h * style["fill"] // gh))
        else:
            self.scale = style["size"]
        self.box = (top, gh)
        self._place()

        cols = style["colors"]
        self.moving = style["moving_gradient"] and len(cols) > 1
        if len(cols) == 1:
            self.pen = rgb(cols[0])
            self.grad = None
        else:
            if self.moving:
                cyc = cols + [cols[0]]
                seq = cyc + cyc[1:]  # due periodi
            else:
                seq = cols
            n = len(seq) - 1
            stops = [(i / n, rgb(c)) for i, c in enumerate(seq)]
            self.grad = brush.gradient(brush.LINEAR, 0, 0, 1, 0, stops)
            self.pen = self.grad

    def _place(self):
        top, gh = self.box
        self.y = (self.m.h - gh * self.scale) // 2 - top * self.scale
        self.gh = gh * self.scale

    def set_scale(self, n):
        self.scale = n
        self._place()

    def fit(self, s, max_w):
        # testo fermo: rimpicciolisce finche' non sta nella larghezza
        while self.scale > 1 and self.measure(s) > max_w:
            self.scale -= 1
        self._place()

    def measure(self, s):
        img = self.m.img
        img.font = self.font
        return int(img.measure_text(s, self.scale)[0])

    def paint(self, x, width, t):
        # prepara font e colore per un testo largo "width" LED che parte da x
        img = self.m.img
        img.font = self.font
        if self.grad is not None:
            span = max(width, 8)
            if self.moving:
                off = (t * GRADIENT_SPEED / 1000) % span
                self.grad.geometry(x - span + off, 0, x + span + off, 0)
            else:
                self.grad.geometry(x, 0, x + span, 0)
        img.pen = self.pen

    def draw(self, s, x, t, width=None):
        # x in LED; t in ms (per il gradiente in movimento)
        if self.grad is not None and not width:
            width = self.measure(s)
        self.paint(x, width or 0, t)
        self.m.img.text(s, x, self.y, self.scale)

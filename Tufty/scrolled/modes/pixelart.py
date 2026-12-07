# Modalita' "pixelart": un disegno a righe di caratteri, ogni carattere un
# colore della palette ("." e spazio = LED spento). Il disegno e' ingrandito
# del fattore intero piu' grande che entra nella matrice, e centrato.
# Le righe si trasformano una volta sola in rettangoli orizzontali di un
# colore (tratti consecutivi uguali uniti), cosi' ogni fotogramma costa poco.

from matrix import rgb


class PixelArtMode:
    speed = None

    def __init__(self, slot, matrix):
        self.m = matrix
        rows, pal = slot["rows"], slot["palette"]
        gw, gh = len(rows[0]), len(rows)
        s = max(1, min(matrix.w // gw, matrix.h // gh))
        x0 = (matrix.w - gw * s) // 2
        y0 = (matrix.h - gh * s) // 2
        runs = {}
        for y, r in enumerate(rows):
            x = 0
            while x < gw:
                c = r[x]
                x1 = x + 1
                while x1 < gw and r[x1] == c:
                    x1 += 1
                if c not in ". ":
                    runs.setdefault(c, []).append((x0 + x * s, y0 + y * s, (x1 - x) * s, s))
                x = x1
        self.runs = [(rgb(pal[c]), rects) for c, rects in runs.items()]

    def update(self, dt):
        pass

    def toggle(self):
        return None

    def draw(self, _t):
        img = self.m.img
        for pen, rects in self.runs:
            img.pen = pen
            for x, y, w, h in rects:
                img.rectangle(x, y, w, h)

# Renderer a matrice LED.
#
# Il contenuto (testo, orologio, pixel art...) si disegna in un'immagine
# piccola: un pixel = un LED. Ogni fotogramma l'immagine viene ingrandita su
# tutto lo schermo e coperta da una maschera nera con un foro per LED.
# Misure sul badge vero (spike del 2026-12-04): blit scalato ~4,5 ms, maschera
# a tessera ripetuta ~10 ms, totale con il bordo ~19 ms -> 30 fps con VSYNC.

W = 320
H = 240

BLACK = color.rgb(0, 0, 0)


def rgb(t):
    return color.rgb(t[0], t[1], t[2])


def make_tile(p, kind):
    # Tessera p x p: trasparente dove c'e' il LED, nera intorno.
    # Disegnata pixel per pixel: con passi piccoli un cerchio antialiasato copre
    # ogni pixel solo in parte e la maschera diventa un grigio uniforme.
    t = image(p, p)
    t.pen = BLACK
    c = p / 2
    r2 = (p * 0.45) ** 2
    for y in range(p):
        for x in range(p):
            if kind == "round":
                hole = (x + 0.5 - c) ** 2 + (y + 0.5 - c) ** 2 <= r2
            else:  # square: un pixel di separazione a destra e in basso
                hole = x < p - 1 and y < p - 1
            if not hole:
                t.put(x, y)
    return t


class Matrix:
    def __init__(self, led):
        p = led["pitch"]
        self.p = p
        self.w = -(-W // p)  # LED visibili (l'ultimo puo' uscire in parte dallo schermo)
        self.h = -(-H // p)
        # una riga e una colonna in piu', sempre spente: con il blit spostato
        # per la calibrazione, l'ultimo pixel a destra e in basso resta coperto
        self.img = image(self.w + 1, self.h + 1)
        self.img.antialias = image.OFF
        self.off = rgb(led["off_color"])
        self.mask = brush.image(make_tile(p, led["shape"]))
        self.dst = self._calibrate()

    def _calibrate(self):
        # Il blit scalato del firmware 3.0.2 e' nearest-neighbour ma sfasato di
        # un pixel: il primo LED esce largo p+1. Misuriamo lo sfasamento invece
        # di darlo per scontato (puo' cambiare con il firmware) e lo compensiamo
        # spostando il blit, cosi' ogni LED cade esattamente sotto il suo foro.
        img, p = self.img, self.p
        img.pen = color.rgb(255, 0, 0)
        img.clear()
        img.pen = color.rgb(0, 255, 0)
        img.rectangle(1, 1, self.w, self.h)  # riga 0 e colonna 0 restano rosse
        screen.blit(img, rect(0, 0, (self.w + 1) * p, (self.h + 1) * p))
        ox = oy = 0
        for x in range(2 * p):
            if screen.get(x, 2 * p + p // 2).g > 128:
                ox = x - p
                break
        for y in range(2 * p):
            if screen.get(2 * p + p // 2, y).g > 128:
                oy = y - p
                break
        screen.pen = BLACK  # niente resti della prova sullo schermo
        screen.clear()
        return rect(-ox, -oy, (self.w + 1) * p, (self.h + 1) * p)

    def begin(self):
        # tutti i LED spenti
        self.img.pen = self.off
        self.img.clear()

    def present(self):
        screen.blit(self.img, self.dst)
        screen.pen = self.mask
        screen.shape(shape.rectangle(0, 0, W, H))

# Icone nel testo: "[nome]" dentro un testo diventa un piccolo disegno a LED,
# alto quanto le lettere. Funzioni pure (niente API Badgeware): si provano sul PC.
#
# Ogni icona e' disegnata qui, a righe di caratteri come la pixel art: un
# carattere = un LED, "." = spento, le lettere sono colori della tavolozza.
# Altezza massima ICON_H righe; le icone piu' basse si centrano in verticale.
# Un nome tra parentesi quadre che non e' un'icona resta testo normale.

ICON_H = 9

PALETTE = {
    "R": "#ff2a2a", "O": "#ff8c00", "Y": "#ffd400", "G": "#22dd44",
    "C": "#22ccff", "B": "#2a6bff", "W": "#ffffff", "S": "#b4bcc8",
    "N": "#a0522d", "P": "#ff5fb4",
}

ICONS = {
    "heart": (
        ".RR...RR.",
        "RRRR.RRRR",
        "RRRRRRRRR",
        "RRRRRRRRR",
        ".RRRRRRR.",
        "..RRRRR..",
        "...RRR...",
        "....R....",
    ),
    "star": (
        "....Y....",
        "....Y....",
        "...YYY...",
        "YYYYYYYYY",
        ".YYYYYYY.",
        "..YYYYY..",
        "..YY.YY..",
        ".YY...YY.",
        ".Y.....Y.",
    ),
    "smile": (
        "..YYYYY..",
        ".YYYYYYY.",
        "YY.YYY.YY",
        "YY.YYY.YY",
        "YYYYYYYYY",
        "Y.YYYYY.Y",
        "YY.....YY",
        ".YYYYYYY.",
        "..YYYYY..",
    ),
    "sun": (
        "....Y....",
        ".Y.....Y.",
        "...YYY...",
        "..YYYYY..",
        "Y.YYYYY.Y",
        "..YYYYY..",
        "...YYY...",
        ".Y.....Y.",
        "....Y....",
    ),
    "moon": (
        "..YYYY.",
        ".YYY...",
        "YYY....",
        "YYY....",
        "YYY....",
        "YYY....",
        "YYY....",
        ".YYY...",
        "..YYYY.",
    ),
    "cloud": (
        "....SSS....",
        "..SSSSSS...",
        ".SSSSSSSSS.",
        "SSSSSSSSSSS",
        "SSSSSSSSSSS",
        ".SSSSSSSSS.",
    ),
    "partly": (
        ".Y.Y.......",
        "..YYY......",
        "YYYYY.SSS..",
        "..YYSSSSSS.",
        ".YSSSSSSSSS",
        "..SSSSSSSSS",
        "...SSSSSSS.",
    ),
    "rain": (
        "....SSS....",
        "..SSSSSS...",
        ".SSSSSSSSS.",
        "SSSSSSSSSSS",
        ".SSSSSSSSS.",
        "...........",
        ".B..B..B...",
        "B..B..B....",
    ),
    "snow": (
        "....C....",
        ".C..C..C.",
        "..C.C.C..",
        "...CCC...",
        "CCCCCCCCC",
        "...CCC...",
        "..C.C.C..",
        ".C..C..C.",
        "....C....",
    ),
    "fog": (
        "SSSSSSS..",
        ".........",
        ".SSSSSSSS",
        ".........",
        "SSSSSSS..",
        ".........",
        ".SSSSSSSS",
    ),
    "bolt": (
        "...YYYY",
        "..YYYY.",
        ".YYYY..",
        "YYYYYYY",
        "...YYY.",
        "..YYY..",
        ".YYY...",
        ".YY....",
        "Y......",
    ),
    "drop": (
        "...B...",
        "...B...",
        "..BBB..",
        "..BBB..",
        ".BBBBB.",
        "BBBBBBB",
        "BBBBBBB",
        ".BBBBB.",
        "..BBB..",
    ),
    "fire": (
        "...R...",
        "..RR...",
        "..RRR.R",
        ".RRORRR",
        "RROOORR",
        "ROOYOOR",
        "ROYYYOR",
        "ROYYYOR",
        ".RRRRR.",
    ),
    "note": (
        "...CCCCC",
        "...CCCCC",
        "...C...C",
        "...C...C",
        "...C...C",
        ".CCC.CCC",
        "CCCCCCCC",
        ".CC..CC.",
    ),
    "coffee": (
        ".S..S....",
        "..S..S...",
        ".S..S....",
        "NNNNNNN..",
        "NNNNNNNNN",
        "NNNNNNN.N",
        "NNNNNNNNN",
        ".NNNNN...",
        "..NNN....",
    ),
    "bell": (
        "....Y....",
        "...YYY...",
        "..YYYYY..",
        "..YYYYY..",
        "..YYYYY..",
        ".YYYYYYY.",
        "YYYYYYYYY",
        ".........",
        "....Y....",
    ),
    "clock": (
        "..WWWWW..",
        ".W..W..W.",
        "W...W...W",
        "W...W...W",
        "W...WWW.W",
        "W.......W",
        "W.......W",
        ".W.....W.",
        "..WWWWW..",
    ),
    "wifi": (
        ".CCCCCCC.",
        "C.......C",
        "..CCCCC..",
        ".C.....C.",
        "...CCC...",
        ".........",
        "....C....",
    ),
    "check": (
        "........G",
        ".......GG",
        "G.....GG.",
        "GG...GG..",
        ".GG.GG...",
        "..GGG....",
        "...G.....",
    ),
    "cross": (
        "RR...RR",
        "RRR.RRR",
        ".RRRRR.",
        "..RRR..",
        ".RRRRR.",
        "RRR.RRR",
        "RR...RR",
    ),
    "right": (
        "....G....",
        "....GG...",
        "GGGGGGGG.",
        "GGGGGGGGG",
        "GGGGGGGG.",
        "....GG...",
        "....G....",
    ),
    "left": (
        "....G....",
        "...GG....",
        ".GGGGGGGG",
        "GGGGGGGGG",
        ".GGGGGGGG",
        "...GG....",
        "....G....",
    ),
    "up": (
        "...G...",
        "..GGG..",
        ".GGGGG.",
        "GGGGGGG",
        "..GGG..",
        "..GGG..",
        "..GGG..",
        "..GGG..",
        "..GGG..",
    ),
    "down": (
        "..RRR..",
        "..RRR..",
        "..RRR..",
        "..RRR..",
        "..RRR..",
        "RRRRRRR",
        ".RRRRR.",
        "..RRR..",
        "...R...",
    ),
    "euro": (
        "...YYYY.",
        "..Y....Y",
        ".Y......",
        "YYYYYY..",
        ".Y......",
        "YYYYYY..",
        ".Y......",
        "..Y....Y",
        "...YYYY.",
    ),
    "dollar": (
        "...G...",
        ".GGGGG.",
        "G..G...",
        "G..G...",
        ".GGGG..",
        "...G..G",
        "...G..G",
        ".GGGGG.",
        "...G...",
    ),
}

NAMES = tuple(sorted(ICONS))


def split(text):
    # -> lista di parti: ("t", testo) oppure ("i", nome icona)
    out = []
    buf = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == "[":
            j = text.find("]", i + 1)
            if j > i and text[i + 1:j] in ICONS:
                if buf:
                    out.append(("t", "".join(buf)))
                    buf = []
                out.append(("i", text[i + 1:j]))
                i = j + 1
                continue
        buf.append(c)
        i += 1
    if buf:
        out.append(("t", "".join(buf)))
    return out


def has_icons(text):
    return any(k == "i" for k, _ in split(text))


def runs(name):
    # -> [(colore "#rrggbb", [(x, y, larghezza, 1), ...])] in LED dell'icona,
    # con i tratti uguali consecutivi della stessa riga uniti
    rows = ICONS[name]
    by = {}
    for y, r in enumerate(rows):
        x = 0
        while x < len(r):
            c = r[x]
            x1 = x + 1
            while x1 < len(r) and r[x1] == c:
                x1 += 1
            if c != ".":
                by.setdefault(c, []).append((x, y, x1 - x, 1))
            x = x1
    return [(PALETTE[c], rects) for c, rects in sorted(by.items())]


def size(name):
    rows = ICONS[name]
    return len(rows[0]), len(rows)


# meteo: chiave del cielo (feeds.sky) -> icona; di notte il sereno e' la luna
SKY_ICONS = {"w_clear": "sun", "w_partly": "partly", "w_cloudy": "cloud", "w_fog": "fog",
             "w_drizzle": "rain", "w_rain": "rain", "w_snow": "snow", "w_storm": "bolt"}


def sky_icon(sky_key, is_day=True):
    if sky_key == "w_clear" and not is_day:
        return "moon"
    return SKY_ICONS.get(sky_key, "cloud")

# Effetti del testo, carattere per carattere. Funzioni pure (niente API
# Badgeware): si provano sul PC.
#
# fx(effect, i, n, t, speed, scale) -> (dy, visibile)
#   i      indice del carattere, n numero di caratteri
#   t      tempo in ms, speed moltiplicatore (1 = normale)
#   scale  scala del font: le ampiezze crescono con le lettere
#   dy     spostamento verticale in LED
#
# Ampiezze e tempi sono nostri, scelti guardando il risultato sul badge
# (da rifinire).

import math

EFFECTS = ("none", "blink", "wave", "bounce", "shake", "typewriter")

BLINK_MS = 700        # un ciclo acceso + spento
WAVE_MS = 1400        # periodo dell'onda
WAVE_STEP = 0.6       # sfasamento tra due lettere (radianti)
BOUNCE_MS = 1100      # tempo perche' il salto attraversi tutto il testo
BOUNCE_HOP = 0.25     # durata del salto di una lettera, in frazioni del ciclo
SHAKE_MS = 70         # ogni quanto cambia la posizione del tremolio
TYPE_MS = 160         # una lettera ogni TYPE_MS
TYPE_HOLD = 8         # pause a testo completo, in lettere


def _amp(scale, k):
    return max(1, int(scale * k + 0.5))


def _rand(a, b):
    # pseudo-casuale ripetibile da due interi -> 0..1
    x = (a * 73856093) ^ (b * 19349663)
    x = (x ^ (x >> 13)) * 1274126177
    return ((x ^ (x >> 16)) & 0xFFFF) / 65535


def fx(effect, i, n, t, speed, scale):
    t = t * speed
    if effect == "blink":
        return 0, (t % BLINK_MS) < BLINK_MS * 0.6
    if effect == "wave":
        a = 2 * math.pi * t / WAVE_MS - i * WAVE_STEP
        return int(round(math.sin(a) * _amp(scale, 0.8))), True
    if effect == "bounce":
        # una lettera alla volta salta, da sinistra a destra
        ph = (t % BOUNCE_MS) / BOUNCE_MS * (1 + BOUNCE_HOP) - i / max(1, n)
        if 0 <= ph < BOUNCE_HOP:
            return -int(round(math.sin(ph / BOUNCE_HOP * math.pi) * _amp(scale, 1.5))), True
        return 0, True
    if effect == "shake":
        k = int(t // SHAKE_MS)
        return int(round((_rand(k, i) * 2 - 1) * _amp(scale, 0.5))), True
    if effect == "typewriter":
        k = int(t // TYPE_MS) % (n + TYPE_HOLD)
        return 0, i < k
    return 0, True

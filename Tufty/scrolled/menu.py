# Menu impostazioni sul badge (B tenuto premuto).
#
# Le voci cambiano l'insegna corrente dal vivo: l'insegna resta visibile
# dietro al pannello. Le scelte valgono solo per quell'insegna e finche' l'app
# resta aperta (per renderle stabili si usa l'editor); "Ripristina" torna ai
# valori del file. Luci posteriori e lingua valgono per tutta l'app e si
# salvano sul badge (/state).
#
# SU / GIU  voce     A / C  valore     B  chiude

import lingua as L
from effects import EFFECTS
from matrix import W, H

FX_SPEEDS = (0.5, 0.75, 1.0, 1.5, 2.0, 3.0)
PITCHES = (3, 4, 5, 6, 8)
REAR = ("off", "on", "beat")

ROW_H = 17
PANEL_W = 250


def items_for(slot, wifi=False):
    it = []
    if slot["mode"] in ("text", "feed"):
        it.append(("direction", ("rtl", "ltr", "static")))
    if "effect" in slot:
        it.append(("effect", EFFECTS))
        it.append(("effect_speed", FX_SPEEDS))
        if len(slot["colors"]) > 1:
            it.append(("moving_gradient", (False, True)))
    it.append(("shape", ("round", "square")))
    it.append(("pitch", PITCHES))
    it.append(("rear", REAR))
    it.append(("language", tuple(c for c, _ in L.disponibili())))
    if wifi:
        it.append(("wifi", None))  # stato della rete; A/C riprova e riscarica
    it.append(("reset", None))
    return it


def label_value(key, v):
    if key == "effect_speed":
        return "x" + ("%g" % v)
    if key == "pitch":
        return L.t("v_pitch", v)
    if key == "language":
        for c, nome in L.disponibili():
            if c == v:
                return nome
        return v
    if v is True or v is False:
        return L.t("v_on" if v else "v_off")
    return L.t("v_" + v)


class Menu:
    def __init__(self):
        self.open = False
        self.sel = 0
        self.items = []
        self.wifi = False

    def show(self, slot, wifi=False):
        self.wifi = wifi
        self.items = items_for(slot, wifi)
        self.sel = min(self.sel, len(self.items) - 1)
        self.open = True

    def refresh(self, slot):
        self.items = items_for(slot, self.wifi)
        self.sel = min(self.sel, len(self.items) - 1)

    def move(self, d):
        self.sel = (self.sel + d) % len(self.items)

    def step(self, current, d):
        # -> (chiave, nuovo valore) oppure ("reset", None)
        key, choices = self.items[self.sel]
        if choices is None:
            return key, None
        try:
            i = choices.index(current)
        except ValueError:
            i = 0
        return key, choices[(i + d) % len(choices)]

    def draw(self, values, title):
        # values: chiave -> valore attuale
        n = len(self.items)
        ph = 28 + n * ROW_H + 22
        x0, y0 = (W - PANEL_W) // 2, (H - ph) // 2
        screen.font = font.sins
        screen.pen = color.rgb(0, 0, 0, 215)
        screen.rectangle(x0, y0, PANEL_W, ph)
        screen.pen = color.rgb(255, 210, 0)
        screen.text(title, x0 + 10, y0 + 6)
        y = y0 + 26
        for i, (key, choices) in enumerate(self.items):
            if i == self.sel:
                screen.pen = color.rgb(255, 255, 255, 50)
                screen.rectangle(x0 + 4, y - 1, PANEL_W - 8, ROW_H)
            screen.pen = color.rgb(255, 255, 255) if i == self.sel else color.rgb(170, 170, 170)
            screen.text(L.t("m_" + key), x0 + 10, y + 1)
            if key == "wifi":
                v = values.get("wifi", "")
                tw = screen.measure_text(v)[0]
                screen.text(v, x0 + PANEL_W - 10 - tw, y + 1)
            elif choices is not None:
                v = label_value(key, values.get(key))
                if i == self.sel:
                    v = "< " + v + " >"
                tw = screen.measure_text(v)[0]
                screen.text(v, x0 + PANEL_W - 10 - tw, y + 1)
            y += ROW_H
        screen.pen = color.rgb(130, 130, 130)
        screen.text(L.t("m_hint"), x0 + 10, y + 4)

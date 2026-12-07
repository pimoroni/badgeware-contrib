# Scrolled - insegna a LED per il Tufty 2350.
#
# Trasforma lo schermo in un pannello a LED: testo che scorre con colori,
# gradienti ed effetti, orologio, countdown, contatore e pixel art. Ispirata
# alle app di insegne LED per smartphone.
#
# File dell'app:
#   scrolled.json          le tue insegne (modificabile in Disk Mode o con
#                          l'editor web); se manca si usa scrolled.example.json
#   config.py              lettura e controllo del file (errori con la riga)
#   matrix.py              matrice LED: immagine piccola ingrandita + maschera
#   ledtext.py             testo sulla matrice (dimensione automatica, gradienti)
#   effects.py             effetti delle lettere (onda, salto, tremolio...)
#   menu.py                menu impostazioni sul badge
#   timefmt.py             testi di orologio, countdown e contatore; fuso orario
#   net.py                 WiFi (reti di wifi_config), ora da internet, scaricamenti
#   feeds.py               testi dei feed (indirizzo web, meteo, cambio valute)
#   modes/                 le modalita' delle insegne (text, clock, countdown,
#                          count, pixelart; fixed.py = numeri fermi al centro)
#   lang/*.json            testi dell'interfaccia (lingua.py)
#
# Tasti:
#   A / C      insegna precedente / successiva
#   SU / GIU   piu' veloce / piu' lento (testo che scorre)
# Il WiFi si accende solo se serve: insegne "feed", "remote" nel file, oppure
# l'ora da impostare per orologio/countdown (vedi "network").
#   B          pausa / via (testo, countdown, contatore)
#   B tenuto   menu impostazioni (SU/GIU voce, A/C valore, B chiude)
#   HOME       esce (riavvia il badge, gestito dal firmware)
# Insegna corrente, velocita' e scelte del menu restano salvate (/state).

import gc
import math

import config as C
import feeds
import lingua as L
import timefmt as T
from config import SLOT_KEYS, with_overrides
from ledtext import font_name
from matrix import Matrix, W, H
from menu import Menu
from modes import make_mode
from net import Job, Net, known_networks

try:
    import devsnap  # solo per i test sul badge (dev_checks/badge_snap), non fa parte dell'app
except ImportError:
    devsnap = None

badge.mode(HIRES | VSYNC)
badge.default_clear = None  # la matrice copre tutto lo schermo a ogni fotogramma

LONG_PRESS_MS = 600
TOAST_MS = 1300
SPEED_STEP = 1.25
REAR_ON = 0.6
BEAT_MS = 1200  # respiro delle luci posteriori

# Sul badge si salvano solo le impostazioni di tutta l'app (luci posteriori, lingua),
# come nelle altre app. Velocita', effetto e LED cambiati dal menu valgono finche'
# l'app resta aperta: per renderli stabili si scrivono in scrolled.json con l'editor.
state = {"rear": "off", "lang": None}
if State.load("scrolled", state) and len(state) > 2:  # stato delle versioni precedenti
    state = {"rear": state["rear"], "lang": state["lang"]}
    State.save("scrolled", state)
session = {"speeds": {}, "over": {}}  # numero insegna -> regolazioni, solo in memoria

cfg, error, cfg_file = C.load()
if state["lang"]:
    L.carica(state["lang"])

# Copia delle ultime insegne scaricate: prima riga l'indirizzo, poi il file. Si usa
# all'avvio solo se l'indirizzo e' ancora quello di "remote" nel file.
REMOTE_CACHE = "/scrolled_remote.json"  # "/" e' l'unico volume scrivibile dall'app

current = {"i": 0, "slot": None, "matrix": None, "mode": None}
store = {}  # testi dei feed: feeds.key(slot) -> testo
net = Net()
remote = {"text": None}
toast = {"text": "", "until": 0}
b_down = {"at": None, "long": False}
menu = Menu()
rear = {"set": None}


def save():
    State.save("scrolled", state)


def show_toast(text):
    toast["text"] = text
    toast["until"] = badge.ticks + TOAST_MS


def build(i):
    current["i"] = i
    current["mode"] = current["matrix"] = None
    gc.collect()
    slot = with_overrides(cfg["slots"][i], session["over"].get(str(i), {}))
    current["slot"] = slot
    m = Matrix(slot["led"])
    current["matrix"] = m
    mode = make_mode(slot, m, store)
    saved = session["speeds"].get(str(i))
    if saved and getattr(mode, "speed", None) is not None:
        mode.set_speed(saved)
    current["mode"] = mode
    if "font" in slot and not font_name(slot["font"])[1]:
        show_toast(L.t("t_font_missing", slot["font"]))


def go(delta):
    n = len(cfg["slots"])
    build((current["i"] + delta) % n)
    show_toast("%d/%d" % (current["i"] + 1, n))


def change_speed(up):
    mode = current["mode"]
    v = getattr(mode, "speed", None)
    if v is None:
        return
    v = v * SPEED_STEP if up else v / SPEED_STEP
    v = max(1, min(200, round(v)))
    mode.set_speed(v)
    session["speeds"][str(current["i"])] = v
    show_toast(L.t("t_speed", v))


def toggle():
    paused = current["mode"].toggle()
    if paused is None:
        return
    show_toast(L.t("t_paused") if paused else L.t("t_play"))


# --- menu -------------------------------------------------------------------

def menu_values():
    s = current["slot"]
    v = {k: s[k] for k in SLOT_KEYS if k in s}
    v["shape"], v["pitch"] = s["led"]["shape"], s["led"]["pitch"]
    v["rear"] = state["rear"]
    v["language"] = L.attuale()
    v["wifi"] = net_label()
    return v


def net_label():
    st = net.status
    if st == "online":
        return net.ssid or ""
    if st == "connecting":
        return L.t("n_connecting")
    return L.t("n_" + st)


def open_menu():
    toast["until"] = 0
    menu.show(current["slot"], net.status != "off" or net_needed())


def menu_change(d):
    key, value = menu.step(menu_values().get(menu.items[menu.sel][0]), d)
    k = str(current["i"])
    if key == "wifi":
        net.retry(badge.ticks)
        show_toast(L.t("t_net_retry"))
        return
    if key == "reset":
        session["over"].pop(k, None)
        session["speeds"].pop(k, None)
    elif key == "rear":
        state["rear"] = value
        save()
    elif key == "language":
        state["lang"] = L.carica(value)
        save()
    else:
        session["over"].setdefault(k, {})[key] = value
    if key not in ("rear", "language"):
        build(current["i"])
    menu.refresh(current["slot"])


def close_menu():
    menu.open = False


# --- tasti ------------------------------------------------------------------

def press(name):
    # un tasto, dal badge o dai test (devsnap)
    if menu.open:
        if name == "up":
            menu.move(-1)
        elif name == "down":
            menu.move(1)
        elif name == "prev":
            menu_change(-1)
        elif name == "next":
            menu_change(1)
        elif name in ("b", "blong"):
            close_menu()
        return
    if name == "prev":
        go(-1)
    elif name == "next":
        go(1)
    elif name == "up":
        change_speed(True)
    elif name == "down":
        change_speed(False)
    elif name == "b":
        toggle()
    elif name == "blong":
        open_menu()


def read_buttons():
    for btn, name in ((BUTTON_A, "prev"), (BUTTON_C, "next"), (BUTTON_UP, "up"), (BUTTON_DOWN, "down")):
        if badge.pressed(btn):
            press(name)
    # B: breve = pausa/via (al rilascio), tenuto = menu; nel menu chiude subito
    now = badge.ticks
    if badge.pressed(BUTTON_B):
        if menu.open:
            press("b")
            b_down["at"] = None
            return
        b_down["at"], b_down["long"] = now, False
    if b_down["at"] is None:
        return
    if badge.held(BUTTON_B) and not b_down["long"] and now - b_down["at"] >= LONG_PRESS_MS:
        b_down["long"] = True
        press("blong")
    if badge.released(BUTTON_B):
        if not b_down["long"]:
            press("b")
        b_down["at"] = None


# --- disegno ----------------------------------------------------------------

def rear_lights(t):
    mode = state["rear"]
    if mode == "beat":
        badge.caselights(REAR_ON * (0.5 - 0.5 * math.cos(2 * math.pi * (t % BEAT_MS) / BEAT_MS)))
        rear["set"] = None
    elif rear["set"] != mode:
        badge.caselights(REAR_ON if mode == "on" else 0)
        rear["set"] = mode


def draw_toast():
    if badge.ticks > toast["until"]:
        return
    screen.font = font.sins
    tw, th = screen.measure_text(toast["text"])
    bw, bh = tw + 16, 18
    x, y = (W - bw) // 2, H - bh - 14
    screen.pen = color.rgb(0, 0, 0, 200)
    screen.rectangle(x, y, bw, bh)
    screen.pen = color.rgb(255, 255, 255)
    screen.text(toast["text"], x + 8, y + 2)


def draw_error():
    screen.pen = color.rgb(40, 0, 0)
    screen.clear()
    screen.font = font.sins
    screen.pen = color.rgb(255, 210, 0)
    screen.text(L.t("err_title", cfg_file), 10, 10)
    screen.pen = color.rgb(255, 255, 255)
    screen.text(error, rect(10, 34, W - 20, 130))
    screen.pen = color.rgb(180, 180, 180)
    screen.text(L.t("err_hint"), rect(10, 172, W - 20, 60))


# --- rete -------------------------------------------------------------------

def needs_time():
    nw = cfg["network"]
    if nw["ntp"] is not None:
        return nw["ntp"]
    uses = any(s["mode"] == "clock" or (s["mode"] == "countdown" and s.get("target")) for s in cfg["slots"])
    return uses and rtc.datetime()[0] < T.MIN_YEAR


def net_needed():
    return bool(cfg["remote"]) or needs_time() or any(s["mode"] == "feed" for s in cfg["slots"])


def feed_job(slot):
    k = feeds.key(slot)

    def on_text(text):
        v = feeds.render(slot, text, L.t)
        if v is None:
            return False
        store[k] = v
        return True
    return Job(feeds.request_url(slot), slot["every"] * 1000, on_text, k)


def use_remote(text, quiet=False):
    # -> True se il testo e' un file di insegne valido (e ora in uso)
    new, err = C.parse(text)
    if err:
        if not quiet:
            show_toast(L.t("t_remote_bad", err))
        return False
    remote["text"] = text
    cfg["slots"] = new["slots"]  # network e remote restano quelli del file sul badge
    session["over"].clear()  # insegne nuove: le regolazioni dal menu non valgono piu'
    session["speeds"].clear()
    return True


def on_remote(text):
    if text == remote["text"]:
        return True
    if not use_remote(text):
        return False
    try:
        with open(REMOTE_CACHE, "w") as f:
            f.write(cfg["remote"]["url"] + "\n" + text)
    except OSError:
        pass
    setup_jobs()
    build(min(current["i"], len(cfg["slots"]) - 1))
    show_toast(L.t("t_remote_ok", len(cfg["slots"])))
    return True


def setup_jobs():
    jobs, seen = [], set()
    if cfg["remote"]:
        # chiamata anche da on_remote: il job del file remoto resta lo stesso, con i suoi
        # tempi, altrimenti ripartirebbe da zero e il file si riscaricherebbe subito
        old = [j for j in net.jobs if j.name == "remote"]
        jobs.append(old[0] if old else Job(cfg["remote"]["url"], cfg["remote"]["every"] * 60000, on_remote, "remote"))
    for s in cfg["slots"]:
        if s["mode"] == "feed" and feeds.key(s) not in seen:
            seen.add(feeds.key(s))
            jobs.append(feed_job(s))
    net.jobs = jobs


def setup_net():
    if cfg["remote"]:
        try:
            with open(REMOTE_CACHE) as f:
                url, _, text = f.read().partition("\n")
            if url == cfg["remote"]["url"]:
                use_remote(text, quiet=True)  # ultime insegne scaricate, subito
        except OSError:
            pass
    if not net_needed():
        return
    if needs_time():
        net.want_time(cfg["network"]["utc_offset"], cfg["network"]["dst"])
    setup_jobs()
    net.start(badge.ticks)


net_log = []  # ultimi eventi di rete, per la diagnosi (devsnap "net")


def net_report():
    try:
        ws = net.wlan.status() if net.wlan else None
    except Exception as e:  # noqa: BLE001
        ws = repr(e)
    print("NET status=%s ssid=%s ntp=%s wlan=%s needed=%s nets=%d" % (
        net.status, net.ssid, net.ntp, ws, net_needed(), len(known_networks())))
    print("NET jobs", [(j.name, j.ok, j.next_at) for j in net.jobs], "now", badge.ticks)
    print("NET log", net_log)
    print("NET store", store, "rtc", rtc.datetime())


NET_TOASTS = {"online": "t_net_online", "failed": "t_net_failed", "nonets": "t_net_nonets",
              "time": "t_time_ok", "time_failed": "t_time_failed"}


def net_events():
    while net.events:
        kind, arg = net.events.pop(0)
        net_log.append((badge.ticks, kind, arg))
        del net_log[:-12]
        if kind in NET_TOASTS:
            show_toast(L.t(NET_TOASTS[kind], arg) if arg else L.t(NET_TOASTS[kind]))
        elif kind == "fetch_failed" and arg == "remote":
            show_toast(L.t("t_remote_failed"))


def update():
    if error:
        draw_error()
        return
    read_buttons()
    now = badge.ticks
    m, mode = current["matrix"], current["mode"]
    mode.update(badge.ticks_delta)
    m.begin()
    mode.draw(now)
    m.present()
    if menu.open:
        menu.draw(menu_values(), L.t("m_title", current["i"] + 1, len(cfg["slots"])))
    if net.status != "off":
        net.tick(now)
        net_events()
    draw_toast()
    rear_lights(now)
    if devsnap:
        devsnap.poll(DEV_ACTIONS)


def on_exit():
    badge.caselights(0)


DEV_ACTIONS = {}
for _n in ("prev", "next", "up", "down", "b", "blong"):
    DEV_ACTIONS[_n] = (lambda n=_n: press(n))
DEV_ACTIONS["net"] = net_report
for _i in range(12):  # "s1".."s12": vai direttamente all'insegna
    DEV_ACTIONS["s%d" % (_i + 1)] = (lambda i=_i: go(i - current["i"]))


if not error:
    setup_net()
    start = cfg["start"]
    build(start if 0 <= start < len(cfg["slots"]) else 0)

run(update)

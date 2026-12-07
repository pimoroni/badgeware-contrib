# Lettura e controllo di scrolled.json.
#
# Il file contiene una lista di "insegne" (slots). Ogni insegna ha una
# modalita' (text, clock, countdown, count, pixelart, feed) e puo' sovrascrivere le
# impostazioni comuni di "defaults" (led e stile del testo).
# Il controllo e' severo: una chiave sconosciuta o un valore fuori misura
# danno un errore con l'insegna e la chiave, cosi' un refuso non passa
# inosservato. I colori diventano tuple (r, g, b).
# Facoltative: "network" (ora da internet e fuso orario) e "remote" (insegne
# scaricate da un indirizzo web, vedi net.py).
# Nessuna dipendenza dalle API Badgeware (gira anche in CPython per i test).

import json

import feeds
import lingua as L
from jsoncheck import errore_json

FILE = "scrolled.json"
EXAMPLE = "scrolled.example.json"

MODES = ("text", "clock", "countdown", "count", "pixelart", "feed")
DIRECTIONS = ("rtl", "ltr", "static")
SHAPES = ("round", "square")
from effects import EFFECTS  # noqa: E402  (modulo puro)

END_MESSAGE = "ZERO!"

MAX_COLORS = 7  # con il gradiente in movimento servono 2n+1 stop su 16

DEFAULT_LED = {"shape": "round", "pitch": 5, "off_color": "#141414"}
DEFAULT_STYLE = {"font": "yesterday", "size": "auto", "fill": 0.8,
                 "colors": ["#ffd23f", "#ff5e7e", "#4dd6ff"], "moving_gradient": False,
                 "effect": "none", "effect_speed": 1.0}
DEFAULT_TEXT = {"text": "", "direction": "rtl", "speed": 25}

# chiavi ammesse per ogni modalita' (oltre a "mode", "led" e allo stile)
MODE_KEYS = {
    "text": ("text", "direction", "speed"),
    "clock": ("h24", "seconds"),
    "countdown": ("duration", "target", "end_message"),
    "count": ("start", "up"),
    "pixelart": ("rows", "palette"),
    "feed": ("source", "url", "field", "template", "every", "lat", "lon", "name", "from", "to",
             "text", "direction", "speed"),
}
STYLE_MODES = ("text", "clock", "countdown", "count", "feed")
SOURCES = ("url", "weather", "exchange")
DST_RULES = ("none", "eu")
DEFAULT_NETWORK = {"ntp": None, "utc_offset": 0, "dst": "none"}  # ntp None = solo se l'ora non e' impostata


class ConfigError(Exception):
    pass


def _err(chiave, *args):
    return ConfigError(L.t(chiave, *args))


# --- valori singoli ---------------------------------------------------------

def parse_color(v, where, key):
    if isinstance(v, str) and v.startswith("#"):
        h = v[1:]
        if len(h) == 3:
            h = h[0] * 2 + h[1] * 2 + h[2] * 2
        if len(h) == 6:
            try:
                return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
            except ValueError:
                pass
    raise _err("cf_color", where, key)


def _colors(v, where, key, maxn=16):
    if not isinstance(v, list) or not 1 <= len(v) <= maxn:
        raise _err("cf_colors", where, key, maxn)
    return [parse_color(c, where, key) for c in v]


def _number(v, where, key, lo, hi, integer=False):
    ok = isinstance(v, (int, float)) and not isinstance(v, bool)
    if ok and integer and (v - v != 0 or v != int(v)):  # v - v: niente int() di inf o nan
        ok = False
    if not ok or not lo <= v <= hi:
        raise _err("cf_range", where, key, lo, hi)
    return int(v) if integer else float(v)


def _bool(v, where, key):
    if not isinstance(v, bool):
        raise _err("cf_bool", where, key)
    return v


def _choice(v, where, key, choices):
    if v not in choices:
        raise _err("cf_choice", where, key, ", ".join(choices))
    return v


def _text(v, where, key, allow_empty=False):
    if not isinstance(v, str) or (not allow_empty and not v.strip()):
        raise _err("cf_text", where, key)
    return v


def _obj(v, where, key):
    if not isinstance(v, dict):
        raise _err("cf_obj", where, key)
    return v


def _check_keys(d, allowed, where):
    for k in d:
        if k not in allowed:
            raise _err("cf_unknown", where, k)


# --- gruppi -----------------------------------------------------------------

def _led(d, base, where):
    d = _obj(d, where, "led")
    _check_keys(d, DEFAULT_LED, where + " > led")
    out = dict(base)
    w = where + " > led"
    if "shape" in d:
        out["shape"] = _choice(d["shape"], w, "shape", SHAPES)
    if "pitch" in d:
        out["pitch"] = _number(d["pitch"], w, "pitch", 3, 12, True)
    if "off_color" in d:
        out["off_color"] = parse_color(d["off_color"], w, "off_color")
    return out


def _style(d, base, where):
    out = dict(base)
    if "font" in d:
        out["font"] = _text(d["font"], where, "font")
    if "size" in d:
        out["size"] = d["size"] if d["size"] == "auto" else _number(d["size"], where, "size", 1, 20, True)
    if "fill" in d:
        out["fill"] = _number(d["fill"], where, "fill", 0.2, 1.0)
    if "colors" in d:
        out["colors"] = _colors(d["colors"], where, "colors", MAX_COLORS)
    if "moving_gradient" in d:
        out["moving_gradient"] = _bool(d["moving_gradient"], where, "moving_gradient")
    if "effect" in d:
        out["effect"] = _choice(d["effect"], where, "effect", EFFECTS)
    if "effect_speed" in d:
        out["effect_speed"] = _number(d["effect_speed"], where, "effect_speed", 0.25, 4)
    return out


def _duration(v, where):
    # "MM:SS" oppure "HH:MM:SS" -> secondi
    parts = v.split(":") if isinstance(v, str) else []
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        nums = []
    if len(nums) not in (2, 3) or any(n < 0 for n in nums) or any(n > 59 for n in nums[1:]):
        raise _err("cf_duration", where)
    sec = 0
    for n in nums:
        sec = sec * 60 + n
    if sec <= 0:
        raise _err("cf_duration", where)
    return sec


def _target(v, where):
    # "YYYY-MM-DD HH:MM" o "YYYY-MM-DD HH:MM:SS" -> tupla (anno, mese, giorno, ore, min, sec)
    try:
        data, ora = v.split(" ")
        y, mo, d = [int(x) for x in data.split("-")]
        hms = [int(x) for x in ora.split(":")]
        if len(hms) == 2:
            hms.append(0)
        h, mi, s = hms
        if not (2000 <= y <= 2099 and 1 <= mo <= 12 and 1 <= d <= 31 and 0 <= h <= 23 and 0 <= mi <= 59 and 0 <= s <= 59):
            raise ValueError
        return (y, mo, d, h, mi, s)
    except (ValueError, AttributeError):
        raise _err("cf_target", where)  # noqa: B904


def _pixelart(d, out, where):
    rows = d.get("rows")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, str) for r in rows):
        raise _err("cf_rows", where)
    width = max(len(r) for r in rows)
    if width > 64 or len(rows) > 48:
        raise _err("cf_rows", where)
    pal = _obj(d.get("palette", {}), where, "palette")
    palette = {}
    for ch, col in pal.items():
        if len(ch) != 1 or ch == ".":
            raise _err("cf_palette_key", where, ch)
        palette[ch] = parse_color(col, where, "palette > " + ch)
    for r in rows:
        for ch in r:
            if ch not in ". " and ch not in palette:
                raise _err("cf_palette_missing", where, ch)
    out["rows"] = [r + "." * (width - len(r)) for r in rows]  # niente str.ljust in MicroPython
    out["palette"] = palette


def _slot(d, n, defaults):
    where = L.t("where_slot", n)
    d = _obj(d, L.t("where_file"), where)
    if "mode" not in d:
        raise _err("cf_required", where, "mode")
    mode = _choice(d["mode"], where, "mode", MODES)
    allowed = ("mode", "led") + MODE_KEYS[mode]
    if mode in STYLE_MODES:
        allowed += tuple(DEFAULT_STYLE)
    _check_keys(d, allowed, where)

    out = {"mode": mode,
           "led": _led(d["led"], defaults["led"], where) if "led" in d else dict(defaults["led"])}
    if mode in STYLE_MODES:
        out.update(_style(d, defaults["style"], where))

    if mode == "text":
        if "text" not in d:
            raise _err("cf_required", where, "text")
        out["text"] = _text(d["text"], where, "text")
        out["direction"] = _choice(d.get("direction", "rtl"), where, "direction", DIRECTIONS)
        out["speed"] = _number(d.get("speed", DEFAULT_TEXT["speed"]), where, "speed", 1, 200)
    elif mode == "clock":
        out["h24"] = _bool(d.get("h24", True), where, "h24")
        out["seconds"] = _bool(d.get("seconds", True), where, "seconds")
    elif mode == "countdown":
        if ("duration" in d) == ("target" in d):
            raise _err("cf_countdown", where)
        if "duration" in d:
            out["duration"] = _duration(d["duration"], where)
        else:
            out["target"] = _target(d["target"], where)
        out["end_message"] = _text(d.get("end_message", END_MESSAGE), where, "end_message", True)
    elif mode == "count":
        out["start"] = _number(d.get("start", 0), where, "start", 0, 359999, True)
        out["up"] = _bool(d.get("up", True), where, "up")
    elif mode == "pixelart":
        _pixelart(d, out, where)
    elif mode == "feed":
        _feed(d, out, where)
    return out


def _url(v, where, key):
    if not isinstance(v, str) or not (v.startswith("http://") or v.startswith("https://")) or " " in v:  # noqa: PIE810 - startswith di MicroPython non accetta tuple
        raise _err("cf_url", where, key)
    return v


def _currency(v, where, key):
    if not isinstance(v, str) or len(v) != 3 or not v.isalpha():
        raise _err("cf_currency", where, key)
    return v.upper()


def _feed(d, out, where):
    if "source" not in d:
        raise _err("cf_required", where, "source")
    src = out["source"] = _choice(d["source"], where, "source", SOURCES)
    own = {"url": ("url", "field"), "weather": ("lat", "lon", "name"), "exchange": ("from", "to")}
    need = {"url": ("url",), "weather": ("lat", "lon"), "exchange": ("from", "to")}[src]
    for s, keys in own.items():
        for k in keys:
            if s != src and k in d:
                raise _err("cf_feed_key", where, k, src)
    for k in need:
        if k not in d:
            raise _err("cf_required", where, k)
    if src == "url":
        out["url"] = _url(d["url"], where, "url")
        if "field" in d:
            out["field"] = _text(d["field"], where, "field")
    elif src == "weather":
        out["lat"] = _number(d["lat"], where, "lat", -90, 90)
        out["lon"] = _number(d["lon"], where, "lon", -180, 180)
        out["name"] = _text(d.get("name", ""), where, "name", True)
    else:
        out["from"] = _currency(d["from"], where, "from")
        out["to"] = _currency(d["to"], where, "to")
    out["template"] = _text(d.get("template", feeds.TEMPLATES[src]), where, "template")
    out["every"] = _number(d.get("every", feeds.EVERY[src]), where, "every", 30, 86400, True)
    out["text"] = _text(d.get("text", "..."), where, "text", True)
    out["direction"] = _choice(d.get("direction", "rtl"), where, "direction", DIRECTIONS)
    out["speed"] = _number(d.get("speed", DEFAULT_TEXT["speed"]), where, "speed", 1, 200)


def _network(d):
    where = L.t("where_network")
    d = _obj(d, L.t("where_file"), "network")
    _check_keys(d, DEFAULT_NETWORK, where)
    out = dict(DEFAULT_NETWORK)
    if "ntp" in d:
        out["ntp"] = _bool(d["ntp"], where, "ntp")
    if "utc_offset" in d:
        out["utc_offset"] = _number(d["utc_offset"], where, "utc_offset", -12, 14)
    if "dst" in d:
        out["dst"] = _choice(d["dst"], where, "dst", DST_RULES)
    return out


def _remote(d):
    where = L.t("where_remote")
    d = _obj(d, L.t("where_file"), "remote")
    _check_keys(d, ("url", "every"), where)
    if "url" not in d:
        raise _err("cf_required", where, "url")
    return {"url": _url(d["url"], where, "url"),
            "every": _number(d.get("every", 60), where, "every", 5, 1440, True)}


def _defaults(d):
    where = L.t("where_defaults")
    d = _obj(d, L.t("where_file"), "defaults")
    _check_keys(d, ("led",) + tuple(DEFAULT_STYLE), where)
    return {
        "led": _led(d["led"], _base_led(), where) if "led" in d else _base_led(),
        "style": _style(d, _base_style(), where),
    }


def _base_led():
    out = dict(DEFAULT_LED)
    out["off_color"] = parse_color(out["off_color"], "", "")
    return out


def _base_style():
    out = dict(DEFAULT_STYLE)
    out["colors"] = [parse_color(c, "", "") for c in out["colors"]]
    return out


# --- scelte fatte nel menu del badge -----------------------------------------

SLOT_KEYS = ("direction", "effect", "effect_speed", "moving_gradient", "shape", "pitch")


def with_overrides(slot, ov):
    # insegna del file + scelte del menu (salvate in /state). Valori non piu'
    # validi (es. un effetto tolto in una versione successiva) si ignorano.
    s = dict(slot)
    s["led"] = dict(slot["led"])
    ok = {"direction": DIRECTIONS, "effect": EFFECTS, "shape": SHAPES}
    for k, v in ov.items():
        if k not in SLOT_KEYS or (k in ok and v not in ok[k]):
            continue
        if k in ("shape", "pitch"):
            s["led"][k] = v
        elif k in s:
            s[k] = v
    return s


# --- caricamento ------------------------------------------------------------

def guess_language(testo):
    # La lingua serve gia' per i messaggi di errore, anche se il JSON e' rotto.
    i = testo.find('"language"')
    if i < 0:
        return None
    a = testo.find('"', testo.find(":", i) + 1)
    b = testo.find('"', a + 1)
    if a < 0 or b < 0 or b - a > 12:
        return None
    return testo[a + 1:b]


def parse(testo):
    # -> (config, errore). config = {"language", "start", "slots": [...], "network", "remote"}
    err = errore_json(testo)
    if err:
        return None, err
    try:
        dati = json.loads(testo)
    except ValueError:
        return None, L.t("cj_invalid")
    try:
        if not isinstance(dati, dict):
            raise _err("cf_root")
        _check_keys(dati, ("language", "start", "defaults", "slots", "network", "remote"), L.t("where_file"))
        defaults = _defaults(dati["defaults"]) if "defaults" in dati else \
            {"led": _base_led(), "style": _base_style()}
        slots = dati.get("slots")
        if not isinstance(slots, list) or not slots:
            raise _err("cf_no_slots")
        out = [_slot(s, n, defaults) for n, s in enumerate(slots, 1)]
        start = _number(dati.get("start", 1), L.t("where_file"), "start", 1, len(out), True)
        lang = dati.get("language", L.PREDEFINITA)
        return {"language": lang if isinstance(lang, str) else L.PREDEFINITA,
                "start": start - 1, "slots": out,
                "network": _network(dati["network"]) if "network" in dati else dict(DEFAULT_NETWORK),
                "remote": _remote(dati["remote"]) if "remote" in dati else None}, None
    except ConfigError as e:
        return None, str(e)


def read_file():
    # -> (testo, nome_file) dal file personale o, se manca, dall'esempio
    for nome in (FILE, EXAMPLE):
        try:
            with open(nome) as f:
                return f.read(), nome
        except OSError:
            pass
    return None, FILE


def load():
    # -> (config, errore, nome_file). Carica anche la lingua dell'interfaccia.
    testo, nome = read_file()
    if testo is None:
        L.carica(L.PREDEFINITA)
        return None, L.t("cf_missing", FILE), nome
    L.carica(guess_language(testo) or L.PREDEFINITA)
    cfg, err = parse(testo)
    if cfg and cfg["language"] != L.attuale():
        L.carica(cfg["language"])
    return cfg, err, nome

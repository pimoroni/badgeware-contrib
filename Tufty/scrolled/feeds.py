# Insegne "feed": testo che arriva da internet. Funzioni pure (niente API
# Badgeware, niente rete): si provano sul PC. La rete e' in net.py.
#
# Sorgenti:
#   url       un indirizzo qualsiasi: testo semplice, oppure JSON con "field"
#             (percorso a punti, es. "data.items.0.title")
#   weather   meteo attuale da Open-Meteo (gratuito, senza chiave)
#   exchange  cambio tra due valute da Frankfurter (gratuito, senza chiave)
# "template" compone il testo: {} per url, {name} {temp} {sky} per weather,
# {from} {to} {rate} per exchange. {icon} (meteo) diventa un'icona "[nome]".

import json

import icons

WEATHER_URL = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
               "&current=temperature_2m,weather_code,is_day")
EXCHANGE_URL = "https://api.frankfurter.dev/v2/rates?base=%s&quotes=%s"

TEMPLATES = {"url": "{}", "weather": "{name} {icon} {temp}C {sky}", "exchange": "{from}/{to} {rate}"}
EVERY = {"url": 300, "weather": 900, "exchange": 3600}  # secondi tra due letture
MAX_LEN = 300

# lettere accentate -> lettera semplice (i font del badge sono solo ASCII)
_FOLD = {}
for _base, _acc in (("a", "àáâãäå"), ("e", "èéêë"), ("i", "ìíîï"), ("o", "òóôõö"),
                    ("u", "ùúûü"), ("c", "ç"), ("n", "ñ"), ("y", "ýÿ"),
                    ("A", "ÀÁÂÃÄÅ"), ("E", "ÈÉÊË"), ("I", "ÌÍÎÏ"), ("O", "ÒÓÔÕÖ"),
                    ("U", "ÙÚÛÜ"), ("C", "Ç"), ("N", "Ñ"), ("ss", "ß"),
                    ("'", "‘’"), ('"', "“”"), ("-", "–—"), ("...", "…")):
    for _c in _acc:
        _FOLD[_c] = _base


def fold(s):
    out = []
    space = False
    for c in s:
        if c in _FOLD:
            c = _FOLD[c]
        elif c in "\t\r\n":
            c = " "
        elif not " " <= c <= "~":
            continue
        if c == " ":
            if space:
                continue
            space = True
        else:
            space = False
        out.append(c)
    return "".join(out).strip()[:MAX_LEN]


def request_url(slot):
    src = slot["source"]
    if src == "weather":
        return WEATHER_URL % (slot["lat"], slot["lon"])
    if src == "exchange":
        return EXCHANGE_URL % (slot["from"], slot["to"])
    return slot["url"]


def key(slot):
    # identifica il dato da scaricare (due insegne uguali lo condividono)
    return request_url(slot) + "|" + slot.get("field", "") + "|" + slot["template"]


def extract(obj, path):
    for part in path.split("."):
        if isinstance(obj, list):
            try:
                obj = obj[int(part)]
            except (ValueError, IndexError):
                return None
        elif isinstance(obj, dict) and part in obj:
            obj = obj[part]
        else:
            return None
    return obj


def sky(code):
    # codice meteo WMO -> chiave dei testi (lang/*.json, "w_...")
    if code == 0:
        return "w_clear"
    if code in (1, 2):
        return "w_partly"
    if code == 3:
        return "w_cloudy"
    if code in (45, 48):
        return "w_fog"
    if 51 <= code <= 57:
        return "w_drizzle"
    if 61 <= code <= 67 or 80 <= code <= 82:
        return "w_rain"
    if 71 <= code <= 77 or code in (85, 86):
        return "w_snow"
    if code >= 95:
        return "w_storm"
    return "w_cloudy"


def _num(v):
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e9:
            return str(int(v))
        return ("%.4f" % v).rstrip("0").rstrip(".") if abs(v) < 10 else "%.2f" % v
    return str(v)


def render(slot, body, t):
    # body = testo della risposta; t = funzione dei testi tradotti (L.t).
    # -> testo dell'insegna, None se la risposta non va bene
    src, tpl = slot["source"], slot["template"]
    try:
        if src == "url":
            if slot.get("field"):
                v = extract(json.loads(body), slot["field"])
                if v is None or isinstance(v, (dict, list)):
                    return None
                v = _num(v)
            else:
                v = body
            return fold(tpl.replace("{}", v)) or None
        obj = json.loads(body)
        if src == "weather":
            cur = obj["current"]
            temp = int(round(cur["temperature_2m"]))
            sk = sky(int(cur["weather_code"]))
            s = tpl.replace("{name}", slot.get("name", "")).replace("{temp}", str(temp))
            s = s.replace("{icon}", "[%s]" % icons.sky_icon(sk, cur.get("is_day", 1) != 0))
            return fold(s.replace("{sky}", t(sk)))
        if src == "exchange":
            rate = obj[0]["rate"] if isinstance(obj, list) else obj["rates"][slot["to"]]
            s = tpl.replace("{from}", slot["from"]).replace("{to}", slot["to"])
            return fold(s.replace("{rate}", _num(float(rate))))
    except (ValueError, KeyError, IndexError, TypeError):
        return None
    return None

# Testi di orologio, countdown e contatore. Funzioni pure, senza API
# Badgeware: si provano sul PC (dev_checks/check_scrolled_config.py).

MIN_YEAR = 2025  # prima di quest'anno l'orologio del badge non e' stato impostato


def clock(dt, h24, seconds):
    # dt = rtc.datetime() -> (testo, due punti accesi)
    # Senza secondi i due punti lampeggiano: accesi nei secondi pari.
    if dt[0] < MIN_YEAR:
        return ("--:--:--" if seconds else "--:--"), True
    h, m, s = dt[3], dt[4], dt[5]
    if h24:
        hh = "%02d" % h
    else:
        hh = "%d" % (h % 12 or 12)
    if seconds:
        return "%s:%02d:%02d" % (hh, m, s), True
    return "%s:%02d" % (hh, m), s % 2 == 0


def span(sec):
    # durata in secondi -> "MM:SS", "H:MM:SS" oppure "Nd HH:MM"
    sec = max(0, int(sec))
    d, r = divmod(sec, 86400)
    h, r = divmod(r, 3600)
    m, s = divmod(r, 60)
    if d:
        return "%dd %02d:%02d" % (d, h, m)
    if h:
        return "%d:%02d:%02d" % (h, m, s)
    return "%02d:%02d" % (m, s)


def epoch(y, mo, d, h=0, mi=0, s=0):
    # secondi dal 1970-01-01 (calendario gregoriano, senza fuso orario):
    # serve solo la differenza tra due date, quindi niente time.mktime,
    # che ha firme diverse in MicroPython e in CPython
    y -= mo <= 2
    era = y // 400
    yoe = y - era * 400
    doy = (153 * (mo + (-3 if mo > 2 else 9)) + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    days = era * 146097 + doe - 719468
    return ((days * 24 + h) * 60 + mi) * 60 + s


def seconds_until(now, target):
    # now = rtc.datetime(), target = (anno, mese, giorno, ore, min, sec)
    return epoch(*target) - epoch(*now[:6])


def from_epoch(e):
    # secondi dal 1970 -> (anno, mese, giorno, ore, min, sec, giorno della
    # settimana 0 = lunedi'), il formato di rtc.datetime()
    days, r = divmod(int(e), 86400)
    h, r = divmod(r, 3600)
    mi, s = divmod(r, 60)
    dow = (days + 3) % 7  # 1970-01-01 era un giovedi'
    z = days + 719468
    era = z // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    mo = mp + 3 if mp < 10 else mp - 9
    return (y + (mo <= 2), mo, d, h, mi, s, dow)


def last_sunday(y, mo):
    nxt = epoch(y + (mo == 12), mo % 12 + 1, 1)
    last = from_epoch(nxt - 86400)
    return last[2] - (last[6] - 6) % 7


def utc_to_local(dt, offset_h, dst):
    # ora UTC (dall'NTP) -> ora locale. dst "eu": ora legale dall'ultima
    # domenica di marzo all'ultima di ottobre, alle 01:00 UTC (regola UE)
    u = epoch(*dt[:6])
    e = u + int(offset_h * 3600)
    if dst == "eu":
        y = dt[0]
        start = epoch(y, 3, last_sunday(y, 3), 1)
        end = epoch(y, 10, last_sunday(y, 10), 1)
        if start <= u < end:
            e += 3600
    return from_epoch(e)

# Rete: WiFi, ora da internet (NTP) e scaricamenti, senza mai fermare l'insegna.
#
# Reti WiFi: le stesse dell'app wifi_config, in sola lettura:
#   /secrets.py (rete attuale), poi /multi_secrets.py (l'elenco completo);
#   se in "/" non c'e' ancora nulla, le copie in /system (Disk Mode).
# I file si leggono con exec(), come fa wifi_config.
#
# Collegamento con network.WLAN diretto, come apps/wifi_config/rete.py: il
# wifi.connect() del firmware, richiamato mentre fallisce, arriva a
# fatal_error() e riavvia il badge. Qui una sola wlan.connect() per rete,
# poi solo lettura dello stato con un timeout nostro; si provano le reti in
# ordine e, se nessuna va, si riprova dopo RETRY_MS.
#
# Scaricamenti con fetch.AsyncFetch del firmware (non bloccante: un pezzo per
# fotogramma), uno alla volta. Ogni "job" ha un indirizzo, un intervallo e una
# funzione che riceve il testo della risposta.
# Ogni errore qui dentro viene catturato: un'eccezione che risale fino a run()
# riavvierebbe il badge.

import gc

CONNECT_MS = 15000
GRACE_MS = 2000  # subito dopo connect() lo stato puo' essere ancora l'errore del tentativo prima
REJOIN_MS = 3000  # "non trovata" o "errore" entro il timeout: si richiama connect() con questa pausa
RETRY_MS = 5 * 60 * 1000
ERROR_RETRY_MS = 60 * 1000  # dopo uno scaricamento fallito
FETCH_TIMEOUT_S = 15
WRONG_PASSWORD = -3
_RETRY = (-2, -1)  # rete non trovata, errore: possono essere passeggeri (radio appena accesa)


def _vars(path):
    try:
        with open(path) as f:
            src = f.read()
    except OSError:
        return None
    ns = {}
    try:
        exec(src, ns)
    except Exception:  # noqa: BLE001 - un file rotto vale come assente
        return None
    return ns


def _exists(path):
    try:
        open(path).close()
        return True
    except OSError:
        return False


def known_networks():
    # -> [(ssid, password)] senza doppioni, nell'ordine in cui provarli
    out = []

    def add(ssid, pw):
        if isinstance(ssid, str) and ssid and all(s != ssid for s, _ in out):
            out.append((ssid, str(pw or "")))

    for path in ("/secrets.py", "/system/secrets.py"):
        d = _vars(path)
        if d:
            add(d.get("WIFI_SSID"), d.get("WIFI_PASSWORD"))
    multi = "/multi_secrets.py" if _exists("/multi_secrets.py") else "/system/multi_secrets.py"
    d = _vars(multi) or {}
    nets = d.get("NETWORKS")
    if isinstance(nets, list):
        for n in nets:
            if isinstance(n, dict):
                add(n.get("ssid"), n.get("password"))
    return out


def _split_url(url):
    tls = url.startswith("https://")
    rest = url[8:] if tls else url[7:]
    host_port, _, path = rest.partition("/")
    host, _, port = host_port.partition(":")
    return tls, host, int(port) if port else (443 if tls else 80), "/" + path


class Job:
    def __init__(self, url, every_ms, on_text, name=""):
        self.url = url
        self.every = every_ms
        self.on_text = on_text
        self.name = name
        self.next_at = 0
        self.ok = None  # None mai provato, True/False ultimo esito


class Net:
    def __init__(self):
        self.status = "off"  # off, connecting, online, failed, nonets
        self.ssid = None
        self.events = []     # ("online", ssid) ("failed", None) ("time", None) ...
        self.jobs = []
        self.ntp = None      # None niente, "todo", "done", "failed"
        self.tz = (0, "none")
        self.wlan = None
        self._queue = []
        self._deadline = 0
        self._retry_at = 0
        self._started = 0
        self._rejoin_at = 0
        self._pw = ""
        self._active = None  # (job, AsyncFetch)

    # --- comandi ------------------------------------------------------------

    def start(self, now):
        if self.status in ("connecting", "online"):
            return
        nets = known_networks()
        if not nets:
            self.status = "nonets"
            self.events.append(("nonets", None))
            return
        try:
            import network
            if self.wlan is None:
                self.wlan = network.WLAN(network.STA_IF)
            self.wlan.active(True)
        except Exception:  # noqa: BLE001
            self._failed(now)
            return
        self._queue = list(nets)
        self._next(now)

    def want_time(self, offset_h, dst):
        self.tz = (offset_h, dst)
        if self.ntp != "done":
            self.ntp = "todo"

    def refresh_all(self):
        for j in self.jobs:
            j.next_at = 0

    def retry(self, now):
        if self.status in ("failed", "nonets", "off"):
            self.status = "off"
            self.start(now)
        self.refresh_all()
        if self.ntp == "failed":
            self.ntp = "todo"

    # --- stato --------------------------------------------------------------

    def _next(self, now):
        if not self._queue:
            self._failed(now)
            return
        ssid, pw = self._queue.pop(0)
        self.ssid = ssid
        self.status = "connecting"
        self.events.append(("try", ssid))
        self._deadline = now + CONNECT_MS
        self._started = now
        self._rejoin_at = now + GRACE_MS
        self._pw = pw
        if not self._join():
            self._deadline = now  # prossima rete al giro dopo

    def _join(self):
        try:
            self.wlan.disconnect()
            if self._pw:
                self.wlan.connect(self.ssid, self._pw)
            else:
                self.wlan.connect(self.ssid)
            return True
        except Exception:  # noqa: BLE001
            return False

    def _failed(self, now):
        self.status = "failed"
        self.ssid = None
        self._retry_at = now + RETRY_MS
        self.events.append(("failed", None))
        try:
            self.wlan.disconnect()
        except Exception:  # noqa: BLE001
            pass

    def tick(self, now):
        try:
            self._tick(now)
        except Exception as e:  # noqa: BLE001 - mai fino a run()
            self.events.append(("error", str(e)))
            self._drop_fetch()

    def _tick(self, now):
        st = self.status
        if st == "connecting":
            if self.wlan.isconnected():
                self.status = "online"
                self.events.append(("online", self.ssid))
            else:
                ws = self.wlan.status()
                late = now > self._started + GRACE_MS
                if now > self._deadline or (ws == WRONG_PASSWORD and late):
                    self.events.append(("give_up", (self.ssid, ws, now > self._deadline)))
                    try:
                        self.wlan.disconnect()
                    except Exception:  # noqa: BLE001
                        pass
                    self._next(now)
                elif ws in _RETRY and now > self._rejoin_at:
                    # una sola risposta "non trovata" non basta: a volte arriva subito dopo
                    # l'accensione della radio con la rete presente. Si riprova fino al timeout.
                    self.events.append(("rejoin", (self.ssid, ws)))
                    self._rejoin_at = now + REJOIN_MS
                    self._join()
        elif st == "online":
            if not self.wlan.isconnected():
                self._drop_fetch()
                self.status = "off"
                self.start(now)
            elif self.ntp == "todo":
                self._sync_time()
            else:
                self._jobs(now)
        elif st == "failed" and now > self._retry_at:
            self.status = "off"
            self.start(now)

    def _sync_time(self):
        # bloccante, ma breve (un pacchetto UDP): una volta per avvio
        import timefmt as T
        try:
            rtc.time_from_ntp()
            local = T.utc_to_local(rtc.datetime(), self.tz[0], self.tz[1])
            rtc.datetime(local)
            self.ntp = "done"
            self.events.append(("time", None))
        except Exception:  # noqa: BLE001
            self.ntp = "failed"
            self.events.append(("time_failed", None))

    # --- scaricamenti -------------------------------------------------------

    def _drop_fetch(self):
        if self._active:
            try:
                self._active[1].reset()
            except Exception:  # noqa: BLE001
                pass
            self._active = None
            gc.collect()

    def _jobs(self, now):
        if self._active is None:
            for j in self.jobs:
                if now >= j.next_at:
                    self._begin(j)
                    break
            return
        job, f = self._active
        try:
            st = f.update()
        except Exception:  # noqa: BLE001 - rete, DNS, TLS, risposta non 200
            st = 3
        if st == 2:  # DONE
            try:
                text = bytes(f.body).decode("utf-8")
            except Exception:  # noqa: BLE001
                text = None
            self._finish(job, now, text)
        elif st == 3 or (st == 0 and not f._fetch):  # noqa: SLF001 - AsyncFetch non dice se e' fermo  # ERROR, o fermo senza esito
            self._finish(job, now, None)

    def _begin(self, job):
        from fetch import AsyncFetch
        tls, host, port, path = _split_url(job.url)
        f = AsyncFetch(host, port, use_tls=tls, timeout=FETCH_TIMEOUT_S)
        f.on_error(lambda _f: True)  # niente eccezione per le risposte non 200
        f.fetch(path, interval=0)
        self._active = (job, f)

    def _finish(self, job, now, text):
        self._drop_fetch()
        ok = False
        if text is not None:
            try:
                ok = job.on_text(text) is not False
            except Exception:  # noqa: BLE001
                ok = False
        job.ok = ok
        job.next_at = now + (job.every if ok else min(job.every, ERROR_RETRY_MS))
        if not ok:
            self.events.append(("fetch_failed", job.name))

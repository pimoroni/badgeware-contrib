# Controllo severo di un file JSON con il numero di riga dell'errore.
#
# Il json di MicroPython e' tollerante (accetta per esempio virgole mancanti)
# e non dice dove sta l'errore: questo piccolo parser controlla il testo e
# indica la riga. Stesso parser di apps/presentator/comandi.py, copiato qui
# perche' ogni app deve funzionare da sola.
# Nessuna dipendenza dalle API Badgeware (gira anche in CPython per i test).

import lingua as L


class _Fine(Exception):
    def __init__(self, pos, chiave, *args):
        self.pos = pos
        self.msg = L.t(chiave, *args)


def errore_json(testo):
    # -> None se il JSON e' valido, altrimenti "JSON, riga N: motivo"
    p = _ParserJson(testo)
    try:
        p.valore()
        p.spazi()
        if p.i < len(testo):
            raise _Fine(p.i, "jp_after")
        return None
    except _Fine as e:
        riga = testo[:e.pos].count("\n") + 1
        return L.t("cj_line", riga, e.msg)


class _ParserJson:
    def __init__(self, t):
        self.t = t
        self.i = 0

    def spazi(self):
        while self.i < len(self.t) and self.t[self.i] in " \t\r\n":
            self.i += 1

    def car(self):
        self.spazi()
        if self.i >= len(self.t):
            raise _Fine(self.i, "jp_trunc")
        return self.t[self.i]

    def atteso(self, c):
        if self.car() != c:
            raise _Fine(self.i, "jp_expected", c)
        self.i += 1

    def valore(self):
        c = self.car()
        if c == "{":
            self.i += 1
            if self.car() == "}":
                self.i += 1
                return
            while True:
                self.stringa()
                self.atteso(":")
                self.valore()
                c = self.car()
                if c == ",":
                    self.i += 1
                    if self.car() == "}":
                        raise _Fine(self.i, "jp_extra_comma")
                elif c == "}":
                    self.i += 1
                    return
                else:
                    raise _Fine(self.i, "jp_comma_brace")
        elif c == "[":
            self.i += 1
            if self.car() == "]":
                self.i += 1
                return
            while True:
                self.valore()
                c = self.car()
                if c == ",":
                    self.i += 1
                    if self.car() == "]":
                        raise _Fine(self.i, "jp_extra_comma")
                elif c == "]":
                    self.i += 1
                    return
                else:
                    raise _Fine(self.i, "jp_comma_bracket")
        elif c == '"':
            self.stringa()
        else:
            inizio = self.i
            while self.i < len(self.t) and self.t[self.i] not in " \t\r\n,]}":
                self.i += 1
            parola = self.t[inizio:self.i]
            if parola in ("true", "false", "null"):
                return
            try:
                float(parola)
            except ValueError:
                raise _Fine(inizio, "jp_value")  # noqa: B904

    def stringa(self):
        if self.car() != '"':
            raise _Fine(self.i, "jp_string")
        self.i += 1
        while self.i < len(self.t):
            c = self.t[self.i]
            if c == "\\":
                self.i += 2
                continue
            if c == "\n":
                raise _Fine(self.i, "jp_unclosed_nl")
            self.i += 1
            if c == '"':
                return
        raise _Fine(self.i, "jp_unclosed")

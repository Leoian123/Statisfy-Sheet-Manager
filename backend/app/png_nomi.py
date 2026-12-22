"""**I nomi di un PNG** (D508, revisione 0125): un PNG ha il suo nome (`npcs.name`, quello del Master) e altri nomi
(`png_alias`), e ognuno ha chi lo conosce: la visione (app/visione.py), l'unico lettore.

- **Il nome del PNG** lo conosce chi vede il PNG almeno al grado «esiste» (D354: «esiste» è il nome); di partenza lo
  vedono tutti (`visione_partenza_entita`), e il Master lo nega a un PG con «Rivela a…» a «nulla».
- **Un alias** è un dato del narrativo (sì/no): parte nascosto, lo conosce chi l'ha avuto rivelato dal Master («Rivela
  a…») o l'ha saputo da un altro.
- **Come si mostra** (`Nomi`, l'unico punto da cui passa il nome di un PNG nelle uscite per il giocatore): il nome
  rivelato per ultimo davanti, gli altri che il PG conosce fra parentesi, «Merrow (Merren)». Il nome di partenza non
  ha una data: va in fondo. Nessun nome noto: «????» (come un regno nascosto, D489). Il Master li vede tutti: il nome
  del PNG davanti, gli alias fra parentesi.
- **D511: ovunque il giocatore legge un PNG** (scontro, gesto, racconto, scheda e novità, regni): `Nomi.maschera`
  con `testi` cambia il nome anche nei testi già scritti (le righe del registro), a parole intere.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from .accesso import per_id
from .models import Character, Npc, PngAlias

NOME_MAX = 100
SEGNAPOSTO = "????"


class NomeNonValido(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _pulito(nome) -> str:
    n = " ".join(str(nome or "").split())
    if not n or len(n) > NOME_MAX:
        raise NomeNonValido(f"Il nome va da 1 a {NOME_MAX} caratteri.")
    return n


def di(db: Session, n: Npc) -> list[PngAlias]:
    return list(db.scalars(select(PngAlias).where(PngAlias.npc_id == n.id).order_by(PngAlias.id)))


def aggiungi(db: Session, n: Npc, nome) -> PngAlias:
    """Un altro nome del PNG. Nascosto a tutti finché il Master non lo rivela («Rivela a…»)."""
    nome = _pulito(nome)
    if nome.casefold() == n.name.casefold():
        raise NomeNonValido(f"«{nome}» è già il nome del PNG.")
    if any(a.nome.casefold() == nome.casefold() for a in di(db, n)):
        raise NomeNonValido(f"{n.name} ha già il nome «{nome}».")
    a = PngAlias(npc_id=n.id, nome=nome, created_at=_ora())
    db.add(a)
    db.flush()
    return a


def togli(db: Session, alias_id) -> Npc:
    """Toglie un alias (e chi lo conosceva: le sue visioni se ne vanno con lui). Ritorna il PNG."""
    a = per_id(db, PngAlias, alias_id)
    if a is None:
        raise NomeNonValido("Nome non trovato.")
    n = db.get(Npc, a.npc_id)
    db.delete(a)
    db.flush()
    return n


def alias_api(a: PngAlias) -> dict:
    return {"id": a.id, "nome": a.nome}


def nome_master(db: Session, n: Npc) -> str:
    """Come il Master vede il PNG: il suo nome, gli alias fra parentesi."""
    altri = [a.nome for a in di(db, n)]
    return f"{n.name} ({', '.join(altri)})" if altri else n.name


def citati(x) -> list[int]:
    """D511: gli id dei PNG che un'uscita indica come oggetti {tipo: npc|png, id, nome}, per `Nomi.maschera(x,
    testi=citati(x))`: anche i testi accanto che li nominano (il «target» di una reputazione) prendono il nome noto."""
    out: list[int] = []
    if isinstance(x, (list, tuple)):
        for v in x:
            out += citati(v)
    elif isinstance(x, dict):
        if x.get("tipo") in ("npc", "png") and isinstance(x.get("id"), int) and "nome" in x:
            out.append(x["id"])
        for v in x.values():
            out += citati(v)
    return list(dict.fromkeys(out))


class Nomi:
    """**Il nome di un PNG come lo vede chi guarda** (D508). Uno per richiesta: legge gli alias e la visione una volta.
    `oss` = il PG che guarda (None con `master`); `master` = il Master, che vede tutti i nomi.
    D588, per leggere il passato: `fissi` = {id del PNG: il nome di allora}, già noto; `al` = un momento vero, e i nomi
    rivelati dopo non si contano."""

    def __init__(self, db: Session, oss: Character | None = None, *, master: bool = False,
                 fissi: dict[int, str] | None = None, al: str | None = None):
        self.db = db
        self._fissi = fissi or {}
        self._al = al
        self._chi = (oss, master) if (oss is not None or master) else None
        self._lettore = None
        self._alias: dict[int, list[PngAlias]] | None = None

    @property
    def lettore(self):
        """La visione di chi guarda, letta la prima volta che serve (D511: una scheda che non nomina PNG non la
        legge)."""
        if self._lettore is None and self._chi is not None:
            from . import visione as V  # import locale: la visione legge i portatori
            self._lettore = V.Lettore(self.db, *self._chi)
        return self._lettore

    def _alias_di(self, npc_id: int) -> list[PngAlias]:
        if self._alias is None:
            self._alias = {}
            for a in self.db.scalars(select(PngAlias).order_by(PngAlias.id)):
                self._alias.setdefault(a.npc_id, []).append(a)
        return self._alias.get(npc_id, [])

    def _quando(self, fonte) -> str:
        """L'ora della riga che dà il grado (una rivelazione); "" = di partenza, senza data."""
        if fonte.riga_id is None:
            return ""
        r = next((x for x in self.lettore._righe if x.id == fonte.riga_id), None)
        return (r.at or "") if r is not None else ""

    def noti(self, n: Npc) -> list[str]:
        """I nomi del PNG che chi guarda conosce, il rivelato per ultimo per primo."""
        from . import visione as V
        if self.lettore is None:  # nessuno che guarda: il nome di sempre
            return [n.name]
        if self.lettore.master:
            return [n.name] + [a.nome for a in self._alias_di(n.id)]
        out: list[tuple[str, int, str]] = []
        f = self.lettore.fonti(n, "")[0]
        if f.grado >= V.ESISTE:
            out.append((self._quando(f), 0, n.name))
        for i, a in enumerate(self._alias_di(n.id), start=1):
            f = self.lettore.fonti(a, "")[0]
            if f.grado >= V.ESATTO:
                out.append((self._quando(f), i, a.nome))
        if self._al:
            dopo = [x for x in out if x[0] > self._al]
            out = [x for x in out if x not in dopo]
            if not out:  # il nome del PNG si vede di partenza: senza un altro nome noto allora, era quello
                out = [x for x in dopo if x[1] == 0]
        out.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return [x[2] for x in out]

    def __call__(self, n: Npc | None) -> str:
        """Il nome da mostrare: «Merrow (Merren)»; «????» se chi guarda non ne conosce nessuno."""
        if n is None:
            return ""
        if n.id in self._fissi:
            return self._fissi[n.id]
        nomi = self.noti(n)
        if not nomi:
            return SEGNAPOSTO
        return f"{nomi[0]} ({', '.join(nomi[1:])})" if len(nomi) > 1 else nomi[0]

    def per_id(self, npc_id: int | None) -> str:
        return self(self.db.get(Npc, npc_id)) if npc_id is not None else ""

    def sostituzioni(self, npcs: Iterable) -> dict[str, str]:
        """D511: {nome del PNG: il nome che chi guarda conosce} dei PNG `npcs` (Npc o id) che chi guarda conosce con un
        altro nome. Un nome che due di loro portano e che chi guarda conosce in modi diversi resta com'è: un testo che
        lo scrive non dice di quale dei due parla."""
        per_nome: dict[str, set[str]] = {}
        for x in npcs or ():
            n = x if isinstance(x, Npc) else self.db.get(Npc, x) if isinstance(x, int) else None
            if n is not None:
                per_nome.setdefault(n.name, set()).add(self(n))
        return {k: next(iter(v)) for k, v in per_nome.items() if len(v) == 1 and next(iter(v)) != k}

    def maschera(self, x, testi: Iterable = ()):
        """Un'uscita per chi guarda con il nome di ogni PNG che vi compare: ogni oggetto {tipo: npc|png, id, nome}
        riceve il nome che chi guarda conosce (come `regni.maschera` per i regni nascosti). Il Master: tutti i nomi.
        D511: `testi` = i PNG (Npc o id) di cui l'uscita scrive il nome anche dentro i testi (le righe del registro
        di uno scontro, un combattente che ha solo il nome): in ogni testo il loro nome diventa quello noto
        (`sostituzioni`, a parole intere, come `regni.maschera`)."""
        mappa = self.sostituzioni(testi) if testi else {}
        trova = (re.compile("|".join(rf"(?<!\w){re.escape(k)}(?!\w)" for k in sorted(mappa, key=len, reverse=True)))
                 if mappa else None)

        def giro(v):
            if isinstance(v, list):
                return [giro(w) for w in v]
            if isinstance(v, tuple):
                return tuple(giro(w) for w in v)
            if isinstance(v, str):
                return trova.sub(lambda m: mappa[m.group(0)], v) if trova is not None else v
            if not isinstance(v, dict):
                return v
            png = v.get("tipo") in ("npc", "png") and isinstance(v.get("id"), int) and "nome" in v
            out = {k: (w if png and k == "nome" else giro(w)) for k, w in v.items()}
            if png:
                n = self.db.get(Npc, v["id"])
                out["nome"] = self(n) if n is not None else giro(v["nome"])
            return out
        return giro(x)

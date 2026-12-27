"""**Il quadro della richiesta** (D410, D412, D413; scelte tecniche 5300–5309): i dati di regola che le funzioni pure
leggono senza toccare il database.

Le regole del gioco sono dati (D26): i numeri in `regola`, la scala delle rarità in `rarita`, le derivate in `derivata`.
Le funzioni di app/rules.py e il motore (app/engine.py) però sono pure: non hanno una sessione. Invece di passare quei
dati di mano in mano a ogni chiamata, ogni richiesta HTTP legge **una volta** il quadro dal suo database (con la
memoria del catalogo, app/memo.py: fra una richiesta e l'altra non si rilegge finché nessuno scrive il catalogo) e lo
mette in una variabile di contesto (`contextvars`): la vedono tutte le funzioni chiamate da quella richiesta, anche nei
thread del pool (FastAPI copia il contesto). Le richieste non si vedono fra loro.

Fuori da una richiesta (il seed, le migrazioni, una prova che chiama una funzione direttamente) il quadro è **il seme**:
gli stessi valori che un database nuovo riceve (app/seme/catalogo.json e le regole di app/regole.py). Chi ha una
sessione e vuole i valori veri fuori da una richiesta usa `con(db)`.

Il quadro è {regole: {chiave: valore}, rarita: [righe in ordine], derivate: [righe in ordine], tabelle: {chiave: righe}
(D462), talenti_livello: [{livello, rarita_id, rarita}] (D570)}: valori semplici, mai oggetti della sessione. Nessuno lo modifica.
"""
from __future__ import annotations

import contextvars
import json
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterator

SEME = Path(__file__).resolve().parent / "seme" / "catalogo.json"
MONDO = SEME.with_name("mondo.json")
LAVORO = SEME.with_name("lavoro.json")

_QUADRO: contextvars.ContextVar[dict | None] = contextvars.ContextVar("statisfy_quadro", default=None)


@lru_cache(maxsize=1)
def file_del_seme() -> dict:
    """Il file del seme del catalogo (D414), letto una volta per processo. Nessuno lo modifica."""
    return json.loads(SEME.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def file_del_mondo() -> dict:
    """Il file del mondo di partenza (lo semina app/mondo.py), letto una volta per processo. Nessuno lo modifica."""
    return json.loads(MONDO.read_text(encoding="utf-8"))


def file_del_lavoro() -> dict:
    """Il file dei pezzi e dei progetti d'esempio (li semina `pezzi.semina`). Si legge solo per un DB nuovo."""
    return json.loads(LAVORO.read_text(encoding="utf-8"))


def sezione(nome: str) -> Any:
    """Una sezione del seme (`derivate`, `regole`, `voci`…): una copia, che chi chiama può modificare."""
    return json.loads(json.dumps(file_del_seme().get(nome)))


def _voci_del_seme(tipo: str) -> list[dict]:
    """Le voci di quel tipo nel file del seme: {id, nome, …i dati del tipo}."""
    return [{"id": v["id"], "nome": v["nome"], **v["dati"]} for v in file_del_seme()["voci"] if v["tipo"] == tipo]


@lru_cache(maxsize=1)
def seme() -> dict:
    """Il quadro di un database appena seminato: le regole al loro valore di partenza, le rarità, gli slot e le
    derivate del seme."""
    from . import regole  # import locale: regole legge i modelli
    return {"regole": {k: float(d["seed"]) for k, d in regole.REGOLE.items()},
            "rarita": _rarita_righe(_voci_del_seme("rarita")),
            "slot": _slot_righe(_voci_del_seme("slot")),
            "derivate": _derivate_righe(file_del_seme()["derivate"]),
            "talenti_livello": _talenti_del_seme(_voci_del_seme("rarita")),
            "tabelle": _tabelle_righe(file_del_seme().get("tabelle") or [])}


def attuale() -> dict:
    """Il quadro della richiesta in corso; fuori da una richiesta, il seme."""
    q = _QUADRO.get()
    return q if q is not None else seme()


def regola(chiave: str) -> float:
    """Il valore di una regola nel quadro di adesso (D26). Una regola che il programma non conosce è un errore."""
    r = attuale()["regole"]
    if chiave in r:
        return r[chiave]
    return seme()["regole"][chiave]


def tabella(chiave: str) -> list[dict]:
    """Le righe di una tabella di nomi (D462: gradi di potere, profili del bottino, zone, linee di potere, metamagie)
    nel quadro di adesso; quelle del seme se il DB non la ha. Una copia: chi chiama la può
    modificare."""
    t = attuale().get("tabelle") or {}
    righe = t.get(chiave)
    if righe is None:
        righe = seme()["tabelle"][chiave]
    return [dict(r) for r in righe]


def _tabelle_righe(righe: list[dict]) -> dict[str, list[dict]]:
    return {t["chiave"]: [dict(r) for r in t["righe"]] for t in righe}


def _talenti_del_seme(rarita: list[dict]) -> list[dict]:
    """La scala dei talenti di partenza (D570), con gli id delle rarità date: il file del mondo le indica per nome, e la
    chiave le ritrova anche in un database dove hanno un altro id o un altro nome."""
    chiavi = {r["nome"]: r["chiave"] for r in _voci_del_seme("rarita")}
    per_chiave = {r["chiave"]: r for r in rarita}
    out = []
    for x in file_del_mondo()["tabelle"]["talento_livello"]:
        r = per_chiave.get(chiavi[x["rarita_id"]["nome"]])
        if r is not None:
            out.append({"livello": x["livello"], "rarita_id": r["id"], "rarita": r["nome"]})
    return sorted(out, key=lambda x: x["livello"])


def _rarita_righe(righe: list[dict]) -> list[dict]:
    return [dict(r) for r in sorted(righe, key=lambda r: r["ordine"])]


def _slot_righe(righe: list[dict]) -> list[dict]:
    """Gli slot come li ricevono le funzioni pure e il client: {id, key, label, side}."""
    return [{"id": r["id"], "key": r["chiave"], "label": r["nome"], "side": r["lato"]}
            for r in sorted(righe, key=lambda r: (r["ordine"], r["id"]))]


def _derivate_righe(righe: list[dict]) -> list[dict]:
    return [dict(r) for r in sorted(righe, key=lambda r: r["ordine"])]


def carica(db) -> dict:
    """Il quadro letto dal database (con la memoria del catalogo). Una tabella che non c'è ancora (un DB a una
    revisione di prima) vale il seme."""
    from . import memo
    return memo.di_catalogo(db, ("quadro",), lambda: _leggi(db), copia=False)


def _leggi(db) -> dict:
    from sqlalchemy import inspect, select

    from .models import Derivata, Rarita, Regola, Slot, TabellaNomi, TalentoLivello
    s = seme()
    tabelle = set(inspect(db.connection()).get_table_names())
    scritte = dict(db.execute(select(Regola.chiave, Regola.valore)).all()) if "regola" in tabelle else {}
    regole_q = {k: float(scritte.get(k, v)) for k, v in s["regole"].items()}
    rar = s["rarita"]
    if "rarita" in tabelle:
        righe = [{c: getattr(r, c) for c in _COLONNE_RARITA} for r in db.scalars(select(Rarita).order_by(Rarita.ordine, Rarita.voce_id))]
        rar = righe or rar
    slo = s["slot"]
    if "slot" in tabelle:
        slo = _slot_righe([{"id": x.voce_id, "chiave": x.chiave, "nome": x.voce.nome, "lato": x.lato, "ordine": x.ordine}
                           for x in db.scalars(select(Slot))]) or slo
    der = s["derivate"]
    if "derivata" in tabelle:
        righe = [{c: getattr(r, c) for c in _COLONNE_DERIVATA}
                 for r in db.scalars(select(Derivata).order_by(Derivata.ordine, Derivata.id))]
        der = righe or der
    tab = s["tabelle"]
    if "tabella_nomi" in tabelle:
        scritte_t = _tabelle_righe([{"chiave": t.chiave, "righe": t.righe} for t in db.scalars(select(TabellaNomi))])
        tab = {**tab, **scritte_t}
    nomi = {r["id"]: r["nome"] for r in rar}
    tal = [{"livello": t.livello, "rarita_id": t.rarita_id, "rarita": nomi.get(t.rarita_id, "")}
           for t in db.scalars(select(TalentoLivello).order_by(TalentoLivello.livello))] \
        if "talento_livello" in tabelle else []
    return {"regole": regole_q, "rarita": rar, "slot": slo, "derivate": der, "tabelle": tab,
            "talenti_livello": tal or _talenti_del_seme(rar)}


_COLONNE_RARITA = ("id", "chiave", "nome", "ordine", "arma_base_min", "arma_base_max", "molt_creatura", "fino_al_livello",
                   "valore_oggetto")
_COLONNE_DERIVATA = ("id", "chiave", "nome", "formato", "fonte", "ordine", "prima_delle_rigenerazioni", "solo_flag",
                     "parametri", "tetto", "formula", "testo", "coda_formula", "coda_spiegazione", "nota")


@contextmanager
def con(db) -> Iterator[dict]:
    """Il quadro del database `db` per il blocco (fuori da una richiesta HTTP)."""
    q = carica(db)
    segno = _QUADRO.set(q)
    try:
        yield q
    finally:
        _QUADRO.reset(segno)


def _dal_database() -> dict | None:
    from sqlalchemy.exc import SQLAlchemyError

    from .db import SessionLocal
    try:
        with SessionLocal() as db:
            return carica(db)
    except SQLAlchemyError:
        return None


class Quadro:
    """Middleware ASGI: ogni richiesta alle API legge il quadro dal database e lo mette nel contesto (vedi il modulo).
    Se il database non si legge (una revisione di prima, un errore), la richiesta va avanti con il seme."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http" or not str(scope.get("path", "")).startswith("/api"):
            await self.app(scope, receive, send)
            return
        from starlette.concurrency import run_in_threadpool
        q = await run_in_threadpool(_dal_database)
        segno = _QUADRO.set(q)
        try:
            await self.app(scope, receive, send)
        finally:
            _QUADRO.reset(segno)

"""Gli esempi del crafting in un gioco che c'è già: i mestieri, i materiali, i pezzi e i progetti con cui nasce un DB nuovo
(`app/seme/catalogo.json`, `app/seme/lavoro.json`), solo quelli che mancano.

Passa dall'import del catalogo in modo «salta»: una voce che c'è, anche con un altro nome fra gli alias, non si tocca. Ciò
che è del mondo e non del mestiere (statistiche, rarità, categorie) non nasce da qui: se manca, si dice e non si scrive
nulla, così una «Forza» che il Master ha chiamato altrimenti non rinasce doppia.
"""
from __future__ import annotations

from typing import Any, Iterator

from sqlalchemy.orm import Session

from . import catalogo_json as CJ
from . import pezzi, quadro

NASCONO = ("abilita", "oggetto")
_RIFERIMENTO = {"tipo", "sottotipo", "nome", "id"}


def _riferimenti(x: Any) -> Iterator[dict]:
    if isinstance(x, dict):
        if {"tipo", "nome"} <= set(x) <= _RIFERIMENTO and isinstance(x["tipo"], str) and isinstance(x["nome"], str):
            yield x
        else:
            for y in x.values():
                yield from _riferimenti(y)
    elif isinstance(x, list):
        for y in x:
            yield from _riferimenti(y)


def _chiave(v: dict) -> tuple[str, str, str]:
    return v["tipo"], v.get("sottotipo") or "", v["nome"]


def _scelta(seme: list[dict], lavoro: dict, c_e) -> tuple[list[dict], list[dict]]:
    """Le voci del seme che servono ai pezzi e ai progetti, e ciò che loro indicano: (quelle che si caricano, quelle del
    mondo che dovrebbero esserci già). Da una voce che c'è non si prosegue: non si tocca, quindi non le serve altro."""
    per = {_chiave(v): v for v in seme}
    da_fare = [per[k] for k in pezzi.voci_indicate(lavoro)]
    viste, carica, mondo = set(), [], []
    while da_fare:
        v = da_fare.pop()
        if _chiave(v) in viste:
            continue
        viste.add(_chiave(v))
        if v["tipo"] not in NASCONO:
            mondo.append(v)
            continue
        carica.append(v)
        if not c_e(v):
            da_fare.extend(per.get(_chiave(r), r) for r in _riferimenti([v.get("dati"), v.get("righe")]))
    return sorted(carica, key=_chiave), sorted(mondo, key=_chiave)


def carica(db: Session, *, applica: bool, master_id: int | None = None) -> dict:
    """La prova a secco o il caricamento, tutto in una transazione: il rapporto è quello dell'import."""
    seme, lavoro = quadro.file_del_seme(), quadro.file_del_lavoro()
    trova = CJ.lettore(db).ix.trova

    def c_e(v: dict) -> bool:
        return bool(trova(v["tipo"], v.get("sottotipo") or "", v["nome"]))
    voci, mondo = _scelta(seme["voci"], lavoro, c_e)
    mancano = [v for v in mondo if not c_e(v)]  # prima dell'import, che di una voce indicata e mancante fa un abbozzo

    def poi(imp) -> None:
        if mancano:
            imp.errori.extend(f"Nel catalogo manca «{v['nome']}» ({v['tipo']}). Se ha un altro nome, aggiungi questo fra i "
                              "suoi altri nomi." for v in mancano)
            return
        if any(r["errori"] for r in imp.voci_out):
            return
        imp.voci_out.extend(pezzi.semina(db, lavoro, trova=imp.ix.trova))
        for v in voci:  # i legami di un mestiere che c'era: solo le coppie che nessuno ha giudicato
            legami = (v.get("righe") or {}).get("abilita_compatibilita")
            if legami:
                pezzi.aggiungi_compatibilita(db, trova_uno(imp, v), [
                    {"abilita_id": trova_uno(imp, r["altra_id"]), "legame": r["legame"]} for r in legami])

    def trova_uno(imp, v: dict) -> int:
        return imp.ix.trova(*_chiave(v))[0]
    dati = {"formato": seme["formato"], "versione": seme["versione"], "voci": voci}
    return CJ.importa(db, dati, modo="salta", applica=applica, master_id=master_id, poi=poi)

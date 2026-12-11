"""**Un cambio su più righe insieme** (D495) per gli elenchi del Master che non sono i regni (quelli stanno in
app/regni.py, `in_blocco`): le voci del catalogo, i PNG dell'archivio, i membri di un'organizzazione.

Le regole sono quelle della modifica di una riga sola: ogni riga passa dalla funzione che la cambia da sola, con i
suoi rifiuti (una statistica di sistema non si archivia, un rango pieno non riceve). **Tutto o niente**: se una riga è
rifiutata non ne cambia nessuna, e il rifiuto dice quale. **Un evento solo** dove c'è una storia: i membri, nella
storia dell'organizzazione (la stessa dei regni); il catalogo e l'archivio dei PNG non hanno una storia, e non ne
nasce una per il cambio in blocco."""
from __future__ import annotations

from typing import Any, Callable

from sqlalchemy.orm import Session

from . import calendari, catalogo, razze, risorse, statistiche
from .rules import TRUST_LEVELS
from .accesso import per_id
from .models import Calendario, Npc, Possedimento, RegnoEvento, Voce

MAX = 200
FIDUCIA = tuple(TRUST_LEVELS)


class InBloccoNonValido(ValueError):
    """Il rifiuto del cambio in blocco: le parole che finiscono con «non trovato.» / «non trovata.» sono un 404."""


def _righe(ids: list) -> list:
    ids = list(dict.fromkeys(ids))
    if not ids:
        raise InBloccoNonValido("Scegli almeno una riga.")
    if len(ids) > MAX:
        raise InBloccoNonValido(f"Al più {MAX} righe per volta.")
    return ids


def esegui(db: Session, ids: list, applica: Callable[[Any], str]) -> list[str]:
    """Applica a ogni riga, in un punto di salvataggio: alla prima rifiutata torna tutto com'era. → i nomi."""
    nomi: list[str] = []
    sp = db.begin_nested()
    for i in ids:
        try:
            nomi.append(applica(i))
        except (ValueError, LookupError) as ex:
            sp.rollback()
            raise InBloccoNonValido(f"Nessuna riga è cambiata. Riga {len(nomi) + 1} di {len(ids)}: {ex}") from None
    sp.commit()
    return nomi


def _quante(n: int, una: str, tante: str) -> str:
    return f"{n} {una if n == 1 else tante}"


# ---------------------------------------------------------------- le voci del catalogo

def _archivia_voce(db: Session, archiviata: bool) -> Callable[[int], str]:
    def applica(vid: int) -> str:
        v = per_id(db, Voce, vid)
        if v is None:
            raise InBloccoNonValido("Voce non trovata.")
        if v.tipo == "statistica":
            statistiche.archivia(db, v.id, archiviata)
        elif v.tipo == "risorsa":
            risorse.archivia(db, v.id, archiviata)
        elif v.tipo == "regno":
            # un'organizzazione (anche un regno): archiviarla riallinea l'esclusiva dei membri e gli status mantenuti
            from . import organizzazioni as OR
            OR.modifica(db, v.id, archiviata=archiviata)
        elif v.tipo == "calendario":
            c = per_id(db, Calendario, v.id)
            if archiviata and c is not None and c.principale:
                raise calendari.CalendarioNonValido("Il calendario principale non si archivia: fai principale un altro.")
            catalogo.imposta_stato(db, v, archiviata)
        elif v.tipo == "razza":  # D538: archiviata, non è più la razza di partenza
            razze.archivia(db, v.id, archiviata)
        elif v.tipo == "dotazione":  # D527: ogni PG la perde o la riprende
            from . import dotazioni
            dotazioni.archivia(db, v.id, archiviata)
        else:
            catalogo.imposta_stato(db, v, archiviata)
        return v.nome
    return applica


def voci(db: Session, ids: list[int], campi: dict) -> dict:
    """Le voci del catalogo (per id della voce, di qualunque tipo): `archiviata` (vero = archivia, falso = riporta nel
    catalogo), con le regole di ogni tipo."""
    ids = _righe(ids)
    if set(campi) != {"archiviata"} or not isinstance(campi["archiviata"], bool):
        raise InBloccoNonValido("Le voci del catalogo in blocco si archiviano o si riportano: campi = {archiviata: sì/no}.")
    nomi = esegui(db, ids, _archivia_voce(db, campi["archiviata"]))
    fine = "a" if len(ids) == 1 else "e"
    testo = f"{_quante(len(ids), 'voce', 'voci')}: {'archiviat' + fine if campi['archiviata'] else 'riportat' + fine + ' nel catalogo'}"
    return {"cambiati": len(ids), "nomi": nomi, "testo": testo}


# ---------------------------------------------------------------- i PNG dell'archivio

def png(db: Session, ids: list[int], campi: dict) -> dict:
    """I PNG dell'archivio: `luogo` (testo; scritto nella scheda, da cui viene la colonna, come salvandola) e
    `fiducia` (Scarso, Neutrale, Buono, Eccellente)."""
    from .png import archivio  # import locale: l'archivio dei PNG tira dentro il generatore
    from .serialize import scheda_di
    ids = _righe(ids)
    fuori = sorted(set(campi) - {"luogo", "fiducia", "possedimento_id"})
    if fuori or not campi:
        raise InBloccoNonValido(f"I PNG in blocco cambiano solo luogo, possedimento e fiducia{f' (non {', '.join(fuori)})' if fuori else ''}.")
    if "possedimento_id" in campi and campi["possedimento_id"] is not None and not isinstance(campi["possedimento_id"], int):
        raise InBloccoNonValido("Il possedimento si indica per id.")
    luogo = None
    if "luogo" in campi:
        luogo = " ".join(str(campi["luogo"] or "").split())
        if len(luogo) > 200:
            raise InBloccoNonValido("Il luogo: al più 200 caratteri.")
    if "fiducia" in campi and campi["fiducia"] not in FIDUCIA:
        raise InBloccoNonValido(f"La fiducia è una fra: {', '.join(FIDUCIA)}.")

    def applica(nid: int) -> str:
        n = per_id(db, Npc, nid)
        if n is None:
            raise InBloccoNonValido("PNG non trovato.")
        if luogo is not None:
            if n.scheda:
                archivio.salva(db, {**scheda_di(n), "luogo": luogo}, n)
            n.place = luogo
        if "fiducia" in campi:
            n.trust = campi["fiducia"]
        if "possedimento_id" in campi:
            archivio.colloca(db, n, campi["possedimento_id"])
        db.flush()
        return n.name
    nomi = esegui(db, ids, applica)
    pid = campi.get("possedimento_id")
    posto = (db.get(Possedimento, pid).nome if pid is not None else "nessuno") if "possedimento_id" in campi else None
    parti = ([f"luogo {luogo or 'nessuno'}"] if luogo is not None else []) + (
        [f"vive a {posto}"] if posto is not None else []) + ([f"fiducia {campi['fiducia']}"] if "fiducia" in campi else [])
    return {"cambiati": len(ids), "nomi": nomi, "testo": f"{_quante(len(ids), 'PNG', 'PNG')}: {', '.join(parti)}"}


# ---------------------------------------------------------------- i membri di un'organizzazione

def membri(db: Session, oid: int, chi: list[dict], rango_id: int | None) -> dict:
    """I membri di un'organizzazione (`{tipo, id}`) ricevono lo stesso rango (null = nessuno), con i numeri del rango
    (D331) e il seggio che il rango insedia (D330). Un evento solo nella storia dell'organizzazione."""
    from . import organizzazioni as OR
    from . import sessioni
    from . import status_istanze as SI
    r = OR.org(db, oid)
    chiavi = _righe([(c["tipo"], c["id"]) for c in chi])

    def applica(k: tuple[str, int]) -> str:
        p = OR.risolvi_portatore(db, {"tipo": k[0], "id": k[1]})
        OR.imposta_rango(db, r, p, rango_id)
        return SI.nome_di(p)
    nomi = esegui(db, chiavi, applica)
    rango = next((x.nome for x in OR.ranghi(db, r) if x.id == rango_id), None) if rango_id is not None else None
    testo = f"{_quante(len(chiavi), 'membro', 'membri')} di «{r.voce.nome}»: rango {rango or 'nessuno'}"
    e = RegnoEvento(**sessioni.quando(db), genere="registrazione", regno_id=r.voce_id,
                    dati={"testo": testo, "in_blocco": {"cosa": "membri", "chi": [list(k) for k in chiavi], "nomi": nomi,
                                                        "campi": {"rango_id": rango_id}}})
    db.add(e)
    db.flush()
    return {"cambiati": len(chiavi), "nomi": nomi, "testo": testo, "evento_id": e.id}

"""**La catena dei genitori** (D4, D99, D122): chi deriva da chi, per gli status e per le abilità.

`catena_di` è l'unica funzione che risale una catena di genitori; `genitori` mette insieme le due fonti dei genitori
di uno status (`parent_id` e `status_genitore`). È l'unico modulo che legge e scrive `status_genitore`: i controlli di
un cambio (nessun ciclo, prima il primo genitore) stanno in `status.imposta_genitori`, che poi chiama
`scrivi_altri_genitori`. Stanno qui, sotto il catalogo, perché il catalogo deve sapere quali
flag uno status eredita (`catalogo.ha_flag`) senza importare app/status.py, che dipende da quasi tutto: app/status.py
le riesporta con i loro nomi di sempre.
"""
from __future__ import annotations

from typing import Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import memo
from .models import Status, StatusGenitore


def catena_di(genitori: Mapping, sid) -> list:
    """Lo status e i suoi antenati, dal più vicino: [lui, il genitore, il nonno…]. È l'unica funzione che risale i
    `parent_id` (D4): flag ereditati, «un derivato è anche il suo genitore», regole di combinazione passano tutti da
    qui. `genitori` = {id: id del genitore o None}. Uno status che non c'è non ha catena.
    **Più genitori (D99)**: il valore può essere anche un elenco di id (le abilità: una sintesi ha due genitori). Si
    risale per livelli, dal più vicino, e **un antenato comune a più rami compare una volta sola**. Con un solo
    genitore l'esito è quello di sempre."""
    out: list = []
    livello = [sid]
    while livello:
        dopo: list = []
        for cur in livello:
            if cur is None or cur not in genitori or cur in out:
                continue
            out.append(cur)
            g = genitori[cur]
            dopo += list(g) if isinstance(g, (list, tuple, set, frozenset)) else [g]
        livello = dopo
    return out


def genitori(db: Session) -> dict[int, list[int]]:
    """{id dello status: i suoi genitori}: prima `parent_id` (il primo genitore), poi gli altri (`status_genitore`,
    D122), per id. Chi non deriva da nulla ha un elenco vuoto. È ciò che serve a `catena_di`, e l'unico punto che
    mette insieme le due fonti (come `abilita.genitori` per le abilità, D99)."""
    return memo.di_catalogo(db, "status.genitori", lambda: _genitori(db))


def _genitori(db: Session) -> dict[int, list[int]]:
    out: dict[int, list[int]] = {vid: ([madre] if madre is not None else [])
                                 for vid, madre in db.execute(select(Status.voce_id, Status.parent_id))}
    for vid, g in db.execute(select(StatusGenitore.status_id, StatusGenitore.genitore_id)
                             .order_by(StatusGenitore.status_id, StatusGenitore.genitore_id)):
        if vid in out and g not in out[vid]:
            out[vid].append(g)
    return out


def altri_genitori(db: Session, status_id: int) -> list[int]:
    """I genitori in più di uno status (D122), per id: quelli oltre `parent_id`."""
    return list(db.scalars(select(StatusGenitore.genitore_id).where(StatusGenitore.status_id == status_id)
                           .order_by(StatusGenitore.genitore_id)))


def scrivi_altri_genitori(db: Session, status_id: int, voluti: list[int]) -> None:
    """Le righe di `status_genitore` dello status diventano `voluti`, già controllati da `status.imposta_genitori`."""
    attuali = {r.genitore_id: r for r in db.scalars(select(StatusGenitore).where(StatusGenitore.status_id == status_id))}
    for g, riga in attuali.items():
        if g not in voluti:
            db.delete(riga)
    for g in voluti:
        if g not in attuali:
            db.add(StatusGenitore(status_id=status_id, genitore_id=g))
    db.flush()

"""**Chi può toccare quale personaggio** (TRIZ giro 2, scelta 3960): l'unico punto che lo dice, per tutte le rotte.

La regola è una: **il Master ogni portatore, il giocatore solo i suoi PG** (`vede`). Ciò che un giocatore non può
toccare per lui non esiste: le rotte rispondono 404 «Personaggio non trovato.», come per un id che non c'è.
- `pg_visibile` / `pg_esistente` / `png_esistente`: il PG (o il PNG) di una rotta, oppure il 404;
- `mio_pg`: un PG **suo**, anche per il Master (la mappa dei legami di un giocatore);
- `per_id`: l'entità con quell'id, o None; **un id fuori dagli interi di SQLite è un'entità che non c'è** (404 come
  un id che non c'è, non il 422 «numero fuori intervallo»): tutte le funzioni qui leggono da lì;
- `pg_visibili` (gli elenchi: il Master tutti, il giocatore i suoi), `suoi_pg` e `ids_suoi` (solo i suoi, anche per
  il Master).
Non è una rotta: le rotte lo importano da qui, mai l'una dall'altra; i servizi che hanno un loro rifiuto (le missioni)
ne usano i predicati."""
from __future__ import annotations

from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import portatore as PT
from .models import Character, CreaturaIstanza, Npc, User

PG_NON_TROVATO = "Personaggio non trovato."
PNG_NON_TROVATO = "PNG non trovato."
ID_MAX = 2 ** 63 - 1  # il più grande intero di SQLite


def per_id(db: Session, modello: Any, eid: Any) -> Any:
    """L'entità `modello` con quell'id, o None. Un id che non è un intero positivo entro gli interi di SQLite è
    un'entità che non c'è (prima solo la mappa dei legami lo diceva; le altre rotte rispondevano 422, scelta 3947)."""
    if isinstance(eid, bool) or not isinstance(eid, int) or not 0 < eid <= ID_MAX:
        return None
    return db.get(modello, eid)


# ---------------------------------------------------------------- i predicati

def vede(user: User, p: Any) -> bool:
    """Il Master ogni portatore; il giocatore solo i suoi PG."""
    return user.role == "master" or (isinstance(p, Character) and p.owner_id == user.id)


def e_suo(user: User, c: Character | None) -> bool:
    """Il PG c'è ed è di chi chiede (vale anche per il Master: i PG che possiede lui)."""
    return c is not None and c.owner_id == user.id


# ---------------------------------------------------------------- il PG di una rotta, oppure 404

def pg_visibile(db: Session, user: User, char_id: int) -> Character:
    """Il PG, se chi chiede lo vede (`vede`); altrimenti 404, come se non ci fosse."""
    c = per_id(db, Character, char_id)
    if c is None or not vede(user, c):
        raise HTTPException(404, PG_NON_TROVATO)
    return c


def mio_pg(db: Session, user: User, char_id: int) -> Character:
    """Un PG di chi chiede, anche per il Master; altrimenti 404."""
    c = per_id(db, Character, char_id)
    if not e_suo(user, c):
        raise HTTPException(404, PG_NON_TROVATO)
    return c


def pg_esistente(db: Session, char_id: int) -> Character:
    """Il PG di una rotta del Master: 404 se non c'è."""
    c = per_id(db, Character, char_id)
    if c is None:
        raise HTTPException(404, PG_NON_TROVATO)
    return c


def esemplare_esistente(db: Session, esemplare_id: int) -> CreaturaIstanza:
    e = db.get(CreaturaIstanza, esemplare_id)
    if e is None:
        raise HTTPException(404, "Esemplare non trovato.")
    return e


def png_esistente(db: Session, npc_id: int) -> Npc:
    """Il PNG di una rotta del Master che ne tocca il corpo (di una personalità, il suo PNG: D590): 404 se non c'è."""
    n = per_id(db, Npc, npc_id)
    if n is None:
        raise HTTPException(404, PNG_NON_TROVATO)
    return PT.corpo(n)


# ---------------------------------------------------------------- gli elenchi

def pg_visibili(db: Session, user: User) -> list[Character]:
    """I PG che chi chiede vede, per id: il Master tutti, il giocatore i suoi."""
    q = select(Character).order_by(Character.id)
    if user.role != "master":
        q = q.where(Character.owner_id == user.id)
    return list(db.scalars(q).unique())


def suoi_pg(db: Session, user: User) -> list[Character]:
    """I PG di chi chiede, per id (anche per il Master: i suoi soltanto)."""
    return list(db.scalars(select(Character).where(Character.owner_id == user.id).order_by(Character.id)).unique())


def ids_suoi(db: Session, user: User) -> list[int]:
    """Gli id dei PG di chi chiede (anche per il Master: i suoi soltanto)."""
    return list(db.scalars(select(Character.id).where(Character.owner_id == user.id)))

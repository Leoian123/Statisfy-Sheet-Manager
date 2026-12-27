"""Studiare al tavolo (D719; app/studio_al_tavolo.py): aprire e chiudere un oggetto fuori da uno scontro.

Il giocatore apre le copie del suo PG; il Master anche un oggetto non suo, e chiude sempre. Chi è in uno scontro lo fa da lì
(routers/scontri.py), dove aprire costa l'azione.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import risposte as RISP
from .. import status_istanze as SI
from .. import studio_al_tavolo as SAT
from ..accesso import pg_visibile
from ..auth import current_user
from ..db import get_db
from ..models import Character, User

router = APIRouter(prefix="/api/characters/{char_id}/studio", tags=["studio"])


def _fuori(db: Session, pg: Character) -> None:
    if SI.in_scontro(SI.scontro_attivo(db), pg) is not None:
        raise HTTPException(409, f"{pg.name} è in uno scontro: si fa dalla pagina «Scontro».")


def _fai(db: Session, fn, *args, **kw) -> list[str]:
    try:
        return fn(db, *args, **kw)
    except SAT.StudioNonValido as e:
        db.rollback()
        raise HTTPException(422, str(e)) from None


@router.get("", responses=RISP.forma(RISP.StudioScelte))
def leggi(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return SAT.scelte(db, pg_visibile(db, user, char_id), master=user.role == "master")


@router.post("", responses=RISP.forma(RISP.StudioEsito))
def apri(char_id: int, data: SAT.ApreCorpo, user: User = Depends(current_user), db: Session = Depends(get_db)):
    pg, master = pg_visibile(db, user, char_id), user.role == "master"
    _fuori(db, pg)
    if data.copia_id is None and not master:
        raise HTTPException(403, "Un oggetto non suo lo apre il Master.")
    note = _fai(db, SAT.apri, pg, copia_id=data.copia_id, oggetto_id=data.oggetto_id, abilita_id=data.abilita_id)
    db.commit()
    return {**SAT.scelte(db, pg, master=master), "note": note}


@router.delete("", responses=RISP.forma(RISP.StudioEsito))
def chiudi(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    pg, master = pg_visibile(db, user, char_id), user.role == "master"
    _fuori(db, pg)
    note = _fai(db, SAT.chiudi, pg, forza=master)
    db.commit()
    return {**SAT.scelte(db, pg, master=master), "note": note}

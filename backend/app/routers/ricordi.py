"""I ricordi (D587, D588, D593): che cosa un PG o un PNG ha visto, com'era. Li scrive e li legge app/ricordi.py.

- `GET /api/ricordi?tipo=pg&id=1`: i ricordi di un PG (il suo giocatore e il Master) o di un PNG (solo il Master), dal
  più recente; con `su_tipo` e `su_id` solo quelli di un portatore;
- `DELETE /api/ricordi/{id}`: il Master toglie un ricordo scritto per sbaglio.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import accesso, ricordi
from .. import portatore as PT
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Npc, User

router = APIRouter(prefix="/api/ricordi", tags=["ricordi"])


@router.get("", responses=RISP.forma(list[RISP.Ricordo]))
def elenco(tipo: Literal["pg", "npc"] = "pg", id: int = Query(gt=0, lt=2 ** 62),
           su_tipo: Literal[*PT.TIPI] | None = None, su_id: int | None = Query(None, gt=0, lt=2 ** 62),
           user: User = Depends(current_user), db: Session = Depends(get_db)):
    if tipo == "pg":
        oss = accesso.pg_visibile(db, user, id)
    else:
        oss = accesso.per_id(db, Npc, id) if user.role == "master" else None
        if oss is None:
            raise HTTPException(404, accesso.PNG_NON_TROVATO)
    su = None
    if su_tipo is not None and su_id is not None:
        su = accesso.per_id(db, PT.MODELLI[su_tipo], su_id)
        if su is None:
            return []
    return ricordi.per_api(db, oss, su)


@router.delete("/{ricordo_id}", status_code=204, dependencies=[Depends(require_master)])
def togli(ricordo_id: int, db: Session = Depends(get_db)):
    try:
        ricordi.togli(db, ricordo_id)
    except ricordi.RicordoNonValido as ex:
        raise HTTPException(404, str(ex)) from None
    db.commit()

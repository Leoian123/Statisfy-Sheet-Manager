"""I luoghi che un personaggio conosce (D595; app/luoghi.py, app/mappa.py).

- `GET /api/luoghi?tipo=pg&id=1`: ciò che un PG (il suo giocatore e il Master) o un PNG (solo il Master) sa dei luoghi;
- `POST /api/luoghi/{id}/visto` {chi: [{tipo, id}], parti: {"": 3, "dove": 3, "governo": 3, "numeri": 2}}: il Master dice
  che ci sono passati, e che cosa ne hanno visto. Lascia un ricordo com'è al presente di ognuno, non un permesso: ciò che
  cambia dopo non lo vengono a sapere.
"""
from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import accesso, luoghi, mappa, presenti
from .. import risposte as RISP
from .. import visione as V
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Possedimento, User
from .ricordi import Chi, _ricorda

router = APIRouter(prefix="/api/luoghi", tags=["luoghi"])


class VistoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chi: list[Chi] = Field(min_length=1, max_length=100)
    parti: dict[Literal[*luoghi.CAMPI], Annotated[int, Field(ge=V.NULLA, le=V.INTERO)]]


@router.get("", responses=RISP.forma(list[RISP.LuogoNoto]))
def elenco(tipo: Literal["pg", "npc"] = "pg", id: int = Query(gt=0, lt=2 ** 62), user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    return mappa.di(db, _ricorda(db, user, tipo, id))


@router.post("/{luogo_id}/visto", status_code=204)
def visto(luogo_id: int, data: VistoIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    p = accesso.per_id(db, Possedimento, luogo_id)
    if p is None:
        raise HTTPException(404, "Luogo non trovato.")
    gradi = {c: g for c, g in data.parti.items() if g}
    if not gradi:
        raise HTTPException(422, "Scegli almeno una cosa che ne hanno visto.")
    for oss in [_ricorda(db, user, x.tipo, x.id) for x in data.chi]:
        presenti.osserva_dato(db, oss, p, max(gradi.values()))  # D542: un'osservazione, al suo presente
        mappa.visto(db, oss, p, gradi)
    db.commit()

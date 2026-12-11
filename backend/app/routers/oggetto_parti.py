"""Il testo dell'oggetto a parti (D507, revisione 0122). Solo Master.

- `GET /api/catalogo/oggetti/{id}/parti`: le parti del testo di un oggetto, con la condizione di ognuna;
- `PUT /api/catalogo/oggetti/{id}/parti` {parti: [{id?, testo, modo, abilita_id?, grado_min?}]}: le scrive tutte,
  nell'ordine dell'elenco (una riga con `id` cambia quella parte e ne tiene le rivelazioni; una parte assente si
  toglie con le sue rivelazioni).
Rivelare una parte a un PG è una riga della visione (`PUT /api/visione`, dato `{tipo: "parte", id}`), da «Rivela a…»
nella scheda dell'oggetto. Il giocatore legge il testo del suo PG nella sua scheda (`oggetti[].descrizione`).
Le tabelle le scrive solo app/oggetto_parti.py.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import oggetto_parti as OP
from .. import risposte as RISP
from ..auth import require_master
from ..db import get_db

router = APIRouter(tags=["oggetti"], dependencies=[Depends(require_master)])


class ParteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: int | None = None
    testo: str = Field(min_length=1, max_length=OP.TESTO_MAX)
    modo: Literal[OP.MODI] = OP.AGGIUNGE  # type: ignore[valid-type]
    abilita_id: int | None = None
    grado_min: int | None = Field(None, ge=1, le=OP.GRADO_MAX)


class PartiIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    parti: list[ParteIn] = Field(max_length=OP.PARTI_MAX)


def _fai(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except OP.ParteNonValida as ex:
        testo = str(ex)
        raise HTTPException(404 if testo.startswith("Oggetto non trovato") else 422, testo) from None


@router.get("/api/catalogo/oggetti/{oggetto_id}/parti", responses=RISP.forma(RISP.PartiDi))
def parti(oggetto_id: int, db: Session = Depends(get_db)):
    return _fai(OP.per_editor, db, oggetto_id)


@router.put("/api/catalogo/oggetti/{oggetto_id}/parti", responses=RISP.forma(RISP.PartiDi))
def imposta(oggetto_id: int, data: PartiIn, db: Session = Depends(get_db)):
    _fai(OP.imposta, db, oggetto_id, [p.model_dump() for p in data.parti])
    db.commit()
    return OP.per_editor(db, oggetto_id)

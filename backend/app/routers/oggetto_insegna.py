"""Che cosa insegna un oggetto, e fino a che grado (D699), e quanto è difficile (D702). Solo Master.

- `GET /api/catalogo/oggetti/{id}/insegna`: le abilità che l'oggetto insegna, ognuna con il suo grado massimo;
- `PUT /api/catalogo/oggetti/{id}/insegna` {insegna: [{abilita_id, grado_max, difficolta?}]}: le scrive tutte.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import oggetto_insegna_editor as OI
from .. import risposte as RISP
from ..auth import require_master
from ..db import get_db

router = APIRouter(tags=["oggetti"], dependencies=[Depends(require_master)])


class RigaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    abilita_id: int
    grado_max: int = Field(ge=1)
    difficolta: float | None = Field(None, gt=0, le=1e6)


class InsegnaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    insegna: list[RigaIn] = Field(max_length=OI.RIGHE_MAX)


def _fai(fn, *args):
    try:
        return fn(*args)
    except OI.InsegnaNonValido as ex:
        testo = str(ex)
        raise HTTPException(404 if testo.startswith("Oggetto non trovato") else 422, testo) from None


@router.get("/api/catalogo/oggetti/{oggetto_id}/insegna", responses=RISP.forma(RISP.InsegnaDi))
def insegna(oggetto_id: int, db: Session = Depends(get_db)):
    return _fai(OI.per_editor, db, oggetto_id)


@router.put("/api/catalogo/oggetti/{oggetto_id}/insegna", responses=RISP.forma(RISP.InsegnaDi))
def imposta(oggetto_id: int, data: InsegnaIn, db: Session = Depends(get_db)):
    _fai(OI.imposta, db, oggetto_id, [(x.abilita_id, x.grado_max, x.difficolta) for x in data.insegna])
    db.commit()
    return OI.per_editor(db, oggetto_id)

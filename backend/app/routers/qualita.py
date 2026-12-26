"""La scala delle qualità di ciò che si crea (D647, D648; app/qualita.py), dal catalogo. Solo Master.

- `GET /api/catalogo/qualita`: {qualita}, archiviate comprese, dalla peggiore alla migliore;
- `POST /api/catalogo/qualita` {nome, descrizione, punti_minimi, moltiplicatore}: un gradino nuovo, in cima;
- `PATCH /api/catalogo/qualita/{id}` {…, archiviata, sposta: -1 | 1}.
Chi scrive riceve la scala intera, con l'`id` della voce.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import qualita as QU
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/catalogo/qualita", tags=["catalogo"], dependencies=[Depends(require_master)])
Numero = Field(None, ge=0, le=QU.NUMERO_MAX, allow_inf_nan=False)


Punti = Field(None, ge=-QU.NUMERO_MAX, le=QU.NUMERO_MAX, allow_inf_nan=False)  # anche sotto zero (D687)


class QualitaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=QU.DESCRIZIONE_MAX)
    punti_minimi: float | None = Punti
    moltiplicatore: float = Field(1, ge=0, le=QU.NUMERO_MAX, allow_inf_nan=False)


class QualitaModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=QU.DESCRIZIONE_MAX)
    punti_minimi: float | None = Punti
    moltiplicatore: float | None = Numero
    archiviata: bool | None = None
    sposta: Literal[-1, 1] | None = None


def _sezione(db: Session, **extra) -> dict:
    return {**extra, "qualita": QU.definizioni(db)}


def _fai(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except QU.QualitaNonValida as ex:
        raise HTTPException(404 if str(ex) == "Qualità non trovata." else 422, str(ex)) from None


@router.get("", responses=RISP.forma(RISP.SezQualita))
def elenco(db: Session = Depends(get_db)):
    return _sezione(db)


@router.post("", status_code=201, responses=RISP.forma(RISP.SezQualita, 201))
def crea(data: QualitaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    v = _fai(QU.crea, db, data.nome, creata_da=user.id,
             **{k: getattr(data, k) for k in data.model_fields_set if k != "nome"})
    db.commit()
    return _sezione(db, id=v.id)


@router.patch("/{qualita_id}", responses=RISP.forma(RISP.SezQualita))
def modifica(qualita_id: int, data: QualitaModifica, db: Session = Depends(get_db)):
    _fai(QU.modifica, db, qualita_id, **{k: getattr(data, k) for k in data.model_fields_set})
    db.commit()
    return _sezione(db, id=qualita_id)

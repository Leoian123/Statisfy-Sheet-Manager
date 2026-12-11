"""Gli elenchi del mondo (D535, app/elenchi.py): ambienti, categorie di bottino, modi di acquisizione, rapporti fra razze.
Solo Master.

- `GET /api/catalogo/elenchi`: {tipi, voci}, ogni elenco nel suo ordine, archiviate comprese;
- `POST /api/catalogo/elenchi` {tipo, nome, descrizione}: una voce nuova, in coda al suo elenco;
- `PATCH /api/catalogo/elenchi/{id}` {nome, descrizione, archiviata, sposta: -1 | 1}.
Chi scrive riceve gli elenchi interi, con l'`id` della voce.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import elenchi as EL
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/catalogo/elenchi", tags=["catalogo"], dependencies=[Depends(require_master)])


class ElencoVoceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal[EL.TIPI]
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=EL.DESCRIZIONE_MAX)


class ElencoVoceModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=EL.DESCRIZIONE_MAX)
    archiviata: bool | None = None
    sposta: Literal[-1, 1] | None = None


def _elenchi(db: Session, **extra) -> dict:
    return {**extra, "tipi": list(EL.TIPI), "voci": EL.voci(db)}


def _fai(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except EL.ElencoNonValido as ex:
        raise HTTPException(404 if str(ex) == "Voce non trovata." else 422, str(ex)) from None


@router.get("", responses=RISP.forma(RISP.Elenchi))
def elenco(db: Session = Depends(get_db)):
    return _elenchi(db)


@router.post("", status_code=201, responses=RISP.forma(RISP.Elenchi, 201))
def crea(data: ElencoVoceIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    v = _fai(EL.crea, db, data.tipo, data.nome, descrizione=data.descrizione, creata_da=user.id)
    db.commit()
    return _elenchi(db, id=v.id)


@router.patch("/{voce_id}", responses=RISP.forma(RISP.Elenchi))
def modifica(voce_id: int, data: ElencoVoceModifica, db: Session = Depends(get_db)):
    _fai(EL.modifica, db, voce_id, **{k: getattr(data, k) for k in data.model_fields_set})
    db.commit()
    return _elenchi(db, id=voce_id)

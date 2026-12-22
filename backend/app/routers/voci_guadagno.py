"""Le voci del guadagno (D610, D632; app/voci_guadagno.py), dal catalogo. Solo Master.

- `GET /api/catalogo/voci-guadagno`: {voci, grandezze}, archiviate comprese, nel loro ordine;
- `POST /api/catalogo/voci-guadagno` {nome, descrizione, pesi | formula, periodo_s}: una voce nuova, in coda;
- `PATCH /api/catalogo/voci-guadagno/{id}` {nome, descrizione, pesi | formula, periodo_s, archiviata, sposta: -1 | 1}.
`pesi` = quanto conta ogni grandezza ({incassato: 1, costo_venduto: -1}); `formula` = l'albero intero, per una formula che
non è una somma di pesi. Chi scrive riceve l'elenco intero, con l'`id` della voce.
Quanto vale una voce per un portatore si legge in `GET /api/economia/guadagno`.
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import risposte as RISP
from .. import voci_guadagno as VG
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/catalogo/voci-guadagno", tags=["catalogo"], dependencies=[Depends(require_master)])


class VoceGuadagnoModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=VG.DESCRIZIONE_MAX)
    pesi: dict[str, float] | None = Field(None, max_length=len(VG.GRANDEZZE))
    formula: Any = None
    periodo_s: int | None = Field(None, ge=1, le=VG.PERIODO_MAX)
    archiviata: bool | None = None
    sposta: Literal[-1, 1] | None = None


class VoceGuadagnoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=VG.DESCRIZIONE_MAX)
    pesi: dict[str, float] | None = Field(None, max_length=len(VG.GRANDEZZE))
    formula: Any = None
    periodo_s: int | None = Field(None, ge=1, le=VG.PERIODO_MAX)


def _sezione(db: Session, **extra) -> dict:
    return {**extra, "voci": VG.definizioni(db),
            "grandezze": [{"chiave": k, "nome": n} for k, n in VG.GRANDEZZE.items()]}


def _fai(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except VG.VoceGuadagnoNonValida as ex:
        raise HTTPException(404 if str(ex) == "Voce non trovata." else 422, str(ex)) from None


@router.get("", responses=RISP.forma(RISP.VociGuadagno))
def elenco(db: Session = Depends(get_db)):
    return _sezione(db)


@router.post("", status_code=201, responses=RISP.forma(RISP.VociGuadagno, 201))
def crea(data: VoceGuadagnoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    v = _fai(VG.crea, db, data.nome, creata_da=user.id,
             **{k: getattr(data, k) for k in data.model_fields_set if k != "nome"})
    db.commit()
    return _sezione(db, id=v.id)


@router.patch("/{voce_id}", responses=RISP.forma(RISP.VociGuadagno))
def modifica(voce_id: int, data: VoceGuadagnoModifica, db: Session = Depends(get_db)):
    _fai(VG.modifica, db, voce_id, **{k: getattr(data, k) for k in data.model_fields_set})
    db.commit()
    return _sezione(db, id=voce_id)

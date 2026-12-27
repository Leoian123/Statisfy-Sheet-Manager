"""I terreni di caccia (D707; app/terreni.py): da dove nascono i mostri di una zona.

- `GET /api/terreni/pg/{char_id}`: i terreni che quel PG conosce, per scegliere dove una routine caccia (il giocatore: un suo
  PG; il Master: ognuno).
Del Master:
- `GET|POST /api/terreni`, `PATCH|DELETE /api/terreni/{id}`: nome, descrizione, posizione, che cosa ci nasce. Uno in cui una
  routine caccia non si elimina (409).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import accesso, rotte
from .. import risposte as RISP
from .. import terreni as T
from ..auth import current_user, require_master
from ..db import get_db
from ..errors import inviati
from ..models import User

pubblico = APIRouter(prefix="/api/terreni", tags=["terreni"])
router = APIRouter(prefix="/api/terreni", tags=["terreni"], dependencies=[Depends(require_master)])


class BrancoIn(BaseModel):
    """Con chi si presenta la specie (D710): un'altra specie del terreno, o altri della stessa."""
    model_config = ConfigDict(extra="forbid")
    specie_id: int
    da: int = Field(ge=0, le=T.BRANCO_MAX)
    a: int = Field(ge=1, le=T.BRANCO_MAX)


class SpecieIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    specie_id: int
    livello_da: int = Field(ge=1, le=T.LIVELLO_MAX)
    livello_a: int = Field(ge=1, le=T.LIVELLO_MAX)
    ogni_s: int = Field(ge=1, le=T.OGNI_MAX)
    branco: list[BrancoIn] = Field(default_factory=list, max_length=T.SPECIE_MAX)


class PuntoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    piano_id: int
    x: float
    y: float


class TerrenoModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=T.NOME_MAX)
    descrizione: str | None = Field(None, max_length=T.TESTO_MAX)
    posizione: PuntoIn | None = None
    specie: list[SpecieIn] | None = Field(None, max_length=T.SPECIE_MAX)


class TerrenoIn(TerrenoModifica):
    nome: str = Field(min_length=1, max_length=T.NOME_MAX)


def _fai(fn, *args, **kw):
    return rotte.fai(T.TerrenoNonValido, fn, *args, conflitti=T.InUso, **kw)


def _campi(data: BaseModel) -> dict:
    """I campi inviati; `nome` e `specie` vuoti non cambiano nulla, una posizione vuota lo toglie dalla mappa."""
    dati = data.model_dump()
    return {k: dati[k] for k in inviati(data) if dati[k] is not None or k == "posizione"}


@pubblico.get("/pg/{char_id}", responses=RISP.forma(list[RISP.TerrenoCaccia]))
def del_pg(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    pg = accesso.pg_visibile(db, user, char_id) if user.role == "master" else accesso.mio_pg(db, user, char_id)
    return [T.api(db, t, pg) for t in T.conosciuti(db, pg)]


@router.get("", responses=RISP.forma(list[RISP.TerrenoCaccia]))
def elenco(db: Session = Depends(get_db)):
    return [T.api(db, t) for t in T.tutti(db)]


@router.post("", status_code=201, responses=RISP.forma(RISP.TerrenoCaccia, 201))
def crea(data: TerrenoIn, db: Session = Depends(get_db)):
    t = _fai(T.scrivi, db, None, _campi(data))
    db.commit()
    return T.api(db, t)


@router.patch("/{tid}", responses=RISP.forma(RISP.TerrenoCaccia))
def modifica(tid: int, data: TerrenoModifica, db: Session = Depends(get_db)):
    t = _fai(T.scrivi, db, _fai(T.terreno, db, tid), _campi(data))
    db.commit()
    return T.api(db, t)


@router.delete("/{tid}", status_code=204)
def elimina(tid: int, db: Session = Depends(get_db)):
    _fai(T.elimina, db, _fai(T.terreno, db, tid))
    db.commit()

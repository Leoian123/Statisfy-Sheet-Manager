"""La reputazione (D333–D336): di un PG verso un PNG, un dio o un'organizzazione, per id.

Il Master:
- `GET /api/reputazione/scale`, `POST /api/reputazione/scale`, `PATCH /api/reputazione/scale/{id}`: le scale per tipo
  di bersaglio, con la portata e le fasce (D334);
- `POST /api/reputazione/pg/{char_id}` {bersaglio: {tipo, id}, delta | valore, motivo}: la rettifica (D335), che
  resta nella storia; `DELETE /api/reputazione/pg/{char_id}/{id}?motivo=`: toglie una riga;
  `GET /api/reputazione/pg/{char_id}/storia`: la storia dei cambi;
- `GET /api/reputazione/inneschi` (con gli avvisi), `POST /api/reputazione/inneschi`,
  `PATCH /api/reputazione/inneschi/{id}`, `POST /api/reputazione/inneschi/{id}/registra`.
Il giocatore (e il Master): `GET /api/reputazione/pg/{char_id}`: le reputazioni del suo PG, con la fascia e il numero
(D336). Il bersaglio `tipo` è `npc`, `dio` o `organizzazione` («regno» e «gruppo» valgono «organizzazione»).
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import reputazione as RP
from .. import tempo
from ..accesso import pg_visibile
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, InnescoReputazione, User

router = APIRouter(prefix="/api/reputazione", tags=["reputazione"])
master = [Depends(require_master)]
TipoBersaglio = Literal["npc", "dio", "organizzazione", "regno", "gruppo"]


class BersaglioIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: TipoBersaglio
    id: int


class FasciaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=40)
    da: int = Field(ge=-RP.VALORE_MAX, le=RP.VALORE_MAX)


class ScalaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=120)
    bersaglio: Literal["png", "dio", "organizzazione"]
    tipo_organizzazione_id: int | None = None
    portata: int = Field(ge=1, le=RP.VALORE_MAX)
    fasce: list[FasciaIn] = Field(min_length=1, max_length=30)


class ScalaModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    portata: int | None = Field(None, ge=1, le=RP.VALORE_MAX)
    fasce: list[FasciaIn] | None = Field(None, min_length=1, max_length=30)


class RettificaIn(BaseModel):
    """`delta` (di quanto cambia) oppure `valore` (il valore nuovo): uno solo."""
    model_config = ConfigDict(extra="forbid")
    bersaglio: BersaglioIn
    delta: int | None = Field(None, ge=-RP.VALORE_MAX, le=RP.VALORE_MAX)
    valore: int | None = Field(None, ge=-RP.VALORE_MAX, le=RP.VALORE_MAX)
    motivo: str = Field("", max_length=RP.MOTIVO_MAX)


class InnescoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    bersaglio: BersaglioIn
    delta: int = Field(ge=-RP.VALORE_MAX, le=RP.VALORE_MAX)
    prossima_ora: int = Field(ge=0)
    ogni_s: int | None = Field(None, ge=1)
    testo: str = Field("", max_length=RP.MOTIVO_MAX)


class InnescoModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    delta: int | None = Field(None, ge=-RP.VALORE_MAX, le=RP.VALORE_MAX)
    prossima_ora: int | None = Field(None, ge=0)
    ogni_s: int | None = Field(None, ge=1)
    testo: str | None = Field(None, max_length=RP.MOTIVO_MAX)
    attivo: bool | None = None


def _fai(db: Session, fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except RP.ReputazioneNonValida as e:
        db.rollback()
        msg = str(e)
        raise HTTPException(404 if "non trovat" in msg else 422, msg) from None


def _pg(db: Session, char_id: int) -> Character:
    c = db.get(Character, char_id)
    if c is None:
        raise HTTPException(404, "Personaggio non trovato.")
    return c


# ---------------------------------------------------------------- le scale

@router.get("/scale", dependencies=master)
def scale(db: Session = Depends(get_db)):
    return [RP.scala_api(db, s) for s in RP.scale(db)]


@router.post("/scale", status_code=201, dependencies=master)
def crea_scala(data: ScalaIn, db: Session = Depends(get_db)):
    s = _fai(db, RP.crea_scala, db, data.nome, data.bersaglio, data.portata, [f.model_dump() for f in data.fasce],
             tipo_organizzazione_id=data.tipo_organizzazione_id)
    db.commit()
    return RP.scala_api(db, s)


@router.patch("/scale/{sid}", dependencies=master)
def modifica_scala(sid: int, data: ScalaModifica, db: Session = Depends(get_db)):
    s = _fai(db, RP.modifica_scala, db, sid, portata=data.portata,
             righe=[f.model_dump() for f in data.fasce] if data.fasce is not None else None)
    db.commit()
    return RP.scala_api(db, s)


# ---------------------------------------------------------------- le reputazioni di un PG

@router.get("/pg/{char_id}")
def del_pg(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D336: le reputazioni del PG, con la fascia e il numero, per il suo giocatore e per il Master."""
    return RP.per_scheda(db, pg_visibile(db, user, char_id))


@router.post("/pg/{char_id}", dependencies=master)
def rettifica(char_id: int, data: RettificaIn, db: Session = Depends(get_db)):
    c = _pg(db, char_id)
    riga = _fai(db, RP.cambia, db, c, data.bersaglio.tipo, data.bersaglio.id, delta=data.delta, valore=data.valore,
                motivo=data.motivo, origine="master")
    db.commit()
    return {"riga": riga, "reputazione": RP.per_scheda(db, c)}


@router.delete("/pg/{char_id}/{rid}", dependencies=master)
def togli(char_id: int, rid: int, motivo: str = "", db: Session = Depends(get_db)):
    c = _pg(db, char_id)
    _fai(db, RP.togli, db, c, rid, motivo)
    db.commit()
    return {"reputazione": RP.per_scheda(db, c)}


@router.get("/pg/{char_id}/storia", dependencies=master)
def storia(char_id: int, db: Session = Depends(get_db)):
    return RP.storia(db, _pg(db, char_id))


# ---------------------------------------------------------------- gli inneschi

def _innesco(db: Session, iid: int) -> InnescoReputazione:
    i = db.get(InnescoReputazione, iid)
    if i is None:
        raise HTTPException(404, "Innesco non trovato.")
    return i


@router.get("/inneschi", dependencies=master)
def inneschi(db: Session = Depends(get_db)):
    adesso = tempo.ora_di_gioco(db)
    tutti = db.scalars(select(InnescoReputazione).order_by(InnescoReputazione.prossima_ora, InnescoReputazione.id))
    return {"ora_gioco": adesso, "inneschi": [RP.innesco_api(db, i, adesso) for i in tutti],
            "avvisi": RP.avvisi(db, adesso)}


@router.post("/inneschi", status_code=201, dependencies=master)
def crea_innesco(data: InnescoIn, db: Session = Depends(get_db)):
    i = _fai(db, RP.crea_innesco, db, _pg(db, data.pg_id), data.bersaglio.tipo, data.bersaglio.id, delta=data.delta,
             prossima_ora=data.prossima_ora, ogni_s=data.ogni_s, testo=data.testo)
    db.commit()
    return RP.innesco_api(db, i, tempo.ora_di_gioco(db))


@router.patch("/inneschi/{iid}", dependencies=master)
def modifica_innesco(iid: int, data: InnescoModifica, db: Session = Depends(get_db)):
    i = _innesco(db, iid)
    campi = data.model_dump(exclude_unset=True)
    if campi.get("delta") == 0:
        raise HTTPException(422, "Un innesco cambia la reputazione di un intero diverso da zero.")
    for k, v in campi.items():
        if k == "testo":
            v = " ".join((v or "").split())
        if v is not None or k == "ogni_s":
            setattr(i, k, v)
    db.commit()
    return RP.innesco_api(db, i, tempo.ora_di_gioco(db))


@router.post("/inneschi/{iid}/registra", dependencies=master)
def registra(iid: int, db: Session = Depends(get_db)):
    i = _innesco(db, iid)
    riga = _fai(db, RP.registra, db, i, tempo.ora_di_gioco(db))
    db.commit()
    return {"riga": riga, "innesco": RP.innesco_api(db, i, tempo.ora_di_gioco(db))}

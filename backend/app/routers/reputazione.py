"""La reputazione (D333–D336): di un PG verso un PNG, un dio o un'organizzazione, per id.

Il Master:
- `GET /api/reputazione/scale`, `POST /api/reputazione/scale`, `PATCH /api/reputazione/scale/{id}`: le scale per tipo
  di bersaglio, con la portata e le fasce (D334);
- `POST /api/reputazione/pg/{char_id}` {bersaglio: {tipo, id}, delta | valore, motivo}: la rettifica (D335), che
  resta nella storia; `DELETE /api/reputazione/pg/{char_id}/{id}?motivo=`: toglie una riga;
  `GET /api/reputazione/pg/{char_id}/storia`: la storia dei cambi;
- gli inneschi di reputazione sono gli inneschi unici (D358) con l'azione «reputazione»: `/api/inneschi`
  (routers/inneschi.py), la vista della reputazione li filtra (`?azione=reputazione`).
Il giocatore (e il Master): `GET /api/reputazione/pg/{char_id}`: le reputazioni del suo PG, con la fascia e il numero
(D336). Il bersaglio `tipo` è `npc`, `dio` o `organizzazione` («regno» e «gruppo» valgono «organizzazione»).
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import regni as RG
from .. import reputazione as RP
from .. import risposte as RISP
from ..accesso import pg_visibile
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, User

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

@router.get("/scale", dependencies=master, responses=RISP.forma(list[RISP.Scala]))
def scale(db: Session = Depends(get_db)):
    return [RP.scala_api(db, s) for s in RP.scale(db)]


@router.post("/scale", status_code=201, dependencies=master, responses=RISP.forma(RISP.Scala, 201))
def crea_scala(data: ScalaIn, db: Session = Depends(get_db)):
    s = _fai(db, RP.crea_scala, db, data.nome, data.bersaglio, data.portata, [f.model_dump() for f in data.fasce],
             tipo_organizzazione_id=data.tipo_organizzazione_id)
    db.commit()
    return RP.scala_api(db, s)


@router.patch("/scale/{sid}", dependencies=master, responses=RISP.forma(RISP.Scala))
def modifica_scala(sid: int, data: ScalaModifica, db: Session = Depends(get_db)):
    s = _fai(db, RP.modifica_scala, db, sid, portata=data.portata,
             righe=[f.model_dump() for f in data.fasce] if data.fasce is not None else None)
    db.commit()
    return RP.scala_api(db, s)


# ---------------------------------------------------------------- le reputazioni di un PG

@router.get("/pg/{char_id}", responses=RISP.forma(list[RISP.RigaReputazione]))
def del_pg(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D336: le reputazioni del PG, con la fascia e il numero, per il suo giocatore e per il Master. D489: verso un
    regno nascosto che il PG non conosce il bersaglio è «????» (il Master vede tutto)."""
    pg = pg_visibile(db, user, char_id)
    out = RG.maschera(RP.per_scheda(db, pg), RG.ignoti_a(db, [pg], master=user.role == "master"))
    if user.role == "master":
        return out
    from .. import png_nomi  # D511: un PNG con il nome che il PG conosce, anche nel «target»
    return png_nomi.Nomi(db, pg).maschera(out, testi=png_nomi.citati(out))


@router.post("/pg/{char_id}", dependencies=master, responses=RISP.forma(RISP.ReputazionePgNuovoEsito))
def rettifica(char_id: int, data: RettificaIn, db: Session = Depends(get_db)):
    c = _pg(db, char_id)
    riga = _fai(db, RP.cambia, db, c, data.bersaglio.tipo, data.bersaglio.id, delta=data.delta, valore=data.valore,
                motivo=data.motivo, origine="master")
    db.commit()
    return {"riga": riga, "reputazione": RP.per_scheda(db, c)}


@router.delete("/pg/{char_id}/{rid}", dependencies=master, responses=RISP.forma(RISP.ReputazionePgToltoEsito))
def togli(char_id: int, rid: int, motivo: str = "", db: Session = Depends(get_db)):
    c = _pg(db, char_id)
    _fai(db, RP.togli, db, c, rid, motivo)
    db.commit()
    return {"reputazione": RP.per_scheda(db, c)}


@router.get("/pg/{char_id}/storia", dependencies=master, responses=RISP.forma(list[RISP.EventoReputazione]))
def storia(char_id: int, db: Session = Depends(get_db)):
    return RP.storia(db, _pg(db, char_id))

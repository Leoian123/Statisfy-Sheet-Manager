"""Le strade (D510; app/viaggi.py): mezzi di viaggio e distanze fra possedimenti. Solo il Master.

- `GET /api/viaggi/mezzi`; `POST /api/viaggi/mezzi` {nome}; `PATCH /api/viaggi/mezzi/{id}` {nome};
  `DELETE /api/viaggi/mezzi/{id}` (409 se una distanza lo usa);
- `GET /api/viaggi/distanze?possedimento_id=` (tutte, o quelle che toccano il possedimento, con le ore del ritorno);
  `PUT /api/viaggi/distanze` {da_id, a_id, mezzo_id, ore, nota?} scrive o riscrive la riga in quel verso;
  `DELETE /api/viaggi/distanze/{id}`;
- `GET /api/viaggi/proposta?da_id=&a_id=&mezzo_id=`: le ore che «Il tempo passa» propone per il viaggio (vuote se la
  distanza non è scritta). Solo una proposta.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import rotte
from .. import viaggi as V
from .. import risposte as RISP
from ..auth import require_master
from ..db import get_db

router = APIRouter(prefix="/api/viaggi", tags=["viaggi"], dependencies=[Depends(require_master)])


def _fai(fn, *args, **kw):
    return rotte.fai(V.ViaggioNonValido, fn, *args, conflitti=V.Conflitto, **kw)


class MezzoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=V.NOME_MAX)


class DistanzaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    da_id: int
    a_id: int
    mezzo_id: int
    ore: float = Field(gt=0, le=V.ORE_MAX)
    nota: str = Field("", max_length=V.NOTA_MAX)


@router.get("/mezzi", responses=RISP.forma(list[RISP.Mezzo]))
def mezzi(db: Session = Depends(get_db)):
    return V.mezzi(db)


@router.post("/mezzi", status_code=201, responses=RISP.forma(RISP.Mezzo, 201))
def crea_mezzo(data: MezzoIn, db: Session = Depends(get_db)):
    m = _fai(V.crea_mezzo, db, data.nome)
    db.commit()
    return {"id": m.id, "nome": m.nome}


@router.patch("/mezzi/{mid}", responses=RISP.forma(RISP.Mezzo))
def rinomina_mezzo(mid: int, data: MezzoIn, db: Session = Depends(get_db)):
    m = _fai(V.rinomina_mezzo, db, mid, data.nome)
    db.commit()
    return {"id": m.id, "nome": m.nome}


@router.delete("/mezzi/{mid}", status_code=204)
def elimina_mezzo(mid: int, db: Session = Depends(get_db)):
    _fai(V.elimina_mezzo, db, mid)
    db.commit()


@router.get("/distanze", responses=RISP.forma(list[RISP.Distanza]))
def distanze(possedimento_id: int | None = None, db: Session = Depends(get_db)):
    return _fai(V.distanze, db, possedimento_id)


@router.put("/distanze", responses=RISP.forma(RISP.Distanza))
def scrivi(data: DistanzaIn, db: Session = Depends(get_db)):
    d = _fai(V.scrivi, db, data.da_id, data.a_id, data.mezzo_id, data.ore, data.nota)
    db.commit()
    return next(x for x in V.distanze(db) if x["id"] == d.id)


@router.delete("/distanze/{did}", status_code=204)
def elimina(did: int, db: Session = Depends(get_db)):
    _fai(V.elimina, db, did)
    db.commit()


@router.get("/proposta", responses=RISP.forma(RISP.PropostaViaggio))
def proposta(da_id: int, a_id: int, mezzo_id: int, db: Session = Depends(get_db)):
    return _fai(V.proposta, db, da_id, a_id, mezzo_id)

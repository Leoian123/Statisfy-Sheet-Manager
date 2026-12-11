"""Gli avvisi per le combinazioni poco adatte (D490): tutte le rotte passano da app/avvisi_combinazione.py. Sono anche
il contratto per il modello linguistico che verrà (D14, D490): tutto ciò che il Master fa qui si fa con queste rotte.

Per tutti:
- `GET /api/avvisi-combinazione/creazione?classe_id=&regno_id=&voci=`: gli avvisi che valgono per le scelte fatte creando
  un PG (`[{id, testo, classe, regno}]`). Non vietano nulla. Un id che non c'è non coincide con nessun avviso (nessun
  errore); al giocatore un regno nascosto (D489) vale come non scelto, così la risposta non dice che esiste.

Del Master:
- `GET /api/avvisi-combinazione?classe_id=&regno_id=`: {avvisi, voci, classi, regni}: gli avvisi (filtrabili per la voce
  che indicano) e le classi e i regni fra cui scegliere;
- `POST /api/avvisi-combinazione` {voci: [uno o due id] oppure classe_id e regno_id, testo} (D526): 201 con l'avviso;
- `PATCH /api/avvisi-combinazione/{id}` (i campi inviati; un id null = qualunque): l'avviso;
- `DELETE /api/avvisi-combinazione/{id}`: 204.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import avvisi_combinazione as AV
from .. import rotte
from .. import risposte as RISP
from ..accesso import per_id
from ..auth import current_user, require_master
from ..db import get_db
from ..errors import inviati
from ..models import Regno, User

P = "/api/avvisi-combinazione"
pubblico = APIRouter(prefix=P, tags=["avvisi-combinazione"])
router = APIRouter(prefix=P, tags=["avvisi-combinazione"], dependencies=[Depends(require_master)])


def _fai(fn, *args, **kw):
    return rotte.fai(AV.AvvisoNonValido, fn, *args, **kw)


class AvvisoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    voci: list[int] | None = Field(None, max_length=2)
    classe_id: int | None = None
    regno_id: int | None = None
    testo: str = Field(min_length=1, max_length=AV.TESTO_MAX)


class AvvisoModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    voci: list[int] | None = Field(None, max_length=2)
    classe_id: int | None = None
    regno_id: int | None = None
    testo: str | None = Field(None, min_length=1, max_length=AV.TESTO_MAX)


@pubblico.get("/creazione", responses=RISP.forma(list[RISP.AvvisoCombinazione]))
def per_creazione(classe_id: int | None = None, regno_id: int | None = None, voci: list[int] = Query(default=[]), user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    scelte = [classe_id, regno_id, *voci]
    if user.role != "master":
        scelte = [i for i in scelte if i is not None
                  and ((r := per_id(db, Regno, i)) is None or r.accesso != "nascosto")]
    return AV.per_creazione(db, scelte)


@router.get("", responses=RISP.forma(RISP.AvvisiMaster))
def elenco(classe_id: int | None = None, regno_id: int | None = None, db: Session = Depends(get_db)):
    return {"avvisi": AV.elenco(db, classe_id=classe_id, regno_id=regno_id), **AV.opzioni(db)}


@router.post("", status_code=201, responses=RISP.forma(RISP.AvvisoMaster, 201))
def crea(data: AvvisoIn, db: Session = Depends(get_db)):
    a = _fai(AV.crea, db, testo=data.testo, voci=data.voci, classe_id=data.classe_id, regno_id=data.regno_id)
    db.commit()
    return AV.api(db, a)


@router.patch("/{aid}", responses=RISP.forma(RISP.AvvisoMaster))
def modifica(aid: int, data: AvvisoModifica, db: Session = Depends(get_db)):
    campi = inviati(data)
    if "testo" in campi and campi["testo"] is None:
        campi["testo"] = ""  # il testo non si svuota: lo dice il servizio
    a = _fai(AV.modifica, db, aid, **campi)
    db.commit()
    return AV.api(db, a)


@router.delete("/{aid}", status_code=204)
def togli(aid: int, db: Session = Depends(get_db)):
    _fai(AV.togli, db, aid)
    db.commit()
    return Response(status_code=204)

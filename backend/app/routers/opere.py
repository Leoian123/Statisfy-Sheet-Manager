"""Le opere: gli oggetti creati da qualcuno (D682; app/opere.py). Solo Master.

- `GET /api/catalogo/opere`: {opere, qualita}: le opere come le definizioni degli oggetti, con `opera` in più;
- `POST /api/catalogo/opere` {base_id, nome, …}: un'opera nuova copiata da un oggetto, con i numeri indicati al posto dei
  suoi; con `portatore` gliene dà subito una copia;
- `PATCH /api/catalogo/opere/{id}` {promesse, fatta_da}: le promesse e chi l'ha fatta. Nome, numeri, statistiche e abilità
  si cambiano dalle rotte di ogni oggetto (`/api/catalogo/oggetti/{id}` e `…/comportamenti`);
- `POST /api/oggetti/istanze/{id}/rielabora` {nome, …}: quella copia sola diventa un'opera nuova (D651).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .. import oggetti, opere, qualita, registro
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User
from .oggetti import Corpo, Numero, PortatoreIn, RequisitoIn, Testo, _definizione, _fai, _istanze, _portatore

router = APIRouter(tags=["oggetti"], dependencies=[Depends(require_master)])


class PromessaIn(Corpo):
    """Una promessa: `qualita_id` = com'è riuscita, prima del difetto (D665); `difetto_id` = una passiva (D647)."""
    promessa: str = Field(min_length=1, max_length=opere.PROMESSA_MAX)
    qualita_id: int
    potenza: float | None = Field(None, ge=0, le=opere.POTENZA_MAX, allow_inf_nan=False)
    difetto_id: int | None = None


Promesse = Field(None, max_length=opere.PROMESSE_MAX)


class CambiaIn(Corpo):
    """Ciò che cambia rispetto all'oggetto di partenza (D684). Un campo non indicato resta com'è; uno vuoto si svuota."""
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Testo
    danno_base: float | None = Numero
    durabilita_max: int | None = Field(None, ge=1, le=oggetti.NUMERO_MAX)
    requisiti: list[RequisitoIn] | None = Field(None, max_length=50)
    livello_richiesto: int | None = Field(None, ge=1, le=9999)
    valore: float | None = Numero
    rarita: int | str | None = None
    promesse: list[PromessaIn] | None = Promesse
    fatta_da: PortatoreIn | None = None


class OperaIn(CambiaIn):
    base_id: int
    portatore: PortatoreIn | None = None  # a chi darne subito una copia


class OperaModifica(Corpo):
    promesse: list[PromessaIn] | None = Promesse
    fatta_da: PortatoreIn | None = None


_FUORI = {"nome", "descrizione", "promesse", "fatta_da", "base_id", "portatore"}


def _sezione(db: Session, **extra) -> dict:
    return {**extra, "opere": opere.elenco(db), "qualita": qualita.definizioni(db)}


def _argomenti(db: Session, data: BaseModel) -> dict:
    """Ciò che la richiesta indica, come lo vogliono `opere.crea`, `modifica` e `rielabora`."""
    detti = data.model_fields_set
    out: dict = {k: getattr(data, k) for k in ("nome", "descrizione") if k in detti}
    if "promesse" in detti:
        out["promesse"] = [p.model_dump() for p in data.promesse or []]
    if "fatta_da" in detti:
        out["fatta_da"] = None if data.fatta_da is None else _portatore(db, data.fatta_da)
    return out


def _numeri(data: CambiaIn) -> dict:
    return _definizione({k: getattr(data, k) for k in data.model_fields_set - _FUORI})


@router.get("/api/catalogo/opere", responses=RISP.forma(RISP.SezOpere))
def elenco(db: Session = Depends(get_db)):
    return _sezione(db)


@router.post("/api/catalogo/opere", status_code=201, responses=RISP.forma(RISP.SezOpere, 201))
def crea(data: OperaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    note: list[str] = []
    chi = _portatore(db, data.portatore) if data.portatore is not None else None
    o = _fai(opere.crea, db, data.base_id, creata_da=user.id, note=note, campi=_numeri(data), **_argomenti(db, data))
    if chi is not None:
        _fai(oggetti.dai, db, chi, o.voce_id, 1, note=note, causa=registro.Causa("master", autore_id=user.id))
    db.commit()
    return _sezione(db, id=o.voce_id, note=note)


@router.patch("/api/catalogo/opere/{oggetto_id}", responses=RISP.forma(RISP.SezOpere))
def modifica(oggetto_id: int, data: OperaModifica, db: Session = Depends(get_db)):
    note = _fai(opere.modifica, db, oggetto_id, **_argomenti(db, data))
    db.commit()
    return _sezione(db, id=oggetto_id, note=note)


@router.post("/api/oggetti/istanze/{istanza_id}/rielabora", responses=RISP.forma(RISP.OggettiIstanzeRielaboraEsito))
def rielabora(istanza_id: int, data: CambiaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    chi = oggetti.portatore_di(db, _fai(oggetti.istanza_esistente, db, istanza_id))
    note: list[str] = []
    ist = _fai(opere.rielabora, db, istanza_id, creata_da=user.id, note=note, campi=_numeri(data),
               **_argomenti(db, data))
    db.commit()
    return {"id": ist.id, "oggetto_id": ist.oggetto_id, "a": _istanze(db, chi), "note": note}

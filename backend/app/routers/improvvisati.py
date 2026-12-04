"""Gli incantesimi improvvisati (D401–D405; app/improvvisati.py).

Il lancio passa dallo scontro (`POST /api/scontri/{id}/anteprima` e `/azione` con `improvvisato`) e dal gesto
(`POST /api/gesto` con `improvvisato`): chiunque ne vede la stima, lo applica il Master (il livello richiesto lo
giudica lui). Qui il resto:
- `POST /api/improvvisati/bozza` {pg_id, fonti, visti}: la fusione di incantesimi conosciuti e l'imitazione di visti
  (D402, D403), una bozza da usare come improvvisato o da proporre. Non scrive nulla.
- `GET /api/improvvisati/visti?pg_id=`: ciò che il PG ha visto lanciare (D403).
- `POST /api/improvvisati/proposta` {pg_id, definizione, motivazione}: la bozza proposta come incantesimo permanente
  (la richiesta `incantesimo`, origine Pratica; stesso nome e altra idea → variante collegata, D405).
- `GET /api/improvvisati/pg/{pg_id}`: gli usi improvvisati del PG, i suoi grimori con gli slot (D404), le sfere e
  gli incantesimi che conosce (per comporre e fondere).
- `POST /api/improvvisati/usi/{uid}/consolida` {modo: pratica|grimorio, oggetto_istanza_id, motivazione}: consolidare
  un uso improvvisato con la pratica (una richiesta) o subito in uno slot libero di un grimorio (D404).
Il giocatore vede e fa tutto questo solo per i suoi PG.
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import decisioni
from .. import improvvisati as IMP
from .. import richieste_abilita as RA
from .. import uso as USO
from ..auth import current_user
from ..db import get_db
from ..models import Character, User
from .journal import _clean_text
from .tickets import _CREATE_LOCK, _chars, _names, _out, check_limits

router = APIRouter(prefix="/api/improvvisati", tags=["improvvisati"])


class BozzaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    fonti: list[int] = Field(default_factory=list, max_length=IMP.MAX_FONTI)
    visti: list[int] = Field(default_factory=list, max_length=IMP.MAX_FONTI)


class PropostaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    definizione: dict[str, Any]
    motivazione: str = Field("", max_length=2000)


class ConsolidaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    modo: Literal["pratica", "grimorio"]
    oggetto_istanza_id: int | None = None
    motivazione: str = Field("", max_length=2000)


def _pg(db: Session, user: User, pg_id: int) -> Character:
    pg = db.get(Character, pg_id)
    if pg is None or (user.role != "master" and pg.owner_id != user.id):
        raise HTTPException(404, "Personaggio non trovato.")
    return pg


def _fai(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except (IMP.NonPermesso, RA.NonPermesso):
        raise HTTPException(404, "Non trovato.") from None
    except (IMP.ImprovvisatoNonValido, decisioni.DecisioneNonValida) as ex:
        raise HTTPException(422, str(ex)) from None


@router.post("/bozza")
def bozza(data: BozzaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _fai(IMP.bozza, db, _pg(db, user, data.pg_id), data.fonti, data.visti)


@router.get("/visti")
def visti(pg_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"visti": IMP.visti_di(db, _pg(db, user, pg_id))}


@router.get("/pg/{pg_id}")
def del_pg(pg_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    pg = _pg(db, user, pg_id)
    return {"usi": USO.improvvisati_di(db, pg), "grimori": IMP.grimori_di(db, pg), **IMP.scelte_di(db, pg)}


@router.post("/proposta", status_code=201)
def proposta(data: PropostaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    with _CREATE_LOCK:
        check_limits(db, user)
        _pg(db, user, data.pg_id)
        t = _fai(IMP.proponi, db, user, data.pg_id, data.definizione, _clean_text(data.motivazione).strip())
        db.commit()
        return _out(t, _names(db), _chars(db), user)


@router.post("/usi/{uid}/consolida")
def consolida(uid: int, data: ConsolidaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if data.modo == "pratica":
        with _CREATE_LOCK:
            check_limits(db, user)
            t = _fai(IMP.consolida_con_pratica, db, user, uid, _clean_text(data.motivazione).strip())
            db.commit()
            return {"richiesta": _out(t, _names(db), _chars(db), user)}
    if data.oggetto_istanza_id is None:
        raise HTTPException(422, "Scegli il grimorio in cui scriverlo.")
    out = _fai(IMP.scrivi, db, user, uid, data.oggetto_istanza_id)
    db.commit()
    return {"grimorio": out}

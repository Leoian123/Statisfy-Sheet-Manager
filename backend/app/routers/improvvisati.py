"""Gli incantesimi improvvisati (D401–D405; app/improvvisati.py).

Il lancio passa dallo scontro (`POST /api/scontri/{id}/anteprima` e `/azione` con `improvvisato`) e dal gesto
(`POST /api/gesto` con `improvvisato`): chiunque ne vede la stima, lo applica il Master (il livello richiesto lo
giudica lui). Qui il resto:
- `POST /api/improvvisati/bozza` {pg_id, fonti, visti, scelte}: la fusione di incantesimi conosciuti e l'imitazione di
  visti (D402, D403, D446): le parti componibili con le loro opzioni, e da quale fonte prendere ognuna. Non scrive nulla.
- `GET /api/improvvisati/visti?pg_id=`: ciò che il PG ha visto lanciare (D403).
- `POST /api/improvvisati/proposta` {pg_id, definizione, motivazione}: la bozza proposta come incantesimo permanente
  (la richiesta `incantesimo`, origine Pratica; stesso nome e altra idea → variante collegata, D405).
- `GET /api/improvvisati/pg/{pg_id}`: gli usi improvvisati del PG, i suoi grimori con gli slot (D404), le sfere e
  gli incantesimi che conosce (per comporre e fondere).
- `POST /api/improvvisati/grimorio` {pg_id, oggetto_istanza_id, descrizione, nome?, motivazione?}: il grimorio
  insegna a creare un incantesimo (D447): le parole del giocatore diventano una richiesta che il Master contestualizza.
- `POST /api/improvvisati/usi/{uid}/consolida` {modo: pratica|grimorio, oggetto_istanza_id, motivazione}: consolidare
  un uso improvvisato con la pratica o in uno slot libero di un grimorio: tutte e due sono una richiesta (D404, D447).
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
from .. import risposte as RISP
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
    # D446: da quale fonte prendere ogni parte (l'indice della fonte, o «tutte» dove la parte si unisce)
    scelte: dict[str, int | Literal["tutte"]] = Field(default_factory=dict)


class PropostaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    definizione: dict[str, Any]
    motivazione: str = Field("", max_length=2000)


class GrimorioIn(BaseModel):
    """D447: le parole del giocatore e la copia del grimorio; il nome è facoltativo (lo sceglie il Master)."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    oggetto_istanza_id: int
    descrizione: str = Field(min_length=3, max_length=4000)
    nome: str = Field("", max_length=120)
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


@router.post("/bozza", responses=RISP.forma(RISP.BozzaImprovvisata))
def bozza(data: BozzaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _fai(IMP.bozza, db, _pg(db, user, data.pg_id), data.fonti, data.visti, data.scelte)


@router.get("/visti", responses=RISP.forma(RISP.ImprovvisatiVistiEsito))
def visti(pg_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"visti": IMP.visti_di(db, _pg(db, user, pg_id))}


@router.get("/pg/{pg_id}", responses=RISP.forma(RISP.ImprovvisatiPg))
def del_pg(pg_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    pg = _pg(db, user, pg_id)
    return {"usi": USO.improvvisati_di(db, pg), "grimori": IMP.grimori_di(db, pg), **IMP.scelte_di(db, pg)}


@router.post("/proposta", status_code=201, responses=RISP.forma(RISP.Ticket, 201))
def proposta(data: PropostaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    with _CREATE_LOCK:
        check_limits(db, user)
        _pg(db, user, data.pg_id)
        t = _fai(IMP.proponi, db, user, data.pg_id, data.definizione, _clean_text(data.motivazione).strip())
        db.commit()
        return _out(t, _names(db), _chars(db), user)


@router.post("/grimorio", status_code=201, responses=RISP.forma(RISP.Ticket, 201))
def grimorio(data: GrimorioIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D447: il grimorio insegna a creare un incantesimo: le parole del giocatore diventano una richiesta, che il
    Master contestualizza (sfere, meccanica, livello) e accetta."""
    with _CREATE_LOCK:
        check_limits(db, user)
        _pg(db, user, data.pg_id)
        t = _fai(IMP.proponi_dal_grimorio, db, user, data.pg_id, data.oggetto_istanza_id,
                 _clean_text(data.descrizione), _clean_text(data.nome), _clean_text(data.motivazione).strip())
        db.commit()
        return _out(t, _names(db), _chars(db), user)


@router.post("/usi/{uid}/consolida", responses=RISP.forma(RISP.ImprovvisatiUsiConsolidaNuovoEsito))
def consolida(uid: int, data: ConsolidaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D404, D447: con la pratica o nel grimorio, sempre una richiesta al Master (il grimorio tiene lo slot)."""
    if data.modo == "grimorio" and data.oggetto_istanza_id is None:
        raise HTTPException(422, "Scegli il grimorio in cui scriverlo.")
    with _CREATE_LOCK:
        check_limits(db, user)
        mot = _clean_text(data.motivazione).strip()
        t = (_fai(IMP.consolida_con_pratica, db, user, uid, mot) if data.modo == "pratica"
             else _fai(IMP.scrivi, db, user, uid, data.oggetto_istanza_id, mot))
        db.commit()
        return {"richiesta": _out(t, _names(db), _chars(db), user)}

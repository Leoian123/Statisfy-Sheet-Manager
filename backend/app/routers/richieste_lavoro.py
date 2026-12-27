"""Le richieste dell'artigiano (D644, D645, D13): il progetto che un giocatore propone per un suo personaggio, e la ricetta
che chiede per ciò che ha già fatto. Qui si **propone** e si legge il contesto; l'esito passa dall'unica rotta che applica una
decisione, `POST /api/tickets/{id}/decisione`. Le regole sono in app/richieste_lavoro.py.

Propone solo un giocatore: il Master scrive pezzi e progetti nel catalogo e insegna le ricette.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field
from sqlalchemy.orm import Session

from .. import decisioni
from .. import richieste_lavoro as RL
from .. import risposte as RISP
from ..auth import current_user
from ..db import get_db
from ..models import User
from .journal import _clean_text
from .oggetti import Corpo
from .tickets import _CREATE_LOCK, _chars, _get, _names, _out, check_limits

router = APIRouter(prefix="/api/richieste-lavoro", tags=["richieste dell'artigiano"])


class LavoroIn(RL.ContenutoLavoro):
    motivazione: str = Field("", max_length=2000)


class RicettaIn(Corpo):
    pg_id: int
    progetto_id: int
    motivazione: str = Field("", max_length=2000)


def _fai(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except RL.NonPermesso:
        raise HTTPException(404, "Personaggio non trovato.") from None
    except decisioni.DecisioneNonValida as ex:
        raise HTTPException(422, str(ex)) from None


def _apri(db: Session, user: User, fn, *a) -> dict:
    with _CREATE_LOCK:
        check_limits(db, user)
        tk = _fai(fn, db, user, *a)
        db.commit()
        return _out(tk, _names(db), _chars(db), user)


@router.get("/scelte", responses=RISP.forma(RISP.ScelteProposta))
def scelte(pg_id: int = Query(), user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _fai(RL.scelte, db, user, pg_id)


@router.post("/progetti", status_code=201, responses=RISP.forma(RISP.Ticket, 201))
def progetto(data: LavoroIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _apri(db, user, RL.proponi_lavoro, data.model_dump(mode="json", exclude={"motivazione"}),
                 _clean_text(data.motivazione).strip())


@router.post("/stima", responses=RISP.forma(RISP.StimaLavoro))
def stima(data: RL.ContenutoLavoro, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Dove arriverebbe ciò che si sta componendo (D708). Non scrive niente."""
    return _fai(RL.stima, db, user, data.model_dump(mode="json"))


@router.post("/ricette", status_code=201, responses=RISP.forma(RISP.Ticket, 201))
def ricetta(data: RicettaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _apri(db, user, RL.proponi_ricetta, data.pg_id, data.progetto_id, _clean_text(data.motivazione).strip())


@router.get("/{ticket_id}/contesto", responses=RISP.forma(RISP.ContestoLavoro))
def contesto(ticket_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Ciò che serve per decidere, con i nomi accanto agli id (D13). Lo legge chi può leggere la richiesta."""
    return _fai(RL.contesto, db, _get(db, user, ticket_id), master=user.role == "master")

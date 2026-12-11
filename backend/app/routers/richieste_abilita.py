"""Richieste di decisione sulle abilità (passo 7d; D2, D13, D16, D32): evoluzione, variante, specializzazione,
miracolo. Qui si **propone** e si legge il contesto; l'esito (accettata, accettata con modifiche, rifiutata) passa
dall'unica rotta che applica una decisione, `POST /api/tickets/{id}/decisione`.

Chi propone che cosa (lo decide app/richieste_abilita.py):
- evoluzione: il giocatore per una skill di un suo PG che chiude un ciclo, oppure il Master;
- variante: il giocatore per un incantesimo di un suo PG, oppure il Master; di un miracolo solo il Master;
- specializzazione: il Master, oppure il giocatore a parole (D448); di norma la richiesta nasce da sola quando
  l'abilità arriva al grado X, e la proposta del giocatore entra in lei;
- miracolo: il giocatore per un suo PG, oppure il Master.

Tutto si indica per id. Dentro una meccanica i nomi dei tipi di danno e degli status si accettano come li scrive
l'editor, e diventano riferimenti prima di salvare: il contenuto della richiesta non porta nomi.
Il giocatore ha i tetti di ogni richiesta (quante in 24 ore, quante in attesa).
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import decisioni
from .. import richieste_abilita as RA
from .. import risposte as RISP
from ..auth import current_user
from ..db import get_db
from ..models import User
from .journal import _clean_text
from .tickets import _CREATE_LOCK, _chars, _get, _names, _out, check_limits

router = APIRouter(prefix="/api/richieste-abilita", tags=["richieste sulle abilità"])


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")
    motivazione: str = Field("", max_length=2000)


class EvoluzioneIn(_In):
    """`abilita_id` = un ramo che il catalogo ha già, oppure `nuova` = la skill da creare se il Master accetta."""
    istanza_id: int
    abilita_id: int | None = None
    nuova: RA.NuovaSkill | None = None


class VarianteIn(_In):
    istanza_id: int
    mech: dict[str, Any]
    nome: str | None = Field(None, max_length=120)
    contesto_dio: str | None = Field(None, max_length=2000)


class SpecializzazioneIn(_In):
    """`abilita_id` = l'abilità passiva o attiva del catalogo che la specializzazione concede, oppure `nuova` = quella
    da creare se il Master accetta (D112). Senza nessuna delle due la richiesta è «da definire»."""
    istanza_id: int
    abilita_id: int | None = None
    nuova: RA.NuovaAbilita | None = None
    contesto_dio: str | None = Field(None, max_length=2000)
    proposta: str | None = Field(None, max_length=4000)  # D448: il giocatore la descrive a parole


class MiracoloIn(_In, RA.ContenutoMiracolo):
    pass


def _proponi(db: Session, user: User, fn, data: _In):
    contenuto = data.model_dump(mode="json", exclude={"motivazione"})
    with _CREATE_LOCK:
        if user.role != "master":
            check_limits(db, user)
        try:
            tk = fn(db, user, contenuto, _clean_text(data.motivazione).strip())
        except RA.NonPermesso:
            raise HTTPException(404, "Personaggio non trovato.") from None
        except decisioni.DecisioneNonValida as ex:
            raise HTTPException(422, str(ex)) from None
        db.commit()
        return _out(tk, _names(db), _chars(db), user)


@router.post("/evoluzione", status_code=201, responses=RISP.forma(RISP.Ticket, 201))
def evoluzione(data: EvoluzioneIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Propone la skill successiva di una skill che chiude un ciclo (un ramo per ciclo, D2)."""
    return _proponi(db, user, RA.proponi_evoluzione, data)


@router.post("/variante", status_code=201, responses=RISP.forma(RISP.Ticket, 201))
def variante(data: VarianteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Propone una variante: ciò che il personaggio aggiunge a come usa un incantesimo (o, il Master, un miracolo)."""
    return _proponi(db, user, RA.proponi_variante, data)


@router.post("/specializzazione", status_code=201, responses=RISP.forma(RISP.Ticket, 201))
def specializzazione(data: SpecializzazioneIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il Master apre a mano la richiesta di specializzazione di un'abilità al grado X; D448: il giocatore propone a
    parole la sua (`proposta`), anche dentro la richiesta nata da sola al X (allora risponde con quella)."""
    return _proponi(db, user, RA.proponi_specializzazione, data)


@router.post("/miracolo", status_code=201, responses=RISP.forma(RISP.Ticket, 201))
def miracolo(data: MiracoloIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Manda la bozza di un miracolo: esiste solo quando il Master la accetta, anche modificata (D16)."""
    return _proponi(db, user, RA.proponi_miracolo, data)


@router.get("/opzioni/{istanza_id}", responses=RISP.forma(RISP.OpzioniRichieste))
def opzioni(istanza_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Che cosa chi chiede può proporre per quell'abilità, e perché no; per l'evoluzione, i rami che il catalogo ha
    già. Il giocatore lo chiede solo per le abilità dei suoi PG."""
    try:
        return RA.opzioni(db, user, istanza_id)
    except RA.NonPermesso:
        raise HTTPException(404, "Il personaggio non conosce questa abilità.") from None
    except decisioni.DecisioneNonValida:
        raise HTTPException(404, "Il personaggio non conosce questa abilità.") from None


@router.get("/{ticket_id}/contesto", responses=RISP.forma(RISP.ContestoRichiesta))
def contesto(ticket_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Tutto ciò che serve per decidere una richiesta sulle abilità, con i nomi accanto agli id (D13). Lo legge chi
    può leggere la richiesta: il Master, chi l'ha scritta e il proprietario del PG a cui è indirizzata."""
    tk = _get(db, user, ticket_id)
    try:
        return RA.contesto(db, tk, master=user.role == "master")
    except decisioni.DecisioneNonValida as ex:
        raise HTTPException(422, str(ex)) from None

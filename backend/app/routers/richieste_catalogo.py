"""La richiesta di decisione `voce_catalogo` (passo 11, pacchetto B; D6, D13): un giocatore sceglie per un suo personaggio
una voce del catalogo (una classe, una razza, un titolo, un talento, una statistica, un oggetto…), o ne propone una
nuova; il Master approva, collega a una voce esistente o rifiuta. Ogni tipo di voce passa per lo stesso flusso
(app/richieste_catalogo.py, `TIPI_VOCE`).
Qui si **propone** e si legge il contesto; l'esito passa dall'unica rotta che applica una decisione,
`POST /api/tickets/{id}/decisione`.

Tutto si indica per id; il nome e la descrizione di una voce nuova sono ciò che la richiesta propone di creare.
Il giocatore ha i tetti di ogni richiesta (quante in 24 ore, quante in attesa).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy.orm import Session

from .. import decisioni
from .. import richieste_catalogo as RC
from .. import risposte as RISP
from ..auth import current_user
from ..db import get_db
from ..models import User
from .journal import _clean_text
from .tickets import _CREATE_LOCK, _chars, _get, _names, _out, check_limits

router = APIRouter(prefix="/api/richieste-catalogo", tags=["richieste di voci del catalogo"])


class VoceIn(RC.ContenutoVoceCatalogo):
    motivazione: str = Field("", max_length=2000)


@router.get("/tipi", responses=RISP.forma(RISP.RichiesteCatalogoTipiEsito))
def tipi(user: User = Depends(current_user)):
    """I tipi di voce che si possono proporre, con i loro pezzi: [{tipo, nome, si_da (si dà a un personaggio), madre,
    codice, livello}]."""
    return {"tipi": RC.tipi()}


@router.post("", status_code=201, responses=RISP.forma(RISP.Ticket, 201))
def proponi(data: VoceIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Propone una voce del catalogo: una che c'è già per un personaggio (`voce_id`) o una nuova (`nome`)."""
    contenuto = data.model_dump(mode="json", exclude={"motivazione"})
    with _CREATE_LOCK:
        if user.role != "master":
            check_limits(db, user)
        try:
            tk = RC.proponi(db, user, contenuto, _clean_text(data.motivazione).strip())
        except RC.NonPermesso:
            raise HTTPException(404, "Personaggio non trovato.") from None
        except decisioni.DecisioneNonValida as ex:
            raise HTTPException(422, str(ex)) from None
        db.commit()
        return _out(tk, _names(db), _chars(db), user)


@router.get("/{ticket_id}/contesto", responses=RISP.forma(RISP.ContestoVoce))
def contesto(ticket_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Ciò che serve per decidere, con i nomi accanto agli id (D13). Lo legge chi può leggere la richiesta."""
    tk = _get(db, user, ticket_id)
    try:
        return RC.contesto(db, tk)
    except decisioni.DecisioneNonValida as ex:
        raise HTTPException(422, str(ex)) from None

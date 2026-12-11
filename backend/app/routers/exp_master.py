"""**«Dai EXP»: il Master dà EXP a un PG con l'anteprima e la conferma** (D502).

Al tavolo simulato il Master scriveva l'EXP come percentuale assoluta accanto al livello, senza anteprima: un PG è
finito per sbaglio al livello 59. Adesso l'EXP si dà **in aggiunta**, con la stessa via della chiusura di uno scontro
(`ricompense.dai_exp`, che usa `rules.gain_exp`): ogni 100% è un livello, l'avanzo resta ricontestualizzato al
livello nuovo (D431), e la riga di ricompensa la racconta la lettura della sessione (`ricompense.registra_exp`).

- `GET  /api/characters/{id}/exp?quanta=N` — l'anteprima: livello ed EXP prima e dopo. Non cambia nulla.
- `POST /api/characters/{id}/exp {quanta, motivo?}` — la applica e ritorna la scheda con gli stessi numeri.

L'unità è quella della chiusura: **percentuale del livello** (100 = un livello intero). Solo quantità positive: la
via della chiusura non toglie EXP; per correggere resta il campo assoluto «EXP % (correzione)» della scheda.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import regole, ricompense, rules
from .. import risposte as RISP
from ..accesso import pg_visibile
from ..auth import require_master
from ..db import get_db
from ..models import Character, User
from .characters import save

router = APIRouter(prefix="/api/characters", tags=["characters"])

MAX_QUANTA = 100_000  # come l'EXP data a un famiglio: un tetto contro i refusi, non una regola del gioco


class DaiExpIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quanta: float = Field(allow_inf_nan=False)
    motivo: str | None = Field(None, max_length=200)


def _quanta_valida(quanta: float) -> float:
    if quanta <= 0:
        raise HTTPException(422, "L'EXP si dà solo in aggiunta (una quantità maggiore di 0). Per correggere resta il "
                                 "campo «EXP % (correzione)» della scheda.")
    if quanta > MAX_QUANTA:
        raise HTTPException(422, f"Quantità di EXP troppo grande (al massimo {rules.fmt_n(MAX_QUANTA)}%).")
    return quanta


def _anteprima(db: Session, c: Character, quanta: float) -> dict:
    """Ciò che `ricompense.dai_exp` farebbe, dalla stessa funzione (`rules.gain_exp`) e con le stesse regole."""
    g = rules.gain_exp(c.level, c.exp_pct, quanta, regole.exp(db))
    return {"quanta": rules.clean(quanta), "livello_prima": c.level, "exp_pct_prima": rules.clean(rules.num(c.exp_pct)),
            "livello_dopo": g["level"], "exp_pct_dopo": g["exp_pct"], "livelli_guadagnati": g["ups"]}


@router.get("/{char_id}/exp", responses=RISP.forma(RISP.AnteprimaExp))
def anteprima_exp(char_id: int, quanta: float = Query(..., allow_inf_nan=False), user: User = Depends(require_master),
                  db: Session = Depends(get_db)):
    """D502: l'anteprima di «Dai EXP». Non cambia nulla."""
    c = pg_visibile(db, user, char_id)
    return _anteprima(db, c, _quanta_valida(quanta))


@router.post("/{char_id}/exp", responses=RISP.forma(RISP.EsitoExp))
def dai_exp(char_id: int, data: DaiExpIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """D502: il Master dà EXP al PG come alla chiusura di uno scontro (level up compreso), con la riga nel registro
    della plancia e la ricompensa per la lettura della sessione. Ritorna l'anteprima applicata, la riga e la scheda."""
    c = pg_visibile(db, user, char_id)
    quanta = _quanta_valida(data.quanta)
    esito = _anteprima(db, c, quanta)
    motivo = (data.motivo or "").strip()
    fatto = ricompense.dai_exp(db, c, quanta, f"EXP dal Master ({motivo})" if motivo else "EXP dal Master")
    ricompense.registra_exp(db, c, quanta, utente=user.id)
    return {**esito, "riga": fatto["riga"], "scheda": save(db, c, user)}

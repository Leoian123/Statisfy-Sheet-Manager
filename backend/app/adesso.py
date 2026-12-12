"""**L'adesso del tavolo** (D261, D533): la sessione in corso e l'ora di gioco della campagna.

Sono i due fatti che ogni riga di registro porta con sé (`quando`, i campi di app/quando.py) e che le regole, il
catalogo e il tempo leggono. Stanno qui, sotto ogni modulo del mondo, perché chi li legge non debba importare le
sessioni o il tempo, che dipendono da quasi tutto: app/sessioni.py e app/tempo.py li riesportano con i loro nomi di
sempre. Si leggono e basta: l'orologio lo muove solo app/tempo.py (`_sposta`), le sessioni le apre app/sessioni.py.
"""
from __future__ import annotations

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from . import memo
from . import quando as Q
from .models import Campaign, SessioneTavolo, TempoVissuto


def _campagna(db: Session) -> Campaign | None:
    return db.scalar(select(Campaign).order_by(Campaign.id))


def corrente(db: Session) -> int:
    """Il numero della sessione in corso."""
    c = _campagna(db)
    return max(1, c.session) if c is not None else 1


def ora_di_gioco(db: Session) -> int:
    """**L'adesso della campagna** (D261), in secondi di gioco dall'inizio. 0 senza campagna. Letto una volta per
    sessione finché nessuno scrive (app/memo.py; scelta 4101): l'orologio si muove solo con `_sposta`, che scrive."""
    def calcola() -> int:
        c = _campagna(db)
        return int(c.ora_gioco or 0) if c is not None else 0
    return memo.di_sessione(db, "tempo.ora_di_gioco", calcola, copia=False)


def id_di(db: Session, numero: int) -> int:
    """L'id della riga di una sessione; una che non è mai stata scritta nasce adesso, senza ora d'inizio."""
    if any(isinstance(o, SessioneTavolo) for o in db.new):
        db.flush()
    trovato = db.scalar(select(SessioneTavolo.id).where(SessioneTavolo.numero == numero))
    return trovato if trovato is not None else db.execute(
        insert(SessioneTavolo.__table__).values(numero=numero)).inserted_primary_key[0]


def quando(db: Session, ora_gioco: int | None = None) -> dict:
    """I campi `Quando` (app/quando.py) di una riga di registro scritta adesso: la sessione in corso, l'ora vera e
    l'ora di gioco (`ora_gioco`, o quella dell'orologio della campagna)."""
    return {"sessione_id": id_di(db, corrente(db)), "at": Q.adesso(),
            "ora_gioco": ora_di_gioco(db) if ora_gioco is None else ora_gioco}


def presente_di(db: Session, pg_id: int | None) -> int:
    """**Il presente di un PG** (D468): fino a che ora del mondo ha vissuto. Un PG senza la sua riga è all'orologio,
    dove la riga nascerebbe (app/presenti.py); senza PG, l'orologio."""
    ora = db.scalar(select(TempoVissuto.ora).where(TempoVissuto.pg_id == pg_id)) if pg_id is not None else None
    return int(ora) if ora is not None else ora_di_gioco(db)


def quando_di(db: Session, pg_id: int | None) -> dict:
    """**I campi `Quando` di un fatto di un PG** (D540): la sessione in corso, l'ora vera e il suo presente, non
    l'ora del mondo. I fatti del Master e del mondo usano `quando`."""
    return quando(db, presente_di(db, pg_id))


def nella(modello, numero: int):
    """La condizione «è di quella sessione» per un modello con `sessione_id`."""
    return modello.sessione_id == select(SessioneTavolo.id).where(SessioneTavolo.numero == numero).scalar_subquery()

"""**Dare e togliere una fonte a un portatore** (TRIZ giro 2, scelta 3970): lo scheletro comune a un titolo, una classe, una
devozione e un talento. Ogni modulo dice soltanto ciò che è suo (la riga da scrivere, i controlli in più, le parole
dei rifiuti); il percorso è uno:

dare: la voce non è archiviata → il portatore non la possiede già → i controlli del modulo e la riga nuova
(`nuova_riga`, che può rifiutare) → l'inserimento in un **savepoint**: se due richieste arrivano insieme la seconda la
ferma il vincolo UNIQUE del database e si annulla solo lei, non la transazione di chi chiama → le concessioni non
vincolate si consegnano (`concessioni.acquisita`).
togliere: il portatore la possiede → la riga se ne va → le concessioni vincolate si ricalcolano
(`concessioni.persa`); ciò che era stato consegnato resta (D80).

Chi può ricevere che cosa (un PG, un PNG) non lo decide questo modulo: lo dice chi lo chiama."""
from __future__ import annotations

from typing import Any, Callable, TypeVar

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import concessioni
from .models import Voce

R = TypeVar("R")


def dai(db: Session, p: Any, voce: Voce, *, gia_posseduta: Callable[[], Any], nuova_riga: Callable[[], R],
        errore: type[Exception], archiviata: str, gia: str, conflitto: str | None = None,
        applicata_da: int | None = None) -> tuple[R, list[str]]:
    """Dà la voce al portatore (vedi il modulo). `archiviata`, `gia` e `conflitto` sono le parole dei tre rifiuti
    (`conflitto` = quando il database ferma la seconda di due richieste insieme; senza, quelle di `gia`).
    Ritorna la riga nuova e le note delle concessioni consegnate."""
    if voce.stato == "archiviata":
        raise errore(archiviata)
    if gia_posseduta() is not None:
        raise errore(gia)
    r = nuova_riga()
    try:
        with db.begin_nested():
            db.add(r)
            db.flush()
    except IntegrityError:  # si annulla solo questo inserimento, non il resto della transazione di chi chiama
        raise errore(conflitto or gia) from None
    return r, concessioni.acquisita(db, p, voce.id, applicata_da=applicata_da)


def togli(db: Session, p: Any, riga: Any, *, errore: type[Exception], non_posseduta: str) -> list[str]:
    """Toglie al portatore la sua riga di possesso (vedi il modulo). Ritorna le note."""
    if riga is None:
        raise errore(non_posseduta)
    db.delete(riga)
    db.flush()
    return concessioni.persa(db, p)

"""**I pezzi che le rotte del catalogo hanno in comune** (TRIZ giro 2, D3971): tradurre il rifiuto di un servizio in
una risposta e rimandare la scheda dopo una modifica. Non è una rotta: le rotte lo importano da qui, mai l'una
dall'altra. Chi può toccare quale personaggio è in app/accesso.py."""
from __future__ import annotations

from typing import Any, Callable, TypeVar

from fastapi import HTTPException
from sqlalchemy.orm import Session

from .models import Character
from .serialize import character_out

T = TypeVar("T")


def errore(ex: Exception) -> HTTPException:
    """Il rifiuto di un servizio come risposta: 404 se dice che qualcosa non c'è («… non trovata.», «… non
    trovato.»), altrimenti 422, con le sue parole."""
    testo = str(ex)
    return HTTPException(404 if testo.endswith(("non trovata.", "non trovato.")) else 422, testo)


def fai(errori: type[Exception] | tuple[type[Exception], ...], fn: Callable[..., T], *args: Any, **kw: Any) -> T:
    """Chiama un'operazione di un servizio; un suo rifiuto (`errori`) diventa la risposta di `errore`."""
    try:
        return fn(*args, **kw)
    except errori as ex:
        raise errore(ex) from None


def scheda(db: Session, c: Character, note: list[str], **extra: Any) -> dict:
    """Conferma la modifica e rimanda la scheda del PG (per il Master) con le note."""
    db.commit()
    db.refresh(c)
    return {"character": character_out(c, master=True), "note": note, **extra}

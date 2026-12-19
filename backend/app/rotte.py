"""**I pezzi che le rotte del catalogo hanno in comune** (TRIZ giro 2, scelta 3971): tradurre il rifiuto di un servizio in
una risposta e rimandare la scheda dopo una modifica. Non è una rotta: le rotte lo importano da qui, mai l'una
dall'altra. Chi può toccare quale personaggio è in app/accesso.py."""
from __future__ import annotations

from typing import Any, Callable, TypeVar

from fastapi import HTTPException
from sqlalchemy.orm import Session

from .models import Character, CreaturaIstanza, Npc
from .serialize import character_out, npc_out

T = TypeVar("T")


Errori = type[Exception] | tuple[type[Exception], ...]


def errore(ex: Exception, conflitti: Errori = ()) -> HTTPException:
    """Il rifiuto di un servizio come risposta: 409 se è uno dei `conflitti` (si può fare, ma non adesso), 404 se
    dice che qualcosa non c'è («… non trovata.», «… non trovato.»), altrimenti 422, con le sue parole."""
    testo = str(ex)
    if isinstance(ex, conflitti):
        return HTTPException(409, testo)
    return HTTPException(404 if testo.endswith(("non trovata.", "non trovato.")) else 422, testo)


def fai(errori: Errori, fn: Callable[..., T], *args: Any, conflitti: Errori = (), **kw: Any) -> T:
    """Chiama un'operazione di un servizio; un suo rifiuto (`errori`) diventa la risposta di `errore`."""
    try:
        return fn(*args, **kw)
    except errori as ex:
        raise errore(ex, conflitti) from None


def scheda(db: Session, c: Character, note: list[str], **extra: Any) -> dict:
    """Conferma la modifica e rimanda la scheda del PG (per il Master) con le note."""
    db.commit()
    db.refresh(c)
    return {"character": character_out(c, master=True), "note": note, **extra}


def png(db: Session, n: Npc, note: list[str], **extra: Any) -> dict:
    """Conferma la modifica e rimanda il PNG (`npc`, con devozioni, titoli e classi) con le note: la stessa risposta
    per ogni fonte che si dà a un PNG (D137, D282)."""
    db.commit()
    db.refresh(n)
    return {"npc": npc_out(n), "note": note, **extra}


def esemplare(db: Session, e: CreaturaIstanza, note: list[str], **extra: Any) -> dict:
    """Lo stesso per un esemplare di creatura (D522): `creatura` = {id, nome, livello} con ciò che possiede (`classi`,
    `titoli`, `talenti`, `devozioni`) e le note."""
    from . import classi, devozione, talenti, titoli  # import locali: solo qui
    db.commit()
    db.refresh(e)
    return {"creatura": {"id": e.id, "nome": e.name, "livello": e.livello, "classi": classi.di(db, e),
                         "titoli": titoli.di(db, e), "talenti": talenti.di(db, e), "devozioni": devozione.di(db, e)},
            "note": note, **extra}

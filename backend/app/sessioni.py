"""**Le sessioni del tavolo con l'ora di gioco** (C11, D380, D389; studio del calendario, passo 8).

Il tavolo conta le sessioni (`Campaign.session`, «Nuova sessione»); ognuna ricorda **l'ora di gioco a cui è
cominciata** (`SessioneTavolo`, revisione 0093). Il tempo del tavolo resta fuori (D379): basta l'ora di gioco.

- «Nuova sessione» (`apri`) ne apre una all'ora di adesso.
- Il Master scrive o corregge l'ora d'inizio di ogni sessione, anche passata (`correggi`): le sessioni di prima
  della revisione non l'hanno.
- Una sessione dura dal suo inizio all'inizio della sessione dopo che ha un'ora; l'ultima fino ad adesso
  (`finestra`). Una porzione può essere una sessione, o «l'ultima» (app/porzioni.py).
- Il calendario mostra l'inizio di ogni sessione a tutti (la fonte «sessioni», genere «sessione»).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Campaign, SessioneTavolo


class SessioneNonValida(ValueError):
    """Un'ora d'inizio scritta male (422)."""


class SessioneNonTrovata(LookupError):
    """Una sessione che il tavolo non ha ancora giocato (404)."""


def _campagna(db: Session) -> Campaign | None:
    return db.scalar(select(Campaign).order_by(Campaign.id))


def corrente(db: Session) -> int:
    """Il numero della sessione in corso."""
    c = _campagna(db)
    return max(1, c.session) if c is not None else 1


def _righe(db: Session) -> dict[int, SessioneTavolo]:
    return {r.numero: r for r in db.scalars(select(SessioneTavolo))}


def ora_inizio(db: Session, numero: int) -> int | None:
    r = db.scalar(select(SessioneTavolo).where(SessioneTavolo.numero == numero))
    return r.ora_inizio if r is not None else None


def semina(db: Session, n: int, ora: int) -> None:
    """Le sessioni di una campagna nuova alla sessione `n`, come la revisione 0093: quella in corso comincia a `ora`,
    le passate senza ora."""
    db.add_all(SessioneTavolo(numero=i, ora_inizio=ora if i == n else None) for i in range(1, n + 1))


def apri(db: Session) -> Campaign:
    """«Nuova sessione»: il numero cresce di uno, e la sessione comincia all'ora di gioco di adesso."""
    from . import tempo
    c = _campagna(db)
    if c is None:
        raise SessioneNonTrovata("Nessuna campagna.")
    c.session += 1
    ora = tempo.ora_di_gioco(db)
    r = db.scalar(select(SessioneTavolo).where(SessioneTavolo.numero == c.session))
    if r is None:
        db.add(SessioneTavolo(numero=c.session, ora_inizio=ora))
    else:
        r.ora_inizio = ora
    return c


def correggi(db: Session, numero: int, ora: int | None) -> None:
    """Il Master scrive (o toglie, None) l'ora d'inizio di una sessione già cominciata."""
    if not 1 <= numero <= corrente(db):
        raise SessioneNonTrovata(f"La sessione {numero} non c'è ancora (siamo alla {corrente(db)}).")
    if ora is not None and ora < 0:
        raise SessioneNonValida("L'ora d'inizio è un'ora dell'orologio (0 o più).")
    r = db.scalar(select(SessioneTavolo).where(SessioneTavolo.numero == numero))
    if r is None:
        db.add(SessioneTavolo(numero=numero, ora_inizio=ora))
    else:
        r.ora_inizio = ora


def _fine(righe: dict[int, SessioneTavolo], numero: int, n: int) -> int | None:
    """L'inizio della prima sessione dopo `numero` che ha un'ora; None se non ce n'è (dura fino ad adesso)."""
    for k in range(numero + 1, n + 1):
        r = righe.get(k)
        if r is not None and r.ora_inizio is not None:
            return r.ora_inizio
    return None


def finestra(db: Session, numero: int) -> tuple[int, int] | None:
    """[da, a] della sessione: dal suo inizio a un secondo prima dell'inizio della successiva (che ha un'ora), o ad
    adesso. None se la sessione non ha un'ora d'inizio. Se l'orologio è tornato indietro, la finestra non è mai
    più corta di un istante."""
    from . import tempo
    n = corrente(db)
    righe = _righe(db)
    r = righe.get(numero)
    if r is None or r.ora_inizio is None or not 1 <= numero <= n:
        return None
    dopo = _fine(righe, numero, n)
    a = dopo - 1 if dopo is not None else tempo.ora_di_gioco(db)
    return r.ora_inizio, max(r.ora_inizio, a)


def elenco(db: Session) -> list[dict]:
    """Le sessioni giocate, dalla prima alla corrente: {id, numero, ora_inizio, data, fine, data_fine, corrente}.
    `fine` = l'inizio della sessione dopo (None: l'ultima, o una senza ora)."""
    from . import calendari
    n = corrente(db)
    righe = _righe(db)
    out = []
    for k in range(1, n + 1):
        r = righe.get(k)
        ora = r.ora_inizio if r is not None else None
        fine = _fine(righe, k, n) if ora is not None else None
        out.append({"id": r.id if r is not None else None, "numero": k, "ora_inizio": ora,
                    "data": calendari.leggi(db, ora) if ora is not None else None,
                    "fine": fine, "data_fine": calendari.leggi(db, fine) if fine is not None else None,
                    "corrente": k == n})
    return out


def voci_calendario(db: Session, finestra, lettore) -> list[dict]:
    """La fonte del calendario: l'inizio di ogni sessione nella finestra, per tutti (D389)."""
    from . import calendario as CAL
    n = corrente(db)
    q = select(SessioneTavolo).where(SessioneTavolo.ora_inizio.is_not(None), SessioneTavolo.numero <= n,
                                     SessioneTavolo.ora_inizio >= finestra.da, SessioneTavolo.ora_inizio <= finestra.a)
    return [CAL.voce(db, r.ora_inizio, "sessione", dato=("sessione", r.id), testo=f"Sessione {r.numero}")
            for r in db.scalars(q.order_by(SessioneTavolo.ora_inizio, SessioneTavolo.numero))]


def _registra_calendario() -> None:
    from . import calendario
    calendario.registra_fonte("sessioni", voci_calendario)


_registra_calendario()

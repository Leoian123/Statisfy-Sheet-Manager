"""**Ciò che si calcola una volta per sessione del database** (TRIZ giro 2, D3950): un'unica memoria per le letture
pesanti che non cambiano finché nessuno scrive (il catalogo degli status, delle risorse, le fonti di un portatore).

`di_sessione(db, chiave, calcola)` restituisce il risultato di `calcola()` e lo ricorda in `db.info`, sotto `chiave`.
La memoria **non serve mai un dato vecchio** a chi usa la stessa sessione:
- si svuota a ogni `flush` (ciò che era in sospeso è scritto), alla fine di ogni transazione (commit, rollback,
  savepoint, chiusura) e a ogni istruzione che non è una lettura (`update`/`delete`/`insert` scritti a mano);
- finché la sessione ha modifiche in sospeso (oggetti nuovi, cambiati o cancellati non ancora scritti: la sessione non
  scrive da sola, `autoflush=False`) non si usa: si ricalcola, come se la memoria non ci fosse.

`copia=True` (il default): chi chiama riceve una copia profonda, che può modificare senza toccare la memoria né gli
altri. `copia=False` solo per un risultato grande che nessuno modifica (verificato su ogni chiamante e scritto nella
funzione: le definizioni delle risorse, che già prima erano le stesse per tutti, e quelle degli status): la copia
costerebbe quasi quanto il calcolo."""
import copy
from collections.abc import Callable, Hashable
from typing import Any, TypeVar

from sqlalchemy import event
from sqlalchemy.orm import Session

T = TypeVar("T")

_MEMO = "statisfy_memo"


def di_sessione(db: Session, chiave: Hashable, calcola: Callable[[], T], *, copia: bool = True) -> T:
    """Il risultato di `calcola()`, letto una volta per sessione finché nessuno scrive (vedi il modulo)."""
    if in_sospeso(db):
        return calcola()
    memo = db.info.setdefault(_MEMO, {})
    if chiave in memo:
        v = memo[chiave]
    else:
        v = calcola()
        if in_sospeso(db):  # il calcolo ha lasciato qualcosa in sospeso: non si ricorda
            return v
        db.info.setdefault(_MEMO, {})[chiave] = v  # `calcola` può aver svuotato la memoria (un flush): si riprende
    return copy.deepcopy(v) if copia else v


def in_sospeso(db: Session) -> bool:
    """La sessione ha modifiche non ancora scritte (oggetti nuovi, cambiati o cancellati): la memoria non si usa."""
    return bool(db.new or db.dirty or db.deleted)


def dimentica(db: Session) -> None:
    """Svuota la memoria della sessione."""
    db.info.pop(_MEMO, None)


@event.listens_for(Session, "after_flush")
def _dopo_flush(session: Session, _ctx) -> None:
    dimentica(session)


@event.listens_for(Session, "after_transaction_end")
def _fine_transazione(session: Session, _tx) -> None:
    dimentica(session)


@event.listens_for(Session, "do_orm_execute")
def _istruzione(stato) -> Any:
    if not stato.is_select:
        dimentica(stato.session)

"""**L'oggetto che un portatore ha aperto e sta studiando al tavolo** (D719, D719-T; revisione 0181).

Una riga per portatore (`libro_aperto`): finché c'è, l'oggetto è detenuto anche nello stato `studiato` (`oggetti._fonti`), come
durante il passo di una routine (D703). Qui si legge soltanto, importando solo il nucleo: lo usano gli oggetti e gli status sulle
copie, che stanno nel ciclo degli import. Lo apre e lo chiude app/studio_al_tavolo.py.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import memo
from .models import LibroAperto, OggettoIstanza


class Aperto(NamedTuple):
    oggetto_id: int
    copia_id: int | None  # la copia sua; None = una non sua


# Che cosa succede quando chi studia non ha più la copia (l'ha data, si è rotta): lo registra app/studio_al_tavolo.py
ALLA_PERDITA: list[Callable] = []


def riga(db: Session, portatore_id: int | None) -> LibroAperto | None:
    return db.get(LibroAperto, portatore_id) if portatore_id is not None else None


def _tutti(db: Session) -> dict[int, Aperto]:
    """{portatore: ciò che studia}; chi non ha più la copia che studiava non studia niente."""
    def leggi() -> dict[int, Aperto]:
        q = select(LibroAperto.portatore_id, LibroAperto.oggetto_id, LibroAperto.copia_id, LibroAperto.sua_copia,
                   OggettoIstanza.portatore_id, OggettoIstanza.oggetto_id).outerjoin(OggettoIstanza, OggettoIstanza.id == LibroAperto.copia_id)
        return {p: Aperto(o, c if sua else None) for p, o, c, sua, di, cosa in db.execute(q) if not sua or (di == p and cosa == o)}
    return memo.di_sessione(db, "libro_aperto.tutti", leggi, copia=False)


def di(db: Session, portatore_id: int | None) -> Aperto | None:
    return _tutti(db).get(portatore_id) if portatore_id is not None else None


def chi(db: Session, *, oggetto_id: int | None = None, copie: set[int] | None = None) -> list[int]:
    """I portatori che adesso studiano quell'oggetto, o una di quelle copie."""
    return sorted(p for p, a in _tutti(db).items() if a.oggetto_id == oggetto_id or (copie is not None and a.copia_id in copie))


def se_perso(db: Session, p) -> list[str]:
    """Il portatore ha ancora la copia che studiava? Se no lo studio finisce."""
    if riga(db, getattr(p, "portatore_id", None)) is None or di(db, p.portatore_id) is not None:
        return []
    return [n for fn in ALLA_PERDITA for n in fn(db, p)]

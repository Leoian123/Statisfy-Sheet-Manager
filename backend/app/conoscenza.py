"""**Che cosa un portatore sa fare** (D644, D645, D666, D670): i progetti che conosce, come preset o come ricetta, i pezzi, i materiali di cui legge che cosa portano (D705), e le basi imparate smontando un oggetto (D665, D718).
È il solo modulo che scrive `conoscenza`; che cosa se ne può fare al banco lo dice app/lavoro.py.

Una conoscenza nasce da un lavoro riuscito (chi mantiene una promessa ha la ricetta di quel pezzo, D670), da chi la insegna o la
vende, o dal Master. Comprare una ricetta è una riga in più: il progetto resta uno. Nessuna funzione fa `commit`.
"""
from __future__ import annotations

from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import oggetti
from .models import _COME_SI_CONOSCE, Conoscenza, ConoscenzaRiga, Lavoro, Oggetto, Pezzo, Progetto
from .portatore import Portatore

COME: tuple[str, ...] = _COME_SI_CONOSCE
PRESET, RICETTA = COME
# i nomi che il client mostra (app/vocabolari.py)
NOMI_COME = {PRESET: "Preset", RICETTA: "Ricetta"}


class ConoscenzaNonValida(oggetti.OggettoNonValido):
    pass


def di(db: Session, p: Portatore) -> list[Conoscenza]:
    return list(db.scalars(select(Conoscenza).where(Conoscenza.portatore_id == p.portatore_id).order_by(Conoscenza.id)))


def del_progetto(db: Session, p: Portatore, progetto_id: int) -> Conoscenza | None:
    return db.scalar(select(Conoscenza).where(Conoscenza.portatore_id == p.portatore_id,
                                              Conoscenza.progetto_id == progetto_id))


def del_pezzo(db: Session, p: Portatore, pezzo_id: int) -> Conoscenza | None:
    return db.scalar(select(Conoscenza).where(Conoscenza.portatore_id == p.portatore_id, Conoscenza.pezzo_id == pezzo_id))


def ha_ricetta(db: Session, p: Portatore, progetto_id: int) -> bool:
    k = del_progetto(db, p, progetto_id)
    return k is not None and k.come == RICETTA


def impara_progetto(db: Session, p: Portatore, progetto_id: int, come: str, *, lavoro: Lavoro | None = None,
                    da: Portatore | None = None) -> Conoscenza:
    """Chi ha già il preset e riceve la ricetta passa alla ricetta; il contrario non toglie niente."""
    if come not in COME:
        raise ConoscenzaNonValida(f"Come lo conosce: uno fra {', '.join(COME)}.")
    if db.get(Progetto, progetto_id) is None:
        raise ConoscenzaNonValida("Progetto non trovato.")
    k = del_progetto(db, p, progetto_id)
    if k is None:
        k = Conoscenza(portatore_id=p.portatore_id, progetto_id=progetto_id, come=come)
        db.add(k)
    elif k.come == come or k.come == RICETTA:
        return k
    k.come = come
    _da_dove(k, lavoro, da)
    db.flush()
    return k


def impara_pezzo(db: Session, p: Portatore, pezzo_id: int, *, rarita_id: int | None = None, lavoro: Lavoro | None = None,
                 da: Portatore | None = None) -> Conoscenza:
    """`rarita_id` = la rarità a cui puntava l'opera in cui l'ha risolto con le sue mani; resta quella della prima volta."""
    if db.get(Pezzo, pezzo_id) is None:
        raise ConoscenzaNonValida("Pezzo non trovato.")
    k = del_pezzo(db, p, pezzo_id)
    if k is None:
        k = Conoscenza(portatore_id=p.portatore_id, pezzo_id=pezzo_id)
        db.add(k)
    elif k.rarita_id is not None or rarita_id is None:
        return k
    k.rarita_id = rarita_id
    _da_dove(k, lavoro, da)
    db.flush()
    return k


def del_materiale(db: Session, p: Portatore, oggetto_id: int) -> Conoscenza | None:
    return db.scalar(select(Conoscenza).where(Conoscenza.portatore_id == p.portatore_id, Conoscenza.materiale_id == oggetto_id))


def righe_a_parte(db: Session, p: Portatore) -> dict[int, set[int]]:
    """{materiale che conosce: le righe a parte che ne legge (D724)}: di un materiale che non è qui non legge niente."""
    out: dict[int, set[int]] = {}
    for m, r in db.execute(select(Conoscenza.materiale_id, ConoscenzaRiga.riga_id)
                           .outerjoin(ConoscenzaRiga, ConoscenzaRiga.conoscenza_id == Conoscenza.id)
                           .where(Conoscenza.portatore_id == p.portatore_id, Conoscenza.materiale_id.is_not(None))):
        out.setdefault(m, set()).update(() if r is None else (r,))
    return out


def impara_materiale(db: Session, p: Portatore, oggetto_id: int, *, a_parte: Iterable[int] = (), lavoro: Lavoro | None = None,
                     da: Portatore | None = None) -> tuple[bool, set[int]]:
    """D705: chi riesce con un materiale ne legge le righe; `a_parte` = quelle a parte che legge da adesso (D724). Ritorna (è la
    prima volta, le righe a parte che prima non leggeva)."""
    if db.get(Oggetto, oggetto_id) is None:
        raise ConoscenzaNonValida("Materiale non trovato.")
    k = del_materiale(db, p, oggetto_id)
    prima = k is None
    if k is None:
        k = Conoscenza(portatore_id=p.portatore_id, materiale_id=oggetto_id)
        _da_dove(k, lavoro, da)
        db.add(k)
        db.flush()
    nuove = set(a_parte) - set(db.scalars(select(ConoscenzaRiga.riga_id).where(ConoscenzaRiga.conoscenza_id == k.id)))
    db.add_all(ConoscenzaRiga(conoscenza_id=k.id, riga_id=r) for r in sorted(nuove))
    db.flush()
    return prima, nuove


def impara_base(db: Session, p: Portatore, oggetto_id: int, *, lavoro: Lavoro | None = None) -> bool:
    """D665: la base di un oggetto che ha smontato. Vero se non la sapeva."""
    if db.scalar(select(Conoscenza.id).where(Conoscenza.portatore_id == p.portatore_id, Conoscenza.base_id == oggetto_id)) is not None:
        return False
    k = Conoscenza(portatore_id=p.portatore_id, base_id=oggetto_id)
    _da_dove(k, lavoro, None)
    db.add(k)
    db.flush()
    return True


def _da_dove(k: Conoscenza, lavoro: Lavoro | None, da: Portatore | None) -> None:
    k.lavoro_id = None if lavoro is None else lavoro.id
    k.da_id = None if da is None else da.portatore_id


def dimentica(db: Session, conoscenza_id: int) -> None:
    k = db.get(Conoscenza, conoscenza_id)
    if k is None:
        raise ConoscenzaNonValida("Conoscenza non trovata.")
    db.delete(k)
    db.flush()

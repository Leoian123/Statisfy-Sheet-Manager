"""**La scala delle qualità** di ciò che si crea (D647, D648, D665): voci del catalogo di tipo `qualita`, in ordine dalla
peggiore alla migliore. I numeri di partenza sono la formula A6 di docs/migrazione/ALGORITMI.md; il Master li cambia,
e aggiunge o archivia gradini, senza che il motore ne conosca il nome.

- `punti_minimi` = da quanti punti di un lavoro si raggiunge il gradino, anche sotto zero (vuoto = senza un minimo);
  sotto il gradino più basso ci si rompe (D687);
- `moltiplicatore` = quanto conta sulla potenza di una promessa.

Le opere (app/opere.py) ne indicano una per id. Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import catalogo, memo
from .models import Qualita, Voce

TIPO = "qualita"
DESCRIZIONE_MAX = 4000
NUMERO_MAX = 1_000_000
_MANCA = object()


class QualitaNonValida(ValueError):
    pass


def definizioni(db: Session) -> list[dict]:
    """La scala, archiviate comprese, dalla peggiore alla migliore."""
    return memo.di_catalogo(db, "qualita.definizioni", lambda: [
        {"id": r.voce_id, "nome": r.voce.nome, "descrizione": r.voce.descrizione or "", "ordine": r.ordine,
         "punti_minimi": r.punti_minimi, "moltiplicatore": r.moltiplicatore,
         "archiviata": r.voce.stato == "archiviata"}
        for r in db.scalars(select(Qualita).order_by(Qualita.ordine, Qualita.voce_id))])


def esistente(db: Session, qualita_id) -> Qualita:
    q = db.get(Qualita, qualita_id) if isinstance(qualita_id, int) and not isinstance(qualita_id, bool) else None
    if q is None:
        raise QualitaNonValida("Qualità non trovata.")
    return q


def sotto(scala: list[dict], qualita_id: int) -> int:
    """Il gradino sotto quello indicato; il più basso resta dov'è (D647). Un gradino archiviato non si raggiunge."""
    i = next((k for k, q in enumerate(scala) if q["id"] == qualita_id), 0)
    return next((q["id"] for q in reversed(scala[:i]) if not q["archiviata"]), qualita_id)


def dei_punti(scala: list[dict], punti: float) -> dict | None:
    """A6: la qualità più alta che quei punti raggiungono; vuoto se stanno sotto tutta la scala."""
    return next((q for q in reversed(scala) if not q["archiviata"]
                 and (q["punti_minimi"] is None or punti >= q["punti_minimi"])), None)


def di_base(scala: list[dict]) -> dict | None:
    """La qualità del bottone (D644): il gradino che lascia la potenza com'è, cioè quello con il moltiplicatore più vicino a 1."""
    return min((q for q in scala if not q["archiviata"]), key=lambda q: abs(q["moltiplicatore"] - 1), default=None)


def fondo(scala: list[dict]) -> float | None:
    """I punti del gradino più basso, sotto cui ci si rompe; vuoto se non ha un minimo."""
    return next((q["punti_minimi"] for q in scala if not q["archiviata"]), None)


def si_rompe(scala: list[dict], qualita_id: int) -> bool:
    """Un difetto porterebbe sotto il gradino più basso (D687)."""
    return sotto(scala, qualita_id) == qualita_id


def _numero(v, che: str, *, vuoto: bool, minimo: float = 0) -> float | None:
    if v is None and vuoto:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) \
            or not minimo <= v <= NUMERO_MAX:
        raise QualitaNonValida(f"{che}: un numero" + ("" if minimo < 0 else " da 0 in su") + (", oppure vuoto." if vuoto else "."))
    return float(v)


def _descrizione(t: str | None) -> str | None:
    t = str(t or "").strip()
    if len(t) > DESCRIZIONE_MAX:
        raise QualitaNonValida(f"Descrizione: massimo {DESCRIZIONE_MAX} caratteri.")
    return t or None


def crea(db: Session, nome: str, *, descrizione: str | None = None, punti_minimi: float | None = None,
         moltiplicatore: float = 1, creata_da: int | None = None) -> Voce:
    """Un gradino nuovo, in cima alla scala."""
    punti = _numero(punti_minimi, "Punti minimi", vuoto=True, minimo=-NUMERO_MAX)
    molt = _numero(moltiplicatore, "Moltiplicatore", vuoto=False)
    try:
        v = catalogo.crea(db, TIPO, nome, descrizione=_descrizione(descrizione), creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida as ex:
        raise QualitaNonValida(str(ex)) from None
    ultimo = db.scalar(select(func.max(Qualita.ordine)))
    db.add(Qualita(voce_id=v.id, punti_minimi=punti, moltiplicatore=molt, ordine=0 if ultimo is None else ultimo + 1))
    db.flush()
    return v


def modifica(db: Session, qualita_id: int, *, nome=_MANCA, descrizione=_MANCA, punti_minimi=_MANCA,
             moltiplicatore=_MANCA, archiviata: bool | None = None, sposta: int | None = None) -> Voce:
    """Cambia ciò che è indicato. Le opere già fatte non cambiano: i loro numeri sono scritti (D263)."""
    r = esistente(db, qualita_id)
    v = r.voce
    if nome is not _MANCA and nome is not None:
        try:
            catalogo.rinomina(db, v, nome)
        except catalogo.VoceNonValida as ex:
            raise QualitaNonValida(str(ex)) from None
    if descrizione is not _MANCA:
        catalogo.descrivi(db, v, _descrizione(descrizione))
    if punti_minimi is not _MANCA:
        r.punti_minimi = _numero(punti_minimi, "Punti minimi", vuoto=True, minimo=-NUMERO_MAX)
    if moltiplicatore is not _MANCA:
        r.moltiplicatore = _numero(moltiplicatore, "Moltiplicatore", vuoto=False)
    if archiviata is not None and archiviata != (v.stato == "archiviata"):
        catalogo.imposta_stato(db, v, archiviata)
    if sposta:
        righe = list(db.scalars(select(Qualita).order_by(Qualita.ordine, Qualita.voce_id)))
        i = next(k for k, x in enumerate(righe) if x.voce_id == v.id)
        j = i + sposta
        if 0 <= j < len(righe):
            righe[i], righe[j] = righe[j], righe[i]
        for k, x in enumerate(righe):
            x.ordine = k
    db.flush()
    return v

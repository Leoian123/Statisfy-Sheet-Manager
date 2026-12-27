"""**Il Master scrive che cosa insegna un oggetto** (D699, D699-T): le righe di `oggetto_insegna`, dalla scheda
dell'oggetto nel catalogo. Chi le legge è app/oggetto_insegna.py. Nessuna funzione qui fa `commit`."""
from __future__ import annotations

from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo
from . import pg_abilita as PA
from .models import Abilita, Oggetto, OggettoInsegna

RIGHE_MAX = 50


class InsegnaNonValido(ValueError):
    pass


def _oggetto(db: Session, oggetto_id: int) -> Oggetto:
    o = db.get(Oggetto, oggetto_id)
    if o is None:
        raise InsegnaNonValido(f"Oggetto non trovato: {oggetto_id}.")
    return o


def per_editor(db: Session, oggetto_id: int) -> dict:
    """Per la scheda dell'oggetto nel catalogo: {oggetto_id, insegna: [{abilita_id, abilita, grado_max, difficolta}]}, per nome."""
    o = _oggetto(db, oggetto_id)
    righe = [{"abilita_id": x.abilita_id, "abilita": catalogo.nome(db, x.abilita_id) or "", "grado_max": x.grado_max,
              "difficolta": x.difficolta}
             for x in db.scalars(select(OggettoInsegna).where(OggettoInsegna.oggetto_id == o.voce_id))]
    return {"oggetto_id": o.voce_id, "insegna": sorted(righe, key=lambda r: r["abilita"].casefold())}


def imposta(db: Session, oggetto_id: int, righe: Iterable[tuple[int, int, float | None]]) -> None:
    """Scrive tutto ciò che l'oggetto insegna: (abilità, grado massimo, difficoltà o None). Solo abilità che salgono di grado."""
    o = _oggetto(db, oggetto_id)
    nuove: dict[int, tuple[int, float | None]] = {}
    for abilita_id, grado_max, difficolta in righe:
        a = db.get(Abilita, abilita_id)
        if a is None:
            raise InsegnaNonValido(f"Abilità non trovata: {abilita_id}.")
        nome = catalogo.nome(db, abilita_id)
        if not PA.matura_progresso(a):
            raise InsegnaNonValido(f"«{nome}» non sale di grado: un oggetto non può insegnarla.")
        if abilita_id in nuove:
            raise InsegnaNonValido(f"«{nome}» c'è due volte: un grado solo per abilità.")
        if not 1 <= grado_max <= PA.x_di(a):
            raise InsegnaNonValido(f"«{nome}»: il grado va da 1 a {PA.x_di(a)}.")
        if difficolta is not None and not difficolta > 0:
            raise InsegnaNonValido(f"«{nome}»: la difficoltà è un numero sopra 0, oppure vuota.")
        nuove[abilita_id] = (grado_max, difficolta)
    vecchie = {x.abilita_id: x for x in db.scalars(
        select(OggettoInsegna).where(OggettoInsegna.oggetto_id == o.voce_id))}
    for aid, x in vecchie.items():
        if aid not in nuove:
            db.delete(x)
    for aid, (g, d) in nuove.items():
        if aid in vecchie:
            vecchie[aid].grado_max, vecchie[aid].difficolta = g, d
        else:
            db.add(OggettoInsegna(oggetto_id=o.voce_id, abilita_id=aid, grado_max=g, difficolta=d))
    db.flush()

"""**La scala dei talenti per livello** (D18, D570; revisione 0143): a quali livelli a un PG spetta un talento, e di
quale rarità. Il talento lo sceglie il Master (D557): la scala dice solo quando, e la rarità.

È una tabella di dati, una riga per livello, che il Master riscrive dalla scheda «Bilanciamento» delle regole. Un
livello senza riga non dà nulla, e la scala non si estrapola (D18). Chi la legge passa dal quadro
(`rules.scala_talenti`); senza righe vale quella di partenza (app/seme/mondo.json).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from sqlalchemy import delete
from sqlalchemy.orm import Session

from . import memo, quadro
from .models import Rarita, TalentoLivello

RIGHE_MAX = 200


class ScalaNonValida(ValueError):
    pass


def tutte(db: Session) -> list[dict]:
    """[{livello, rarita_id, rarita}] per livello, come sono adesso nel database."""
    return [dict(r) for r in quadro.carica(db)["talenti_livello"]]


def rarita(db: Session) -> list[dict]:
    """Le rarità fra cui si sceglie, nell'ordine della scala: [{id, nome}]."""
    return [{"id": r["id"], "nome": r["nome"]} for r in quadro.carica(db)["rarita"]]


def imposta(db: Session, righe: list[dict]) -> list[dict]:
    """Il Master riscrive la scala, tutta insieme: [{livello, rarita_id}]. Un livello non si ripete."""
    if not righe:
        raise ScalaNonValida("La scala ha almeno un livello.")
    livelli = [r["livello"] for r in righe]
    doppi = sorted({x for x in livelli if livelli.count(x) > 1})
    if doppi:
        raise ScalaNonValida(f"Il livello {doppi[0]} c'è due volte.")
    for r in righe:
        if db.get(Rarita, r["rarita_id"]) is None:
            raise ScalaNonValida(f"Livello {r['livello']}: rarità {r['rarita_id']} non trovata nel catalogo.")
    db.execute(delete(TalentoLivello))
    db.add_all(TalentoLivello(livello=r["livello"], rarita_id=r["rarita_id"]) for r in righe)
    db.flush()
    memo.dimentica(db)
    return tutte(db)

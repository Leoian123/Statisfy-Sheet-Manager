"""Le ricariche delle abilità che un personaggio conosce (D39, D73; docs/migrazione/D61_D73.md).

È il solo modulo che legge e scrive `ricarica`.

- **Una riga per istanza** (`pg_abilita`), con il tempo di gioco che manca, in secondi (D15). L'abilità si indica per
  id dell'istanza, mai per nome: il nome si legge dal catalogo quando serve mostrarlo. Se l'istanza sparisce, la
  ricarica sparisce con lei.
- **La ricarica può essere molto lunga** (D73): giorni, mesi, anni. L'unità è della meccanica (`mech.Cooldown`); qui
  tutto è secondi di tempo di gioco, senza un tetto. Nessun uso dell'ora reale.
- **Scala solo quando il tempo passa** per il portatore: `passa` è chiamata da `tempo.avanza_tempo` (il Master che fa
  passare il tempo, il riposo, la fine turno sulla scheda). In uno scontro il combattente vive nello stato del motore,
  che a fine turno toglie i secondi di un turno (`engine.end_turn_of`); chi salva lo scontro riporta qui ciò che
  resta (`dallo_scontro`).
- `lunga` = la ricarica non è nata in turni: «Nuovo scontro» e la morte svuotano le ricariche a turni (`azzera_turni`),
  non quelle lunghe.

I promemoria scritti a mano sulla plancia prima del catalogo (`combat.cooldowns` senza un'istanza) non indicano
nessuna entità: restano dove sono, e li fa scalare `rules.passa_ricariche`.
"""
from __future__ import annotations

import math
from typing import Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import abilita as AB
from . import mech as MECH
from . import pg_abilita as PA
from .models import PgAbilita, Ricarica

Portatore = PA.Portatore
TURNO = MECH.TURNO_SECONDI


def _righe(db: Session, p: Portatore) -> list[tuple[Ricarica, PgAbilita]]:
    col = getattr(PgAbilita, PA.COLONNA[type(p)])
    return [(r, i) for r, i in db.execute(select(Ricarica, PgAbilita).join(PgAbilita, PgAbilita.id == Ricarica.istanza_id)
                                          .where(col == p.id).order_by(Ricarica.istanza_id)).all()]


def _nome(db: Session, i: PgAbilita) -> str:
    return AB.per_id(db, i.abilita_id).voce.nome


def turni(secondi: float) -> int:
    """I turni di scontro che mancano, per eccesso: ciò che la plancia mostra per una ricarica a turni."""
    return int(math.ceil(float(secondi) / TURNO))


def imposta(db: Session, r: PgAbilita, secondi: float, *, lunga: bool = False) -> None:
    """La ricarica dell'istanza diventa di `secondi` (0 o meno = pronta: la riga si toglie)."""
    riga = db.get(Ricarica, r.id)
    if secondi is None or float(secondi) <= 0:
        if riga is not None:
            db.delete(riga)
    elif riga is None:
        db.add(Ricarica(istanza_id=r.id, secondi=float(secondi), lunga=bool(lunga)))
    else:
        riga.secondi, riga.lunga = float(secondi), bool(lunga)
    db.flush()


def avvia(db: Session, r: PgAbilita, cooldown: Mapping | None) -> bool:
    """L'istanza è stata usata: parte la ricarica indicata dalla sua meccanica (`{valore, unita}`), intera. Ritorna
    False se la meccanica non ha ricarica."""
    secondi = MECH.cd_secondi(dict(cooldown or {}))
    if secondi <= 0:
        return False
    imposta(db, r, secondi, lunga=MECH.cd_lunga(dict(cooldown or {})))
    return True


def di(db: Session, p: Portatore) -> list[dict]:
    """Le ricariche in corso del portatore, come le mostra la plancia:
    [{istanza_id, name (letto adesso dal catalogo), turns (per eccesso), secondi, lunga}]."""
    return [{"istanza_id": i.id, "name": _nome(db, i), "turns": turni(r.secondi),
             "secondi": int(r.secondi) if float(r.secondi).is_integer() else round(float(r.secondi), 2),
             "lunga": bool(r.lunga)} for r, i in _righe(db, p)]


def per_motore(db: Session, p: Portatore) -> tuple[dict[int, int], dict[int, float]]:
    """Le ricariche in corso per il motore di combattimento: ({istanza: turni}, {istanza: secondi}). Le prime sono
    quelle a turni, le seconde quelle lunghe (D73)."""
    a_turni, lunghe = {}, {}
    for r, i in _righe(db, p):
        if r.lunga:
            lunghe[i.id] = float(r.secondi)
        else:
            a_turni[i.id] = turni(r.secondi)
    return a_turni, lunghe


def passa(db: Session, p: Portatore, secondi: float) -> list[str]:
    """Per il portatore passano `secondi` di tempo di gioco: ogni ricarica perde quel tempo e a zero l'abilità è di
    nuovo pronta. Il risultato non dipende da come il tempo viene diviso. Ritorna i nomi delle abilità tornate pronte."""
    pronte = []
    for r, i in _righe(db, p):
        resta = float(r.secondi) - float(secondi)
        if resta <= 0:
            pronte.append(_nome(db, i))
            db.delete(r)
        else:
            r.secondi = resta
    db.flush()
    return pronte


def azzera_turni(db: Session, p: Portatore) -> None:
    """«Nuovo scontro», morte: le ricariche a turni si svuotano. Quelle lunghe no (D73): le consuma solo il tempo."""
    for r, _ in _righe(db, p):
        if not r.lunga:
            db.delete(r)
    db.flush()


def dallo_scontro(db: Session, p: Portatore, lunghe: Mapping[int, float]) -> None:
    """Chi salva uno scontro riporta sul personaggio le ricariche lunghe che il motore ha nello stato (D73):
    `lunghe` = {istanza: secondi che mancano}; zero = finita durante lo scontro, la riga si toglie. Le ricariche che
    lo stato non conosce (un'abilità usata dalla scheda mentre lo scontro è aperto) non si toccano."""
    for iid, secondi in lunghe.items():
        i = db.get(PgAbilita, iid)
        if i is not None and PA.chiave_di(p) == {k: getattr(i, k) for k in PA.chiave_di(p)}:
            imposta(db, i, secondi, lunga=True)
    db.flush()

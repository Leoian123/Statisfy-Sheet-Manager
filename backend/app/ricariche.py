"""Le ricariche delle abilità che un personaggio conosce (D39, D73, D86; docs/migrazione/D61_D73.md, D84_D86.md).

È il solo modulo che legge e scrive `ricarica`.

- **La ricarica è dell'abilità, non dell'istanza (D86)**: una riga per portatore e abilità (`abilita_id`, l'id della
  definizione: mai un nome, mai l'id di un'istanza). Tutte le istanze della stessa abilità che il personaggio
  possiede condividono quella riga: usarne una mette in ricarica l'abilità, qualunque istanza si scelga dopo.
  Riapprendere non aggiunge usi.
- **Usi disponibili per ricarica (D86)**: un parametro dell'abilità, predefinito 1. Lo cambia solo un modificatore
  che lo dichiara (bersaglio `usi_ricarica`: una passiva o uno status), con la funzione unica dei modificatori
  (`calcolo.usi_per_ricarica`, D17). La riga conta gli usi già fatti (`usi`); la ricarica parte quando sono finiti
  (`usa`), e lì il conto torna a zero. Qui non si calcola quanti sono: chi usa l'abilità lo passa.
- **La ricarica può essere molto lunga** (D73): giorni, mesi, anni. L'unità è della meccanica (`mech.Cooldown`); qui
  tutto è secondi di tempo di gioco, senza un tetto. Nessun uso dell'ora reale.
- **Scala solo quando il tempo passa** per il portatore: `passa` è chiamata da `tempo.avanza_tempo` (il Master che fa
  passare il tempo, il riposo, la fine turno sulla scheda). In uno scontro il combattente vive nello stato del motore,
  che a fine turno toglie i secondi di un turno (`engine.end_turn_of`); chi salva lo scontro riporta qui ciò che
  resta (`dallo_scontro`).
- `lunga` = la ricarica non è nata in turni: «Nuovo scontro» e la morte svuotano le ricariche a turni (`azzera_turni`),
  non quelle lunghe.
- **La riga resta al personaggio anche se perde l'abilità**: il tempo continua a consumarla, e se l'abilità torna
  (una fonte ripresa, uno status riapplicato) la ricarica è dov'era. Finché non la possiede non si mostra (`di`).

I promemoria scritti a mano sulla plancia prima del catalogo (`combat.cooldowns` senza un'abilità) non indicano
nessuna entità: restano dove sono, e li fa scalare `rules.passa_ricariche`.
"""
from __future__ import annotations

import math
from typing import Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import abilita as AB
from . import calcolo
from . import mech as MECH
from . import pg_abilita as PA
from .models import Ricarica

Portatore = PA.Portatore
TURNO = MECH.TURNO_SECONDI


def _righe(db: Session, p: Portatore) -> list[Ricarica]:
    col = getattr(Ricarica, PA.COLONNA[type(p)])
    return list(db.scalars(select(Ricarica).where(col == p.id).order_by(Ricarica.abilita_id)))


def _riga(db: Session, p: Portatore, abilita_id: int) -> Ricarica | None:
    col = getattr(Ricarica, PA.COLONNA[type(p)])
    return db.scalar(select(Ricarica).where(col == p.id, Ricarica.abilita_id == abilita_id))


def _nome(db: Session, abilita_id: int) -> str:
    return AB.per_id(db, abilita_id).voce.nome


def turni(secondi: float) -> int:
    """I turni di scontro che mancano, per eccesso: ciò che la plancia mostra per una ricarica a turni."""
    return int(math.ceil(float(secondi) / TURNO))


def imposta(db: Session, p: Portatore, abilita_id: int, secondi: float, *, lunga: bool = False, usi: int = 0) -> None:
    """La ricarica di quell'abilità per il portatore diventa di `secondi`, con `usi` già fatti dall'ultima ricarica
    finita. Senza tempo che manca e senza usi contati la riga si toglie: l'abilità è pronta, con tutti i suoi usi."""
    secondi = max(0.0, float(secondi or 0))
    usi = max(0, int(usi or 0))
    riga = _riga(db, p, abilita_id)
    if secondi <= 0 and usi <= 0:
        if riga is not None:
            db.delete(riga)
    elif riga is None:
        db.add(Ricarica(**PA.chiave_di(p), abilita_id=abilita_id, secondi=secondi, lunga=bool(lunga), usi=usi))
    else:
        riga.secondi, riga.lunga, riga.usi = secondi, bool(lunga), usi
    db.flush()


def usa(db: Session, p: Portatore, abilita_id: int, cooldown: Mapping | None, per_ricarica: int = 1) -> bool:
    """**L'abilità è stata usata** (con una qualunque delle sue istanze, D86): conta un uso e, se gli usi disponibili
    per ricarica (`per_ricarica`: predefinito 1) sono finiti, fa partire la ricarica indicata dalla meccanica
    (`{valore, unita}`), intera. Un'abilità senza ricarica non conta nulla. Ritorna True se la ricarica è partita."""
    cd = dict(cooldown or {})
    secondi = MECH.cd_secondi(cd)
    if secondi <= 0:
        return False
    riga = _riga(db, p, abilita_id)
    fatti, parte = calcolo.conta_uso(riga.usi if riga is not None else 0, per_ricarica)
    imposta(db, p, abilita_id, secondi if parte else 0, lunga=MECH.cd_lunga(cd), usi=fatti)
    return parte


def _secondi(v: float) -> float | int:
    return int(v) if float(v).is_integer() else round(float(v), 2)


def di(db: Session, p: Portatore) -> list[dict]:
    """Le ricariche in corso del portatore, come le mostra la plancia:
    [{abilita_id, name (letto adesso dal catalogo), turns (per eccesso), secondi, lunga}]. Solo delle abilità che
    possiede adesso; gli usi contati di un'abilità non ancora in ricarica non sono una ricarica (`usi_fatti`)."""
    sue = {r.abilita_id for r in PA._righe(db, p)}
    return [{"abilita_id": r.abilita_id, "name": _nome(db, r.abilita_id), "turns": turni(r.secondi),
             "secondi": _secondi(r.secondi), "lunga": bool(r.lunga)}
            for r in _righe(db, p) if r.secondi > 0 and r.abilita_id in sue]


def usi_fatti(db: Session, p: Portatore) -> dict[int, int]:
    """{abilità: usi già fatti dall'ultima ricarica finita} (D86), per quelle che ne hanno."""
    return {r.abilita_id: int(r.usi) for r in _righe(db, p) if r.usi > 0}


def per_motore(db: Session, p: Portatore) -> tuple[dict[int, int], dict[int, float], dict[int, int]]:
    """Le ricariche del portatore per il motore di combattimento, per id dell'abilità:
    ({abilità: turni}, {abilità: secondi}, {abilità: usi già fatti di una ricarica lunga}). Le prime sono quelle a
    turni, le seconde quelle lunghe (D73); i terzi sono gli usi contati delle abilità con una ricarica lunga non
    ancora partita (D86), che attraversano gli scontri come lei."""
    a_turni, lunghe, usi = {}, {}, {}
    for r in _righe(db, p):
        if r.secondi > 0:
            if r.lunga:
                lunghe[r.abilita_id] = float(r.secondi)
            else:
                a_turni[r.abilita_id] = turni(r.secondi)
        elif r.lunga and r.usi > 0:
            usi[r.abilita_id] = int(r.usi)
    return a_turni, lunghe, usi


def passa(db: Session, p: Portatore, secondi: float) -> list[str]:
    """Per il portatore passano `secondi` di tempo di gioco: ogni ricarica perde quel tempo e a zero l'abilità è di
    nuovo pronta, con tutti i suoi usi. Il risultato non dipende da come il tempo viene diviso. Gli usi contati di
    un'abilità non ancora in ricarica non scadono. Ritorna i nomi delle abilità tornate pronte."""
    pronte = []
    for r in _righe(db, p):
        if r.secondi <= 0:
            continue
        resta = float(r.secondi) - float(secondi)
        if resta <= 0:
            pronte.append(_nome(db, r.abilita_id))
            db.delete(r)
        else:
            r.secondi = resta
    db.flush()
    return pronte


def azzera_turni(db: Session, p: Portatore) -> None:
    """«Nuovo scontro», morte: le ricariche a turni si svuotano, con i loro usi contati. Quelle lunghe no (D73): le
    consuma solo il tempo."""
    for r in _righe(db, p):
        if not r.lunga:
            db.delete(r)
    db.flush()


def dallo_scontro(db: Session, p: Portatore, lunghe: Mapping[int, float], usi: Mapping[int, int] | None = None) -> None:
    """Chi salva uno scontro riporta sul personaggio le ricariche lunghe che il motore ha nello stato (D73, D86), per
    id dell'abilità: `lunghe` = {abilità: secondi che mancano}; zero = finita durante lo scontro, la riga si toglie.
    `usi` = {abilità: usi già fatti} per le abilità con una ricarica lunga non ancora partita. Le ricariche che lo
    stato non conosce (un'abilità usata dalla scheda mentre lo scontro è aperto) non si toccano."""
    for aid, secondi in lunghe.items():
        if AB.per_id(db, aid) is not None:
            imposta(db, p, aid, secondi, lunga=True)
    for aid, fatti in (usi or {}).items():
        if aid not in lunghe and AB.per_id(db, aid) is not None:
            imposta(db, p, aid, 0, lunga=True, usi=fatti)
    db.flush()

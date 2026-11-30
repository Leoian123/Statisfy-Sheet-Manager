"""Le ricariche delle abilità che un personaggio conosce (D39, D73, D86, D96, D97, D104; docs/migrazione/archivio/D61_D73.md,
D84_D86.md, D96_D98.md, D102_D104.md).

È il solo modulo che legge e scrive `ricarica` e `passiva_spesa`.

- **La ricarica è dell'abilità, non dell'istanza (D86)**: una riga per portatore e abilità (`abilita_id`, l'id della
  definizione: mai un nome, mai l'id di un'istanza). Tutte le istanze della stessa abilità che il personaggio
  possiede condividono quella riga: usarne una mette in ricarica l'abilità, qualunque istanza si scelga dopo.
  Riapprendere non aggiunge usi.
- **Usi disponibili per ricarica (D86)**: un parametro dell'abilità, predefinito 1. Lo cambia solo un modificatore
  che lo dichiara (bersaglio `usi_ricarica`: una passiva, uno status, una specializzazione: D98), con la funzione
  unica dei modificatori (`calcolo.usi_per_ricarica`, D17). Qui non si calcola quanti sono: chi usa l'abilità lo passa.
- **La ricarica parte dal primo uso (D96)**: al primo uso fatto con tutti gli usi disponibili nasce la riga, con la
  ricarica intera. Gli altri usi restano disponibili mentre scorre: la riga li conta (`usi`) e la ricarica non
  cambia. Quando finisce la riga sparisce, e con lei il conto: gli usi tornano tutti. Una riga esiste solo finché la
  ricarica scorre.
- **Gli usi disponibili si calcolano sul momento (D104)**: la riga ricorda solo quanti usi sono stati spesi e
  quanto manca, mai quanti erano gli usi per ricarica quando è partita. Chi legge fa «usi per ricarica di adesso
  meno quelli spesi», mai sotto zero (`calcolo.usi_disponibili`). Se gli usi per ricarica salgono mentre scorre
  l'uso in più c'è subito; se scendono non si restituisce nulla e il conto degli spesi non si ritocca. Nessuna
  funzione qui allunga o fa ripartire una ricarica che scorre.
- **La ricarica può essere molto lunga** (D73): giorni, mesi, anni. L'unità è della meccanica (`mech.Cooldown`); qui
  tutto è secondi di tempo di gioco, senza un tetto. Nessun uso dell'ora reale.
- **Scala solo quando il tempo passa** per il portatore: `passa` è chiamata da `tempo.avanza_tempo` (il Master che fa
  passare il tempo, il riposo, la fine turno sulla scheda). In uno scontro il combattente vive nello stato del motore,
  che a fine turno toglie i secondi di un turno (`engine.end_turn_of`); chi salva lo scontro riporta qui ciò che
  resta (`dallo_scontro`).
- `lunga` = la ricarica non è nata in turni: «Nuovo scontro» e la morte svuotano le ricariche a turni (`azzera_turni`),
  non quelle lunghe.
- **La riga resta al personaggio anche se perde l'abilità (D97)**, con gli usi spesi: il tempo continua a
  consumarla, e se l'abilità torna (una fonte ripresa, uno status riapplicato) la ricarica è dov'era. Togliere e
  riapplicare la fonte non la accorcia mai: nessuna funzione qui guarda se il portatore possiede l'abilità, tranne
  `di`, che decide solo che cosa mostrare.

- **Lo scudo di una passiva speso fuori dagli scontri resta speso (D215)**: ciò che ne è stato assorbito, se non lo
  ha esaurito, è una riga di `passiva_spesa` per portatore e abilità (D86). Torna intero solo con la sua ricarica:
  quando la ricarica di quell'abilità finisce (`passa`, `azzera_turni`, `imposta` a zero) la riga si toglie con lei;
  quando lo scudo si esaurisce è un uso, che fa partire la ricarica (`usa`), e la riga si toglie (`scrivi_spese`).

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
from .models import PassivaSpesa, Ricarica

Portatore = PA.Portatore
TURNO = MECH.TURNO_SECONDI


def _righe(db: Session, p: Portatore) -> list[Ricarica]:
    col = getattr(Ricarica, PA.COLONNA[type(p)])
    return list(db.scalars(select(Ricarica).where(col == p.id).order_by(Ricarica.abilita_id)))


def _riga(db: Session, p: Portatore, abilita_id: int) -> Ricarica | None:
    col = getattr(Ricarica, PA.COLONNA[type(p)])
    return db.scalar(select(Ricarica).where(col == p.id, Ricarica.abilita_id == abilita_id))


def _spese(db: Session, p: Portatore) -> list[PassivaSpesa]:
    col = getattr(PassivaSpesa, PA.COLONNA[type(p)])
    return list(db.scalars(select(PassivaSpesa).where(col == p.id).order_by(PassivaSpesa.abilita_id)))


def _tornata(db: Session, p: Portatore, abilita_id: int) -> None:
    """La ricarica di quell'abilità è finita: ciò che la passiva aveva speso torna intero con lei (D215, §13.1)."""
    for r in _spese(db, p):
        if r.abilita_id == abilita_id:
            db.delete(r)


def spese(db: Session, p: Portatore) -> dict[int, float]:
    """{abilità: quanto del suo scudo è già stato assorbito} fuori dagli scontri (D215), per id dell'abilità."""
    return {r.abilita_id: float(r.scudo) for r in _spese(db, p)}


def scrivi_spese(db: Session, p: Portatore, spese_ora: Mapping[int, float]) -> None:
    """Ciò che le passive del portatore hanno speso fuori da uno scontro, per id dell'abilità (D215): {abilità: scudo
    assorbito}; 0 = è intero (non si è mai consumato, o si è esaurito ed è stato un uso). Le abilità che `spese_ora`
    non nomina non si toccano (una passiva che il portatore non ha più: la riga resta, come la ricarica, D97)."""
    righe = {r.abilita_id: r for r in _spese(db, p)}
    for aid, quanto in spese_ora.items():
        quanto = max(0.0, float(quanto or 0))
        r = righe.get(aid)
        if quanto <= 0:
            if r is not None:
                db.delete(r)
        elif r is None:
            db.add(PassivaSpesa(**PA.chiave_di(p), abilita_id=aid, scudo=quanto))
        elif float(r.scudo) != quanto:
            r.scudo = quanto
    db.flush()


def _nome(db: Session, abilita_id: int) -> str:
    return AB.per_id(db, abilita_id).voce.nome


def turni(secondi: float) -> int:
    """I turni di scontro che mancano, per eccesso: ciò che la plancia mostra per una ricarica a turni."""
    return int(math.ceil(float(secondi) / TURNO))


def imposta(db: Session, p: Portatore, abilita_id: int, secondi: float, *, lunga: bool = False, usi: int = 0) -> None:
    """La ricarica di quell'abilità per il portatore diventa di `secondi`, con `usi` già fatti da quando è partita
    (D96; 0 = non si sa: vale come usi finiti). Senza tempo che manca la riga si toglie: l'abilità è pronta, con
    tutti i suoi usi."""
    secondi = max(0.0, float(secondi or 0))
    usi = max(0, int(usi or 0))
    riga = _riga(db, p, abilita_id)
    if secondi <= 0:
        if riga is not None:
            db.delete(riga)
            _tornata(db, p, abilita_id)
    elif riga is None:
        db.add(Ricarica(**PA.chiave_di(p), abilita_id=abilita_id, secondi=secondi, lunga=bool(lunga), usi=usi))
    else:
        riga.secondi, riga.lunga, riga.usi = secondi, bool(lunga), usi
    db.flush()


def usa(db: Session, p: Portatore, abilita_id: int, cooldown: Mapping | None, per_ricarica: int = 1) -> bool:
    """**L'abilità è stata usata** (con una qualunque delle sue istanze, D86). Se la sua ricarica non sta scorrendo
    (gli usi sono tutti disponibili) **parte adesso** quella indicata dalla meccanica (`{valore, unita}`), intera, e
    questo è il primo uso (D96). Se sta già scorrendo l'uso si conta e la ricarica non cambia: né si allunga né
    riparte. `per_ricarica` = gli usi disponibili per ricarica (predefinito 1). Un'abilità senza ricarica non conta
    nulla. Ritorna True se la ricarica è partita."""
    cd = dict(cooldown or {})
    secondi = MECH.cd_secondi(cd)
    if secondi <= 0:
        return False
    riga = _riga(db, p, abilita_id)
    scorre = riga is not None and riga.secondi > 0
    fatti, parte = calcolo.conta_uso(riga.usi if scorre else 0, per_ricarica, scorre)
    if parte:
        imposta(db, p, abilita_id, secondi, lunga=MECH.cd_lunga(cd), usi=fatti)
    else:
        imposta(db, p, abilita_id, riga.secondi, lunga=riga.lunga, usi=fatti)
    return parte


def _secondi(v: float) -> float | int:
    return int(v) if float(v).is_integer() else round(float(v), 2)


def di(db: Session, p: Portatore) -> list[dict]:
    """Le ricariche in corso del portatore, come le mostra la plancia:
    [{abilita_id, name (letto adesso dal catalogo), turns (per eccesso), secondi, lunga, usi (quelli già fatti da
    quando è partita, D96)}]. Solo delle abilità che possiede adesso: quella di un'abilità persa resta e scorre, ma
    non si mostra (D97)."""
    sue = {r.abilita_id for r in PA._righe(db, p)}
    return [{"abilita_id": r.abilita_id, "name": _nome(db, r.abilita_id), "turns": turni(r.secondi),
             "secondi": _secondi(r.secondi), "lunga": bool(r.lunga), "usi": int(r.usi)}
            for r in _righe(db, p) if r.secondi > 0 and r.abilita_id in sue]


def usi_fatti(db: Session, p: Portatore) -> dict[int, int]:
    """{abilità: usi già fatti nella ricarica che sta scorrendo} (D96), per quelle che ne hanno."""
    return {r.abilita_id: int(r.usi) for r in _righe(db, p) if r.secondi > 0 and r.usi > 0}


def per_motore(db: Session, p: Portatore) -> tuple[dict[int, int], dict[int, float], dict[int, int]]:
    """Le ricariche del portatore per il motore di combattimento, per id dell'abilità:
    ({abilità: turni}, {abilità: secondi}, {abilità: usi già fatti}). Le prime sono quelle a turni, le seconde quelle
    lunghe (D73); i terzi sono gli usi fatti nelle une e nelle altre da quando sono partite (D96): chi porta una
    ricarica nel motore porta con lei i suoi."""
    a_turni, lunghe = {}, {}
    for r in _righe(db, p):
        if r.secondi > 0:
            if r.lunga:
                lunghe[r.abilita_id] = float(r.secondi)
            else:
                a_turni[r.abilita_id] = turni(r.secondi)
    return a_turni, lunghe, usi_fatti(db, p)


def passa(db: Session, p: Portatore, secondi: float) -> list[str]:
    """Per il portatore passano `secondi` di tempo di gioco: ogni ricarica perde quel tempo e a zero l'abilità è di
    nuovo pronta, con tutti i suoi usi (D96: la riga sparisce con il conto). Il risultato non dipende da come il
    tempo viene diviso. Vale anche per le abilità che il portatore non possiede più (D97). Ritorna i nomi delle
    abilità tornate pronte."""
    pronte = []
    for r in _righe(db, p):
        resta = float(r.secondi) - float(secondi)
        if resta <= 0:
            pronte.append(_nome(db, r.abilita_id))
            db.delete(r)
            _tornata(db, p, r.abilita_id)  # D215: lo scudo speso torna con la ricarica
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
            _tornata(db, p, r.abilita_id)
    db.flush()


def scala(db: Session, p: Portatore, abilita_id: int, secondi: float) -> None:
    """Per la ricarica di quell'abilità passano `secondi` (D226: il tempo che uno scontro ha fatto passare, una fine
    turno alla volta); a zero l'abilità è pronta, con i suoi usi e lo scudo che la passiva aveva speso."""
    r = _riga(db, p, abilita_id)
    if r is None:
        return
    imposta(db, p, abilita_id, float(r.secondi) - float(secondi), lunga=r.lunga, usi=r.usi)


def fotografa(db: Session, p: Portatore) -> dict:
    """Le ricariche e lo scudo speso del portatore come sono adesso, per «Annulla» di uno scontro (D228)."""
    return {"ricariche": [{"abilita_id": r.abilita_id, "secondi": float(r.secondi), "lunga": bool(r.lunga),
                           "usi": int(r.usi)} for r in _righe(db, p)],
            "spese": [{"abilita_id": r.abilita_id, "scudo": float(r.scudo)} for r in _spese(db, p)]}


def ripristina(db: Session, p: Portatore, foto: Mapping) -> None:
    """Le ricariche e lo scudo speso tornano come nella foto (`fotografa`): «Annulla» riporta tutto com'era (D228),
    anche una ricarica lunga partita con l'azione annullata."""
    voluti = {x["abilita_id"]: x for x in foto.get("ricariche") or []}
    for r in _righe(db, p):
        if r.abilita_id not in voluti:
            db.delete(r)
    db.flush()
    for aid, x in voluti.items():
        r = _riga(db, p, aid)
        if r is None:
            db.add(Ricarica(**PA.chiave_di(p), abilita_id=aid, secondi=x["secondi"], lunga=x["lunga"], usi=x["usi"]))
        else:
            r.secondi, r.lunga, r.usi = x["secondi"], x["lunga"], x["usi"]
    spese_volute = {x["abilita_id"]: x["scudo"] for x in foto.get("spese") or []}
    scrivi_spese(db, p, {**{r.abilita_id: 0.0 for r in _spese(db, p)}, **spese_volute})


def dallo_scontro(db: Session, p: Portatore, lunghe: Mapping[int, float], usi: Mapping[int, int] | None = None) -> None:
    """Chi salva uno scontro riporta sul personaggio le ricariche lunghe che il motore ha nello stato (D73, D86), per
    id dell'abilità: `lunghe` = {abilità: secondi che mancano}; zero = finita durante lo scontro, la riga si toglie.
    `usi` = {abilità: usi già fatti da quando la ricarica è partita} (D96). Le ricariche che lo stato non conosce
    (un'abilità usata dalla scheda mentre lo scontro è aperto) non si toccano. Non si guarda se il personaggio
    possiede ancora l'abilità (D97)."""
    for aid, secondi in lunghe.items():
        if AB.per_id(db, aid) is not None:
            imposta(db, p, aid, secondi, lunga=True, usi=(usi or {}).get(aid, 0))
    db.flush()

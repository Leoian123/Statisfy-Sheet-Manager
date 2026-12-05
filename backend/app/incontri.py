"""**Gli esemplari dell'incontro** (D234–D237; scelte tecniche 3750–3849).

Un incontro della Forgia è una voce della libreria (app/libreria_forgia.py); qui vive ciò che lo lega al tavolo:
- **«Avvia»** (`avvia`) fa nascere un esemplare salvato per ogni creatura delle sue righe («4 Goblin» → Goblin A–D),
  con la sua vita, nello stesso modo dello scontro: le righe diventano combattenti con `portatore_motore.creature_da_righe`,
  gli esemplari nascono con `creature.fabbrica` e il nucleo scrive le loro risorse (`portatore_motore.salva`). Nessuna
  vita a parte: la vita di un esemplare è la sua riga di risorsa, che il gesto, la rettifica, il tempo e lo scontro
  leggono e scrivono (D234). Avviato di nuovo dopo una sospensione, l'incontro ritrova gli esemplari che ha (D235).
- **Al tavolo** (`al_tavolo`) ci sono gli esemplari vivi dell'incontro in corso e quelli dello scontro in corso; quelli
  di un incontro sospeso tornano alla ripresa, quelli di un incontro chiuso restano salvati come storia e non sono più
  entità del tavolo (D235).
- **Lo scontro** aperto da un incontro (`per_lo_scontro`) usa i suoi esemplari, con le ferite che hanno: nessun
  doppione (D236). Se l'incontro non era avviato, lo scontro lo avvia.
- **«Turno successivo»** (`turno_successivo`) fa passare un turno di scontro (6 secondi) con l'unica operazione del
  tempo, `tempo.avanza_tempo`, per chi è al tavolo dell'incontro: i PG del gruppo e i suoi esemplari vivi (D237).

Niente casi per tipo di portatore (D112, D119): gli esemplari sono portatori come gli altri.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import creature, risorse, rules, tempo
from . import libreria_forgia as LF
from . import portatore_motore as PM
from .models import Character, CreaturaIstanza, ForgeEntry, Scontro


class IncontroNonValido(ValueError):
    """Ciò che si chiede all'incontro non si può fare adesso (409)."""


def _live(e: ForgeEntry) -> dict:
    return dict((e.data or {}).get("live") or {})


def in_corso(e: ForgeEntry) -> bool:
    return bool(_live(e).get("active")) and not e.closed


def esemplari(db: Session, e: ForgeEntry) -> list[CreaturaIstanza]:
    """Gli esemplari nati dall'incontro, nell'ordine delle sue righe, vivi e no."""
    return creature.dell_incontro(db, e.id)


def scontro_attivo(db: Session) -> Scontro | None:
    return db.scalar(select(Scontro).where(Scontro.active.is_(True)).order_by(Scontro.id.desc()))


def _al_tavolo(x: CreaturaIstanza, incontro: ForgeEntry | None, attivo: Scontro | None) -> bool:
    if incontro is not None and incontro.closed:
        return False
    return (incontro is not None and in_corso(incontro)) or (attivo is not None and x.scontro_id == attivo.id)


def al_tavolo(db: Session, x: CreaturaIstanza) -> bool:
    """**L'esemplare è al tavolo** (D235): è di un incontro in corso oppure è nello scontro in corso. Mai se è di un
    incontro chiuso: resta salvato come storia. Un esemplare senza incontro e fuori dallo scontro in corso non è al
    tavolo (scelta 3753). Vivo o no: la lista delle entità mostra i vivi, il gesto e la rettifica raggiungono anche chi
    è a terra."""
    incontro = LF.voce(db, x.incontro_id, "encounters") if x.incontro_id is not None else None
    return _al_tavolo(x, incontro, scontro_attivo(db))


def esemplari_al_tavolo(db: Session) -> list[CreaturaIstanza]:
    """Gli esemplari vivi al tavolo adesso, per la lista delle entità (D224, D235)."""
    attivo = scontro_attivo(db)
    voci = {e.id: e for e in LF.voci(db, "encounters")}
    q = select(CreaturaIstanza).where(CreaturaIstanza.viva.is_(True)).order_by(CreaturaIstanza.id)
    return [x for x in db.scalars(q) if _al_tavolo(x, voci.get(x.incontro_id), attivo)]


def _nascono(db: Session, e: ForgeEntry, creata_da: int | None) -> list[CreaturaIstanza]:
    """Un esemplare per ogni creatura delle righe, con le risorse scritte dal nucleo (la vita della riga: D125)."""
    nasce, nati = creature.fabbrica(db, creata_da, incontro_id=e.id)
    cbs = PM.creature_da_righe((e.data or {}).get("creatures") or [], e.id, esemplare=nasce)
    if not cbs:
        return []
    state = PM.stato(db, cbs)
    cs = PM.caricati_di(db, state)
    for c in cs:
        PM.foto_tabelle(db, state, c)
    PM.salva(db, state, cs, utente=creata_da)
    return [creature.esemplare(db, i) for i in nati]


def avvia(db: Session, e: ForgeEntry, creata_da: int | None) -> str:
    """«Avvia» (D234): l'incontro è in corso (uno alla volta: gli altri si sospendono). La prima volta nascono i suoi
    esemplari; alla ripresa ci sono già, con le ferite che hanno (D235). Scrive l'evento; ritorna il testo."""
    if e.closed:
        raise IncontroNonValido("Incontro già chiuso.")
    for other in LF.voci(db, "encounters"):
        if other.id != e.id and _live(other).get("active"):
            LF.imposta_live(db, other, {**_live(other), "active": False})
    live = _live(e)
    live = {**live, "active": True, "turn": live.get("turn") or 1}
    LF.imposta_live(db, e, live)
    nati = [] if esemplari(db, e) else _nascono(db, e, creata_da)
    text = f"Incontro «{e.name}» in corso (turno {live['turn']})."
    if nati:
        text += " Al tavolo: " + ", ".join(creature.nome_di(x) for x in nati) + "."
    LF.evento(db, e, text)
    return text


def per_lo_scontro(db: Session, e: ForgeEntry, creata_da: int | None, k: int = 0, taken: set | None = None,
                   presenti: set[int] | None = None) -> list[dict]:
    """I combattenti dello scontro aperto dall'incontro (D236): i suoi esemplari vivi, con le ferite che hanno, che non
    sono già nello scontro (`presenti` = id degli esemplari già dentro). Se l'incontro non è in corso si avvia.
    I combattenti escono dalle righe come per ogni creatura (`creature_da_righe`: statistiche e attacco della riga),
    con l'id dell'esemplare che c'è già; chi entra va riletto dalle tabelle (`portatore_motore.rileggi`) prima di
    salvare, perché la vita della riga è piena e quella dell'esemplare no."""
    if not in_corso(e):
        avvia(db, e, creata_da)
    presenti = set(presenti or ())
    coda = iter(esemplari(db, e))
    vivi = {x.id for x in esemplari(db, e) if x.viva}

    def riusa(_specie: str, _nome: str, _livello: int, _specie_id: int | None = None) -> int | None:
        x = next(coda, None)
        return x.id if x is not None else None
    cbs = PM.creature_da_righe((e.data or {}).get("creatures") or [], e.id, k, taken, esemplare=riusa)
    out = [cb for cb in cbs if cb.get("creatura_id") in vivi and cb["creatura_id"] not in presenti]
    from . import etichette  # import locale: D477, le etichette della specie dell'esemplare
    for cb in out:
        tag = etichette.del_portatore(db, db.get(CreaturaIstanza, cb["creatura_id"]))
        if tag:
            cb["etichette"] = tag
    return out


def turno_successivo(db: Session, e: ForgeEntry) -> tuple[int, list[dict]]:
    """«Turno successivo» (D237): passa un turno (`rules.turno_secondi()`, la regola di D461: 6 secondi nel seme) nel contesto del turno di scontro, con
    `tempo.avanza_tempo`, per i PG del gruppo dell'incontro e i suoi esemplari vivi: status a turni, danni e cure a
    turno, ricariche. Gli inneschi di inizio e fine turno non scattano: non è uno scontro (D221). Se è aperto uno
    scontro da questo incontro, i turni li conta lo scontro. Ritorna (il nuovo turno, gli esiti del tempo)."""
    if not in_corso(e):
        raise IncontroNonValido("L'incontro non è in corso: avvialo prima.")
    s = scontro_attivo(db)
    if s is not None and s.encounter_id == e.id:
        raise IncontroNonValido("C'è uno scontro aperto da questo incontro: i turni li conta lo scontro.")
    ctx = risorse.contesto_turno(db)
    if ctx is None:
        raise IncontroNonValido("Nel catalogo non c'è un contesto per il turno di scontro: usa «Il tempo passa» e "
                                "scegli tu il contesto.")
    pg = [c for c in (db.get(Character, int(i)) for i in (e.data or {}).get("party") or [] if str(i).isdigit())
          if c is not None]
    chi = pg + [x for x in esemplari(db, e) if x.viva]
    esiti = tempo.avanza_tempo(db, chi, rules.turno_secondi(), ctx) if chi else []
    tempo.avanza_orologio(db, rules.turno_secondi())  # D261: un turno dell'incontro è tempo del tavolo
    live = _live(e)
    live["turn"] = int(live.get("turn") or 1) + 1
    LF.imposta_live(db, e, live)
    return live["turn"], esiti
